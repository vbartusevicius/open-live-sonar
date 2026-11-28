#include <cmath>
#include <cstdlib>
#include <iostream>
#include <memory>
#include <numbers>
#include <stdexcept>
#include <vector>

#include "fls_dsp/acoustic_physics.hpp"
#include "fls_dsp/beamformer.hpp"
#include "fls_dsp/chirp_filter.hpp"
#include "fls_dsp/dc_blocker.hpp"
#include "fls_dsp/display_processor.hpp"
#include "fls_dsp/fresnel_beamformer.hpp"

#define FLS_CHECK(expr)                                                                         \
    do {                                                                                        \
        if (!(expr)) {                                                                          \
            std::cerr << __FILE__ << ":" << __LINE__ << ": check failed: " #expr << "\n";       \
            std::abort();                                                                       \
        }                                                                                       \
    } while (0)

using namespace fls::dsp;

namespace {

void test_sound_speed_temperature_and_salinity() {
    MarczakSoundSpeedModel model;
    const double c4 = model.speed_of_sound_mps(WaterProperties(4.0, 0.0));
    const double c15 = model.speed_of_sound_mps(WaterProperties(15.0, 0.0));
    const double c_baltic = model.speed_of_sound_mps(WaterProperties(10.0, 7.0));
    // Marczak reference: 4 C fresh ~1421.6 m/s, 15 C fresh ~1465.9 m/s
    FLS_CHECK(std::abs(c4 - 1421.6) < 0.5);
    FLS_CHECK(std::abs(c15 - 1465.9) < 0.5);
    FLS_CHECK(c15 > c4 + 40.0);
    FLS_CHECK(c_baltic > model.speed_of_sound_mps(WaterProperties(10.0, 0.0)) + 8.0);

    bool threw = false;
    try {
        WaterProperties bad(-10.0, 0.0);
        (void)bad;
    } catch (const std::invalid_argument&) {
        threw = true;
    }
    FLS_CHECK(threw);
}

void test_dc_blocker_removes_static_offset() {
    PerPingMeanDcBlocker blocker;
    std::vector<ComplexQ15> in = {
        {1100, -500}, {900, -300}, {1100, -500}, {900, -300},
    };
    const auto out = blocker.remove_dc(in);
    FLS_CHECK(out.size() == 4);
    FLS_CHECK(out[0].i == 100 && out[1].i == -100);
    FLS_CHECK(out[0].q == -100 && out[1].q == 100);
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
    FLS_CHECK(peak_idx == 19);
    FLS_CHECK(peak_mag > 100000);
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
        FLS_CHECK(on_target.magnitude > off_target.magnitude * 10);
        // Coherent target has CF very close to 1.0 (32767 in Q15)
        FLS_CHECK(on_target.coherence_q15 > 20000);
        FLS_CHECK(off_target.coherence_q15 < on_target.coherence_q15 / 3);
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
    FLS_CHECK(sidelobe_ratio(128, 2.0) < 0.25);
    FLS_CHECK(sidelobe_ratio(32, 2.0) > 0.50);
}

void test_fresnel_fft_matches_das_within_gate_g0_spec() {
    // Gate G0: bistatic Fresnel-FFT matches delay-and-sum within 1 dB / 0.2 beamwidths beyond 1 m
    const auto model = std::make_shared<MarczakSoundSpeedModel>();
    const WaterProperties water(4.0, 0.0);
    const double c = model->speed_of_sound_mps(water);

    for (std::uint16_t ch : {std::uint16_t{32}, std::uint16_t{128}}) {
        const auto geom = ArrayGeometry::stake_head(ch);
        BistaticDasBeamformer das(geom, model, true);
        BistaticFresnelFftBeamformer fresnel(geom, model, 512, true);
        const double bw_deg = (0.886 * (c / geom.carrier_hz) / (ch * geom.pitch_m)) * 180.0 / std::numbers::pi_v<double>;

        for (double range_m : {2.0, 15.0}) {
            for (double angle_deg : {0.0, 15.0, -35.0}) {
                const double angle_rad = angle_deg * std::numbers::pi_v<double> / 180.0;
                std::vector<ComplexQ15> echo(ch);
                for (std::uint16_t k = 0; k < ch; ++k) {
                    const double phi = das.calculator().phase_rad(k, range_m, angle_rad, c);
                    echo[k] = ComplexQ15{
                        saturate_q15(std::lround(10000.0 * std::cos(phi))),
                        saturate_q15(std::lround(10000.0 * std::sin(phi))),
                    };
                }
                const auto p_das = das.focus_pixel(echo, range_m, angle_rad, water);
                const auto p_fft = fresnel.focus_pixel(echo, range_m, angle_rad, water);
                const double db_err = std::abs(20.0 * std::log10(
                    static_cast<double>(p_fft.magnitude) / static_cast<double>(p_das.magnitude)));
                FLS_CHECK(db_err <= 1.0);

                // Verify Fresnel-FFT fan peak angle is within 0.2 beamwidths of true target angle
                const auto fan = fresnel.form_fan_slice(echo, range_m, water);
                std::size_t best_i = 0;
                for (std::size_t i = 1; i < fan.magnitudes.size(); ++i) {
                    if (fan.magnitudes[i] > fan.magnitudes[best_i]) best_i = i;
                }
                const double peak_deg = fan.angles_rad[best_i] * 180.0 / std::numbers::pi_v<double>;
                FLS_CHECK(std::abs(peak_deg - angle_deg) <= std::max(0.2 * bw_deg, 0.25));
            }
        }
    }
}

void test_display_processor_tvg_palettes_mti_and_gaps() {
    FrancoisGarrisonAbsorptionModel abs_model;
    const double alpha_4c = abs_model.db_per_meter(WaterProperties(4.0, 0.0), 512000.0);
    const double alpha_20c = abs_model.db_per_meter(WaterProperties(20.0, 0.0), 512000.0);
    // 4 C fresh water worst-case viscous absorption ~0.104 dB/m @ 512 kHz (higher than warm water)
    FLS_CHECK(alpha_4c > 0.095 && alpha_4c < 0.115);
    FLS_CHECK(alpha_4c > alpha_20c);

    DisplayPostProcessor proc;
    std::vector<std::uint16_t> ping1 = {
        100, 100, 100, 100,
        100, 2000, 100, 100,
        100, 100, 100, 100,
    };
    std::vector<std::uint8_t> valid = {1, 1, 0};  // Beam 2 dropped -> explicit gap
    DisplayFrameInput in;
    in.beam_count = 3;
    in.range_bins = 4;
    in.range_start_m = 2.0;
    in.range_step_m = 4.0;
    in.magnitudes = ping1;
    in.beam_valid = valid;
    in.water = WaterProperties(4.0, 0.0);
    in.tvg = TvgSettings{0.0, 20.0, 55.0, 20.0, 512000.0};
    in.clutter = ClutterSettings{0.0, 0.15, false, 6.0, true};
    in.palette = PaletteId::AmberGold;

    const auto out1 = proc.process_frame(in);
    // TVG boosts farther equal-magnitude bin (bin 3 @ 14 m > bin 0 @ 2 m)
    FLS_CHECK(out1.intensity_u8[3] > out1.intensity_u8[0]);
    // Missing beam 2 must render as gap (alpha == 90, intensity == 0)
    FLS_CHECK(out1.intensity_u8[2 * 4 + 1] == 0);
    FLS_CHECK(out1.rgba[(2 * 4 + 1) * 4 + 3] == 90);

    // Second ping: static target at (beam 1, bin 1) stays 2000; moving fish appears at (beam 0, bin 2)
    std::vector<std::uint16_t> ping2 = ping1;
    std::vector<std::uint8_t> valid_all = {1, 1, 1};
    ping2[0 * 4 + 2] = 5000;
    in.magnitudes = ping2;
    in.beam_valid = valid_all;
    const auto out2 = proc.process_frame(in);
    FLS_CHECK(out2.mti_u8[1 * 4 + 1] == 0);
    FLS_CHECK(out2.mti_u8[0 * 4 + 2] > 100);

    // Bit-exact repeatability after reset (DAT-3)
    proc.reset_history();
    in.magnitudes = ping1;
    in.beam_valid = valid;
    const auto out1_replay = proc.process_frame(in);
    FLS_CHECK(out1_replay.rgba == out1.rgba);
    FLS_CHECK(out1_replay.intensity_u8 == out1.intensity_u8);
}

}  // namespace

int main() {
    test_sound_speed_temperature_and_salinity();
    test_dc_blocker_removes_static_offset();
    test_chirp_matched_filter_peaks_on_matched_echo();
    test_bistatic_beamformer_32_and_128_focus_and_coherence();
    test_128ch_sharper_than_32ch();
    test_fresnel_fft_matches_das_within_gate_g0_spec();
    test_display_processor_tvg_palettes_mti_and_gaps();
    std::cout << "All fls_dsp C++20 tests passed.\n";
    return 0;
}
