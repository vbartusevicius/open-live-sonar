#include "fls_dsp/beamformer.hpp"

#include <cmath>
#include <stdexcept>

namespace fls::dsp {

namespace {

std::uint32_t integer_sqrt64(std::uint64_t v) {
    return static_cast<std::uint32_t>(std::floor(std::sqrt(static_cast<double>(v))));
}

}  // namespace

BistaticDasBeamformer::BistaticDasBeamformer(
    ArrayGeometry geometry,
    std::shared_ptr<const ISoundSpeedModel> sound_speed_model,
    bool apply_hann_taper)
    : calc_(geometry),
      sound_speed_model_(std::move(sound_speed_model)),
      apply_hann_taper_(apply_hann_taper) {
    if (!sound_speed_model_) {
        throw std::invalid_argument("sound_speed_model must not be null");
    }
}

BeamPixel BistaticDasBeamformer::focus_pixel(
    std::span<const ComplexQ15> channel_samples,
    double range_m,
    double angle_rad,
    const WaterProperties& water) const {
    const std::uint16_t n = calc_.geometry().channels;
    if (channel_samples.size() != n) {
        throw std::invalid_argument("channel_samples length must equal geometry channels");
    }
    const double c = sound_speed_model_->speed_of_sound_mps(water);
    std::vector<ComplexQ15> weights(n);
    for (std::uint16_t k = 0; k < n; ++k) {
        weights[k] = calc_.steering_weight_q15(k, range_m, angle_rad, c, apply_hann_taper_);
    }
    return focus_with_weights(channel_samples, weights);
}

BeamPixel BistaticDasBeamformer::focus_with_weights(
    std::span<const ComplexQ15> channel_samples,
    std::span<const ComplexQ15> weights) const {
    if (channel_samples.size() != weights.size() || channel_samples.empty()) {
        throw std::invalid_argument("samples and weights must be non-empty and equal length");
    }
    std::int64_t sum_i = 0;
    std::int64_t sum_q = 0;
    std::uint64_t incoh_power = 0;
    for (std::size_t k = 0; k < channel_samples.size(); ++k) {
        const ComplexQ15 prod = cmul_q15(channel_samples[k], weights[k]);
        sum_i += prod.i;
        sum_q += prod.q;
        incoh_power += static_cast<std::uint64_t>(static_cast<std::int64_t>(prod.i) * prod.i +
                                                  static_cast<std::int64_t>(prod.q) * prod.q);
    }
    const auto coh_power = static_cast<std::uint64_t>(sum_i * sum_i + sum_q * sum_q);
    const std::uint64_t denom = incoh_power * static_cast<std::uint64_t>(channel_samples.size());
    std::uint16_t cf_q15 = 0;
    if (denom > 0) {
        const std::uint64_t scaled = (coh_power * 32767ULL) / denom;
        cf_q15 = static_cast<std::uint16_t>(std::min<std::uint64_t>(scaled, 32767ULL));
    }
    return BeamPixel{
        static_cast<std::int32_t>(sum_i),
        static_cast<std::int32_t>(sum_q),
        integer_sqrt64(coh_power),
        cf_q15,
    };
}

}  // namespace fls::dsp
