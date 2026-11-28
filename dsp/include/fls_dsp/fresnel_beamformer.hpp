#pragma once

#include <memory>
#include <span>
#include <vector>

#include "fls_dsp/acoustic_physics.hpp"
#include "fls_dsp/interfaces.hpp"

namespace fls::dsp {

// Near-field bistatic Fresnel-FFT beamformer: applies quadratic range focusing + Hann taper,
// then evaluates all azimuths simultaneously with one radix-2 FFT (Gate G0: <=1 dB / <=0.2 BW vs DAS >1 m).
class BistaticFresnelFftBeamformer final : public IBeamformer {
public:
    BistaticFresnelFftBeamformer(
        ArrayGeometry geometry,
        std::shared_ptr<const ISoundSpeedModel> sound_speed_model,
        std::size_t fft_size = 512,
        bool apply_hann_taper = true);

    [[nodiscard]] BeamPixel focus_pixel(
        std::span<const ComplexQ15> channel_samples,
        double range_m,
        double angle_rad,
        const WaterProperties& water) const override;

    // Forms all angles simultaneously for one range bin (returns magnitudes & angles in rad)
    struct FanSlice {
        std::vector<double> angles_rad;
        std::vector<std::uint32_t> magnitudes;
    };

    [[nodiscard]] FanSlice form_fan_slice(
        std::span<const ComplexQ15> channel_samples,
        double range_m,
        const WaterProperties& water,
        double max_angle_rad = 1.0471975512) const;  // +/-60 deg (120 deg sector)

    [[nodiscard]] std::vector<std::uint32_t> focus_angles(
        std::span<const ComplexQ15> channel_samples,
        double range_m,
        std::span<const double> angles_rad,
        const WaterProperties& water,
        std::uint8_t window_mode = 1,
        double cf_exponent = 0.0) const;

    [[nodiscard]] std::size_t fft_size() const noexcept { return fft_size_; }

private:
    BistaticGeometryCalculator calc_;
    std::shared_ptr<const ISoundSpeedModel> sound_speed_model_;
    std::size_t fft_size_;
    bool apply_hann_taper_;
};

}  // namespace fls::dsp
