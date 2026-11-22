#!/usr/bin/env python3
"""Concept drawing of the stake head (128-ch housing, module #1 in detail) as SVG.

Housing, plate, slot, module and Z-stack dimensions come from mechanical/fls_mech/params.py (the CAD, ADR-0028), the
rest from docs/architecture.md and ADR-0014/0016/0021. Colours say who makes each part (mechanical/fls_mech/makers.py).
Views are to scale within themselves (scale noted per view), not between views.

    python3 tools/drawings/stake_head.py            # -> build/drawings/stake-head.svg
"""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "mechanical"))
from fls_mech.makers import MAKERS  # noqa: E402
from fls_mech.params import for_channels  # noqa: E402,F401  (re-exported for the other drawings)

OUT = ROOT / "build" / "drawings" / "v2-1row-120deg" / "stake-head.svg"
P = for_channels(128)
V, J, B_, O = (MAKERS[k][0] for k in ("vendor", "jlcpcb", "bought", "owner"))

C = {   # part fills are shades of the maker colour: vendor purple, JLCPCB green, bought orange, owner red
    "water": "#d6ecf7", "housing": "#b5dcc4", "housing_edge": "#2e6b47", "window": "#e3d3ef", "matching": "#b892d4",
    "pzt": "#5a2a7d", "filler": "#efe6f5", "pcb": J, "pcb_light": "#9fd3b4", "backing": "#6d6a66",
    "dry": "#ffffff", "ic": "#222222", "ic_light": "#8a8a8a", "hv": "#c0392b", "sig": "#1f5fbf", "clk": "#8e44ad",
    "oring": "#a85c00", "cable": "#8a4b00", "ecp5": "#1f6e45", "text": "#1a1a1a", "muted": "#7a7a7a",
    "future": "#e9ecef", "tx": V, "pin": B_, "bought": B_, "bought_light": "#f6c88d", "bead": O, "vendor": V,
}

parts: list = []


def rect(x, y, w, h, fill="none", stroke="#000", sw=1.0, rx=0.0, dash=None, opacity=1.0):
    d = f' stroke-dasharray="{dash}"' if dash else ""
    parts.append(f'<rect x="{x:.2f}" y="{y:.2f}" width="{w:.2f}" height="{h:.2f}" rx="{rx:.2f}" fill="{fill}" '
                 f'stroke="{stroke}" stroke-width="{sw}" fill-opacity="{opacity}"{d}/>')


def line(x1, y1, x2, y2, stroke="#000", sw=1.0, dash=None, arrow=False):
    d = f' stroke-dasharray="{dash}"' if dash else ""
    m = ' marker-end="url(#arr)"' if arrow else ""
    parts.append(f'<line x1="{x1:.2f}" y1="{y1:.2f}" x2="{x2:.2f}" y2="{y2:.2f}" stroke="{stroke}" '
                 f'stroke-width="{sw}"{d}{m}/>')


def circle(cx, cy, r, fill="none", stroke="#000", sw=1.0):
    parts.append(f'<circle cx="{cx:.2f}" cy="{cy:.2f}" r="{r:.2f}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}"/>')


def path(d, fill="none", stroke="#000", sw=1.0, dash=None):
    dd = f' stroke-dasharray="{dash}"' if dash else ""
    parts.append(f'<path d="{d}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}"{dd}/>')


def text(x, y, s, size=13, anchor="start", weight="normal", fill=None, italic=False):
    st = ' font-style="italic"' if italic else ""
    s = s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    parts.append(f'<text x="{x:.2f}" y="{y:.2f}" font-size="{size}" text-anchor="{anchor}" font-weight="{weight}" '
                 f'fill="{fill or C["text"]}"{st}>{s}</text>')


def dim_h(x1, x2, y, label, size=11):
    line(x1, y, x2, y, sw=0.8)
    line(x1, y - 5, x1, y + 5, sw=0.8)
    line(x2, y - 5, x2, y + 5, sw=0.8)
    text((x1 + x2) / 2, y - 4, label, size, "middle")


def dim_v(x, y1, y2, label, size=11):
    line(x, y1, x, y2, sw=0.8)
    line(x - 5, y1, x + 5, y1, sw=0.8)
    line(x - 5, y2, x + 5, y2, sw=0.8)
    parts.append(f'<text x="{x - 6:.2f}" y="{(y1 + y2) / 2:.2f}" font-size="{size}" text-anchor="middle" '
                 f'transform="rotate(-90 {x - 6:.2f} {(y1 + y2) / 2:.2f})">{label}</text>')


def leader(x1, y1, x2, y2, label, size=12, anchor="start", color=None):
    line(x1, y1, x2, y2, stroke=color or C["muted"], sw=0.8)
    circle(x1, y1, 2, fill=color or C["muted"], stroke=color or C["muted"])
    text(x2 + (4 if anchor == "start" else -4), y2 + 4, label, size, anchor, fill=color)


def title(x, y, s, sub=None):
    text(x, y, s, 18, weight="bold")
    if sub:
        text(x, y + 18, sub, 12, fill=C["muted"], italic=True)


# --------------------------------------------------------------------------------------------- geometry (mm)
_ox0, _oy0, _ox1, _oy1, _ = P.outer
L, H, D = _ox1 - _ox0, _oy1 - _oy0, P.z_lid_flange + P.flange_t   # housing length, height, depth (face → lid)
SEG, NSEG, PITCH = P.slot_pitch, P.n_modules, P.pitch             # 55.36 mm slots = 32 × 1.73 (ADR-0028)
ARR = SEG * NSEG                     # 221.44 mm active array
BORDER = P.border                    # solid plate border: lip stop, edge O-ring on its ground edge
X0 = -_ox0 + BORDER                  # active array start inside housing
ROW_H, ROWS, KERF = P.row_pitch, P.rows, 0.25
AY0 = _oy1 - (BORDER + ROWS * ROW_H)  # first element row (from housing top)
TX_W, TX_H, TX_SEC = 1.5, ROWS * ROW_H, ROWS     # TX strip at the array end: 1 fixed 50 mm section (ADR-0033)
TX_X = X0 + ARR + BORDER + P.tx_web + (P.tx_w - TX_W) / 2   # TX element x inside housing
DETAIL = 1                           # slot index (0-based) drawn in detail = module #1 (inner-left slot)
# finished vendor plate (ADR-0026), then spring pins, then the module (ADR-0023/0028)
FACE, MATCH, PZT_T = P.pu_t, P.match_t, P.pzt_t
Z_FACE, Z_MATCH, Z_PZT = 0.0, FACE, FACE + MATCH
Z_PADS = P.plate_t                   # 6.8 mm: gold back pads
PIN_L = P.pin_len                    # installed pin length (stroke set by the shimmed posts)
Z_MOD, MOD_T = P.z_mod, P.mod_t      # module board
Z_CAR, CAR_T = P.z_car, P.car_t
Z_LID = P.z_lid_spigot
Z_BULK = Z_PADS                      # everything behind the plate is the dry compartment


def view_front(ox, oy, s):
    title(ox, oy - 175, "A  External view from the water (looking at the window), 128 ch",
          f"scale {s:g} px/mm · mirrored (seen from the water): TX end on the left · module #1 (slot 2) in detail")
    # bottom riverbed pole (Ø7 mm w/ M8 female top) + bottom clamp, opposite top J8 foil
    sx = ox + (L / 2) * s
    rect(sx - 18 * s / 2, oy + H * s, 18 * s, 12 * s, fill="#a3a9af", stroke=C["housing_edge"], rx=3)
    rect(sx - 7 * s / 2, oy + (H + 12) * s, 7 * s, 26 * s, fill="#b0b5ba", stroke=C["housing_edge"])
    leader(sx + 9 * s, oy + (H + 6) * s, sx + 40 * s, oy - 14 * s, "bottom clamp: 360° swivel + ±30° fine tilt (M8 top / hugs Ø7 mm pole)")
    leader(sx, oy + 1.5 * s, sx + 40 * s, oy - 34 * s, "top (+Y) water-surface side: 20 × 40 mm J8 submersion foil inside")
    # housing
    rect(ox, oy, L * s, H * s, fill=C["housing"], stroke=C["housing_edge"], sw=1.5, rx=10 * s)
    xm = L - X0 - ARR                     # seen from the water the array axis is mirrored: +X (TX end) is on the LEFT
    rect(ox + (xm - 4) * s, oy + 4 * s, (ARR + 8) * s, (H - 8) * s, fill=C["window"], stroke="#4a9bb0", rx=4 * s)
    # TX strip: 3 sections at the array end, own pocket behind a 4 mm web (RFQ §7)
    tx = ox + (L - TX_X - TX_W) * s
    for k in range(TX_SEC):
        rect(tx, oy + (AY0 + k * ROW_H + KERF / 2) * s, TX_W * s, (ROW_H - KERF) * s, fill=C["tx"], stroke=C["hv"], sw=0.6)
    leader(tx, oy + (AY0 + ROW_H / 2) * s, tx + 6 * s, oy + H * s + 16, f"TX strip 1.5 × {TX_H:.0f} mm ({TX_SEC} section) at the array end", 11,
           "start", color=C["tx"])
    # segments
    for k in range(NSEG):
        x = ox + (L - X0 - (k + 1) * SEG) * s
        y = oy + AY0 * s
        if k == DETAIL:
            for c in range(32):
                for r in range(ROWS):
                    rect(x + (c * PITCH + (PITCH - P.element_w) / 2) * s, y + (r * ROW_H + KERF / 2) * s, P.element_w * s,
                         (ROW_H - KERF) * s, fill=C["pzt"], stroke="none")
            rect(x, y, SEG * s, ROWS * ROW_H * s, stroke=C["pcb"], sw=1.6)
            text(x + SEG * s / 2, y + ROWS * ROW_H * s + 14, f"slot 2 · module #1 · 32 × {ROWS} elements", 12, "middle",
                 weight="bold", fill=C["pcb"])
        else:
            rect(x, y, SEG * s, ROWS * ROW_H * s, fill="#7d828b", stroke=C["housing_edge"], dash="4 3", opacity=0.45)
            text(x + SEG * s / 2, y + ROWS * ROW_H * s / 2 + 4, f"slot {k + 1}", 12, "middle", fill="#ffffff")
            text(x + SEG * s / 2, y + ROWS * ROW_H * s + 14, "module #2–4 (later)", 11, "middle", fill=C["muted"])
    rect(ox + (xm - 4) * s, oy + 4 * s, (ARR + 8) * s, (H - 8) * s, fill=C["window"], stroke="#4a9bb0", rx=4 * s,
         opacity=0.35)
    text(ox + 6 * s, oy + H * s - 4 * s, "elements shown through the face: behind 1 mm soft PU + the diced matching layer; "
         "they never touch the water (see C)", 10, fill="#1f6b80")
    dim_h(ox, ox + L * s, oy + H * s + 34, f"{L:.0f} mm housing")
    dim_h(ox + xm * s, ox + (xm + ARR) * s, oy + H * s + 54, f"{ARR:.1f} mm array = 4 × {SEG:.2f} mm slots (128 columns, {PITCH:.2f} mm pitch)")
    dim_v(ox - 14, oy, oy + H * s, f"{H:.0f} mm")
    text(ox + L * s - 6, oy + 14, "PU acoustic window (flush)", 11, "end", fill="#1f6b80")


def view_top(ox, oy, s):
    title(ox, oy - 120, "B  External view from above (plan)",
          f"scale {s:g} px/mm · window at the bottom faces across the river · long axis along the current")
    w, d = L * s, D * s
    path(f"M {ox + 12 * s} {oy + d} L {ox + w - 12 * s} {oy + d} Q {ox + w} {oy + d} {ox + w} {oy + d - 14 * s} "
         f"L {ox + w - 10 * s} {oy + 10 * s} Q {ox + w - 20 * s} {oy} {ox + w - 40 * s} {oy} L {ox + 40 * s} {oy} "
         f"Q {ox + 20 * s} {oy} {ox + 10 * s} {oy + 10 * s} L {ox} {oy + d - 14 * s} Q {ox} {oy + d} {ox + 12 * s} {oy + d} Z",
         fill=C["housing"], stroke=C["housing_edge"], sw=1.5)
    rect(ox + (X0 - 4) * s, oy + d - 3 * s, (ARR + 8) * s, 3 * s, fill=C["window"], stroke="#4a9bb0")
    line(ox + 8 * s, oy + (D - Z_BULK) * s, ox + w - 8 * s, oy + (D - Z_BULK) * s, stroke=C["muted"], dash="5 4")
    line(ox + 14 * s, oy + (D - Z_LID) * s, ox + w - 14 * s, oy + (D - Z_LID) * s, stroke=C["muted"], dash="2 3")
    text(ox + 60 * s, oy + (D - 4) * s, "finished array plate (≈ 7 mm)", 11, "middle", fill=C["muted"])
    text(ox + 60 * s, oy + (D - 33) * s, "dry electronics compartment", 11, "middle", fill=C["muted"])
    text(ox + w - 30 * s, oy + (D - 55.5) * s + 4, "rear lid", 10, "middle", fill=C["muted"])
    cx = ox + w / 2
    circle(cx, oy - 6 * s, 7 * s / 2, fill="#b0b5ba", stroke=C["housing_edge"])
    text(cx + 6 * s, oy - 6 * s + 4, "Ø7 mm pole (bottom M8 / rear hugger)", 11)
    rect(cx - 30 * s, oy - 16 * s, 8 * s, 16 * s, fill=C["cable"], stroke=C["cable"])
    leader(cx - 22 * s, oy - 10 * s, cx + 10 * s, oy - 22 * s, "potted Cat6 + strain relief (no connector in water)")
    path(f"M {cx} {oy + d} L {cx - 120} {oy + d + 120} A 170 170 0 0 0 {cx + 120} {oy + d + 120} Z",
         fill="#7fb3e0", stroke=C["sig"], sw=0.8)
    text(cx, oy + d + 100, "120° fan (horizontal river-pole mode)", 12, "middle", fill="#0b3d75", weight="bold")
    text(cx, oy + d + 116, "20–40 m across the river (2.8° thin slab)", 11, "middle", fill="#0b3d75")
    line(ox, oy + d + 170, ox + w, oy + d + 170, stroke=C["sig"], sw=1.5, arrow=True)
    text(ox + w / 2, oy + d + 188, "river current → (looking across: drag ≈ 4 N at 1.5 m/s; ≈ 20 N broadside)", 11,
         "middle", fill=C["sig"])
    dim_v(ox - 14, oy, oy + d, f"{D:.0f} mm")


def view_section(ox, oy, s):
    title(ox, oy - 210, "C  Cross-section through module #1 (perpendicular to the array)",
          f"scale {s:g} px/mm · water on the left · finished vendor plate + spring pins (ADR-0023/0026) · 3D-printed FDM ASA shell, 5 m (ADR-0029/0035)")
    X = lambda z: ox + z * s  # noqa: E731
    Y = lambda y: oy + y * s  # noqa: E731
    rect(ox - 60, oy - 20, 60, H * s + 40, fill=C["water"], stroke="none")
    text(ox - 30, oy + H * s / 2, "water", 13, "middle", fill="#2a6f97")
    rect(X(0), Y(0), D * s, H * s, fill=C["housing"], stroke=C["housing_edge"], sw=1.5, rx=6)
    rect(X(Z_PADS), Y(3), (D - P.flange_t - Z_PADS) * s, (H - 6) * s, fill=C["dry"], stroke="none")
    rect(X(D - P.flange_t), Y(0), P.flange_t * s, H * s, fill=C["housing"], stroke=C["housing_edge"])     # lid plate
    ring_t = P.spigot[3] - P.ring_inner[3] + P.bore_clr
    for yy in (P.housing_wall, H - P.housing_wall - ring_t):                                                                   # lid spigot ring
        rect(X(Z_LID), Y(yy), (D - P.flange_t - Z_LID) * s, ring_t * s, fill=C["housing"], stroke=C["housing_edge"])
    py0, py1 = AY0 - BORDER, AY0 + ROWS * ROW_H + BORDER          # plate incl. border
    rect(X(0), Y(py0), (Z_PADS) * s, (py1 - py0) * s, fill=C["filler"], stroke="#000", sw=0.6)
    rect(X(Z_FACE), Y(py0), FACE * s, (py1 - py0) * s, fill=C["window"], stroke="#4a9bb0", sw=0.6)
    for r in range(ROWS):
        y0 = AY0 + r * ROW_H + KERF / 2
        rect(X(Z_MATCH), Y(y0), MATCH * s, (ROW_H - KERF) * s, fill=C["matching"], stroke="none")
        rect(X(Z_PZT), Y(y0), PZT_T * s, (ROW_H - KERF) * s, fill=C["pzt"], stroke="#000", sw=0.4)
        rect(X(Z_PADS), Y(y0 + 3), 0.3 * s, (ROW_H - 6) * s, fill="#d4af37", stroke="none")
    rect(X(Z_PZT - 0.1), Y(py0), 0.1 * s, (py1 - py0) * s, fill="#c0c0c0", stroke="none")      # front electrode
    rect(X(Z_PADS), Y(py0 + 0.5), 0.3 * s, 3 * s, fill="#c0c0c0", stroke="none")               # ground tab
    # shell lip (stop, water side) and the radial edge O-ring at the front of the plate edge (ADR-0030)
    for y0 in (py0 - 1.5, py1 - 1.5):
        rect(X(0) - 1, Y(y0), 2.0 * s, 3.0 * s, fill=C["housing"], stroke=C["housing_edge"], sw=0.6)
    for yc in (py0 - P.eseal_l / 2, py1 + P.eseal_l / 2):
        circle(X(P.eseal_z0 + P.eseal_groove_w / 2), Y(yc), P.eseal_cs / 2 * s, fill=C["oring"], stroke="none")
    # support ribs (laser-cut SUS304) + RTV bond line at the border lines and row kerfs (ADR-0030)
    for yr in P.rib_lines():
        y = AY0 - BORDER + yr
        rect(X(Z_PADS), Y(y - P.rib_w / 2), P.rib_bond * s, P.rib_w * s, fill=C["pin"], stroke="none")
        rect(X(Z_PADS + P.rib_bond), Y(y - P.rib_w / 2), P.rib_h * s, P.rib_w * s, fill=C["housing_edge"], stroke="none")
    # module + parts, frame posts
    rect(X(Z_MOD), Y(py0 - P.mod_ear), MOD_T * s, (py1 - py0 + 2 * P.mod_ear) * s, fill=C["pcb"], stroke="#1d5e3a", sw=0.6)
    for y in (26, 36, 46, 56, 66, 74):
        rect(X(Z_MOD + MOD_T), Y(y), 1.6 * s, 6 * s, fill=C["ic"], stroke="none")
    for yc in (py0 - P.post_y, py1 + P.post_y):
        rect(X(Z_PADS), Y(yc - P.boss_d / 2), (Z_MOD - Z_PADS) * s, P.boss_d * s, fill=C["housing"], stroke=C["housing_edge"], sw=0.6)
        rect(X(Z_MOD - P.shim_nom), Y(yc - 2.5), P.shim_nom * s, 5 * s, fill=C["bought"], stroke="none")
    rect(X(Z_MOD + MOD_T), Y(AY0 + 20), (Z_CAR - Z_MOD - MOD_T) * s, 10 * s, fill=C["bought_light"], stroke=C["cable"], sw=0.6)
    rect(X(Z_CAR), Y(5), CAR_T * s, (H - 10) * s, fill=C["ecp5"], stroke="#0e2f45", sw=0.6)
    rect(X(Z_CAR + CAR_T), Y(36), 5.5 * s, 36 * s, fill=C["bought"], stroke="#000", sw=0.6)
    rect(X(Z_CAR + CAR_T), Y(5), 7 * s, 15 * s, fill="none", stroke=C["hv"], sw=1.4, dash="3 2")
    rect(X(Z_CAR + CAR_T + 0.8), Y(7), 5 * s, 6 * s, fill="#c0392b", stroke="none")
    rect(X(Z_CAR - 1.2), Y(24), 1.2 * s, 3 * s, fill=C["clk"], stroke="none")
    rect(X(Z_CAR - 1.2), Y(77), 1.2 * s, 3 * s, fill=C["ic"], stroke="none")
    rect(X(Z_CAR + CAR_T), Y(74), 4 * s, 6 * s, fill="#7f8c8d", stroke="#000", sw=0.6)
    circle(X(Z_LID), Y(4.5), 3.0, fill=C["oring"])
    circle(X(Z_LID), Y(H - 4.5), 3.0, fill=C["oring"])
    rect(X(D), Y(68), 22 * s, 5 * s, fill=C["cable"], stroke=C["cable"])
    rect(X(D - 2), Y(65.5), 6 * s, 10 * s, fill=C["bought"], stroke="#000", sw=0.6)
    rect(X(28), Y(H), 14 * s, 8 * s, fill=C["bought_light"], stroke=C["cable"], rx=3)
    rect(X(31.5), Y(H + 8), 7 * s, 14 * s, fill=C["bought_light"], stroke=C["cable"])
    items = [
        (X(0.5), Y(50), -26, 0, "soft PU water face ≈ 1 mm (part of the vendor plate)"),
        (X(1.8), Y(70), 0, 0, "λ/4 matching layer ≈ 1.5 mm, diced with the PZT (≥ 85 %, 0.2 mm web)"),
        (X(4.6), Y(AY0 + ROW_H / 2), 0, 0, f"PZT elements {P.element_w:.2f} × {ROW_H - KERF:.2f} × {PZT_T:.1f} mm, {ROWS} row; soft PU kerfs"),
        (X(2.45), Y(py0 + 1.5), 0, -24, "continuous front ground electrode + wrap-around tab to the back"),
        (X(Z_PADS + 0.15), Y(AY0 + ROW_H / 2), 0, 0, f"{32 * ROWS} gold back pads (Ni/Au) for the spring pins"),
        (X(4.6), Y(py0 - 3), 0, -12, "TX strip: same stack, own pocket at the array end (view A); HV to the TX corner"),
        (X(0.3), Y(py1), -26, 10, "3D-printed FDM ASA shell lip: front stop on the SUS304 bezel (no glue)"),
        (X(4), Y(py1 + 0.7), 0, 22, "radial O-ring 2.5 mm in external SUS304 bezel groove = front seal (ADR-0035)"),
        (X(8.8), Y(AY0 + ROW_H / 2), 0, 0, f"gold spring pins: {32 * ROWS} signals + 4 ground (tabs), stroke {P.pin_stroke_nom} mm"),
        (X(Z_MOD + 0.8), Y(62), 0, 0, "32-ch module: LNA, mixers, 8 × ADC; its plane supports the plate via the pins"),
        (X(Z_PADS + 2), Y(py1 + P.post_y), 0, 0, "frame posts + DIN 988 shims set the stroke; module ears screwed on"),
        (X(Z_MOD + 7), Y(AY0 + 25), 0, 0, "board stacker module → ECP5 carrier"),
        (X(Z_PADS + 1.5), Y(AY0), 0, 0, "SUS304 ribs + RTV bond line at border lines: carry 5 m, isolate"),
        (X(Z_CAR + 0.8), Y(64), 0, 0, "ECP5 carrier (spans all 4 slots): clock/LO star + 32–64 MB HyperRAM"),
        (X(Z_CAR + 4.3), Y(54), 0, 0, "Colorlight i9 (ECP5-45F, 72 DSPs): CHIRP + Fresnel-FFT + CF + Doppler"),
        (X(Z_CAR + 5.5), Y(10), 0, 0, "TX corner: boost + 3-level pulser (ADR-0024), shielded"),
        (X(Z_CAR - 0.6), Y(25.5), -22, 0, "16.384 MHz TCXO → sync ÷2 CLKIN 8.192 MHz, SCLK, LO 2.048 MHz, TX 512 kHz"),
        (X(Z_CAR - 0.6), Y(78.5), -22, 0, "IMU + magnetometer (level ±0.1°, heading)"),
        (X(Z_CAR + 6), Y(77), 0, 0, "Ethernet magnetics + passive-PoE splitter"),
        (X(Z_LID + 2.5), Y(40), 0, 0, f"rear lid, radial O-ring {P.oring_cs:g} mm (service access; front edge O-rings {P.eseal_cs:g} mm)"),
        (X(D + 1), Y(70.5), 0, -24, "Cat6 through single rear-lid WetLink M10 penetrator (ADR-0024)"),
        (X(35), Y(H + 4), 34, 0, "bottom (-Y) clamp → M8 pole top or hugs Ø7 mm pole (opposite +Y J8 foil)"),
    ]
    lx, ly = X(D + 40), oy - 20
    for i, (x1, y1, dx, dy, lab) in enumerate(items, 1):
        cx, cy = x1 + dx, y1 + dy
        if dx or dy:
            line(x1, y1, cx, cy, stroke="#222", sw=0.8)
        circle(cx, cy, 9, fill="#ffffff", stroke="#222", sw=1.2)
        text(cx, cy + 4, str(i), 10, "middle", weight="bold")
        circle(lx + 9, ly + i * 25 - 4, 9, fill="#ffffff", stroke="#222", sw=1.2)
        text(lx + 9, ly + i * 25, str(i), 10, "middle", weight="bold")
        text(lx + 26, ly + i * 25, lab, 12)
    dim_v(X(-6) - 60, Y(0), Y(H), f"{H:.0f} mm")
    dim_h(X(0), X(D), Y(H) + 26, f"{D:.0f} mm (face → rear lid)")
    dim_h(X(0), X(Z_PADS), Y(H) + 46, "vendor plate ≈ 6.8 mm")


def view_long(ox, oy, s):
    title(ox, oy - 92, "D  Longitudinal section from above (cut at mid-height): all 4 slots",
          f"scale {s:g} px/mm · slot 2 = module #1 in detail; slots 1, 3, 4 empty until upgraded")
    X = lambda x: ox + x * s  # noqa: E731
    Z = lambda z: oy + (D - z) * s  # noqa: E731
    rect(X(0), Z(D), L * s, D * s, fill=C["housing"], stroke=C["housing_edge"], sw=1.5, rx=8)
    rect(X(4), Z(Z_LID), (L - 8) * s, (Z_LID - Z_PADS) * s, fill=C["dry"], stroke="none")
    for k in range(NSEG):
        x = X0 + k * SEG
        detail = k == DETAIL
        rect(X(x), Z(Z_PADS), SEG * s, Z_PADS * s, fill=C["filler"], stroke=C["vendor"],
             sw=0.5, dash=None if detail else "3 2")
        if detail:
            rect(X(x), Z(FACE), SEG * s, FACE * s, fill=C["window"], stroke="none")
            for c in range(32):
                rect(X(x + c * PITCH + 0.12), Z(Z_PZT), 1.5 * s, MATCH * s, fill=C["matching"], stroke="none")
                rect(X(x + c * PITCH + 0.12), Z(Z_PADS), 1.5 * s, PZT_T * s, fill=C["pzt"], stroke="none")
                line(X(x + c * PITCH + 0.87), Z(Z_PADS), X(x + c * PITCH + 0.87), Z(Z_MOD), stroke=C["pin"], sw=1)
            rect(X(x + 1), Z(Z_MOD + MOD_T), (SEG - 2) * s, MOD_T * s, fill=C["pcb"], stroke="#1d5e3a", sw=0.6)
            for dx in (-P.post_dx, P.post_dx):
                rect(X(x + SEG / 2 + dx - P.stiff_w / 2), Z(P.z_bar_top), P.stiff_w * s, (P.z_bar_top - P.z_bar0) * s,
                     fill=C["housing_edge"], stroke="none")
            za = P.z_adc + P.adc_t                               # per-module ADC board (ADR-0032)
            rect(X(x + 1), Z(za), (SEG - 2) * s, P.adc_t * s, fill=C["pcb"], stroke="#1d5e3a", sw=0.6)
            rect(X(x + SEG / 2 - P.b2b_w / 2), Z(P.z_adc), P.b2b_w * s, (P.z_adc - Z_MOD - MOD_T) * s, fill="#d9b44a",
                 stroke="#7a5d10", sw=0.5)                         # front ↔ ADC B2B
            for j in range(8):
                rect(X(x + 3 + j * 6.4), Z(za + 1.0), 4.5 * s, 1.0 * s, fill=C["ic"], stroke="none")
            rect(X(x + SEG / 2 - 10), Z(Z_CAR), 20 * s, (Z_CAR - za) * s, fill="#d9b44a",
                 stroke="#7a5d10", sw=0.5)
            text(X(x + SEG / 2), Z(20), "module #1 (32 ch)", 11, "middle", weight="bold", fill=C["pcb"])
        else:
            rect(X(x + 1), Z(Z_MOD + MOD_T), (SEG - 2) * s, MOD_T * s, fill=C["future"], stroke=C["muted"], dash="3 2")
            text(X(x + SEG / 2), Z(20), f"slot {k + 1}: later", 10, "middle", fill=C["muted"])
    rect(X(TX_X), Z(Z_PADS), TX_W * s, PZT_T * s, fill=C["tx"], stroke="none")
    for dx in (-3.5, 3.5):                                     # TX side ribs + board (ADR-0029/0030), cut at mid-height
        xr = P.tx_x0 + P.tx_w / 2 + dx - 1.0 - P.outer[0]           # CAD x → housing x
        rect(X(xr), Z(Z_MOD), 2.0 * s, (Z_MOD - Z_PADS) * s, fill=C["housing_edge"], stroke="none")
    rect(X(TX_X + TX_W / 2 - P.tx_pcb_in), Z(Z_MOD + MOD_T), P.tx_pcb_w * s, MOD_T * s, fill=C["pcb"], stroke="none")
    tz = P.z_tx_bar0 + P.stiff_layers * P.stiff_t
    rect(X(TX_X + TX_W / 2 - P.tx_bar_w / 2), Z(tz), P.tx_bar_w * s, (tz - P.z_tx_bar0) * s,
         fill=C["housing_edge"], stroke="none")                 # TX back bar, SUS304 (as on the modules)
    text(X(TX_X) - 4, Z(Z_PADS) + 22, "TX", 10, "end", fill=C["tx"], weight="bold")
    rect(X(X0), Z(Z_CAR + CAR_T), ARR * s, CAR_T * s, fill=C["ecp5"], stroke="none")
    rect(X(L / 2 - 34), Z(Z_CAR + CAR_T + 5.5), 68 * s, 5.5 * s, fill=C["bought"], stroke="#000", sw=0.6)
    text(X(L / 2), Z(Z_CAR + CAR_T + 5.5) - 4, "Colorlight i9", 11, "middle")
    rect(X(L / 2 - 56), Z(Z_CAR + CAR_T + 7), 16 * s, 7 * s, fill="none", stroke=C["hv"], sw=1.2, dash="3 2")
    text(X(L / 2 - 48), Z(Z_CAR + CAR_T + 7) - 4, "TX corner", 10, "middle", fill=C["hv"])
    rect(X(L / 2 - 30), Z(D) - 16 * s, 8 * s, 16 * s, fill=C["cable"], stroke=C["cable"])
    text(X(L / 2 - 22) + 6, Z(D) - 8 * s, "Cat6 (WetLink)", 10)
    line(X(14), Z(Z_LID), X(L - 14), Z(Z_LID), stroke=C["muted"], dash="2 3")
    text(X(L - 6), Z(Z_LID) - 4, "rear lid", 10, "end", fill=C["muted"])
    text(X(L - 6), Z(1.0) + 12, "soft PU face (water side)", 10, "end", fill="#1f6b80")
    for k in range(NSEG):
        dim_h(X(X0 + k * SEG), X(X0 + (k + 1) * SEG), Z(0) + 20, f"slot {k + 1}: {SEG:.2f} mm", 10)


def view_segment(ox, oy, s):
    title(ox, oy - 52, "E  32-ch PROTOTYPE plate seen from the BACK: electrodes + gold contact spots",
          f"scale {s:g} px/mm · 32 × {ROWS} elements · grey = electrode, gold = {P.spot_w:.2f} × {P.spot_h:.1f} mm pin spot · ≥ 5 mm border")
    bw, bh = SEG + 2 * BORDER, ROWS * ROW_H + 2 * BORDER
    rect(ox, oy, bw * s, bh * s, fill=C["filler"], stroke="#000", sw=1)
    for c in range(32):
        for r in range(ROWS):
            x = ox + (BORDER + c * PITCH + (PITCH - P.element_w) / 2) * s
            y = oy + (BORDER + r * ROW_H + KERF / 2) * s
            rect(x, y, P.element_w * s, (ROW_H - KERF) * s, fill=C["pzt"], stroke="none")
            rect(x + P.electrode_inset * s, y + 0.1 * s, (P.element_w - 2 * P.electrode_inset) * s,
                 (ROW_H - KERF - 0.2) * s, fill="#bfc3c7", stroke="none")
            rect(x + (P.element_w - P.spot_w) / 2 * s, y + (ROW_H / 2 - P.spot_h / 2) * s, P.spot_w * s, P.spot_h * s,
                 fill="#d4af37", stroke=C["vendor"], sw=0.3)
    rect(ox + 1 * s, oy + 0.6 * s, 3 * s, 2 * s, fill="#c0c0c0", stroke="#555", sw=0.6)
    leader(ox + 2.5 * s, oy + 1.6 * s, ox + bw * s + 20, oy + 8, "ground tab (front electrode wrapped to the back)", 11)
    leader(ox + 10 * s, oy + 14 * s, ox + bw * s + 20, oy + 40, f"element electrode (Ni/Ag) + gold spot {P.spot_w:.2f} × {P.spot_h:.1f} mm", 11)
    leader(ox + 2 * s, oy + 30 * s, ox + bw * s + 20, oy + 72, "≥ 5 mm border: lip stop; edge O-ring on the ground edge (ADR-0030)", 11)
    dim_h(ox + BORDER * s, ox + (BORDER + SEG) * s, oy + bh * s + 30, f"{SEG:.2f} mm = 32 × {PITCH:.2f} mm")
    text(ox, oy + bh * s + 52, f"128 ch (ADR-0027): one-piece front; inner sections have NO left/right border, "
         f"kerf pitch continues {PITCH:.2f} mm across the joint.", 11, fill=C["hv"])
    dim_v(ox - 22, oy + BORDER * s, oy + (BORDER + ROWS * ROW_H) * s, f"{ROWS * ROW_H:.0f} mm = {ROWS} row × {ROW_H:.0f} mm")
    tx = ox + bw * s + 20
    for i, t in enumerate([f"Pitch {PITCH:.2f} mm, element {P.element_w:.2f} mm, kerf ≈ {PITCH - P.element_w:.2f} mm (soft PU filled).",
                           "Kerfs cut from the back through the PZT and ≥ 85 % of the matching layer:",
                           "a ≤ 0.2 mm web keeps the front ground electrode and the PU face continuous.",
                           f"Elevation: {ROWS} fixed {ROW_H:.0f} mm tall row → ~2.8° thin river slab (ADR-0033).",
                           "128 ch: one-piece front, 4 plates on one matching sheet, all kerfs diced in one pass (ADR-0027)."]):
        text(tx, oy + 110 + i * 18, t, 11)


def view_chain(ox, oy):
    title(ox, oy - 30, "Per-channel signal chain (× 32 per module, 2×4 split) and CHIRP transmit path")
    bx = [("element column", f"{ROWS} row, gold pad + pin", "#5f646d"), ("AC + clamp", "10 nF C0G + BAV99", C["ic_light"]),
          ("Stage 1 LNA", "OPA2836 (+20 dB)", C["sig"]), ("Stage 2 MFB", "OPA2836 LPF + 68 Ω", C["sig"]),
          ("Tayloe I/Q mixer", "½ SN74CBT3253 + 4 C0G", C["clk"]), ("ADC inputs", "diff AA RC (0.25 mm)", C["ecp5"]),
          ("ADS131M08", "32 kSPS, PGA=1 (92 dB)", C["ecp5"]), ("ECP5", "bistatic FFT + Hann", C["ecp5"])]
    w, h, g = 150, 54, 24
    for i, (a, b, col) in enumerate(bx):
        x = ox + i * (w + g)
        rect(x, oy, w, h, fill="#ffffff", stroke=col, sw=1.6, rx=6)
        text(x + w / 2, oy + 22, a, 13, "middle", weight="bold", fill=col)
        text(x + w / 2, oy + 40, b, 11, "middle")
        if i:
            line(x - g, oy + h / 2, x - 3, oy + h / 2, stroke=C["sig"], sw=1.4, arrow=True)
    x4 = ox + 4 * (w + g) + w / 2
    line(x4, oy + h + 48, x4, oy + h + 3, stroke=C["clk"], sw=1.2, arrow=True)
    text(x4, oy + h + 64, "LO 2.048 MHz (= 4 × 512 kHz) via SN74LVC125A + 27 Ω", 11, "middle", fill=C["clk"])
    x6 = ox + 6 * (w + g) + w / 2
    line(x6, oy + h + 48, x6, oy + h + 3, stroke=C["clk"], sw=1.2, arrow=True)
    text(x6, oy + h + 80, "16.384 MHz TCXO → sync ÷2 CLKIN 8.192 MHz, SCLK, SYNC (no Global-Chop)", 11, "middle", fill=C["clk"])
    ty = oy + h + 110
    tb = [("ECP5", "CW <2 m + 1.5 ms 16.8 kHz CHIRP"), ("driver", "≥10 µF HV + 3-lvl pulser, Q≤12"),
          ("TX strip", f"1.5 × {TX_H:.0f} mm PZT-4, 50–200 Vpp"), ("water", "≈ 190–196 dB + 14 dB CHIRP gain")]
    for i, (a, b) in enumerate(tb):
        x = ox + i * (w + 60 + g)
        rect(x, ty, w + 60, h, fill="#fff5f4", stroke=C["hv"], sw=1.6, rx=6)
        text(x + (w + 60) / 2, ty + 22, a, 13, "middle", weight="bold", fill=C["hv"])
        text(x + (w + 60) / 2, ty + 40, b, 11, "middle")
        if i:
            line(x - g, ty + h / 2, x - 3, ty + h / 2, stroke=C["hv"], sw=1.4, arrow=True)


def view_module(ox, oy, s):
    title(ox, oy - 52 - P.mod_ear * s, f"F  32-channel 2×4 split module ({P.mod_w:.1f} × {P.mod_h:.0f} mm; ADR-0032/0033/0034)",
          f"scale {s:g} px/mm · rx-front-32 ({32 * ROWS} pins + 32 × OPA2836) ↔ 3 mm J2 B2B ↔ rx-adc-32 (16 × CBT3253 + 8 × ADS131M08)")
    bw, bh = P.mod_w, ROWS * ROW_H
    ear = P.mod_ear
    for side in range(2):
        x0 = ox + side * (bw * s + 70)
        rect(x0, oy - ear * s, bw * s, (bh + 2 * ear) * s, fill=C["pcb"], stroke="#1d5e3a", sw=1.4, rx=4)
        for px, py in P.posts(0):
            circle(x0 + (px - P.mod_x0(0)) * s, oy + (P.plate_h - py - BORDER) * s, P.screw_hole_d / 2 * s, fill="#ffffff",
                   stroke="#1d5e3a")
        text(x0 + bw * s / 2, oy - ear * s - 8, "rx-front-32 (pins → LNA → Stage-2 MFB)" if side == 0 else "rx-adc-32 (Tayloe → AA RC → 8 × ADC)",
             12, "middle", weight="bold")
        if side == 0:
            rect(x0 - BORDER * s, oy - BORDER * s, (bw + 2 * BORDER) * s, (bh + 2 * BORDER) * s, fill="none",
                 stroke=C["hv"], sw=1.2, dash="5 3")
            text(x0 - BORDER * s, oy + (bh + BORDER) * s + 18, "dashed: plate outline above (5 mm border sits on the frame lip, outside this board)",
                 10, fill=C["hv"])
            for c in range(32):
                for r in range(ROWS):
                    circle(x0 + (P.spot_x(c) - P.mod_x0(0) - BORDER) * s, oy + (r * ROW_H + ROW_H / 2) * s, 0.5 * s,
                           fill=C["pin"], stroke="#8a4b00")
            for band, y_op, y_cbt in ((0, 10.5, 17.0), (1, 27.5, 34.0)):
                for c in range(8):
                    rect(x0 + (4.5 + c * 4.8) * s, oy + y_op * s, 2.5 * s, 4.9 * s, fill=C["ic"], stroke="none")
                    rect(x0 + (4.3 + c * 4.8) * s, oy + y_cbt * s, 3.0 * s, 4 * s, fill="#444", stroke="none")
            rect(x0 + 3 * s, oy + 45.5 * s, (bw - 6) * s, 2 * s, fill="none", stroke=C["clk"], sw=1.2, dash="3 2")
            text(x0 + bw * s / 2, oy + 47 * s, "CAL injection line (1 pF per input)", 9, "middle", fill="#ffffff")
            for k in range(60):
                rect(x0 + (3 + (k % 30) * 1.4) * s, oy + (36 + (k // 30) * 12.5) * s, 0.8 * s, 0.5 * s, fill="#c8a165", stroke="none")
            leader(x0 + 7 * s, oy + 12 * s, x0 - 12, oy + 12 * s, "16 × OPA2836 (one LNA stage per channel)", 11, "end")
            leader(x0 + 7 * s, oy + 19 * s, x0 - 12, oy + 24 * s, "16 × SN74CBT3253 (Tayloe)", 11, "end")
            leader(x0 + 0.87 * s, oy + 25 * s, x0 - 12, oy + 2 * s, f"{32 * ROWS} spring pins ({PITCH:.2f} mm pitch)", 11, "end")
            leader(x0 + 4 * s, oy + 36.3 * s, x0 - 12, oy + 46 * s, "C0G band-pass + 128 Tayloe caps", 11, "end")
        else:
            for r in range(2):
                for c in range(4):
                    rect(x0 + (3.5 + c * 10.5) * s, oy + (4 + r * 10) * s, 6.5 * s, 6.5 * s, fill=C["ic"], stroke="none")
                    text(x0 + (6.75 + c * 10.5) * s, oy + (8.0 + r * 10) * s, "ADC", 9, "middle", fill="#ffffff")
            for c in range(4):
                rect(x0 + (4 + c * 5.5) * s, oy + 26 * s, 3 * s, 3 * s, fill="#555", stroke="none")
            rect(x0 + 28 * s, oy + 26 * s, 3 * s, 3 * s, fill=C["clk"], stroke="none")
            rect(x0 + 34 * s, oy + 26 * s, 2 * s, 3 * s, fill="#777", stroke="none")
            rect(x0 + 6.5 * s, oy + 41 * s, (bw - 13) * s, 6 * s, fill="#d9b44a", stroke="#7a5d10")
            text(x0 + bw * s / 2, oy + 44.8 * s, "stacker to ECP5 carrier", 10, "middle")
            leader(x0 + (bw - 5) * s, oy + 8 * s, x0 + bw * s + 14, oy + 4 * s, "8 × ADS131M08 (64 inputs = 32 × I/Q)", 11)
            leader(x0 + 14 * s, oy + 27.5 * s, x0 + bw * s + 14, oy + 16 * s, "4 × low-noise LDO, 5 V for CBT", 11)
            leader(x0 + 29.5 * s, oy + 27.5 * s, x0 + bw * s + 14, oy + 27 * s, "clock/LO fan-out buffer", 11)
            leader(x0 + 35 * s, oy + 28.5 * s, x0 + bw * s + 14, oy + 37 * s, "ID/calibration EEPROM", 11)
            leader(x0 + (bw - 6.5) * s, oy + 44 * s, x0 + bw * s + 14, oy + 47 * s, "SPI ×8 lanes, SCLK/CS/SYNC/DRDY, LO, CLKIN, power", 11)
    dim_h(ox, ox + bw * s, oy + bh * s + 26, f"{bw:.1f} mm (slot {SEG:.2f} mm)")
    dim_v(ox - 14 + 0, oy - ear * s, oy + (bh + ear) * s, f"{P.mod_h:.0f} mm incl. ears (4 × M2.5 post bolts)")


def legend(ox, oy):
    title(ox, oy, "Legend and notes: colour = who makes it")
    for i, (col, lab) in enumerate(MAKERS.values()):
        rect(ox, oy + 14 + i * 22, 22, 14, fill=col, stroke="#333", sw=0.6)
        text(ox + 30, oy + 26 + i * 22, lab, 12, weight="bold")
    oy += 96
    items = [(C["window"], "soft PU water face"), (C["matching"], "λ/4 matching (diced)"), (C["pzt"], "PZT receive bars"),
             (C["tx"], "TX strip (vendor)"), (C["filler"], "soft kerf filler / border"), (C["pin"], "spring pins, shims (bought)"),
             (C["pcb"], "PCB (module #1)"), (C["oring"], "O-rings: plate edge, lid (bought)"), (C["ecp5"], "ECP5 carrier / digital"),
             ("#d9b44a", "connectors / stackers"), (C["oring"], "O-ring / WetLink (bought)"), (C["housing"], "3D-printed FDM ASA shell / lid (owner)")]
    for i, (col, lab) in enumerate(items):
        x = ox + (i % 3) * 230
        y = oy + 26 + (i // 3) * 24
        rect(x, y - 12, 22, 14, fill=col, stroke="#333", sw=0.6)
        text(x + 30, y, lab, 12)
    notes = [
        "Concept only: all sizes are estimates from the docs (ADR-0014/0016/0020/0021); not a manufacturing drawing.",
        "Each view is to scale within itself; scales differ between views.",
        "Shown: finished vendor plate (PU face, diced matching layer, PZT, gold back pads) + spring pins (ADR-0023/0026).",
        "Alternative PVDF-on-PCB: film bonded on the module pads instead of the plate; the rest stays the same.",
        "Growth: a new module plugs into an empty slot through the rear lid only if the full 4-segment front was cast",
        "(option A); otherwise the front is rebuilt at 128 ch and the modules + carrier move across (option B).",
        "Regenerate: python3 tools/drawings/stake_head.py → build/drawings/v2-1row-120deg/stake-head.svg",
    ]
    for i, n in enumerate(notes):
        text(ox, oy + 130 + i * 18, n, 12, fill=C["muted"] if i else C["text"])


def main() -> None:
    W, Hh = 2000, 3320
    parts.append(f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{Hh}" viewBox="0 0 {W} {Hh}" '
                 f'font-family="Helvetica, Arial, sans-serif">')
    parts.append('<defs><marker id="arr" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" '
                 'orient="auto-start-reverse"><path d="M 0 0 L 10 5 L 0 10 z" fill="context-stroke"/></marker></defs>')
    rect(0, 0, W, Hh, fill="#ffffff", stroke="none")
    text(40, 44, "Open Live Sonar: river-pole head, 128-ch housing with 32-ch module #1 (ADR-0033)", 26, weight="bold")
    text(40, 70, f"512 kHz · 120° fan · 1 fixed 50 mm row · 4 slots × 32 ch ({PITCH:.2f} mm pitch) · CNC PC shell, 5 m · "
         "beam frames + PoE over Cat6 · ADR-0016…0033", 14, fill=C["muted"])
    view_front(70, 300, 3.0)
    view_top(1100, 300, 3.0)
    view_section(130, 1000, 7.0)
    view_long(1100, 800, 3.0)
    view_segment(130, 1830, 8.0)
    legend(1100, 1780)
    view_module(390, 2530, 8.0)
    view_chain(130, 3090)
    parts.append("</svg>")
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("\n".join(parts), encoding="utf-8")
    print(OUT)


if __name__ == "__main__":
    main()
