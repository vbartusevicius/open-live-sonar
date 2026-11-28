#pragma once

#include <span>
#include <vector>

#include "fls_dsp/interfaces.hpp"

namespace fls::dsp {

// Subtracts per-ping static DC offset (mandatory because ADS131M08 Global-Chop is disabled)
class PerPingMeanDcBlocker final : public IDcBlocker {
public:
    [[nodiscard]] std::vector<ComplexQ15> remove_dc(
        std::span<const ComplexQ15> samples) const override;
};

}  // namespace fls::dsp
