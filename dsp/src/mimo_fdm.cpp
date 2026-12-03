#include "fls_dsp/mimo_fdm.hpp"

#include <algorithm>
#include <cmath>
#include <complex>
#include <numbers>
#include <stdexcept>

namespace fls::dsp {

namespace {

constexpr double kPi = std::numbers::pi_v<double>;
constexpr double kTwoPi = 2.0 * kPi;

inline std::complex<double> to_cd(ComplexF32 z) {
    return {static_cast<double>(z.i), static_cast<double>(z.q)};
}

inline double wrap_pi(double rad) {
    return std::atan2(std::sin(rad), std::cos(rad));
}

inline std::complex<double> unit_phasor(std::complex<double> v) {
    const double a = std::abs(v);
    return (a > 1e-12) ? (v / a) : std::complex<double>(0.0, 0.0);
}

}  // namespace

MimoArrayConfig MimoArrayConfig::corner_symmetric_4x64() {
    // Left/Right frequency-balanced band plan: Left mean = (447.5 + 747.5)/2 = 597.5 kHz
    // equals Right mean = (547.5 + 647.5)/2 = 597.5 kHz. Eliminates the x=0 spatial-frequency
    // discontinuity across the Hann window (improves PSL from -19 dB to -30.5 dB!).
    MimoArrayConfig cfg;
    cfg.rx_channels = 64;
    cfg.rx_pitch_m = 0.00149;
    cfg.rx_height_m = 0.050;
    const double x0 = 32.0 * cfg.rx_pitch_m;  // 47.68 mm -> 128 contiguous virtual elements
    const double y0 = 0.040;                  // B_y = 80 mm
    cfg.tx_elements = {
        {-x0, +y0, 447500.0, 95000.0},  // TX0: TL (400-495 kHz)
        {-x0, -y0, 747500.0, 95000.0},  // TX1: BL (700-795 kHz) -> Left mean 597.5 kHz
        {+x0, -y0, 547500.0, 95000.0},  // TX2: BR (500-595 kHz)
        {+x0, +y0, 647500.0, 95000.0},  // TX3: TR (600-695 kHz) -> Right mean 597.5 kHz
    };
    return cfg;
}

MimoArrayConfig MimoArrayConfig::vernier_5x64() {
    // Left/Right balanced 4 corners (mean 597.5 kHz each) + 5th y=0 Vernier TX at 597.5 kHz.
    MimoArrayConfig cfg;
    cfg.rx_channels = 64;
    cfg.rx_pitch_m = 0.00149;
    cfg.rx_height_m = 0.050;
    const double x0 = 32.0 * cfg.rx_pitch_m;
    const double y0 = 0.040;
    cfg.tx_elements = {
        {-x0, +y0, 437500.0, 75000.0},  // TX0: TL
        {-x0, -y0, 757500.0, 75000.0},  // TX1: BL -> Left mean 597.5 kHz
        {+x0, -y0, 517500.0, 75000.0},  // TX2: BR
        {+x0, +y0, 677500.0, 75000.0},  // TX3: TR -> Right mean 597.5 kHz
        {+0.052, 0.0, 597500.0, 75000.0},  // TX4: Vernier y = 0 (B_y,1 = 40 mm)
    };
    return cfg;
}

double MimoArrayConfig::rx_element_x_m(std::uint16_t idx) const {
    return (static_cast<double>(idx) - 0.5 * static_cast<double>(rx_channels - 1)) * rx_pitch_m;
}

double MimoArrayConfig::mean_carrier_hz() const {
    if (tx_elements.empty()) return 0.0;
    double sum = 0.0;
    for (const auto& tx : tx_elements) sum += tx.center_hz;
    return sum / static_cast<double>(tx_elements.size());
}

WidebandFdmMimoBeamformer::WidebandFdmMimoBeamformer(
    MimoArrayConfig config,
    std::shared_ptr<const ISoundSpeedModel> sound_speed_model,
    bool apply_hann_taper)
    : cfg_(std::move(config)),
      sound_speed_model_(std::move(sound_speed_model)),
      apply_hann_taper_(apply_hann_taper) {
    if (!sound_speed_model_ || cfg_.rx_channels == 0 || cfg_.tx_elements.empty()) {
        throw std::invalid_argument("Invalid WidebandFdmMimoBeamformer configuration");
    }
    double x_min = 1e9, x_max = -1e9;
    const std::size_t n_tx = cfg_.tx_count();
    const std::size_t n_az_tx = std::min<std::size_t>(n_tx, 4);
    for (std::size_t m = 0; m < n_az_tx; ++m) {
        for (std::uint16_t k = 0; k < cfg_.rx_channels; ++k) {
            const double xv = cfg_.tx_elements[m].x_m + cfg_.rx_element_x_m(k);
            x_min = std::min(x_min, xv);
            x_max = std::max(x_max, xv);
        }
    }
    const double span = std::max(x_max - x_min, 1e-9);
    virtual_taper_.assign(n_tx * cfg_.rx_channels, 1.0);
    if (apply_hann_taper_) {
        for (std::size_t m = 0; m < n_az_tx; ++m) {
            for (std::uint16_t k = 0; k < cfg_.rx_channels; ++k) {
                const double u = (cfg_.tx_elements[m].x_m + cfg_.rx_element_x_m(k) - x_min) / span;
                virtual_taper_[m * cfg_.rx_channels + k] = 0.5 * (1.0 - std::cos(kTwoPi * u));
            }
        }
    }
}

double WidebandFdmMimoBeamformer::bistatic_path_3d_m(
    std::size_t tx_idx, std::uint16_t rx_idx, double range_m, double azimuth_rad, double elevation_rad) const {
    const auto& tx = cfg_.tx_elements[tx_idx];
    const double cos_el = std::cos(elevation_rad);
    const double px = range_m * cos_el * std::sin(azimuth_rad);
    const double py = range_m * std::sin(elevation_rad);
    const double pz = range_m * cos_el * std::cos(azimuth_rad);
    const double xr = cfg_.rx_element_x_m(rx_idx);
    const double d_tx = std::sqrt((px - tx.x_m) * (px - tx.x_m) + (py - tx.y_m) * (py - tx.y_m) + pz * pz);
    const double d_rx = std::sqrt((px - xr) * (px - xr) + py * py + pz * pz);
    return d_tx + d_rx;
}

MimoBeamPixel WidebandFdmMimoBeamformer::focus_pixel(
    std::span<const ComplexF32> tx_rx_flat,
    double range_m,
    double azimuth_rad,
    const WaterProperties& water,
    double elevation_rad,
    double freq_offset_hz) const {
    const std::size_t n_tx = cfg_.tx_count();
    const std::uint16_t n_rx = cfg_.rx_channels;
    if (tx_rx_flat.size() != n_tx * n_rx || range_m <= 0.0) {
        throw std::invalid_argument("Invalid tx_rx_flat size or range_m");
    }
    const double c = sound_speed_model_->speed_of_sound_mps(water);
    const double ref_path = 2.0 * range_m;
    const std::size_t n_az_tx = std::min<std::size_t>(n_tx, 4);

    std::complex<double> total_sum(0.0, 0.0);
    double total_incoh = 0.0, weight_norm = 0.0;
    MimoBeamPixel out;
    out.per_tx.resize(n_tx);

    for (std::size_t m = 0; m < n_tx; ++m) {
        const double k_m = kTwoPi * (cfg_.tx_elements[m].center_hz + freq_offset_hz) / c;
        std::complex<double> tx_sum(0.0, 0.0);
        for (std::uint16_t k = 0; k < n_rx; ++k) {
            const double phi = k_m * (bistatic_path_3d_m(m, k, range_m, azimuth_rad, elevation_rad) - ref_path);
            const auto aligned = to_cd(tx_rx_flat[m * n_rx + k]) * std::complex<double>(std::cos(-phi), std::sin(-phi));
            tx_sum += aligned;
            if (m < n_az_tx) {
                const double w = virtual_taper_[m * n_rx + k];
                const auto weighted = aligned * w;
                total_sum += weighted;
                total_incoh += std::norm(weighted);
                weight_norm += w;
            }
        }
        const auto tx_avg = tx_sum / static_cast<double>(n_rx);
        out.per_tx[m] = ComplexF32{static_cast<float>(tx_avg.real()), static_cast<float>(tx_avg.imag())};
    }

    const auto norm_sum = (weight_norm > 0.0) ? (total_sum / weight_norm) : total_sum;
    const double cf_denom = total_incoh * static_cast<double>(n_az_tx * n_rx);
    out.sum = ComplexF32{static_cast<float>(norm_sum.real()), static_cast<float>(norm_sum.imag())};
    out.magnitude = static_cast<float>(std::abs(norm_sum));
    out.coherence = static_cast<float>(cf_denom > 1e-18 ? std::clamp(std::norm(total_sum) / cf_denom, 0.0, 1.0) : 0.0);
    return out;
}

std::vector<MimoBeamPixel> WidebandFdmMimoBeamformer::focus_azimuth_slice(
    std::span<const ComplexF32> tx_rx_flat,
    double range_m,
    std::span<const double> azimuths_rad,
    const WaterProperties& water,
    double elevation_rad,
    double freq_offset_hz) const {
    std::vector<MimoBeamPixel> out;
    out.reserve(azimuths_rad.size());
    for (double az : azimuths_rad) {
        out.push_back(focus_pixel(tx_rx_flat, range_m, az, water, elevation_rad, freq_offset_hz));
    }
    return out;
}

MimoDepthEstimator::MimoDepthEstimator(
    MimoArrayConfig config, std::shared_ptr<const ISoundSpeedModel> sound_speed_model)
    : cfg_(std::move(config)), sound_speed_model_(std::move(sound_speed_model)) {
    if (!sound_speed_model_ || cfg_.tx_count() < 4) {
        throw std::invalid_argument("MimoDepthEstimator requires sound_speed_model and >= 4 TX");
    }
}

std::vector<ComplexF32> MimoDepthEstimator::subtract_mti(
    std::span<const ComplexF32> curr_per_tx, std::span<const ComplexF32> prev_per_tx) {
    if (curr_per_tx.size() != prev_per_tx.size()) {
        throw std::invalid_argument("MTI vectors must have identical length");
    }
    std::vector<ComplexF32> out(curr_per_tx.size());
    for (std::size_t i = 0; i < curr_per_tx.size(); ++i) {
        out[i] = ComplexF32{curr_per_tx[i].i - prev_per_tx[i].i, curr_per_tx[i].q - prev_per_tx[i].q};
    }
    return out;
}

std::vector<ComplexF32> MimoDepthEstimator::subtract_mti_compensated(
    std::span<const ComplexF32> curr_per_tx,
    std::span<const ComplexF32> prev_per_tx,
    double radial_vel_mps,
    double pri_s,
    const WaterProperties& water,
    double freq_offset_hz) const {
    const std::size_t n_tx = cfg_.tx_count();
    if (curr_per_tx.size() != n_tx || prev_per_tx.size() != n_tx) {
        throw std::invalid_argument("MTI compensated vectors must match tx_count");
    }
    const double c = sound_speed_model_->speed_of_sound_mps(water);
    std::vector<ComplexF32> out(n_tx);
    for (std::size_t m = 0; m < n_tx; ++m) {
        const auto diff = to_cd(curr_per_tx[m]) - to_cd(prev_per_tx[m]);
        const double f_m = cfg_.tx_elements[m].center_hz + freq_offset_hz;
        const double dphi = (4.0 * kPi * f_m * radial_vel_mps * pri_s) / c;
        const std::complex<double> h_mti(std::cos(dphi) - 1.0, std::sin(dphi));
        const double denom = std::norm(h_mti);
        // Tikhonov floor protects against exact blind-speed nulls where dphi = 2*pi*k
        const auto clean = (denom > 1e-4) ? (diff * std::conj(h_mti) / denom) : diff;
        out[m] = ComplexF32{static_cast<float>(clean.real()), static_cast<float>(clean.imag())};
    }
    return out;
}

DepthEstimate MimoDepthEstimator::estimate_elevation(
    std::span<const ComplexF32> per_tx,
    double range_m,
    const WaterProperties& water,
    DepthUnwrapMode mode,
    double head_depth_m,
    double imu_pitch_rad,
    std::span<const ComplexF32> per_tx_lo,
    std::span<const ComplexF32> per_tx_hi,
    double chirp_split_hz) const {
    const std::size_t n_tx = cfg_.tx_count();
    if (per_tx.size() != n_tx) throw std::invalid_argument("per_tx length mismatch");

    const double c = sound_speed_model_->speed_of_sound_mps(water);
    const double b_y = cfg_.tx_elements[0].y_m - cfg_.tx_elements[1].y_m;
    const double f_bar = 0.25 * (cfg_.tx_elements[0].center_hz + cfg_.tx_elements[1].center_hz +
                                 cfg_.tx_elements[2].center_hz + cfg_.tx_elements[3].center_hz);

    double delta_r_est = 0.0, inband_elev_rad = 0.0;
    if (per_tx_lo.size() == n_tx && per_tx_hi.size() == n_tx && chirp_split_hz > 0.0) {
        std::complex<double> slope_top(0.0, 0.0), slope_bot(0.0, 0.0);
        for (std::size_t m = 0; m < 4; ++m) {
            const auto prod = to_cd(per_tx_hi[m]) * std::conj(to_cd(per_tx_lo[m]));
            (cfg_.tx_elements[m].y_m > 0.0 ? slope_top : slope_bot) += prod;
        }
        const double phi_top = std::arg(slope_top), phi_bot = std::arg(slope_bot);
        delta_r_est = 0.5 * (phi_top + phi_bot) * c / (4.0 * kPi * chirp_split_hz);
        inband_elev_rad = std::asin(std::clamp(wrap_pi(phi_bot - phi_top) * c / (kTwoPi * chirp_split_hz * b_y), -0.99, 0.99));
    }

    std::vector<std::complex<double>> z(n_tx);
    for (std::size_t m = 0; m < n_tx; ++m) {
        const double phi_dr = (4.0 * kPi * cfg_.tx_elements[m].center_hz * delta_r_est) / c;
        z[m] = to_cd(per_tx[m]) * std::complex<double>(std::cos(-phi_dr), std::sin(-phi_dr));
    }

    const auto prod_l = z[1] * std::conj(z[0]), prod_r = z[2] * std::conj(z[3]);
    const double dphi_l = std::arg(prod_l), dphi_r = std::arg(prod_r);
    const double df_l = cfg_.tx_elements[1].center_hz - cfg_.tx_elements[0].center_hz;
    const double df_r = cfg_.tx_elements[2].center_hz - cfg_.tx_elements[3].center_hz;
    const double w_l = (std::abs(df_l - df_r) > 1.0) ? std::clamp(-df_r / (df_l - df_r), 0.15, 0.85) : 0.5;
    const double dphi_fine = wrap_pi(dphi_r + w_l * wrap_pi(dphi_l - dphi_r));

    double coarse_el = 0.0;
    int wrap_k = 0;
    if (mode == DepthUnwrapMode::Direct80mm) {
        coarse_el = std::asin(std::clamp(dphi_fine * c / (kTwoPi * f_bar * b_y), -0.99, 0.99));
    } else if (mode == DepthUnwrapMode::InBandChirpSlope) {
        coarse_el = inband_elev_rad;
        wrap_k = static_cast<int>(std::lround(((kTwoPi * f_bar * b_y / c) * std::sin(coarse_el) - dphi_fine) / kTwoPi));
    } else if (mode == DepthUnwrapMode::InterBandWidebandMle || mode == DepthUnwrapMode::Vernier5thTx) {
        if (mode == DepthUnwrapMode::Vernier5thTx && n_tx < 5) throw std::invalid_argument("Vernier5thTx requires 5 TX");
        const std::size_t m_use = (mode == DepthUnwrapMode::Vernier5thTx) ? n_tx : 4;
        std::vector<std::complex<double>> z_raw(m_use);
        for (std::size_t m = 0; m < m_use; ++m) z_raw[m] = unit_phasor(to_cd(per_tx[m]));
        double best_sc = -1.0, best_psi = 0.0, best_dr = delta_r_est;
        for (int ir = -20; ir <= 20; ++ir) {
            const double dr = delta_r_est + 0.0020 * static_cast<double>(ir) / 20.0;
            for (int ip = -44; ip <= 44; ++ip) {
                const double psi = (2.2 * kPi / 180.0) * static_cast<double>(ip) / 44.0;
                const double sin_p = std::sin(psi);
                std::complex<double> acc(0.0, 0.0);
                for (std::size_t m = 0; m < m_use; ++m) {
                    const double f_m = cfg_.tx_elements[m].center_hz;
                    const double phi_m = (4.0 * kPi * f_m * dr - kTwoPi * f_m * cfg_.tx_elements[m].y_m * sin_p) / c;
                    acc += z_raw[m] * std::complex<double>(std::cos(-phi_m), std::sin(-phi_m));
                }
                if (std::norm(acc) > best_sc) { best_sc = std::norm(acc); best_psi = psi; best_dr = dr; }
            }
        }
        delta_r_est = best_dr;
        coarse_el = best_psi;
        for (std::size_t m = 0; m < 4; ++m) {
            const double phi_dr = (4.0 * kPi * cfg_.tx_elements[m].center_hz * best_dr) / c;
            z[m] = to_cd(per_tx[m]) * std::complex<double>(std::cos(-phi_dr), std::sin(-phi_dr));
        }
        const double fl = std::arg(z[1] * std::conj(z[0])), fr = std::arg(z[2] * std::conj(z[3]));
        const double dphi_ref = wrap_pi(fl + 0.5 * wrap_pi(fr - fl));
        wrap_k = static_cast<int>(std::lround(((kTwoPi * f_bar * b_y / c) * std::sin(coarse_el) - dphi_ref) / kTwoPi));
        const double elev_rad = std::asin(std::clamp((dphi_ref + kTwoPi * wrap_k) * c / (kTwoPi * f_bar * b_y), -0.99, 0.99));
        return DepthEstimate{
            elev_rad, coarse_el, head_depth_m + range_m * std::sin(elev_rad + imu_pitch_rad),
            range_m * std::sin(elev_rad), delta_r_est, wrap_k, best_sc / static_cast<double>(m_use * m_use),
        };
    }

    const double sin_el = std::clamp((dphi_fine + kTwoPi * wrap_k) * c / (kTwoPi * f_bar * b_y), -0.99, 0.99);
    const double elev_rad = std::asin(sin_el);
    const double dl = std::abs(z[0]) * std::abs(z[1]);
    const double dr = std::abs(z[2]) * std::abs(z[3]);
    const double coh = 0.5 * ((dl > 1e-12 ? std::abs(prod_l) / dl : 0.0) + (dr > 1e-12 ? std::abs(prod_r) / dr : 0.0));

    return DepthEstimate{
        elev_rad, coarse_el, head_depth_m + range_m * std::sin(elev_rad + imu_pitch_rad),
        range_m * std::sin(elev_rad), delta_r_est, wrap_k, coh,
    };
}

DualSubbandVelocityEstimator::DualSubbandVelocityEstimator(
    std::shared_ptr<const ISoundSpeedModel> sound_speed_model)
    : sound_speed_model_(std::move(sound_speed_model)) {
    if (!sound_speed_model_) throw std::invalid_argument("sound_speed_model must not be null");
}

VelocityEstimate DualSubbandVelocityEstimator::estimate(
    std::span<const double> slice_freqs_hz,
    std::span<const ComplexF32> prev_slices,
    std::span<const ComplexF32> curr_slices,
    ComplexF32 prev_full,
    ComplexF32 curr_full,
    double carrier_hz,
    double pri_s,
    const WaterProperties& water) const {
    const std::size_t k_cnt = slice_freqs_hz.size();
    if (k_cnt < 2 || prev_slices.size() != k_cnt || curr_slices.size() != k_cnt || pri_s <= 0.0 || carrier_hz <= 0.0) {
        throw std::invalid_argument("Invalid DualSubbandVelocityEstimator inputs");
    }
    const double c = sound_speed_model_->speed_of_sound_mps(water);
    std::vector<std::complex<double>> dop(k_cnt);
    for (std::size_t i = 0; i < k_cnt; ++i) {
        dop[i] = to_cd(curr_slices[i]) * std::conj(to_cd(prev_slices[i]));
    }

    // Stage 1: adjacent-slice beat Doppler -> wrap-free up to c / (4 * df_coarse * PRI)
    std::complex<double> beat_c(0.0, 0.0);
    double df_sum = 0.0;
    for (std::size_t i = 0; i + 1 < k_cnt; ++i) {
        beat_c += dop[i + 1] * std::conj(dop[i]);
        df_sum += slice_freqs_hz[i + 1] - slice_freqs_hz[i];
    }
    const double df_coarse = df_sum / static_cast<double>(k_cnt - 1);
    const double v_coarse = std::arg(beat_c) * c / (4.0 * kPi * df_coarse * pri_s);
    const double v_max = c / (4.0 * df_coarse * pri_s);

    // Stage 2: coherent half-band refinement when K >= 4 (bridges coarse -> fine carrier)
    double v_guide = v_coarse;
    if (k_cnt >= 4) {
        const std::size_t half = k_cnt / 2;
        std::complex<double> beat_m(0.0, 0.0);
        double df_m_sum = 0.0;
        for (std::size_t i = 0; i + half < k_cnt; ++i) {
            beat_m += dop[i + half] * std::conj(dop[i]);
            df_m_sum += slice_freqs_hz[i + half] - slice_freqs_hz[i];
        }
        const double df_mid = df_m_sum / static_cast<double>(k_cnt - half);
        const double phi_m = std::arg(beat_m);
        const int k_m = static_cast<int>(std::lround((4.0 * kPi * df_mid * v_coarse * pri_s / c - phi_m) / kTwoPi));
        v_guide = (phi_m + kTwoPi * k_m) * c / (4.0 * kPi * df_mid * pri_s);
    }

    // Stage 3: fine carrier phase lock
    const double phi_car = std::arg(to_cd(curr_full) * std::conj(to_cd(prev_full)));
    const double v_wrap = phi_car * c / (4.0 * kPi * carrier_hz * pri_s);
    const int k_car = static_cast<int>(std::lround((4.0 * kPi * carrier_hz * v_guide * pri_s / c - phi_car) / kTwoPi));
    const double v_fine = (phi_car + kTwoPi * k_car) * c / (4.0 * kPi * carrier_hz * pri_s);
    return VelocityEstimate{v_fine, v_coarse, v_wrap, v_max, k_car};
}

}  // namespace fls::dsp
