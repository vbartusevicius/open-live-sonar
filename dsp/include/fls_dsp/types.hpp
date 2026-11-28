#pragma once

#include <algorithm>
#include <cstdint>
#include <stdexcept>
#include <vector>

namespace fls::dsp {

struct ComplexQ15 {
    int16_t i{0};
    int16_t q{0};

    constexpr bool operator==(const ComplexQ15&) const = default;
};

struct ComplexF32 {
    float i{0.0f};
    float q{0.0f};
};

struct WaterProperties {
    double temperature_c;
    double salinity_psu;

    WaterProperties(double temp_c, double sal_psu = 0.0)
        : temperature_c(temp_c), salinity_psu(sal_psu) {
        if (temp_c < -2.5 || temp_c > 40.0) {
            throw std::invalid_argument("water temperature out of physical range [-2.5, 40.0] C");
        }
        if (sal_psu < 0.0 || sal_psu > 45.0) {
            throw std::invalid_argument("salinity out of physical range [0, 45] PSU");
        }
    }
};

struct ArrayGeometry {
    std::uint16_t channels;
    double pitch_m;
    double tx_offset_x_m;
    double carrier_hz;
    double sample_rate_hz;

    ArrayGeometry(std::uint16_t ch, double pitch, double tx_x, double f0_hz, double fs_hz)
        : channels(ch),
          pitch_m(pitch),
          tx_offset_x_m(tx_x),
          carrier_hz(f0_hz),
          sample_rate_hz(fs_hz) {
        if (ch == 0 || (ch % 32) != 0 || ch > 128) {
            throw std::invalid_argument("channels must be 32, 64, 96, or 128");
        }
        if (pitch <= 0.0 || f0_hz <= 0.0 || fs_hz <= 0.0) {
            throw std::invalid_argument("pitch, carrier_hz, and sample_rate_hz must be positive");
        }
    }

    static ArrayGeometry stake_head(std::uint16_t channels) {
        // Matches mechanical/fls_mech/params.py v2-1row-120deg baseline (1.49 mm pitch, 512 kHz, 32 kSPS)
        const double array_w = static_cast<double>(channels) * 0.00149;
        const double tx_x = array_w * 0.5 + 0.0145;
        return ArrayGeometry(channels, 0.00149, tx_x, 512000.0, 32000.0);
    }

    [[nodiscard]] double element_x_m(std::uint16_t idx) const {
        const double center = 0.5 * static_cast<double>(channels - 1);
        return (static_cast<double>(idx) - center) * pitch_m;
    }
};

struct BeamPixel {
    std::int32_t sum_i{0};
    std::int32_t sum_q{0};
    std::uint32_t magnitude{0};
    std::uint16_t coherence_q15{0};
};

inline int16_t saturate_q15(std::int64_t val) {
    return static_cast<int16_t>(std::clamp<std::int64_t>(val, -32768, 32767));
}

inline ComplexQ15 cmul_q15(ComplexQ15 a, ComplexQ15 b) {
    // Matches FPGA MULT18X18D Q1.15 complex multiply with arithmetic right shift by 15
    const std::int64_t re = (static_cast<std::int64_t>(a.i) * b.i -
                             static_cast<std::int64_t>(a.q) * b.q) >> 15;
    const std::int64_t im = (static_cast<std::int64_t>(a.i) * b.q +
                             static_cast<std::int64_t>(a.q) * b.i) >> 15;
    return ComplexQ15{saturate_q15(re), saturate_q15(im)};
}

}  // namespace fls::dsp
