#include <cassert>
#include <cmath>
#include <iostream>
#include <memory>
#include <numbers>
#include <stdexcept>
#include <vector>

#include "fls_dsp/acoustic_physics.hpp"
#include "fls_dsp/beamformer.hpp"
#include "fls_dsp/chirp_filter.hpp"
#include "fls_dsp/dc_blocker.hpp"

using namespace fls::dsp;

namespace {

void test_sound_speed_temperature_and_salinity() {
    MarczakSoundSpeedModel model;
    const double c4 = model.speed_of_sound_mps(WaterProperties(4.0, 0.0));
    const double c15 = model.speed_of_sound_mps(WaterProperties(15.0, 0.0));
    const double c_baltic = model.speed_of_sound_mps(WaterProperties(10.0, 7.0));
    // Marczak reference: 4 C fresh ~1421.6 m/s, 15 C fresh ~1465.9 m/s
    assert(std::abs(c4 - 1421.6) < 0.5);
    assert(std::abs(c15 - 1465.9) < 0.5);
    assert(c15 > c4 + 40.0);
    assert(c_baltic > model.speed_of_sound_mps(WaterProperties(10.0, 0.0)) + 8.0);

    bool threw = false;
    try {
        WaterProperties bad(-10.0, 0.0);
        (void)bad;
    } catch (const std::invalid_argument&) {
        threw = true;
    }
    assert(threw);
}

void test_dc_blocker_removes_static_offset() {
    PerPingMeanDcBlocker blocker;
    std::vector<ComplexQ15> in = {
        {1100, -500}, {900, -300}, {1100, -500}, {900, -300},
    };
    const auto out = blocker.remove_dc(in);
    assert(out.size() == 4);
    assert(out[0].i == 100 && out[1].i == -100);
    assert(out[0].q == -100 && out[1].q == 100);
}

void test_chirp_matched_filter_peaks_on_matched_echo() {
    const auto fir = FixedPointFirFilter::make_lfm_chirp(16, 16000.0, 32000.0);
    const auto& taps = fir.taps();
    std::vector<ComplexQ15> signal(32, ComplexQ15{0, 0});
    for (std::size_t k = 0; k < taps.size(); ++k) {
        // Input chirp is time-reversed conjugate of matched filter taps
        const auto h = taps[taps.size() - 1 - k];
        signal[4 + k] = ComplexQ15{
            saturate_q15(static_cast<std::int64_t>(h.i) * 8),
            saturate_q15(static_cast<std::int64_t>(-h.q) * 8),
        };
    }
    const auto out = fir.apply(signal);
    std::uint64_t peak_mag = 0;
    std::size_t peak_idx = 0;
    for (std::size_t i = 0; i < out.size(); ++i) {
        const std::uint64_t p = static_cast<std::uint64_t>(
            static_cast<std::int64_t>(out[i].i) * out[i].i +
            static_cast<std::int64_t>(out[i].q) * out[i].q);
        if (p > peak_mag) {
            peak_mag = p;
            peak_idx = i;
        }
    }
    assert(peak_idx == 19);
    assert(peak_mag > 100000);
}

void test_bistatic_beamformer_32_and_128_focus_and_coherence() {
    const auto model = std::make_shared<MarczakSoundSpeedModel>();
    const WaterProperties water(4.0, 0.0);
    const double c = model->speed_of_sound_mps(water);

    for (std::uint16_t ch : {std::uint16_t{32}, std::uint16_t{64}, std::uint16_t{128}}) {
        const auto geom = ArrayGeometry::stake_head(ch);
        BistaticDasBeamformer bf(geom, model, true);
        const double target_range = 15.0;
        const double target_rad = 18.0 * std::numbers::pi_v<double> / 180.0;

        std::vector<ComplexQ15> echo(ch);
        for (std::uint16_t k = 0; k < ch; ++k) {
            const double phi = bf.calculator().phase_rad(k, target_range, target_rad, c);
            echo[k] = ComplexQ15{
                saturate_q15(std::lround(10000.0 * std::cos(phi))),
                saturate_q15(std::lround(10000.0 * std::sin(phi))),
            };
        }

        const auto on_target = bf.focus_pixel(echo, target_range, target_rad, water);
        const auto off_target = bf.focus_pixel(echo, target_range, -20.0 * std::numbers::pi_v<double> / 180.0, water);
        assert(on_target.magnitude > off_target.magnitude * 10);
        // Coherent target has CF very close to 1.0 (32767 in Q15)
        assert(on_target.coherence_q15 > 20000);
        assert(off_target.coherence_q15 < on_target.coherence_q15 / 3);
    }
}

void test_128ch_sharper_than_32ch() {
    const auto model = std::make_shared<MarczakSoundSpeedModel>();
    const WaterProperties water(4.0, 0.0);
    const double c = model->speed_of_sound_mps(water);
    auto sidelobe_ratio = [&](std::uint16_t ch, double offset_deg) {
        BistaticDasBeamformer bf(ArrayGeometry::stake_head(ch), model, true);
        std::vector<ComplexQ15> echo(ch);
        for (std::uint16_t k = 0; k < ch; ++k) {
            const double phi = bf.calculator().phase_rad(k, 15.0, 0.0, c);
            echo[k] = ComplexQ15{
                saturate_q15(std::lround(10000.0 * std::cos(phi))),
                saturate_q15(std::lround(10000.0 * std::sin(phi))),
            };
        }
        const auto peak = bf.focus_pixel(echo, 15.0, 0.0, water).magnitude;
        const auto off = bf.focus_pixel(echo, 15.0, offset_deg * std::numbers::pi_v<double> / 180.0, water).magnitude;
        return static_cast<double>(off) / static_cast<double>(peak);
    };
    // At 2.0 deg off broadside, 128ch (~0.75 deg beam) is far below peak while 32ch (~3 deg beam) is still high
    assert(sidelobe_ratio(128, 2.0) < 0.25);
    assert(sidelobe_ratio(32, 2.0) > 0.50);
}

}  // namespace

int main() {
    test_sound_speed_temperature_and_salinity();
    test_dc_blocker_removes_static_offset();
    test_chirp_matched_filter_peaks_on_matched_echo();
    test_bistatic_beamformer_32_and_128_focus_and_coherence();
    test_128ch_sharper_than_32ch();
    std::cout << "All fls_dsp C++20 tests passed.\n";
    return 0;
}
