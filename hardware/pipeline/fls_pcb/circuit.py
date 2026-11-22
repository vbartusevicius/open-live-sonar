"""Schematic as code: parts (ref, footprint kind, side, group) and nets (name → [(ref, pin)]).

Topology from docs/architecture.md and tools/drawings/stake_head.py view F. Part choices are the smallest catalogue
packages (est.) until the real schematic review; pin numbers follow the generic footprints in footprints.py.
"""

from dataclasses import dataclass, field


@dataclass
class Part:
    ref: str
    kind: str                 # footprint kind in footprints.py
    side: str                 # "F" (faces the plate) or "B" (faces the carrier)
    group: str                # placement group (channel cell, ADC block, power, connector)
    fixed: tuple = None       # (x, y) for mechanically placed parts (spring pins), module coordinates


@dataclass
class Circuit:
    name: str
    parts: dict = field(default_factory=dict)
    nets: dict = field(default_factory=dict)

    def add(self, ref, kind, side, group, fixed=None):
        assert ref not in self.parts, f"duplicate part ref {ref}"
        self.parts[ref] = Part(ref, kind, side, group, fixed)
        return ref

    def connect(self, net, *pins):
        self.nets.setdefault(net, []).extend(pins)

    def passive(self, ref, kind, side, group, a, b):
        self.add(ref, kind, side, group)
        self.connect(a, (ref, "1"))
        self.connect(b, (ref, "2"))


def module32(pin_xy: list, gnd_xy: list) -> Circuit:
    """One 32-ch RX module. pin_xy: 32 × rows in column-major order; gnd_xy: ground pins."""
    c = Circuit("rx-module-32")
    rows = len(pin_xy) // 32
    for i, (x, y) in enumerate(gnd_xy):
        c.add(f"JG{i + 1}", "pogo", "F", "pins", (x, y))
        c.connect("GND", (f"JG{i + 1}", "1"))
    for ch in range(32):
        sw_g, lna_g, bp_g, tay_g = f"sw{ch // 2}", f"lna{ch // 2}", f"bp{ch // 4}", f"tay{ch // 4}"
        sumn, lna_in = f"SUM{ch}", f"LIN{ch}"
        if rows == 1:
            j = c.add(f"J{ch + 1}A", "pogo_edge" if ch in (0, 31) else "pogo", "F", "pins", pin_xy[ch])
            c.connect(sumn, (j, "1"))
        else:
            for r, row in enumerate("ABC"):
                j = c.add(f"J{ch + 1}{row}", "pogo_edge" if ch in (0, 31) else "pogo", "F", "pins", pin_xy[3 * ch + r])
                if row == "B":
                    c.connect(sumn, (j, "1"))
                else:
                    c.connect(f"E{ch}{row}", (j, "1"))
            sw, k = f"U{100 + ch // 2}", 2 * (ch % 2)            # 4-ch SPST switch, 2 channels (rows A, C) per chip
            if ch % 2 == 0:
                c.add(sw, "qfn16_2x2", "F", sw_g)
                c.connect("+3V3", (sw, "13"))
                c.connect("GND", (sw, "EP"))
                c.connect("ROW_A_EN", (sw, "14"))
                c.connect("ROW_C_EN", (sw, "15"))
                c.passive(f"C{900 + ch}", "c0402", "F", sw_g, "+3V3", "GND")
            c.connect(f"E{ch}A", (sw, str(1 + 3 * k)))
            c.connect(sumn, (sw, str(2 + 3 * k)))
            c.connect(f"E{ch}C", (sw, str(4 + 3 * k)))
            c.connect(sumn, (sw, str(5 + 3 * k)))
        in_ac = f"IAC{ch}"
        c.passive(f"C{1000 + ch}", "c0402", "F", lna_g, "CAL", sumn)                # 1 pF CAL injection
        c.passive(f"C{950 + ch}", "c0402", "F", lna_g, sumn, in_ac)                 # 10 nF C0G AC coupling
        c.passive(f"R{1000 + ch}", "r0402", "F", lna_g, in_ac, lna_in)              # 100 R input protection
        c.add(f"D{ch}", "sot23_3", "F", lna_g)                                       # BAV99 1.5 pF TX clamp
        c.connect("GND", (f"D{ch}", "1"))
        c.connect("+5VA", (f"D{ch}", "2"))
        c.connect(lna_in, (f"D{ch}", "3"))
        c.passive(f"R{1100 + ch}", "r0402", "F", lna_g, lna_in, "VCM")
        lna, a = f"U{200 + ch // 2}", ch % 2                 # OPA2836IDGSR dual, VSSOP-10 3 × 3 mm (Stage 1 LNA)
        if a == 0:
            c.add(lna, "vssop10", "F", lna_g)
            c.connect("+5VA", (lna, "10"), (lna, "4"), (lna, "6"))                   # VS+, PD1, PD2 (must be driven high)
            c.connect("GND", (lna, "5"))
            c.passive(f"C{1200 + ch}", "c0402", "F", lna_g, "+5VA", "GND")
            c.passive(f"C{1100 + ch}", "c0402", "F", lna_g, "VCM", "GND")            # local VCM bypass per dual LNA
        inp, inn, out = (("3", "2", "1"), ("7", "8", "9"))[a]
        fb = f"FB{ch}"
        c.connect(lna_in, (lna, inp))
        c.connect(fb, (lna, inn))
        c.connect(f"LO{ch}", (lna, out))
        c.passive(f"R{1300 + ch}", "r0402", "F", lna_g, f"LO{ch}", fb)               # Rf
        c.passive(f"R{1400 + ch}", "r0402", "F", lna_g, fb, "VCM")                   # Rg
        bpf = f"U{250 + ch // 2}"                            # Stage 2 OPA2836IDGSR on B: +20 dB 2nd-order MFB LPF + R_tay
        if a == 0:
            c.add(bpf, "vssop10", "B", bp_g)
            c.connect("+5VA", (bpf, "10"), (bpf, "4"), (bpf, "6"))
            c.connect("GND", (bpf, "5"))
            c.connect("VCM", (bpf, "3"), (bpf, "7"))
            c.passive(f"C{1700 + ch}", "c0402", "B", bp_g, "+5VA", "GND")
            c.passive(f"C{1750 + ch}", "c0402", "B", bp_g, "VCM", "GND")
        bp1, bp2, fb2, mx_amp, bp_out = f"BP1_{ch}", f"BP2_{ch}", f"FB2_{ch}", f"MXA{ch}", f"MX{ch}"
        c.passive(f"C{1300 + ch}", "c0402", "B", bp_g, f"LO{ch}", bp1)               # AC couple into MFB
        c.passive(f"R{1500 + ch}", "r0402", "B", bp_g, bp1, bp2)                     # MFB R1
        c.passive(f"C{1400 + ch}", "c0402", "B", bp_g, bp2, "VCM")                   # MFB shunt C1
        c.passive(f"R{1540 + ch}", "r0402", "B", bp_g, bp2, mx_amp)                  # MFB feedback R2
        c.passive(f"R{1650 + ch}", "r0402", "B", bp_g, bp2, fb2)                     # MFB R3 -> IN-
        c.passive(f"C{1450 + ch}", "c0402", "B", bp_g, mx_amp, fb2)                  # MFB feedback C2
        c.connect(fb2, (bpf, inn))
        c.connect(mx_amp, (bpf, out))
        c.passive(f"R{1600 + ch}", "r0402", "B", bp_g, mx_amp, bp_out)               # 68 R low-Z Tayloe drive (DC @ VCM)
        mux, m = f"U{300 + ch // 2}", ch % 2                 # SN74CBT3253CRGYR dual 1:4, VQFN-16 3.5 × 4 (on F of ADC)
        if m == 0:
            c.add(mux, "qfn16_35x4", "B", tay_g)
            c.connect("+5VA", (mux, "16"))
            c.connect("GND", (mux, "1"), (mux, "8"), (mux, "15"), (mux, "EP"))       # 1OE, GND, 2OE, thermal pad
            c.connect("LO_S1", (mux, "2"))
            c.connect("LO_S0", (mux, "14"))
            c.passive(f"C{1600 + ch}", "c0402", "B", tay_g, "+5VA", "GND")
        com, outs = (("7", ("6", "5", "4", "3")), ("9", ("10", "11", "12", "13")))[m]
        c.connect(bp_out, (mux, com))
        for q, op in enumerate(outs):                        # 4 Tayloe C0G sampling caps + anti-alias RC
            node = f"T{ch}_{q}"
            c.connect(node, (mux, op))
            c.passive(f"C{2000 + 4 * ch + q}", "c0402", "B", tay_g, node, "VCM")
            c.passive(f"R{2000 + 4 * ch + q}", "r0402", "B", f"adc{ch // 4}", node, f"A{ch}_{q}")
        for pair, (pp, nn) in enumerate(((0, 2), (1, 3))):  # I = C0 − C2, Q = C1 − C3
            c.passive(f"C{3000 + 2 * ch + pair}", "c0402", "B", f"adc{ch // 4}", f"A{ch}_{pp}", f"A{ch}_{nn}")
    adc_ain = ((("29", "30"), ("32", "31")), (("1", "2"), ("4", "3")),
               (("5", "6"), ("8", "7")), (("9", "10"), ("12", "11")))
    for n in range(8):                                       # ADS131M08IPBSR: 32 pins, TQFP-32 5 × 5 / 7 × 7 (TI Table 5-1)
        adc, g = f"U{400 + n}", f"adc{n}"
        c.add(adc, "tqfp32_5x5", "B", g)
        for i in range(4):
            ch = 4 * n + i
            (ip, inn), (qp, qn) = adc_ain[i]
            c.connect(f"A{ch}_0", (adc, ip))
            c.connect(f"A{ch}_2", (adc, inn))
            c.connect(f"A{ch}_1", (adc, qp))
            c.connect(f"A{ch}_3", (adc, qn))
        for pin in ("13", "25", "28"):                       # AGND, DGND (no EP on TQFP-32 PBS)
            c.connect("GND", (adc, pin))
        for pin, net in (("15", "AVDD"), ("26", "DVDD"), ("23", "CLKIN"), ("19", "SCLK"), ("21", "DIN"),
                         ("16", "SYNC"), ("17", "CS")):      # shared CS across 8 simultaneous ADCs
            c.connect(net, (adc, pin))
        if n == 0:
            c.connect("DRDY", (adc, "18"))                   # one DRDY interrupt per synchronous 8-ADC bank
        c.connect(f"DOUT{n}", (adc, "20"))
        c.connect(f"CAP{n}", (adc, "24"))                    # internal digital LDO 220 nF cap (REFIN=14 uses int 1.2 V)
        c.passive(f"C{4000 + n}", "c0402", "B", g, "AVDD", "GND")
        c.passive(f"C{4100 + n}", "c0402", "B", g, "DVDD", "GND")
        c.passive(f"C{4200 + n}", "c0402", "B", g, f"CAP{n}", "GND")
        c.passive(f"C{2200 + n}", "c0402", "B", f"tay{n}", "VCM", "GND")             # local VCM bypass per Tayloe bank
    for i, (net_in, net_out) in enumerate((("+5V_IN", "+5VA"), ("+5V_IN", "AVDD"), ("+3V3_IN", "DVDD"),
                                           ("+3V3_IN", "+3V3"))):
        reg = f"U{500 + i}"
        c.add(reg, "sot23_5", "B", "power")
        c.connect(net_in, (reg, "1"), (reg, "3"))            # VIN + EN tied high
        c.connect("GND", (reg, "2"))
        c.connect(net_out, (reg, "5"))
        c.passive(f"C{5000 + 2 * i}", "c0402", "B", "power", net_in, "GND")
        c.passive(f"C{5001 + 2 * i}", "c0402", "B", "power", net_out, "GND")
    c.add("U510", "tssop14", "B", "clk")                     # SN74LVC125APWR quad clock/LO buffer + 27 R source terms
    for pin in ("1", "4", "7", "10", "13"):
        c.connect("GND", ("U510", pin))
    c.connect("+3V3", ("U510", "14"))
    c.passive("C5110", "c0402", "B", "clk", "+3V3", "GND")
    for idx, (inp, out, sig_in, sig_drv, sig_out) in enumerate((
        ("2", "3", "CLK_IN", "CLKIN_DRV", "CLKIN"),
        ("5", "6", "LO_S0_IN", "LO_S0_DRV", "LO_S0"),
        ("9", "8", "LO_S1_IN", "LO_S1_DRV", "LO_S1"),
        ("12", "11", "SCLK_IN", "SCLK_DRV", "SCLK"),
    )):
        c.connect(sig_in, ("U510", inp))
        c.connect(sig_drv, ("U510", out))
        c.passive(f"R{5101 + idx}", "r0402", "B", "clk", sig_drv, sig_out)
    c.add("U511", "sot23_5", "B", "power")                   # ID / calibration EEPROM
    for pin, net in (("1", "SCL"), ("2", "GND"), ("3", "SDA"), ("5", "+3V3")):
        c.connect(net, ("U511", pin))
    c.passive("R5100", "r0402", "B", "power", "VCM_IN", "VCM")
    c.passive("C5100", "c0402", "B", "power", "VCM", "GND")
    row_ctrl = ["ROW_A_EN", "ROW_C_EN"] if rows > 1 else []
    bot = [f"DOUT{n}" for n in (7, 5, 3, 1)] + ["CS", "DRDY", *row_ctrl, "CAL", "SCL", "SDA", "VCM_IN", "+5V_IN", "+3V3_IN"]
    top = [f"DOUT{n}" for n in (0, 2, 4, 6)] + ["SCLK_IN", "DIN", "SYNC", "CLK_IN", "LO_S0_IN", "LO_S1_IN"]

    def _pack_j1(sigs):
        row = ["GND"] * 25
        for i, s in enumerate(sigs):
            row[int((i + 0.5) * 25 / len(sigs))] = s
        return row

    j1_pins = _pack_j1(bot) + _pack_j1(top)                  # interleaved GND next to clocks and DOUT lanes
    c.add("J1", "b2b_50", "B", "connector")                  # stacker to the ECP5 carrier, 2 × 25, 0.5 mm (est.)
    for i, net in enumerate(j1_pins):
        c.connect(net, ("J1", str(i + 1)))
    return c


def tx_board(pin_xy: list, gnd_xy: list) -> Circuit:
    """TX contact board: 1 (or 3) HV spring pin(s) + 2 ground pins (strip's ground tabs) to JST XH connector."""
    c = Circuit("tx-board")
    for i, xy in enumerate(pin_xy):
        c.add(f"J{i + 1}", "pogo", "F", "pins", xy)
        c.connect(f"TX{i + 1}", (f"J{i + 1}", "1"))
    kind = "jst_xh_2" if len(pin_xy) == 1 else "jst_xh_4"
    c.add("J10", kind, "B", "connector")                    # JST XH 250 V, in the strip beside the TX bar
    for i in range(len(pin_xy)):
        c.connect(f"TX{i + 1}", ("J10", str(i + 1)))
    for i, xy in enumerate(gnd_xy):
        c.add(f"J{i + 4}", "pogo", "F", "pins", xy)
        c.connect("TX_RTN", (f"J{i + 4}", "1"))
    c.connect("TX_RTN", ("J10", "2" if len(pin_xy) == 1 else "4"))
    return c


def stats(c: Circuit) -> dict:
    pins = sum(len(v) for v in c.nets.values())
    return {"parts": len(c.parts), "nets": len(c.nets), "pins": pins,
            "airwires": sum(len(v) - 1 for v in c.nets.values() if len(v) > 1)}
