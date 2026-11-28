#pragma once

#include <cstdint>
#include <span>
#include <vector>

#include "fls_dsp/types.hpp"

namespace fls::dsp {

class ISoundSpeedModel {
public:
    virtual ~ISoundSpeedModel() = default;
    [[nodiscard]] virtual double speed_of_sound_mps(const WaterProperties& water) const = 0;
};

class IDcBlocker {
public:
    virtual ~IDcBlocker() = default;
    [[nodiscard]] virtual std::vector<ComplexQ15> remove_dc(
        std::span<const ComplexQ15> samples) const = 0;
};

class IMatchedFilter {
public:
    virtual ~IMatchedFilter() = default;
    [[nodiscard]] virtual std::vector<ComplexQ15> apply(
        std::span<const ComplexQ15> input) const = 0;
    [[nodiscard]] virtual std::size_t tap_count() const = 0;
};

class IBeamformer {
public:
    virtual ~IBeamformer() = default;
    [[nodiscard]] virtual BeamPixel focus_pixel(
        std::span<const ComplexQ15> channel_samples,
        double range_m,
        double angle_rad,
        const WaterProperties& water) const = 0;
};

}  // namespace fls::dsp
