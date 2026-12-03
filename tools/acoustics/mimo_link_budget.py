#!/usr/bin/env python3
"""4 C link/SNR, near-boulder clipping, and 1000BASE-T data budget for 4x64 FDM-MIMO.

Models the clean-sheet 4x64 Corner-Symmetric Wideband Simultaneous FDM-MIMO Stake head
(ADR-0039 / docs/mimo-virtual-array.md):
  - RX: 64x1 110 um PVDF-on-PCB (1.49 mm pitch, 50 mm height) + OPA2810 FET buffer
        + 12-bit TI ADS7046IRUGR (3.0 MSPS) vs 14-bit TI ADS7057IRUGR (2.5 MSPS)
  - TX: 4x corner-symmetric narrowband PZT-4 strips (400-795 kHz, 4 x 95 kHz LFM CHIRPs)
        driven by 4x MD1213 + TC6320 (+/-100 V = 200 Vpp), width sized for 100 deg fan
  - Water: 4 C fresh water (worst-case viscous absorption, AGENTS.md Physics Rule 2)

Pure Python stdlib (>= 3.9). Run:
    python3 tools/acoustics/mimo_link_budget.py
"""

from __future__ import annotations

import math
from dataclasses import dataclass

K_BOLTZMANN = 1.380649e-23
TEMP_K = 277.15  # 4 C reference
EPS0 = 8.854187817e-12

# 4x64 Corner-Symmetric frequency plan (L/R balanced mean = 597.5 kHz -> -30.5 dB Hann PSL)
BANDS_HZ = (
    ("TX_TL", -0.04768, +0.040, 447_500.0, 95_000.0),
    ("TX_BL", -0.04768, -0.040, 747_500.0, 95_000.0),
    ("TX_BR", +0.04768, -0.040, 547_500.0, 95_000.0),
    ("TX_TR", +0.04768, +0.040, 647_500.0, 95_000.0),
)


def marczak_sound_speed_mps(temp_c: float = 4.0, salinity_psu: float = 0.0) -> float:
    t = temp_c
    c_fresh = (
        1.40238744e3 + 5.03821344 * t - 5.80539349e-2 * t * t
        + 3.34000870e-4 * t**3 - 1.47800417e-6 * t**4 + 3.14643091e-9 * t**5
    )
    return c_fresh + (1.340 - 0.01025 * t) * salinity_psu


def francois_garrison_fresh_db_m(freq_hz: float, temp_c: float = 4.0) -> float:
    f_khz = freq_hz / 1000.0
    a3 = 4.937e-4 - 2.59e-5 * temp_c + 9.11e-7 * temp_c**2 - 1.50e-8 * temp_c**3
    return (a3 * f_khz * f_khz) / 1000.0


def two_way_tl_db(range_m: float, alpha_db_m: float) -> float:
    return 40.0 * math.log10(max(range_m, 0.25)) + 2.0 * alpha_db_m * range_m


def mellen_thermal_noise_db_upa_rthz(freq_hz: float) -> float:
    return -15.0 + 20.0 * math.log10(freq_hz / 1000.0)


@dataclass(frozen=True)
class AdcSpec:
    name: str
    bits: int
    fs_max_hz: float
    fs_op_hz: float
    v_fs_vpp: float
    sinad_db: float
    unit_usd: float

    @property
    def v_rms_fs(self) -> float:
        return self.v_fs_vpp / (2.0 * math.sqrt(2.0))

    @property
    def v_pk_fs(self) -> float:
        return self.v_fs_vpp / 2.0

    @property
    def noise_density_v_rthz(self) -> float:
        v_noise_rms = self.v_rms_fs * (10.0 ** (-self.sinad_db / 20.0))
        return v_noise_rms / math.sqrt(self.fs_op_hz / 2.0)


@dataclass(frozen=True)
class RxFrontEnd:
    """110 um PVDF-on-PCB (1.30 x 50 mm pad) + OPA2810 FET buffer."""
    pvdf_thickness_m: float = 110e-6
    pvdf_g33_vm_n: float = 0.330        # TE Connectivity DT-series datasheet
    pvdf_eps_r: float = 12.0
    pvdf_tan_delta: float = 0.015       # Dielectric loss tangent @ ~500 kHz (est.)
    pad_w_m: float = 1.30e-3            # 1.49 mm pitch - 0.19 mm gap
    pad_h_m: float = 50.0e-3            # 50 mm tall -> ~2.4-3.2 deg vertical slab
    c_parasitic_f: float = 8.0e-12      # OPA2810 Cin (~4 pF) + pad/ESD (~4 pF)
    r_bias_ohm: float = 1.0e6
    opamp_en_v_rthz: float = 5.7e-9     # TI OPA2810 typ @ 100 kHz-1 MHz
    opamp_in_a_rthz: float = 5.0e-15    # TI OPA2810 FET input
    r_fb_eq_ohm: float = 300.0          # Gain feedback equivalent noise resistance

    @property
    def c_element_f(self) -> float:
        return EPS0 * self.pvdf_eps_r * (self.pad_w_m * self.pad_h_m) / self.pvdf_thickness_m

    @property
    def capacitive_divider(self) -> float:
        return self.c_element_f / (self.c_element_f + self.c_parasitic_f)

    @property
    def loaded_sens_v_per_pa(self) -> float:
        return self.pvdf_g33_vm_n * self.pvdf_thickness_m * self.capacitive_divider

    @property
    def loaded_sens_db_v_upa(self) -> float:
        return 20.0 * math.log10(self.loaded_sens_v_per_pa * 1e-6)

    def analog_noise_density_v_rthz(self, freq_hz: float) -> float:
        c_el = self.c_element_f
        c_tot = c_el + self.c_parasitic_f
        w = 2.0 * math.pi * freq_hz
        r_pvdf_loss = self.pvdf_tan_delta / (w * c_el)
        en_pvdf = math.sqrt(4.0 * K_BOLTZMANN * TEMP_K * r_pvdf_loss) * self.capacitive_divider
        en_bias = math.sqrt(4.0 * K_BOLTZMANN * TEMP_K / self.r_bias_ohm) / (w * c_tot)
        en_in = self.opamp_in_a_rthz / (w * c_tot)
        en_fb = math.sqrt(4.0 * K_BOLTZMANN * TEMP_K * self.r_fb_eq_ohm)
        p_water = (10.0 ** (mellen_thermal_noise_db_upa_rthz(freq_hz) / 20.0)) * 1e-6
        en_water = p_water * self.loaded_sens_v_per_pa
        return math.hypot(self.opamp_en_v_rthz, en_fb, en_pvdf, en_bias, en_in, en_water)

    def total_input_noise_v_rthz(self, freq_hz: float, adc: AdcSpec, gain_db: float) -> float:
        gain_lin = 10.0 ** (gain_db / 20.0)
        return math.hypot(self.analog_noise_density_v_rthz(freq_hz), adc.noise_density_v_rthz / gain_lin)


def tx_strip_source_level_db(
    freq_hz: float,
    c_mps: float,
    vpp: float = 200.0,
    height_m: float = 20.0e-3,
    fan_deg: float = 100.0,
    d33: float = 300e-12,
    q_loaded: float = 4.0,
    coupling_loss_db: float = 6.0,
) -> float:
    """Baffled-piston PZT-4 TX strip SL (dB re 1 uPa @ 1 m) with width sized for fan_deg.

    Includes coupling_loss_db (default 6 dB est.) for finite 95 kHz passband roll-off,
    bonding/matching losses, and off-axis cosine taper across the sector.
    """
    rho_c = 1000.0 * c_mps
    lam = c_mps / freq_hz
    width_m = 0.886 * lam / math.radians(fan_deg)
    amp = vpp / 2.0
    vel = 2.0 * math.pi * freq_hz * (d33 * amp * q_loaded)
    p1m = (rho_c * vel) * (width_m * height_m) / lam
    return 20.0 * math.log10(p1m / 1e-6) - coupling_loss_db


def compute_link_snr_db(
    range_m: float,
    ts_db: float,
    freq_hz: float,
    bw_hz: float,
    chirp_dur_s: float,
    rx: RxFrontEnd,
    adc: AdcSpec,
    gain_db: float,
    tx_vpp: float = 200.0,
    rx_channels: int = 64,
    mimo_tx_count: int = 4,
    hann_loss_db: float = 1.76,
    temp_c: float = 4.0,
) -> dict[str, float]:
    c = marczak_sound_speed_mps(temp_c)
    alpha = francois_garrison_fresh_db_m(freq_hz, temp_c)
    sl_db = tx_strip_source_level_db(freq_hz, c, vpp=tx_vpp)
    tl2_db = two_way_tl_db(range_m, alpha)
    el_db = sl_db - tl2_db + ts_db
    v_sig_rms = (10.0 ** (el_db / 20.0)) * 1e-6 * rx.loaded_sens_v_per_pa
    en_tot = rx.total_input_noise_v_rthz(freq_hz, adc, gain_db)
    snr_raw_db = 20.0 * math.log10(max(v_sig_rms, 1e-18) / (en_tot * math.sqrt(bw_hz)))
    snr_mf_db = snr_raw_db + 10.0 * math.log10(bw_hz * chirp_dur_s)
    ag_rx = 10.0 * math.log10(rx_channels) - hann_loss_db
    ag_mimo = 10.0 * math.log10(rx_channels * mimo_tx_count) - hann_loss_db
    return {
        "sl_db": sl_db, "tl2_db": tl2_db, "el_db": el_db,
        "snr_elem_mf_db": snr_mf_db,
        "snr_64ch_1tx_db": snr_mf_db + ag_rx,
        "snr_4x64_db": snr_mf_db + ag_mimo,
    }


def boulder_clipping_check(
    range_m: float,
    boulder_ts_db: float,
    rx: RxFrontEnd,
    adc: AdcSpec,
    gain_db: float,
    tx_vpp: float = 200.0,
    temp_c: float = 4.0,
    coupling_loss_db: float = 0.0,  # 0 dB conservative worst-case for clipping!
) -> dict[str, float]:
    """Worst-case ADC peak voltage when 4 simultaneous TX bands reflect off a near boulder."""
    c = marczak_sound_speed_mps(temp_c)
    gain_lin = 10.0 ** (gain_db / 20.0)
    v_pk_sum = 0.0
    v_rms_sq_sum = 0.0
    for _, _, _, f_hz, _ in BANDS_HZ:
        alpha = francois_garrison_fresh_db_m(f_hz, temp_c)
        sl_db = tx_strip_source_level_db(f_hz, c, vpp=tx_vpp, coupling_loss_db=coupling_loss_db)
        el_db = sl_db - two_way_tl_db(range_m, alpha) + boulder_ts_db
        v_band_rms = (10.0 ** (el_db / 20.0)) * 1e-6 * rx.loaded_sens_v_per_pa
        v_pk_sum += math.sqrt(2.0) * v_band_rms
        v_rms_sq_sum += v_band_rms * v_band_rms
    v_adc_pk = v_pk_sum * gain_lin
    return {
        "v_pad_pk_mv": v_pk_sum * 1e3,
        "v_adc_pk_v": v_adc_pk,
        "v_adc_rms_v": math.sqrt(v_rms_sq_sum) * gain_lin,
        "headroom_db": 20.0 * math.log10(adc.v_pk_fs / max(v_adc_pk, 1e-12)),
        "clips": 1.0 if v_adc_pk > adc.v_pk_fs else 0.0,
    }


def ethernet_1000baset_budget(temp_c: float = 4.0) -> list[dict[str, float | str]]:
    c = marczak_sound_speed_mps(temp_c)
    eth_overhead = 1518.0 / 1440.0
    rows: list[dict[str, float | str]] = []

    def add(stage: str, payload_mbps: float, note: str) -> None:
        wire_mbps = payload_mbps * eth_overhead
        rows.append({
            "stage": stage, "payload_mbps": payload_mbps, "wire_mbps": wire_mbps,
            "util_pct": wire_mbps / 10.0,
            "fits": "YES" if wire_mbps <= 960.0 else "NO (>1G)",
            "note": note,
        })

    dc_30m_20fps = min(1.0, (2.0 * 30.0 / c) * 20.0)
    dc_25m_20fps = min(1.0, (2.0 * 25.0 / c) * 20.0)
    add("Raw ADC: 64 ch x 3.0 MSPS x 12-bit (cont.)", 64 * 3.0 * 12, "Exceeds 1000BASE-T")
    add("Raw ADC: 64 ch x 2.4 MSPS x 12-bit (cont.)", 64 * 2.4 * 12, "Exceeds 1000BASE-T")
    add("ECP5 fs/4 DDC -> 600 kSPS cplx, 12b I/Q (cont.)", 64 * 0.60 * 24, "97% wire, too tight")
    add("ECP5 fs/4 DDC -> 480 kSPS cplx, 12b I/Q (cont.)", 64 * 0.48 * 24, "Recommended 100% duty")
    add(f"ECP5 fs/4 DDC -> 480 kSPS cplx, 12b I/Q (30m 20fps, {dc_30m_20fps*100:.0f}%)",
        64 * 0.48 * 24 * dc_30m_20fps, "Comfortable margin")
    add(f"ECP5 fs/4 DDC -> 480 kSPS cplx, 16b I/Q (25m 20fps, {dc_25m_20fps*100:.0f}%)",
        64 * 0.48 * 32 * dc_25m_20fps, "Full 16-bit I/Q <=25m")
    add("Beamformed 3-D: 256 beams x 1024 bins x 4B @ 20fps",
        256 * 1024 * 32 * 20 / 1e6, "Fits 1000BASE-T & Wi-Fi 6")
    return rows


def print_table(title: str, headers: list[str], rows: list[list[str]]) -> None:
    print(f"\n### {title}\n")
    print("| " + " | ".join(headers) + " |")
    print("| " + " | ".join("---:" if i > 0 else "---" for i in range(len(headers))) + " |")
    for r in rows:
        print("| " + " | ".join(r) + " |")


def main() -> None:
    c4 = marczak_sound_speed_mps(4.0)
    rx = RxFrontEnd()
    ads7046 = AdcSpec("ADS7046 (12-bit)", 12, 3.0e6, 2.4e6, 3.3, 71.7, 3.93)
    ads7057 = AdcSpec("ADS7057 (14-bit)", 14, 2.5e6, 2.4e6, 3.3, 77.0, 7.22)

    print(f"# 4x64 Corner-Symmetric FDM-MIMO Link, Clipping & Bandwidth Budget (4 C fresh, c = {c4:.1f} m/s)")
    print(f"\nPVDF 110 um element (1.30 x 50 mm): C_el = {rx.c_element_f*1e12:.1f} pF, "
          f"loaded sens = {rx.loaded_sens_v_per_pa*1e6:.1f} uV/Pa ({rx.loaded_sens_db_v_upa:.1f} dB re 1 V/uPa).")
    print(f"Analog noise @ 547.5 kHz (OPA2810 + PVDF + water thermal): "
          f"{rx.analog_noise_density_v_rthz(547_500.0)*1e9:.2f} nV/sqrt(Hz).")
    print(f"ADC noise density @ 2.4 MSPS: ADS7046 = {ads7046.noise_density_v_rthz*1e9:.1f} nV/sqrt(Hz), "
          f"ADS7057 = {ads7057.noise_density_v_rthz*1e9:.1f} nV/sqrt(Hz).")
    sl_list = [f"{n}: {tx_strip_source_level_db(f, c4):.1f} dB" for n, _, _, f, _ in BANDS_HZ]
    print("Per-TX derated SL (200 Vpp, Q=4, -6 dB coupling margin): " + ", ".join(sl_list))

    noise_rows = []
    for g_db in (10.0, 20.0, 24.0, 30.0, 36.0, 40.0):
        en_a = rx.analog_noise_density_v_rthz(547_500.0) * 1e9
        en_12 = rx.total_input_noise_v_rthz(547_500.0, ads7046, g_db) * 1e9
        en_14 = rx.total_input_noise_v_rthz(547_500.0, ads7057, g_db) * 1e9
        noise_rows.append([
            f"+{g_db:.0f} dB", f"{en_a:.2f}", f"{en_12:.2f}", f"+{20*math.log10(en_12/en_a):.2f}",
            f"{en_14:.2f}", f"+{20*math.log10(en_14/en_a):.2f}", f"{20*math.log10(en_12/en_14):.2f}",
        ])
    print_table(
        "Input-Referred Noise @ 547.5 kHz (4 C) vs Analog Gain: ADS7046 vs ADS7057",
        ["Gain", "Analog nV/rtHz", "12b Total nV/rtHz", "12b ADC Pen dB",
         "14b Total nV/rtHz", "14b ADC Pen dB", "14b Adv dB"],
        noise_rows,
    )

    clip_rows = []
    for r_m in (1.0, 1.5, 2.0, 3.0, 5.0, 10.0):
        c40 = boulder_clipping_check(r_m, -10.0, rx, ads7046, 40.0)
        c20 = boulder_clipping_check(r_m, -10.0, rx, ads7046, 20.0)
        c10 = boulder_clipping_check(r_m, -10.0, rx, ads7046, 10.0)
        c40_m = boulder_clipping_check(r_m, -20.0, rx, ads7046, 40.0)
        clip_rows.append([
            f"{r_m:.1f} m",
            f"{c40['v_pad_pk_mv']:.1f} mV",
            f"{c40['v_adc_pk_v']:.2f} V ({'CLIP' if c40['clips'] else 'OK'})",
            f"{c20['v_adc_pk_v']:.2f} V ({'CLIP' if c20['clips'] else 'OK'})",
            f"{c10['v_adc_pk_v']:.2f} V ({'CLIP' if c10['clips'] else 'OK'})",
            f"{c40_m['v_adc_pk_v']:.2f} V ({'CLIP' if c40_m['clips'] else 'OK'})",
        ])
    print_table(
        "Near-Boulder Peak Voltage (4x 200 Vpp TX, 0 dB worst-case coupling; ADC Clip = 1.65 V_pk)",
        ["Range", "Pad Peak (TS=-10)", "+40dB Fixed (TS=-10)", "+20dB Step (TS=-10)",
         "+10dB Step (TS=-10)", "+40dB Fixed (TS=-20)"],
        clip_rows,
    )

    chirp_s = 0.5e-3  # 0.5 ms CHIRP -> 0.36 m blind zone (IMG-8 <= 0.5 m), TBP = 47.5 (+16.8 dB)
    for tgt_name, ts_db in (("38.1 mm WC Sphere (TS = -41.5 dB)", -41.5),
                            ("75 cm Neris Salmon (TS = -34.5 dB)", -34.5)):
        snr_rows = []
        for r_m in (5.0, 10.0, 15.0, 20.0, 25.0, 30.0):
            s12_step = [compute_link_snr_db(r_m, ts_db, f, bw, chirp_s, rx, ads7046, 40.0 if r_m >= 5.0 else 20.0)
                        for _, _, _, f, bw in BANDS_HZ]
            s14_step = [compute_link_snr_db(r_m, ts_db, f, bw, chirp_s, rx, ads7057, 40.0 if r_m >= 5.0 else 20.0)
                        for _, _, _, f, bw in BANDS_HZ]
            s12_fix = [compute_link_snr_db(r_m, ts_db, f, bw, chirp_s, rx, ads7046, 20.0)
                       for _, _, _, f, bw in BANDS_HZ]
            s14_fix = [compute_link_snr_db(r_m, ts_db, f, bw, chirp_s, rx, ads7057, 20.0)
                       for _, _, _, f, bw in BANDS_HZ]

            def combine(ds: list[dict[str, float]]) -> float:
                a_sum = sum(10.0 ** (d["snr_64ch_1tx_db"] / 20.0) for d in ds)
                return 10.0 * math.log10((a_sum * a_sum) / len(ds))

            snr_rows.append([
                f"{r_m:.0f} m",
                f"{s12_step[0]['snr_64ch_1tx_db']:.1f} / {s12_step[1]['snr_64ch_1tx_db']:.1f}",
                f"{combine(s12_step):.1f}", f"{combine(s14_step):.1f}",
                f"{combine(s12_fix):.1f}", f"{combine(s14_fix):.1f}",
            ])
        print_table(
            f"4 C Post-Beamforming SNR (dB): {tgt_name} (0.5 ms CHIRP, 200 Vpp TX, -6 dB margin)",
            ["Range", "12b+Step 448/748k 1TX", "12b+Step 4x64", "14b+Step 4x64",
             "12b Fixed +20dB", "14b Fixed +20dB"],
            snr_rows,
        )

    bw_rows = [
        [str(r["stage"]), f"{r['payload_mbps']:.1f}", f"{r['wire_mbps']:.1f}",
         f"{r['util_pct']:.1f}%", str(r["fits"]), str(r["note"])]
        for r in ethernet_1000baset_budget(4.0)
    ]
    print_table(
        "1000BASE-T UDP Bandwidth Budget (64 ch @ 2.40 MSPS, fs/4 = 600 kHz DDC)",
        ["Stream Stage", "Payload Mbit/s", "Wire Mbit/s", "1G Util", "Fits 1G?", "Notes"],
        bw_rows,
    )


if __name__ == "__main__":
    main()
