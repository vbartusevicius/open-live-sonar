#!/usr/bin/env python3
"""Phase-0 quantitative verification benchmark for 4x64 Wideband FDM-MIMO (ADR-0039).

Measures from the compiled C++20 DSP core (build/dsp/fls_dsp_mimo_sim) at 4 C fresh water:
  1. Beamwidth (-3 dB Uniform & Hann), peak sidelobes (PSL), and off-broadside grating lobes
  2. Range detail (-3 dB / -6 dB LFM CHIRP compression for 95 kHz vs 75 kHz sub-bands)
  3. Monte Carlo post-MTI 3-D depth error sigma_z & wrap-slip rate:
     4x64 In-Band CHIRP Slope vs 4x64 Inter-Band Wideband MLE vs 5x64 5th-TX Vernier
  4. Monte Carlo dual-subband unwrapped radial velocity error sigma_v (0..1.35 m/s @ 30 ms PRI)

Run inside fls-fpga container:
    python3 sim/run_mimo_verify.py
"""

from __future__ import annotations

import math
import random
import statistics
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "sim"), str(ROOT)]

from fls_sim.acoustics import sound_speed_mps
from fls_sim.domain import WaterEnv
from fls_sim.mimo_fdm import (
    CppMimoDspBridge,
    MimoPointTarget,
    MimoSimConfig,
    chirp_compressed_envelope,
    synthesize_mimo_snapshot,
)


def measure_beampattern(bridge: CppMimoDspBridge, water: WaterEnv) -> None:
    cfg = MimoSimConfig.corner_4x64()
    print("\n## 1. Azimuth Beamwidth, Sidelobes & Grating Lobes (4x64, R = 20 m, 4 C)\n")
    print("| Target Az | Taper | -3 dB BW (deg) | Cross-Range @20m | Peak Sidelobe (dB) | Far/Grating Lobe (dB @ deg) |")
    print("| --- | --- | ---: | ---: | ---: | ---: |")
    az_grid = [round(-55.0 + i * 0.05, 4) for i in range(2201)]
    for tgt_az in (0.0, 15.0, 30.0, 45.0):
        snap = synthesize_mimo_snapshot(cfg, water, [MimoPointTarget(20.0, tgt_az, 0.0)], ref_range_m=20.0)
        for hann, label in ((False, "Uniform"), (True, "Hann")):
            res = bridge.beamform_slice(cfg, water, snap, 20.0, az_grid, hann=hann)
            mags = res["magnitudes"]
            pk_i = max(range(len(mags)), key=lambda i: mags[i])
            pk = mags[pk_i]
            # Find -3 dB width around peak
            lo_i = pk_i
            while lo_i > 0 and mags[lo_i] >= pk * 0.7071:
                lo_i -= 1
            hi_i = pk_i
            while hi_i < len(mags) - 1 and mags[hi_i] >= pk * 0.7071:
                hi_i += 1
            bw_deg = az_grid[hi_i] - az_grid[lo_i]
            xr_cm = 20.0 * math.radians(bw_deg) * 100.0
            # Near sidelobe outside mainlobe (1.5 deg for Hann, 0.8 deg for Uniform) up to +-10 deg
            guard = 1.6 if hann else 0.9
            near_sl = max(m for a, m in zip(az_grid, mags) if guard <= abs(a - tgt_az) <= 10.0)
            far_pairs = [(m, a) for a, m in zip(az_grid, mags) if abs(a - tgt_az) > 10.0]
            far_sl, far_a = max(far_pairs, key=lambda p: p[0])
            print(f"| {tgt_az:+.0f} deg | {label} | {bw_deg:.2f} | {xr_cm:.1f} cm | "
                  f"{20*math.log10(max(near_sl,1e-9)/pk):.1f} | "
                  f"{20*math.log10(max(far_sl,1e-9)/pk):.1f} @ {far_a:+.1f} deg |")


def measure_range_detail(water: WaterEnv) -> None:
    c = sound_speed_mps(water)
    print("\n## 2. Wideband LFM CHIRP Range Detail (4 C, c = {:.1f} m/s)\n".format(c))
    print("| Sub-Band BW | Weighting | -3 dB Range Detail | -6 dB Range Detail | Range Sidelobe |")
    print("| --- | --- | ---: | ---: | ---: |")
    for bw_khz in (95.0, 75.0, 16.8):
        for hann, w_lbl, sl in ((False, "Unshaded (sinc)", "-13.3 dB"), (True, "Hann-weighted", "-31.5 dB")):
            dr_3, dr_6 = 0.0, 0.0
            for step in range(1, 5000):
                dr = step * 0.0001
                val = abs(chirp_compressed_envelope(dr, bw_khz * 1e3, c, hann_weighted=hann))
                if dr_3 == 0.0 and val < 0.7071:
                    dr_3 = 2.0 * dr * 100.0
                if dr_6 == 0.0 and val < 0.50:
                    dr_6 = 2.0 * dr * 100.0
                    break
            print(f"| {bw_khz:.1f} kHz | {w_lbl} | {dr_3:.2f} cm | {dr_6:.2f} cm | {sl} |")


def measure_3d_depth_monte_carlo(bridge: CppMimoDspBridge, water: WaterEnv, trials: int = 80) -> None:
    """Compare 4x64 In-Band CHIRP Slope vs 4x64 Inter-Band MLE vs 5x64 Vernier on moving salmon over boulder."""
    c = sound_speed_mps(water)
    range_m, head_depth, pri_s, vel_mps = 20.0, 0.75, 0.030, 0.45
    boulder_el = 1.25  # Static boulder on river bed (z = 1.19 m), 8x brighter than salmon
    subbin_dr = 0.0010  # 1.0 mm sub-bin offset

    print(f"\n## 3. Post-MTI 3-D Depth Error sigma_z & Wrap-Slip Rate (R = 20 m, {trials} MC trials, boulder +18 dB)\n")
    print("| Scenario (True Elev / Depth) | Per-TX SNR | Method | Wrap Slips | sigma_z (unwrapped) | All-Trial RMSE |")
    print("| --- | ---: | --- | ---: | ---: | ---: |")

    configs = [
        ("4x64 Direct 80mm", MimoSimConfig.corner_4x64(), 0, False),
        ("4x64 InBand 95kHz Slope", MimoSimConfig.corner_4x64(), 1, True),
        ("4x64 InterBand Wideband MLE", MimoSimConfig.corner_4x64(), 2, True),
        ("5x64 5th-TX Vernier (y=0)", MimoSimConfig.vernier_5x64(), 3, True),
    ]

    for fish_el_deg, tag in ((+0.50, "In-window +0.50 deg"), (-1.15, "Outer-wing -1.15 deg (wraps 80mm)")):
        true_z = head_depth + range_m * math.sin(math.radians(fish_el_deg))
        for snr_1tx_db in (15.0, 20.0, 25.0, 32.0):
            # Noise std on focused per-TX phasor (amplitude = 1.0)
            sig_full = 10.0 ** (-snr_1tx_db / 20.0)
            sig_half = sig_full * math.sqrt(2.0)  # Splitting CHIRP in half costs 3 dB per half
            for label, cfg, mode, use_split in configs:
                rng = random.Random(42 + int(snr_1tx_db * 10) + mode * 100)
                split_hz = 0.5 * cfg.tx_elements[0].bandwidth_hz
                # Precompute exact noiseless focused per-TX phasors for ping 0 and ping 1
                # (100% equivalent to focusing 64 RX channels and preserves exact bistatic geometry)
                def _exact_per_tx(t_s: float, f_off: float) -> list[complex]:
                    out = []
                    for tx in cfg.tx_elements:
                        f_m = tx.center_hz + f_off
                        # Boulder (static, amp=8.0) + moving salmon (amp=1.0) after azimuth focus
                        phi_b = (4.0 * math.pi * f_m * subbin_dr - 2.0 * math.pi * f_m * tx.y_m * math.sin(math.radians(boulder_el))) / c
                        phi_f = (4.0 * math.pi * f_m * (subbin_dr + vel_mps * t_s)
                                 - 2.0 * math.pi * f_m * tx.y_m * math.sin(math.radians(fish_el_deg))) / c
                        zb = 8.0 * complex(math.cos(phi_b), math.sin(phi_b))
                        zf = 1.0 * complex(math.cos(phi_f), math.sin(phi_f))
                        out.append(zb + zf)
                    return out

                p0_c = _exact_per_tx(0.0, 0.0)
                p1_c = _exact_per_tx(pri_s, 0.0)
                p0_lo = _exact_per_tx(0.0, -0.5 * split_hz)
                p1_lo = _exact_per_tx(pri_s, -0.5 * split_hz)
                p0_hi = _exact_per_tx(0.0, +0.5 * split_hz)
                p1_hi = _exact_per_tx(pri_s, +0.5 * split_hz)

                errs_all: list[float] = []
                errs_ok: list[float] = []
                slips = 0
                for _ in range(trials):
                    def _add_noise(vec: list[complex], s: float) -> list[tuple[float, float]]:
                        n = s / math.sqrt(2.0)
                        return [(v.real + rng.gauss(0.0, n), v.imag + rng.gauss(0.0, n)) for v in vec]

                    res = bridge.estimate_depth(
                        cfg, water, mode, range_m,
                        curr_per_tx=_add_noise(p1_c, sig_full),
                        prev_per_tx=_add_noise(p0_c, sig_full),
                        curr_lo=_add_noise(p1_lo, sig_half) if use_split else None,
                        curr_hi=_add_noise(p1_hi, sig_half) if use_split else None,
                        prev_lo=_add_noise(p0_lo, sig_half) if use_split else None,
                        prev_hi=_add_noise(p0_hi, sig_half) if use_split else None,
                        head_depth_m=head_depth, split_hz=split_hz,
                        mti_vel_mps=vel_mps, mti_pri_s=pri_s,
                    )
                    err_cm = (res["depth_m"] - true_z) * 100.0
                    errs_all.append(err_cm)
                    if abs(err_cm) > 20.0:
                        slips += 1
                    else:
                        errs_ok.append(err_cm)

                rmse = math.sqrt(sum(e * e for e in errs_all) / len(errs_all))
                sig_ok = statistics.stdev(errs_ok) if len(errs_ok) >= 2 else float("nan")
                sig_str = f"{sig_ok:.2f} cm" if not math.isnan(sig_ok) else "wrapped"
                print(f"| {tag} (z={true_z:.2f}m) | {snr_1tx_db:.0f} dB | {label} | {slips}/{trials} ({100*slips/trials:.0f}%) | {sig_str} | {rmse:.2f} cm |")


def measure_velocity_monte_carlo(bridge: CppMimoDspBridge, water: WaterEnv, trials: int = 80) -> None:
    """Monte Carlo dual-subband unwrapped velocity across 0..1.35 m/s at PRI = 30 ms."""
    c = sound_speed_mps(water)
    pri_s = 0.030
    carrier = 547_500.0
    k_slices = 12
    freqs = [500_000.0 + (i + 0.5) * (95_000.0 / k_slices) for i in range(k_slices)]

    print(f"\n## 4. Dual-Subband Unwrapped Velocity (PRI = 30 ms, carrier wraps @ +-1.08 cm/s, {trials} MC trials)\n")
    print("| True v_r | Per-TX SNR | Unwrap Success | sigma_v (mm/s) | Carrier-Only Wrapped |")
    print("| --- | ---: | ---: | ---: | ---: |")

    for true_v in (0.0, 0.40, -0.85, 1.35):
        for snr_db in (20.0, 28.0):
            rng = random.Random(700 + int(abs(true_v) * 100) + int(snr_db))
            # Each of K slices gets 1/K of CHIRP energy (noise std grows by sqrt(K))
            sig_full = 10.0 ** (-snr_db / 20.0)
            sig_slice = sig_full * math.sqrt(k_slices)
            ok_errs: list[float] = []
            wrap_ex = 0.0
            for _ in range(trials):
                nf, ns = sig_full / math.sqrt(2.0), sig_slice / math.sqrt(2.0)
                pf = (1.0 + rng.gauss(0.0, nf), rng.gauss(0.0, nf))
                phi_c = 4.0 * math.pi * carrier * true_v * pri_s / c
                cf = (math.cos(phi_c) + rng.gauss(0.0, nf), math.sin(phi_c) + rng.gauss(0.0, nf))
                ps, cs = [], []
                for f in freqs:
                    phi = 4.0 * math.pi * f * true_v * pri_s / c
                    ps.append((1.0 + rng.gauss(0.0, ns), rng.gauss(0.0, ns)))
                    cs.append((math.cos(phi) + rng.gauss(0.0, ns), math.sin(phi) + rng.gauss(0.0, ns)))
                res = bridge.estimate_velocity(water, carrier, pri_s, freqs, pf, cf, ps, cs)
                wrap_ex = res["wrapped_carrier_mps"]
                err_mms = (res["velocity_mps"] - true_v) * 1000.0
                if abs(err_mms) < 10.0:
                    ok_errs.append(err_mms)
            sig_v = statistics.stdev(ok_errs) if len(ok_errs) >= 2 else float("nan")
            print(f"| {true_v:+.2f} m/s | {snr_db:.0f} dB | {len(ok_errs)}/{trials} ({100*len(ok_errs)/trials:.0f}%) | "
                  f"{sig_v:.2f} | {wrap_ex:+.3f} m/s |")


def main() -> None:
    water = WaterEnv(temperature_c=4.0, salinity_psu=0.0, depth_m=1.5, head_depth_m=0.75)
    bridge = CppMimoDspBridge()
    print("# 4x64 Corner-Symmetric Wideband FDM-MIMO Phase-0 Simulation Results")
    measure_beampattern(bridge, water)
    measure_range_detail(water)
    measure_3d_depth_monte_carlo(bridge, water, trials=80)
    measure_velocity_monte_carlo(bridge, water, trials=80)


if __name__ == "__main__":
    main()
