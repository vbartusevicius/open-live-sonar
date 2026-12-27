"""End-to-end board-extracted SPICE (libngspice) for the pocket-poe board.

Strictly extracts physical copper connectivity & trace/via parasitics from the routed
`.kicad_pcb` and component RLC/MPN values from `*_bom_jlc.csv` / `*_external_bom.csv`
(zero imports from circuit.py or the deleted legacy carrier/split modules). The legacy
32/128-ch carrier / rx-front / rx-adc / tx-board SPICE tests were removed with the
archived stake head (ADR-0041); this file now covers only the surviving pocket-poe board.
"""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT / "hardware" / "pipeline")]

from fls_pcb.spice_extract import ExtractedBoard  # noqa: E402
from fls_pcb.spice_models import SPICE_MODELS, run_spice  # noqa: E402

PCB_DIR = ROOT / "build" / "pcb" / "mimo-4x64"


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
