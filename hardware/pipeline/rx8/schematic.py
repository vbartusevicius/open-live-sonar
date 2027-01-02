#!/usr/bin/env python3
"""Circuit of the 8-receiver board (rx8): writes the KiCad schematic. Values come from rx_chain.py.

python3 hardware/pipeline/rx8/schematic.py OUT_DIR   (needs KiCad's symbol libraries)
"""
import sys
from pathlib import Path

from sexpr import Sheet, library, uid

R, C = "Resistor_SMD:R_0805_2012Metric", "Capacitor_SMD:C_0805_2012Metric"
FP = dict(R=R, C=C, L="Inductor_SMD:L_1210_3225Metric", FB="Inductor_SMD:L_0805_2012Metric", D="Package_TO_SOT_SMD:SOT-23", SW="Package_TO_SOT_SMD:SOT-23-6",
          Q="Package_SO:SOIC-14_3.9x8.7mm_P1.27mm", ADC="Package_SO:TSSOP-30_4.4x7.8mm_P0.5mm", LDO="Package_TO_SOT_SMD:SOT-23-5")
ROOT = uid("root"); PATHS = [f"/{ROOT}/{uid('sheet', f'Receivers {2 * n + 1} and {2 * n + 2}')}" for n in range(4)]


def channel(s, j, y):
    """One receiver. j: 0 or 1 inside the pair, y: main line."""
    ref = lambda k, i: {p: f"{k}{2 * n + j + 1}{i:02d}" for n, p in enumerate(PATHS)}; one = lambda k, o=0: {p: f"{k}{2 * n + j + 1 + o}" for n, p in enumerate(PATHS)}
    quad = {p: f"U{n + 1}" for n, p in enumerate(PATHS)}; r = lambda i, v, at, rot=0: s.add("R", ref("R", i), v, at, rot, R); c = lambda i, v, at, rot=0: s.add("C", ref("C", i), v, at, rot, C)
    gnd = lambda p: s.label("GND", p, 270); up = lambda n, p: s.label(n, p, 90)
    s.label(f"IN{j + 1}", (20.32, y), 180, "hierarchical_label"); a = r(1, "220", (30.48, y), 90); s.wire((20.32, y), a(1))
    n = (43.18, y); d = s.add("BAV99", one("D"), "BAV99", (43.18, y + 15.24), 90, FP["D"]); b = r(2, "100k", (53.34, y - 10.16)); m = (53.34, y)
    s.wire(a(2), (38.1, y), n, m); s.wire((38.1, y), (38.1, d(3)[1]), d(3)) if d(3)[0] < 43 else s.wire((48.26, y), (48.26, d(3)[1]), d(3)); s.dot((38.1, y) if d(3)[0] < 43 else (48.26, y), m)
    gnd(d(1)) if d(1)[1] > d(2)[1] else up("GND", d(1)); up("+5VA", d(2)) if d(1)[1] > d(2)[1] else s.label("+5VA", d(2), 270); s.wire(b(2), m); up("VB", b(1))
    u1, u2 = ((1, (1, 2, 3)), (2, (7, 6, 5))) if j == 0 else ((4, (14, 13, 12)), (3, (8, 9, 10)))

    def amp(x, unit, rf, rg, cg, vf, vg, src):
        o, minus, plus = unit[1]; u = s.add("OPA1679", quad, "OPA1679", (x, y + 2.54), 0, FP["Q"], unit[0]); s.wire(src, u(plus)); lo = y + 17.78; fx = u(minus)[0] - 2.54
        f = r(rf, vf, (x, lo), 90); g = r(rg, vg, (fx, lo + 7.62)); cc = c(cg, "10n", (fx, lo + 17.78)); s.wire(u(minus), (fx, u(minus)[1]), (fx, lo), g(1)); s.wire((fx, lo), f(1)); s.wire(f(2), (x + 10.16, lo), (x + 10.16, u(o)[1]), u(o)); s.wire(g(2), cc(1)); gnd(cc(2))
        s.dot((fx, lo), (x + 10.16, u(o)[1])); return (x + 10.16, u(o)[1])
    o1 = amp(71.12, u1, 3, 4, 1, "3.3k", "220", m); rt = r(5, "2.2k", (93.98, o1[1]), 90); s.wire(o1, rt(1)); t = (106.68, o1[1])
    l = s.add("L", one("L"), "100uH", (106.68, o1[1] + 10.16), 0, FP["L"], lcsc="C113073"); ct = c(2, "1.5n", (116.84, o1[1] + 10.16)); t2 = (116.84, o1[1]); s.wire(rt(2), t, t2); s.wire(t, l(1)); s.wire(t2, ct(1)); s.dot(t, t2)
    bot = o1[1] + 17.78; s.wire(l(2), (106.68, bot), (116.84, bot), ct(2)); s.label("VB", (106.68, bot), 270); s.dot((106.68, bot))
    y += 2.54; o2 = amp(139.7, u2, 6, 7, 3, "2k", "1k", t2); sw = s.add("SN74LVC1G3157", one("U", 10), "SN74LVC1G3157", (172.72, o2[1] + 2.54), 0, FP["SW"], lcsc="C10426"); s.wire(o2, sw(4)); s.label("LO", sw(6), 180); gnd(sw(2)); up("+3V3A", sw(5))
    dc = c(8, "100n", (187.96, o2[1] - 12.7)); up("+3V3A", dc(1)); gnd(dc(2))
    for k, (pin, ri, ci, ca, name) in enumerate(((1, 8, 4, 6, "P"), (3, 9, 5, 7, "M"))):
        yy = o2[1] + 22.86 * k; rr = r(ri, "1k", (203.2, yy), 90); s.wire(sw(pin), (193.04, sw(pin)[1]), (193.04, yy), rr(1)); q = (213.36, yy); cc = c(ci, "680p C0G", (213.36, yy + 7.62)); s.wire(rr(2), q, cc(1)); gnd(cc(2)); s.dot(q)
        ac = c(ca, "100n", (226.06, yy), 90); s.wire(q, ac(1)); s.wire(ac(2), (236.22, yy)); s.label(f"{name}{j + 1}", (236.22, yy), 0, "hierarchical_label")


def pair():
    s = Sheet("pair", "rx8: two receivers"); s.text("Ceramic, clamp, x16, 408 kHz filter, x3, switch at 361.4 kHz, converter", (20, 18)); channel(s, 0, 50.8); channel(s, 1, 165.1)
    u = s.add("OPA1679", {p: f"U{n + 1}" for n, p in enumerate(PATHS)}, "OPA1679", (266.7, 60.96), 0, FP["Q"], 5); s.label("+5VA", u(4), 90); s.label("GND", u(11), 270)
    for i, (net, x) in enumerate((("+5VA", 279.4), ("VB", 292.1))): c = s.add("C", {p: f"C{n + 31 + 4 * i}" for n, p in enumerate(PATHS)}, "100n", (x, 60.96), 0, C); s.label(net, c(1), 90); s.label("GND", c(2), 270)
    return s


def top():
    s = Sheet("root", "rx8: 8 receivers for the Neris sonar", "A2"); P = {f"/{ROOT}": ""}; at = lambda ref: {f"/{ROOT}": ref}; gnd = lambda p: s.label("GND", p, 270); up = lambda n, p: s.label(n, p, 90)
    s.text("Elements", (20, 22)); j = s.add("J16", at("J1"), "8 elements", (50.8, 50.8), 0, "rx8:Elements_8x3.8mm", bom=False)
    for k in range(8): s.label(f"E{k + 1}", j(2 * k + 1), 180); s.label("GND", j(2 * k + 2), 0)
    for n in range(4):
        pos = s.sheet(f"Receivers {2 * n + 1} and {2 * n + 2}", "pair.kicad_sch", (101.6, 30.48 + 30.48 * n), (38.1, 17.78), (("IN1", 1), ("P1", 0), ("IN2", 1), ("M1", 0), (None, 1), ("P2", 0), (None, 1), ("M2", 0)), n + 2)
        for p, q in pos.items():
            if p[0] == "I": s.label(f"E{2 * n + int(p[2])}", q, 180)
            else: s.label(f"{p[0]}{2 * n + int(p[1])}", q, 0)
    for a in range(2):
        x, y = 228.6 + 114.3 * a, 83.82; z = "AB"[a]; u = s.add("PCM1865", at(f"U{5 + a}"), "PCM1865", (x, y), 0, FP["ADC"], lcsc="C181312")
        for k, (pp, pm) in enumerate(((3, 1), (4, 2), (30, 28), (29, 27))): ch = 4 * a + k + 1; s.label(f"P{ch}", u(pp), 180); s.label(f"M{ch}", u(pm), 180)
        for pin, net in ((25, "MS"), (23, "MOSI"), (24, "MC"), (17, "BCK"), (16, "LRCK"), (18, f"D{z}1"), (19, f"D{z}2"), (22, f"Q{z}"), (26, "+3V3D"), (6, f"VREF{z}")): s.label(net, u(pin), 0)
        s.label("SCKI", u(15), 180); s.label("GND", u(10), 180); gnd(u(7)); gnd(u(12)); s.nc(u(5), u(9), u(20), u(21))
        for pin, net in ((8, "+3V3A"), (13, "+3V3D"), (14, "+3V3D"), (11, f"LDO{z}")): up(net, u(pin))
        for k, (net, v) in enumerate((("+3V3A", "10u"), ("+3V3A", "100n"), ("+3V3D", "10u"), ("+3V3D", "100n"), ("+3V3D", "100n"), (f"LDO{z}", "10u"), (f"LDO{z}", "100n"), (f"VREF{z}", "1u"))):
            c = s.add("C", at(f"C{11 + 10 * a + k}"), v, (x - 35.56 + 10.16 * k, 142.24), 0, C); up(net, c(1)); gnd(c(2))
    s.text("Ribbon to the LED-wall card (Colorlight 5A-75B), pin order of its HUB75 connector", (20, 172)); j = s.add("J16", at("J2"), "Ribbon 2x8", (50.8, 200.66), 0, "Connector_IDC:IDC-Header_2x08_P2.54mm_Vertical")
    nets = ("DA1", "DA2", "QA", "GND", "DB1", "DB2", "QB", None, "MOSI", "MC", "MS", "LRCK", "SCKI", "BCK", "LO", "GND")
    for k, n in enumerate(nets, 1): s.nc(j(k)) if not n else s.label(n if n in ("GND", "MOSI", "MC", "MS", "LRCK", "SCKI", "BCK") else n + "_J", j(k), 180 if k % 2 else 0)
    for k, n in enumerate(("DA1", "DA2", "QA", "DB1", "DB2", "QB", "LO")): r = s.add("R", at(f"R{k + 1}"), "100" if n == "LO" else "33", (109.22, 180.34 + 10.16 * k), 90, R); s.label(n, r(1), 180); s.label(n + "_J", r(2), 0)
    r = s.add("R", at("R8"), "10k", (139.7, 190.5), 0, R); up("+3V3D", r(1)); s.label("MS", r(2), 270)
    s.text("Power: 5 V in, 3.3 V and 2.05 V made here", (160, 172)); j = s.add("J2", at("J3"), "5 V in", (172.72, 200.66), 180, "Connector_JST:JST_XH_B2B-XH-A_1x02_P2.50mm_Vertical"); s.label("+5V_IN", j(1), 0); s.label("GND", j(2), 0)
    f = s.add("FB", at("FB1"), "600R 1A", (200.66, 200.66), 0, FP["FB"]); up("+5V_IN", f(1)); s.label("+5VA", f(2), 270); v = s.add("AP2112K-3.3", at("U7"), "AP2112K-3.3", (236.22, 200.66), 0, FP["LDO"]); s.label("+5VA", v(1), 180); s.label("+5VA", v(3), 180); gnd(v(2)); s.label("+3V3A", v(5), 0)
    f = s.add("FB", at("FB2"), "600R 1A", (256.54, 200.66), 0, FP["FB"]); up("+3V3A", f(1)); s.label("+3V3D", f(2), 270)
    for k, (net, val) in enumerate((("+5V_IN", "22u"), ("+5VA", "22u"), ("+5VA", "1u"), ("+3V3A", "10u"), ("VB", "10u"), ("VB", "100n"))): c = s.add("C", at(f"C{k + 1}"), val, (276.86 + 10.16 * k, 200.66), 0, C); up(net, c(1)); gnd(c(2))
    a = s.add("R", at("R9"), "6.2k", (347.98, 195.58), 0, R); b = s.add("R", at("R10"), "10k", (347.98, 205.74), 0, R); up("+3V3A", a(1)); s.wire(a(2), b(1)); s.label("VB", a(2), 0); gnd(b(2))
    for k, n in enumerate(("+5V_IN", "GND", "+5VA", "+3V3D", "LDOA", "LDOB")): p = s.add("FLAG", at(f"#FLG{k + 1}"), "PWR_FLAG", (365.76 + 12.7 * k, 200.66), 0, bom=False); s.label(n, p(1), 270)
    for k in range(2): s.add("HOLE", at(f"H{k + 1}"), "M2.5", (454.66 + 12.7 * k, 200.66), 0, "MountingHole:MountingHole_2.7mm_M2.5", bom=False)
    return s


if __name__ == "__main__":
    out = Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True); a, b = top(), pair(); a.write(out / "rx8.kicad_sch", True); b.write(out / "pair.kicad_sch"); library(out / "rx8.kicad_sym", (a, b))
    (out / "sym-lib-table").write_text('(sym_lib_table (version 7) (lib (name "rx8") (type "KiCad") (uri "${KIPRJMOD}/rx8.kicad_sym") (options "") (descr "")))\n')
    libs = {f.split(":")[0]: "${KICAD10_FOOTPRINT_DIR}/" + f.split(":")[0] + ".pretty" for f in (*FP.values(), "Connector_IDC:", "Connector_JST:", "MountingHole:")}; libs["rx8"] = "${KIPRJMOD}/rx8.pretty"
    (out / "fp-lib-table").write_text("(fp_lib_table (version 7)\n" + "\n".join(f'(lib (name "{n}") (type "KiCad") (uri "{u}") (options "") (descr ""))' for n, u in libs.items()) + "\n)\n")
    if not (out / "rx8.kicad_pro").exists(): (out / "rx8.kicad_pro").write_text("{}\n")
