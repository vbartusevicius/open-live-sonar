#!/usr/bin/env python3
"""Circuit of the power and transmitter board tx1: battery cut-off, 5 V supply, 12 V sender stage. Writes the KiCad schematic.

python3 hardware/pipeline/tx1/schematic.py OUT_DIR   (needs KiCad's symbol libraries)
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "rx8"))
import sexpr  # noqa: E402

sexpr.PROJECT[0] = "tx1"
R, C, C6 = "Resistor_SMD:R_0805_2012Metric", "Capacitor_SMD:C_0805_2012Metric", "Capacitor_SMD:C_1206_3216Metric"
SO8, EP, SOT, T2, CP = "Package_SO:SOIC-8_3.9x4.9mm_P1.27mm", "Package_SO:SOIC-8-1EP_3.9x4.9mm_P1.27mm_EP2.41x3.3mm_ThermalVias", "Package_TO_SOT_SMD:SOT-23", "TerminalBlock_Phoenix:TerminalBlock_Phoenix_MKDS-1,5-2-5.08_1x02_P5.08mm_Horizontal", "Capacitor_THT:CP_Radial_D10.0mm_P5.00mm"
AT = f"/{sexpr.uid('root')}"


def build():
    s = sexpr.Sheet("tx1", "tx1: power and transmitter for the Neris sonar", "A3"); gnd = lambda p: s.label("GND", p, 270); up = lambda n, p: s.label(n, p, 90)
    add = lambda sym, ref, val, at, rot=0, fp="", lcsc="", **k: s.add(sym, {AT: ref}, val, at, rot, fp, lcsc=lcsc, **k)

    def shunt(ref, val, net, x, y, fp=C, sym="C"): p = add(sym, ref, val, (x, y), 0, fp); up(net, p(1)); gnd(p(2)); return p

    def series(ref, val, a, b, at, rot=90, fp=R, sym="R", lcsc=""): p = add(sym, ref, val, at, rot, fp, lcsc); s.label(a, p(1), 180 if rot == 90 else 90); s.label(b, p(2), 0 if rot == 90 else 270); return p
    s.text("Battery in: reverse polarity, spikes, cut-off at 15 V (on again at about 16.5 V)", (20, 22)); j = add("J2", "J1", "M18 15-20.5 V", (38.1, 50.8), 180, T2); s.label("BAT", j(1), 0); s.label("GND", j(2), 0)
    for ref, x, g, d, src in (("Q1", 76.2, "G1", "BAT", "VP"), ("Q2", 121.92, "G2", "VSW", "VP")): q = add("PMOS", ref, "AO3401A", (x, 50.8), 0, SOT); s.label(g, q(1), 180); s.label(src, q(2), 270 if q(2)[1] > q(1)[1] else 90); s.label(d, q(3), 90 if q(3)[1] < q(1)[1] else 270)
    series("R10", "5.6k", "VP", "G1", (96.52, 45.72), 0); series("R11", "10k", "G1", "GND", (96.52, 66.04), 0); series("R4", "1.5k", "VP", "G2", (144.78, 45.72), 0); series("R5", "1.5k", "G2", "CMP", (144.78, 66.04), 0)
    u = add("TL431", "U2", "TL431", (172.72, 50.8), 0, SOT); s.label("CMP", u(1), 0); up("REF", u(2)); s.label("GND", u(3), 180)
    series("R1", "100k 1%", "VP", "REF", (193.04, 45.72), 0); series("R2", "18k 1%", "REF", "GND", (193.04, 66.04), 0); series("R3", "1M", "VSW", "REF", (208.28, 45.72), 0); shunt("C5", "100n", "REF", 208.28, 66.04)
    t = add("TVS", "D1", "SMBJ22A", (226.06, 50.8), 270, "Diode_SMD:D_SMB"); up("VP", t(1)); gnd(t(2)); assert t(1)[1] < t(2)[1], "the band of the spike diode goes to the battery"
    shunt("C1", "100u 35V", "VSW", 243.84, 50.8, "Capacitor_THT:CP_Radial_D8.0mm_P3.50mm", "CP"); shunt("C2", "4.7u 50V", "VSW", 259.08, 50.8, C6); shunt("C3", "4.7u 50V", "VSW", 274.32, 50.8, C6); shunt("C4", "100n 50V", "VSW", 289.56, 50.8)
    s.text("5 V, 3 A for the receivers, the LED-wall card and the router. The card's 2.05 MHz clock on SYNC keeps it clear of the sonar band", (20, 88)); u = add("LMR14030S", "U1", "LMR14030S", (71.12, 114.3), 0, EP, "C182078")
    for p, n, a in ((2, "VSW", 180), (3, "VSW", 180), (4, "RT", 180), (1, "BOOT", 0), (8, "SW", 0), (5, "FB", 0), (6, "SS", 0)): s.label(n, u(p), a)
    gnd(u(7)); gnd(u(9)); series("R7", "11.5k 1%", "RT", "SYN", (109.22, 106.68), 0); series("R18", "1k", "SYN", "GND", (109.22, 127), 0); series("C18", "10p C0G", "RT", "SYN", (93.98, 127), 0, C, "C"); series("R19", "100", "SYNC", "SYN", (71.12, 137.16)); shunt("C6", "22n", "SS", 124.46, 114.3); series("C7", "100n", "BOOT", "SW", (139.7, 114.3), 0, C, "C"); d = add("DS", "D2", "SS54", (154.94, 114.3), 270, "Diode_SMD:D_SMA")
    top, bot = sorted((d(1), d(2)), key=lambda p: p[1]); up("SW", top); gnd(bot); assert d(1) == top, "catch diode must have its cathode at the switch"
    series("L1", "2.2uH 5A", "SW", "+5V", (172.72, 114.3), 0, "Inductor_SMD:L_Changjiang_FNR5030S", "L"); series("R8", "100k 1%", "+5V", "FB", (190.5, 106.68), 0); series("R9", "17.8k 1%", "FB", "GND", (190.5, 127), 0)
    for k, (ref, v) in enumerate((("C8", "22u"), ("C9", "22u"), ("C10", "100n"))): shunt(ref, v, "+5V", 208.28 + 15.24 * k, 114.3)
    series("R6", "1k", "+5V", "LED", (254, 106.68), 0); d = add("LED", "D3", "green", (254, 127), 90, "LED_SMD:LED_0805_2012Metric"); top, bot = sorted((d(1), d(2)), key=lambda p: p[1]); up("LED", d(2)); gnd(d(1)) if d(1) == bot else s.label("GND", d(1), 90)
    series("R12", "3.3k", "VSW", "GND", (271.78, 114.3), 0); j = add("J2", "J2", "5 V out", (304.8, 114.3), 0, T2); s.label("+5V", j(1), 180); s.label("GND", j(2), 180)
    s.text("Sender: 12 V from a small store, so a stuck signal cannot pull more than the 0.1 A regulator gives", (20, 155)); u = add("L78L12", "U5", "L78L12", (45.72, 180.34), 0, "Package_TO_SOT_SMD:SOT-89-3"); s.label("VSW", u(3), 180); gnd(u(2)); s.label("+12V", u(1), 0)
    shunt("C11", "1u 50V", "VSW", 27.94, 200.66); shunt("C12", "470u 16V", "+12V", 68.58, 190.5, CP, "CP")
    for k, x in enumerate((106.68, 165.1)):
        z = "AB"[k]; u = add("UCC27524D", f"U{3 + k}", "UCC27524A", (x, 180.34), 0, SO8, "C465729"); up("+12V", u(6)); gnd(u(3))
        for p in (1, 8): s.label("+12V", u(p), 180)
        for p in (2, 4): s.label("IN" + z, u(p), 180)
        for p in (5, 7): s.label("OUT" + z, u(p), 0)
        shunt(f"C{13 + 2 * k}", "1u 50V", "+12V", x + 27.94, 177.8, C6); shunt(f"C{14 + 2 * k}", "100n", "+12V", x + 27.94, 203.2); series(f"R{13 + 2 * k}", "100", f"TX{z}", "IN" + z, (x - 7.62, 210.82)); series(f"R{14 + 2 * k}", "10k", "IN" + z, "GND", (x - 7.62, 220.98))
    series("C17", "1u 50V", "OUTA", "PRI", (220.98, 177.8), 90, C6, "C"); t = add("XFMR", "T1", "FT50-43 10:50", (251.46, 180.34), 0, "tx1:Toroid_4_wires"); s.label("PRI", t(1), 180); s.label("OUTB", t(2), 180); s.label("GND", t(3), 0); s.label("SEC", t(4), 0)
    series("L2", "150uH", "SEC", "SEND", (287.02, 177.8), 90, "Inductor_SMD:L_1210_3225Metric", "L"); series("R17", "100k", "SEND", "GND", (302.26, 190.5), 0); j = add("J2", "J3", "Sender, up to 130 V", (327.66, 180.34), 0, T2); s.label("SEND", j(1), 180); s.label("GND", j(2), 180)
    s.text("Ribbon, same order as the receiver boards: 3 and 7 drive the sender, 8 (free there) times the 5 V supply", (215, 215)); j = add("J16", "J4", "Ribbon 2x8", (254, 236.22), 0, "Connector_IDC:IDC-Header_2x08_P2.54mm_Vertical")
    for k in range(1, 17):
        n = {3: "TXA", 7: "TXB", 8: "SYNC", 4: "GND", 16: "GND"}.get(k); s.label(n, j(k), 180 if k % 2 else 0) if n else s.nc(j(k))
    for k, n in enumerate(("BAT", "GND", "VP", "VSW", "+5V")): p = add("FLAG", f"#FLG{k + 1}", "PWR_FLAG", (30.48 + 12.7 * k, 241.3), bom=False); s.label(n, p(1), 270)
    for k in range(2): add("HOLE", f"H{k + 1}", "M2.5", (190.5 + 10.16 * k, 241.3), fp="MountingHole:MountingHole_2.7mm_M2.5", bom=False)
    return s


if __name__ == "__main__":
    out = Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True); s = build(); s.write(out / "tx1.kicad_sch", True); sexpr.library(out / "tx1.kicad_sym", (s,))
    (out / "sym-lib-table").write_text('(sym_lib_table (version 7) (lib (name "tx1") (type "KiCad") (uri "${KIPRJMOD}/tx1.kicad_sym") (options "") (descr "")))\n')
    names = ("Resistor_SMD", "Capacitor_SMD", "Capacitor_THT", "Package_SO", "Package_TO_SOT_SMD", "TerminalBlock_Phoenix", "Inductor_SMD", "Diode_SMD", "LED_SMD", "Connector_IDC", "MountingHole"); libs = {n: "${KICAD10_FOOTPRINT_DIR}/" + n + ".pretty" for n in names} | {"tx1": "${KIPRJMOD}/tx1.pretty"}
    (out / "fp-lib-table").write_text("(fp_lib_table (version 7)\n" + "\n".join(f'(lib (name "{n}") (type "KiCad") (uri "{u}") (options "") (descr ""))' for n, u in libs.items()) + "\n)\n")
    if not (out / "tx1.kicad_pro").exists(): (out / "tx1.kicad_pro").write_text("{}\n")
