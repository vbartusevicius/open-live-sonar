#!/usr/bin/env python3
"""Engineering drawings for the 4x64 Corner-Symmetric FDM-MIMO acoustic front, waterproofing & Z-stack (ADR-0039).

Generates clean, zero-overlap SVGs with color-swatch legends:
  - build/drawings/mimo-4x64/front-mimo-4x64.svg   (front cartridge, 360° ledge, O-ring/screws, M8+M5 ports, Ø10 clamp)
  - build/drawings/mimo-4x64/stack-mimo-4x64.svg   (Z cross-section: 5 m dual-barrier waterproofing & M2.5 pressure columns)

Run:
    python3 tools/drawings/mimo_4x64_front.py
"""

from __future__ import annotations

from pathlib import Path
from xml.sax.saxutils import escape

OUT_DIR = Path(__file__).resolve().parents[2] / "build" / "drawings" / "mimo-4x64"


def _svg_header(w: int, h: int, title: str) -> list[str]:
    return [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">',
        f"<title>{escape(title)}</title>",
        '<rect width="100%" height="100%" fill="#ffffff"/>',
        "<style>",
        "text{font-family:DejaVu Sans,Arial,sans-serif;fill:#111}",
        ".t{font-size:17px;font-weight:700}.s{font-size:11.5px;fill:#444}",
        ".d{font-size:11px;fill:#0b4f6c;font-weight:700}.m{font-size:10.5px;fill:#222}",
        ".w{font-size:10.5px;fill:#0369a1;font-weight:700}.r{font-size:10.5px;fill:#b91c1c;font-weight:700}",
        "</style>",
    ]


def _dim_h(out: list[str], x0: float, x1: float, y: float, label: str) -> None:
    out.append(f'<line x1="{x0:.1f}" y1="{y:.1f}" x2="{x1:.1f}" y2="{y:.1f}" stroke="#0b4f6c" stroke-width="1.2"/>')
    out.append(f'<line x1="{x0:.1f}" y1="{y-5:.1f}" x2="{x0:.1f}" y2="{y+5:.1f}" stroke="#0b4f6c" stroke-width="1.2"/>')
    out.append(f'<line x1="{x1:.1f}" y1="{y-5:.1f}" x2="{x1:.1f}" y2="{y+5:.1f}" stroke="#0b4f6c" stroke-width="1.2"/>')
    out.append(f'<text x="{(x0+x1)/2:.1f}" y="{y-7:.1f}" text-anchor="middle" class="d">{escape(label)}</text>')


def _dim_v(out: list[str], x: float, y0: float, y1: float, label: str) -> None:
    out.append(f'<line x1="{x:.1f}" y1="{y0:.1f}" x2="{x:.1f}" y2="{y1:.1f}" stroke="#0b4f6c" stroke-width="1.2"/>')
    out.append(f'<line x1="{x-5:.1f}" y1="{y0:.1f}" x2="{x+5:.1f}" y2="{y0:.1f}" stroke="#0b4f6c" stroke-width="1.2"/>')
    out.append(f'<line x1="{x-5:.1f}" y1="{y1:.1f}" x2="{x+5:.1f}" y2="{y1:.1f}" stroke="#0b4f6c" stroke-width="1.2"/>')
    out.append(f'<text x="{x-8:.1f}" y="{(y0+y1)/2+4:.1f}" text-anchor="end" class="d">{escape(label)}</text>')


def _leader(out: list[str], x0: float, y0: float, x1: float, y1: float, label: str, anchor: str = "start", cls: str = "m") -> None:
    out.append(f'<circle cx="{x0:.1f}" cy="{y0:.1f}" r="2.6" fill="#0b4f6c"/>')
    out.append(f'<line x1="{x0:.1f}" y1="{y0:.1f}" x2="{x1:.1f}" y2="{y1:.1f}" stroke="#64748b" stroke-width="1.1"/>')
    tx = x1 + 6 if anchor == "start" else x1 - 6
    out.append(f'<text x="{tx:.1f}" y="{y1+4:.1f}" text-anchor="{anchor}" class="{cls}">{escape(label)}</text>')


def build_front_svg() -> Path:
    w, h = 1390, 800
    out = _svg_header(w, h, "4x64 FDM-MIMO Front View — 5 m Waterproof Seals, Pressure Columns & Dual Pole Mounts")
    out.append('<text x="24" y="30" class="t">4×64 Wideband FDM-MIMO Front View — 5 m Waterproofing, Pressure Support &amp; Dual Mounts</text>')
    out.append('<text x="24" y="50" class="s">Compact 136×134 mm ASA shell · 360° front seating ledge + marine PU trough · 4× M2.5 tie-columns (±48, ±23.5) · Identical M8+2×M5 bottom &amp; side ports</text>')

    sc = 3.2
    cx, cy = 375.0, 395.0
    core_w, core_h = 136.0 * sc, 134.0 * sc
    x0, y0 = cx - core_w / 2, cy - core_h / 2
    pad_w, pad_p = 40.0 * sc, 9.0 * sc

    # Bottom (-Y) & Side (+X) identical fixing planes (40 x 9 mm proud)
    out.append(f'<rect x="{cx-pad_w/2:.1f}" y="{y0+core_h-2:.1f}" width="{pad_w:.1f}" height="{pad_p+2:.1f}" rx="3" fill="#dbe4ee" stroke="#2c3e50" stroke-width="1.6"/>')
    out.append(f'<rect x="{x0+core_w-2:.1f}" y="{cy-pad_w/2:.1f}" width="{pad_p+2:.1f}" height="{pad_w:.1f}" rx="3" fill="#dbe4ee" stroke="#2c3e50" stroke-width="1.6"/>')

    # Side (+X) 2-piece Ø10 mm pole-hugging clamp + pole silhouette
    clamp_x = x0 + core_w + pad_p
    out.append(f'<rect x="{clamp_x:.1f}" y="{cy-pad_w/2:.1f}" width="{12.5*sc:.1f}" height="{pad_w:.1f}" rx="2" fill="#cbd5e1" stroke="#334155" stroke-width="1.4"/>')
    out.append(f'<rect x="{clamp_x+13.5*sc:.1f}" y="{cy-pad_w/2:.1f}" width="{10.0*sc:.1f}" height="{pad_w:.1f}" rx="2" fill="#cbd5e1" stroke="#334155" stroke-width="1.4"/>')
    out.append(f'<rect x="{clamp_x+8.0*sc:.1f}" y="{cy-pad_w/2-34:.1f}" width="{10.0*sc:.1f}" height="{pad_w+68:.1f}" rx="3" fill="#94a3b8" fill-opacity="0.45" stroke="#0f172a" stroke-width="1.3" stroke-dasharray="5 3"/>')

    # Compact ASA shell outer outline (136 x 134 mm, R8)
    out.append(f'<rect x="{x0:.1f}" y="{y0:.1f}" width="{core_w:.1f}" height="{core_h:.1f}" rx="{8.0*sc:.1f}" fill="#eef3f7" stroke="#2c3e50" stroke-width="2.2"/>')

    # Top (+Y) dry-side 3.0 mm thinned capacitive submersion foil recess
    fw = 40.0 * sc
    out.append(f'<rect x="{cx-fw/2:.1f}" y="{y0+3.0*sc:.1f}" width="{fw:.1f}" height="{12.5*sc:.1f}" rx="2" fill="#fed7aa" fill-opacity="0.9" stroke="#c2410c" stroke-width="1.4" stroke-dasharray="3 2"/>')

    # Rear axial O-ring centerline (118 x 110 mm, dashed blue)
    ow, oh = 118.0 * sc, 110.0 * sc
    out.append(f'<rect x="{cx-ow/2:.1f}" y="{cy-oh/2:.1f}" width="{ow:.1f}" height="{oh:.1f}" rx="{5.2*sc:.1f}" fill="none" stroke="#0284c7" stroke-width="2.6" stroke-dasharray="8 4"/>')

    # 8x M3 rear lid screws (strictly OUTSIDE O-ring)
    for sx_mm, sy_mm in [(-56, -62), (0, -62), (56, -62), (-56, 62), (0, 62), (56, 62), (-64, 0), (64, 0)]:
        out.append(f'<circle cx="{cx+sx_mm*sc:.1f}" cy="{cy-sy_mm*sc:.1f}" r="{2.0*sc:.1f}" fill="#475569" stroke="#0f172a" stroke-width="1"/>')

    # Front marine PU perimeter trough (120 x 110 mm) & Al datum plate (117.4 x 107.4 mm) & bay edge (110 x 102 mm)
    fp_w, fp_h = 120.0 * sc, 110.0 * sc
    out.append(f'<rect x="{cx-fp_w/2:.1f}" y="{cy-fp_h/2:.1f}" width="{fp_w:.1f}" height="{fp_h:.1f}" rx="{5.0*sc:.1f}" fill="#bae6fd" stroke="#0369a1" stroke-width="1.6"/>')
    dp_w, dp_h = 117.4 * sc, 107.4 * sc
    out.append(f'<rect x="{cx-dp_w/2:.1f}" y="{cy-dp_h/2:.1f}" width="{dp_w:.1f}" height="{dp_h:.1f}" rx="{4.8*sc:.1f}" fill="#d8e2ea" stroke="#4a6073" stroke-width="1.5"/>')
    bay_w, bay_h = 110.0 * sc, 102.0 * sc
    out.append(f'<rect x="{cx-bay_w/2:.1f}" y="{cy-bay_h/2:.1f}" width="{bay_w:.1f}" height="{bay_h:.1f}" rx="{4.5*sc:.1f}" fill="none" stroke="#64748b" stroke-width="1.1" stroke-dasharray="4 3"/>')

    # 64x1 PVDF-on-PCB RX plate (101.4 x 56.0 mm FR-4) + central Al cutout (86 x 44 mm)
    pcb_w, pcb_h = 101.4 * sc, 56.0 * sc
    out.append(f'<rect x="{cx-pcb_w/2:.1f}" y="{cy-pcb_h/2:.1f}" width="{pcb_w:.1f}" height="{pcb_h:.1f}" rx="4" fill="#c7e8d8" stroke="#166b4c" stroke-width="1.6"/>')
    cut_w, cut_h = 86.0 * sc, 44.0 * sc
    out.append(f'<rect x="{cx-cut_w/2:.1f}" y="{cy-cut_h/2:.1f}" width="{cut_w:.1f}" height="{cut_h:.1f}" fill="#dff4ea" stroke="#166b4c" stroke-width="1" stroke-dasharray="4 3"/>')
    for k in range(0, 64, 2):
        xk = cx + (k - 31.5) * 1.49 * sc
        out.append(f'<line x1="{xk:.1f}" y1="{cy-cut_h/2:.1f}" x2="{xk:.1f}" y2="{cy+cut_h/2:.1f}" stroke="#2f8f6a" stroke-width="0.6" opacity="0.55"/>')
    out.append(f'<text x="{cx:.1f}" y="{cy-5:.1f}" text-anchor="middle" class="d">64×1 PVDF on 1.6 mm FR-4 RX PCB</text>')
    out.append(f'<text x="{cx:.1f}" y="{cy+13:.1f}" text-anchor="middle" class="m">101.4×56.0 mm (7.7×6.0 mm Al overlap)</text>')

    # 4 corner-symmetric PZT-4 TX strips + Shore-A 40 moats
    txs = [
        ("TX_TL 400-495k", -47.68, +40.0, "#d95f02"),
        ("TX_BL 700-795k", -47.68, -40.0, "#e7298a"),
        ("TX_BR 500-595k", +47.68, -40.0, "#7570b3"),
        ("TX_TR 600-695k", +47.68, +40.0, "#1b9e77"),
    ]
    for name, tx_x, tx_y, col in txs:
        sx, sy = cx + tx_x * sc, cy - tx_y * sc
        mw, mh = 11.0 * sc, 24.0 * sc
        out.append(f'<rect x="{sx-mw/2:.1f}" y="{sy-mh/2:.1f}" width="{mw:.1f}" height="{mh:.1f}" rx="3" fill="#fff3cd" stroke="#b38600" stroke-width="1.1" stroke-dasharray="3 2"/>')
        tw, th = 2.6 * sc, 20.0 * sc
        out.append(f'<rect x="{sx-tw/2:.1f}" y="{sy-th/2:.1f}" width="{tw:.1f}" height="{th:.1f}" fill="{col}" stroke="#111" stroke-width="1"/>')
        tx_lbl_x = sx + 22 if tx_x < 0 else sx - 22
        anc = "start" if tx_x < 0 else "end"
        out.append(f'<text x="{tx_lbl_x:.1f}" y="{sy+4:.1f}" text-anchor="{anc}" class="d" fill="{col}">{escape(name)}</text>')

    # 4 full-length Ø5.0 mm CNC Al pressure posts (±46.5, ±23.5) passing through Ø5.6 mm PCB holes
    for bx, by in ((-46.5, -23.5), (+46.5, -23.5), (-46.5, +23.5), (+46.5, +23.5)):
        px, py = cx + bx * sc, cy - by * sc
        out.append(f'<circle cx="{px:.1f}" cy="{py:.1f}" r="{2.8*sc:.1f}" fill="none" stroke="#0284c7" stroke-width="1.3" stroke-dasharray="2 2"/>')
        out.append(f'<circle cx="{px:.1f}" cy="{py:.1f}" r="{2.5*sc:.1f}" fill="#64748b" stroke="#0f172a" stroke-width="1.3"/>')

    # Rear M12 gland (-32, -40) shown dotted inside bay
    gx, gy = cx + (-32.0) * sc, cy - (-40.0) * sc
    out.append(f'<circle cx="{gx:.1f}" cy="{gy:.1f}" r="{6.1*sc:.1f}" fill="none" stroke="#0f172a" stroke-width="1.5" stroke-dasharray="3 2"/>')

    # Clean non-overlapping outside callouts & dimensions
    _dim_h(out, x0, x0 + core_w, y0 - 44, "Compact ASA Shell & CNC Al Lid: 136.0 mm (No Side Fins)")
    _dim_v(out, x0 - 24, y0, y0 + core_h, "134.0 mm")

    _leader(out, cx, y0 + 9.0 * sc, cx + 100, y0 - 16, "Top (+Y): 3.0 mm thin ASA wall + 20×40 mm Cu foil (PWR-3)", "start", "r")
    _leader(out, clamp_x + 13.0 * sc, cy - pad_w / 2 - 20, clamp_x + 28 * sc, cy - pad_w / 2 - 20, "Ø10 mm Pole + 2-pc Clamp", "start", "d")
    _leader(out, x0 + core_w + pad_p / 2, cy + pad_w / 2 - 4, clamp_x + 24 * sc, cy + pad_w / 2 + 26, "Side (+X) Port: M8 + 2×M5", "start", "d")
    _leader(out, cx, y0 + core_h + pad_p / 2, cx, y0 + core_h + pad_p + 32, "", "middle", "d")
    out.append(f'<text x="{cx:.1f}" y="{y0+core_h+pad_p+46:.1f}" text-anchor="middle" class="d">Bottom (-Y) Identical Fixing Port: Blind M8 Female + 2×M5 Inserts</text>')
    _leader(out, gx, gy, x0 - 12, gy + 122, "Rear M12 Cat6 gland (-32,-40) inside bay", "start", "m")
    _leader(out, cx + 46.5 * sc, cy - 23.5 * sc, clamp_x + 24 * sc, cy - 126, "4× Ø5.0 mm Al posts (±46.5, ±23.5)", "start", "d")

    # Dedicated Color-Swatch Legend Panel (Right side, generous spacing, zero overlap)
    lx, ly = 905, 76
    out.append(f'<rect x="{lx}" y="{ly}" width="460" height="660" rx="8" fill="#f8fafc" stroke="#cbd5e1" stroke-width="1.4"/>')
    out.append(f'<text x="{lx+16}" y="{ly+26}" class="t" style="font-size:14px">Legend &amp; 5 m Waterproof Design</text>')

    legend_items = [
        ("#eef3f7", "#2c3e50", "Compact ASA shell (136×134 mm, epoxy-sealed bay)"),
        ("#bae6fd", "#0369a1", "1.3 mm/side marine PU perimeter seal trough"),
        ("#d8e2ea", "#4a6073", "3.0 mm Al datum plate on 360° ASA ledge (5×4 mm)"),
        ("#c7e8d8", "#166b4c", "64×1 PVDF on 1.6 mm FR-4 PCB (tented vias)"),
        ("#fff3cd", "#b38600", "Shore-A 40 soft PU TX moat + G10 rear retainer"),
        ("#f59e0b", "#78350f", "4× rigid M2.5 pressure columns (Al lid ↔ Datum)"),
        ("#ffffff", "#0284c7", "Axial 2.50 mm O-ring (118×110, 2.4 mm bay land)"),
        ("#475569", "#0f172a", "8× M3 lid screws (ALL strictly outside O-ring)"),
        ("#fed7aa", "#c2410c", "Top 3.0 mm thin ASA wall for Cu submersion foil"),
        ("#dbe4ee", "#2c3e50", "Identical Bottom & Side ports (M8 + 2×M5 blind)"),
    ]
    cy_leg = ly + 52
    for fill, stroke, desc in legend_items:
        out.append(f'<rect x="{lx+16}" y="{cy_leg-11}" width="18" height="13" rx="2" fill="{fill}" stroke="{stroke}" stroke-width="1.5"/>')
        out.append(f'<text x="{lx+44}" y="{cy_leg}" class="m">{escape(desc)}</text>')
        cy_leg += 26

    notes_y = cy_leg + 16
    out.append(f'<line x1="{lx+16}" y1="{notes_y-14}" x2="{lx+444}" y2="{notes_y-14}" stroke="#cbd5e1"/>')
    notes = [
        ("How TX & RX Resist 5 m (0.5 bar) Water Pressure", True),
        ("• 4× M2.5 rigid columns pass through Ø2.7 mm PCB", False),
        ("  holes from CNC Al lid straight into rear blind", False),
        ("  M2.5 taps on the 3.0 mm Al datum plate.", False),
        ("• RX FR-4 PCB sits on a 5.7×5.0 mm Al overlap", False),
        ("  shelf backed directly by those 4 columns.", False),
        ("• 4× TX strips sit on 4 mm syntactic foam +", False),
        ("  1.5 mm solid G10 rear retainer plate tied by", False),
        ("  the same 4 columns (0 reliance on soft PU).", False),
        ("", False),
        ("Dual Waterproof Barriers in Series", True),
        ("1. Front: Seamless 1.0 mm Rho-c PU window.", False),
        ("2. Rear: Epoxy-bonded RX FR-4 + G10 TX cap +", False),
        ("   marine PU trough + epoxy-lapped O-ring face", False),
        ("   + 15 mm potted Cat6 water-block in M12 gland.", False),
    ]
    for txt, is_hdr in notes:
        if txt:
            out.append(f'<text x="{lx+16}" y="{notes_y}" class="{"d" if is_hdr else "m"}">{escape(txt)}</text>')
        notes_y += 20

    out.append("</svg>")
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    path = OUT_DIR / "front-mimo-4x64.svg"
    path.write_text("\n".join(out), encoding="utf-8")
    return path


def build_stack_svg() -> Path:
    w, h = 1320, 760
    out = _svg_header(w, h, "4x64 FDM-MIMO Z-Axis Cross-Section — 5 m Waterproofing & M2.5 Pressure Support Columns")
    out.append('<text x="24" y="30" class="t">4×64 FDM-MIMO Z-Axis Cross-Section — Dual-Barrier 5 m Waterproofing &amp; Rigid M2.5 Pressure Columns</text>')
    out.append('<text x="24" y="50" class="s">4 continuous rigid M2.5 standoff columns pass through Ø2.7 mm PCB holes from CNC Al rear lid directly into blind M2.5 taps on the Al datum plate behind TX &amp; RX.</text>')

    sc = 15.0  # px/mm along Z (0..50 mm = 750 px)
    zx0, yc = 165.0, 355.0
    shell_h = 168.0
    bay_hh = 114.0
    pkt_hh = 132.0

    # Left: River Water pressure block
    out.append(f'<rect x="20" y="{yc-shell_h:.1f}" width="128" height="{2*shell_h:.1f}" rx="6" fill="#e0f2fe" stroke="#0284c7" stroke-width="1.3"/>')
    out.append(f'<text x="84" y="{yc-136:.1f}" text-anchor="middle" class="w">RIVER WATER</text>')
    out.append(f'<text x="84" y="{yc-118:.1f}" text-anchor="middle" class="w">5 m = 0.5 bar</text>')
    out.append(f'<text x="84" y="{yc-100:.1f}" text-anchor="middle" class="m">(1.5 bar proof)</text>')
    for ay in (yc - 68, yc - 20, yc + 20, yc + 68):
        out.append(f'<line x1="42" y1="{ay:.1f}" x2="146" y2="{ay:.1f}" stroke="#0284c7" stroke-width="2.4"/>')
        out.append(f'<polygon points="154,{ay:.1f} 142,{ay-5:.1f} 142,{ay+5:.1f}" fill="#0284c7"/>')

    # Outer ASA shell body (Z = 0..44.5 mm)
    out.append(f'<rect x="{zx0:.1f}" y="{yc-shell_h:.1f}" width="{44.5*sc:.1f}" height="{2*shell_h:.1f}" rx="8" fill="#cbd5e1" stroke="#334155" stroke-width="2.2"/>')
    # Dry internal bay cavity (epoxy-lined ASA)
    out.append(f'<rect x="{zx0+5.7*sc:.1f}" y="{yc-bay_hh:.1f}" width="{(44.5-5.7)*sc:.1f}" height="{2*bay_hh:.1f}" fill="#ffffff" stroke="#0ea5e9" stroke-width="2.0"/>')

    # Top (+Y) dry-side thinned 3.0 mm capacitive submersion foil recess (Z = 14..34 mm)
    out.append(f'<rect x="{zx0+14.0*sc:.1f}" y="{yc-shell_h+12:.1f}" width="{20.0*sc:.1f}" height="{shell_h-bay_hh-11:.1f}" fill="#ffffff" stroke="#c2410c" stroke-width="1.4"/>')
    out.append(f'<rect x="{zx0+14.3*sc:.1f}" y="{yc-shell_h+12:.1f}" width="{19.4*sc:.1f}" height="6" fill="#ea580c"/>')

    # Bottom (-Y) blind M8 + 2xM5 fixing port (identical to Side +X port)
    out.append(f'<rect x="{zx0+6.0*sc:.1f}" y="{yc+shell_h:.1f}" width="{34.0*sc:.1f}" height="24" rx="3" fill="#dbe4ee" stroke="#334155" stroke-width="1.8"/>')
    out.append(f'<rect x="{zx0+18.0*sc:.1f}" y="{yc+shell_h-10:.1f}" width="{10.0*sc:.1f}" height="34" fill="#f59e0b" fill-opacity="0.6" stroke="#92400e" stroke-width="1.2"/>')

    # Front cartridge pocket (Z = 0..5.7 mm) + marine PU perimeter seal trough
    out.append(f'<rect x="{zx0:.1f}" y="{yc-pkt_hh:.1f}" width="{5.7*sc:.1f}" height="{2*pkt_hh:.1f}" fill="#e0f2fe" stroke="#0369a1" stroke-width="1.3"/>')
    for py0 in (yc - pkt_hh, yc + pkt_hh - 10):
        out.append(f'<rect x="{zx0+1.0*sc:.1f}" y="{py0:.1f}" width="{4.7*sc:.1f}" height="10" fill="#0284c7" fill-opacity="0.8"/>')

    # Barrier 1: Seamless 1.0 mm Rho-c PU front window (Z = 0..1.0 mm)
    out.append(f'<rect x="{zx0:.1f}" y="{yc-pkt_hh:.1f}" width="{1.0*sc:.1f}" height="{2*pkt_hh:.1f}" fill="#7dd3fc" stroke="#0369a1" stroke-width="1.2"/>')

    # 3.0 mm Al datum plate (Z = 2.7..5.7 mm) seated on 360° ASA ledge
    out.append(f'<rect x="{zx0+2.7*sc:.1f}" y="{yc-pkt_hh+10:.1f}" width="{3.0*sc:.1f}" height="{2*(pkt_hh-10):.1f}" fill="#94a3b8" stroke="#334155" stroke-width="1.3"/>')
    out.append(f'<rect x="{zx0+2.7*sc:.1f}" y="{yc-48:.1f}" width="{3.0*sc:.1f}" height="96" fill="#ffffff" stroke="#475569" stroke-width="1"/>')

    # 64x1 PVDF + 1.6 mm FR-4 RX PCB (Z = 1.0..2.7 mm, overlaps Al plate)
    out.append(f'<rect x="{zx0+1.0*sc:.1f}" y="{yc-68:.1f}" width="{1.7*sc:.1f}" height="136" fill="#34d399" stroke="#065f46" stroke-width="1.3"/>')

    # 4x PZT-4 TX strips in Shore-A 40 soft PU moats + 4 mm syntactic foam backing
    for ty in (yc - 98, yc + 98):
        out.append(f'<rect x="{zx0+1.0*sc:.1f}" y="{ty-16:.1f}" width="{4.7*sc:.1f}" height="32" fill="#fef08a" stroke="#a16207" stroke-width="1"/>')
        out.append(f'<rect x="{zx0+1.1*sc:.1f}" y="{ty-9:.1f}" width="{3.2*sc:.1f}" height="18" fill="#ea580c" stroke="#7c2d12" stroke-width="1.1"/>')
        out.append(f'<rect x="{zx0+4.3*sc:.1f}" y="{ty-13:.1f}" width="{1.4*sc:.1f}" height="26" fill="#fdba74" stroke="#9a3412" stroke-width="0.9"/>')

    # Barrier 2: 1.5 mm solid G10 rear TX pressure-retainer plate (Z = 5.7..7.2 mm)
    out.append(f'<rect x="{zx0+5.7*sc:.1f}" y="{yc-bay_hh+2:.1f}" width="{1.5*sc:.1f}" height="{bay_hh-50:.1f}" fill="#a16207" stroke="#422006" stroke-width="1.2"/>')
    out.append(f'<rect x="{zx0+5.7*sc:.1f}" y="{yc+48:.1f}" width="{1.5*sc:.1f}" height="{bay_hh-50:.1f}" fill="#a16207" stroke="#422006" stroke-width="1.2"/>')

    # 3 Stacked PCBs (with M2.5 through-holes at yc +- 58!)
    pcbs = [
        (9.2, 10.8, 80, "#bbf7d0"),
        (16.5, 18.1, 74, "#fed7aa"),
        (28.0, 29.6, 86, "#bfdbfe"),
    ]
    for z0, z1, hh, fill in pcbs:
        out.append(f'<rect x="{zx0+z0*sc:.1f}" y="{yc-hh:.1f}" width="{(z1-z0)*sc:.1f}" height="{2*hh:.1f}" fill="{fill}" stroke="#1e293b" stroke-width="1.2"/>')

    # Colorlight i9 SOM + 3 mm thermal gap pad to CNC Al lid heatsink boss
    out.append(f'<rect x="{zx0+33.6*sc:.1f}" y="{yc-40:.1f}" width="{5.2*sc:.1f}" height="80" fill="#1d4ed8" fill-opacity="0.25" stroke="#1e3a8a" stroke-width="1.2"/>')
    out.append(f'<rect x="{zx0+38.8*sc:.1f}" y="{yc-34:.1f}" width="{3.7*sc:.1f}" height="68" fill="#fca5a5" stroke="#991b1b" stroke-width="1"/>')

    # Rigid CNC 6061-T6 Al Rear Lid (Z = 44.5..50.0 mm) + heatsink boss
    out.append(f'<rect x="{zx0+44.5*sc:.1f}" y="{yc-shell_h:.1f}" width="{5.5*sc:.1f}" height="{2*shell_h:.1f}" rx="4" fill="#94a3b8" stroke="#1e293b" stroke-width="2"/>')
    out.append(f'<rect x="{zx0+42.5*sc:.1f}" y="{yc-38:.1f}" width="{2.2*sc:.1f}" height="76" fill="#94a3b8" stroke="#1e293b" stroke-width="1.2"/>')

    # Continuous FULL-LENGTH Ø5.0 mm CNC Al pressure posts (Z = 7.2..44.5) passing right through Ø5.6 mm PCB holes!
    for by_px in (yc - 58, yc + 58):
        out.append(f'<rect x="{zx0+7.2*sc:.1f}" y="{by_px-6.0:.1f}" width="{(44.5-7.2)*sc:.1f}" height="12" fill="#64748b" stroke="#0f172a" stroke-width="1.2"/>')
        # Highlight Ø5.6 mm PCB pass-through clearance gaps around the Ø5.0 mm post
        for z0, z1, _, _ in pcbs:
            out.append(f'<rect x="{zx0+z0*sc:.1f}" y="{by_px-8.5:.1f}" width="{(z1-z0)*sc:.1f}" height="2.5" fill="#ffffff"/>')
            out.append(f'<rect x="{zx0+z0*sc:.1f}" y="{by_px+6.0:.1f}" width="{(z1-z0)*sc:.1f}" height="2.5" fill="#ffffff"/>')

    # TX wire routing dashed red lines from Ø3 mm G10 exits (Z=7.2, y=+-98) across open 20.8 mm bay to mimo_tx_4ch!
    for sgn in (-1, +1):
        wy = yc + sgn * 98
        ty = yc + sgn * 72
        out.append(f'<polyline points="{zx0+4.3*sc:.1f},{wy:.1f} {zx0+12.5*sc:.1f},{wy:.1f} {zx0+16.5*sc:.1f},{ty:.1f}" fill="none" stroke="#dc2626" stroke-width="2.0" stroke-dasharray="5 3"/>')

    # Axial 2.50 mm O-ring + 8x M3 screws strictly OUTSIDE O-ring
    ox = zx0 + 44.5 * sc
    for oy in (yc - 132, yc + 132):
        out.append(f'<circle cx="{ox:.1f}" cy="{oy:.1f}" r="6" fill="#0284c7" stroke="#0f172a" stroke-width="1.2"/>')
    for sy in (yc - 152, yc + 152):
        out.append(f'<rect x="{zx0+38.5*sc:.1f}" y="{sy-3.5:.1f}" width="{11.5*sc:.1f}" height="7" fill="#475569" stroke="#0f172a" stroke-width="1"/>')

    # M12 gland + 15 mm potted Cat6 water-block
    out.append(f'<rect x="{zx0+50.0*sc:.1f}" y="{yc+72:.1f}" width="58" height="28" rx="4" fill="#475569" stroke="#0f172a"/>')
    out.append(f'<rect x="{zx0+41.5*sc:.1f}" y="{yc+76:.1f}" width="{8.5*sc:.1f}" height="20" rx="2" fill="#0284c7" fill-opacity="0.75" stroke="#0c4a6e"/>')

    # Clean, spaced TOP callouts (above shell_h, zero collisions!)
    top_y1 = yc - shell_h - 68
    top_y2 = yc - shell_h - 42
    top_y3 = yc - shell_h - 16
    _leader(out, zx0 + 0.5 * sc, yc - pkt_hh + 14, zx0 + 0.5 * sc, top_y1, "1.0 mm Rho-c PU front skin (Barrier 1)", "start", "w")
    _leader(out, zx0 + 4.2 * sc, yc - pkt_hh + 14, zx0 + 18.0 * sc, top_y2, "3.0 mm Al datum plate + 1.5 mm G10 rear TX retainer (Barrier 2)", "start", "d")
    _leader(out, zx0 + 24.0 * sc, yc - shell_h + 12, zx0 + 24.0 * sc, top_y3, "Top (+Y): 3.0 mm thin ASA wall + 20×40 mm Cu foil (PWR-3)", "start", "r")

    # Clean, spaced BOTTOM callouts (below shell_h + bottom port, zero collisions!)
    bot_y1 = yc + shell_h + 50
    bot_y2 = yc + shell_h + 74
    bot_y3 = yc + shell_h + 98
    _leader(out, zx0 + 10.0 * sc, yc + 80, zx0 + 1.0 * sc, bot_y1, "PCBs have Ø5.6 mm clearance holes so Ø5.0 mm Al lid posts pass right through (0 PCB load)", "start", "m")
    _leader(out, zx0 + 23.0 * sc, yc + shell_h + 14, zx0 + 1.0 * sc, bot_y2, "Bottom (-Y) & Side (+X) identical blind M8 female + 2×M5 fixing ports (10-14 mm to bay)", "start", "d")
    _leader(out, zx0 + 12.5 * sc, yc + 98, zx0 + 1.0 * sc, bot_y3, "Red dashed: TX wires exit Ø3 mm G10 holes into wide-open 20.8 mm bay (Z=7.2..28, y=±40)", "start", "r")

    # Dimension line at very bottom (clear of callouts)
    _dim_h(out, zx0, zx0 + 50.0 * sc, 725, "Total Head Depth Z = 50.0 mm (Water Face Z=0.0 -> Rear CNC 6061-T6 Al Lid Z=50.0)")

    # Dedicated Right-Side Color-Swatch Legend Panel (x = 995..1300, zero collision with diagram!)
    lx, ly = 995, 76
    out.append(f'<rect x="{lx}" y="{ly}" width="305" height="645" rx="8" fill="#f8fafc" stroke="#cbd5e1" stroke-width="1.4"/>')
    out.append(f'<text x="{lx+14}" y="{ly+26}" class="t" style="font-size:14px">Cross-Section Legend</text>')

    items = [
        ("#7dd3fc", "#0369a1", "1.0 mm seamless Rho-c PU skin"),
        ("#0284c7", "#0c4a6e", "1.3 mm marine PU trough / O-ring"),
        ("#34d399", "#065f46", "110 µm PVDF + 1.6 mm FR-4 RX"),
        ("#ea580c", "#7c2d12", "4× PZT-4 TX strip (2.6×20 mm)"),
        ("#fef08a", "#a16207", "Shore-A 40 soft PU TX moat"),
        ("#fdba74", "#9a3412", "4.0 mm syntactic foam backing"),
        ("#94a3b8", "#334155", "3.0 mm Al datum / 5.5 mm Al lid"),
        ("#a16207", "#422006", "1.5 mm G10 TX pressure retainer"),
        ("#64748b", "#0f172a", "4× full-length Ø5.0 mm Al lid posts"),
        ("#dc2626", "#7f1d1d", "TX wires in open 20.8 mm bay"),
        ("#bbf7d0", "#1e293b", "2× mimo-rx-32 PCBs (Ø5.6 holes)"),
        ("#fed7aa", "#1e293b", "mimo-tx-4ch PCB (Ø5.6 holes)"),
        ("#bfdbfe", "#1e293b", "mimo-carrier + i9 + thermal pad"),
        ("#cbd5e1", "#334155", "FDM ASA shell (epoxy-lined bay)"),
        ("#475569", "#0f172a", "8× M3 screws (outside O-ring)"),
        ("#0284c7", "#0c4a6e", "M12 gland + 15 mm potted block"),
    ]
    ry = ly + 52
    for fill, stroke, desc in items:
        out.append(f'<rect x="{lx+14}" y="{ry-11}" width="16" height="13" rx="2" fill="{fill}" stroke="{stroke}" stroke-width="1.3"/>')
        out.append(f'<text x="{lx+38}" y="{ry}" class="m">{escape(desc)}</text>')
        ry += 25

    ry += 10
    out.append(f'<line x1="{lx+14}" y1="{ry-14}" x2="{lx+291}" y2="{ry-14}" stroke="#cbd5e1"/>')
    summary = [
        ("Key Seals & Clearances", True),
        ("• O-ring: 2.50 mm, 24% squeeze", False),
        ("• Bay land: >= 2.4 mm all 4 sides", False),
        ("• Rear ASA face: epoxy-lapped flat", False),
        ("• Datum M2.5 taps: 2 mm blind rear", False),
        ("• Top foil wall: 3.0 mm ASA", False),
        ("• Qualification: 0.6/1.5 bar pot", False),
        ("  + 20× cycles + >=100 MΩ @ 500V", False),
    ]
    for txt, is_hdr in summary:
        out.append(f'<text x="{lx+14}" y="{ry}" class="{"d" if is_hdr else "m"}">{escape(txt)}</text>')
        ry += 20

    out.append("</svg>")
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    path = OUT_DIR / "stack-mimo-4x64.svg"
    path.write_text("\n".join(out), encoding="utf-8")
    return path


def main() -> None:
    p1 = build_front_svg()
    p2 = build_stack_svg()
    print(p1.relative_to(Path(__file__).resolve().parents[2]))
    print(p2.relative_to(Path(__file__).resolve().parents[2]))


if __name__ == "__main__":
    main()
