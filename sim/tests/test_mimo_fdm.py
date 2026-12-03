"""Phase-0 verification tests for 4x64 Wideband FDM-MIMO (sim -> C++20 dsp -> link budget)."""

from __future__ import annotations

import math
import random
import statistics
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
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
from tools.acoustics.mimo_link_budget import (
    BANDS_HZ,
    AdcSpec,
    RxFrontEnd,
    boulder_clipping_check,
    compute_link_snr_db,
    ethernet_1000baset_budget,
)


def test_4x64_mimo_link_budget_4c_snr_and_boulder_clipping():
    """Verify 4 C link budget: 12b ADS7046 clips near boulders w/o TGC, passes with 1-bit +20/+40 dB step."""
    rx = RxFrontEnd()
    ads7046 = AdcSpec("ADS7046", 12, 3.0e6, 2.4e6, 3.3, 71.7, 3.93)
    ads7057 = AdcSpec("ADS7057", 14, 2.5e6, 2.4e6, 3.3, 77.0, 7.22)

    # Without TGC (+40 dB fixed), a 2 m boulder (TS=-10 dB) must clip 1.65 V_pk ADC
    clip_40 = boulder_clipping_check(2.0, -10.0, rx, ads7046, gain_db=40.0)
    assert clip_40["clips"] == 1.0 and clip_40["v_adc_pk_v"] > 5.0
    # With 1-bit +20 dB near step, 2 m boulder does NOT clip
    ok_20 = boulder_clipping_check(2.0, -10.0, rx, ads7046, gain_db=20.0)
    assert ok_20["clips"] == 0.0 and ok_20["v_adc_pk_v"] < 1.65

    # At 30 m in 4 C fresh water (+40 dB far step), 38.1 mm WC sphere & 75 cm salmon exceed 20 dB MIMO SNR
    s_wc_12 = compute_link_snr_db(30.0, -41.5, BANDS_HZ[0][3], 95e3, 0.5e-3, rx, ads7046, 40.0)
    s_wc_14 = compute_link_snr_db(30.0, -41.5, BANDS_HZ[0][3], 95e3, 0.5e-3, rx, ads7057, 40.0)
    assert s_wc_12["snr_4x64_db"] >= 20.0
    # At +40 dB gain, 14-bit ADS7057 advantage over 12-bit ADS7046 is < 0.6 dB
    assert 0.0 < (s_wc_14["snr_4x64_db"] - s_wc_12["snr_4x64_db"]) < 0.6

    # 1000BASE-T bandwidth check: raw 3 MSPS exceeds 1G, ECP5 fs/4 DDC @ 480 kSPS 12b I/Q fits < 80%
    bw = {r["stage"]: r for r in ethernet_1000baset_budget(4.0)}
    assert bw["Raw ADC: 64 ch x 3.0 MSPS x 12-bit (cont.)"]["fits"] != "YES"
    assert bw["ECP5 fs/4 DDC -> 480 kSPS cplx, 12b I/Q (cont.)"]["fits"] == "YES"
    assert float(bw["ECP5 fs/4 DDC -> 480 kSPS cplx, 12b I/Q (cont.)"]["util_pct"]) < 80.0


def test_4x64_beamwidth_sidelobes_and_range_detail():
    """Verify 4x64 achieves <= 0.75 deg uniform beamwidth, <= -29 dB Hann PSL, and <= 0.8 cm range detail."""
    water = WaterEnv(temperature_c=4.0, salinity_psu=0.0, depth_m=1.5, head_depth_m=0.75)
    c = sound_speed_mps(water)
    cfg = MimoSimConfig.corner_4x64()
    bridge = CppMimoDspBridge()

    az_grid = [round(-10.0 + i * 0.05, 4) for i in range(401)]
    snap = synthesize_mimo_snapshot(cfg, water, [MimoPointTarget(20.0, 0.0, 0.0)], ref_range_m=20.0, adc_bits=12)

    res_u = bridge.beamform_slice(cfg, water, snap, 20.0, az_grid, hann=False)
    pk_u = res_u["magnitudes"][200]
    bw_u = next(2.0 * a for a, m in zip(az_grid[200:], res_u["magnitudes"][200:]) if m < pk_u * 0.7071)
    assert 0.55 <= bw_u <= 0.75, f"Unexpected 4x64 uniform BW: {bw_u:.2f} deg"

    res_h = bridge.beamform_slice(cfg, water, snap, 20.0, az_grid, hann=True)
    pk_h = res_h["magnitudes"][200]
    max_sl = max(m for a, m in zip(az_grid, res_h["magnitudes"]) if abs(a) >= 1.6)
    psl_db = 20.0 * math.log10(max_sl / pk_h)
    assert psl_db <= -29.0, f"Expected <= -29 dB Hann PSL, got {psl_db:.2f} dB"

    # 95 kHz CHIRP compressed -3 dB range width <= 0.8 cm
    dr_3cm = next(2.0 * (i * 0.0001) * 100.0 for i in range(1, 500)
                  if abs(chirp_compressed_envelope(i * 0.0001, 95_000.0, c, False)) < 0.7071)
    assert 0.60 <= dr_3cm <= 0.80, f"Unexpected 95 kHz range width: {dr_3cm:.2f} cm"


def test_post_mti_3d_depth_wideband_mle_and_5tx_vernier_beat_inband_slope():
    """Confirm 4x64 InterBand MLE & 5x64 Vernier unwrap outer-wing (-1.15 deg) cleanly at 20 dB SNR."""
    water = WaterEnv(temperature_c=4.0, salinity_psu=0.0, depth_m=1.5, head_depth_m=0.75)
    c = sound_speed_mps(water)
    bridge = CppMimoDspBridge()
    range_m, head_depth, pri_s, vel_mps = 20.0, 0.75, 0.030, 0.45
    fish_el_deg, boulder_el_deg = -1.15, +1.25  # -1.15 deg wraps plain 80 mm baseline!
    true_z = head_depth + range_m * math.sin(math.radians(fish_el_deg))
    subbin_dr = 0.0010
    snr_db = 20.0
    sig_full = 10.0 ** (-snr_db / 20.0)
    sig_half = sig_full * math.sqrt(2.0)

    def run_trials(cfg: MimoSimConfig, mode: int, trials: int = 30) -> tuple[int, float]:
        rng = random.Random(100 + mode)
        split_hz = 0.5 * cfg.tx_elements[0].bandwidth_hz

        def exact_tx(t_s: float, f_off: float) -> list[complex]:
            out = []
            for tx in cfg.tx_elements:
                f_m = tx.center_hz + f_off
                pb = (4.0 * math.pi * f_m * subbin_dr - 2.0 * math.pi * f_m * tx.y_m * math.sin(math.radians(boulder_el_deg))) / c
                pf = (4.0 * math.pi * f_m * (subbin_dr + vel_mps * t_s)
                      - 2.0 * math.pi * f_m * tx.y_m * math.sin(math.radians(fish_el_deg))) / c
                out.append(8.0 * complex(math.cos(pb), math.sin(pb)) + complex(math.cos(pf), math.sin(pf)))
            return out

        p0, p1 = exact_tx(0.0, 0.0), exact_tx(pri_s, 0.0)
        p0l, p1l = exact_tx(0.0, -0.5 * split_hz), exact_tx(pri_s, -0.5 * split_hz)
        p0h, p1h = exact_tx(0.0, +0.5 * split_hz), exact_tx(pri_s, +0.5 * split_hz)
        slips, ok_errs = 0, []
        for _ in range(trials):
            def noised(v: list[complex], s: float) -> list[tuple[float, float]]:
                n = s / math.sqrt(2.0)
                return [(z.real + rng.gauss(0.0, n), z.imag + rng.gauss(0.0, n)) for z in v]

            res = bridge.estimate_depth(
                cfg, water, mode, range_m,
                noised(p1, sig_full), noised(p0, sig_full),
                noised(p1l, sig_half), noised(p1h, sig_half),
                noised(p0l, sig_half), noised(p0h, sig_half),
                head_depth_m=head_depth, split_hz=split_hz,
                mti_vel_mps=vel_mps, mti_pri_s=pri_s,
            )
            err_cm = (res["depth_m"] - true_z) * 100.0
            if abs(err_cm) > 15.0:
                slips += 1
            else:
                ok_errs.append(err_cm)
        sig_z = statistics.stdev(ok_errs) if len(ok_errs) >= 2 else 999.0
        return slips, sig_z

    slips_mle, sig_mle = run_trials(MimoSimConfig.corner_4x64(), mode=2, trials=30)
    slips_vern, sig_vern = run_trials(MimoSimConfig.vernier_5x64(), mode=3, trials=30)
    slips_slope, _ = run_trials(MimoSimConfig.corner_4x64(), mode=1, trials=30)
    assert slips_mle == 0 and sig_mle < 1.5, f"4x64 InterBand MLE: {slips_mle} slips, sig={sig_mle:.2f} cm"
    assert slips_vern == 0 and sig_vern < 2.0, f"5x64 Vernier: {slips_vern} slips, sig={sig_vern:.2f} cm"
    # In-band 95 kHz slope alone suffers high slip rate at 20 dB SNR (12.6x carrier/split ratio)
    assert slips_slope > 5


def test_dual_subband_unwrapped_velocity_breaks_doppler_wall():
    """Verify dual-subband velocity accurately unwraps 1.35 m/s fish at 30 ms PRI (125x past carrier limit)."""
    water = WaterEnv(temperature_c=4.0, salinity_psu=0.0, depth_m=1.5, head_depth_m=0.75)
    c = sound_speed_mps(water)
    bridge = CppMimoDspBridge()
    pri_s, carrier, k_slices = 0.030, 547_500.0, 12
    freqs = [500_000.0 + (i + 0.5) * (95_000.0 / k_slices) for i in range(k_slices)]
    rng = random.Random(2026)
    sig_full = 10.0 ** (-28.0 / 20.0)
    sig_slice = sig_full * math.sqrt(k_slices)

    for true_v in (-0.85, 0.40, 1.35):
        nf, ns = sig_full / math.sqrt(2.0), sig_slice / math.sqrt(2.0)
        pf = (1.0 + rng.gauss(0.0, nf), rng.gauss(0.0, nf))
        phi_c = 4.0 * math.pi * carrier * true_v * pri_s / c
        cf = (math.cos(phi_c) + rng.gauss(0.0, nf), math.sin(phi_c) + rng.gauss(0.0, nf))
        ps = [(1.0 + rng.gauss(0.0, ns), rng.gauss(0.0, ns)) for _ in freqs]
        cs = [(math.cos(4.0 * math.pi * f * true_v * pri_s / c) + rng.gauss(0.0, ns),
               math.sin(4.0 * math.pi * f * true_v * pri_s / c) + rng.gauss(0.0, ns)) for f in freqs]
        res = bridge.estimate_velocity(water, carrier, pri_s, freqs, pf, cf, ps, cs)
        assert abs(res["velocity_mps"] - true_v) < 0.005, f"v_est={res['velocity_mps']} != {true_v}"
        assert abs(res["wrapped_carrier_mps"]) < 0.025
