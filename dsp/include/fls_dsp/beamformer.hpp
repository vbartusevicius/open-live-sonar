#pragma once

#include <memory>
#include <span>
#include <vector>

#include "fls_dsp/acoustic_physics.hpp"
#include "fls_dsp/interfaces.hpp"

namespace fls::dsp {

class BistaticDasBeamformer final : public IBeamformer {
public:
    BistaticDasBeamformer(
        ArrayGeometry geometry,
        std::shared_ptr<const ISoundSpeedModel> sound_speed_model,
        bool apply_hann_taper = true);

    [[nodiscard]] BeamPixel focus_pixel(
        std::span<const ComplexQ15> channel_samples,
        double range_m,
        double angle_rad,
        const WaterProperties& water) const override;

    [[nodiscard]] BeamPixel focus_with_weights(
        std::span<const ComplexQ15> channel_samples,
        std::span<const ComplexQ15> weights) const;

    [[nodiscard]] const BistaticGeometryCalculator& calculator() const noexcept { return calc_; }

private:
    BistaticGeometryCalculator calc_;
    std::shared_ptr<const ISoundSpeedModel> sound_speed_model_;
    bool apply_hann_taper_;
};

}  // namespace fls::dsp
