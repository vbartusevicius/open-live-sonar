"""Gate checks for the 128-channel modular ECP5 Carrier (`carrier-128`) supporting 1, 2, 3, or 4 RX modules."""

import math
import sys
from pathlib import Path

import pcbnew

ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT / "hardware" / "pipeline"), str(ROOT / "mechanical")]

from fls_mech.params import for_channels  # noqa: E402
from fls_pcb.carrier import HV_NETS, carrier_circuit  # noqa: E402
from fls_pcb.footprints import PARTS  # noqa: E402
from fls_pcb.layout import Rect, board_holes, carrier_dims, from_carrier  # noqa: E402

PCB_DIR = ROOT / "build" / "pcb" / "v2-1row-120deg"


def test_carrier_128_partial_population_1_to_4_slots():
    """Verify 1, 2, 3, or 4 RX slot auto-detection, empty-slot Hi-Z clock gating, per-slot +5V_ANA/VCM, and 3D mating."""
    p = for_channels(128)
    cc = carrier_circuit(p)
    car = pcbnew.LoadBoard(str(PCB_DIR / "carrier-128" / "carrier-128-routed.kicad_pcb"))
    adc = pcbnew.LoadBoard(str(PCB_DIR / "rx-adc-32" / "rx-adc-32-routed.kicad_pcb"))
    cw, ch_h, cr = carrier_dims(p)
    assert cr == 0.0 and abs(cw - 213.14) < 0.1 and abs(ch_h - 72.80) < 0.1

    # 1. All 2x8 = 16 M2.5 RX post holes bolt straight through the entire carrier-128 + RX sandwich
    exp_holes = {(round(x, 2), round(y, 2), round(d, 2)) for x, y, d in board_holes("carrier-128", p)}
    got_holes = {
        (round(pcbnew.ToMM(d.GetCenter().x), 2), round(pcbnew.ToMM(d.GetCenter().y), 2),
         round(2 * math.hypot(pcbnew.ToMM(d.GetEnd().x - d.GetCenter().x), pcbnew.ToMM(d.GetEnd().y - d.GetCenter().y)), 2))
        for d in car.GetDrawings() if d.GetLayer() == pcbnew.Edge_Cuts and d.GetShape() == pcbnew.SHAPE_T_CIRCLE
    }
    assert len(exp_holes) == 16 and exp_holes == got_holes
    ps = pcbnew.SHAPE_POLY_SET()
    assert car.GetBoardPolygonOutlines(ps, False) and ps.OutlineCount() == 1 and ps.HoleCount(0) == 16

    # 2. Independent per-slot auto-detection & isolation + U54 HDC2080DMBR internal leak/humidity sensor
    j5_nets = {pin: net for net, plist in cc.nets.items() for r, pin in plist if r == "J5"}
    assert "41" not in j5_nets and j5_nets["89"] == "FPGA_CLK16M" and j5_nets["91"] == "SUB_OSC"
    assert j5_nets["MP1"] == "GND" and j5_nets["MP2"] == "GND"
    assert ("U54", "1") in cc.nets["SENS_SDA"] and ("U54", "6") in cc.nets["I2C_SCL"]
    assert ("U54", "4") in cc.nets["HUM_INT"] and "HUM_INT" in j5_nets.values()

    oe_pins = ("1", "4", "10", "13")
    for k in range(4):
        s = k + 1
        # Independent EEPROM I2C SDA + 4.7k pull-up (ACK=present, NACK=empty/skipped) & DRDY + 10k pull-up (idle-high if empty)
        assert (f"J{s}", "18") in cc.nets[f"S{s}_SDA"] and (f"R{150 + k}", "1") in cc.nets[f"S{s}_SDA"]
        assert (f"R{150 + k}", "2") in cc.nets["+3V3"]
        assert (f"R{160 + k}", "1") in cc.nets[f"S{s}_DRDY"] and (f"R{160 + k}", "2") in cc.nets["+3V3"]
        assert f"S{s}_SDA" in j5_nets.values() and f"S{s}_DRDY" in j5_nets.values() and f"S{s}_CS" in j5_nets.values()
        for d in range(8):
            assert f"S{s}_DOUT{d}" in j5_nets.values()
        # Dedicated 300 mA TPS7A2045 LDO per slot (+5V_ANA_S1..S4: 98 mA loaded, 6.5 uA idle if slot empty, >110 dB isolation)
        assert (f"U{42 + k}", "5") in cc.nets[f"+5V_ANA_S{s}"]
        # Dedicated 10R Riso per slot on VCM_S1..S4 so empty/populated slot count never disturbs OPA320 phase margin
        r_iso = "R330" if k == 0 else f"R{334 + k}"
        assert (r_iso, "1") in cc.nets["VCM_BUF"] and (r_iso, "2") in cc.nets[f"VCM_S{s}"]
        # Dedicated per-slot star-clock output-enable S1..S4_CLK_EN_N + pull-up R380..R383 keeping empty slots silent Hi-Z
        assert f"S{s}_CLK_EN_N" in j5_nets.values()
        assert (f"R{380 + k}", "1") in cc.nets[f"S{s}_CLK_EN_N"] and (f"R{380 + k}", "2") in cc.nets["+3V3_CLK"]
        for b_idx in range(5):
            assert (f"U{33 + b_idx}", oe_pins[k]) in cc.nets[f"S{s}_CLK_EN_N"]

    # 3. Verify all 200 pins across J1..J4 on carrier-128 F.Cu land within <0.02 mm of rx-adc-32 J1 in 3D (X_cad, Y_cad)
    j1_adc = next(fp for fp in adc.GetFootprints() if fp.GetReference() == "J1")
    for k in range(4):
        mod_x0 = p.mod_x0(k)
        adc_xy = {pd.GetNumber(): (mod_x0 + pcbnew.ToMM(pd.GetPosition().x), pcbnew.ToMM(pd.GetPosition().y) - p.mod_ear)
                  for pd in j1_adc.Pads()}
        jk_car = next(fp for fp in car.GetFootprints() if fp.GetReference() == f"J{k + 1}")
        for pd in jk_car.Pads():
            ax, ay = adc_xy[pd.GetNumber()]
            cx_, cy_ = from_carrier(p, pcbnew.ToMM(pd.GetPosition().x), pcbnew.ToMM(pd.GetPosition().y))
            assert math.hypot(ax - cx_, ay - cy_) < 0.02, f"Slot {k + 1} Pin {pd.GetNumber()} 3D XY mismatch"

    # 4. Verify Standard-Key J5 FPGA-up orientation at top, HV at bottom-right, and 0 J* or HV parts under Colorlight i9
    j5 = next(fp for fp in car.GetFootprints() if fp.GetReference() == "J5")
    j5_p = {pd.GetNumber(): (cw - pcbnew.ToMM(pd.GetPosition().x), pcbnew.ToMM(pd.GetPosition().y)) for pd in j5.Pads()}
    assert pcbnew.ToMM(j5.GetPosition().y) < 20.0 and j5_p["1"][0] > j5_p["199"][0] and j5_p["MP1"][1] > j5_p["1"][1]
    scx, scy, sy_sock = p.sodimm_xy
    i9_rect = Rect(scx - p.i5_w / 2, scy - p.i5_h / 2, scx + p.i5_w / 2, sy_sock - 5.2)
    hv_refs = {r for h in HV_NETS for r, _ in cc.nets[h]}
    for fp in car.GetFootprints():
        if not fp.IsFlipped() or fp.GetReference() == "J5":
            continue
        ref = fp.GetReference()
        kind = str(fp.GetFPID().GetLibItemName())
        w0, h0 = PARTS[kind]["court"]
        a, b_ = (h0, w0) if round(fp.GetOrientationDegrees()) % 180 == 90 else (w0, h0)
        cx0, cy0 = pcbnew.ToMM(fp.GetPosition().x), pcbnew.ToMM(fp.GetPosition().y)
        bx0, by0 = from_carrier(p, cx0 - a / 2, cy0 - b_ / 2)
        bx1, by1 = from_carrier(p, cx0 + a / 2, cy0 + b_ / 2)
        if Rect(min(bx0, bx1), min(by0, by1), max(bx0, bx1), max(by0, by1)).hits(i9_rect):
            assert not ref.startswith("J") and ref not in hv_refs and PARTS[kind]["height"] <= 2.95
