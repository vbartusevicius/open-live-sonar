#pragma once

#include <cstdint>
#include <vector>

#include "fls_dsp/interfaces.hpp"
#include "fls_dsp/types.hpp"

namespace fls::dsp {

// Marczak (1997) 5th-order polynomial for pure fresh water + Leroy salinity correction
class MarczakSoundSpeedModel final : public ISoundSpeedModel {
public:
    [[nodiscard]] double speed_of_sound_mps(const WaterProperties& water) const override;
};

class BistaticGeometryCalculator {
public:
    explicit BistaticGeometryCalculator(ArrayGeometry geometry);

    [[nodiscard]] double bistatic_path_m(std::uint16_t rx_channel, double range_m, double angle_rad) const;
    [[nodiscard]] double phase_rad(
        std::uint16_t rx_channel,
        double range_m,
        double angle_rad,
        double speed_of_sound_mps) const;
    [[nodiscard]] ComplexQ15 steering_weight_q15(
        std::uint16_t rx_channel,
        double range_m,
        double angle_rad,
        double speed_of_sound_mps,
        bool apply_hann) const;
    [[nodiscard]] std::vector<std::uint16_t> hann_window_q15() const;
    [[nodiscard]] const ArrayGeometry& geometry() const noexcept { return geometry_; }

private:
    ArrayGeometry geometry_;
    std::vector<std::uint16_t> hann_q15_;
};

}  // namespace fls::dsp
