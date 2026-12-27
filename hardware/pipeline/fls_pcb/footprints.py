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
# TC6320TG-G 200 V DMOS pair (DS20005697A p.1: 1SN 2GN 3SP 4GP 5DN 6DN 7DP 8DP), SOIC-8E
# datasheet land (0.6 x 1.5 mm pads on 1.27 mm pitch, 5.4 mm row span — same as soic8).
# Pin-field reality: pins 2 (G_N ~ HV_NEG+10 V) and 3 (S_P = HV_POS) differ by ~170 V but sit
# 1.27 mm apart, and the package's own pin gaps are 0.67 mm — so a TRACK can never legally
# attach to pads 2/3 under the 1.25 mm cross-domain rule (any leaving copper starts ~0.97 mm
# from the neighbour pad). Solution WITHOUT router stubs: staggered "dog-bone" land-extension
# pads (same pin number, extra copper toe fanning outward in -X and away in Y from the
# cross-domain pair). Pad<->pad is covered by the hv_term component-termination rule and pad
# local clearance 0.2 mm; tracks then attach only at toe tips, which sit >= 1.25 mm from every
# cross-domain pad edge by construction:
#   toes: SN y[-2.7,-1.95] tip -2.3 | GN y[-1.7,-0.9] tip -1.3 | SP y[+0.9,+1.7] | GP y[+1.95,+2.7]
#   -> SN/GN and SP/GP tip pairs same domain (>=0.2 mm ok); GN vs SP toe gap 1.8 mm edge.
_soic8_pads = PARTS["soic8"]["pads"]            # x = +-2.7 centre, w 1.5 (span 1.95..3.45), h 0.6
_toe = lambda num, x0, x1, y0, y1: (num, (x0 + x1) / 2.0, (y0 + y1) / 2.0, abs(x1 - x0), abs(y1 - y0))
# Left-column escapes: END pins fan vertically (pin1 SN -> -y, pin4 GP -> +y) into pad-free
# space; INTERIOR pins get straight -X toes that overlap only their own pad's y-band
# (zero same-package shorts possible). Track attach lanes that satisfy the matrix:
#   G_N  -> toe2 bottom edge (y -0.935): >=1.25 from HVP toe3 top (0.935), >=0.2 from SN toe1.
#   HV_POS -> toe3 top edge (y +0.935): >=1.25 from HVN toe2 top (-0.335).
#   HV_NEG/G_P -> the vertical toes' outer ends (y -4.8 / +4.8), clear of everything.
PARTS["soic8_hv"] = {
    "pads": [
        *_soic8_pads,
        _toe("1", -3.3, -2.1, -4.4, -2.0),        # SN: vertical -y toe (HVN)
        _toe("2", -7.6, -3.0, -0.935, -0.335),    # GN: straight -X toe (HVN)
        _toe("2", -7.6, -6.9, -1.50, -0.335),     # GN: tip elbow down -> attach zone x~-7.25
        _toe("3", -5.9, -3.0, +0.335, +0.935),    # SP: short -X toe (HVP)
        _toe("3", -5.9, -5.2, +0.80, +1.60),      # SP: tip elbow up   -> attach zone x~-5.55
        _toe("4", -3.3, -2.1, +1.6, +4.4),        # GP: vertical +y toe (HVP)
        # right column drain toes (+X); pins 5-8 are all the MIMO_TX output node (same net)
        _toe("5", +3.0, +6.7, +1.60, +2.20),      # DN
        _toe("6", +3.0, +6.7, +0.30, +0.95),      # DN
        _toe("7", +3.0, +6.7, -0.95, -0.30),      # DP
        _toe("8", +3.0, +6.7, -2.20, -1.60),      # DP
    ],
    "court": (15.6, 9.6), "height": 1.7,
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
PARTS["sma_hv"] = _two(1.5, 1.6, 4.0, 6.0, 3.0)
PARTS["sma_hv"]["height"] = 2.2
# Sensirion SHTC3 DFN-4-EP 2x2 mm: pads 1=VDD,2=SCL,3=SDA,4=VSS, center pad=VSS
PARTS["dfn4_2x2"] = {
    "pads": [("1", -0.50, -0.75, 0.45, 0.8), ("2", -0.50, 0.75, 0.45, 0.8),
             ("3", 0.50, 0.75, 0.45, 0.8), ("4", 0.50, -0.75, 0.45, 0.8), ("EP", 0.0, 0.0, 0.9, 0.5)],
    "court": (3.2, 3.2), "height": 0.8,
}
PARTS["r1206"] = _two(1.0, 1.6, 3.0, 4.8, 2.4)
PARTS["r1206"]["height"] = 0.8
PARTS["c1206"] = _two(1.0, 1.6, 3.0, 4.8, 2.4)
PARTS["c1206"]["height"] = 1.1
PARTS["c1812"] = _two(1.2, 3.2, 4.2, 6.2, 4.2)
PARTS["c1812"]["height"] = 2.5
PARTS["c2220"] = _two(2.0, 5.0, 4.5, 6.6, 6.0)              # 2220 22uF/250V HV bank cap
PARTS["c2220"]["height"] = 2.8
PARTS["led0805"] = _two(1.0, 1.2, 2.1, 3.8, 2.0)
PARTS["led0805"]["height"] = 0.8
PARTS["ind_4x4"] = _two(1.4, 3.6, 3.2, 5.4, 4.6)
PARTS["ind_4x4"]["height"] = 1.8  # Taiyo Yuden NR4018T2R2M 4x4x1.8 mm low-profile shielded 2 MHz buck inductor
PARTS["ind_6x6_hv"] = _two(1.6, 4.8, 4.6, 7.0, 6.4)
PARTS["ind_6x6_hv"]["height"] = 4.5
PARTS["ind_12x12_hv"] = _two(3.5, 6.5, 9.0, 13.5, 13.5)      # Coilcraft MSS1278 12.5x12.5
PARTS["ind_12x12_hv"]["height"] = 8.0
PARTS["r1210"] = _two(1.2, 2.6, 3.2, 4.6, 3.4)              # 1210 0.5W bleeder
PARTS["r1210"]["height"] = 0.7
PARTS["r2512"] = _two(1.5, 3.4, 5.0, 7.0, 4.4)              # 2512 2W (HV current sense)
PARTS["r2512"]["height"] = 0.7
# TO-252/DPAK HV N-FET (SUD15N15): 1=G 2=D 3=S, tab pad 4=D; >=1.0 mm HV pad gaps
PARTS["dpak_hv"] = {
    "pads": [("1", -2.28, 3.8, 1.2, 2.2), ("2", 0.0, 3.8, 1.2, 2.2), ("3", 2.28, 3.8, 1.2, 2.2),
             ("4", 0.0, -2.2, 5.4, 6.2)],
    "court": (7.6, 11.0), "height": 2.4,
}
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
# Template-only feed/bus terminal pad for the tiled rx-slice cell (never on a real board)
PARTS["tap_pad"] = {"pads": [("1", 0, 0, 0.6, 0.6)], "court": (1.3, 1.3), "height": 0.2}
# outer columns sit 0.685 mm from the 55 mm board edge (1.73 mm acoustic pitch): 0.9 mm pad keeps 0.235 mm copper
# to edge (rule 0.2 mm = JLCPCB routed-edge minimum, to confirm); the 1.0 mm pin barrel still lands on it
PARTS["pogo_edge"] = {"pads": [("1", 0, 0, 0.9, 0.9)], "court": (1.2, 1.2), "height": 3.3}
# --- mimo-pvdf-array: bare-ENIG electrode strips (F.Cu + mask aperture, NO paste / no silkscreen)
# Strip pad + tented/plugged 0.30 mm via pad merged into ONE footprint (same pin number -> same net):
# avoids a separate VIA footprint's courtyard overlapping the strip.
PARTS["pvdf_el"] = {"pads": [("1", 0, 0, 1.05, 44.0), ("1", 0, 21.3, 0.65, 0.65, 0.30)],
                    "court": (1.25, 44.3), "height": 0.2, "bare_cu": True}
PARTS["gnd_rail"] = {"pads": [("1", 0, 0, 88.0, 1.4)], "court": (88.2, 1.6), "height": 0.2,
                     "bare_cu": True}
PARTS["gnd_rail_v"] = {"pads": [("1", 0, 0, 46.0, 1.2)], "court": (46.9, 1.4), "height": 0.2,
                       "bare_cu": True}
PARTS["via_s"] = {"pads": [("1", 0, 0, 0.65, 0.65)], "court": (1.1, 1.1), "height": 0.2, "drill": 0.30}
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
    # HV-carrying footprints get a 1.35 mm courtyard halo so every HV pad edge stays >= ~1.3 mm
    # from any foreign pad (pad<->pad is the hv_term termination exemption at 0.2 mm).
    m = 0.08 if _name in ("pvdf_el", "gnd_rail", "gnd_rail_v") else (
        1.35 if _name in ("c2220", "r1210", "r2512", "r1206", "c1206", "sma_hv", "dpak_hv",
                          "ind_12x12_hv", "shld_pad", "jst_xh_2", "jst_xh_4") else (
        1.0 if _name in ("qfn32_4x4", "qfn32_5x5", "qfn16_35x4") else (
        0.70 if _name in ("vssop10", "tqfp32_5x5") else (IC_MARGIN if _name.startswith(("qfn", "tssop", "b2b")) else COURT_MARGIN))))
    ex = max(abs(pd[1]) + pd[3] / 2 for pd in _fp["pads"]) + m
    ey = max(abs(pd[2]) + pd[4] / 2 for pd in _fp["pads"]) + m
    _fp["court"] = (round(max(_fp["court"][0], 2 * ex), 2), round(max(_fp["court"][1], 2 * ey), 2))
