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

// Authentic marine live-sonar palettes (deep obsidian water -> vibrant midtones -> hot white cores)
constexpr std::array<ColorStop, 6> kAmberGoldStops{{
    {0, 3, 6, 12},
    {38, 28, 12, 4},
    {98, 128, 44, 6},
    {165, 232, 124, 14},
    {220, 255, 214, 72},
    {255, 255, 253, 236},
}};

constexpr std::array<ColorStop, 6> kBlackEmeraldStops{{
    {0, 2, 7, 10},
    {40, 5, 36, 26},
    {105, 10, 114, 64},
    {172, 48, 206, 92},
    {224, 182, 252, 86},
    {255, 246, 255, 236},
}};

constexpr std::array<ColorStop, 6> kLavaStops{{
    {0, 4, 4, 14},
    {42, 44, 8, 38},
    {108, 152, 18, 24},
    {176, 238, 92, 14},
    {226, 255, 206, 52},
    {255, 255, 254, 232},
}};

constexpr std::array<ColorStop, 6> kAquaStops{{
    {0, 3, 8, 18},
    {44, 10, 42, 102},
    {112, 14, 128, 186},
    {178, 56, 216, 224},
    {226, 246, 234, 92},
    {255, 255, 255, 244},
}};

constexpr std::array<ColorStop, 5> kHighContrastMonoStops{{
    {0, 0, 0, 0},
    {64, 52, 52, 52},
    {140, 142, 142, 142},
    {210, 224, 224, 224},
    {255, 255, 255, 255},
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
            return std::make_unique<GradientPalette<6>>(kAmberGoldStops);
        case PaletteId::BlackEmerald:
            return std::make_unique<GradientPalette<6>>(kBlackEmeraldStops);
        case PaletteId::Lava:
            return std::make_unique<GradientPalette<6>>(kLavaStops);
        case PaletteId::Aqua:
            return std::make_unique<GradientPalette<6>>(kAquaStops);
        case PaletteId::HighContrastMono:
            return std::make_unique<GradientPalette<5>>(kHighContrastMonoStops);
    }
    return std::make_unique<GradientPalette<6>>(kAmberGoldStops);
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
    trail_norm_.clear();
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
        trail_norm_.assign(pixels, 0.0);
        last_beams_ = input.beam_count;
        last_bins_ = input.range_bins;
        has_history_ = false;
    }

    const double alpha_db_m = absorption_->db_per_meter(input.water, input.tvg.carrier_hz);
    const double dyn_range = std::max(6.0, input.tvg.dynamic_range_db);
    const double spreading = std::clamp(input.tvg.spreading_factor, 0.0, 40.0);
    const double color_gain = std::clamp(input.tvg.color_gain, 0.25, 2.5);
    const double color_limit = std::clamp(input.tvg.color_limit, 0.0, 0.90);
    const double clutter_k = std::clamp(input.clutter.clutter_suppression, 0.0, 1.0);
    const double bg_alpha = std::clamp(input.clutter.bg_alpha, 0.01, 1.0);
    const double trail_decay = std::clamp(input.clutter.trails_decay, 0.0, 0.94);
    const std::uint8_t nr_level = std::min<std::uint8_t>(3, input.clutter.noise_reject);
    const auto palette = make_palette(input.palette);

    std::vector<double> tvg_db(bins, 0.0);
    for (std::size_t r = 0; r < bins; ++r) {
        const double range_m = std::max(0.25, input.range_start_m + static_cast<double>(r) * input.range_step_m);
        tvg_db[r] = input.tvg.gain_db + spreading * std::log10(range_m) + 2.0 * alpha_db_m * range_m;
    }

    std::vector<double> raw_norm(pixels, 0.0);
    for (std::size_t b = 0; b < beams; ++b) {
        const bool valid = input.beam_valid.empty() || (input.beam_valid[b] != 0);
        for (std::size_t r = 0; r < bins; ++r) {
            const std::size_t idx = b * bins + r;
            if (!valid) {
                out_mti[idx] = 0;
                continue;
            }
            const double mag = static_cast<double>(input.magnitudes[idx]);
            const double comp_db = 20.0 * std::log10(std::max(1.0, mag)) + tvg_db[r];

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
            out_mti[idx] = mti_val;
            if (input.clutter.mti_enabled) {
                display_db = input.tvg.noise_floor_db + (mti_delta_db / 24.0) * dyn_range;
            }

            double norm = std::clamp((display_db - input.tvg.noise_floor_db) / dyn_range, 0.0, 1.0);
            if (norm <= color_limit) {
                norm = 0.0;
            } else if (color_limit > 0.0) {
                norm = (norm - color_limit) / (1.0 - color_limit);
            }
            // Color Gain contrast curve (>1 boosts midtones & separation like Garmin Color Gain)
            if (norm > 0.0 && color_gain != 1.0) {
                norm = std::clamp(std::pow(norm, 1.0 / color_gain), 0.0, 1.0);
            }
            raw_norm[idx] = norm;
        }
    }

    // 3x3 neighborhood Noise Reject despeckle (suppresses isolated single-pixel receiver spikes)
    const double nr_blend = nr_level == 0 ? 0.0 : (nr_level == 1 ? 0.30 : (nr_level == 2 ? 0.55 : 0.78));
    const double nr_gate = nr_level == 1 ? 0.06 : (nr_level == 2 ? 0.11 : 0.16);

    for (std::size_t b = 0; b < beams; ++b) {
        const bool valid = input.beam_valid.empty() || (input.beam_valid[b] != 0);
        for (std::size_t r = 0; r < bins; ++r) {
            const std::size_t idx = b * bins + r;
            const std::size_t rgba_off = idx * 4;
            if (!valid) {
                out_intensity[idx] = 0;
                out_rgba[rgba_off + 0] = kMissingSliceGap.r;
                out_rgba[rgba_off + 1] = kMissingSliceGap.g;
                out_rgba[rgba_off + 2] = kMissingSliceGap.b;
                out_rgba[rgba_off + 3] = kMissingSliceGap.a;
                continue;
            }

            double norm = raw_norm[idx];
            if (nr_level > 0 && beams >= 3 && bins >= 3 && norm > 0.0) {
                const std::size_t b0 = b > 0 ? b - 1 : 0;
                const std::size_t b1 = b + 1 < beams ? b + 1 : beams - 1;
                const std::size_t r0 = r > 0 ? r - 1 : 0;
                const std::size_t r1 = r + 1 < bins ? r + 1 : bins - 1;
                const double neigh =
                    0.25 * (raw_norm[b0 * bins + r] + raw_norm[b1 * bins + r] +
                            raw_norm[b * bins + r0] + raw_norm[b * bins + r1]);
                if (neigh < nr_gate && norm < 0.55) {
                    norm *= (1.0 - nr_blend);
                }
            }

            // LiveScope Trails persistence (peak-hold exponential decay for swimming fish & lures)
            if (trail_decay > 0.0) {
                const double decayed = trail_norm_[idx] * trail_decay;
                const double combined = std::max(norm, decayed * 0.85);
                trail_norm_[idx] = std::max(norm, decayed);
                norm = combined;
            } else {
                trail_norm_[idx] = 0.0;
            }

            const std::uint8_t inten = clamp_u8(norm * 255.0);
            out_intensity[idx] = inten;

            Rgba8 color = palette->map(inten);
            if (input.clutter.mti_highlight && out_mti[idx] > 0) {
                const double w = (static_cast<double>(out_mti[idx]) / 255.0) * 0.72;
                color.r = clamp_u8(color.r * (1.0 - w) + 28.0 * w);
                color.g = clamp_u8(color.g * (1.0 - w) + 245.0 * w);
                color.b = clamp_u8(color.b * (1.0 - w) + 255.0 * w);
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
