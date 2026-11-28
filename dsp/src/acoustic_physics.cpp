#include "fls_dsp/acoustic_physics.hpp"

#include <cmath>
#include <numbers>
#include <stdexcept>

namespace fls::dsp {

namespace {

constexpr double kTwoPi = 2.0 * std::numbers::pi_v<double>;

}  // namespace

double MarczakSoundSpeedModel::speed_of_sound_mps(const WaterProperties& water) const {
    const double t = water.temperature_c;
    // Marczak (1997) polynomial for pure water (0..95 C)
    const double c_fresh =
        1.40238744e3 +
        5.03821344 * t -
        5.80539349e-2 * t * t +
        3.34000870e-4 * t * t * t -
        1.47800417e-6 * t * t * t * t +
        3.14643091e-9 * t * t * t * t * t;
    // First-order salinity correction (UNESCO/Leroy linear term)
    const double c_sal = (1.340 - 0.01025 * t) * water.salinity_psu;
    return c_fresh + c_sal;
}

BistaticGeometryCalculator::BistaticGeometryCalculator(ArrayGeometry geometry)
    : geometry_(geometry), hann_q15_(geometry.channels, 0) {
    const std::uint16_t n = geometry_.channels;
    for (std::uint16_t k = 0; k < n; ++k) {
        const double w = (n > 1)
            ? 0.5 * (1.0 - std::cos(kTwoPi * static_cast<double>(k) / static_cast<double>(n - 1)))
            : 1.0;
        hann_q15_[k] = static_cast<std::uint16_t>(std::lround(w * 32767.0));
    }
}

double BistaticGeometryCalculator::bistatic_path_m(
    std::uint16_t rx_channel, double range_m, double angle_rad) const {
    if (rx_channel >= geometry_.channels) {
        throw std::out_of_range("rx_channel out of range");
    }
    if (range_m <= 0.0) {
        throw std::invalid_argument("range_m must be positive");
    }
    const double px = range_m * std::sin(angle_rad);
    const double pz = range_m * std::cos(angle_rad);
    const double d_tx = std::hypot(px - geometry_.tx_offset_x_m, pz);
    const double d_rx = std::hypot(px - geometry_.element_x_m(rx_channel), pz);
    return d_tx + d_rx;
}

double BistaticGeometryCalculator::phase_rad(
    std::uint16_t rx_channel,
    double range_m,
    double angle_rad,
    double speed_of_sound_mps) const {
    const double path = bistatic_path_m(rx_channel, range_m, angle_rad);
    const double ref_path = 2.0 * range_m;
    return kTwoPi * geometry_.carrier_hz * (path - ref_path) / speed_of_sound_mps;
}

ComplexQ15 BistaticGeometryCalculator::steering_weight_q15(
    std::uint16_t rx_channel,
    double range_m,
    double angle_rad,
    double speed_of_sound_mps,
    bool apply_hann) const {
    const double phi = phase_rad(rx_channel, range_m, angle_rad, speed_of_sound_mps);
    const double amp = apply_hann ? (static_cast<double>(hann_q15_[rx_channel]) / 32767.0) : 1.0;
    // Conjugate steering weight exp(-j*phi) removes the bistatic arrival phase
    const auto wi = static_cast<std::int64_t>(std::lround(amp * std::cos(-phi) * 32767.0));
    const auto wq = static_cast<std::int64_t>(std::lround(amp * std::sin(-phi) * 32767.0));
    return ComplexQ15{saturate_q15(wi), saturate_q15(wq)};
}

std::vector<std::uint16_t> BistaticGeometryCalculator::hann_window_q15() const {
    return hann_q15_;
}

}  // namespace fls::dsp
