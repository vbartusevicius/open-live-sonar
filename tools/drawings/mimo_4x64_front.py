#!/usr/bin/env python3
"""Engineering drawings for the 4x64 Corner-Symmetric FDM-MIMO acoustic front & Z-stack (ADR-0039).

Generates:
  - build/drawings/mimo-4x64/front-mimo-4x64.svg   (front cartridge geometry, TX/RX coords, virtual aperture)
  - build/drawings/mimo-4x64/stack-mimo-4x64.svg   (Z-axis cross-section: PVDF -> 2x RX -> carrier -> CNC Al lid)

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
        ".t{font-size:16px;font-weight:700}.s{font-size:11px;fill:#444}",
        ".d{font-size:10.5px;fill:#0b4f6c;font-weight:700}.m{font-size:10px;fill:#222}",
        "</style>",
    ]


def _dim_h(out: list[str], x0: float, x1: float, y: float, label: str) -> None:
    out.append(f'<line x1="{x0:.1f}" y1="{y:.1f}" x2="{x1:.1f}" y2="{y:.1f}" stroke="#0b4f6c" stroke-width="1.2"/>')
    out.append(f'<line x1="{x0:.1f}" y1="{y-5:.1f}" x2="{x0:.1f}" y2="{y+5:.1f}" stroke="#0b4f6c" stroke-width="1.2"/>')
    out.append(f'<line x1="{x1:.1f}" y1="{y-5:.1f}" x2="{x1:.1f}" y2="{y+5:.1f}" stroke="#0b4f6c" stroke-width="1.2"/>')
    out.append(f'<text x="{(x0+x1)/2:.1f}" y="{y-4:.1f}" text-anchor="middle" class="d">{label}</text>')


def _dim_v(out: list[str], x: float, y0: float, y1: float, label: str) -> None:
    out.append(f'<line x1="{x:.1f}" y1="{y0:.1f}" x2="{x:.1f}" y2="{y1:.1f}" stroke="#0b4f6c" stroke-width="1.2"/>')
    out.append(f'<line x1="{x-5:.1f}" y1="{y0:.1f}" x2="{x+5:.1f}" y2="{y0:.1f}" stroke="#0b4f6c" stroke-width="1.2"/>')
    out.append(f'<line x1="{x-5:.1f}" y1="{y1:.1f}" x2="{x+5:.1f}" y2="{y1:.1f}" stroke="#0b4f6c" stroke-width="1.2"/>')
    out.append(f'<text x="{x-6:.1f}" y="{(y0+y1)/2+4:.1f}" text-anchor="end" class="d">{label}</text>')


def build_front_svg() -> Path:
    w, h = 1120, 680
    out = _svg_header(w, h, "4x64 Corner-Symmetric FDM-MIMO Acoustic Front (ADR-0039)")
    out.append('<text x="24" y="30" class="t">4×64 Corner-Symmetric Wideband FDM-MIMO Acoustic Front (ADR-0039)</text>')
    out.append('<text x="24" y="48" class="s">Scale 3.5 px/mm · 64×1 110 µm PVDF-on-PCB (95.4×50 mm) + 4× PZT-4 corner TX strips (B_y = 80 mm) + reserved 5th y=0 Vernier TX</text>')

    sc = 3.5
    cx, cy = 410.0, 325.0  # Array origin (0, 0) in SVG px

    # Streamlined ASA shell outer footprint with tapered +-X hydrofoil nosecones
    core_w, core_h = 128.0 * sc, 134.0 * sc
    x0, y0 = cx - core_w / 2, cy - core_h / 2
    nose = 30.0 * sc
    pts = [
        (x0, y0), (x0 + core_w, y0),
        (x0 + core_w + nose, cy - 22 * sc), (x0 + core_w + nose, cy + 22 * sc),
        (x0 + core_w, y0 + core_h), (x0, y0 + core_h),
        (x0 - nose, cy + 22 * sc), (x0 - nose, cy - 22 * sc),
    ]
    p_str = " ".join(f"{x:.1f},{y:.1f}" for x, y in pts)
    out.append(f'<polygon points="{p_str}" fill="#eef3f7" stroke="#2c3e50" stroke-width="2"/>')

    # Laser-cut 3 mm datum carrier plate (118 x 108 mm)
    dp_w, dp_h = 118.0 * sc, 108.0 * sc
    out.append(f'<rect x="{cx-dp_w/2:.1f}" y="{cy-dp_h/2:.1f}" width="{dp_w:.1f}" height="{dp_h:.1f}" rx="12" fill="#d8e2ea" stroke="#4a6073" stroke-width="1.5"/>')

    # 64x1 PVDF-on-PCB RX plate (95.36 x 50.0 mm active, 101.4 x 56.0 mm PCB)
    pcb_w, pcb_h = 101.4 * sc, 56.0 * sc
    out.append(f'<rect x="{cx-pcb_w/2:.1f}" y="{cy-pcb_h/2:.1f}" width="{pcb_w:.1f}" height="{pcb_h:.1f}" rx="4" fill="#c7e8d8" stroke="#166b4c" stroke-width="1.5"/>')
    act_w, act_h = 95.36 * sc, 50.0 * sc
    out.append(f'<rect x="{cx-act_w/2:.1f}" y="{cy-act_h/2:.1f}" width="{act_w:.1f}" height="{act_h:.1f}" fill="#dff4ea" stroke="#166b4c" stroke-width="1" stroke-dasharray="4 3"/>')
    for k in range(0, 64, 2):
        xk = cx + (k - 31.5) * 1.49 * sc
        out.append(f'<line x1="{xk:.1f}" y1="{cy-act_h/2:.1f}" x2="{xk:.1f}" y2="{cy+act_h/2:.1f}" stroke="#2f8f6a" stroke-width="0.6" opacity="0.65"/>')
    out.append(f'<text x="{cx:.1f}" y="{cy-6:.1f}" text-anchor="middle" class="d">64×1 110 µm PVDF-on-PCB RX</text>')
    out.append(f'<text x="{cx:.1f}" y="{cy+10:.1f}" text-anchor="middle" class="m">95.36 × 50.0 mm · 1.49 mm pitch · ~2.4–3.2° vertical slab</text>')

    # 4 corner-symmetric PZT-4 TX strips (+5 mm soft-PU decoupling moats)
    txs = [
        ("TX_TL", -47.68, +40.0, "400–495 kHz", "#d95f02"),
        ("TX_BL", -47.68, -40.0, "700–795 kHz", "#e7298a"),
        ("TX_BR", +47.68, -40.0, "500–595 kHz", "#7570b3"),
        ("TX_TR", +47.68, +40.0, "600–695 kHz", "#1b9e77"),
    ]
    for name, tx_x, tx_y, band, col in txs:
        sx, sy = cx + tx_x * sc, cy - tx_y * sc
        # Soft-PU decoupling moat pocket (12 x 26 mm)
        mw, mh = 12.0 * sc, 26.0 * sc
        out.append(f'<rect x="{sx-mw/2:.1f}" y="{sy-mh/2:.1f}" width="{mw:.1f}" height="{mh:.1f}" rx="4" fill="#fff3cd" stroke="#b38600" stroke-width="1" stroke-dasharray="3 2"/>')
        # Active PZT-4 ceramic strip (2.5 x 20 mm)
        tw, th = 2.6 * sc, 20.0 * sc
        out.append(f'<rect x="{sx-tw/2:.1f}" y="{sy-th/2:.1f}" width="{tw:.1f}" height="{th:.1f}" fill="{col}" stroke="#111" stroke-width="1"/>')
        off_x = -26 if tx_x < 0 else 26
        anc = "end" if tx_x < 0 else "start"
        out.append(f'<text x="{sx+off_x:.1f}" y="{sy-4:.1f}" text-anchor="{anc}" class="d" fill="{col}">{name} ({band})</text>')
        out.append(f'<text x="{sx+off_x:.1f}" y="{sy+10:.1f}" text-anchor="{anc}" class="m">x={tx_x:+.2f}, y={tx_y:+.1f} mm</text>')

    # Reserved 5th Vernier TX pocket at x = +52.0, y = 0.0
    vx, vy = cx + 52.0 * sc, cy
    out.append(f'<rect x="{vx-4.5*sc:.1f}" y="{vy-11*sc:.1f}" width="{9*sc:.1f}" height="{22*sc:.1f}" rx="3" fill="none" stroke="#666" stroke-width="1.2" stroke-dasharray="4 3"/>')
    out.append(f'<text x="{vx+6*sc:.1f}" y="{vy-2:.1f}" class="m">TX_V0 (Reserved)</text>')
    out.append(f'<text x="{vx+6*sc:.1f}" y="{vy+10:.1f}" class="m">y=0 Vernier (+52mm)</text>')

    # Key dimensions
    _dim_h(out, cx - 47.68 * sc, cx + 47.68 * sc, cy - dp_h / 2 - 22, "TX X-span = 95.36 mm (±47.68 mm = ±32d -> 128 virtual ch)")
    _dim_h(out, x0 - nose, x0 + core_w + nose, cy + core_h / 2 + 26, "Streamlined ASA Hydrofoil Shell: 188 mm tip-to-tip (128 mm core)")
    _dim_v(out, cx - dp_w / 2 - 24, cy - 40.0 * sc, cy + 40.0 * sc, "B_y = 80.0 mm")
    _dim_v(out, x0 - nose - 18, y0, y0 + core_h, "134.0 mm")

    # Right panel: Left/Right balanced frequency table & virtual aperture diagram
    rx_p = 770
    out.append(f'<rect x="{rx_p}" y="80" width="325" height="520" rx="8" fill="#f8fafc" stroke="#cbd5e1"/>')
    notes = [
        ("L/R Frequency-Balanced Band Plan", True),
        ("Left mean  = (447.5 + 747.5)/2 = 597.5 kHz", False),
        ("Right mean = (547.5 + 647.5)/2 = 597.5 kHz", False),
        ("Removes x=0 spatial-freq jump -> -31.1 dB PSL!", False),
        ("", False),
        ("Synthesized 128-Element Virtual Array", True),
        ("Virtual width: 190.7 mm (128 @ 1.49 mm)", False),
        ("-3 dB BW @ 4 C: 0.70 deg Uniform / 1.10 deg Hann", False),
        ("Range detail (95 kHz CHIRP): 0.68 cm (-3 dB)", False),
        ("3-D Depth (B_y=80 mm, 20 m): sigma_z = 0.28-0.68 cm", False),
        ("Forward L/R crosshair: +-0.3-0.7 cm @ 20 m", False),
        ("Unwrapped velocity: +-1.50 m/s (sigma_v 0.3 mm/s)", False),
        ("", False),
        ("Zero-RFQ Acoustic Stack", True),
        ("RX: 110 um TE PVDF on JLCPCB FR4 (~EUR 40)", False),
        ("TX: 4x Steminc/Yuhai PZT-4 strips (~EUR 100)", False),
        ("Moat: 5 mm Shore-A 40 PU (>50 dB isolation)", False),
        ("Backing: 4 mm syntactic glass-microsphere PU", False),
        ("Window: 1.0 mm continuous Rho-c soft PU", False),
        ("", False),
        ("Electronics (0 BGA, 0 LVDS, 4-layer JLCPCB)", True),
        ("2x mimo-rx-32: 16x OPA2810 + 32x ADS7046", False),
        ("  + 1-bit +20/+40 dB stepped analog TGC", False),
        ("1x mimo-tx-4ch: 4x(+1) MD1213 + TC6320", False),
        ("1x mimo-carrier: Colorlight i9 ECP5 + GbE", False),
        ("  fs=2.40 MSPS -> fs/4 DDC -> 480 kSPS (77.7% 1G)", False),
    ]
    yy = 106
    for txt, is_hdr in notes:
        if txt:
            cls = "d" if is_hdr else "m"
            out.append(f'<text x="{rx_p+14}" y="{yy}" class="{cls}">{escape(txt)}</text>')
        yy += 19

    out.append("</svg>")
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    path = OUT_DIR / "front-mimo-4x64.svg"
    path.write_text("\n".join(out), encoding="utf-8")
    return path


def build_stack_svg() -> Path:
    w, h = 980, 440
    out = _svg_header(w, h, "4x64 FDM-MIMO Z-Axis Cross-Section & Cooling Stack (ADR-0039)")
    out.append('<text x="24" y="30" class="t">4×64 Corner-Symmetric FDM-MIMO Z-Axis Cross-Section (Hybrid ASA + CNC 6061-T6 Al Lid)</text>')
    out.append('<text x="24" y="48" class="s">Z = 0.0 mm water face -> Z = 50.0 mm rear CNC aluminum cooling lid (dissipates 8-15 W into 4 C river water)</text>')

    sc = 14.0  # px per mm along Z
    zx0, yc = 90.0, 230.0
    layers = [
        (0.0, 1.0, 110, "#bfe8ff", "1.0 mm Rho-c PU Window"),
        (1.0, 2.7, 98, "#8fd6b4", "110 µm PVDF + 1.6 mm RX Pad PCB"),
        (2.7, 5.7, 116, "#b8c7d4", "3.0 mm Datum Plate + 4 mm Backing"),
        (6.7, 13.5, 98, "#d5e8d4", "2× mimo-rx-32 (4L, ADS7046 + OPA2810)"),
        (15.5, 25.5, 96, "#ffe6cc", "mimo-tx-4ch (4× MD1213 + TC6320, ±100V)"),
        (27.5, 41.5, 102, "#dae8fc", "mimo-carrier + Colorlight i9 ECP5"),
        (41.5, 44.5, 76, "#f8cecc", "3.0 mm 5 W/mK Thermal Pad"),
        (44.5, 50.0, 126, "#a8b4c0", "Flat CNC 6061-T6 Al Cooling Lid + Axial O-Ring"),
    ]
    # Outer ASA shell walls (top & bottom)
    out.append(f'<rect x="{zx0:.1f}" y="{yc-145:.1f}" width="{45.0*sc:.1f}" height="290" rx="8" fill="#f1f5f9" stroke="#334155" stroke-width="2.5"/>')
    for z0, z1, hh, fill, lbl in layers:
        x0 = zx0 + z0 * sc
        ww = (z1 - z0) * sc
        out.append(f'<rect x="{x0:.1f}" y="{yc-hh:.1f}" width="{ww:.1f}" height="{2*hh:.1f}" fill="{fill}" stroke="#333" stroke-width="1"/>')
        lx = x0 + ww / 2
        ly = yc - hh - 10 if int(z0) % 2 == 0 else yc + hh + 16
        out.append(f'<text x="{lx:.1f}" y="{ly:.1f}" text-anchor="middle" class="m">{escape(lbl)}</text>')

    # Axial 2.5 mm face O-ring dots at Z = 44.5 mm
    ox = zx0 + 44.5 * sc
    for oy in (yc - 134, yc + 134):
        out.append(f'<circle cx="{ox:.1f}" cy="{oy:.1f}" r="5.5" fill="#111"/>')
    out.append(f'<text x="{ox+12:.1f}" y="{yc-130:.1f}" class="d">2.5 mm Axial O-Ring (IP68 5 m)</text>')

    # M12x1.5 OBO VM12+ Cat6 FTP gland on rear Al lid
    gx = zx0 + 50.0 * sc
    out.append(f'<rect x="{gx:.1f}" y="{yc-20:.1f}" width="70" height="40" rx="4" fill="#64748b" stroke="#1e293b"/>')
    out.append(f'<text x="{gx+35:.1f}" y="{yc+4:.1f}" text-anchor="middle" class="m" fill="#fff">M12 Cat6</text>')

    _dim_h(out, zx0, zx0 + 50.0 * sc, yc + 175, "Total Head Depth Z = 50.0 mm (Water Face -> Rear CNC Al Lid)")
    out.append("</svg>")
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
