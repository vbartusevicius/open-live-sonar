#pragma once

#include <cstdint>
#include <span>
#include <vector>

#include "fls_dsp/interfaces.hpp"

namespace fls::dsp {

class FixedPointFirFilter final : public IMatchedFilter {
public:
    explicit FixedPointFirFilter(std::vector<ComplexQ15> taps);

    static FixedPointFirFilter make_cw_boxcar(std::size_t taps);
    static FixedPointFirFilter make_lfm_chirp(
        std::size_t taps,
        double bandwidth_hz,
        double sample_rate_hz);

    [[nodiscard]] std::vector<ComplexQ15> apply(
        std::span<const ComplexQ15> input) const override;
    [[nodiscard]] std::size_t tap_count() const override { return taps_.size(); }
    [[nodiscard]] const std::vector<ComplexQ15>& taps() const noexcept { return taps_; }

private:
    std::vector<ComplexQ15> taps_;
};

}  // namespace fls::dsp
