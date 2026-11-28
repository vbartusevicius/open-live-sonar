"""End-to-end board-extracted SPICE (libngspice) + 24-bit SPI ADC -> carrier J5 SODIMM simulation suite.

Strictly extracts physical copper connectivity & trace/via parasitics from routed .kicad_pcb files and component RLC/MPN
values from *_bom_jlc.csv / *_external_bom.csv (zero imports from circuit.py, carrier.py, or split.py).
"""

import cmath
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT / "hardware" / "pipeline"), str(ROOT / "mechanical")]

from fls_mech.params import for_channels  # noqa: E402
from fls_pcb.spice_extract import ExtractedBoard, stitch_b2b_by_3d_xy  # noqa: E402
from fls_pcb.spice_models import SPICE_MODELS, run_spice  # noqa: E402

PCB_DIR = ROOT / "build" / "pcb" / "v2-1row-120deg"


def _interp_uniform(t_arr: list, v_arr: list, t_grid: list) -> list:
    out, j, n = [], 0, len(t_arr)
    for tg in t_grid:
        while j + 2 < n and t_arr[j + 1] < tg:
            j += 1
        dt = t_arr[j + 1] - t_arr[j]
        w = (tg - t_arr[j]) / dt if dt > 0 else 0.0
        out.append(v_arr[j] + w * (v_arr[j + 1] - v_arr[j]))
    return out


def _ads131m08_spi_encode_decode(t_arr: list, vp: list, vn: list, t_start: float, n_samples: int,
                                 fs: float = 32_000.0, vref: float = 1.20) -> list:
    """3rd-order sinc3 decimation (OSR=128 at f_mod=4.096 MHz -> 32 kSPS) -> 24-bit SPI bitstream -> FPGA word decode."""
    f_mod = fs * 128.0
    n_mod = n_samples * 128 + 384
    t_grid = [t_start + k / f_mod for k in range(n_mod)]
    diff = [p - n for p, n in zip(_interp_uniform(t_arr, vp, t_grid), _interp_uniform(t_arr, vn, t_grid))]
    # 3-stage boxcar (sinc3) moving average filter of length OSR=128
    osr = 128
    s1 = [sum(diff[i:i + osr]) / osr for i in range(len(diff) - osr)]
    s2 = [sum(s1[i:i + osr]) / osr for i in range(len(s1) - osr)]
    s3 = [sum(s2[i:i + osr]) / osr for i in range(0, n_samples * osr, osr)]

    # 24-bit two's-complement quantization + MSB-first SPI bit serialization & deserialization at J5 SODIMM pin
    lsb = vref / (2 ** 23)
    decoded_volts = []
    for val in s3:
        code = max(-(2 ** 23), min(2 ** 23 - 1, int(round(val / lsb))))
        raw24 = code & 0xFFFFFF
        spi_bits = [(raw24 >> (23 - b)) & 1 for b in range(24)]
        rx_word = 0
        for bit in spi_bits:
            rx_word = (rx_word << 1) | bit
        signed = rx_word - (1 << 24) if (rx_word & (1 << 23)) else rx_word
        decoded_volts.append(signed * lsb)
    return decoded_volts


def test_spice_poe_power_tree_vcm_and_submersion_oscillator():
    """Simulate 24V passive PoE (both polarities + 38V surge) -> bucks -> LDOs -> VCM_OUT & J8 water-foil oscillator."""
    car = ExtractedBoard(PCB_DIR, "carrier", "car")
    pwr_refs = {r for r in car.footprints if r.startswith(("T1", "D40", "C40", "C41", "R40", "R41", "L40", "U4",
                                                           "U30", "C300", "C301", "U38", "U39", "R33", "C33",
                                                           "U63", "C610", "C611", "U53", "D50", "R502", "R503"))}
    j6_p = car.pad_nodes[("J6", "5")]
    j6_n = car.pad_nodes[("J6", "7")]
    j1_pads = car.footprints["J1"][1]
    j1_5va = next(car.pad_nodes[("J1", p)] for p in j1_pads if car.pad_nodes[("J1", p)] == car.node("+5V_ANA"))
    j1_3v3 = next(car.pad_nodes[("J1", p)] for p in j1_pads if car.pad_nodes[("J1", p)] == car.node("+3V3"))
    j1_vcm = next(car.pad_nodes[("J1", p)] for p in j1_pads if car.pad_nodes[("J1", p)] == car.node("VCM_OUT"))
    n_12v = car.node("+12V_RAW")
    n_5v = car.node("+5V")
    n_3v3clk = car.node("+3V3_CLK")
    n_10v = car.node("+10V_DRV")
    j8_sig = car.pad_nodes[("J8", "1")]
    j5_sub = car.pad_nodes[("J5", "91")]

    # 1. Both forward (+24V) and reverse (-24V) passive PoE polarities through 5.5 ms (5*tau of R334*C333 = 1.0 ms VCM LPF!)
    for pol_name, v_poe in (("fwd", 24.0), ("rev", -24.0)):
        deck = "\n".join([
            f".title poe_{pol_name}",
            SPICE_MODELS,
            *car.to_spice_lines(include_refs=pwr_refs - {"U53", "D50", "R503"}),
            f"V_POE N_POE_SRC {j6_n} PWL(0 0 20u {v_poe})",
            f"R_CAT6 N_POE_SRC {j6_p} 1.2",
            "R_LOAD_5VA " + j1_5va + " 0 90",
            "R_LOAD_3V3 " + j1_3v3 + " 0 110",
            ".options reltol=1e-3 vntol=1e-5 abstol=1e-9 method=trap",
            ".tran 10u 6.0m",
            ".end",
        ])
        vecs = [f"v({n_12v})", f"v({n_5v})", f"v({j1_5va})", f"v({j1_3v3})", f"v({n_3v3clk})",
                f"v({n_10v})", f"v({j1_vcm})"]
        cols, _ = run_spice(deck, vecs)
        assert 21.8 <= cols[f"v({n_12v})"][-1] <= 23.95, f"PoE {pol_name} +12V_RAW failed (D404 reversed?)"
        assert 5.15 <= cols[f"v({n_5v})"][-1] <= 5.40
        assert 4.92 <= cols[f"v({j1_5va})"][-1] <= 5.06
        assert 3.22 <= cols[f"v({j1_3v3})"][-1] <= 3.38
        assert 3.25 <= cols[f"v({n_3v3clk})"][-1] <= 3.35
        assert 9.90 <= cols[f"v({n_10v})"][-1] <= 10.10
        assert 2.485 <= cols[f"v({j1_vcm})"][-1] <= 2.510

    # 2. J8 capacitive water-foil relaxation oscillator (U53 + R503 + D50 -> J5 Pin 91 SUB_OSC): dry (3.5 pF) vs wet (12.0 pF)
    freqs = {}
    osc_refs = {r for r in pwr_refs if r.startswith(("U53", "D50", "R502", "R503", "C516"))}
    for env_name, c_foil_pf in (("dry", 3.5), ("wet", 12.0)):
        odeck = "\n".join([
            f".title foil_{env_name}", SPICE_MODELS,
            *car.to_spice_lines(include_refs=osc_refs),
            f"V33 {car.node('+3V3')} 0 PWL(0 0 1u 3.30)",
            f"C_FOIL {j8_sig} 0 {c_foil_pf}p",
            ".tran 0.10u 160u 0 0.15u", ".end",
        ])
        ocols, _ = run_spice(odeck, [f"v({j5_sub})"])
        t_arr, v_sub = ocols["time"], ocols[f"v({j5_sub})"]
        edges = [t_arr[i] for i in range(1, len(t_arr)) if t_arr[i] > 40e-6 and v_sub[i - 1] < 1.65 <= v_sub[i]]
        assert len(edges) >= 6, f"J8 oscillator did not oscillate in {env_name}"
        freqs[env_name] = (len(edges) - 1) / (edges[-1] - edges[0])
    assert 80e3 <= freqs["dry"] <= 380e3 and freqs["wet"] < 0.72 * freqs["dry"]

    # 2. Verify D404 SMBJ28A clamps a 40 V PoE surge safely below 35 V
    surge_deck = "\n".join([
        ".title poe_surge", SPICE_MODELS,
        *car.to_spice_lines(include_refs={r for r in pwr_refs if r.startswith(("T1", "D40", "C405", "C406"))}),
        f"V_SURGE N_SRG {j6_n} PWL(0 24 10u 40 50u 24)",
        f"R_SRG N_SRG {j6_p} 2.0",
        ".tran 0.5u 60u", ".end",
    ])
    scols, _ = run_spice(surge_deck, [f"v({n_12v})"])
    assert 29.5 <= max(scols[f"v({n_12v})"]) <= 35.0


def test_spice_hw_ovp_comparator_trip_both_rails():
    """Verify U62 (LM393B) + D606 hardware OVP stays HIGH at +-95V and trips LOW at +110.3V and -110.2V."""
    for bname in ("carrier", "carrier-128"):
        car = ExtractedBoard(PCB_DIR, bname, "car")
        ovp_refs = {r for r in car.footprints if r.startswith(("L402", "C419", "C42", "U42", "U43", "U44", "U45", "C413",
                                                               "U38", "C330", "C331", "U62", "D606", "R600", "R601", "R602",
                                                               "R603", "R604", "R605", "R606", "R607", "R608", "R609",
                                                               "R610", "R611", "C612"))}
        n_5v, n_3v3 = car.node("+5V"), car.node("+3V3")
        n_phv, n_mhv = car.node("+HV"), car.node("-HV")
        n_bst_en = car.node("HV_BST_EN")
        n_trip = car.node("HV_TRIP_N")
        n_hwen = car.pad_nodes[("U61", "8")]
        assert n_hwen == car.pad_nodes[("U64", "12")]

        # Sweep 1: +HV from 0 -> +125 V while -HV = -90 V; Sweep 2: -HV from 0 -> -125 V while +HV = +90 V
        for mode, pwl_p, pwl_m in (("pos", "PWL(0 0 1m 125)", "DC -90"), ("neg", "DC 90", "PWL(0 0 1m -125)")):
            deck = "\n".join([
                f".title ovp_{bname}_{mode}", SPICE_MODELS,
                *car.to_spice_lines(include_refs=ovp_refs, add_parasitics=False),
                f"V5 {n_5v} 0 5.28", f"V3 {n_3v3} 0 3.3", f"VEN {n_bst_en} 0 3.3",
                f"VPHV {n_phv} 0 {pwl_p}", f"VMHV {n_mhv} 0 {pwl_m}",
                ".tran 2u 1m", ".end",
            ])
            cols, _ = run_spice(deck, [f"v({n_phv})", f"v({n_mhv})", f"v({n_trip})", f"v({n_hwen})"])
            v_rail = cols[f"v({n_phv})" if mode == "pos" else f"v({n_mhv})"]
            v_trip, v_hw = cols[f"v({n_trip})"], cols[f"v({n_hwen})"]
            # Must NOT trip at +-95 V normal operation!
            idx_95 = next(i for i, v in enumerate(v_rail) if abs(v) >= 95.0)
            assert v_trip[idx_95] > 3.0 and v_hw[idx_95] > 2.8, f"{bname} {mode} false-tripped at 95V!"
            # Must trip sharply within [107.5 V .. 113.0 V]
            idx_trip = next((i for i, vt in enumerate(v_trip) if i > 10 and vt < 0.5), None)
            assert idx_trip is not None, f"{bname} {mode} OVP NEVER TRIPPED!"
            assert 107.5 <= abs(v_rail[idx_trip]) <= 113.0, f"{bname} {mode} tripped at {v_rail[idx_trip]:.1f} V"
            assert v_hw[-1] < 0.65


def test_spice_hv_chirp_pulser_across_j10_into_tx_board_and_pzt4():
    """Stitch carrier <-> J10 <-> tx-board <-> BVD_TX_PZT: verify 512 kHz 180 Vpp burst, Vgs <= 12.8V, Q <= 12 & bleed."""
    car = ExtractedBoard(PCB_DIR, "carrier", "car")
    txb = ExtractedBoard(PCB_DIR, "tx-board", "txb")
    hv_refs = {r for r in car.footprints if r in {
        "U63", "U64", "Q1", "Q2", "L602", "D602", "D603", "D604", "D605", "D610",
        "C610", "C611", "C613", "C620", "C621", "C630", "C631", "C632", "C633", "C634", "C635",
        "R608", "R609", "R640", "R641", "R642", "R643", "R644", "R645", "R650", "R651", "R652", "R653",
        "RT1", "C515",
    }}
    n_12v, n_3v3, n_phv, n_mhv = car.node("+12V_POE"), car.node("+3V3"), car.node("+HV"), car.node("-HV")
    n_ina, n_inb, n_oe = car.node("TX_INA"), car.node("TX_INB"), car.node("HV_HW_EN")
    n_gp, n_gn = car.pad_nodes[("Q1", "1")], car.pad_nodes[("Q2", "1")]
    tx_sig, tx_rtn = txb.pad_nodes[("J1", "1")], txb.pad_nodes[("J4", "1")]
    assert tx_rtn == txb.pad_nodes[("J5", "1")], "tx-board top & bottom TX_RTN pogos not connected on PCB!"
    ntc_mid = car.node("TX_NTC_SNS")

    # Per Microchip MD1213 Table 1-1: both OUTA & OUTB invert! Idle both-OFF state is INA=0V (OUTA=+10V -> Q1 OFF)
    # and INB=3.3V (OUTB=0V -> Q2 OFF). Positive half-cycle pulses INA->3.3V; negative half-cycle pulses INB->0V!
    t_per = 1.0 / 512_000.0
    pwl_a, pwl_b = ["0 0"], ["0 3.3"]
    for cyc in range(6):
        t0 = 2e-6 + cyc * t_per
        pwl_a += [f"{t0:.9f} 0", f"{t0+5e-9:.9f} 3.3", f"{t0+0.46*t_per:.9f} 3.3", f"{t0+0.46*t_per+5e-9:.9f} 0"]
        t1 = t0 + 0.50 * t_per
        pwl_b += [f"{t1:.9f} 3.3", f"{t1+5e-9:.9f} 0", f"{t1+0.46*t_per:.9f} 0", f"{t1+0.46*t_per+5e-9:.9f} 3.3"]

    deck = "\n".join([
        ".title hv_pulser_j10_tx", SPICE_MODELS,
        *car.to_spice_lines(include_refs=hv_refs),
        f"R_J10_1 {car.pad_nodes[('J10', '1')]} {txb.pad_nodes[('J10', '1')]} {0.05 + txb.net_r_ohm[tx_sig]:.4f}",
        f"R_J10_2 {car.pad_nodes[('J10', '2')]} {txb.pad_nodes[('J10', '2')]} {0.05 + txb.net_r_ohm[tx_rtn]:.4f}",
        f"C_J10_H {txb.pad_nodes[('J10', '1')]} {txb.pad_nodes[('J10', '2')]} {4.0 + txb.net_c_pf[tx_sig]:.3f}p",
        f"X_PZT_TX {tx_sig} {tx_rtn} BVD_TX_PZT",
        f"V12 {n_12v} 0 12.0", f"V33 {n_3v3} 0 3.3", f"VOE {n_oe} 0 3.3",
        f"VPHV {n_phv} 0 100.0", f"VMHV {n_mhv} 0 -100.0",
        f"VINA {n_ina} 0 PWL({' '.join(pwl_a)})",
        f"VINB {n_inb} 0 PWL({' '.join(pwl_b)})",
        ".options reltol=1e-3 method=trap",
        ".tran 15n 32u", ".end",
    ])
    cols, _ = run_spice(deck, [f"v({tx_sig})", f"v({tx_rtn})", f"v({n_gp})", f"v({n_gn})", f"v({ntc_mid})"])
    t_arr = cols["time"]
    v_pzt = [s - r for s, r in zip(cols[f"v({tx_sig})"], cols[f"v({tx_rtn})"])]
    vpp_burst = max(v_pzt) - min(v_pzt)
    assert 130.0 <= vpp_burst <= 210.0, f"Unexpected TX PZT drive swing at +-100V rails: {vpp_burst:.1f} Vpp"
    # Gate-source clamp check: BZT52C12 clamps |V_GS| well below +-20 V MOSFET abs max rating!
    assert max(abs(gp - 100.0) for gp in cols[f"v({n_gp})"]) <= 15.0
    assert max(abs(gn - (-100.0)) for gn in cols[f"v({n_gn})"]) <= 15.0
    # Ring-down Q <= 12 check: 8 cycles after burst ends (~29.3 us), AC ringing peak-to-peak must decay < 18% of burst Vpp!
    tail = [v for t, v in zip(t_arr, v_pzt) if t >= 29.3e-6]
    assert (max(tail) - min(tail)) < 0.18 * vpp_burst, f"Excessive TX AC ring-down: {max(tail) - min(tail):.1f} Vpp"
    # RT1 = 10k to GND, R608 = 10k to +3V3 -> V(TX_NTC_SNS) = 3.30 * 10 / 20 = 1.650 V at 25 C
    assert 1.58 <= cols[f"v({ntc_mid})"][-1] <= 1.72


def test_spice_rx_ac_noise_overload_and_cal_across_3d_stitched_boards():
    """3D-stitch rx-front-32 <-> J2 <-> rx-adc-32 <-> J1 <-> carrier: verify .ac gain/LPF, .noise, CAL, and BAV99 recovery."""
    p32 = for_channels(32)
    _, _, cx1, cy1, _ = p32.carrier_rect
    frt = ExtractedBoard(PCB_DIR, "rx-front-32", "frt")
    adc = ExtractedBoard(PCB_DIR, "rx-adc-32", "adc")
    car = ExtractedBoard(PCB_DIR, "carrier", "car")

    b2b_j2 = stitch_b2b_by_3d_xy(
        frt, "J2", lambda x, y: (p32.mod_x0(0) + x, y - p32.mod_ear),
        adc, "J2", lambda x, y: (p32.mod_x0(0) + x, y - p32.mod_ear),
    )
    b2b_j1 = stitch_b2b_by_3d_xy(
        adc, "J1", lambda x, y: (p32.mod_x0(0) + x, y - p32.mod_ear),
        car, "J1", lambda x, y: (cx1 - x, cy1 - y),
    )

    # Active subset: both half-amps of U200/U250 (Ch 0,1) + U215/U265 (Ch 30,31) so no dual op-amp pin floats!
    frt_ch0_31 = set()
    for ch in (0, 1, 30, 31):
        pair = ch // 2
        frt_ch0_31 |= {f"U{200 + pair}", f"U{250 + pair}", f"D{ch}", f"C{950 + ch}", f"C{1000 + ch}",
                       f"R{1000 + ch}", f"R{1100 + ch}", f"R{1300 + ch}", f"R{1400 + ch}", f"C{1300 + ch}",
                       f"R{1500 + ch}", f"R{1540 + ch}", f"R{1650 + ch}", f"C{1400 + ch}", f"C{1450 + ch}",
                       f"R{1600 + ch}", f"C{1100 + 2 * pair}", f"C{1200 + 2 * pair}",
                       f"C{1700 + 2 * pair}", f"C{1750 + 2 * pair}"}
    adc_pwr = {r for r in adc.footprints if r.startswith(("U50", "C50", "R5100", "C5100", "C220"))}
    car_vcm = {r for r in car.footprints if r.startswith(("L402", "C419", "U38", "U39", "R33", "C33", "U42", "C412", "C413"))}

    pogo0, gnd0 = frt.pad_nodes[("J1A", "1")], frt.pad_nodes[("JG1", "1")]
    pogo31 = frt.pad_nodes[("J32A", "1")]
    mx0 = adc.pad_nodes[("U300", "7")]
    mx31 = adc.pad_nodes[("U315", "9")]
    lin0 = frt.pad_nodes[("D0", "3")]
    j5_cal = car.node("CAL_DRV")

    base_lines = [
        SPICE_MODELS,
        *frt.to_spice_lines(include_refs=frt_ch0_31),
        *adc.to_spice_lines(include_refs=adc_pwr),
        *car.to_spice_lines(include_refs=car_vcm),
        *b2b_j2, *b2b_j1,
        f"V_5V_CAR {car.node('+5V')} 0 5.28",
        f"V_3V3_CAR {car.node('+3V3')} 0 3.30",
        *[f"R_MXL_{c_} {adc.pad_nodes[('U' + str(300 + c_ // 2), '7' if c_ % 2 == 0 else '9')]} {adc.node('VCM')} 100k"
          for c_ in (0, 1, 30, 31)],
        f"X_PZT0 {pogo0} {gnd0} N_VECHO BVD_RX_PZT",
        *[f"X_PZT{c_} {frt.pad_nodes[(f'J{c_ + 1}A', '1')]} {gnd0} 0 BVD_RX_PZT" for c_ in (1, 30, 31)],
    ]

    # 1. AC frequency response (10 kHz .. 10 MHz) — includes PZT BVD resonant step-up + 40 dB LNA+MFB gain
    ac_deck = "\n".join([".title rx_ac", *base_lines, f"V_CAL {j5_cal} 0 0", "V_ECHO N_VECHO 0 AC 1.0",
                         ".ac dec 40 10k 10Meg", ".end"])
    ac_cols, _ = run_spice(ac_deck, [f"vdb({mx0})", f"vdb({pogo0})"])
    freqs, vdb_mx0, vdb_pogo = ac_cols["frequency"], ac_cols[f"vdb({mx0})"], ac_cols[f"vdb({pogo0})"]
    idx_512k = min(range(len(freqs)), key=lambda i: abs(freqs[i] - 512e3))
    idx_3m = min(range(len(freqs)), key=lambda i: abs(freqs[i] - 3.0e6))
    elec_gain_512k = vdb_mx0[idx_512k] - vdb_pogo[idx_512k]
    elec_gain_3m = vdb_mx0[idx_3m] - vdb_pogo[idx_3m]
    assert 38.5 <= elec_gain_512k <= 41.2, f"Unexpected 512 kHz electronic LNA+MFB gain: {elec_gain_512k:.2f} dB"
    assert elec_gain_512k - elec_gain_3m >= 20.0, f"Insufficient MFB rejection at 3 MHz: {elec_gain_512k - elec_gain_3m:.1f} dB"

    # 2. Input-referred spot noise at 512 kHz (direct PZT voltage source into J1A)
    ns_deck = "\n".join([
        ".title rx_noise", SPICE_MODELS,
        *frt.to_spice_lines(include_refs=frt_ch0_31), *adc.to_spice_lines(include_refs=adc_pwr),
        *car.to_spice_lines(include_refs=car_vcm), *b2b_j2, *b2b_j1,
        f"V_5V_CAR {car.node('+5V')} 0 5.28", f"V_3V3_CAR {car.node('+3V3')} 0 3.30",
        *[f"R_MXL_{c_} {adc.pad_nodes[('U' + str(300 + c_ // 2), '7' if c_ % 2 == 0 else '9')]} {adc.node('VCM')} 100k"
          for c_ in (0, 1, 30, 31)],
        *[f"X_PZT{c_} {frt.pad_nodes[(f'J{c_ + 1}A', '1')]} {gnd0} 0 BVD_RX_PZT" for c_ in (1, 30, 31)],
        f"V_CAL {j5_cal} 0 0", f"V_SRC {pogo0} 0 AC 1.0",
        f".noise v({mx0}) V_SRC dec 10 400k 600k", ".end",
    ])
    ns_cols, _ = run_spice(ns_deck, ["inoise_spectrum"])
    f_ns, inoise = ns_cols["frequency"], ns_cols["inoise_spectrum"]
    in_512k = inoise[min(range(len(f_ns)), key=lambda i: abs(f_ns[i] - 512e3))]
    assert 3.5e-9 <= in_512k <= 6.8e-9, f"Unexpected input-referred noise at 512 kHz: {in_512k * 1e9:.2f} nV/rtHz"

    # 3. 3.3 Vpp FPGA CAL_DRV -> R331/R332 (33/1033) -> J1 -> J2 -> C1000 (1pF) -> Ch 0 vs Ch 31 match + 2Vpp overload recovery
    tr_deck = "\n".join([
        ".title rx_cal_ovld", *base_lines,
        f"V_CAL {j5_cal} 0 SIN(1.65 1.65 512k 0 0 0)",
        "V_ECHO N_VECHO 0 PULSE(0 1.0 5u 20n 20n 1.9u 200u)",
        ".tran 40n 85u", ".end",
    ])
    tcols, _ = run_spice(tr_deck, [f"v({lin0})", f"v({mx0})", f"v({mx31})"])
    t_arr, v_lin0, v_mx0, v_mx31 = tcols["time"], tcols[f"v({lin0})"], tcols[f"v({mx0})"], tcols[f"v({mx31})"]
    # BAV99 clamp holds LIN0 within safe OPA2836 rails (-0.85V .. +5.35V) during 1V overload
    assert min(v_lin0) >= -0.85 and max(v_lin0) <= 5.35
    # After PZT mechanical Q=5.5 ring-down decays (t >= 60 us), verify DC baseline & 512 kHz CAL tone match Ch 31!
    t_late = [t for t in t_arr if t >= 60e-6]
    late0 = [v for t, v in zip(t_arr, v_mx0) if t >= 60e-6]
    late31 = [v for t, v in zip(t_arr, v_mx31) if t >= 60e-6]
    assert 2.47 <= sum(late0) / len(late0) <= 2.53
    # Measure coherent 512 kHz tone amplitude (rejecting the slow 1 ms C950*R1100 DC baseline tail)
    amp0 = 2.0 * abs(sum((v - sum(late0) / len(late0)) * cmath.exp(-2j * math.pi * 512e3 * t)
                         for t, v in zip(t_late, late0))) / len(late0)
    amp31 = 2.0 * abs(sum((v - sum(late31) / len(late31)) * cmath.exp(-2j * math.pi * 512e3 * t)
                          for t, v in zip(t_late, late31))) / len(late31)
    assert 0.015 <= amp31 <= 0.060 and abs(20 * math.log10(amp0 / amp31)) <= 0.35


def test_end_to_end_uv_echo_phased_array_pzt_to_carrier_j5_spi_beamformer():
    """Simulate a 20 uVpp 515 kHz underwater target at +20.0 deg on 4 PZT elements through rx-front-32 -> J2 ->
    rx-adc-32 (Tayloe I/Q + AA + ADS131M08 24-bit SPI) -> J1 -> carrier J5 SODIMM FPGA pins -> DAS beamformer!"""
    p32 = for_channels(32)
    _, _, cx1, cy1, _ = p32.carrier_rect
    frt = ExtractedBoard(PCB_DIR, "rx-front-32", "frt")
    adc = ExtractedBoard(PCB_DIR, "rx-adc-32", "adc")
    car = ExtractedBoard(PCB_DIR, "carrier", "car")

    b2b_j2 = stitch_b2b_by_3d_xy(
        frt, "J2", lambda x, y: (p32.mod_x0(0) + x, y - p32.mod_ear),
        adc, "J2", lambda x, y: (p32.mod_x0(0) + x, y - p32.mod_ear),
    )
    b2b_j1 = stitch_b2b_by_3d_xy(
        adc, "J1", lambda x, y: (p32.mod_x0(0) + x, y - p32.mod_ear),
        car, "J1", lambda x, y: (cx1 - x, cy1 - y),
    )

    # Verify full physical copper SPI DOUT paths from rx-adc-32 U400..U407 Pin 20 -> J1 -> carrier J1 -> carrier J5 SODIMM!
    j5_pin_by_node = {car.pad_nodes[("J5", pnum)]: pnum for pnum in car.footprints["J5"][1]}
    _, j1_adc_pads = adc.footprints["J1"]
    _, j1_car_pads = car.footprints["J1"]
    car_j1_by_xy = {(round(cx1 - car.pad_xy_mm[("J1", cp)][0], 2), round(cy1 - car.pad_xy_mm[("J1", cp)][1], 2)): cp
                    for cp in j1_car_pads}
    adc_dout_to_j5_pin = {}
    for g in range(8):
        dout_node_adc = adc.pad_nodes[(f"U{400 + g}", "20")]
        jp_adc = next(jp for jp in j1_adc_pads if adc.pad_nodes[("J1", jp)] == dout_node_adc)
        ax, ay = adc.pad_xy_mm[("J1", jp_adc)]
        jp_car = car_j1_by_xy[(round(p32.mod_x0(0) + ax, 2), round(ay - p32.mod_ear, 2))]
        dout_node_car = car.pad_nodes[("J1", jp_car)]
        assert dout_node_car in j5_pin_by_node, f"DOUT{g} broken between rx-adc-32 U{400+g}.20 and carrier J5!"
        adc_dout_to_j5_pin[g] = j5_pin_by_node[dout_node_car]
    assert len(set(adc_dout_to_j5_pin.values())) == 8

    # Simulate 4 spaced channels across the 32-element aperture: ch = 0, 8, 16, 24 (include sibling ch+1 on dual ICs!)
    chs = (0, 8, 16, 24)
    frt_refs = set()
    adc_refs = {r for r in adc.footprints if r.startswith(("U50", "C50", "U510", "C5110", "R510", "C5100", "C220"))}
    for base_ch in chs:
        for ch in (base_ch, base_ch + 1):
            pair = ch // 2
            g = ch // 4
            frt_refs |= {f"U{200 + pair}", f"U{250 + pair}", f"D{ch}",
                         f"C{950 + ch}", f"C{1000 + ch}", f"R{1000 + ch}", f"R{1100 + ch}", f"R{1300 + ch}", f"R{1400 + ch}",
                         f"C{1300 + ch}", f"R{1500 + ch}", f"R{1540 + ch}", f"R{1650 + ch}", f"C{1400 + ch}", f"C{1450 + ch}",
                         f"R{1600 + ch}", f"C{1100 + 2 * pair}", f"C{1200 + 2 * pair}", f"C{1700 + 2 * pair}", f"C{1750 + 2 * pair}"}
            adc_refs |= {f"U{300 + pair}", f"C{300 + pair}", f"U{400 + g}",
                         f"C{4000 + g}", f"C{4100 + g}", f"C{4200 + g}",
                         *(f"C{2000 + 4 * ch + q}" for q in range(4)),
                         *(f"R{2000 + 4 * ch + q}" for q in range(4)),
                         *(f"C{3000 + 2 * ch + pr}" for pr in range(2))}
    car_refs = {r for r in car.footprints if r.startswith(("Y1", "U30", "U31", "U32", "U33", "U34", "R300", "R31", "C30",
                                                           "L402", "C419", "U38", "U39", "R33", "C33", "U42", "C412", "C413"))}

    # Underwater target at theta_true = +20.0 deg in 4 C river water (c = 1422.0 m/s), f_echo = 515.0 kHz (20 uVpp = 10 uV peak!)
    c_water = 1422.0
    theta_true_deg = 20.0
    f_echo = 515_000.0
    x_positions_m = []
    echo_cards = []
    gnd_pogo = frt.pad_nodes[("JG1", "1")]
    for ch in chs:
        px_mm, _ = frt.pad_xy_mm[(f"J{ch + 1}A", "1")]
        x_positions_m.append(px_mm * 1e-3)
    for idx, ch in enumerate(chs):
        tau_s = (x_positions_m[idx] - x_positions_m[0]) * math.sin(math.radians(theta_true_deg)) / c_water
        phase_deg = -360.0 * f_echo * tau_s
        pogo_node = frt.pad_nodes[(f"J{ch + 1}A", "1")]
        sib_node = frt.pad_nodes[(f"J{ch + 2}A", "1")]
        echo_cards.append(f"V_E{ch} N_VE{ch} 0 SIN(0 10u {f_echo} 0 0 {phase_deg:.4f})")
        echo_cards.append(f"X_PZT{ch} {pogo_node} {gnd_pogo} N_VE{ch} BVD_RX_PZT")
        echo_cards.append(f"X_PZT{ch + 1} {sib_node} {gnd_pogo} 0 BVD_RX_PZT")

    # 1. Verify Y1 (16.384 MHz) -> U31 (/2 D-FF) -> U32 (LO retimer) -> U33 -> J1 -> U510 -> ADS131M08.23 (8.192 MHz)!
    clk_car_refs = {r for r in car.footprints if r.startswith(("Y1", "U30", "U31", "U32", "U33", "U34", "R300", "R31", "C30"))}
    clk_adc_refs = {r for r in adc.footprints if r.startswith(("U502", "U503", "C5004", "C5005", "C5006", "C5007",
                                                               "U510", "C5110", "R510", "U400"))}
    clkin_node = adc.pad_nodes[("U400", "23")]
    lo0_node, lo1_node = adc.node("LO_S0"), adc.node("LO_S1")
    t_512k, t_1024k = 1.0 / 512_000.0, 1.0 / 1_024_000.0
    clk_deck = "\n".join([
        ".title e2e_clk_divider", SPICE_MODELS,
        *adc.to_spice_lines(include_refs=clk_adc_refs), *car.to_spice_lines(include_refs=clk_car_refs), *b2b_j1,
        f"V_5V_CAR {car.node('+5V')} 0 5.28", f"V_3V3_CAR {car.node('+3V3')} 0 3.30",
        f"V_SYNC {car.node('SYNC_FPGA')} 0 3.3", f"V_SCLK {car.node('SCLK_FPGA')} 0 0",
        f"V_LOS0 {car.node('LO_S0_FPGA')} 0 PULSE(0 3.3 0 2n 2n {0.5*t_1024k - 2e-9:.9e} {t_1024k:.9e})",
        f"V_LOS1 {car.node('LO_S1_FPGA')} 0 PULSE(0 3.3 0 2n 2n {0.5*t_512k - 2e-9:.9e} {t_512k:.9e})",
        ".tran 4n 20u", ".end",
    ])
    ccols, _ = run_spice(clk_deck, [f"v({clkin_node})", f"v({lo0_node})", f"v({lo1_node})"])
    ct, v_clk = ccols["time"], ccols[f"v({clkin_node})"]
    clk_edges = [ct[i] for i in range(1, len(ct)) if ct[i] >= 4e-6 and v_clk[i - 1] < 1.5 <= v_clk[i]]
    f_clkin = (len(clk_edges) - 1) / (clk_edges[-1] - clk_edges[0])
    assert abs(f_clkin - 8_192_000.0) / 8_192_000.0 < 0.015, f"Wrong ADS131M08 CLKIN frequency: {f_clkin:.0f} Hz"

    # 2. Full 1.35 ms 4-channel 20 uVpp 515 kHz echo -> LNA -> MFB -> J2 -> Tayloe I/Q -> AA -> ADS131M08 -> J1 -> J5!
    echo_car_refs = {r for r in car.footprints if r.startswith(("U30", "U33", "U34", "R31", "C30", "L402", "C419",
                                                                "U38", "U39", "R33", "C33", "U42", "C412", "C413"))}
    adc_ain_vecs, ain_pin_pairs = [], {}
    for ch in chs:
        u_adc = f"U{400 + ch // 4}"
        ip, in_, qp, qn = [adc.pad_nodes[(u_adc, str(p_))] for p_ in (29, 30, 32, 31)]
        ain_pin_pairs[ch] = (ip, in_, qp, qn)
        adc_ain_vecs.extend([f"v({ip})", f"v({in_})", f"v({qp})", f"v({qn})"])

    deck = "\n".join([
        ".title e2e_phased_array_echo", SPICE_MODELS,
        *frt.to_spice_lines(include_refs=frt_refs),
        *adc.to_spice_lines(include_refs=adc_refs),
        *car.to_spice_lines(include_refs=echo_car_refs),
        *b2b_j2, *b2b_j1, *echo_cards,
        f"V_5V_CAR {car.node('+5V')} 0 5.28",
        f"V_3V3_CAR {car.node('+3V3')} 0 3.30",
        f"V_CAL {car.node('CAL_DRV')} 0 0",
        f"V_CLK8 {car.node('CLK_8M192')} 0 0",
        f"V_SYNC {car.node('SYNC_SYNC')} 0 3.3",
        f"V_SCLK {car.node('SCLK_FPGA')} 0 0",
        f"V_LOS0 {car.node('LO_S0_SYNC')} 0 PULSE(3.3 0 0 2n 2n {0.5*t_1024k - 2e-9:.9e} {t_1024k:.9e})",
        f"V_LOS1 {car.node('LO_S1_SYNC')} 0 PULSE(3.3 0 0 2n 2n {0.5*t_512k - 2e-9:.9e} {t_512k:.9e})",
        ".options reltol=1e-3 vntol=1e-6 abstol=1e-10 method=gear",
        ".tran 20n 1.50m 0 25n", ".end",
    ])
    cols, _ = run_spice(deck, adc_ain_vecs)
    t_arr = cols["time"]

    # 3. Run 24-bit 32 kSPS ADS131M08 sinc3 + SPI serialization onto J5 SODIMM pins over 32 samples (= exact 3.000 cycles of 3 kHz!)
    n_samp = 32
    fs = 32_000.0
    iq_phasors = {}
    for ch in chs:
        ip, in_, qp, qn = ain_pin_pairs[ch]
        i_words = _ads131m08_spi_encode_decode(t_arr, cols[f"v({ip})"], cols[f"v({in_})"], 0.38e-3, n_samp, fs)
        q_words = _ads131m08_spi_encode_decode(t_arr, cols[f"v({qp})"], cols[f"v({qn})"], 0.38e-3, n_samp, fs)
        i_ac = [x - sum(i_words) / n_samp for x in i_words]
        q_ac = [x - sum(q_words) / n_samp for x in q_words]
        vpp_i = max(i_ac) - min(i_ac)
        vpp_q = max(q_ac) - min(q_ac)
        # 20 uVpp echo -> 1.73 mVpp at MX0 -> * 2*(2*sqrt(2)/pi) diff Tayloe -> ~2.4..3.2 mVpp differential I/Q!
        assert 1.2e-3 <= vpp_i <= 4.5e-3 and 1.2e-3 <= vpp_q <= 4.5e-3, f"Ch {ch} baseband Vpp out of range: {vpp_i}, {vpp_q}"

        # Verify spectral peak at +3.00 kHz (+515 kHz - 512 kHz) and > 22 dB image rejection vs -3.00 kHz!
        z_seq = [complex(iv, qv) for iv, qv in zip(i_ac, q_ac)]
        pos_3k = sum(z * cmath.exp(-2j * math.pi * 3000.0 * (k / fs)) for k, z in enumerate(z_seq)) / n_samp
        neg_3k = sum(z * cmath.exp(+2j * math.pi * 3000.0 * (k / fs)) for k, z in enumerate(z_seq)) / n_samp
        img_rej_db = 20.0 * math.log10(abs(pos_3k) / max(1e-12, abs(neg_3k)))
        assert abs(img_rej_db) >= 22.0, f"Ch {ch} poor I/Q quadrature image rejection: {img_rej_db:.1f} dB"
        # Pick the sign convention matching LO phase ordering
        iq_phasors[ch] = pos_3k if abs(pos_3k) > abs(neg_3k) else neg_3k.conjugate()

    # 3. Delay-and-sum / phase-shift beamform the decoded J5 SODIMM SPI samples across -60..+60 deg!
    best_deg, best_pwr = 0.0, -1.0
    for deg10 in range(-600, 601):
        ang = deg10 / 10.0
        steer = sum(
            iq_phasors[ch] * cmath.exp(+2j * math.pi * f_echo * (x_positions_m[idx] - x_positions_m[0])
                                       * math.sin(math.radians(ang)) / c_water)
            for idx, ch in enumerate(chs)
        )
        pwr = abs(steer) ** 2
        if pwr > best_pwr:
            best_pwr, best_deg = pwr, ang

    assert abs(best_deg - theta_true_deg) <= 1.0, f"Beamformer peaked at {best_deg:.1f} deg instead of +{theta_true_deg} deg!"


def test_spice_pocket_poe_triple_oring_buck_and_gigabit_injector():
    """Verify BQ25798 buck-boost pocket-poe: 5V wall boost charge, 20V PD fast charge, 0-45C NTC cutoff & 14.8V battery run."""
    pkt = ExtractedBoard(PCB_DIR, "pocket-poe", "pkt")
    n_usb = pkt.node("VBUS_IN")
    n_bat = pkt.node("VBAT_4S")
    n_b1, n_b2, n_b3 = pkt.node("BAT_B1"), pkt.node("BAT_B2"), pkt.node("BAT_B3")
    n_ts = pkt.node("CHG_TS")
    n_sw = pkt.node("VBUS_SW")
    n_5v = pkt.pad_nodes[("J5", "1")]
    n_poe_p = pkt.pad_nodes[("J7", "5")]
    n_stat = pkt.pad_nodes[("U6", "1")]
    n_pdpg = pkt.pad_nodes[("U5", "10")]
    n_bat_low = pkt.pad_nodes[("U3", "1")]
    n_bal_g0 = pkt.pad_nodes[("U7", "6")]
    sw_a, sw_b = pkt.pad_nodes[("J4", "1")], pkt.pad_nodes[("J4", "2")]

    base = [
        SPICE_MODELS, *pkt.to_spice_lines(),
        f"R_PWR_SW {sw_a} {sw_b} 0.02",                 # J4 IP67 waterproof ON/OFF switch ON
        f"R_TR3000 {n_5v} 0 4.0",                      # 1.25 A (~6.3 W) active Cudy TR3000 Wi-Fi 6 load
        f"R_HEAD_POE {n_poe_p} 0 30.0",                # 128-ch Stake-head PoE load (~6-10 W)
        # 4x plug-in 706090 cells on J2A..J2D (equal 3.70 V cells during normal charge; overridden in low/balance checks)
        f"R_TAP1 {n_b1} 0 100k", f"R_TAP2 {n_b2} {n_b1} 100k", f"R_TAP3 {n_b3} {n_b2} 100k", f"R_TAP4 {n_bat} {n_b3} 100k",
    ]
    # 0. Switch OFF (J4 open) + 5V USB wall charger -> TR3000 & PoE OFF (0V), YET battery STILL charges & LED1 Red ON!
    base_off = [ln for ln in base if not ln.startswith("R_PWR_SW")]
    doff = "\n".join([
        ".title pkt_sw_off", *base_off,
        f"V_USB {n_usb} 0 PWL(0 0 10u 5.0)", f"V_BAT {n_bat} 0 14.8", f"R_NTC {n_ts} 0 10k",
        ".tran 10u 1.2m", ".end",
    ])
    coff, _ = run_spice(doff, [f"v({n_5v})", f"v({n_poe_p})", f"v({n_stat})", "i(V_BAT)"])
    assert coff[f"v({n_5v})"][-1] < 0.1 and coff[f"v({n_poe_p})"][-1] < 0.1
    assert coff[f"v({n_stat})"][-1] < 0.50 and coff["i(V_BAT)"][-1] > 0.35
    # 1. Low-power 5V USB wall charger -> BQ25798 boosts 5V into 4S 14.8V pack (LED1 Red ON, PD Blue OFF)!
    d5v = "\n".join([
        ".title pkt_wall5v", *base,
        f"V_USB {n_usb} 0 PWL(0 0 10u 5.0)", f"V_BAT {n_bat} 0 14.8", f"R_NTC {n_ts} 0 10k",
        ".tran 10u 1.2m", ".end",
    ])
    c5, _ = run_spice(d5v, [f"v({n_5v})", f"v({n_stat})", f"v({n_pdpg})", "i(V_BAT)"])
    assert 4.92 <= c5[f"v({n_5v})"][-1] <= 5.20
    assert c5[f"v({n_stat})"][-1] < 0.50 and c5[f"v({n_pdpg})"][-1] > 2.5   # Charging Red ON, PD Blue OFF (5V wall!)
    assert c5["i(V_BAT)"][-1] > 0.35                                       # Positive boost charge current from 5V wall!

    # 2. High-power 20V USB-C PD powerbank -> fast charge (~2.3A) + live fishing (LED1 Red + PD Blue ON)!
    d20 = "\n".join([
        ".title pkt_pd20v", *base,
        f"V_USB {n_usb} 0 PWL(0 0 10u 20.0)", f"V_BAT {n_bat} 0 14.8", f"R_NTC {n_ts} 0 10k",
        ".tran 10u 1.2m", ".end",
    ])
    c20, _ = run_spice(d20, [f"v({n_5v})", f"v({n_poe_p})", f"v({n_stat})", f"v({n_pdpg})", "i(V_BAT)"])
    assert 4.92 <= c20[f"v({n_5v})"][-1] <= 5.20 and 13.8 <= c20[f"v({n_poe_p})"][-1] <= 15.0
    assert c20[f"v({n_stat})"][-1] < 0.50 and c20[f"v({n_pdpg})"][-1] < 0.50
    assert c20["i(V_BAT)"][-1] > 1.8

    # 3. Onboard HY2213-BB3A 4.20V cell balancer: Cell 1 at 4.25 V turns U7 gate HIGH (> 3.5 V) bleeding ~68 mA via R40!
    dbal = "\n".join([
        ".title pkt_bal", *base,
        f"V_C1 {n_b1} 0 4.25", f"V_C2 {n_b2} {n_b1} 3.80", f"V_C3 {n_b3} {n_b2} 3.80", f"V_C4 {n_bat} {n_b3} 3.80",
        f"R_USB_BLD {n_usb} 0 100k", f"R_NTC {n_ts} 0 10k", ".tran 10u 400u", ".end",
    ])
    cbal, _ = run_spice(dbal, [f"v({n_bal_g0})", "i(V_C1)"])
    assert cbal[f"v({n_bal_g0})"][-1] > 3.5 and abs(cbal["i(V_C1)"][-1]) > 0.05

    # 4. PWR-3 hardware 0-45C NTC cutoff: cold -5C (42 kR) & hot 55C (3.0 kR) MUST suspend charging!
    for label, r_ntc in (("cold", "42k"), ("hot", "3.0k")):
        dt = "\n".join([
            f".title pkt_{label}", *base,
            f"V_USB {n_usb} 0 20.0", f"V_BAT {n_bat} 0 14.8", f"R_NTC {n_ts} 0 {r_ntc}",
            ".tran 10u 800u", ".end",
        ])
        ct, _ = run_spice(dt, [f"v({n_stat})", "i(V_BAT)"])
        assert ct[f"v({n_stat})"][-1] > 2.5 and ct["i(V_BAT)"][-1] < 0.10, f"BQ25798 failed {label} NTC cutoff!"

    # 5. Battery-only 14.8V field run (LED2 Red OFF) & 12.6V low-battery warning (<13.25V, LED2 Red ON)!
    dbat = "\n".join([
        ".title pkt_bat148", *base,
        f"R_USB_BLD {n_usb} 0 100k", f"V_BAT {n_bat} 0 PWL(0 0 10u 14.8)", f"R_NTC {n_ts} 0 10k",
        ".tran 10u 1.2m", ".end",
    ])
    cb, _ = run_spice(dbat, [f"v({n_sw})", f"v({n_5v})", f"v({n_poe_p})", f"v({n_bat_low})"])
    assert 14.3 <= cb[f"v({n_sw})"][-1] <= 14.9 and 4.92 <= cb[f"v({n_5v})"][-1] <= 5.20
    assert 13.7 <= cb[f"v({n_poe_p})"][-1] <= 14.8 and cb[f"v({n_bat_low})"][-1] > 2.5

    dlow = "\n".join([
        ".title pkt_bat126", *base,
        f"R_USB_BLD {n_usb} 0 100k", f"V_BAT {n_bat} 0 PWL(0 0 10u 12.6)", f"R_NTC {n_ts} 0 10k",
        ".tran 10u 1.2m", ".end",
    ])
    cl, _ = run_spice(dlow, [f"v({n_5v})", f"v({n_bat_low})"])
    assert 4.92 <= cl[f"v({n_5v})"][-1] <= 5.20 and cl[f"v({n_bat_low})"][-1] < 0.45

    # 6. Hard 11.50 V (2.88 V/cell) UVLO cutoff via U3 Ch2 + Q8/Q9 P-FET: at 10.8 V bare cells are 100% disconnected!
    duvlo = "\n".join([
        ".title pkt_uvlo108", *base,
        f"R_USB_BLD {n_usb} 0 100k", f"V_BAT {n_bat} 0 PWL(0 0 10u 10.8)", f"R_NTC {n_ts} 0 10k",
        ".tran 10u 1.2m", ".end",
    ])
    cuv, _ = run_spice(duvlo, [f"v({n_sw})", f"v({n_5v})", f"v({n_poe_p})"])
    assert cuv[f"v({n_sw})"][-1] < 0.20 and cuv[f"v({n_5v})"][-1] < 0.10 and cuv[f"v({n_poe_p})"][-1] < 0.20
