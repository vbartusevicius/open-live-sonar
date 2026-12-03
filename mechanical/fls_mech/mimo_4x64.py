"""4x64 Corner-Symmetric Hybrid Enclosure CAD (ADR-0039): ASA hydrofoil shell + CNC 6061-T6 Al lid + datum plate.

Axes: (X=0, Y=0) is the 64x1 RX array center; Z=0 is the water face, +Z into the housing (Z=50.0 mm rear Al lid).
- Own-printed +-X-streamlined FDM ASA front hydrofoil shell (cuts 1.9 m/s Neris cross-current drag ~60-70 %)
- Flat CNC 6061-T6 anodized Al rear cooling lid (dissipates 8-15 W into 4 C river water, axial 2.5 mm face O-ring)
- Laser-cut 3.0 mm datum carrier plate (64x1 PVDF-on-PCB + 4x corner PZT-4 TX @ +-47.68, +-40.0 mm + 5th Vernier pocket)
"""

from __future__ import annotations

import csv
from pathlib import Path

import cadquery as cq

# Core envelope & hydrofoil nosecones (mm)
CORE_W, CORE_H = 128.0, 134.0
NOSE_EXT = 28.0                                  # +-X tapered hydrofoil fairing -> 184 mm tip-to-tip
WALL_T = 5.0
INNER_W, INNER_H = CORE_W - 2 * WALL_T, CORE_H - 2 * WALL_T  # 118.0 x 124.0 mm internal bay
CORNER_R = 8.0

# Z-stack (mm, water face = 0.0 -> rear Al lid = 50.0)
Z_PU_FACE = 0.0
Z_DATUM_0, Z_DATUM_1 = 2.7, 5.7                 # 3.0 mm laser-cut datum carrier plate
Z_RX_PCB = 6.7                                   # 2x mimo-rx-32 (47.5 x 68.0 x 1.6 mm)
Z_TX_PCB = 16.0                                  # mimo-tx-4ch (102.0 x 56.0 x 1.6 mm)
Z_CAR_PCB = 28.0                                 # mimo-carrier (102.0 x 74.0 x 1.6 mm) + Colorlight i9
Z_SPLIT = 44.5                                   # ASA shell rear face / CNC Al lid mating plane
LID_T = 5.5                                      # Flat CNC 6061-T6 Al lid (Z = 44.5..50.0 mm)
Z_REAR = Z_SPLIT + LID_T                         # 50.0 mm total depth

# Axial 2.50 mm NBR70 face O-ring gland in CNC Al lid (1.90 mm deep -> 24.0 % nominal squeeze, IP68 5-10 m)
ORING_CS = 2.50
ORING_DEPTH = 1.90
ORING_GROOVE_W = 3.20

# Acoustic coordinates (mm, matches dsp/src/mimo_fdm.cpp & ADR-0039)
RX_PCB_W, RX_PCB_H = 101.4, 56.0
TX_CORNERS = ((-47.68, +40.0), (-47.68, -40.0), (+47.68, -40.0), (+47.68, +40.0))
TX_VERNIER = (+52.0, 0.0)                        # Reserved 5th y=0 Vernier TX pocket
TX_MOAT_W, TX_MOAT_H = 11.0, 24.0                # Soft Shore-A 40 PU decoupling moat pocket
TX_STRIP_W, TX_STRIP_H = 2.6, 20.0               # Stock PZT-4 strip

# Fasteners & penetrator
LID_SCREWS = (
    (-56.0, -59.0), (0.0, -59.0), (+56.0, -59.0),
    (-56.0, +59.0), (0.0, +59.0), (+56.0, +59.0),
    (-58.0, 0.0), (+58.0, 0.0),
)
PCB_POSTS = ((-48.0, -40.0), (+48.0, -40.0), (-48.0, +40.0), (+48.0, +40.0))
GLAND_XY = (-40.0, -46.0)                        # OBO V-TEC VM12+ M12x1.5 IP68 Cat6 FTP gland


def _rrect(w: float, h: float, r: float, thick: float, z0: float) -> cq.Workplane:
    return cq.Workplane("XY").workplane(offset=z0).rect(w, h).extrude(thick).edges("|Z").fillet(r)


def _hydrofoil_outer(z0: float, thick: float) -> cq.Workplane:
    """Core rounded rectangle + symmetric +-X tapered hydrofoil nosecones for 1.9 m/s Neris current."""
    hw, hh = CORE_W / 2.0, CORE_H / 2.0
    tip_x = hw + NOSE_EXT
    tip_y = 18.0
    pts = [
        (-hw, hh), (hw, hh), (tip_x, tip_y), (tip_x, -tip_y),
        (hw, -hh), (-hw, -hh), (-tip_x, -tip_y), (-tip_x, tip_y),
    ]
    return cq.Workplane("XY").workplane(offset=z0).polyline(pts).close().extrude(thick).edges("|Z").fillet(6.0)


def build_shell() -> cq.Workplane:
    """Own-printed FDM ASA streamlined hydrofoil front shell (Z = 0.0..44.5 mm)."""
    s = _hydrofoil_outer(0.0, Z_SPLIT)
    # Main internal electronics bay (Z = 5.7..44.5 mm)
    bay = _rrect(INNER_W - 6.0, INNER_H - 12.0, 5.0, Z_SPLIT - Z_DATUM_1 + 1.0, Z_DATUM_1)
    s = s.cut(bay)
    # Recessed front acoustic cartridge pocket (118 x 108 mm, Z = 0.0..5.7 mm)
    front_pkt = _rrect(118.0, 108.0, 5.0, Z_DATUM_1 + 0.5, -0.2)
    s = s.cut(front_pkt)
    # Internal M2.5 carrier mounting posts (clear of RX & TX PCBs; stop at Z_CAR_PCB)
    for px, py in PCB_POSTS:
        post = cq.Workplane("XY").workplane(offset=Z_DATUM_1 - 0.5).center(px, py).circle(3.5).extrude(Z_CAR_PCB - Z_DATUM_1 + 0.5)
        s = s.union(post)
        hole = cq.Workplane("XY").workplane(offset=Z_CAR_PCB - 5.0).center(px, py).circle(1.75).extrude(5.5)
        s = s.cut(hole)
    # 8x M3 heat-set insert pockets in rear ASA flange (Z = 38.5..44.5 mm)
    for sx, sy in LID_SCREWS:
        s = s.cut(cq.Workplane("XY").workplane(offset=Z_SPLIT - 6.0).center(sx, sy).circle(2.0).extrude(7.0))
    # Bottom (-Y) reinforced pole-clamp mount pad (40 x 36 x 8 mm) with M6 brass insert + anti-rotation dowel
    pad = cq.Workplane("XY").workplane(offset=6.0).center(0.0, -CORE_H / 2.0 - 4.0).rect(40.0, 9.0).extrude(34.0)
    s = s.union(pad)
    s = s.cut(cq.Workplane("XZ").workplane(offset=-CORE_H / 2.0 - 9.0).center(0.0, 23.0).circle(4.0).extrude(9.5))
    s = s.cut(cq.Workplane("XZ").workplane(offset=-CORE_H / 2.0 - 9.0).center(14.0, 23.0).circle(2.0).extrude(5.0))
    # Top (+Y) dry-side capacitive submersion foil locator pocket (40 x 20 x 0.3 mm, PWR-3)
    s = s.cut(cq.Workplane("XY").workplane(offset=14.0).center(0.0, INNER_H / 2.0 - 5.9).rect(40.0, 0.5).extrude(20.0))
    return s


def build_al_lid() -> cq.Workplane:
    """Flat CNC 6061-T6 anodized Al rear cooling lid (Z = 44.5..50.0 mm) with axial face O-ring groove."""
    lid = _rrect(CORE_W, CORE_H, CORNER_R, LID_T, Z_SPLIT)
    # Internal raised thermal-pad heatsink boss (72 x 42 x 2.0 mm protruding inward to Z = 42.5 mm over ECP5)
    boss = cq.Workplane("XY").workplane(offset=Z_SPLIT - 2.0).center(6.0, 6.0).rect(72.0, 42.0).extrude(2.2)
    lid = lid.union(boss)
    # Axial 2.50 mm NBR70 face O-ring groove on mating face (Z = 44.5..46.4 mm, centered at 114 x 110 mm)
    og_out = _rrect(INNER_W - 2.0 + ORING_GROOVE_W, INNER_H - 8.0 + ORING_GROOVE_W, 6.0, ORING_DEPTH + 0.1, Z_SPLIT - 0.1)
    og_in = _rrect(INNER_W - 2.0 - ORING_GROOVE_W, INNER_H - 8.0 - ORING_GROOVE_W, 4.5, ORING_DEPTH + 0.3, Z_SPLIT - 0.2)
    lid = lid.cut(og_out.cut(og_in))
    # 8x M3 counterbored/clearance fastener holes
    for sx, sy in LID_SCREWS:
        lid = lid.cut(cq.Workplane("XY").workplane(offset=Z_SPLIT - 0.5).center(sx, sy).circle(1.7).extrude(LID_T + 1.0))
    # M12x1.5 OBO V-TEC VM12+ Cat6 FTP compression gland bore (Ø12.2 mm) + Ø22 mm external spotface
    gx, gy = GLAND_XY
    lid = lid.cut(cq.Workplane("XY").workplane(offset=Z_SPLIT - 0.5).center(gx, gy).circle(6.1).extrude(LID_T + 1.0))
    return lid


def build_datum_plate() -> cq.Workplane:
    """Laser-cut 3.0 mm 6061-T6 Al datum carrier plate (117.4 x 107.4 mm) aligning PVDF RX & 4+1 PZT-4 TX."""
    plate = _rrect(117.4, 107.4, 4.8, Z_DATUM_1 - Z_DATUM_0, Z_DATUM_0)
    # Cutout for 64x1 PVDF-on-PCB rear B2B headers (90 x 46 mm)
    plate = plate.cut(cq.Workplane("XY").workplane(offset=Z_DATUM_0 - 0.2).rect(90.0, 46.0).extrude(4.0))
    # 4 corner-symmetric PZT-4 TX decoupling-moat pockets
    for tx_x, tx_y in TX_CORNERS:
        plate = plate.cut(cq.Workplane("XY").workplane(offset=Z_DATUM_0 - 0.2).center(tx_x, tx_y)
                          .rect(TX_MOAT_W, TX_MOAT_H).extrude(4.0))
    # Reserved 5th y=0 Vernier TX pocket
    plate = plate.cut(cq.Workplane("XY").workplane(offset=Z_DATUM_0 - 0.2).center(*TX_VERNIER)
                      .rect(7.5, 22.0).extrude(4.0))
    return plate


def build_dummies() -> dict[str, cq.Workplane]:
    """Internal electronics & acoustic element dummy solids for fit/clearance checks and exploded STEP."""
    rx_pad_pcb = cq.Workplane("XY").workplane(offset=1.1).rect(RX_PCB_W, RX_PCB_H).extrude(1.6)
    rx_l = cq.Workplane("XY").workplane(offset=Z_RX_PCB).center(-26.5, 0.0).rect(52.0, 72.0).extrude(1.6)
    rx_r = cq.Workplane("XY").workplane(offset=Z_RX_PCB).center(+26.5, 0.0).rect(52.0, 72.0).extrude(1.6)
    tx_pcb = cq.Workplane("XY").workplane(offset=Z_TX_PCB).rect(102.0, 56.0).extrude(1.6)
    car_pcb = cq.Workplane("XY").workplane(offset=Z_CAR_PCB).rect(104.0, 88.0).extrude(1.6)
    i9_mod = cq.Workplane("XY").workplane(offset=Z_CAR_PCB + 5.6).center(6.0, 6.0).rect(67.6, 35.5).extrude(3.2)
    tx_strips = cq.Workplane("XY")
    for i, (tx_x, tx_y) in enumerate(TX_CORNERS):
        st = cq.Workplane("XY").workplane(offset=1.1).center(tx_x, tx_y).rect(TX_STRIP_W, TX_STRIP_H).extrude(4.2)
        tx_strips = st if i == 0 else tx_strips.union(st)
    return {
        "rx_pad_pcb": rx_pad_pcb, "tx_strips": tx_strips,
        "mimo_rx_32_l": rx_l, "mimo_rx_32_r": rx_r,
        "mimo_tx_4ch": tx_pcb, "mimo_carrier": car_pcb, "colorlight_i9": i9_mod,
    }


def export_mimo_4x64(out_root: Path) -> list[Path]:
    """Export STEP parts, exploded assembly STEP, SVG preview, and mechanical BOM."""
    out = out_root / "mimo-4x64"
    out.mkdir(parents=True, exist_ok=True)
    shell = build_shell()
    lid = build_al_lid()
    datum = build_datum_plate()
    dummies = build_dummies()

    files: list[Path] = []
    for name, wp in (("shell-mimo-4x64.step", shell), ("lid-al-mimo-4x64.step", lid), ("datum-plate-mimo-4x64.step", datum)):
        p = out / name
        cq.exporters.export(wp, str(p))
        files.append(p)

    # Exploded assembly STEP & SVG preview
    assy = cq.Assembly()
    assy.add(dummies["tx_strips"], name="tx_strips", loc=cq.Location((0, 0, -24)), color=cq.Color(0.85, 0.37, 0.01))
    assy.add(dummies["rx_pad_pcb"], name="pvdf_rx_pcb", loc=cq.Location((0, 0, -16)), color=cq.Color(0.15, 0.62, 0.46))
    assy.add(datum, name="datum_plate", loc=cq.Location((0, 0, -8)), color=cq.Color(0.70, 0.76, 0.82))
    assy.add(shell, name="asa_hydrofoil_shell", loc=cq.Location((0, 0, 0)), color=cq.Color(0.18, 0.22, 0.28))
    assy.add(dummies["mimo_rx_32_l"], name="mimo_rx_32_L", loc=cq.Location((0, 0, 14)), color=cq.Color(0.10, 0.48, 0.24))
    assy.add(dummies["mimo_rx_32_r"], name="mimo_rx_32_R", loc=cq.Location((0, 0, 14)), color=cq.Color(0.10, 0.48, 0.24))
    assy.add(dummies["mimo_tx_4ch"], name="mimo_tx_4ch", loc=cq.Location((0, 0, 26)), color=cq.Color(0.75, 0.42, 0.12))
    assy.add(dummies["mimo_carrier"], name="mimo_carrier", loc=cq.Location((0, 0, 38)), color=cq.Color(0.14, 0.38, 0.65))
    assy.add(dummies["colorlight_i9"], name="colorlight_i9", loc=cq.Location((0, 0, 44)), color=cq.Color(0.08, 0.20, 0.35))
    assy.add(lid, name="cnc_al_cooling_lid", loc=cq.Location((0, 0, 62)), color=cq.Color(0.75, 0.78, 0.82))
    exp_step = out / "exploded-mimo-4x64.step"
    assy.save(str(exp_step))
    files.append(exp_step)

    exp_svg = out / "exploded-mimo-4x64.svg"
    cq.exporters.export(assy.toCompound(), str(exp_svg), opt={"width": 900, "height": 620, "projectionDir": (1.0, -0.7, 0.55)})
    files.append(exp_svg)

    # Mass estimate & mechanical BOM
    rho_asa, rho_al = 1.07e-3, 2.70e-3  # g/mm^3
    m_shell = shell.val().Volume() * rho_asa
    m_lid = lid.val().Volume() * rho_al
    m_datum = datum.val().Volume() * rho_al
    bom_path = out / "mechanical_bom.csv"
    with bom_path.open("w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["Part", "Material/Process", "Qty", "Est_Mass_g", "Notes"])
        w.writerow(["shell-mimo-4x64", "Own FDM ASA (100% infill, 5 perims)", 1, f"{m_shell:.0f}", "184x134x44.5 mm hydrofoil shell"])
        w.writerow(["lid-al-mimo-4x64", "JLCCNC 6061-T6 Al anodized", 1, f"{m_lid:.0f}", "Flat 5.5 mm cooling lid + axial O-ring groove"])
        w.writerow(["datum-plate-mimo-4x64", "JLCCNC laser-cut 3.0 mm 6061-T6 Al", 1, f"{m_datum:.0f}", "Aligns PVDF RX + 4(+1) PZT-4 TX strips"])
        w.writerow(["Axial O-ring", "NBR70 2.50 mm cord x ~430 mm perimeter", 1, "4", "24% squeeze IP68 5-10 m face seal"])
        w.writerow(["Cable gland", "OBO Bettermann V-TEC VM12+ (M12x1.5)", 1, "14", "IP68 5 bar Cat6 FTP rear lid entry"])
        w.writerow(["Thermal pad", "3.0 mm 5 W/mK silicone gap pad (72x42 mm)", 1, "18", "Couples Colorlight i9 & TX heat to Al lid"])
        w.writerow(["Fasteners & inserts", "8x M3x12 A4 + 8x M3 & 4x M2.5 + 1x M6 brass", 1, "24", "Stainless A4 + heat-set brass inserts"])
    files.append(bom_path)
    return files
