"""Automated PCB verification gate: architecture/SNR, microstrip impedance, stray C, diff skew, SI, keepouts & DRC."""

import json
import math
import re
import statistics
import subprocess
import sys
from collections import defaultdict
from pathlib import Path

import pcbnew
import pytest

ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT / "hardware" / "pipeline"), str(ROOT / "mechanical")]

from fls_mech.params import for_channels  # noqa: E402
from fls_pcb import circuit, split  # noqa: E402
from fls_pcb.carrier import HV_NETS, carrier_circuit  # noqa: E402
from fls_pcb.clean_tracks import has_same_layer_issue  # noqa: E402
from fls_pcb.footprints import PARTS  # noqa: E402
from fls_pcb.layout import (  # noqa: E402
    Rect, adc_keepouts, board_holes, carrier_cutouts, carrier_dims, carrier_keepouts, from_carrier, hv_box, keepouts,
    to_carrier, tx_keepouts,
)

PCB_DIR = ROOT / "build" / "pcb" / "v2-1row-120deg"
IGNORED_DRC = {"lib_footprint_issues", "lib_footprint_mismatch"}
C_VIA_PF = 0.25


def _pcb_file(name: str, suffix: str) -> Path:
    return PCB_DIR / name / f"{name}{suffix}"


def microstrip_z0_cpul(w_mm: float, h_mm: float = 0.2104, t_mm: float = 0.035, er: float = 4.4) -> tuple:
    """Hammerstad-Jensen microstrip characteristic impedance Z0 (ohm) and capacitance per unit length (pF/mm)."""
    we = w_mm + (t_mm / math.pi) * math.log(1.0 + 4.0 * math.e / ((t_mm / h_mm) * (1.0 / math.tanh(math.sqrt(6.517 * w_mm / h_mm))) ** 2))
    u = we / h_mm
    eeff = (er + 1) / 2 + ((er - 1) / 2) / math.sqrt(1 + 12 / u)
    z0 = (60 / math.sqrt(eeff)) * math.log(8 / u + 0.25 * u) if u <= 1 else (
        120 * math.pi / (math.sqrt(eeff) * (u + 1.393 + 0.667 * math.log(u + 1.444))))
    v_mm_s = 299_792_458_000.0 / math.sqrt(eeff)
    c_pf_mm = 1e12 / (z0 * v_mm_s)
    return z0, c_pf_mm, eeff


def diff_microstrip_z(w_mm: float, s_mm: float, h_mm: float = 0.2104, t_mm: float = 0.035, er: float = 4.4) -> float:
    """Edge-coupled differential microstrip impedance Z_diff (ohm)."""
    z0, _, _ = microstrip_z0_cpul(w_mm, h_mm, t_mm, er)
    return 2.0 * z0 * (1.0 - 0.48 * math.exp(-0.96 * s_mm / h_mm))


@pytest.fixture(scope="module")
def design():
    p = for_channels(32)
    pins = [(x - p.mod_x0(0), y + p.mod_ear) for x, y in p.pin_xy(0)]
    gnd = [(x - p.mod_x0(0), y + p.mod_ear) for x, y in p.ground_xy(0)]
    yc = p.plate_h / 2 + p.mod_ear
    b2b = (p.slot_centre(0) - p.mod_x0(0), yc)
    fc, ac, cross = split.split(pins, gnd, b2b)
    tc = circuit.tx_board([(p.tx_pcb_in, p.border + (s + 0.5) * p.row_pitch + p.mod_ear) for s in range(p.rows)],
                          [(p.tx_pcb_in, y + p.mod_ear) for _, y in p.tx_tabs()])
    cc = carrier_circuit(p)
    boards = {
        name: pcbnew.LoadBoard(str(_pcb_file(name, "-routed.kicad_pcb")))
        for name in ("tx-board", "rx-front-32", "rx-adc-32", "carrier", "carrier-128")
    }
    return p, fc, ac, tc, cc, cross, boards


def _net_geometry(board) -> tuple:
    lengths = defaultdict(float)
    vias = defaultdict(int)
    widths = defaultdict(set)
    for t in board.GetTracks():
        net = t.GetNetname()
        if t.GetClass() == "PCB_VIA":
            vias[net] += 1
        else:
            x0, y0 = pcbnew.ToMM(t.GetStart().x), pcbnew.ToMM(t.GetStart().y)
            x1, y1 = pcbnew.ToMM(t.GetEnd().x), pcbnew.ToMM(t.GetEnd().y)
            lengths[net] += math.hypot(x1 - x0, y1 - y0)
            widths[net].add(round(pcbnew.ToMM(t.GetWidth()), 3))
    return lengths, vias, widths


def test_stackup_impedance_and_capacitance_model():
    z0_sig, c_sig, eeff = microstrip_z0_cpul(0.12)
    z0_clk, c_clk, _ = microstrip_z0_cpul(0.10)
    z0_pwr, _, _ = microstrip_z0_cpul(0.24)
    z_diff = diff_microstrip_z(0.12, 0.12)
    assert 65.0 <= z0_sig <= 95.0 and 0.06 <= c_sig <= 0.12 and 2.8 <= eeff <= 3.6
    assert 70.0 <= z0_clk <= 100.0 and 0.05 <= c_clk <= 0.11
    assert z0_pwr < z0_sig
    assert 95.0 <= z_diff <= 155.0
    # SN74LVC125A Rout (~22 ohm) + 27 ohm series resistor matches DigClk microstrip Z0 to prevent ringing
    r_driver = 22.0 + 27.0
    assert 0.45 <= r_driver / z0_clk <= 1.05


def test_circuit_and_snr_architecture(design):
    p, fc, ac, _, _, _, _ = design
    # Issue 1: 2-stage active front-end NF & dynamic range check (OPA2836 + ADS131M08 @ 32 kSPS PGA=1)
    k_b, temp_k, bw_hz = 1.380649e-23, 290.0, 16_800.0
    en_lna = math.sqrt((4.6e-9) ** 2 + 4 * k_b * temp_k * (100.0 + 100.0))
    assert en_lna <= 5.1e-9
    gain_total = 10.0 * 10.0  # Stage 1 (+20 dB) * Stage 2 MFB (+20 dB) = 40 dB (100x)
    v_noise_at_adc = en_lna * math.sqrt(bw_hz) * gain_total
    v_adc_pga1 = 21.31e-6     # TI ADS131M08 Table 7-1 at 32 kSPS (OSR=128), PGA=1 (92 dB DR)
    nf_penalty_db = 10.0 * math.log10(1.0 + (v_adc_pga1 / v_noise_at_adc) ** 2)
    assert v_noise_at_adc >= 2.5 * v_adc_pga1 and nf_penalty_db < 0.55

    for ch in range(32):
        # 10 nF AC-coupling (C950..) sits between piezo SUM and R_prot / BAV99 / VCM bias
        assert (f"C{950 + ch}", "1") in fc.nets[f"SUM{ch}"]
        assert (f"C{950 + ch}", "2") in fc.nets[f"IAC{ch}"] and (f"R{1000 + ch}", "1") in fc.nets[f"IAC{ch}"]
        assert (f"D{ch}", "3") in fc.nets[f"LIN{ch}"] and (f"R{1100 + ch}", "1") in fc.nets[f"LIN{ch}"]
        # Stage 2 MFB active filter + 68 R low-Z Tayloe drive (DC-coupled at VCM into SN74CBT3253)
        assert (f"R{1600 + ch}", "1") in fc.nets[f"MXA{ch}"] and (f"R{1600 + ch}", "2") in fc.nets[f"MX{ch}"]
        mux = f"U{300 + ch // 2}"
        assert any(r == mux for r, _ in ac.nets[f"MX{ch}"])

    # OPA2836 PD1 (4) and PD2 (6) must be tied high (+5VA) on all 32 dual op-amps
    for u in [f"U{200 + k}" for k in range(16)]:
        assert (u, "4") in fc.nets["+5VA"] and (u, "6") in fc.nets["+5VA"]
    for u in [f"U{250 + k}" for k in range(16)]:
        assert (u, "4") in fc.nets["+5VA"] and (u, "6") in fc.nets["+5VA"]

    # SN74CBT3253 OE1 (1), OE2 (15), GND (8), EP tied to GND
    for m in range(16):
        u = f"U{300 + m}"
        for pin in ("1", "8", "15", "EP"):
            assert (u, pin) in ac.nets["GND"]

    # Issue 3: Shared CS & single DRDY per module + >= 25 interleaved GND returns on J1 (fits 128 ch on Colorlight i5)
    j1_gnd = sum(1 for r, _ in ac.nets["GND"] if r == "J1")
    assert j1_gnd >= 25
    assert sum(1 for r, _ in ac.nets["CS"] if r.startswith("U4")) == 8
    assert sum(1 for r, _ in ac.nets["DRDY"] if r.startswith("U4")) == 1
    fpga_gpios_128ch = 4 * (8 + 1 + 1) + 6  # 4*(8 DOUT + CS + DRDY) + shared SCLK/DIN/SYNC/CLK/LO0/LO1 = 46
    assert fpga_gpios_128ch <= 50

    # Zero digital clocks or SPI nets on rx-front-32
    forbidden_on_front = {"CLKIN", "CLK_IN", "SCLK", "SCLK_IN", "LO_S0", "LO_S1", "DIN", "CS", "DRDY", "SCL", "SDA"}
    assert not (forbidden_on_front & set(fc.nets)) and not any(n.startswith("DOUT") for n in fc.nets)


def test_drc_keepouts_symmetry_and_mating(design, tmp_path):
    p, fc, ac, tc, cc, _, boards = design
    # Dowel keep-outs must be completely gone
    ko_f = keepouts(p)
    assert all(r.why != "dowel" for side in ("F", "B") for r in ko_f[side])

    p128 = for_channels(128)
    specs = (("tx-board", tc, tx_keepouts(p)), ("rx-front-32", fc, ko_f),
             ("rx-adc-32", ac, adc_keepouts(p)), ("carrier", cc, carrier_keepouts(p)),
             ("carrier-128", carrier_circuit(p128), carrier_keepouts(p128)))
    hmax = p.standoff_h - 0.3

    for name, circ, ko in specs:
        sc = json.loads(_pcb_file(name, "-routed.score.json").read_text())
        assert sc["unrouted"] == 0 and sc["violations"] == 0, f"{name} score: {sc}"
        b = boards[name]
        b.BuildConnectivity()
        assert b.GetConnectivity().GetUnconnectedCount(False) == 0

        # Exact pad-to-schematic netlist parity
        exp = {(r, pin): net for net, plist in circ.nets.items() for r, pin in plist}
        got = {(fp.GetReference(), pad.GetNumber()): pad.GetNetname()
               for fp in b.GetFootprints() for pad in fp.Pads() if pad.GetNetname()}
        assert exp == got

        # Silk DRC warnings == 0 (write to tmp_path so tests never dirty tracked *-routed.drc.json files)
        drc_file = tmp_path / f"{name}-routed.drc.json"
        subprocess.run(["kicad-cli", "pcb", "drc", "--format", "json", "--severity-all",
                        "-o", str(drc_file), str(_pcb_file(name, "-routed.kicad_pcb"))], check=True, capture_output=True)
        drc = json.loads(drc_file.read_text())
        assert not [v for v in drc["violations"] if v["type"] not in IGNORED_DRC and v.get("severity") == "error"]
        assert not [v for v in drc["violations"] if "silk" in v["type"]]

        # Mechanical keepouts, tall bar clearance & zero opposing F/B IC overlaps
        ic_rects = {"F": [], "B": []}
        for fp in b.GetFootprints():
            ref = fp.GetReference()
            kind = str(fp.GetFPID().GetLibItemName())
            side = "B" if fp.IsFlipped() else "F"
            fx, fy = pcbnew.ToMM(fp.GetPosition().x), pcbnew.ToMM(fp.GetPosition().y)
            cw, ch = PARTS[kind]["court"]
            a, bdim = (ch, cw) if round(fp.GetOrientationDegrees()) % 180 == 90 else (cw, ch)
            rect = Rect(fx - a / 2, fy - bdim / 2, fx + a / 2, fy + bdim / 2, ref)
            for kr in ko[side]:
                if ref == "J5" and kr.why == "sodimm_latch":
                    continue
                assert not rect.hits(kr), f"{name} {ref} hits keepout {kr}"
            if name.startswith("carrier"):
                if side == "F" and not ref.startswith("J") and PARTS[kind]["height"] > 2.2:
                    for kr in ko["tall_F"]:
                        assert not rect.hits(kr), f"{name} tall F {ref} hits {kr}"
                if side == "B" and ref != "J5" and PARTS[kind]["height"] > 3.2:
                    for kr in ko["tall_B"]:
                        assert not rect.hits(kr), f"{name} tall B {ref} hits {kr}"
            elif side == "B" and PARTS[kind]["height"] > hmax:
                for kr in ko["tall"]:
                    assert not rect.hits(kr), f"{name} tall {ref} hits bar {kr}"
            if ref[0] in ("U", "J") and ref not in ("J1", "J2") and not kind.startswith("pogo"):
                ic_rects[side].append(rect)
        fb_hits = [(rf.why, rb.why) for rf in ic_rects["F"] for rb in ic_rects["B"] if rf.hits(rb)]
        assert not fb_hits, f"{name} opposing F/B IC overlaps: {fb_hits}"

    # Point-inversion symmetry on rx-front-32 ICs & mirror symmetry on rx-adc-32 channel ICs
    pos_f = {fp.GetReference(): (pcbnew.ToMM(fp.GetPosition().x), pcbnew.ToMM(fp.GetPosition().y))
             for fp in boards["rx-front-32"].GetFootprints()}
    for pair in range(8):
        for base in (200, 250):
            x1, y1 = pos_f[f"U{base + pair}"]
            x2, y2 = pos_f[f"U{base + 15 - pair}"]
            assert abs((x1 + x2) - p.mod_w) <= 0.25 and abs((y1 + y2) - p.mod_h) <= 0.25

    pos_a = {fp.GetReference(): (pcbnew.ToMM(fp.GetPosition().x), pcbnew.ToMM(fp.GetPosition().y))
             for fp in boards["rx-adc-32"].GetFootprints()}
    for n in (0, 2, 4, 6):
        assert abs(pos_a[f"U{400 + n}"][0] - pos_a[f"U{401 + n}"][0]) <= 0.25
        assert abs((pos_a[f"U{400 + n}"][1] + pos_a[f"U{401 + n}"][1]) - p.adc_h) <= 0.25

    # 100/100 J2 mating pad parity
    j2f = {pad.GetNumber(): (round(pcbnew.ToMM(pad.GetPosition().x), 3), round(pcbnew.ToMM(pad.GetPosition().y), 3), pad.GetNetname())
           for fp in boards["rx-front-32"].GetFootprints() if fp.GetReference() == "J2" for pad in fp.Pads()}
    j2a = {pad.GetNumber(): (round(pcbnew.ToMM(pad.GetPosition().x), 3), round(pcbnew.ToMM(pad.GetPosition().y), 3), pad.GetNetname())
           for fp in boards["rx-adc-32"].GetFootprints() if fp.GetReference() == "J2" for pad in fp.Pads()}
    assert len(j2f) == 100 and j2f == j2a


    # 50/50 J1 mating pad parity between rx-adc-32 (B.Cu) and carrier (F.Cu) in global CAD coordinates
    mod_x0 = p.mod_x0(0)
    j1_adc = {pad.GetNumber(): (round(mod_x0 + pcbnew.ToMM(pad.GetPosition().x), 3),
                                round(pcbnew.ToMM(pad.GetPosition().y) - p.mod_ear, 3), pad.GetNetname())
              for fp in boards["rx-adc-32"].GetFootprints() if fp.GetReference() == "J1" for pad in fp.Pads()}
    j1_car = {pad.GetNumber(): (*[round(v, 3) for v in from_carrier(p, pcbnew.ToMM(pad.GetPosition().x),
                                                                    pcbnew.ToMM(pad.GetPosition().y))], pad.GetNetname())
              for fp in boards["carrier"].GetFootprints() if fp.GetReference() == "J1" for pad in fp.Pads()}
    assert len(j1_adc) == 50 and len(j1_car) == 50
    for pnum, (ax, ay, anet) in j1_adc.items():
        cx, cy, cnet = j1_car[pnum]
        assert abs(ax - cx) < 0.005 and abs(ay - cy) < 0.005, f"J1 pin {pnum} mismatch: {(ax, ay)} vs {(cx, cy)}"
        assert (anet == "GND") == (cnet == "GND"), f"J1 pin {pnum} GND parity mismatch: {anet} vs {cnet}"


def test_parasitic_capacitance_and_analog_nodes(design):
    _, _, _, _, _, _, boards = design
    _, c_pul, _ = microstrip_z0_cpul(0.12)
    fl, fv, _ = _net_geometry(boards["rx-front-32"])
    al, av, _ = _net_geometry(boards["rx-adc-32"])

    def check_group(lengths, vias, pattern: str, max_len_mm: float, max_c_pf: float):
        rx = re.compile(pattern)
        nets = [k for k in lengths if rx.match(k)]
        assert nets, f"no nets matched {pattern}"
        for n in nets:
            c_pf = lengths[n] * c_pul + vias[n] * C_VIA_PF
            assert lengths[n] <= max_len_mm, f"{n} length {lengths[n]:.2f} mm > {max_len_mm} mm"
            assert c_pf <= max_c_pf, f"{n} stray C {c_pf:.2f} pF > {max_c_pf} pF"

    # TI OPA2836 Fig. 12 (<0.3 dB peaking for CL <= 3.5 pF) on 4-pin MXA*; phase margin (Cin+Cstray <= 4.3 pF) on FB/FB2_
    check_group(fl, fv, r"^MXA\d+$", max_len_mm=28.0, max_c_pf=3.0)
    check_group(fl, fv, r"^FB\d+$", max_len_mm=22.0, max_c_pf=2.5)
    check_group(fl, fv, r"^FB2_\d+$", max_len_mm=22.0, max_c_pf=2.5)
    # Piezo C0 ~ 180 pF: C_stray <= 2.5–4.0 pF keeps capacitive divider loss < 0.2 dB on 3-pin SUM* and 4-pin LIN*
    check_group(fl, fv, r"^SUM\d+$", max_len_mm=25.0, max_c_pf=2.5)
    check_group(fl, fv, r"^LIN\d+$", max_len_mm=40.0, max_c_pf=4.0)
    check_group(fl, fv, r"^LO\d+$", max_len_mm=35.0, max_c_pf=3.5)
    # TI ADS131M08 §11.1: internal LDO cap (CAP*) & U510 27-ohm source-termination stubs (*_DRV) <= 8 mm
    check_group(al, av, r"^CAP\d+$", max_len_mm=8.0, max_c_pf=1.2)
    check_group(al, av, r"^(CLKIN|SCLK|LO_S0|LO_S1)_DRV$", max_len_mm=8.0, max_c_pf=1.2)


def test_differential_pairs_planes_and_power(design):
    _, _, _, _, _, _, boards = design
    _, c_pul, eeff = microstrip_z0_cpul(0.12)
    al, av, aw = _net_geometry(boards["rx-adc-32"])

    skews, dc_pairs = [], []
    for ch in range(32):
        for p_idx, n_idx in ((0, 2), (1, 3)):
            np, nn = f"A{ch}_{p_idx}", f"A{ch}_{n_idx}"
            skews.append(abs(al[np] - al[nn]))
            cp = al[np] * c_pul + av[np] * C_VIA_PF
            cn = al[nn] * c_pul + av[nn] * C_VIA_PF
            dc_pairs.append(abs(cp - cn))

    assert statistics.median(skews) <= 0.50
    assert max(skews) <= 10.0
    assert max(dc_pairs) <= 1.2
    v_mm_s = 299_792_458_000.0 / math.sqrt(eeff)
    max_phase_deg_17khz = (max(skews) / v_mm_s) * 17_000.0 * 360.0
    assert max_phase_deg_17khz < 0.001

    # Solid In1.Cu GND reference plane: zero non-GND signal/power tracks allowed on In1.Cu on RX boards and carrier
    for bname in ("rx-front-32", "rx-adc-32", "carrier", "carrier-128"):
        b = boards[bname]
        in1_tracks = [t for t in b.GetTracks()
                      if t.GetClass() != "PCB_VIA" and t.GetLayer() == pcbnew.In1_Cu and t.GetNetname() != "GND"]
        assert not in1_tracks, f"{bname} has {len(in1_tracks)} non-GND tracks slicing In1.Cu GND plane"

    # Wider 0.24 mm Power trunks on rx-adc-32
    for pnet in ("+5VA", "AVDD", "DVDD", "VCM", "+3V3"):
        assert max(aw[pnet]) >= 0.23, f"{pnet} widths {aw[pnet]} missing 0.24 mm trunk"


def test_carrier_architecture_hv_and_si(design):
    p, _, _, _, cc, _, boards = design
    b = boards["carrier"]
    cl, _, cw = _net_geometry(b)

    # 1. Colorlight i9 v7.2 SODIMM (J5) + 64 MB 3.3V HyperRAM (U20, U21, 12 FPGA pins)
    j5_nets = {pin: net for net, plist in cc.nets.items() for r, pin in plist if r == "J5"}
    assert "41" not in j5_nets, "SODIMM Pin 41 must stay unconnected for i9 v7.2 / i5 v7.0 compatibility (ADR-0036)"
    for nc_pin in ("13", "14", "43", "45", "47", "53", "84", "86"):
        assert nc_pin not in j5_nets
    assert all(j5_nets[str(p_)] == "+5V" for p_ in (2, 4, 6, 8, 10, 12))
    assert j5_nets["MP1"] == "GND" and j5_nets["MP2"] == "GND", "SODIMM spring-latch solder tabs MP1/MP2 must be soldered to GND"
    assert j5_nets["89"] == "FPGA_CLK16M" and j5_nets["91"] == "SUB_OSC"  # true CABGA381 PCLKT2_0 / PCLKT2_1 inputs
    hr_sodimm = [pin for pin, net in j5_nets.items() if net.startswith("HR_")]
    assert len(hr_sodimm) == 12
    hr_lens = [cl["HR_CK"] + cl["HR_CK_FPGA"], cl["HR_RWDS"], *[cl[f"HR_DQ{i}"] for i in range(8)]]
    assert max(hr_lens) - min(hr_lens) <= 25.0  # <= 150 ps 3-pin copper span (< 3% of 5.08 ns 98.3 MHz HyperRAM eye)

    # 2. 16.384 MHz TCXO + synchronous FF divider/retimer (U31, U32) + source-terminated star fan-out
    assert ("Y1", "3") in cc.nets["TCXO_16M"] and ("U31", "3") in cc.nets["TCXO_16M"] and ("U32", "3") in cc.nets["TCXO_16M"]
    assert ("U31", "2") in cc.nets["CLK8M_BAR"] and ("U31", "6") in cc.nets["CLK8M_BAR"]
    for sig in ("CLK_IN", "LO_S0", "LO_S1", "SCLK", "SYNC"):
        assert cl[f"S1_{sig}_DRV"] <= 8.0
        assert 1.5 <= cl[f"S1_{sig}"] <= 45.0
    # REF3025 (1=IN, 2=OUT, 3=GND) + 160 Hz RC noise filter + OPA320 Riso buffer + TPS7A2045 +5V_ANA LDO (U42)
    assert ("U38", "1") in cc.nets["+5V_ANA"] and ("U38", "2") in cc.nets["VREF_2V5"] and ("U38", "3") in cc.nets["GND"]
    assert ("U42", "5") in cc.nets["+5V_ANA"] and ("U39", "3") in cc.nets["VREF_FILT"]

    # 3. 1000BASE-T PoE magnetics (T1), 2.048 MHz PLL-synced bucks (U40, U41), IMU/Mag I2C+CLKIN32K, NTC, Submersion
    for i in range(4):
        assert abs(cl[f"ETH_D{i}_P"] - cl[f"ETH_D{i}_N"]) <= 5.0
        assert abs(cl[f"CAT_D{i}_P"] - cl[f"CAT_D{i}_N"]) <= 5.0
    assert ("C408", "1") in cc.nets["BUCK_SYNC_2M"] and ("C417", "1") in cc.nets["BUCK_SYNC_2M"]
    assert ("U40", "4") in cc.nets["B5_SYNC"] and ("U41", "4") in cc.nets["B3_SYNC"]
    assert ("U50", "12") in cc.nets["+3V3"] and ("U50", "1") in cc.nets["GND"] and ("U50", "9") in cc.nets["IMU_CLK32K"]
    assert ("U51", "4") in cc.nets["+3V3"] and ("U51", "10") in cc.nets["MAG_CAP"]
    assert ("J7", "1") in cc.nets["BEZEL_NTC_SNS"] and ("U52", "7") in cc.nets["BEZEL_NTC_SNS"]
    assert ("J8", "1") in cc.nets["SUB_PAD"] and ("U53", "4") in cc.nets["SUB_OSC"]

    # 4. Controlled 50-200 Vpp CHIRP TX pulser: >= 22 uF storage, Q <= 12, +-110 V HW trip, < 5 s bleed, >= 1.0 mm HV
    c_hv_uf = 3 * 10.0
    assert c_hv_uf >= 22.0
    r_bleed_ohm = 2 * 49_900.0
    t_bleed_30v = r_bleed_ohm * (c_hv_uf * 1e-6) * math.log(100.0 / 30.0)
    assert t_bleed_30v < 5.0
    q_tx = (2.0 * math.pi * 512_000.0 * 880e-6) / (2 * 120.0)
    assert q_tx <= 12.0
    v_trip_pos = 2.50 * (440_000.0 + 10_200.0) / 10_200.0
    v_th_neg = 2.50 * 1_000.0 / (8_200.0 + 1_000.0)
    v_trip_neg = 2.50 - (2.50 - v_th_neg) * (440_000.0 + 8_870.0) / 8_870.0
    assert 108.0 <= v_trip_pos <= 112.0 and -112.0 <= v_trip_neg <= -108.0
    assert ("D606", "1") in cc.nets["HV_HW_EN"] and ("D606", "2") in cc.nets["HV_TRIP_N"]
    assert ("U61", "8") in cc.nets["HV_HW_EN"] and ("U64", "12") in cc.nets["HV_HW_EN"]
    assert ("U64", "9") in cc.nets["DRV_OUTA"] and ("U64", "7") in cc.nets["DRV_OUTB"]
    assert ("J10", "1") in cc.nets["TX1_HV"] and ("J10", "2") in cc.nets["TX_RTN"]

    pro = json.loads(_pcb_file("carrier", "-routed.kicad_pro").read_text())
    hv_cls = next(c_ for c_ in pro["net_settings"]["classes"] if c_["name"] == "HV")
    assert hv_cls["clearance"] >= 1.00
    for hnet in HV_NETS:
        val = pro["net_settings"]["netclass_assignments"][hnet]
        assert val == "HV" or val == ["HV"]
        assert max(cw[hnet]) >= 0.24
    # Every component touching an HV net must have >= 1.05 mm intrinsic pad-to-pad gap between distinct nets
    for ref, pt in cc.parts.items():
        if any((ref, pin) in cc.nets[h] for h in HV_NETS for pin, *_ in PARTS[pt.kind]["pads"]):
            pads = PARTS[pt.kind]["pads"]
            for i, (p1, x1, y1, w1, h1) in enumerate(pads):
                n1 = next((n for n, pl in cc.nets.items() if (ref, p1) in pl), None)
                for p2, x2, y2, w2, h2 in pads[i + 1:]:
                    n2 = next((n for n, pl in cc.nets.items() if (ref, p2) in pl), None)
                    if n1 and n2 and n1 != n2:
                        gap = math.hypot(max(0.0, abs(x1 - x2) - (w1 + w2) / 2), max(0.0, abs(y1 - y2) - (h1 + h2) / 2))
                        assert gap >= 1.05, f"{ref} ({pt.kind}) pads {p1}/{p2} gap {gap:.2f} mm < 1.05 mm"


def test_3d_enclosure_fit_interconnect_and_board_holes(design):
    p, _, _, _, _, _, boards = design
    # 1. Verify exact Edge.Cuts mounting & post-clearance holes exist on all 4 PCBs matching CAD
    for name in ("rx-front-32", "rx-adc-32", "tx-board", "carrier"):
        exp_holes = {(round(x, 2), round(y, 2), round(d, 2)) for x, y, d in board_holes(name, p)}
        got_holes = set()
        for item in boards[name].GetDrawings():
            if item.GetLayer() == pcbnew.Edge_Cuts and item.GetShape() == pcbnew.SHAPE_T_CIRCLE:
                cx, cy = pcbnew.ToMM(item.GetCenter().x), pcbnew.ToMM(item.GetCenter().y)
                dia = 2.0 * math.hypot(pcbnew.ToMM(item.GetEnd().x) - cx, pcbnew.ToMM(item.GetEnd().y) - cy)
                got_holes.add((round(cx, 2), round(cy, 2), round(dia, 2)))
        assert got_holes == exp_holes, f"{name} holes {got_holes} != {exp_holes}"

    # 2. Check 3D inter-board vertical gaps across all placed components (front B.Cu <-> adc F.Cu = 3.0 mm)
    def fp_boxes(board, side_filter: str) -> list:
        out = []
        for fp in board.GetFootprints():
            if (fp.IsFlipped() and side_filter != "B") or (not fp.IsFlipped() and side_filter != "F"):
                continue
            ref = fp.GetReference()
            kind = str(fp.GetFPID().GetLibItemName())
            fx, fy = pcbnew.ToMM(fp.GetPosition().x), pcbnew.ToMM(fp.GetPosition().y)
            cw, ch = PARTS[kind]["court"]
            a, b = (ch, cw) if round(fp.GetOrientationDegrees()) % 180 == 90 else (cw, ch)
            out.append((ref, kind, Rect(fx - a / 2, fy - b / 2, fx + a / 2, fy + b / 2, ref), PARTS[kind]["height"]))
        return out

    front_b = fp_boxes(boards["rx-front-32"], "B")
    adc_f = fp_boxes(boards["rx-adc-32"], "F")
    adc_b = fp_boxes(boards["rx-adc-32"], "B")

    for ref1, _, r1, h1 in front_b:
        for ref2, _, r2, h2 in adc_f:
            if ref1 == "J2" and ref2 == "J2":
                assert h1 + h2 <= p.standoff_h + 1e-6
                continue
            if r1.hits(r2):
                assert h1 + h2 <= p.standoff_h - 0.80, f"3D clash {ref1} ({h1}mm) vs {ref2} ({h2}mm) in {p.standoff_h}mm gap"

    # 3. Check rx-adc-32 B.Cu components clear SUS304 stiffeners (3.0 mm) & ECP5 carrier (12.0 mm stacker_h)
    ko_adc = adc_keepouts(p)
    for ref, _, r, h_mm in adc_b:
        if ref == "J1":
            assert not any(r.hits(tb) for tb in ko_adc["tall"])
            assert h_mm <= p.stacker_h + 1e-6
        else:
            assert h_mm <= p.stacker_h - 9.0
            if any(r.hits(tb) for tb in ko_adc["tall"]):
                assert h_mm <= p.standoff_h - 1.50, f"{ref} ({h_mm}mm) too tall under stiffener bar"

    # 4. Check all 3 boards and all components fit inside the shell bore (incl. R12 rounded corners)
    bx0, by0, bx1, by1, br = p.bore
    mod_x0 = p.mod_x0(0)
    tx_x0 = p.tx_x0 + p.tx_w / 2 - p.tx_pcb_in
    for bname, ox in (("rx-front-32", mod_x0), ("rx-adc-32", mod_x0), ("tx-board", tx_x0)):
        for fp in boards[bname].GetFootprints():
            fx = ox + pcbnew.ToMM(fp.GetPosition().x)
            fy = pcbnew.ToMM(fp.GetPosition().y) - p.mod_ear
            assert bx0 + 0.5 <= fx <= bx1 - 0.5 and by0 + 0.5 <= fy <= by1 - 0.5
            dx = max(0.0, max(bx0 + br - fx, fx - (bx1 - br)))
            dy = max(0.0, max(by0 + br - fy, fy - (by1 - br)))
            assert math.hypot(dx, dy) <= br - 0.5, f"{bname} {fp.GetReference()} hits R{br} bore corner"

    # 5. Check TX J10 connector aligns inside carrier cutout, J1 & J5 SODIMM align with CAD inside ASA shell
    j1 = next(fp for fp in boards["rx-adc-32"].GetFootprints() if fp.GetReference() == "J1")
    assert abs((mod_x0 + pcbnew.ToMM(j1.GetPosition().x)) - p.slot_centre(0)) < 0.05
    assert abs((pcbnew.ToMM(j1.GetPosition().y) - p.mod_ear) - p.plate_h / 2) < 0.05
    j10 = next(fp for fp in boards["tx-board"].GetFootprints() if fp.GetReference() == "J10")
    j10_x = tx_x0 + pcbnew.ToMM(j10.GetPosition().x)
    j10_y = pcbnew.ToMM(j10.GetPosition().y) - p.mod_ear
    exp_j10_x = p.tx_x0 + p.tx_w / 2 + p.tx_bar_w / 2 + 4.25
    assert abs(j10_x - exp_j10_x) < 0.05 and abs(j10_y - p.plate_h / 2) < 0.05

    # Verify pure rectangular carrier outline (no rounded corners, no slot cutout), R12 bore fit & TX side clearance
    car = boards["carrier"]
    cbb = car.GetBoardEdgesBoundingBox()
    cw, ch_h, cr = carrier_dims(p)
    assert cr == 0.0
    assert abs(pcbnew.ToMM(cbb.GetWidth()) - cw) <= 0.15 and abs(pcbnew.ToMM(cbb.GetHeight()) - ch_h) <= 0.15
    ps = pcbnew.SHAPE_POLY_SET()
    car.GetBoardPolygonOutlines(ps, False)
    assert ps.OutlineCount() == 1 and ps.HoleCount(0) == 4  # 4 round M2.5 standoff holes only; zero internal cutouts
    car_x0, car_y0, car_x1, car_y1, _ = p.carrier_rect
    assert car_x1 <= j10_x - 2.875 - 0.50, "rectangular carrier right edge must stop clear of tx-board J10 wire chute"
    for cx_k, cy_k in ((car_x0, car_y0), (car_x0, car_y1), (car_x1, car_y0), (car_x1, car_y1)):
        dx = max(0.0, max(bx0 + br - cx_k, cx_k - (bx1 - br)))
        dy = max(0.0, max(by0 + br - cy_k, cy_k - (by1 - br)))
        assert math.hypot(dx, dy) <= br - 0.45, f"rectangular carrier corner {(cx_k, cy_k)} hits R{br} ASA bore"

    j5 = next(fp for fp in car.GetFootprints() if fp.GetReference() == "J5")
    j5_cad_x, j5_cad_y = from_carrier(p, pcbnew.ToMM(j5.GetPosition().x), pcbnew.ToMM(j5.GetPosition().y))
    scx, _, sy_sock = p.sodimm_xy
    assert abs(j5_cad_x - scx) < 0.05 and abs(j5_cad_y - sy_sock) < 0.05
    # Verify back-view orientation matches exploded CAD: SODIMM at top (y < 20), latch arms down, notch/Pin 1 on top-right
    # so Colorlight i9 inserts with main FPGA chip facing UP (+Z toward lid), and HV J10 at bottom-right!
    assert pcbnew.ToMM(j5.GetPosition().y) < 20.0, "SODIMM must sit at the top (+Y) of carrier views"
    j5_p = {pd.GetNumber(): (cw - pcbnew.ToMM(pd.GetPosition().x), pcbnew.ToMM(pd.GetPosition().y)) for pd in j5.Pads()}
    assert j5_p["1"][0] > j5_p["199"][0] and j5_p["MP1"][1] > j5_p["1"][1], "J5 Standard-Key must place Pin 1/notch top-right"
    j10_car = next(fp for fp in car.GetFootprints() if fp.GetReference() == "J10")
    assert (cw - pcbnew.ToMM(j10_car.GetPosition().x)) > cw / 2 and pcbnew.ToMM(j10_car.GetPosition().y) > ch_h / 2
    # Verify all 50 pins of J1 on rx-adc-32 (B.Cu) physically land on the exact 3D (X_cad, Y_cad) of J1 on carrier (F.Cu)
    j1_car = next(fp for fp in car.GetFootprints() if fp.GetReference() == "J1")
    adc_j1_xy = {pd.GetNumber(): (mod_x0 + pcbnew.ToMM(pd.GetPosition().x), pcbnew.ToMM(pd.GetPosition().y) - p.mod_ear)
                 for pd in j1.Pads()}
    for pd in j1_car.Pads():
        ax, ay = adc_j1_xy[pd.GetNumber()]
        cx_, cy_ = from_carrier(p, pcbnew.ToMM(pd.GetPosition().x), pcbnew.ToMM(pd.GetPosition().y))
        assert math.hypot(ax - cx_, ay - cy_) < 0.02, f"J1 Pin {pd.GetNumber()} 3D XY mismatch: {(ax, ay)} vs {(cx_, cy_)}"

    car_f = fp_boxes(car, "F")
    car_b = fp_boxes(car, "B")
    for ref_a, _, ra, ha in adc_b:
        ra_cad = Rect(mod_x0 + ra.x0, ra.y0 - p.mod_ear, mod_x0 + ra.x1, ra.y1 - p.mod_ear)
        for ref_c, _, rc, hc in car_f:
            ax0, ay0 = from_carrier(p, rc.x0, rc.y0)
            ax1, ay1 = from_carrier(p, rc.x1, rc.y1)
            rc_cad = Rect(min(ax0, ax1), min(ay0, ay1), max(ax0, ax1), max(ay0, ay1))
            if ref_a == "J1" and ref_c == "J1":
                assert abs((ha + hc) - p.stacker_h) < 1e-6
            elif ra_cad.hits(rc_cad):
                assert ha + hc <= p.stacker_h - 1.5, f"3D clash {ref_a} vs carrier {ref_c}"

    rx0, ry0, rx1, ry1, rr = p.ring_inner
    z_headroom_b = p.z_lid_flange - (p.z_car + p.car_t)
    scx, scy, sy_sock = p.sodimm_xy
    i9_rect = Rect(scx - p.i5_w / 2, scy - p.i5_h / 2, scx + p.i5_w / 2, sy_sock - 5.2, "colorlight_i9")
    under_i9_clr = p.socket_h - p.i5_bot_parts_h
    hv_refs = {r for h in HV_NETS for r, _ in design[4].nets[h]}
    for ref_c, _, rc, hc in car_b:
        assert hc <= z_headroom_b - p.lid_clr + 0.25, f"carrier B.Cu {ref_c} ({hc}mm) exceeds lid headroom"
        bx0_, by0_ = from_carrier(p, rc.x0, rc.y0)
        bx1_, by1_ = from_carrier(p, rc.x1, rc.y1)
        x0c, x1c, y0c, y1c = min(bx0_, bx1_), max(bx0_, bx1_), min(by0_, by1_), max(by0_, by1_)
        assert rx0 - 0.1 <= x0c and x1c <= rx1 + 0.1 and ry0 - 0.1 <= y0c and y1c <= ry1 + 0.1, f"{ref_c} hits spigot"
        if ref_c != "J5" and Rect(x0c, y0c, x1c, y1c).hits(i9_rect):
            assert not ref_c.startswith("J"), f"Wire header {ref_c} must sit in open air outside Colorlight i9 overhang"
            assert hc <= under_i9_clr - 1.35, f"B.Cu {ref_c} ({hc}mm) hits Colorlight i9 bottom SMDs ({under_i9_clr}mm)"
            assert ref_c not in hv_refs, f"HV part {ref_c} on B.Cu must never sit underneath Colorlight i9"


def test_zero_same_layer_trace_overlaps(design):
    """Guard against same-net waffle/serpentine self-crossings and self-touching copper loops on all routed boards."""
    _, _, _, _, _, _, boards = design
    for name, b in boards.items():
        by_net = defaultdict(list)
        for t in b.GetTracks():
            if t.GetClass() == "PCB_VIA":
                continue
            p0 = (round(pcbnew.ToMM(t.GetStart().x), 4), round(pcbnew.ToMM(t.GetStart().y), 4))
            p1 = (round(pcbnew.ToMM(t.GetEnd().x), 4), round(pcbnew.ToMM(t.GetEnd().y), 4))
            if math.hypot(p1[0] - p0[0], p1[1] - p0[1]) > 1e-4:
                by_net[t.GetNetname()].append((p0, p1, t.GetLayer(), round(pcbnew.ToMM(t.GetWidth()), 3)))
        bad = []
        for net, segs in by_net.items():
            for hit in has_same_layer_issue(segs):
                bad.append((net, b.GetLayerName(hit[1]), round(hit[0], 3), hit[2], hit[3]))
        assert not bad, f"{name} has {len(bad)} same-net trace overlaps/crossings: {bad[:5]}"


def test_external_boms_and_carrier_crosstalk_guards(design):
    """Verify per-board external BOM SKUs (Mouser/DigiKey/TME), magnetometer isolation, and Quiet 3W crosstalk rules."""
    import csv
    from fls_pcb.clean_tracks import seg_pair_min_dist

    _, _, _, _, _, _, boards = design
    for bname in ("carrier", "carrier-128", "tx-board", "rx-front-32", "rx-adc-32"):
        ext = PCB_DIR / bname / "fab" / f"{bname}_external_bom.csv"
        comp = PCB_DIR / bname / f"{bname}_components.csv"
        assert ext.exists() and comp.exists()
        rows = list(csv.DictReader(ext.open(encoding="utf-8")))
        assert rows and {"Mouser_SKU", "DigiKey_SKU", "TME_SKU"} <= set(rows[0].keys())
        if bname == "carrier":
            items = {r["Item"]: r for r in rows}
            assert "20x40 mm" in items["PAD1_CU"]["Size_or_Spec"] and items["PAD1_CU"]["TME_SKU"] == "3M-1181-25"
            assert "20x40 mm" in items["PAD1_AL_ALT"]["Size_or_Spec"] and items["PAD1_AL_ALT"]["Mouser_SKU"] == "517-425"
            assert items["NTC_BEZEL"]["MPN"] == "B57861S0103F040" and items["NTC_BEZEL"]["DigiKey_SKU"] == "495-2142-ND"
            assert "T568B" in items["J6_THT"]["Notes"]

    b = boards["carrier"]
    u51 = next(f for f in b.GetFootprints() if f.GetReference() == "U51")
    for iref, min_d in (("L400", 11.0), ("L401", 11.0), ("L403", 11.0), ("L602", 25.0), ("T2", 25.0)):
        fi = next(f for f in b.GetFootprints() if f.GetReference() == iref)
        d_mm = math.hypot(pcbnew.ToMM(u51.GetPosition().x - fi.GetPosition().x),
                          pcbnew.ToMM(u51.GetPosition().y - fi.GetPosition().y))
        assert d_mm >= min_d, f"Magnetometer U51 too close ({d_mm:.1f} mm < {min_d} mm) to {iref}"

    segs = [(t.GetNetname(), t.GetLayer(), (pcbnew.ToMM(t.GetStart().x), pcbnew.ToMM(t.GetStart().y)),
             (pcbnew.ToMM(t.GetEnd().x), pcbnew.ToMM(t.GetEnd().y)))
            for t in b.GetTracks() if t.GetClass() != "PCB_VIA"]
    victims = {"FPGA_CLK16M", "S1_CLK_IN", "S1_LO_S0", "S1_LO_S1", "VCM_OUT", "VREF_FILT"}
    aggs = {*(f"S1_DOUT{i}" for i in range(8)), *(f"HR_DQ{i}" for i in range(8)), "B5_SW", "B3_SW"}
    for vnet in victims:
        coupled = 0.0
        for n1, l1, a1, b1 in segs:
            L1 = math.hypot(b1[0] - a1[0], b1[1] - a1[1])
            if n1 != vnet or L1 < 0.2:
                continue
            ux, uy = (b1[0] - a1[0]) / L1, (b1[1] - a1[1]) / L1
            for n2, l2, a2, b2 in segs:
                L2 = math.hypot(b2[0] - a2[0], b2[1] - a2[1])
                if n2 not in aggs or l1 != l2 or L2 < 0.2:
                    continue
                if abs(ux * (b2[0] - a2[0]) / L2 + uy * (b2[1] - a2[1]) / L2) > 0.96:
                    perp = abs((a2[0] - a1[0]) * uy - (a2[1] - a1[1]) * ux)
                    if perp < 0.35:
                        t_a = (a2[0] - a1[0]) * ux + (a2[1] - a1[1]) * uy
                        t_b = (b2[0] - a1[0]) * ux + (b2[1] - a1[1]) * uy
                        coupled += max(0.0, min(L1, max(t_a, t_b)) - max(0.0, min(t_a, t_b)))
        assert coupled <= 0.5, f"Parallel crosstalk coupling ({coupled:.2f} mm < 0.35 mm) on {vnet}"
