#include "fls_dsp/display_processor.hpp"

#include <algorithm>
#include <array>
#include <cmath>
#include <stdexcept>

namespace fls::dsp {

namespace {

struct ColorStop {
    std::uint8_t pos;
    std::uint8_t r;
    std::uint8_t g;
    std::uint8_t b;
};

template <std::size_t N>
class GradientPalette final : public IColorPalette {
public:
    explicit constexpr GradientPalette(const std::array<ColorStop, N>& stops) : stops_(stops) {}

    [[nodiscard]] Rgba8 map(std::uint8_t v) const override {
        if (v <= stops_.front().pos) {
            const auto& s = stops_.front();
            return Rgba8{s.r, s.g, s.b, 255};
        }
        for (std::size_t i = 1; i < N; ++i) {
            if (v <= stops_[i].pos) {
                const auto& a = stops_[i - 1];
                const auto& b = stops_[i];
                const int span = std::max(1, static_cast<int>(b.pos) - static_cast<int>(a.pos));
                const int num = static_cast<int>(v) - static_cast<int>(a.pos);
                auto lerp = [&](std::uint8_t c0, std::uint8_t c1) -> std::uint8_t {
                    const int d = static_cast<int>(c1) - static_cast<int>(c0);
                    return static_cast<std::uint8_t>(static_cast<int>(c0) + (d * num) / span);
                };
                return Rgba8{lerp(a.r, b.r), lerp(a.g, b.g), lerp(a.b, b.b), 255};
            }
        }
        const auto& last = stops_.back();
        return Rgba8{last.r, last.g, last.b, 255};
    }

private:
    std::array<ColorStop, N> stops_;
};

constexpr std::array<ColorStop, 5> kAmberGoldStops{{
    {0, 6, 10, 18},
    {64, 58, 22, 6},
    {135, 196, 84, 8},
    {205, 255, 196, 36},
    {255, 255, 255, 232},
}};

constexpr std::array<ColorStop, 5> kCopperIceStops{{
    {0, 4, 14, 28},
    {70, 12, 74, 112},
    {140, 178, 92, 34},
    {210, 245, 184, 58},
    {255, 255, 252, 220},
}};

constexpr std::array<ColorStop, 4> kHighContrastMonoStops{{
    {0, 0, 0, 0},
    {90, 64, 72, 82},
    {180, 196, 206, 214},
    {255, 255, 255, 255},
}};

constexpr std::array<ColorStop, 5> kBlueFireStops{{
    {0, 4, 8, 24},
    {68, 28, 36, 138},
    {136, 178, 30, 112},
    {204, 255, 132, 24},
    {255, 255, 252, 224},
}};

constexpr Rgba8 kMissingSliceGap{18, 22, 30, 90};

std::uint8_t clamp_u8(double val) {
    if (val <= 0.0) return 0;
    if (val >= 255.0) return 255;
    return static_cast<std::uint8_t>(std::lround(val));
}

}  // namespace

double FrancoisGarrisonAbsorptionModel::db_per_meter(const WaterProperties& water, double freq_hz) const {
    if (freq_hz <= 0.0) {
        throw std::invalid_argument("freq_hz must be positive");
    }
    const double t = water.temperature_c;
    const double f_khz = freq_hz / 1000.0;
    // Pure fresh-water viscous absorption (matches sim/fls_sim/acoustics.py: ~0.104 dB/m @ 512 kHz, 4 C)
    const double a3 = 4.937e-4 - 2.59e-5 * t + 9.11e-7 * t * t - 1.50e-8 * t * t * t;
    double alpha = (a3 * f_khz * f_khz) / 1000.0;
    if (water.salinity_psu > 0.0) {
        const double f2 = 42.0 * std::exp(t / 17.0);
        const double a2 = 21.44 * (water.salinity_psu / 1450.0) * (1.0 + 0.025 * t);
        alpha += (a2 * f2 * f_khz * f_khz) / (f2 * f2 + f_khz * f_khz) / 1000.0;
    }
    return std::max(0.0, alpha);
}

std::unique_ptr<IColorPalette> make_palette(PaletteId id) {
    switch (id) {
        case PaletteId::AmberGold:
            return std::make_unique<GradientPalette<5>>(kAmberGoldStops);
        case PaletteId::CopperIce:
            return std::make_unique<GradientPalette<5>>(kCopperIceStops);
        case PaletteId::HighContrastMono:
            return std::make_unique<GradientPalette<4>>(kHighContrastMonoStops);
        case PaletteId::BlueFire:
            return std::make_unique<GradientPalette<5>>(kBlueFireStops);
    }
    return std::make_unique<GradientPalette<5>>(kAmberGoldStops);
}

DisplayPostProcessor::DisplayPostProcessor(std::shared_ptr<const IAbsorptionModel> absorption)
    : absorption_(std::move(absorption)) {
    if (!absorption_) {
        throw std::invalid_argument("absorption model must not be null");
    }
}

void DisplayPostProcessor::reset_history() noexcept {
    has_history_ = false;
    last_beams_ = 0;
    last_bins_ = 0;
    prev_db_.clear();
    bg_db_.clear();
}

DisplayFrameOutput DisplayPostProcessor::process_frame(const DisplayFrameInput& input) {
    const std::size_t pixels = static_cast<std::size_t>(input.beam_count) * input.range_bins;
    DisplayFrameOutput out;
    out.rgba.resize(pixels * 4);
    out.intensity_u8.resize(pixels);
    out.mti_u8.resize(pixels);
    process_into(input, out.rgba, out.intensity_u8, out.mti_u8);
    return out;
}

void DisplayPostProcessor::process_into(
    const DisplayFrameInput& input,
    std::span<std::uint8_t> out_rgba,
    std::span<std::uint8_t> out_intensity,
    std::span<std::uint8_t> out_mti) {
    const std::size_t beams = input.beam_count;
    const std::size_t bins = input.range_bins;
    const std::size_t pixels = beams * bins;
    if (beams == 0 || bins == 0) {
        throw std::invalid_argument("beam_count and range_bins must be positive");
    }
    if (input.magnitudes.size() < pixels || out_intensity.size() < pixels ||
        out_mti.size() < pixels || out_rgba.size() < pixels * 4) {
        throw std::invalid_argument("buffer size smaller than beam_count * range_bins");
    }
    if (!input.beam_valid.empty() && input.beam_valid.size() < beams) {
        throw std::invalid_argument("beam_valid smaller than beam_count");
    }

    if (!has_history_ || last_beams_ != input.beam_count || last_bins_ != input.range_bins) {
        prev_db_.assign(pixels, 0.0);
        bg_db_.assign(pixels, 0.0);
        last_beams_ = input.beam_count;
        last_bins_ = input.range_bins;
        has_history_ = false;
    }

    const double alpha_db_m = absorption_->db_per_meter(input.water, input.tvg.carrier_hz);
    const double dyn_range = std::max(6.0, input.tvg.dynamic_range_db);
    const double spreading = std::clamp(input.tvg.spreading_factor, 0.0, 40.0);
    const double clutter_k = std::clamp(input.clutter.clutter_suppression, 0.0, 1.0);
    const double bg_alpha = std::clamp(input.clutter.bg_alpha, 0.01, 1.0);
    const auto palette = make_palette(input.palette);

    std::vector<double> tvg_db(bins, 0.0);
    for (std::size_t r = 0; r < bins; ++r) {
        const double range_m = std::max(0.25, input.range_start_m + static_cast<double>(r) * input.range_step_m);
        tvg_db[r] = input.tvg.gain_db + spreading * std::log10(range_m) + 2.0 * alpha_db_m * range_m;
    }

    for (std::size_t b = 0; b < beams; ++b) {
        const bool valid = input.beam_valid.empty() || (input.beam_valid[b] != 0);
        for (std::size_t r = 0; r < bins; ++r) {
            const std::size_t idx = b * bins + r;
            const std::size_t rgba_off = idx * 4;
            if (!valid) {
                // Missing slices must be shown as gaps, never stale data (docs/protocol.md)
                out_intensity[idx] = 0;
                out_mti[idx] = 0;
                out_rgba[rgba_off + 0] = kMissingSliceGap.r;
                out_rgba[rgba_off + 1] = kMissingSliceGap.g;
                out_rgba[rgba_off + 2] = kMissingSliceGap.b;
                out_rgba[rgba_off + 3] = kMissingSliceGap.a;
                continue;
            }

            const double mag = static_cast<double>(input.magnitudes[idx]);
            const double raw_db = 20.0 * std::log10(std::max(1.0, mag));
            const double comp_db = raw_db + tvg_db[r];

            double mti_delta_db = 0.0;
            if (has_history_) {
                mti_delta_db = std::abs(comp_db - prev_db_[idx]);
                bg_db_[idx] = (1.0 - bg_alpha) * bg_db_[idx] + bg_alpha * comp_db;
            } else {
                bg_db_[idx] = comp_db;
            }
            prev_db_[idx] = comp_db;

            const double clutter_excess = std::max(0.0, bg_db_[idx] - input.tvg.noise_floor_db);
            double display_db = comp_db - clutter_k * clutter_excess;

            std::uint8_t mti_val = 0;
            if (mti_delta_db >= input.clutter.mti_threshold_db &&
                comp_db > input.tvg.noise_floor_db + 4.0) {
                mti_val = clamp_u8((mti_delta_db - input.clutter.mti_threshold_db) * (255.0 / 24.0));
            }
            if (input.clutter.mti_enabled) {
                display_db = input.tvg.noise_floor_db + (mti_delta_db / 24.0) * dyn_range;
            }

            const double norm = (display_db - input.tvg.noise_floor_db) / dyn_range;
            const std::uint8_t inten = clamp_u8(norm * 255.0);
            out_intensity[idx] = inten;
            out_mti[idx] = mti_val;

            Rgba8 color = palette->map(inten);
            if (input.clutter.mti_highlight && mti_val > 0) {
                // Blend bright cyan highlight on moving targets for sunlight readability
                const double w = (static_cast<double>(mti_val) / 255.0) * 0.85;
                color.r = clamp_u8(color.r * (1.0 - w) + 20.0 * w);
                color.g = clamp_u8(color.g * (1.0 - w) + 255.0 * w);
                color.b = clamp_u8(color.b * (1.0 - w) + 240.0 * w);
            }
            out_rgba[rgba_off + 0] = color.r;
            out_rgba[rgba_off + 1] = color.g;
            out_rgba[rgba_off + 2] = color.b;
            out_rgba[rgba_off + 3] = color.a;
        }
    }
    has_history_ = true;
}

}  // namespace fls::dsp
