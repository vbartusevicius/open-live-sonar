#pragma once

#include <cstdint>
#include <memory>
#include <span>
#include <vector>

#include "fls_dsp/interfaces.hpp"
#include "fls_dsp/types.hpp"

namespace fls::dsp {

struct MimoTxElement {
    double x_m{0.0};
    double y_m{0.0};
    double center_hz{512000.0};
    double bandwidth_hz{95000.0};
};

struct MimoArrayConfig {
    std::uint16_t rx_channels{64};
    double rx_pitch_m{0.00149};
    double rx_height_m{0.050};
    std::vector<MimoTxElement> tx_elements;

    static MimoArrayConfig corner_symmetric_4x64();
    static MimoArrayConfig vernier_5x64();

    [[nodiscard]] double rx_element_x_m(std::uint16_t idx) const;
    [[nodiscard]] std::size_t tx_count() const noexcept { return tx_elements.size(); }
    [[nodiscard]] double mean_carrier_hz() const;
};

struct MimoBeamPixel {
    ComplexF32 sum{0.0f, 0.0f};
    float magnitude{0.0f};
    float coherence{0.0f};
    std::vector<ComplexF32> per_tx;
};

enum class DepthUnwrapMode : std::uint8_t {
    Direct80mm = 0,
    InBandChirpSlope = 1,
    InterBandWidebandMle = 2,
    Vernier5thTx = 3,
};

struct DepthEstimate {
    double elevation_rad{0.0};
    double coarse_elevation_rad{0.0};
    double depth_m{0.0};
    double forward_lateral_m{0.0};
    double delta_r_est_m{0.0};
    int wrap_cycles{0};
    double coherence{0.0};
};

struct VelocityEstimate {
    double velocity_mps{0.0};
    double coarse_velocity_mps{0.0};
    double wrapped_carrier_mps{0.0};
    double unambiguous_max_mps{0.0};
    int wrap_cycles{0};
};

// Pure portable C++20 Wideband Simultaneous FDM-MIMO beamformer (ADR-0039).
// Uses exact 3-D bistatic paths + per-subband wavenumber phase stitching across 128 virtual elements.
class WidebandFdmMimoBeamformer {
public:
    WidebandFdmMimoBeamformer(
        MimoArrayConfig config,
        std::shared_ptr<const ISoundSpeedModel> sound_speed_model,
        bool apply_hann_taper = true);

    // tx_rx_flat has size tx_count() * rx_channels, laid out as [tx * rx_channels + rx].
    // freq_offset_hz shifts every TX center frequency (used for split-CHIRP lower/upper sub-bands).
    [[nodiscard]] MimoBeamPixel focus_pixel(
        std::span<const ComplexF32> tx_rx_flat,
        double range_m,
        double azimuth_rad,
        const WaterProperties& water,
        double elevation_rad = 0.0,
        double freq_offset_hz = 0.0) const;

    [[nodiscard]] std::vector<MimoBeamPixel> focus_azimuth_slice(
        std::span<const ComplexF32> tx_rx_flat,
        double range_m,
        std::span<const double> azimuths_rad,
        const WaterProperties& water,
        double elevation_rad = 0.0,
        double freq_offset_hz = 0.0) const;

    [[nodiscard]] double bistatic_path_3d_m(
        std::size_t tx_idx,
        std::uint16_t rx_idx,
        double range_m,
        double azimuth_rad,
        double elevation_rad) const;

    [[nodiscard]] const MimoArrayConfig& config() const noexcept { return cfg_; }

private:
    MimoArrayConfig cfg_;
    std::shared_ptr<const ISoundSpeedModel> sound_speed_model_;
    bool apply_hann_taper_;
    std::vector<double> virtual_taper_;
};

// Post-MTI B_y = 80 mm 3-D depth (Perspective) and L/R crosshair (Forward) estimator.
class MimoDepthEstimator {
public:
    MimoDepthEstimator(
        MimoArrayConfig config,
        std::shared_ptr<const ISoundSpeedModel> sound_speed_model);

    [[nodiscard]] static std::vector<ComplexF32> subtract_mti(
        std::span<const ComplexF32> curr_per_tx,
        std::span<const ComplexF32> prev_per_tx);

    // 2-ping MTI with frequency-dependent FDM Doppler transfer compensation:
    // divides out (exp(j*4*pi*f_m*v_r*PRI/c) - 1) so cross-band interferometry stays unbiased.
    [[nodiscard]] std::vector<ComplexF32> subtract_mti_compensated(
        std::span<const ComplexF32> curr_per_tx,
        std::span<const ComplexF32> prev_per_tx,
        double radial_vel_mps,
        double pri_s,
        const WaterProperties& water,
        double freq_offset_hz = 0.0) const;

    // per_tx: M complex beamformed TX outputs (after optional MTI subtraction).
    // per_tx_lo / per_tx_hi: optional lower/upper half-CHIRP outputs (separated by chirp_split_hz).
    [[nodiscard]] DepthEstimate estimate_elevation(
        std::span<const ComplexF32> per_tx,
        double range_m,
        const WaterProperties& water,
        DepthUnwrapMode mode,
        double head_depth_m = 0.75,
        double imu_pitch_rad = 0.0,
        std::span<const ComplexF32> per_tx_lo = {},
        std::span<const ComplexF32> per_tx_hi = {},
        double chirp_split_hz = 47500.0) const;

private:
    MimoArrayConfig cfg_;
    std::shared_ptr<const ISoundSpeedModel> sound_speed_model_;
};

// Dual/multi-subband Vernier unwrapped radial velocity estimator (breaks 1.65 cm/s Doppler wall).
class DualSubbandVelocityEstimator {
public:
    explicit DualSubbandVelocityEstimator(
        std::shared_ptr<const ISoundSpeedModel> sound_speed_model);

    // slice_freqs_hz: ascending center frequencies of K >= 2 sub-slices inside a CHIRP (spacing df).
    // prev_slices / curr_slices: consecutive-ping focused complex samples per slice (size K).
    // prev_full / curr_full: full-band carrier samples at carrier_hz for fine phase lock.
    [[nodiscard]] VelocityEstimate estimate(
        std::span<const double> slice_freqs_hz,
        std::span<const ComplexF32> prev_slices,
        std::span<const ComplexF32> curr_slices,
        ComplexF32 prev_full,
        ComplexF32 curr_full,
        double carrier_hz,
        double pri_s,
        const WaterProperties& water) const;

private:
    std::shared_ptr<const ISoundSpeedModel> sound_speed_model_;
};

}  // namespace fls::dsp
