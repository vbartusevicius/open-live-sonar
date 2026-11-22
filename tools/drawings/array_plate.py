#!/usr/bin/env python3
"""Piezo-vendor RFQ drawing: uniform flat 32-ch RX array plate + CHIRP TX strip (RFQ v7).

    python3 tools/drawings/array_plate.py        # -> build/drawings/v2-1row-120deg/array-plate-32-rfq.svg
"""

from pathlib import Path

import stake_head as d

OUT = Path(__file__).resolve().parents[2] / "build" / "drawings" / "v2-1row-120deg" / "array-plate-32-rfq.svg"
C = d.C

P = d.for_channels(32)                               # one source of truth: mechanical/fls_mech/params.py
PITCH, NCOL, NROW, ROW_P = P.pitch, P.cols_per_module, P.rows, P.row_pitch
EL_W, K_COL, K_ROW = P.element_w, round(P.pitch - P.element_w, 3), 0.25
ACT_W, ACT_H = NCOL * PITCH, NROW * ROW_P           # 47.68 × 50.00
BX, BY = P.border - P.pzt_inset_x, P.border - P.pzt_inset_y   # 2.00 mm L/R, 3.60 mm T/B thinner borders!
B = BX
W, H = P.pzt_w, P.pzt_h                              # 51.68 × 57.20 mm uniform flat block
PU, MATCH, PZT = P.pu_t, P.match_t, P.pzt_t
T = P.vendor_stack_t                                 # 6.80 mm uniform (1.0 PU + 1.5 matching + 4.3 PZT)
CUT = PZT + MATCH - 0.2                              # 5.60 mm cut from back, leaving 0.20 mm conductive matching web
SPOT_W, SPOT_H = P.spot_w, P.spot_h
TAB_X = P.tab_x_from_piece_edge
TAB_H = 1.6
CORNER_R = P.pzt_corner_r                            # R 2.0 mm rounded corners
TXW, TXH, TXB = P.tx_active_w, ACT_H, (P.tx_pzt_w - P.tx_active_w) / 2


def dims_box(ox, oy, s, w, h, lw, lh):
    d.dim_h(ox, ox + w * s, oy + h * s + 26, lw)
    d.dim_v(ox - 18, oy, oy + h * s, lh)


def view_front(ox, oy, s):
    d.title(ox, oy - 40, "1  FRONT VIEW (continuous 1.0 mm soft PU water face)",
            f"scale {s:g} px/mm · uniform full-face soft Rho-c PU coat (no steps, no precision PU edge grinding needed)")
    d.rect(ox, oy, W * s, H * s, fill=C["window"], stroke="#000", sw=1.2, rx=CORNER_R * s)
    d.rect(ox + BX * s, oy + BY * s, ACT_W * s, ACT_H * s, fill="none", stroke="#1f6b80", sw=0.8, dash="4 3")
    for r in range(NROW):
        for c in range(0, NCOL, 4):
            d.rect(ox + (BX + c * PITCH + K_COL / 2) * s, oy + (BY + r * ROW_P + K_ROW / 2) * s, EL_W * s,
                   (ROW_P - K_ROW) * s, fill="none", stroke="#1f6b80", sw=0.4, dash="2 2")
    d.text(ox + W * s / 2, oy + H * s / 2, "continuous 1.00 mm soft Rho-c PU across entire face", 11,
           "middle", fill="#0b3d75", weight="bold")
    d.text(ox + W * s / 2, oy + H * s / 2 + 16, "(insulates front GND & armors 0.2 mm matching web during shipping)",
           10, "middle", fill="#0b3d75")
    d.line(ox - 10, oy + H * s, ox + W * s + 10, oy + H * s, stroke=C["hv"], sw=2)
    d.text(ox + W * s + 14, oy + H * s + 4, "datum A", 11, fill=C["hv"], weight="bold")
    d.line(ox, oy - 10, ox, oy + H * s + 10, stroke=C["hv"], sw=2)
    d.text(ox - 4, oy - 14, "datum B", 11, "end", fill=C["hv"], weight="bold")
    dims_box(ox, oy, s, W, H, f"{W:.2f} ± 0.10 mm", f"{H:.2f} ± 0.10")


def view_back(ox, oy, s):
    d.title(ox, oy - 40, "2  BACK VIEW (spring-pin contact side)",
            f"scale {s:g} px/mm · thinner borders ({BX:g} mm L/R, {BY:g} mm T/B) · 32 element spots + 4 back GND pads")
    d.rect(ox, oy, W * s, H * s, fill="#d9cba3", stroke="#000", sw=1.2, rx=CORNER_R * s)
    d.rect(ox + BX * s, oy + BY * s, NCOL * PITCH * s, ACT_H * s, fill=C["filler"], stroke="none")
    for gx in (BX + TAB_X - P.tab_w / 2, W - BX - TAB_X - P.tab_w / 2):
        for gy in (0.05, H - TAB_H - 0.05):
            d.rect(ox + gx * s, oy + gy * s, P.tab_w * s, TAB_H * s, fill="#d4af37", stroke="#555", sw=0.8)
    d.text(ox + W * s / 2, oy - 6, f"kerfs indexed ±0.02 mm to datum edges A & B; R {CORNER_R:g} mm corners",
           10, "middle", fill=C["hv"])
    d.text(ox + W * s + 14, oy + 56, f"thinner inactive PZT border: {BX:g} mm L/R, {BY:g} mm T/B", 11, fill=C["muted"])
    d.text(ox + W * s + 14, oy + 72, "front→back GND connection by vendor's preferred method", 11, fill=C["muted"])
    for c in range(NCOL):
        for r in range(NROW):
            x = ox + (BX + c * PITCH + K_COL / 2) * s
            y = oy + (BY + r * ROW_P + K_ROW / 2) * s
            d.rect(x, y, EL_W * s, (ROW_P - K_ROW) * s, fill="#bfc3c7", stroke="#666", sw=0.3)
            sx = x + (EL_W - SPOT_W) / 2 * s + (P.spot_x(c) - P.column_x(c)) * s
            d.rect(sx, y + ((ROW_P - K_ROW) / 2 - SPOT_H / 2) * s, SPOT_W * s, SPOT_H * s,
                   fill="#d4af37", stroke="#8a6d1d", sw=0.3)
    for c in (0, 7, 15, 23, 31):
        d.text(ox + (BX + c * PITCH + PITCH / 2) * s, oy + BY * s - 4, str(c + 1), 9, "middle")
    for r, lab in enumerate("ABC"[:NROW]):
        d.text(ox + BX * s - 6, oy + (BY + r * ROW_P + ROW_P / 2) * s + 4, lab, 11, "end", weight="bold")
        d.leader(ox + (BX + TAB_X) * s, oy + (H - 0.8) * s, ox - 30, oy + H * s + 50,
                 f"4 back gold ground pads 3.0 × {TAB_H:g} mm (connect to front ground < 1 Ω by vendor's preferred method)",
                 11, "start")
    d.text(ox + (W - 0.8) * s, oy + (H - 0.8) * s, "S/N · +", 9, "end", fill=C["muted"])
    d.text(ox + W * s + 14, oy + 20, f"columns 1…{NCOL}, {NROW} row", 11, fill=C["muted"])
    d.text(ox + W * s + 14, oy + 36, "spring pins contact element spots + 4 ground pads", 11, fill=C["muted"])
    dims_box(ox, oy, s, W, H, f"{W:.2f} mm ({BX:g} mm L/R border)", f"{H:.2f}")


def layers(x0, y0, s, w_mm):
    d.rect(x0, y0, w_mm * s, PU * s, fill=C["window"], stroke="#4a9bb0", sw=0.6)
    d.rect(x0, y0 + PU * s, w_mm * s, MATCH * s, fill=C["matching"], stroke="#5a3d7a", sw=0.6)
    d.rect(x0, y0 + (PU + MATCH) * s, w_mm * s, PZT * s, fill=C["pzt"], stroke="none")
    d.rect(x0, y0 + (PU + MATCH) * s - 2, w_mm * s, 3, fill="#c0c0c0", stroke="none")


def view_section_cols(ox, oy, s):
    d.title(ox, oy - 40, f"3  SECTION A–A (across columns): uniform 6.8 mm stack + {BX:g} mm side border",
            f"scale {s:g} px/mm · continuous 1.0 mm PU face · kerfs cut from the BACK")
    span = BX + 7 * PITCH
    layers(ox, oy, s, span)
    for c in range(8):
        kx = BX + c * PITCH - K_COL / 2 if c else None
        if kx is not None:
            d.rect(ox + kx * s, oy + (T - CUT) * s, K_COL * s, CUT * s, fill=C["filler"], stroke="#8a6d1d", sw=0.4)
    d.rect(ox + (BX - K_COL / 2) * s, oy + (T - CUT) * s, K_COL * s, CUT * s, fill=C["filler"], stroke="#8a6d1d", sw=0.4)
    for c in range(7):
        x = ox + (BX + c * PITCH + K_COL / 2) * s
        d.rect(x, oy + T * s, EL_W * s, 3, fill="#bfc3c7", stroke="none")
        d.rect(x + 0.20 * s, oy + T * s + 3, SPOT_W * s, 3, fill="#d4af37", stroke="none")
    d.rect(ox, oy + (PU + MATCH) * s, BX * s - K_COL / 2 * s, PZT * s, fill="#7f838c", stroke="none")
    d.text(ox + BX * s / 2, oy + (PU + MATCH + PZT / 2) * s + 4, "border", 9, "middle", fill="#ffffff")
    rx = ox + span * s + 16
    for i, (yy, t) in enumerate(((PU / 2, f"continuous soft PU face {PU:.1f} mm (full face; no stepped dam needed)"),
                                 (PU + MATCH / 2, "CONDUCTIVE λ/4 matching 1.5 mm; 0.2 mm uncut web = common ground"),
                                 (PU + MATCH + 0.05, "front electrode per element (cut), bonded to conductive matching"),
                                 (PU + MATCH + PZT / 2, "PZT 4.3 mm (~3.8–4.3 mm to hit 512 kHz after dicing)"),
                                 (T, "back electrode + Ni/Au spot per element (+ 4 ground pads on T/B border)"))):
        d.leader(ox + span * s - 4, oy + yy * s, rx, oy - 8 + i * 24, t, 11)
    kx = ox + (BX + 3 * PITCH - K_COL / 2) * s
    d.dim_v(kx - 26, oy + (T - CUT) * s, oy + T * s, f"cut {CUT:.1f}")
    d.dim_v(kx - 52, oy + PU * s, oy + (T - CUT) * s, "web 0.2")
    d.dim_h(ox + (BX + PITCH) * s, ox + (BX + 2 * PITCH) * s, oy + T * s + 30, f"pitch {PITCH:.2f} ± 0.01")
    d.dim_h(ox + (BX + 2 * PITCH + K_COL / 2) * s, ox + (BX + 2 * PITCH + K_COL / 2 + EL_W) * s, oy + T * s + 56,
            f"element {EL_W:.2f}")
    d.text(ox, oy + T * s + 84, f"kerf {K_COL:.2f} mm, vacuum-filled with soft PU/epoxy (void-free)", 11)
    d.dim_v(ox - 18, oy, oy + T * s, f"{T:.1f}")


def view_section_rows(ox, oy, s):
    d.title(ox, oy - 40, f"4  SECTION B–B (across height): {BY:g} mm top/bottom border", f"scale {s:g} px/mm")
    layers(ox, oy, s, H)
    for edge in (BY - K_ROW / 2, BY + ACT_H - K_ROW / 2):
        d.rect(ox + edge * s, oy + (T - CUT) * s, K_ROW * s, CUT * s, fill=C["filler"], stroke="#8a6d1d", sw=0.4)
    for r in range(NROW):
        y0 = BY + r * ROW_P + K_ROW / 2
        d.rect(ox + y0 * s, oy + T * s, (ROW_P - K_ROW) * s, 3, fill="#bfc3c7", stroke="none")
        d.rect(ox + (y0 + (ROW_P - K_ROW) / 2 - SPOT_H / 2) * s, oy + T * s + 3, SPOT_H * s, 3, fill="#d4af37", stroke="none")
        d.text(ox + (y0 + ROW_P / 2) * s, oy + T * s + 20, f"row {'ABC'[r]}", 10, "middle")
    for gx in (0.05, H - TAB_H - 0.05):
        d.rect(ox + gx * s, oy + T * s, TAB_H * s, 4, fill="#d4af37", stroke="none")
    d.dim_h(ox + BY * s, ox + (BY + ROW_P) * s, oy + T * s + 40, f"active height {ROW_P:.2f}")
    d.dim_h(ox, ox + BY * s, oy + T * s + 40, f"border {BY:g}")
    d.text(ox, oy + T * s + 66, "border isolation kerf 0.25 mm; front→back GND connection to back gold pads by vendor method", 11)


def view_detail(ox, oy, s):
    d.title(ox, oy - 40, "5  DETAIL: one element from the back", f"scale {s:g} px/mm")
    eh = ROW_P - K_ROW
    d.rect(ox, oy, EL_W * s, eh * s, fill="#bfc3c7", stroke="#555", sw=0.8)
    d.rect(ox + (EL_W - SPOT_W) / 2 * s, oy + (eh / 2 - SPOT_H / 2) * s, SPOT_W * s, SPOT_H * s, fill="#d4af37",
           stroke="#8a6d1d", sw=0.8)
    d.dim_h(ox, ox + EL_W * s, oy + eh * s + 22, f"{EL_W:.2f}")
    d.dim_v(ox - 14, oy, oy + eh * s, f"{eh:.2f}")
    tx = ox + EL_W * s + 30
    for i, t in enumerate(["electrode: fired Ag, thin Ni, or full sputtered Au,", f"inset ≥ {P.electrode_inset:.2f} mm from the kerf edges",
                           "", f"gold spot {SPOT_W:.2f} × {SPOT_H:.1f} mm at the centre:", "electroless Ni ≥ 3 µm + Au ≥ 0.3 µm",
                           "(spring-pin landing area)", "", "capacitance per RX element ≈ 150–190 pF (est.)"]):
        d.text(tx, oy + 14 + i * 17, t, 11)


def view_tx(ox, oy, s):
    d.title(ox, oy - 40, "6  TX STRIP (separate piezo part, slim 5.5 mm width, PZT-4 CHIRP-rated)", f"scale {s:g} px/mm")
    w, h = P.tx_pzt_w, H
    d.rect(ox, oy, w * s, h * s, fill=C["filler"], stroke="#000", sw=1.2, rx=CORNER_R * s)
    d.rect(ox + TXB * s, oy + BY * s, TXW * s, TXH * s, fill="#bfc3c7", stroke="#555", sw=0.6)
    d.rect(ox + (TXB + (TXW - SPOT_W) / 2) * s, oy + (BY + ROW_P / 2 - SPOT_H / 2) * s,
           SPOT_W * s, SPOT_H * s, fill="#d4af37", stroke="#8a6d1d")
    for ty in (0.05, h - TAB_H - 0.05):
        d.rect(ox + (w / 2 - P.tab_w / 2) * s, oy + ty * s, P.tab_w * s, TAB_H * s, fill="#d4af37",
               stroke="#555", sw=0.8)
    d.text(ox + w * s / 2, oy - 8, "back view", 11, "middle", weight="bold")
    d.dim_h(ox, ox + w * s, oy + h * s + 22, f"{w:.1f}")
    d.dim_v(ox - 14, oy, oy + h * s, f"{h:.1f}")
    sx = ox + w * s + 60
    layers(sx, oy, s, w)
    d.rect(sx + TXB * s, oy + (PU + MATCH) * s, TXW * s, PZT * s, fill=C["hv"], stroke="none")
    d.text(sx + w * s / 2, oy - 8, "section (uniform 6.8 mm)", 11, "middle", weight="bold")
    for i, t in enumerate([f"active {TXW:.2f} × {TXH - P.tx_kerf_margin:.2f} mm single bar (PZT-4 / Navy I, tan δ ≤ 0.4 %)",
                           f"drive 50–200 Vpp at 512 kHz: 60–100 µs CW + {P.tx_chirp_ms:g} ms 16.8 kHz CHIRP (≤ 3 % duty); Q ≤ {P.tx_q_max:g}",
                           f"1 centre gold spot + 2 back gold ground pads (3.0 × {TAB_H:g} mm) at ends; R {CORNER_R:g} mm corners",
                           "1 fixed 50 mm tall TX strip ≈ ±60° × 2.8° horizontal slab"]):
        d.text(sx, oy + T * s + 30 + i * 17, t, 11)


def spec_table(ox, oy):
    d.title(ox, oy - 30, "7  Piezo vendor specification summary (RFQ v7 — uniform flat block)")
    rows = [
        ("Material", "RX: PZT-5A or PZT-4; TX strip: PZT-4 (Navy I, tan δ ≤ 0.4 %) for 3 % CHIRP duty; + on the back"),
        ("Frequency & TX Q", f"512 kHz ± 10 kHz finished state; TX water-loaded Q ≤ {P.tx_q_max:g} (−3 dB BW ≥ 43 kHz for 16.8 kHz CHIRP)"),
        ("RX outer size & border", f"{W:.2f} × {H:.2f} × {T:.1f} mm ± 0.10 ({BX:g} mm L/R & {BY:g} mm T/B border, R {CORNER_R:g} corners)"),
        ("Array", f"{NCOL} columns × {NROW} row, pitch {PITCH:.2f} ± 0.01 (≤ ± 0.02 cumulative), active {ACT_W:.2f} × {ACT_H:.2f} mm"),
        ("Kerfs", f"{K_COL:.2f} (col) / {K_ROW:.2f} (border), cut from back {CUT:.1f} mm deep, 0.2 mm matching web, void-free filler"),
        ("Uniform stack", f"continuous soft PU {PU:.1f} mm (full face) · CONDUCTIVE matching {MATCH:.1f} mm · PZT {PZT:.1f} mm = {T:.1f} mm"),
        ("Back contacts & GND", f"32 element gold spots {SPOT_W:.2f}×{SPOT_H:.1f} mm + 4 back gold GND pads (front→back GND by vendor's method)"),
        ("Outer edge finish", "standard ±0.10 mm saw/waterjet/trim (no precision grinding of soft PU needed)"),
        ("TX strip (separate)", f"{P.tx_pzt_w:.2f} × {H:.2f} × {T:.1f} mm uniform flat block, 1.50 × 49.75 mm PZT-4 bar, 1 spot + 2 GND pads"),
        ("Targets", "neighbour crosstalk ≤ −30 dB; element −6 dB acceptance ≥ ±60° in water"),
        ("Test data", "per element C (1 kHz), tan δ, fr/fa, |Z|; TX sweep 450–580 kHz; thickness map; crosstalk sample"),
        ("Quantity", "3 RX plates + 2 TX strips + 6 loose elements; 128-ch option per array-plate-128-rfq.svg"),
    ]
    for i, (k, v) in enumerate(rows):
        y = oy + i * 26
        d.rect(ox, y - 17, 220, 24, fill="#f2f4f6", stroke="#ccc", sw=0.6)
        d.rect(ox + 220, y - 17, 860, 24, fill="#ffffff", stroke="#ccc", sw=0.6)
        d.text(ox + 8, y, k, 12, weight="bold")
        d.text(ox + 228, y, v, 12)


def main() -> None:
    Wc, Hc = 2000, 2450
    d.parts.clear()
    d.parts.append(f'<svg xmlns="http://www.w3.org/2000/svg" width="{Wc}" height="{Hc}" viewBox="0 0 {Wc} {Hc}" '
                   f'font-family="Helvetica, Arial, sans-serif">')
    d.rect(0, 0, Wc, Hc, fill="#ffffff", stroke="none")
    d.text(40, 44, "RFQ drawing: uniform 32-ch RX array plate + CHIRP TX strip (piezo vendor deliverable)", 26, weight="bold")
    d.text(40, 70, "for Smart Material / TJ Piezo / Sparkler / Blatek · all dimensions in mm · uniform 6.8 mm flat block",
           13, fill=C["muted"])
    view_front(90, 170, 7.0)
    view_back(1010, 170, 7.0)
    view_section_cols(90, 760, 20.0)
    view_section_rows(1010, 760, 9.0)
    view_detail(90, 1180, 14.0)
    view_tx(1010, 1180, 9.0)
    spec_table(90, 2040)
    d.parts.append("</svg>")
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("\n".join(d.parts), encoding="utf-8")
    print(OUT)


if __name__ == "__main__":
    main()
