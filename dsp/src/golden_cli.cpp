#include <cmath>
#include <cstdint>
#include <iostream>
#include <memory>
#include <numbers>
#include <string>
#include <vector>

#include "fls_dsp/acoustic_physics.hpp"
#include "fls_dsp/beamformer.hpp"
#include "fls_dsp/chirp_filter.hpp"
#include "fls_dsp/dc_blocker.hpp"

namespace {

void emit_complex_array(const std::vector<fls::dsp::ComplexQ15>& v) {
    std::cout << "[";
    for (std::size_t i = 0; i < v.size(); ++i) {
        if (i > 0) std::cout << ",";
        std::cout << "[" << v[i].i << "," << v[i].q << "]";
    }
    std::cout << "]";
}

}  // namespace

int main(int argc, char** argv) {
    std::uint16_t channels = 32;
    double range_m = 15.0;
    double angle_deg = 12.0;
    double temp_c = 4.0;
    for (int i = 1; i + 1 < argc; i += 2) {
        const std::string key = argv[i];
        const double val = std::stod(argv[i + 1]);
        if (key == "--channels") channels = static_cast<std::uint16_t>(val);
        else if (key == "--range") range_m = val;
        else if (key == "--angle-deg") angle_deg = val;
        else if (key == "--temp-c") temp_c = val;
    }

    const auto geom = fls::dsp::ArrayGeometry::stake_head(channels);
    const fls::dsp::WaterProperties water(temp_c, 0.0);
    const auto sound_model = std::make_shared<fls::dsp::MarczakSoundSpeedModel>();
    const fls::dsp::BistaticDasBeamformer bf(geom, sound_model, true);
    const double c = sound_model->speed_of_sound_mps(water);
    const double angle_rad = angle_deg * std::numbers::pi_v<double> / 180.0;

    std::vector<fls::dsp::ComplexQ15> samples(channels);
    std::vector<fls::dsp::ComplexQ15> weights(channels);
    for (std::uint16_t ch = 0; ch < channels; ++ch) {
        const double phi = bf.calculator().phase_rad(ch, range_m, angle_rad, c);
        samples[ch] = fls::dsp::ComplexQ15{
            fls::dsp::saturate_q15(std::lround(12000.0 * std::cos(phi))),
            fls::dsp::saturate_q15(std::lround(12000.0 * std::sin(phi))),
        };
        weights[ch] = bf.calculator().steering_weight_q15(ch, range_m, angle_rad, c, true);
    }
    const auto px = bf.focus_with_weights(samples, weights);

    // 8-tap matched filter golden sequence for FPGA FIR verification
    const auto fir = fls::dsp::FixedPointFirFilter::make_lfm_chirp(8, 16000.0, 32000.0);
    std::vector<fls::dsp::ComplexQ15> fir_in(16);
    for (std::size_t n = 0; n < fir_in.size(); ++n) {
        fir_in[n] = fls::dsp::ComplexQ15{
            static_cast<int16_t>(n < 8 ? (4000 + 500 * static_cast<int>(n)) : -2000),
            static_cast<int16_t>(n < 8 ? (-3000 + 300 * static_cast<int>(n)) : 1500),
        };
    }
    const auto fir_out = fir.apply(fir_in);

    std::cout << "{";
    std::cout << "\"channels\":" << channels << ",";
    std::cout << "\"sound_speed_mps\":" << c << ",";
    std::cout << "\"samples\":"; emit_complex_array(samples); std::cout << ",";
    std::cout << "\"weights\":"; emit_complex_array(weights); std::cout << ",";
    std::cout << "\"beam\":{\"sum_i\":" << px.sum_i
              << ",\"sum_q\":" << px.sum_q
              << ",\"magnitude\":" << px.magnitude
              << ",\"coherence_q15\":" << px.coherence_q15 << "},";
    std::cout << "\"fir_taps\":"; emit_complex_array(fir.taps()); std::cout << ",";
    std::cout << "\"fir_in\":"; emit_complex_array(fir_in); std::cout << ",";
    std::cout << "\"fir_out\":"; emit_complex_array(fir_out);
    std::cout << "}\n";
    return 0;
}
