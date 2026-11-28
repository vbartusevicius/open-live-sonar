#include "fls_dsp/fresnel_beamformer.hpp"

#include <algorithm>
#include <cmath>
#include <complex>
#include <numbers>
#include <stdexcept>

namespace fls::dsp {

namespace {

constexpr double kTwoPi = 2.0 * std::numbers::pi_v<double>;

bool is_power_of_two(std::size_t n) {
    return n >= 2 && (n & (n - 1)) == 0;
}

void radix2_fft_inplace(std::vector<std::complex<double>>& buf) {
    const std::size_t n = buf.size();
    for (std::size_t i = 1, j = 0; i < n; ++i) {
        std::size_t bit = n >> 1;
        for (; j & bit; bit >>= 1) j ^= bit;
        j ^= bit;
        if (i < j) std::swap(buf[i], buf[j]);
    }
    for (std::size_t len = 2; len <= n; len <<= 1) {
        const double ang = -kTwoPi / static_cast<double>(len);
        const std::complex<double> wlen(std::cos(ang), std::sin(ang));
        for (std::size_t i = 0; i < n; i += len) {
            std::complex<double> w(1.0, 0.0);
            for (std::size_t j = 0; j < len / 2; ++j) {
                const auto u = buf[i + j];
                const auto v = buf[i + j + len / 2] * w;
                buf[i + j] = u + v;
                buf[i + j + len / 2] = u - v;
                w *= wlen;
            }
        }
    }
}

}  // namespace

BistaticFresnelFftBeamformer::BistaticFresnelFftBeamformer(
    ArrayGeometry geometry,
    std::shared_ptr<const ISoundSpeedModel> sound_speed_model,
    std::size_t fft_size,
    bool apply_hann_taper)
    : calc_(geometry),
      sound_speed_model_(std::move(sound_speed_model)),
      fft_size_(fft_size),
      apply_hann_taper_(apply_hann_taper) {
    if (!sound_speed_model_) {
        throw std::invalid_argument("sound_speed_model must not be null");
    }
    if (!is_power_of_two(fft_size_) || fft_size_ < geometry.channels) {
        throw std::invalid_argument("fft_size must be a power of two >= channels");
    }
}

BistaticFresnelFftBeamformer::FanSlice BistaticFresnelFftBeamformer::form_fan_slice(
    std::span<const ComplexQ15> channel_samples,
    double range_m,
    const WaterProperties& water,
    double max_angle_rad) const {
    const auto& g = calc_.geometry();
    if (channel_samples.size() != g.channels) {
        throw std::invalid_argument("channel_samples length must equal geometry channels");
    }
    if (range_m <= 0.0) {
        throw std::invalid_argument("range_m must be positive");
    }
    const double c = sound_speed_model_->speed_of_sound_mps(water);
    const double lambda = c / g.carrier_hz;
    const auto hann = calc_.hann_window_q15();

    std::vector<std::complex<double>> spec(fft_size_, {0.0, 0.0});
    for (std::uint16_t k = 0; k < g.channels; ++k) {
        const double xk = g.element_x_m(k);
        // Quadratic near-field Fresnel focusing phase exp(-j * 2*pi/lambda * x_k^2 / (2R))
        const double phi_quad = (kTwoPi / lambda) * (xk * xk) / (2.0 * range_m);
        const double amp = apply_hann_taper_ ? (static_cast<double>(hann[k]) / 32767.0) : 1.0;
        const std::complex<double> z(static_cast<double>(channel_samples[k].i),
                                     static_cast<double>(channel_samples[k].q));
        const std::complex<double> w(amp * std::cos(-phi_quad), amp * std::sin(-phi_quad));
        spec[k] = z * w;
    }

    // Standard FFT evaluates sum_k x[k] * exp(-j 2*pi k m / N_fft); since arrival phase has -k0 * x_k * sin(theta),
    // steering exp(+j k0 * x_k * sin(theta)) maps sin(theta) = -(m_signed / N_fft) * (lambda / d).
    radix2_fft_inplace(spec);

    FanSlice out;
    const int half = static_cast<int>(fft_size_ / 2);
    for (int m_signed = -half; m_signed < half; ++m_signed) {
        const double u = -static_cast<double>(m_signed) * lambda / (static_cast<double>(fft_size_) * g.pitch_m);
        if (std::abs(u) > std::sin(max_angle_rad)) {
            continue;
        }
        const std::size_t idx = static_cast<std::size_t>((m_signed + static_cast<int>(fft_size_)) % static_cast<int>(fft_size_));
        out.angles_rad.push_back(std::asin(u));
        out.magnitudes.push_back(static_cast<std::uint32_t>(std::floor(std::abs(spec[idx]))));
    }
    // Sort monotonically from -max_angle to +max_angle
    std::reverse(out.angles_rad.begin(), out.angles_rad.end());
    std::reverse(out.magnitudes.begin(), out.magnitudes.end());
    return out;
}

BeamPixel BistaticFresnelFftBeamformer::focus_pixel(
    std::span<const ComplexQ15> channel_samples,
    double range_m,
    double angle_rad,
    const WaterProperties& water) const {
    const auto& g = calc_.geometry();
    if (channel_samples.size() != g.channels) {
        throw std::invalid_argument("channel_samples length must equal geometry channels");
    }
    const double c = sound_speed_model_->speed_of_sound_mps(water);
    const double lambda = c / g.carrier_hz;
    const auto hann = calc_.hann_window_q15();

    std::vector<std::complex<double>> spec(fft_size_, {0.0, 0.0});
    double incoh = 0.0;
    for (std::uint16_t k = 0; k < g.channels; ++k) {
        const double xk = g.element_x_m(k);
        const double phi_quad = (kTwoPi / lambda) * (xk * xk) / (2.0 * range_m);
        const double amp = apply_hann_taper_ ? (static_cast<double>(hann[k]) / 32767.0) : 1.0;
        const std::complex<double> z(static_cast<double>(channel_samples[k].i),
                                     static_cast<double>(channel_samples[k].q));
        const std::complex<double> w(amp * std::cos(-phi_quad), amp * std::sin(-phi_quad));
        const auto prod = z * w;
        spec[k] = prod;
        incoh += std::norm(prod);
    }
    radix2_fft_inplace(spec);

    // Pick nearest FFT spatial-frequency bin to sin(angle_rad)
    const double m_float = -std::sin(angle_rad) * g.pitch_m * static_cast<double>(fft_size_) / lambda;
    const int m_signed = static_cast<int>(std::lround(m_float));
    const std::size_t idx = static_cast<std::size_t>(
        ((m_signed % static_cast<int>(fft_size_)) + static_cast<int>(fft_size_)) % static_cast<int>(fft_size_));
    const auto bin = spec[idx];
    const double coh = std::norm(bin);
    const double denom = incoh * static_cast<double>(g.channels);
    std::uint16_t cf_q15 = 0;
    if (denom > 0.0) {
        cf_q15 = static_cast<std::uint16_t>(std::min(32767.0, std::floor((coh * 32767.0) / denom)));
    }
    return BeamPixel{
        static_cast<std::int32_t>(std::lround(bin.real())),
        static_cast<std::int32_t>(std::lround(bin.imag())),
        static_cast<std::uint32_t>(std::floor(std::abs(bin))),
        cf_q15,
    };
}

std::vector<std::uint32_t> BistaticFresnelFftBeamformer::focus_angles(
    std::span<const ComplexQ15> channel_samples,
    double range_m,
    std::span<const double> angles_rad,
    const WaterProperties& water,
    std::uint8_t window_mode,
    double cf_exponent) const {
    const auto& g = calc_.geometry();
    if (channel_samples.size() != g.channels) {
        throw std::invalid_argument("channel_samples length must equal geometry channels");
    }
    const double c = sound_speed_model_->speed_of_sound_mps(water);
    const double lambda = c / g.carrier_hz;
    const auto hann = calc_.hann_window_q15();

    std::vector<std::complex<double>> spec(fft_size_, {0.0, 0.0});
    double incoh = 0.0;
    double w_sum_sq = 0.0;
    const double n_denom = g.channels > 1 ? static_cast<double>(g.channels - 1) : 1.0;
    for (std::uint16_t k = 0; k < g.channels; ++k) {
        const double xk = g.element_x_m(k);
        const double phi_quad = (kTwoPi / lambda) * (xk * xk) / (2.0 * range_m);
        double amp = 1.0;
        if (apply_hann_taper_) {
            if (window_mode == 0) {
                amp = 1.0;  // Uniform: narrowest mainlobe
            } else if (window_mode == 2) {
                const double u = kTwoPi * static_cast<double>(k) / n_denom;
                amp = std::max(0.0, 0.42 - 0.5 * std::cos(u) + 0.08 * std::cos(2.0 * u));  // Blackman (-58 dB)
            } else {
                amp = static_cast<double>(hann[k]) / 32767.0;  // Hann (-31 dB)
            }
        }
        const std::complex<double> z(static_cast<double>(channel_samples[k].i),
                                     static_cast<double>(channel_samples[k].q));
        const std::complex<double> w(amp * std::cos(-phi_quad), amp * std::sin(-phi_quad));
        const auto prod = z * w;
        spec[k] = prod;
        incoh += std::norm(prod);
        w_sum_sq += amp * amp;
    }
    radix2_fft_inplace(spec);

    std::vector<std::uint32_t> mags(angles_rad.size(), 0);
    const double scale = g.pitch_m * static_cast<double>(fft_size_) / lambda;
    const double cf_p = std::clamp(cf_exponent, 0.0, 2.0);
    const double cf_denom = incoh * std::max(1.0, static_cast<double>(g.channels));
    const double norm_gain = (window_mode == 2 && w_sum_sq > 0.0) ? 1.25 : 1.0;
    for (std::size_t a = 0; a < angles_rad.size(); ++a) {
        const int m_signed = static_cast<int>(std::lround(-std::sin(angles_rad[a]) * scale));
        const std::size_t idx = static_cast<std::size_t>(
            ((m_signed % static_cast<int>(fft_size_)) + static_cast<int>(fft_size_)) % static_cast<int>(fft_size_));
        double mag = std::abs(spec[idx]) * norm_gain;
        if (cf_p > 0.0 && cf_denom > 0.0) {
            // Scale CF for multi-target scenes and keep a floor so structure/schools are never erased
            const double cf = std::clamp((std::norm(spec[idx]) / cf_denom) * 6.0, 0.0, 1.0);
            mag *= (0.35 + 0.65 * std::pow(cf, cf_p));
        }
        mags[a] = static_cast<std::uint32_t>(std::floor(mag));
    }
    return mags;
}

}  // namespace fls::dsp
