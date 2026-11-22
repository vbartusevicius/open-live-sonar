#!/usr/bin/env python3
"""Vendor drawing of the 128-ch one-piece acoustic front (ADR-0027, RFQ §5).

    python3 tools/drawings/array_plate_128.py    # -> build/drawings/array-plate-128-rfq.svg
"""

from pathlib import Path

import array_plate as ap
import stake_head as d

P128 = d.for_channels(128)

OUT = Path(__file__).resolve().parents[2] / "build" / "drawings" / "v2-1row-120deg" / "array-plate-128-rfq.svg"
C = d.C

NCOL = 128
ACT_W = NCOL * ap.PITCH            # 190.72
W = P128.pzt_w                     # 198.72 (active 190.72 + 2 x 4.00 mm border)
INNER, END = 32 * ap.PITCH, 32 * ap.PITCH + ap.B   # raw plate widths if 4 plates: 47.68 / 51.68


def view_overview(ox, oy, s):
    d.title(ox, oy - 40, "1  BACK VIEW, whole piezo plate (spring-pin contact side)",
            f"scale {s:g} px/mm · 128 columns × {ap.NROW} row = {128 * ap.NROW} elements · {ap.BX:g} mm L/R & {ap.BY:g} mm T/B border")
    d.rect(ox, oy, W * s, ap.H * s, fill=C["filler"], stroke="#000", sw=1.2, rx=ap.CORNER_R * s)
    for c in range(NCOL):
        for r in range(ap.NROW):
            x = ox + (ap.BX + c * ap.PITCH + ap.K_COL / 2) * s
            y = oy + (ap.BY + r * ap.ROW_P + ap.K_ROW / 2) * s
            d.rect(x, y, ap.EL_W * s, (ap.ROW_P - ap.K_ROW) * s, fill="#bfc3c7", stroke="none")
            d.rect(x + (ap.EL_W - ap.SPOT_W) / 2 * s, y + ((ap.ROW_P - ap.K_ROW) / 2 - ap.SPOT_H / 2) * s,
                   ap.SPOT_W * s, ap.SPOT_H * s, fill="#d4af37", stroke="none")
    for k in range(1, 4):
        x = ox + (ap.BX + k * INNER) * s
        d.line(x, oy - 8, x, oy + ap.H * s + 8, stroke=C["hv"], sw=1.2, dash="4 3")
    for k in range(4):
        d.text(ox + (ap.BX + (k + 0.5) * INNER) * s, oy - 8, f"module zone {k + 1}: columns {32 * k + 1}–{32 * k + 32}",
               11, "middle", weight="bold")
    for r, lab in enumerate("ABC"[:ap.NROW]):
        d.text(ox + ap.BX * s - 5, oy + (ap.BY + r * ap.ROW_P + ap.ROW_P / 2) * s + 4, lab, 11, "end", weight="bold")
    for tx, ty in P128.tabs():
        gx = tx - P128.pzt_inset_x - P128.tab_w / 2
        gy = 0.05 if ty < P128.plate_h / 2 else ap.H - ap.TAB_H - 0.05
        d.rect(ox + gx * s, oy + gy * s, P128.tab_w * s, ap.TAB_H * s, fill="#d4af37", stroke="#000", sw=1.0)
    d.text(ox, oy + ap.H * s + 60, f"16 back gold ground pads (4 per 32-ch zone, front→back GND by vendor's method); "
           f"R {ap.CORNER_R:g} mm corners; red dashed = joints inside kerfs", 11, fill=C["hv"])
    d.dim_h(ox, ox + W * s, oy + ap.H * s + 26, f"{W:.2f} ± 0.10 mm ({ACT_W:.2f} active + 2 × {ap.BX:.2f} border)")
    d.dim_v(ox - 18, oy, oy + ap.H * s, f"{ap.H:.2f}")


def view_front(ox, oy, s):
    d.title(ox, oy - 40, "2  FRONT VIEW (continuous 1.0 mm soft PU water face)",
            f"scale {s:g} px/mm · continuous full-face PU armors the 194.7 mm 0.2 mm ground web during shipping")
    d.rect(ox, oy, W * s, ap.H * s, fill=C["window"], stroke="#000", sw=1.2, rx=ap.CORNER_R * s)
    d.rect(ox + ap.BX * s, oy + ap.BY * s, ACT_W * s, ap.ACT_H * s, fill="none", stroke="#1f6b80", sw=0.8, dash="4 3")
    d.text(ox + W * s / 2, oy + ap.H * s / 2 + 4, "continuous 1.0 mm soft Rho-c PU across entire face (uniform 6.80 mm stack)", 12,
           "middle", fill="#0b3d75")
    d.line(ox - 10, oy + ap.H * s, ox + W * s + 10, oy + ap.H * s, stroke=C["hv"], sw=2)
    d.text(ox + W * s + 14, oy + ap.H * s + 4, "datum A", 11, fill=C["hv"], weight="bold")
    d.line(ox, oy - 10, ox, oy + ap.H * s + 10, stroke=C["hv"], sw=2)
    d.text(ox - 4, oy - 14, "datum B", 11, "end", fill=C["hv"], weight="bold")


def view_build(ox, oy, s):
    d.title(ox, oy - 40, "3  BUILD SEQUENCE (vendor's choice of raw plate count)",
            f"scale {s:g} px/mm · plates ground square ± 0.02, glued edge to edge on ONE matching sheet")
    opts = [("1 plate", [W]), ("2 plates", [ap.B + 64 * ap.PITCH, 64 * ap.PITCH + ap.B]),
            ("4 identical + 2 strips", [ap.B, INNER, INNER, INNER, INNER, ap.B])]
    for i, (lab, widths) in enumerate(opts):
        y = oy + i * 70
        d.text(ox, y + 16, lab, 12, weight="bold")
        x = ox + 90
        for k, w in enumerate(widths):
            d.rect(x, y, w * s, 26, fill=("#d9cba3" if w < 10 else (C["pzt"] if k % 2 == 0 else "#6b7079")), stroke="#000", sw=0.6)
            d.text(x + w * s / 2, y + 17, f"{w:.2f}" if w > 10 else "", 11, "middle", fill="#ffffff")
            x += w * s
        d.rect(ox + 90, y + 26, W * s, 8, fill=C["matching"], stroke="#8a6d1d", sw=0.4)
    for i, t in enumerate(["1. bond the raw PZT plate(s) onto one continuous matching sheet (≈ 1.5 mm, Z 5–7 MRayl);",
                           f"2. dice ALL 128 column kerfs + row kerfs in ONE program from one datum, from the back, {ap.CUT:.1f} mm deep;",
                           f"   every plate joint lies inside a kerf (kerf {ap.K_COL:.2f} mm → joint tolerance ± 0.06 mm) and is removed;",
                           "3. backfill all kerfs together; cast one continuous soft PU face; electrode + gold spots + tabs;",
                           f"4. test all {128 * ap.NROW} elements (C, fr/fa, |Z|) and send the data with the part."]):
        d.text(ox, oy + 225 + i * 18, t, 12)


def view_joint(ox, oy, s):
    d.title(ox, oy - 40, "4  SECTION at a plate joint (columns 32 | 33)", f"scale {s:g} px/mm · the joint disappears in kerf 32/33")
    span = 4 * ap.PITCH
    ap.layers(ox, oy, s, span)
    for c in range(5):
        kx = c * ap.PITCH - ap.K_COL / 2
        if 0 <= kx <= span:
            d.rect(ox + kx * s, oy + (ap.T - ap.CUT) * s, ap.K_COL * s, ap.CUT * s, fill=C["filler"],
                   stroke="#8a6d1d", sw=0.4)
    jx = ox + (2 * ap.PITCH) * s
    d.line(jx, oy + (ap.PU + ap.MATCH) * s, jx, oy + ap.T * s, stroke=C["hv"], sw=1.5, dash="3 2")
    d.leader(jx, oy + (ap.T - 1) * s, ox + span * s + 30, oy + 10, "raw-plate joint (≤ 0.1 mm glue line) inside the kerf", 11)
    d.leader(ox + 2.5 * ap.PITCH * s, oy + 1.8 * s, ox + span * s + 30, oy + 36, "matching sheet + 1.0 mm PU continuous across joint", 11)
    d.dim_h(ox + ap.PITCH * s, ox + 2 * ap.PITCH * s, oy + ap.T * s + 26, f"{ap.PITCH:.2f}")
    d.dim_h(ox + 2 * ap.PITCH * s, ox + 3 * ap.PITCH * s, oy + ap.T * s + 26, f"{ap.PITCH:.2f} (same pitch across the joint)")


def spec_table(ox, oy):
    d.title(ox, oy - 30, "5  Piezo vendor specification summary (128-ch option, ADR-0027/0033)")
    rows = [
        ("Outer piezo size", f"{W:.2f} × {ap.H:.2f} × {ap.T:.1f} mm ± 0.10; R {ap.CORNER_R:g} mm rounded corners; flatness ≤ 30 µm"),
        ("Array", f"128 columns × {ap.NROW} row = {128 * ap.NROW} elements; pitch {ap.PITCH:.2f} ± 0.01, cumulative ≤ ± 0.03"),
        ("Raw plates", f"preferred: 4 IDENTICAL {INNER:.2f} × {ap.H:.0f} pieces + 2 inactive {ap.B:g} mm end strips; or 1 / 2 plates"),
        ("Joints", "inside kerfs, glue line ≤ 0.1 mm; no joint may fall inside an element"),
        ("Stack, kerfs, electrodes", f"uniform 6.8 mm (continuous PU {ap.PU:.1f} + matching {ap.MATCH:.1f} + PZT {ap.PZT:.1f}; gold {ap.SPOT_W:.2f}×{ap.SPOT_H:.1f} spots)"),
        ("Ground pads", "16 back gold pads, 4 per 32-ch zone on T/B border (front→back GND by vendor's preferred method)"),
        ("Indexing", "kerfs indexed ±0.02 mm to datum edges A & B"),
        ("Corners & edge", f"R {ap.CORNER_R:g} mm rounded corners, ±0.10 mm trimmed/cut edge (potted in 1.0 mm Hard PU by owner)"),
        ("Machine", "dicing travel ≥ 220 mm (e.g. Loadpoint MacroAce, 420 × 305 mm work area)"),
        ("Test data", f"all {128 * ap.NROW} elements: C (1 kHz), fr/fa, |Z|; thickness/flatness map; crosstalk at joint & mid-plate"),
        ("Quantity", "1 (+ 1 option); TX strips as the 32-ch RFQ"),
    ]
    for i, (k, v) in enumerate(rows):
        y = oy + i * 26
        d.rect(ox, y - 17, 230, 24, fill="#f2f4f6", stroke="#ccc", sw=0.6)
        d.rect(ox + 230, y - 17, 1000, 24, fill="#ffffff", stroke="#ccc", sw=0.6)
        d.text(ox + 8, y, k, 12, weight="bold")
        d.text(ox + 238, y, v, 12)


def main() -> None:
    Wc, Hc = 2000, 3250
    d.parts.clear()
    d.parts.append(f'<svg xmlns="http://www.w3.org/2000/svg" width="{Wc}" height="{Hc}" viewBox="0 0 {Wc} {Hc}" '
                   f'font-family="Helvetica, Arial, sans-serif">')
    d.rect(0, 0, Wc, Hc, fill="#ffffff", stroke="none")
    d.text(40, 44, "RFQ drawing: 128-ch one-piece acoustic front (option, ADR-0027/0033)", 26, weight="bold")
    d.text(40, 70, "all dimensions in mm · sections 6–9 = the per-element details (identical to the 32-ch part)",
           13, fill=C["muted"])
    view_overview(90, 170, 6.0)
    view_front(90, 720, 4.0)
    view_build(90, 1060, 3.5)
    view_joint(1250, 1060, 30.0)
    spec_table(90, 1600)
    ap.view_section_cols(90, 1980, 20.0)
    ap.view_section_rows(1010, 1980, 9.0)
    ap.view_detail(90, 2400, 14.0)
    ap.view_tx(1010, 2400, 9.0)
    d.parts.append("</svg>")
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("\n".join(d.parts), encoding="utf-8")
    print(OUT)


if __name__ == "__main__":
    main()
