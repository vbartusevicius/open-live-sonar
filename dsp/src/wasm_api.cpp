#include <cmath>
#include <cstdint>
#include <memory>
#include <numbers>
#include <span>
#include <vector>

#ifdef __EMSCRIPTEN__
#include <emscripten/emscripten.h>
#define FLS_WASM_EXPORT EMSCRIPTEN_KEEPALIVE
#else
#define FLS_WASM_EXPORT
#endif

#include "fls_dsp/acoustic_physics.hpp"
#include "fls_dsp/beamformer.hpp"
#include "fls_dsp/display_processor.hpp"
#include "fls_dsp/fresnel_beamformer.hpp"
#include "fls_dsp/types.hpp"

extern "C" {

FLS_WASM_EXPORT double fls_sound_speed_mps(double temp_c, double salinity_psu) {
    try {
        fls::dsp::MarczakSoundSpeedModel model;
        return model.speed_of_sound_mps(fls::dsp::WaterProperties(temp_c, salinity_psu));
    } catch (...) {
        return -1.0;
    }
}

FLS_WASM_EXPORT double fls_absorption_db_per_m(double temp_c, double salinity_psu, double freq_hz) {
    try {
        fls::dsp::FrancoisGarrisonAbsorptionModel model;
        return model.db_per_meter(fls::dsp::WaterProperties(temp_c, salinity_psu), freq_hz);
    } catch (...) {
        return -1.0;
    }
}

FLS_WASM_EXPORT double fls_beamwidth_deg(std::uint16_t channels, double temp_c, double salinity_psu) {
    try {
        const auto geom = fls::dsp::ArrayGeometry::stake_head(channels);
        fls::dsp::MarczakSoundSpeedModel model;
        const double c = model.speed_of_sound_mps(fls::dsp::WaterProperties(temp_c, salinity_psu));
        const double lambda_m = c / geom.carrier_hz;
        const double aperture_m = static_cast<double>(geom.channels) * geom.pitch_m;
        return (0.886 * lambda_m / aperture_m) * 180.0 / std::numbers::pi_v<double>;
    } catch (...) {
        return -1.0;
    }
}

FLS_WASM_EXPORT void* fls_processor_create() {
    return new fls::dsp::DisplayPostProcessor();
}

FLS_WASM_EXPORT void fls_processor_destroy(void* handle) {
    delete static_cast<fls::dsp::DisplayPostProcessor*>(handle);
}

FLS_WASM_EXPORT void fls_processor_reset(void* handle) {
    if (handle != nullptr) {
        static_cast<fls::dsp::DisplayPostProcessor*>(handle)->reset_history();
    }
}

FLS_WASM_EXPORT std::int32_t fls_processor_process(
    void* handle,
    const std::uint16_t* magnitudes,
    const std::uint8_t* beam_valid,
    std::uint32_t beam_count,
    std::uint32_t range_bins,
    double range_start_m,
    double range_step_m,
    double temp_c,
    double salinity_psu,
    double gain_db,
    double spreading_factor,
    double dynamic_range_db,
    double noise_floor_db,
    double color_gain,
    double color_limit,
    double clutter_suppression,
    double bg_alpha,
    std::uint32_t mti_enabled,
    double mti_threshold_db,
    std::uint32_t mti_highlight,
    std::uint32_t noise_reject,
    double trails_decay,
    std::uint32_t palette_id,
    std::uint8_t* out_rgba,
    std::uint8_t* out_intensity,
    std::uint8_t* out_mti) {
    if (handle == nullptr || magnitudes == nullptr || out_rgba == nullptr ||
        out_intensity == nullptr || out_mti == nullptr) {
        return -1;
    }
    try {
        const std::size_t pixels = static_cast<std::size_t>(beam_count) * range_bins;
        fls::dsp::DisplayFrameInput in;
        in.beam_count = beam_count;
        in.range_bins = range_bins;
        in.range_start_m = range_start_m;
        in.range_step_m = range_step_m;
        in.magnitudes = std::span<const std::uint16_t>(magnitudes, pixels);
        in.beam_valid = beam_valid != nullptr
            ? std::span<const std::uint8_t>(beam_valid, beam_count)
            : std::span<const std::uint8_t>();
        in.water = fls::dsp::WaterProperties(temp_c, salinity_psu);
        in.tvg = fls::dsp::TvgSettings{
            gain_db, spreading_factor, dynamic_range_db, noise_floor_db, 512000.0, color_gain, color_limit};
        in.clutter = fls::dsp::ClutterSettings{
            clutter_suppression, bg_alpha, mti_enabled != 0, mti_threshold_db, mti_highlight != 0,
            static_cast<std::uint8_t>(noise_reject <= 3 ? noise_reject : 1), trails_decay};
        in.palette = static_cast<fls::dsp::PaletteId>(palette_id <= 4 ? palette_id : 0);

        static_cast<fls::dsp::DisplayPostProcessor*>(handle)->process_into(
            in,
            std::span<std::uint8_t>(out_rgba, pixels * 4),
            std::span<std::uint8_t>(out_intensity, pixels),
            std::span<std::uint8_t>(out_mti, pixels));
        return 0;
    } catch (...) {
        return -2;
    }
}

FLS_WASM_EXPORT std::int32_t fls_beamform_pixel(
    std::uint16_t channels,
    std::uint32_t mode_fresnel,
    const std::int16_t* iq_interleaved,
    double range_m,
    double angle_deg,
    double temp_c,
    double salinity_psu) {
    if (iq_interleaved == nullptr) return -1;
    try {
        const auto geom = fls::dsp::ArrayGeometry::stake_head(channels);
        const auto water = fls::dsp::WaterProperties(temp_c, salinity_psu);
        const auto model = std::make_shared<fls::dsp::MarczakSoundSpeedModel>();
        std::vector<fls::dsp::ComplexQ15> samples(channels);
        for (std::uint16_t ch = 0; ch < channels; ++ch) {
            samples[ch] = fls::dsp::ComplexQ15{iq_interleaved[ch * 2], iq_interleaved[ch * 2 + 1]};
        }
        const double rad = angle_deg * std::numbers::pi_v<double> / 180.0;
        if (mode_fresnel != 0) {
            fls::dsp::BistaticFresnelFftBeamformer bf(geom, model, 512, true);
            return static_cast<std::int32_t>(bf.focus_pixel(samples, range_m, rad, water).magnitude);
        }
        fls::dsp::BistaticDasBeamformer bf(geom, model, true);
        return static_cast<std::int32_t>(bf.focus_pixel(samples, range_m, rad, water).magnitude);
    } catch (...) {
        return -2;
    }
}

}  // extern "C"
