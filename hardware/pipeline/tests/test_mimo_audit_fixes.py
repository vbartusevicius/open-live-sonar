"""Regression tests for the independent-audit findings on the mimo-4x64 boards.

Each test pins one confirmed defect so it cannot silently regress:
  1. TS5A23159DGSR DGS pad 9 = NC1, pad 10 = COM1 (TI SCDS201H p.3) - was swapped.
  2. Wurth 62000821121 header LCSC = C5536468 (C192576 resolves to an AO4482 MOSFET).
  3. Carrier 12 V input: 5.08 mm screw terminal + 2 A PTC + AO4407A reverse-polarity P-FET
     (JST-PH 2 A pin was undersized; no series-diode-only protection).
  4. HV net-class clearance >= 1.0 mm for +-85 V (IPC-2221B B2, 170 V rail-to-rail).
  5. MD1213 polarity: NCO high -> +HV (DS20005713B p.7 truth table).
  6. mimo-pvdf-array: 64 strips @ 1.49 mm, pin-n <-> pin-n to RX J_PVDF, GND landing ring.
  7. G2474CE centre taps wired (Bob-Smith + PHY CT bypass), not left nc.
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "hardware" / "pipeline"))

from fls_pcb import pinouts  # noqa: E402
from fls_pcb.mimo_4x64 import (  # noqa: E402
    PVDF_PITCH, mimo_carrier_circuit, mimo_pvdf_array_circuit, mimo_rx_32_circuit,
    mimo_tx_4ch_circuit,
)
from fls_pcb.mimo_catalog import resolve_mimo_part  # noqa: E402
from fls_pcb.part_catalog import LIB  # noqa: E402


def test_ts5a23159_dgs_pad9_nc1_pad10_com1():
    tab = pinouts.load()["TS5A23159DGSR"]["pins"]
    assert tab["9"] == "NC1" and tab["10"] == "COM1", "TS5A23159 DGS pins 9/10 regressed (SCDS201H p.3)"


def test_header_lcsc_not_the_mosfet():
    assert LIB["HDR_2X4_THT"].lcsc == "C5536468", "62000821121 LCSC must be C5536468, not dead C192576"


def test_carrier_12v_real_reverse_protection():
    c = mimo_carrier_circuit()
    assert c.parts["J_PWR"].kind == "term_2p_508", "J_PWR must be a >=10 A screw terminal, not JST-PH"
    assert c.parts["F_FUSE"].kind == "ptc_1812" and c.parts["Q_REV"].kind == "soic8"
    nets = c.nets
    # P-FET: source pads face the fuse, drain pads face +12V_POE, gate on REV_GS RC node
    assert all((("Q_REV", p) in nets["+12V_F"]) for p in ("1", "2", "3"))
    assert all((("Q_REV", p) in nets["+12V_POE"]) for p in ("5", "6", "7", "8"))
    assert ("Q_REV", "4") in nets["REV_GS"]


def test_hv_voltage_difference_classes():
    src = (ROOT / "hardware" / "pipeline" / "build_mimo_boards.py").read_text()
    import re
    for cls in ("HVP", "HVN", "HVX"):
        m = re.search(rf'"{cls}":\s*\{{"clearance":\s*([0-9.]+)', src)
        assert m and float(m.group(1)) >= 1.0, f"{cls} net-class fallback clearance must be >= 1.0 mm (IPC-2221B B2)"
    # The voltage-difference DRU must relax same-domain pairs and component terminations,
    # never the HV<->LV separation.
    kbsrc = (ROOT / "hardware" / "pipeline" / "fls_pcb" / "kicad_board.py").read_text()
    assert "hv_dom_p" in kbsrc and "hv_dom_n" in kbsrc and "hv_lv" in kbsrc and "hv_term" in kbsrc


def test_no_router_gate_class_or_stubs():
    src = (ROOT / "hardware" / "pipeline" / "route.py").read_text()
    assert "Gates" not in src and "clearance 300" not in src, "300 um Gates class must stay removed"
    kb = (ROOT / "hardware" / "pipeline" / "fls_pcb" / "kicad_board.py").read_text()
    assert "qtc_esc" not in kb, "locked escape-stub machinery must stay removed"


def test_hv_monitor_present_on_tx_and_carrier():
    tx = mimo_tx_4ch_circuit()
    car = mimo_carrier_circuit()
    assert tx.parts["U_MON"].kind == "soic8", "TX needs the LM393LV HV-present comparator"
    mon = pinouts.pinmap("LM393BIDR")
    # positive rail window comparator: IN1P=sense, IN1N=OVP_REF
    assert ("U_MON", mon["IN1P"]) in tx.nets["HVM_P_SNS"]
    assert ("U_MON", mon["IN1N"]) in tx.nets["OVP_REF"]
    assert ("U_MON", mon["OUT1"]) in tx.nets["HV_MON_P"]
    assert ("U_MON", mon["OUT2"]) in tx.nets["HV_MON_N"]
    # negative rail sense must be offset positive (never below 0 V into the IC pin)
    assert ("R_MNN1", "1") in tx.nets["HVM_N_SNS"] or ("R_MNN1", "2") in tx.nets["HVM_N_SNS"]
    # Carrier: flags pinned to the SODIMM and pulled up to +3V3_SYS (LVCMOS33-safe)
    assert ("J_I9", "133") in car.nets["HV_MON_P"] and ("J_I9", "134") in car.nets["HV_MON_N"]
    assert car.parts["R_MPU1"].kind == "r0402" and car.parts["R_MPU2"].kind == "r0402"


def test_isense_and_snubber_ratings():
    tx = mimo_tx_4ch_circuit()
    assert tx.parts["R_IS"].kind == "r2512", "ISENSE 0.5R must be 2 W 2512 (was 0.5 W 1206)"
    assert tx.parts["R_SN"].kind == "r0805" and tx.parts["C_SN"].kind == "c1206", "HV switch snubber missing"


def test_md1213_nco_polarity_documented():
    tab = pinouts.load()["MD1213K6-G"]["pins"]
    assert tab["9"] == "OUTA" and tab["7"] == "OUTB", "MD1213 output pads regressed"
    # Contract file must state NCO high -> +HV (not -HV)
    contract = Path("/tmp/gate/sonar-contract.md")
    if contract.exists():
        txt = contract.read_text()
        assert "NCO high -> +HV" in txt, "contract must state NCO high -> +HV"


def test_magnetics_centre_taps_wired():
    c = mimo_carrier_circuit()
    for i in range(4):
        assert ("T1", pinouts.pinmap("G2474CE")[f"CT{i + 1}"]) in c.nets[f"CT_PHY{i}"]
        assert ("T1", pinouts.pinmap("G2474CE")[f"MCT{i + 1}"]) in c.nets[f"CT_CAB{i}"]


def test_pvdf_array_geometry_and_pin_map():
    c = mimo_pvdf_array_circuit()
    strips = sorted((r for r in c.parts if r.startswith("STRIP")), key=lambda r: int(r[5:]))
    assert len(strips) == 64
    xs = [c.parts[r].fixed[0] for r in strips]
    assert abs((xs[63] - xs[0]) - 63 * PVDF_PITCH) < 1e-6, "strip span must be 63 x 1.49 = 93.87 mm"
    # J_A pin i -> EL(i-1); J_B pin i -> EL(32+i-1)
    for i in range(32):
        assert ("J_A", str(i + 1)) in c.nets[f"EL{i}"]
        assert ("J_B", str(i + 1)) in c.nets[f"EL{i + 32}"]
    for i in range(64):
        assert (f"STRIP{i}", "1") in c.nets[f"EL{i}"]     # strip pad + merged tented via pad (same pin)
    for g in ("G_TOP", "G_L", "G_R"):
        assert (g, "1") in c.nets["GND"], "3-sided GND landing ring must be wired"
    # No GND rail may cross the strip field or the back connector row (bottom edge stays film-free)
    ys = {g: c.parts[g].fixed[1] for g in ("G_TOP", "G_L", "G_R")}
    assert ys["G_TOP"] < 3.0, "top rail must clear the strip field"


def test_pinout_audit_zero_violations_all_boards():
    from fls_pcb.pinouts import audit_circuit
    for fn, name in ((mimo_rx_32_circuit, "rx"), (mimo_tx_4ch_circuit, "tx"),
                     (mimo_carrier_circuit, "carrier"), (mimo_pvdf_array_circuit, "pvdf")):
        c = fn()
        errs = audit_circuit(c, resolve_mimo_part)
        assert not errs, f"{name}: {errs[:10]}"
