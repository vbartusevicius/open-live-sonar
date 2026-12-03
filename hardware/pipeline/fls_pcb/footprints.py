"""Generic footprints as data: pads (name, x, y, w, h) in mm about the part centre, plus a courtyard (w, h)."""

PARTS = {}


def _two(w, h, pitch, cw, ch):
    return {"pads": [("1", -pitch / 2, 0, w, h), ("2", pitch / 2, 0, w, h)], "court": (cw, ch), "height": 0.6}


CLEAR = 0.2                                        # copper clearance of the default net class
COURT_MARGIN = 0.38                                # courtyard beyond pads: ≥ 0.76 mm gap fits 0.40 mm via + tracks
IC_MARGIN = 0.55                                   # extra escape halo around multi-pin QFNs / B2Bs / TSSOPs


def _qfn(n, body, pitch, pad_l=0.6, ep=None, height=0.8):
    """Pads ≤ pitch − 0.2 wide; their inner ends stop short of the corners so adjacent sides never touch."""
    per = n // 4
    pads, span = [], (per - 1) * pitch
    w = round(min(0.25, pitch - CLEAR - 0.01), 3)
    outer = body / 2 + 0.2
    inner = max(outer - pad_l, span / 2 + w / 2 + CLEAR)
    off, length = (outer + inner) / 2, outer - inner
    for side in range(4):
        for i in range(per):
            t = -span / 2 + i * pitch
            k = side * per + i + 1
            pads.append((str(k), *((-off, t, length, w), (t, off, w, length), (off, -t, length, w),
                                   (-t, -off, w, length))[side]))
    if ep:
        pads.append(("EP", 0, 0, min(ep, 2 * (inner - CLEAR)), min(ep, 2 * (inner - CLEAR))))
    return {"pads": pads, "court": (body + 0.8, body + 0.8), "height": height}


def _qfn_rect(nx, ny, w_body, h_body, pitch, pad_l=0.6, ep=None, height=0.8):
    """Rectangular QFN with ny pins on Left/Right and nx pins on Bottom/Top (counter-clockwise from pin 1 top-left)."""
    w = round(min(0.25, pitch - CLEAR - 0.01), 3)
    ox, oy = w_body / 2 + 0.2, h_body / 2 + 0.2
    ix, iy = max(ox - pad_l, ((nx - 1) * pitch + w) / 2 + CLEAR), max(oy - pad_l, ((ny - 1) * pitch + w) / 2 + CLEAR)
    cx, lx = (ox + ix) / 2, ox - ix
    cy, ly = (oy + iy) / 2, oy - iy
    pads, k = [], 1
    for i in range(ny):
        pads.append((str(k), -cx, -(ny - 1) * pitch / 2 + i * pitch, lx, w)); k += 1
    for i in range(nx):
        pads.append((str(k), -(nx - 1) * pitch / 2 + i * pitch, cy, w, ly)); k += 1
    for i in range(ny):
        pads.append((str(k), cx, (ny - 1) * pitch / 2 - i * pitch, lx, w)); k += 1
    for i in range(nx):
        pads.append((str(k), (nx - 1) * pitch / 2 - i * pitch, -cy, w, ly)); k += 1
    if ep:
        ew, eh = ep if isinstance(ep, tuple) else (ep, ep)
        pads.append(("EP", 0, 0, min(ew, 2 * (ix - CLEAR)), min(eh, 2 * (iy - CLEAR))))
    return {"pads": pads, "court": (w_body + 0.8, h_body + 0.8), "height": height}


def _dual_row(n, pitch, row, pad_w=1.2, pad_h=0.4, body_l=None, height=1.2):
    per = n // 2
    span = (per - 1) * pitch
    pads = [(str(i + 1), -row / 2, -span / 2 + i * pitch, pad_w, pad_h) for i in range(per)]
    pads += [(str(per + i + 1), row / 2, span / 2 - i * pitch, pad_w, pad_h) for i in range(per)]
    return {"pads": pads, "court": (row + pad_w + 0.6, (body_l or span + 1.0) + 0.6), "height": height}


PARTS["r0402"] = _two(0.6, 0.5, 1.0, 1.6, 1.0)
PARTS["c0402"] = _two(0.6, 0.5, 1.0, 1.6, 1.0)
PARTS["r0603"] = _two(0.9, 0.8, 1.6, 2.4, 1.3)
PARTS["c0603"] = _two(0.9, 0.8, 1.6, 2.4, 1.3)
PARTS["r0805"] = _two(1.1, 1.35, 1.9, 2.9, 1.9)
PARTS["c0805"] = _two(1.1, 1.35, 1.9, 2.9, 1.9)
PARTS["x2qfn8_15x15"] = _qfn(8, 1.5, 0.5, pad_l=0.45, height=0.4)  # TI ADS7046IRUGR 1.5x1.5mm 8-X2QFN (zero BGA)
PARTS["qfn10_2x2"] = _qfn(12, 2.0, 0.4)                 # 10 used of 12 positions (generic)
PARTS["vssop10"] = _dual_row(10, 0.5, 4.4, pad_w=1.35, pad_h=0.30, body_l=3.0, height=1.1)
PARTS["qfn16_2x2"] = _qfn(16, 2.0, 0.4, ep=0.9)
PARTS["qfn16_35x4"] = _qfn_rect(2, 6, 3.5, 4.0, 0.5, ep=(2.05, 2.55))
PARTS["qfn32_4x4"] = _qfn(32, 4.0, 0.4, ep=2.6)
PARTS["tqfp32_5x5"] = _qfn(32, 6.2, 0.5, pad_l=1.2)    # TI PBS 5x5 body / 7.0x7.0 lead span, 0.5 mm pitch, no EP
PARTS["qfn32_5x5"] = _qfn(32, 5.0, 0.5, ep=3.1)
PARTS["tssop14"] = _dual_row(14, 0.65, 5.8, body_l=5.0)
PARTS["sot23_3"] = {"pads": [("1", -0.95, 1.1, 0.6, 0.8), ("2", 0.95, 1.1, 0.6, 0.8), ("3", 0.0, -1.1, 0.6, 0.8)],
                    "court": (3.2, 3.2), "height": 1.1}
PARTS["sot23_5"] = {"pads": [("1", -0.95, 1.3, 0.6, 1.0), ("2", 0, 1.3, 0.6, 1.0), ("3", 0.95, 1.3, 0.6, 1.0),
                             ("4", 0.95, -1.3, 0.6, 1.0), ("5", -0.95, -1.3, 0.6, 1.0)], "court": (3.6, 3.8),
                    "height": 1.2}
# front ↔ ADC board B2B (ADR-0032): 2 × 50 at 0.4 mm along X, rows 1.9 mm apart, 3.0 mm stack (Hirose DF40 class, est.)
PARTS["b2b_100"] = {"pads": [(str(r * 50 + i + 1), (i - 24.5) * 0.4 * (1 if r == 0 else -1), (r - 0.5) * 1.9, 0.2, 0.7)
                             for r in range(2) for i in range(50)], "court": (21.6, 3.5), "height": 1.5}
PARTS["b2b_100_mate"] = {"pads": [(n, -x, y, w, h) for n, x, y, w, h in PARTS["b2b_100"]["pads"]],
                         "court": (21.6, 3.5), "height": 1.5}
PARTS["b2b_50"] = _dual_row(50, 0.5, 3.6, pad_w=1.0, pad_h=0.3, height=7.0)
PARTS["b2b_50_mate"] = {"pads": [(n, x, -y, w, h) for n, x, y, w, h in PARTS["b2b_50"]["pads"]],
                        "court": (5.2, 13.6), "height": 5.0}
# TE 1827341-4 / 1473149-4 Standard-Key DDR2-200 1.8V right-angle SMT socket (8.0 mm height: 5.6 mm under card):
# Viewed from top with latch arms pointing down (+Y): Pin 1 & 1.8V notch on right (+X) so Colorlight i9 sits FPGA-up.
PARTS["sodimm_200"] = {
    "pads": ([(str(2 * i + 1 + r), round(31.65 - i * 0.6 - (0.30 if r else 0.0) - (3.60 if i >= 20 else 0.0), 3),
               -4.10 if r == 0 else 4.10, 0.35, 2.00) for i in range(100) for r in range(2)]
             + [("MP1", -32.55, 12.0, 4.2, 4.5), ("MP2", 32.55, 12.0, 4.2, 4.5)]),
    "court": (69.4, 10.2), "height": 8.8,
}
PARTS["bga24_6x8"] = {
    "pads": [(f"{'ABCDE'[r]}{c + 1}", (c - 2) * 1.0, (r - 2) * 1.0, 0.45, 0.45)
             for r in range(5) for c in range(5) if not (r == 0 and c == 0)],
    "court": (6.8, 8.8), "height": 1.2,
}
PARTS["tcxo_3225"] = {
    "pads": [("1", -1.1, 0.8, 0.9, 0.7), ("2", 1.1, 0.8, 0.9, 0.7),
             ("3", 1.1, -0.8, 0.9, 0.7), ("4", -1.1, -0.8, 0.9, 0.7)],
    "court": (4.0, 3.3), "height": 1.0,
}
PARTS["lga14_25x3"] = _qfn_rect(3, 4, 2.5, 3.0, 0.5, pad_l=0.55, height=0.95)
PARTS["lga16_3x3"] = _qfn(16, 3.0, 0.5, pad_l=0.55, height=1.0)
PARTS["wson6_3x3"] = _dual_row(6, 1.0, 2.8, pad_w=0.90, pad_h=0.45, body_l=3.0, height=0.8)
PARTS["qfn12_4x4"] = _qfn(12, 4.0, 0.8, pad_l=0.65, ep=2.4, height=0.9)
PARTS["sot23_6"] = {
    "pads": [("1", -0.95, 1.3, 0.55, 0.95), ("2", 0.0, 1.3, 0.55, 0.95), ("3", 0.95, 1.3, 0.55, 0.95),
             ("4", 0.95, -1.3, 0.55, 0.95), ("5", 0.0, -1.3, 0.55, 0.95), ("6", -0.95, -1.3, 0.55, 0.95)],
    "court": (3.6, 3.8), "height": 1.2,
}
PARTS["soic8"] = _dual_row(8, 1.27, 5.4, pad_w=1.5, pad_h=0.6, body_l=4.9, height=1.7)
PARTS["soic8_ep"] = {
    "pads": PARTS["soic8"]["pads"] + [("EP", 0.0, 0.0, 2.4, 3.0)], "court": PARTS["soic8"]["court"], "height": 1.7,
}
PARTS["eth_xfmr_24"] = _dual_row(24, 1.27, 11.2, pad_w=1.6, pad_h=0.65, body_l=17.6, height=5.7)
PARTS["hdr_2x4"] = {
    "pads": [(str(2 * i + 1 + r), (r - 0.5) * 2.0, (i - 1.5) * 2.0, 1.3, 1.3) for i in range(4) for r in range(2)],
    "court": (4.8, 8.8), "height": 5.0, "drill": 0.85,
}
PARTS["jst_sh_2"] = {"pads": [("1", -0.5, 0.0, 0.6, 1.3), ("2", 0.5, 0.0, 0.6, 1.3)],
                     "court": (4.2, 4.6), "height": 2.9}
PARTS["sod123"] = _two(1.0, 1.2, 3.2, 4.8, 2.2)
PARTS["sod123"]["height"] = 1.3
PARTS["sod123_hv"] = _two(1.0, 1.2, 3.2, 5.2, 2.4)
PARTS["sod123_hv"]["height"] = 1.3
PARTS["smb"] = _two(2.0, 2.2, 4.3, 7.0, 4.4)
PARTS["smb"]["height"] = 2.4
PARTS["r1206"] = _two(1.0, 1.6, 3.0, 4.8, 2.4)
PARTS["r1206"]["height"] = 0.8
PARTS["c1206"] = _two(1.0, 1.6, 3.0, 4.8, 2.4)
PARTS["c1206"]["height"] = 1.1
PARTS["c1812"] = _two(1.2, 3.2, 4.2, 6.2, 4.2)
PARTS["c1812"]["height"] = 2.5
PARTS["led0805"] = _two(1.0, 1.2, 2.1, 3.8, 2.0)
PARTS["led0805"]["height"] = 0.8
PARTS["ind_4x4"] = _two(1.4, 3.6, 3.2, 5.4, 4.6)
PARTS["ind_4x4"]["height"] = 1.8  # Taiyo Yuden NR4018T2R2M 4x4x1.8 mm low-profile shielded 2 MHz buck inductor
PARTS["ind_6x6_hv"] = _two(1.6, 4.8, 4.6, 7.0, 6.4)
PARTS["ind_6x6_hv"]["height"] = 4.5
# SOT-223 250 V MOSFET & 8-pin HV flyback transformer: >= 1.35 mm pad-to-pad gaps keep >= 1.0 mm HV clearance.
PARTS["sot223_hv"] = {
    "pads": [("1", -2.3, 3.15, 0.95, 1.4), ("2", 0.0, 3.15, 0.95, 1.4),
             ("3", 2.3, 3.15, 0.95, 1.4), ("4", 0.0, -3.15, 3.0, 1.6)],
    "court": (7.2, 8.2), "height": 1.8,
}
PARTS["xfmr_hv_8"] = _dual_row(8, 2.5, 9.0, pad_w=1.6, pad_h=1.0, body_l=9.6, height=5.2)
PARTS["hv_4"] = {"pads": [(str(i + 1), (i - 1.5) * 2.0, 0, 1.4, 2.4) for i in range(4)], "court": (8.6, 4.0),
                 "height": 6.0}
# JST B2B-XH-A / B4B-XH-A vertical THT, 2.5 mm pitch, 250 V: 1.4 mm pads keep a 1.1 mm gap (HV rule ≥ 1.0 mm)
PARTS["jst_xh_2"] = {"pads": [(str(i + 1), 0, (i - 0.5) * 2.5, 1.4, 1.4) for i in range(2)], "court": (6.3, 7.9),
                     "height": 7.0, "drill": 0.95}
PARTS["jst_xh_4"] = {"pads": [(str(i + 1), 0, (i - 1.5) * 2.5, 1.4, 1.4) for i in range(4)], "court": (6.3, 12.9),
                     "height": 7.0, "drill": 0.95}
PARTS["jst_ph_2"] = {"pads": [(str(i + 1), (i - 0.5) * 2.0, 0, 1.25, 1.25) for i in range(2)], "court": (6.2, 4.8),
                     "height": 6.0, "drill": 0.80}
PARTS["jst_ph_6"] = {"pads": [(str(i + 1), (i - 2.5) * 2.0, 0, 1.25, 1.25) for i in range(6)], "court": (14.2, 4.8),
                     "height": 6.0, "drill": 0.80}
PARTS["shld_pad"] = {"pads": [("1", 0, 0, 2.4, 2.4)], "court": (3.2, 3.2), "height": 0.5, "drill": 1.10}
PARTS["wire_pads_4"] = {"pads": [(str(i + 1), 0, (i - 1.5) * 3.0, 2.0, 1.4) for i in range(4)], "court": (2.6, 11.0),
                        "height": 0.5}               # HV wire solder pads in one row: 1.6 mm gaps (≥ 1.0 mm HV rule)
PARTS["pogo"] = {"pads": [("1", 0, 0, 1.2, 1.2)], "court": (1.44, 1.44), "height": 3.3}
# outer columns sit 0.685 mm from the 55 mm board edge (1.73 mm acoustic pitch): 0.9 mm pad keeps 0.235 mm copper
# to edge (rule 0.2 mm = JLCPCB routed-edge minimum, to confirm); the 1.0 mm pin barrel still lands on it
PARTS["pogo_edge"] = {"pads": [("1", 0, 0, 0.9, 0.9)], "court": (1.2, 1.2), "height": 3.3}
PARTS["ptc_1812"] = {**_two(1.4, 3.2, 4.1, 6.2, 4.0), "height": 1.1}
PARTS["essop10_ep"] = {
    **_dual_row(10, 1.00, 5.4, pad_w=1.2, pad_h=0.58, body_l=5.1, height=1.75),
    "pads": [*_dual_row(10, 1.00, 5.4, pad_w=1.2, pad_h=0.58, body_l=5.1)["pads"], ("EP", 0, 0, 2.2, 3.2)],
}
# HRO TYPE-C-31-M-12 16P power/USB2 SMD receptacle (C165948): 10 signal/power pins on 0.65 mm pitch + 2 shield lugs
PARTS["usbc_16p"] = {
    "pads": [
        ("G1", -3.20, -2.6, 0.60, 1.1), ("V1", -2.40, -2.6, 0.55, 1.1),
        ("CC1", -1.65, -2.6, 0.32, 1.1), ("DP1", -1.00, -2.6, 0.32, 1.1), ("DM1", -0.35, -2.6, 0.32, 1.1),
        ("DM2", 0.35, -2.6, 0.32, 1.1), ("DP2", 1.00, -2.6, 0.32, 1.1), ("CC2", 1.65, -2.6, 0.32, 1.1),
        ("V2", 2.40, -2.6, 0.55, 1.1), ("G2", 3.20, -2.6, 0.60, 1.1),
        ("SH1", -4.32, 0.4, 1.0, 2.1), ("SH2", 4.32, 0.4, 1.0, 2.1),
    ],
    "court": (10.2, 8.2), "height": 3.2,
}
# Non-magnetic shielded 8P8C THT RJ45 (XKB X8811-S01-12 / Amphenol RJHSE5380): staggered 1.27 mm pins + 2 shield tabs
PARTS["rj45_sh"] = {
    "pads": [
        *[(str(i + 1), (i - 3.5) * 1.27, -2.54 if i % 2 == 0 else -5.08, 1.50, 1.50) for i in range(8)],
        ("SH1", -7.87, 0.0, 2.5, 2.5), ("SH2", 7.87, 0.0, 2.5, 2.5),
    ],
    "court": (17.2, 16.4), "height": 13.5, "drill": 0.95,
}
PARTS["term_2p_508"] = {
    "pads": [("1", -2.54, 0.0, 2.6, 2.6), ("2", 2.54, 0.0, 2.6, 2.6)],
    "court": (10.6, 8.2), "height": 10.0, "drill": 1.40,
}
PARTS["sot23_6"] = {
    "pads": [
        ("1", -1.25, -0.95, 0.9, 0.55), ("2", -1.25, 0.0, 0.9, 0.55), ("3", -1.25, 0.95, 0.9, 0.55),
        ("4", 1.25, 0.95, 0.9, 0.55), ("5", 1.25, 0.0, 0.9, 0.55), ("6", 1.25, -0.95, 0.9, 0.55),
    ],
    "court": (4.0, 3.6), "height": 1.45,
}
# Lite-On LTST-C19HE1WT 1.6x1.6 mm 4-pin Common-Anode SMD RGB LED (1=R, 2=G, 3=B, 4=Common Anode)
PARTS["rgb_1616"] = {
    "pads": [
        ("1", -0.65, -0.50, 0.65, 0.55), ("2", -0.65, 0.50, 0.65, 0.55),
        ("3", 0.65, 0.50, 0.65, 0.55), ("4", 0.65, -0.50, 0.65, 0.55),
    ],
    "court": (2.6, 2.4), "height": 0.60,
}
# XINGLIGHT XL-5050RGBC 5.0x5.0 mm 6-pin J-lead SMD RGB LED (C2843868: 1=B-, 2=R-, 3=G-, 4=G+, 5=R+, 6=B+)
PARTS["rgb_5050"] = _dual_row(6, 1.60, 4.4, pad_w=1.4, pad_h=0.95, body_l=5.2, height=1.60)
PARTS["qfn24_4x4"] = _qfn(24, 4.0, 0.5, pad_l=0.65, ep=2.4, height=0.9)  # 4x4 mm VQFN-24
# TI BQ25798RQMR 29-pin VQFN-HR (4x4 mm): 9 Left (1..9), 6 Bottom (10..15), 9 Right (16..24), 5 Top (25..29)
PARTS["qfn29_4x4"] = {
    "pads": [
        *[(str(i + 1), -2.05, -1.6 + i * 0.4, 0.65, 0.22) for i in range(9)],
        *[(str(10 + i), -1.0 + i * 0.4, 2.05, 0.22, 0.65) for i in range(6)],
        *[(str(16 + i), 2.05, 1.6 - i * 0.4, 0.65, 0.22) for i in range(9)],
        *[(str(25 + i), 1.0 - i * 0.5, -2.05, 0.28, 0.65) for i in range(5)],
    ],
    "court": (5.4, 5.4), "height": 0.90,
}


for _name, _fp in PARTS.items():                  # courtyard ≥ pad extent + margin (the placer packs courtyards)
    if _name.startswith("pogo") or _name == "sodimm_200":  # sodimm_200 latch arms modeled explicitly in layout/cpsat
        continue
    m = 1.0 if _name in ("qfn32_4x4", "qfn32_5x5", "qfn16_35x4") else (
        0.70 if _name in ("vssop10", "tqfp32_5x5") else (IC_MARGIN if _name.startswith(("qfn", "tssop", "b2b")) else COURT_MARGIN))
    ex = max(abs(x) + w / 2 for _, x, _, w, _ in _fp["pads"]) + m
    ey = max(abs(y) + h / 2 for _, _, y, _, h in _fp["pads"]) + m
    _fp["court"] = (round(max(_fp["court"][0], 2 * ex), 2), round(max(_fp["court"][1], 2 * ey), 2))
