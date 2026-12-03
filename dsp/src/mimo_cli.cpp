#include <cmath>
#include <cstdint>
#include <iostream>
#include <memory>
#include <numbers>
#include <string>
#include <vector>

#include "fls_dsp/acoustic_physics.hpp"
#include "fls_dsp/mimo_fdm.hpp"

// Batch C++20 CLI bridge for 4x64 / 5x64 Wideband FDM-MIMO (DAT-3: same C++20 core in sim/ and host).
// Commands on stdin:
//   beamform <4x64|5x64> <hann:0|1> <temp_c> <sal_psu> <range_m> <elev_deg> <freq_off_hz> <num_az> <az_deg...>
//            <M*64 pairs of float i q>
//   depth    <4x64|5x64> <mode:0..3> <temp_c> <sal_psu> <range_m> <head_depth_m> <imu_pitch_deg> <split_hz>
//            <has_mti:0|1> <has_split:0|1> <M curr i q> [M prev i q] [M lo_curr] [M hi_curr] [M lo_prev] [M hi_prev]
//   velocity <temp_c> <sal_psu> <carrier_hz> <pri_s> <K> <f_0..f_{K-1}>
//            <prev_full i q> <curr_full i q> <K prev i q> <K curr i q>
int main() {
    using namespace fls::dsp;
    std::string cmd;
    if (!(std::cin >> cmd)) return 1;
    const auto sound_model = std::make_shared<MarczakSoundSpeedModel>();
    constexpr double kDegToRad = std::numbers::pi_v<double> / 180.0;

    if (cmd == "beamform") {
        std::string cfg_name;
        int hann = 1;
        double temp_c = 4.0, sal_psu = 0.0, range_m = 15.0, elev_deg = 0.0, freq_off = 0.0;
        std::size_t n_az = 0;
        if (!(std::cin >> cfg_name >> hann >> temp_c >> sal_psu >> range_m >> elev_deg >> freq_off >> n_az)) return 1;
        std::vector<double> az_rad(n_az);
        for (std::size_t i = 0; i < n_az; ++i) {
            double d = 0.0;
            std::cin >> d;
            az_rad[i] = d * kDegToRad;
        }
        const auto cfg = (cfg_name == "5x64") ? MimoArrayConfig::vernier_5x64() : MimoArrayConfig::corner_symmetric_4x64();
        std::vector<ComplexF32> flat(cfg.tx_count() * cfg.rx_channels);
        for (auto& s : flat) std::cin >> s.i >> s.q;

        const WaterProperties water(temp_c, sal_psu);
        const WidebandFdmMimoBeamformer bf(cfg, sound_model, hann != 0);
        const auto pixels = bf.focus_azimuth_slice(flat, range_m, az_rad, water, elev_deg * kDegToRad, freq_off);

        std::cout << "{\"sound_speed_mps\":" << sound_model->speed_of_sound_mps(water) << ",\"magnitudes\":[";
        for (std::size_t i = 0; i < pixels.size(); ++i) {
            if (i) std::cout << ",";
            std::cout << pixels[i].magnitude;
        }
        std::cout << "],\"coherence\":[";
        for (std::size_t i = 0; i < pixels.size(); ++i) {
            if (i) std::cout << ",";
            std::cout << pixels[i].coherence;
        }
        std::cout << "],\"per_tx\":[";
        for (std::size_t i = 0; i < pixels.size(); ++i) {
            if (i) std::cout << ",";
            std::cout << "[";
            for (std::size_t m = 0; m < pixels[i].per_tx.size(); ++m) {
                if (m) std::cout << ",";
                std::cout << "[" << pixels[i].per_tx[m].i << "," << pixels[i].per_tx[m].q << "]";
            }
            std::cout << "]";
        }
        std::cout << "]}\n";
        return 0;
    }

    if (cmd == "depth") {
        std::string cfg_name;
        int mode_i = 0, has_mti = 0, has_split = 0;
        double temp_c = 4.0, sal_psu = 0.0, range_m = 20.0, head_d = 0.75, pitch_deg = 0.0, split_hz = 47500.0;
        double mti_vel = 0.0, mti_pri = 0.030;
        if (!(std::cin >> cfg_name >> mode_i >> temp_c >> sal_psu >> range_m >> head_d >> pitch_deg >> split_hz
                       >> has_mti >> has_split >> mti_vel >> mti_pri)) return 1;
        const auto cfg = (cfg_name == "5x64") ? MimoArrayConfig::vernier_5x64() : MimoArrayConfig::corner_symmetric_4x64();
        const std::size_t m_cnt = cfg.tx_count();
        auto read_vec = [&](std::size_t n) {
            std::vector<ComplexF32> v(n);
            for (auto& s : v) std::cin >> s.i >> s.q;
            return v;
        };
        const WaterProperties water(temp_c, sal_psu);
        const MimoDepthEstimator est(cfg, sound_model);
        auto curr = read_vec(m_cnt);
        if (has_mti == 1) {
            curr = MimoDepthEstimator::subtract_mti(curr, read_vec(m_cnt));
        } else if (has_mti == 2) {
            curr = est.subtract_mti_compensated(curr, read_vec(m_cnt), mti_vel, mti_pri, water, 0.0);
        }
        std::vector<ComplexF32> lo, hi;
        if (has_split) {
            lo = read_vec(m_cnt);
            hi = read_vec(m_cnt);
            if (has_mti == 1) {
                lo = MimoDepthEstimator::subtract_mti(lo, read_vec(m_cnt));
                hi = MimoDepthEstimator::subtract_mti(hi, read_vec(m_cnt));
            } else if (has_mti == 2) {
                lo = est.subtract_mti_compensated(lo, read_vec(m_cnt), mti_vel, mti_pri, water, -0.5 * split_hz);
                hi = est.subtract_mti_compensated(hi, read_vec(m_cnt), mti_vel, mti_pri, water, +0.5 * split_hz);
            }
        }
        const auto res = est.estimate_elevation(
            curr, range_m, water, static_cast<DepthUnwrapMode>(mode_i),
            head_d, pitch_deg * kDegToRad, lo, hi, split_hz);
        std::cout << "{\"elevation_deg\":" << (res.elevation_rad / kDegToRad)
                  << ",\"coarse_elevation_deg\":" << (res.coarse_elevation_rad / kDegToRad)
                  << ",\"depth_m\":" << res.depth_m
                  << ",\"forward_lateral_m\":" << res.forward_lateral_m
                  << ",\"delta_r_est_m\":" << res.delta_r_est_m
                  << ",\"wrap_cycles\":" << res.wrap_cycles
                  << ",\"coherence\":" << res.coherence << "}\n";
        return 0;
    }

    if (cmd == "velocity") {
        double temp_c = 4.0, sal_psu = 0.0, carrier_hz = 597500.0, pri_s = 0.030;
        std::size_t k_cnt = 0;
        if (!(std::cin >> temp_c >> sal_psu >> carrier_hz >> pri_s >> k_cnt)) return 1;
        std::vector<double> freqs(k_cnt);
        for (double& f : freqs) std::cin >> f;
        ComplexF32 pf, cf;
        std::cin >> pf.i >> pf.q >> cf.i >> cf.q;
        std::vector<ComplexF32> ps(k_cnt), cs(k_cnt);
        for (auto& s : ps) std::cin >> s.i >> s.q;
        for (auto& s : cs) std::cin >> s.i >> s.q;
        const DualSubbandVelocityEstimator vel(sound_model);
        const auto res = vel.estimate(freqs, ps, cs, pf, cf, carrier_hz, pri_s, WaterProperties(temp_c, sal_psu));
        std::cout << "{\"velocity_mps\":" << res.velocity_mps
                  << ",\"coarse_velocity_mps\":" << res.coarse_velocity_mps
                  << ",\"wrapped_carrier_mps\":" << res.wrapped_carrier_mps
                  << ",\"unambiguous_max_mps\":" << res.unambiguous_max_mps
                  << ",\"wrap_cycles\":" << res.wrap_cycles << "}\n";
        return 0;
    }

    return 2;
}
