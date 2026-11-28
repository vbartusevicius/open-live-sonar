#include <cmath>
#include <cstdint>
#include <iostream>
#include <memory>
#include <numbers>
#include <string>
#include <vector>

#include "fls_dsp/acoustic_physics.hpp"
#include "fls_dsp/beamformer.hpp"
#include "fls_dsp/fresnel_beamformer.hpp"

// Stdin-driven batch C++20 beamformer bridge for sim/ (DAT-3: same C++20 code everywhere).
// Input format (whitespace-separated):
//   <mode: das|fresnel> <channels> <temp_c> <salinity_psu> <num_angles> <angle_deg_0..N-1>
//   <num_bins>
//   for each bin: <range_m> <ch0_i> <ch0_q> ... <ch(C-1)_i> <ch(C-1)_q>
// Output JSON: {"sound_speed_mps":..., "angles_deg":[...], "ranges_m":[...], "grid":[[mag,...],...]}
int main() {
    std::string mode;
    std::uint16_t channels = 32;
    double temp_c = 4.0;
    double sal_psu = 0.0;
    std::size_t num_angles = 0;
    if (!(std::cin >> mode >> channels >> temp_c >> sal_psu >> num_angles)) {
        return 1;
    }
    std::vector<double> angles_deg(num_angles);
    std::vector<double> angles_rad(num_angles);
    for (std::size_t a = 0; a < num_angles; ++a) {
        std::cin >> angles_deg[a];
        angles_rad[a] = angles_deg[a] * std::numbers::pi_v<double> / 180.0;
    }
    std::size_t num_bins = 0;
    std::cin >> num_bins;

    std::uint8_t window_mode = 1;
    double cf_exponent = 0.0;
    if (mode == "fresnel_cfg") {
        int wm = 1;
        if (!(std::cin >> wm >> cf_exponent)) return 1;
        window_mode = static_cast<std::uint8_t>(wm & 3);
    }

    const auto geom = fls::dsp::ArrayGeometry::stake_head(channels);
    const fls::dsp::WaterProperties water(temp_c, sal_psu);
    const auto sound_model = std::make_shared<fls::dsp::MarczakSoundSpeedModel>();
    const double c = sound_model->speed_of_sound_mps(water);

    std::unique_ptr<fls::dsp::BistaticFresnelFftBeamformer> fresnel_bf;
    std::unique_ptr<fls::dsp::BistaticDasBeamformer> das_bf;
    if (mode == "fresnel" || mode == "fresnel_cfg") {
        fresnel_bf = std::make_unique<fls::dsp::BistaticFresnelFftBeamformer>(geom, sound_model, 512, true);
    } else {
        das_bf = std::make_unique<fls::dsp::BistaticDasBeamformer>(geom, sound_model, true);
    }

    std::vector<double> ranges_m(num_bins);
    std::vector<std::vector<std::uint32_t>> grid(num_bins, std::vector<std::uint32_t>(num_angles, 0));
    std::vector<fls::dsp::ComplexQ15> row(channels);

    for (std::size_t r = 0; r < num_bins; ++r) {
        std::cin >> ranges_m[r];
        for (std::uint16_t ch = 0; ch < channels; ++ch) {
            int iv = 0, qv = 0;
            std::cin >> iv >> qv;
            row[ch] = fls::dsp::ComplexQ15{static_cast<int16_t>(iv), static_cast<int16_t>(qv)};
        }
        if (fresnel_bf) {
            grid[r] = fresnel_bf->focus_angles(row, ranges_m[r], angles_rad, water, window_mode, cf_exponent);
        } else {
            for (std::size_t a = 0; a < num_angles; ++a) {
                grid[r][a] = das_bf->focus_pixel(row, ranges_m[r], angles_rad[a], water).magnitude;
            }
        }
    }

    std::cout << "{\"sound_speed_mps\":" << c << ",\"angles_deg\":[";
    for (std::size_t a = 0; a < num_angles; ++a) {
        if (a) std::cout << ",";
        std::cout << angles_deg[a];
    }
    std::cout << "],\"ranges_m\":[";
    for (std::size_t r = 0; r < num_bins; ++r) {
        if (r) std::cout << ",";
        std::cout << ranges_m[r];
    }
    std::cout << "],\"grid\":[";
    for (std::size_t r = 0; r < num_bins; ++r) {
        if (r) std::cout << ",";
        std::cout << "[";
        for (std::size_t a = 0; a < num_angles; ++a) {
            if (a) std::cout << ",";
            std::cout << grid[r][a];
        }
        std::cout << "]";
    }
    std::cout << "]}\n";
    return 0;
}
