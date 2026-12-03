#include <cmath>
#include <cstdlib>
#include <iostream>
#include <memory>
#include <numbers>
#include <vector>

#include "fls_dsp/acoustic_physics.hpp"
#include "fls_dsp/mimo_fdm.hpp"

#define FLS_CHECK(expr)                                                                         \
    do {                                                                                        \
        if (!(expr)) {                                                                          \
            std::cerr << __FILE__ << ":" << __LINE__ << ": check failed: " #expr << "\n";       \
            std::abort();                                                                       \
        }                                                                                       \
    } while (0)

using namespace fls::dsp;

namespace {

constexpr double kPi = std::numbers::pi_v<double>;
constexpr double kTwoPi = 2.0 * kPi;
constexpr double kDegToRad = kPi / 180.0;

std::vector<ComplexF32> synth_point(
    const WidebandFdmMimoBeamformer& bf,
    double range_m,
    double az_rad,
    double el_rad,
    double c_mps,
    double amp = 1.0,
    double doppler_v_mps = 0.0,
    double time_s = 0.0,
    double freq_offset_hz = 0.0,
    double ref_range_m = -1.0) {
    const auto& cfg = bf.config();
    const double r_ref = (ref_range_m > 0.0) ? ref_range_m : range_m;
    std::vector<ComplexF32> out(cfg.tx_count() * cfg.rx_channels);
    for (std::size_t m = 0; m < cfg.tx_count(); ++m) {
        const double f_m = cfg.tx_elements[m].center_hz + freq_offset_hz;
        const double k_m = kTwoPi * f_m / c_mps;
        const double phi_dop = (4.0 * kPi * f_m * doppler_v_mps * time_s) / c_mps;
        for (std::uint16_t k = 0; k < cfg.rx_channels; ++k) {
            const double path = bf.bistatic_path_3d_m(m, k, range_m, az_rad, el_rad);
            const double phi = k_m * (path - 2.0 * r_ref) + phi_dop;
            out[m * cfg.rx_channels + k] = ComplexF32{
                static_cast<float>(amp * std::cos(phi)),
                static_cast<float>(amp * std::sin(phi)),
            };
        }
    }
    return out;
}

void test_4x64_beamwidth_and_sidelobes() {
    const auto model = std::make_shared<MarczakSoundSpeedModel>();
    const WaterProperties water(4.0, 0.0);
    const double c = model->speed_of_sound_mps(water);
    const auto cfg = MimoArrayConfig::corner_symmetric_4x64();

    // Uniform taper: check -3 dB beamwidth (~0.64 deg at 597.5 kHz, 190.7 mm virtual aperture)
    WidebandFdmMimoBeamformer bf_uni(cfg, model, false);
    const auto echo = synth_point(bf_uni, 20.0, 0.0, 0.0, c);
    std::vector<double> az;
    for (int i = -200; i <= 200; ++i) az.push_back((i * 0.025) * kDegToRad);  // +-5 deg @ 0.025 deg
    const auto slice_u = bf_uni.focus_azimuth_slice(echo, 20.0, az, water);
    const float peak_u = slice_u[200].magnitude;
    FLS_CHECK(peak_u > 0.99f);
    FLS_CHECK(slice_u[200].coherence > 0.99f);

    double bw_deg = 0.0;
    for (int i = 200; i <= 400; ++i) {
        if (slice_u[static_cast<std::size_t>(i)].magnitude < peak_u * 0.7071f) {
            bw_deg = 2.0 * (i - 200) * 0.025;
            break;
        }
    }
    // 128 virtual elements @ 1.49 mm, 597.5 kHz, 4 C: 0.886*2.38/190.7 = 0.63 deg
    FLS_CHECK(bw_deg > 0.50 && bw_deg < 0.80);

    // Hann taper: peak sidelobe outside +-1.5 deg must be <= -26 dB
    WidebandFdmMimoBeamformer bf_hann(cfg, model, true);
    const auto slice_h = bf_hann.focus_azimuth_slice(echo, 20.0, az, water);
    const float peak_h = slice_h[200].magnitude;
    float max_sl = 0.0f;
    for (std::size_t i = 0; i < az.size(); ++i) {
        if (std::abs(az[i]) >= 1.5 * kDegToRad) {
            max_sl = std::max(max_sl, slice_h[i].magnitude);
        }
    }
    const double psl_db = 20.0 * std::log10(max_sl / peak_h);
    FLS_CHECK(psl_db <= -26.0);
}

void test_post_mti_3d_depth_and_unwrapping_modes() {
    const auto model = std::make_shared<MarczakSoundSpeedModel>();
    const WaterProperties water(4.0, 0.0);
    const double c = model->speed_of_sound_mps(water);
    const double range_m = 20.0;
    const double az_rad = 10.0 * kDegToRad;
    const double head_depth = 0.75;
    const double pri_s = 0.030;

    // Stationary boulder at bottom (+1.25 deg -> z = 1.19 m) + moving salmon above it (-1.15 deg -> z = 0.35 m)
    // Note: -1.15 deg is OUTSIDE the +-0.85 deg B_y = 80 mm unambiguous wrap boundary!
    const double fish_el = -1.15 * kDegToRad;
    const double boulder_el = +1.25 * kDegToRad;
    const double true_fish_z = head_depth + range_m * std::sin(fish_el);
    const double subbin_dr = 0.0012;  // 1.2 mm sub-bin range offset

    for (bool use_5tx : {false, true}) {
        const auto cfg = use_5tx ? MimoArrayConfig::vernier_5x64() : MimoArrayConfig::corner_symmetric_4x64();
        WidebandFdmMimoBeamformer bf(cfg, model, true);
        MimoDepthEstimator est(cfg, model);
        const double split_hz = 0.5 * cfg.tx_elements[0].bandwidth_hz;

        auto make_ping = [&](double t_s, double f_off) {
            auto b = synth_point(bf, range_m + subbin_dr, az_rad, boulder_el, c, 8.0, 0.0, t_s, f_off, range_m);
            auto f = synth_point(bf, range_m + subbin_dr, az_rad, fish_el, c, 1.0, 0.45, t_s, f_off, range_m);
            for (std::size_t i = 0; i < b.size(); ++i) {
                b[i].i += f[i].i;
                b[i].q += f[i].q;
            }
            return bf.focus_pixel(b, range_m, az_rad, water, 0.0, f_off).per_tx;
        };

        const auto p0 = make_ping(0.0, 0.0);
        const auto p1 = make_ping(pri_s, 0.0);
        const auto p0_lo = make_ping(0.0, -0.5 * split_hz);
        const auto p1_lo = make_ping(pri_s, -0.5 * split_hz);
        const auto p0_hi = make_ping(0.0, +0.5 * split_hz);
        const auto p1_hi = make_ping(pri_s, +0.5 * split_hz);

        const auto mti = est.subtract_mti_compensated(p1, p0, 0.45, pri_s, water, 0.0);
        const auto mti_lo = est.subtract_mti_compensated(p1_lo, p0_lo, 0.45, pri_s, water, -0.5 * split_hz);
        const auto mti_hi = est.subtract_mti_compensated(p1_hi, p0_hi, 0.45, pri_s, water, +0.5 * split_hz);

        // Direct 80 mm wraps at -1.15 deg (|err| > 0.4 m)
        const auto d_direct = est.estimate_elevation(mti, range_m, water, DepthUnwrapMode::Direct80mm, head_depth, 0.0, mti_lo, mti_hi, split_hz);
        FLS_CHECK(std::abs(d_direct.depth_m - true_fish_z) > 0.30);

        // In-band CHIRP slope unwraps cleanly in high-SNR noiseless test
        const auto d_inband = est.estimate_elevation(mti, range_m, water, DepthUnwrapMode::InBandChirpSlope, head_depth, 0.0, mti_lo, mti_hi, split_hz);
        FLS_CHECK(std::abs(d_inband.depth_m - true_fish_z) < 0.015);
        FLS_CHECK(d_inband.wrap_cycles == -1);
        FLS_CHECK(std::abs(d_inband.delta_r_est_m - subbin_dr) < 0.0002);

        // Forward-mode L/R crosshair equals R * sin(elev)
        FLS_CHECK(std::abs(d_inband.forward_lateral_m - range_m * std::sin(fish_el)) < 0.015);

        if (use_5tx) {
            const auto d_vern = est.estimate_elevation(mti, range_m, water, DepthUnwrapMode::Vernier5thTx, head_depth, 0.0, mti_lo, mti_hi, split_hz);
            FLS_CHECK(std::abs(d_vern.depth_m - true_fish_z) < 0.015);
            FLS_CHECK(d_vern.wrap_cycles == -1);
        }
    }
}

void test_dual_subband_unwrapped_velocity() {
    const auto model = std::make_shared<MarczakSoundSpeedModel>();
    const WaterProperties water(4.0, 0.0);
    const double c = model->speed_of_sound_mps(water);
    const DualSubbandVelocityEstimator vel(model);

    const double carrier = 547500.0;
    const double pri_s = 0.030;  // 33.3 Hz (~20 m range); carrier wraps at +-1.08 cm/s!
    // 12 sub-slices across 95 kHz CHIRP (spacing 7.9167 kHz -> unambiguous +-1.496 m/s)
    std::vector<double> freqs(12);
    for (std::size_t i = 0; i < 12; ++i) {
        freqs[i] = 500000.0 + (static_cast<double>(i) + 0.5) * (95000.0 / 12.0);
    }

    for (double true_v : {0.0, 0.40, -0.85, 1.35}) {
        std::vector<ComplexF32> prev(12), curr(12);
        for (std::size_t i = 0; i < 12; ++i) {
            const double phi = (4.0 * kPi * freqs[i] * true_v * pri_s) / c;
            prev[i] = ComplexF32{1.0f, 0.0f};
            curr[i] = ComplexF32{static_cast<float>(std::cos(phi)), static_cast<float>(std::sin(phi))};
        }
        const double phi_c = (4.0 * kPi * carrier * true_v * pri_s) / c;
        const auto res = vel.estimate(
            freqs, prev, curr, ComplexF32{1.0f, 0.0f},
            ComplexF32{static_cast<float>(std::cos(phi_c)), static_cast<float>(std::sin(phi_c))},
            carrier, pri_s, water);
        FLS_CHECK(std::abs(res.velocity_mps - true_v) < 1e-4);
        if (std::abs(true_v) > 0.5) {
            FLS_CHECK(std::abs(res.wrapped_carrier_mps) < 0.03);
            FLS_CHECK(res.wrap_cycles != 0);
        }
    }
}

}  // namespace

int main() {
    test_4x64_beamwidth_and_sidelobes();
    test_post_mti_3d_depth_and_unwrapping_modes();
    test_dual_subband_unwrapped_velocity();
    std::cout << "All 4x64 FDM-MIMO C++20 tests passed.\n";
    return 0;
}
