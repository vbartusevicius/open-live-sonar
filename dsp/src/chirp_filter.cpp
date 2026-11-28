#include "fls_dsp/chirp_filter.hpp"

#include <cmath>
#include <numbers>
#include <stdexcept>

namespace fls::dsp {

FixedPointFirFilter::FixedPointFirFilter(std::vector<ComplexQ15> taps)
    : taps_(std::move(taps)) {
    if (taps_.empty()) {
        throw std::invalid_argument("FIR filter must have at least one tap");
    }
}

FixedPointFirFilter FixedPointFirFilter::make_cw_boxcar(std::size_t taps) {
    if (taps == 0) {
        throw std::invalid_argument("taps must be positive");
    }
    const auto gain = saturate_q15(32767 / static_cast<std::int64_t>(taps));
    return FixedPointFirFilter(std::vector<ComplexQ15>(taps, ComplexQ15{gain, 0}));
}

FixedPointFirFilter FixedPointFirFilter::make_lfm_chirp(
    std::size_t taps, double bandwidth_hz, double sample_rate_hz) {
    if (taps == 0 || sample_rate_hz <= 0.0 || bandwidth_hz <= 0.0) {
        throw std::invalid_argument("invalid LFM chirp filter parameters");
    }
    const double duration_s = static_cast<double>(taps) / sample_rate_hz;
    const double slope = bandwidth_hz / duration_s;
    const double scale = 32767.0 / static_cast<double>(taps);
    std::vector<ComplexQ15> h(taps);
    for (std::size_t k = 0; k < taps; ++k) {
        // Time-reversed conjugate matched filter for centered baseband LFM sweep
        const double t = (static_cast<double>(taps - 1 - k) - 0.5 * static_cast<double>(taps - 1)) / sample_rate_hz;
        const double phi = -std::numbers::pi_v<double> * slope * t * t;
        h[k] = ComplexQ15{
            saturate_q15(std::lround(scale * std::cos(phi))),
            saturate_q15(std::lround(scale * std::sin(phi))),
        };
    }
    return FixedPointFirFilter(std::move(h));
}

std::vector<ComplexQ15> FixedPointFirFilter::apply(std::span<const ComplexQ15> input) const {
    std::vector<ComplexQ15> out(input.size());
    const std::size_t ntaps = taps_.size();
    for (std::size_t n = 0; n < input.size(); ++n) {
        std::int64_t acc_i = 0;
        std::int64_t acc_q = 0;
        for (std::size_t k = 0; k < ntaps; ++k) {
            if (n >= k) {
                const auto x = input[n - k];
                const auto h = taps_[k];
                acc_i += static_cast<std::int64_t>(x.i) * h.i - static_cast<std::int64_t>(x.q) * h.q;
                acc_q += static_cast<std::int64_t>(x.i) * h.q + static_cast<std::int64_t>(x.q) * h.i;
            }
        }
        out[n] = ComplexQ15{saturate_q15(acc_i >> 15), saturate_q15(acc_q >> 15)};
    }
    return out;
}

}  // namespace fls::dsp
