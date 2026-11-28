#pragma once

#include <array>
#include <cstddef>
#include <cstdint>
#include <memory>
#include <span>
#include <vector>

#include "fls_dsp/types.hpp"

namespace fls::dsp {

enum class PaletteId : std::uint8_t {
    AmberGold = 0,
    CopperIce = 1,
    HighContrastMono = 2,
    BlueFire = 3,
};

struct Rgba8 {
    std::uint8_t r{0};
    std::uint8_t g{0};
    std::uint8_t b{0};
    std::uint8_t a{255};
};

struct TvgSettings {
    double gain_db{0.0};
    double spreading_factor{20.0};
    double dynamic_range_db{55.0};
    double noise_floor_db{18.0};
    double carrier_hz{512000.0};
};

struct ClutterSettings {
    double clutter_suppression{0.35};
    double bg_alpha{0.12};
    bool mti_enabled{false};
    double mti_threshold_db{6.0};
    bool mti_highlight{true};
};

class IColorPalette {
public:
    virtual ~IColorPalette() = default;
    [[nodiscard]] virtual Rgba8 map(std::uint8_t intensity) const = 0;
};

class IAbsorptionModel {
public:
    virtual ~IAbsorptionModel() = default;
    [[nodiscard]] virtual double db_per_meter(const WaterProperties& water, double freq_hz) const = 0;
};

class FrancoisGarrisonAbsorptionModel final : public IAbsorptionModel {
public:
    [[nodiscard]] double db_per_meter(const WaterProperties& water, double freq_hz) const override;
};

[[nodiscard]] std::unique_ptr<IColorPalette> make_palette(PaletteId id);

struct DisplayFrameInput {
    std::uint32_t beam_count{0};
    std::uint32_t range_bins{0};
    double range_start_m{1.0};
    double range_step_m{0.25};
    std::span<const std::uint16_t> magnitudes;
    std::span<const std::uint8_t> beam_valid;
    WaterProperties water{4.0, 0.0};
    TvgSettings tvg{};
    ClutterSettings clutter{};
    PaletteId palette{PaletteId::AmberGold};
};

struct DisplayFrameOutput {
    std::vector<std::uint8_t> rgba;
    std::vector<std::uint8_t> intensity_u8;
    std::vector<std::uint8_t> mti_u8;
};

class DisplayPostProcessor {
public:
    explicit DisplayPostProcessor(
        std::shared_ptr<const IAbsorptionModel> absorption =
            std::make_shared<FrancoisGarrisonAbsorptionModel>());

    void reset_history() noexcept;

    [[nodiscard]] DisplayFrameOutput process_frame(const DisplayFrameInput& input);

    void process_into(
        const DisplayFrameInput& input,
        std::span<std::uint8_t> out_rgba,
        std::span<std::uint8_t> out_intensity,
        std::span<std::uint8_t> out_mti);

private:
    std::shared_ptr<const IAbsorptionModel> absorption_;
    std::uint32_t last_beams_{0};
    std::uint32_t last_bins_{0};
    bool has_history_{false};
    std::vector<double> prev_db_;
    std::vector<double> bg_db_;
};

}  // namespace fls::dsp
