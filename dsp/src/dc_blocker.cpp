#include "fls_dsp/dc_blocker.hpp"

#include <cstdint>

namespace fls::dsp {

std::vector<ComplexQ15> PerPingMeanDcBlocker::remove_dc(
    std::span<const ComplexQ15> samples) const {
    std::vector<ComplexQ15> out(samples.size());
    if (samples.empty()) {
        return out;
    }
    std::int64_t acc_i = 0;
    std::int64_t acc_q = 0;
    for (const auto& s : samples) {
        acc_i += s.i;
        acc_q += s.q;
    }
    const auto n = static_cast<std::int64_t>(samples.size());
    const std::int64_t mean_i = acc_i / n;
    const std::int64_t mean_q = acc_q / n;
    for (std::size_t idx = 0; idx < samples.size(); ++idx) {
        out[idx] = ComplexQ15{
            saturate_q15(static_cast<std::int64_t>(samples[idx].i) - mean_i),
            saturate_q15(static_cast<std::int64_t>(samples[idx].q) - mean_q),
        };
    }
    return out;
}

}  // namespace fls::dsp
