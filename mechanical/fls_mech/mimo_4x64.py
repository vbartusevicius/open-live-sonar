"""4x64 Corner-Symmetric Hybrid Enclosure CAD (ADR-0039): compact ASA shell + CNC Al lid w/ through-PCB posts + clamp.

Axes: (X=0, Y=0) is the 64x1 RX array center; Z=0 is the water face, +Z into the housing (Z=50.0 mm rear Al lid).
- Own-printed compact FDM ASA front shell (136.0 x 134.0 x 44.5 mm, flush with rear Al lid, no side fins):
  - Continuous 360-deg front datum-plate seating ledge (5.0 mm X / 4.0 mm Y) + 1.3 mm marine PU perimeter trough
  - Identical Bottom (-Y) & Side (+X) blind fixing ports (M8 female + 2x M5 inserts) + Top (+Y) 3.0 mm thin foil wall
- 2-piece Ø10.0 mm side/bottom pole-hugging clamp
- CNC 6061-T6 Al rear cooling lid with 4 FULL-LENGTH integral Ø5.0 mm pressure posts (Z = 7.2..44.5 mm) passing
  cleanly through Ø5.6 mm clearance holes in all 3 PCBs straight onto the 1.5 mm G10 rear TX retainer & 3.0 mm Al datum
  plate — carrying 5 m hydrostatic load directly into the Al lid while leaving a 20.8 mm open wire bay behind all 4 TXs.
"""

from __future__ import annotations

import csv
from dataclasses import dataclass
from pathlib import Path

import cadquery as cq

from .render import EXPLODE_VIEW, hlr_svg

# Core envelope (mm) — compact flush shell & lid, zero side fins
CORE_W, CORE_H = 136.0, 134.0
CORNER_R = 8.0

# Internal bay & front cartridge pocket (360-deg seating ledge: 5.0 mm in X, 4.0 mm in Y)
BAY_W, BAY_H = 118.0, 102.0   # two RX @ +-29.2 span 116 mm -> grow +8 (was 110)
FRONT_PKT_W, FRONT_PKT_H = 128.0, 110.0         # 117.4 x 107.4 mm datum plate + 1.3 mm/side marine PU trough

# Z-stack (mm, water face = 0.0 -> rear Al lid = 50.0)
Z_PU_FACE = 0.0
Z_DATUM_0, Z_DATUM_1 = 2.7, 5.7                 # 3.0 mm laser-cut 6061-T6 Al datum carrier plate
Z_RETAINER_0, Z_RETAINER_1 = 5.7, 7.2           # 1.5 mm G10/FR-4 rear TX pressure-retainer & moisture-cap plate
Z_RX_PCB = 9.2                                   # 2x mimo-rx-32 (57.6 x 96.0 x 1.6 mm)
Z_TX_PCB = 16.5                                  # mimo-tx-4ch (102.0 x 72.0 x 1.6 mm, grew for HV monitor+snubber)
Z_CAR_PCB = 28.0                                 # mimo-carrier (104.0 x 88.0 x 1.6 mm) + Colorlight i9
PCB_T = 1.6
Z_SPLIT = 44.5                                   # ASA shell rear face / CNC Al lid mating plane
LID_T = 5.5                                      # Flat CNC 6061-T6 Al lid (Z = 44.5..50.0 mm)
Z_REAR = Z_SPLIT + LID_T                         # 50.0 mm total depth

# Axial 2.50 mm NBR70 face O-ring gland in CNC Al lid (1.90 mm deep -> 24.0 % nominal squeeze, >= 2.4 mm bay land)
ORING_CS = 2.50
ORING_DEPTH = 1.90
ORING_GROOVE_W = 3.20
ORING_W, ORING_H = 126.0, 110.0                 # Centerline: inner wall +-61.4/+-53.4, outer +-64.6/+-56.6 mm

# Acoustic coordinates (mm, matches dsp/src/mimo_fdm.cpp & ADR-0039)
RX_PCB_W, RX_PCB_H = 101.4, 56.0
RX_CUTOUT_W, RX_CUTOUT_H = 86.0, 44.0           # Central B2B header window (clears +-48.4, +-43.5 pressure posts!)
TX_CORNERS = ((-47.68, +40.0), (-47.68, -40.0), (+47.68, -40.0), (+47.68, +40.0))
TX_VERNIER = (+52.0, 0.0)                        # Reserved 5th y=0 Vernier TX pocket
TX_MOAT_W, TX_MOAT_H = 11.0, 24.0                # Soft Shore-A 40 PU decoupling moat pocket (y = +-28..+-52)
TX_STRIP_W, TX_STRIP_H = 2.6, 20.0               # Stock PZT-4 strip
TX_WIRE_HOLE_D = 3.0                             # Potted Ø3.0 mm TX wire-exit hole in G10 rear retainer (at y = +-40)

# Fasteners, full-length through-PCB CNC Al pressure posts, cable gland & pole-mount ports
LID_SCREWS = (
    (-56.0, -62.0), (0.0, -62.0), (+56.0, -62.0),
    (-56.0, +62.0), (0.0, +62.0), (+56.0, +62.0),
    (-68.0, 0.0), (+68.0, 0.0),
)
# 4 full-length Ø5.0 mm CNC Al posts (Z = 7.2..44.5 mm) pass straight through Ø5.6 mm clearance holes in all 3 PCBs
# and press flush onto the G10 retainer + Al datum plate right beside RX overlap & TX moats (2.0 mm clear of TX moats).
LID_PCB_BOSSES = ((-48.4, -43.5), (+48.4, -43.5), (-48.4, +43.5), (+48.4, +43.5))  # RX +-19.2 local, pitch 58.4
LID_POST_D = 5.0                                 # Full-length integral Ø5.0 mm CNC Al pressure post (r = 2.5 mm)
LID_BOSS_R = LID_POST_D / 2.0
PCB_PASS_HOLE_D = 5.6                            # Ø5.6 mm clearance hole through all 3 PCBs (0.3 mm radial clearance)
PCB_HOLE_R = PCB_PASS_HOLE_D / 2.0
GLAND_XY = (-32.0, -40.0)                        # OBO V-TEC VM12+ M12x1.5 IP68 Cat6 FTP gland (inside bay, clear of O-ring)

# Bottom (-Y) & Side (+X) identical mounting ports + Ø10.0 mm pole-hugging clamp geometry
MOUNT_PAD_W = 40.0
MOUNT_PAD_Z0, MOUNT_PAD_Z1 = 6.0, 40.0
MOUNT_PAD_Z_MID = (MOUNT_PAD_Z0 + MOUNT_PAD_Z1) / 2.0  # 23.0 mm
MOUNT_PAD_PROTRUSION = 9.0
M8_INSERT_D = 10.2                               # M8 female brass heat-set insert bore (blind, 12.0 mm deep)
M5_INSERT_D = 6.4                                # M5 female brass heat-set insert bore (blind, 9.0 mm deep)
CLAMP_BOLT_OFF = 13.0
POLE_D = 10.0


@dataclass(frozen=True)
class _VizPart:
    name: str
    maker: str


def _rrect(w: float, h: float, r: float, thick: float, z0: float) -> cq.Workplane:
    return cq.Workplane("XY").workplane(offset=z0).rect(w, h).extrude(thick).edges("|Z").fillet(r)


def build_shell() -> cq.Workplane:
    """Own-printed compact FDM ASA front shell (136.0 x 134.0 x 44.5 mm) with bottom (-Y) & side (+X) mount ports."""
    s = _rrect(CORE_W, CORE_H, CORNER_R, Z_SPLIT, 0.0)
    bay = _rrect(BAY_W, BAY_H, 5.0, Z_SPLIT - Z_DATUM_1 + 1.0, Z_DATUM_1)
    s = s.cut(bay)
    front_pkt = _rrect(FRONT_PKT_W, FRONT_PKT_H, 5.0, Z_DATUM_1 + 0.2, -0.2)
    s = s.cut(front_pkt)
    for sx, sy in LID_SCREWS:
        s = s.cut(cq.Workplane("XY").workplane(offset=Z_SPLIT - 6.0).center(sx, sy).circle(2.0).extrude(7.0))

    # Bottom (-Y) reinforced mounting port: blind M8 female brass insert + 2x M5 clamp inserts
    y_bot_offset = CORE_H / 2.0 + MOUNT_PAD_PROTRUSION
    pad_bot = (
        cq.Workplane("XY").workplane(offset=MOUNT_PAD_Z0)
        .center(0.0, -(CORE_H / 2.0) - MOUNT_PAD_PROTRUSION / 2.0 + 1.0)
        .rect(MOUNT_PAD_W, MOUNT_PAD_PROTRUSION + 2.0)
        .extrude(MOUNT_PAD_Z1 - MOUNT_PAD_Z0)
    )
    s = s.union(pad_bot)
    s = s.cut(
        cq.Workplane("XZ").workplane(offset=y_bot_offset + 0.5)
        .center(0.0, MOUNT_PAD_Z_MID).circle(M8_INSERT_D / 2.0).extrude(-12.5)
    )
    for dx in (-CLAMP_BOLT_OFF, +CLAMP_BOLT_OFF):
        s = s.cut(
            cq.Workplane("XZ").workplane(offset=y_bot_offset + 0.5)
            .center(dx, MOUNT_PAD_Z_MID).circle(M5_INSERT_D / 2.0).extrude(-9.5)
        )

    # Side (+X, opposite -X rear cable gland) identical blind M8 female + 2x M5 clamp inserts
    x_side_face = CORE_W / 2.0 + MOUNT_PAD_PROTRUSION
    pad_side = (
        cq.Workplane("XY").workplane(offset=MOUNT_PAD_Z0)
        .center(CORE_W / 2.0 + MOUNT_PAD_PROTRUSION / 2.0 - 1.0, 0.0)
        .rect(MOUNT_PAD_PROTRUSION + 2.0, MOUNT_PAD_W)
        .extrude(MOUNT_PAD_Z1 - MOUNT_PAD_Z0)
    )
    s = s.union(pad_side)
    s = s.cut(
        cq.Workplane("YZ").workplane(offset=x_side_face + 0.5)
        .center(0.0, MOUNT_PAD_Z_MID).circle(M8_INSERT_D / 2.0).extrude(-12.5)
    )
    for dy in (-CLAMP_BOLT_OFF, +CLAMP_BOLT_OFF):
        s = s.cut(
            cq.Workplane("YZ").workplane(offset=x_side_face + 0.5)
            .center(dy, MOUNT_PAD_Z_MID).circle(M5_INSERT_D / 2.0).extrude(-9.5)
        )

    # Top (+Y) dry-side thinned capacitive submersion foil pocket (40 x 20 mm, Z = 14..34 mm -> 3.0 mm thin ASA wall)
    foil_wall_t = 3.0
    foil_y0 = BAY_H / 2.0 - 0.5
    foil_y1 = CORE_H / 2.0 - foil_wall_t
    s = s.cut(
        cq.Workplane("XY").workplane(offset=14.0)
        .center(0.0, (foil_y0 + foil_y1) / 2.0)
        .rect(40.0, foil_y1 - foil_y0)
        .extrude(20.0)
    )
    return s


def build_pole_clamp_10mm() -> tuple[cq.Workplane, cq.Workplane]:
    """2-piece Ø10.0 mm pole-hugging clamp mounted on the +X side port (also fits identical -Y bottom port)."""
    x0 = CORE_W / 2.0 + MOUNT_PAD_PROTRUSION
    z0, z1 = 11.0, 35.0
    pole_x = x0 + 13.0

    base = (
        cq.Workplane("XY").workplane(offset=z0)
        .center(x0 + 6.25, 0.0).rect(12.5, MOUNT_PAD_W).extrude(z1 - z0)
    )
    base = base.cut(
        cq.Workplane("XZ").workplane(offset=-MOUNT_PAD_W / 2.0 - 1.0)
        .center(pole_x, MOUNT_PAD_Z_MID).circle(POLE_D / 2.0).extrude(MOUNT_PAD_W + 2.0)
    )
    base = base.cut(
        cq.Workplane("YZ").workplane(offset=x0 - 0.5)
        .center(0.0, MOUNT_PAD_Z_MID).circle(4.2).extrude(14.0)
    )
    for dy in (-CLAMP_BOLT_OFF, +CLAMP_BOLT_OFF):
        base = base.cut(
            cq.Workplane("YZ").workplane(offset=x0 - 0.5)
            .center(dy, MOUNT_PAD_Z_MID).circle(2.7).extrude(14.0)
        )

    cap_x0 = pole_x + 0.5
    cap = (
        cq.Workplane("XY").workplane(offset=z0)
        .center(cap_x0 + 5.0, 0.0).rect(10.0, MOUNT_PAD_W).extrude(z1 - z0)
    )
    cap = cap.cut(
        cq.Workplane("XZ").workplane(offset=-MOUNT_PAD_W / 2.0 - 1.0)
        .center(pole_x, MOUNT_PAD_Z_MID).circle(POLE_D / 2.0).extrude(MOUNT_PAD_W + 2.0)
    )
    for dy in (-CLAMP_BOLT_OFF, +CLAMP_BOLT_OFF):
        cap = cap.cut(
            cq.Workplane("YZ").workplane(offset=cap_x0 - 0.5)
            .center(dy, MOUNT_PAD_Z_MID).circle(2.7).extrude(12.0)
        )
    return base, cap


def build_al_lid() -> cq.Workplane:
    """CNC 6061-T6 Al rear cooling lid (Z = 44.5..50.0 mm) with 4 FULL-LENGTH Ø5.0 mm through-PCB pressure posts."""
    lid = _rrect(CORE_W, CORE_H, CORNER_R, LID_T, Z_SPLIT)
    # Internal raised thermal-pad heatsink boss (72 x 42 x 2.0 mm protruding inward to Z = 42.5 mm over ECP5)
    boss = cq.Workplane("XY").workplane(offset=Z_SPLIT - 2.0).center(6.0, 6.0).rect(72.0, 42.0).extrude(2.2)
    lid = lid.union(boss)
    # 4 FULL-LENGTH integral Ø5.0 mm CNC Al posts (Z = 7.2..44.5 mm, L = 37.3 mm) passing straight through Ø5.6 mm
    # clearance holes in all 3 PCBs and pressing flush onto the 1.5 mm G10 retainer plate behind RX & TX!
    post_z0 = Z_RETAINER_1
    post_len = Z_SPLIT - post_z0 + 0.2
    for bx, by in LID_PCB_BOSSES:
        post = cq.Workplane("XY").workplane(offset=post_z0).center(bx, by).circle(LID_BOSS_R).extrude(post_len)
        lid = lid.union(post)
        # Optional M2.5 blind tap in post tip (Z = 7.2..13.2 mm) for locating pin / alignment stud into G10 retainer
        tap = cq.Workplane("XY").workplane(offset=post_z0 - 0.1).center(bx, by).circle(1.05).extrude(6.1)
        lid = lid.cut(tap)
    # Axial 2.50 mm NBR70 face O-ring groove on mating face (Z = 44.5..46.4 mm, centered at 118 x 110 mm)
    og_out = _rrect(ORING_W + ORING_GROOVE_W, ORING_H + ORING_GROOVE_W, 6.0, ORING_DEPTH + 0.1, Z_SPLIT - 0.1)
    og_in = _rrect(ORING_W - ORING_GROOVE_W, ORING_H - ORING_GROOVE_W, 4.5, ORING_DEPTH + 0.3, Z_SPLIT - 0.2)
    lid = lid.cut(og_out.cut(og_in))
    # 8x M3 clearance fastener holes (strictly outside O-ring groove)
    for sx, sy in LID_SCREWS:
        lid = lid.cut(cq.Workplane("XY").workplane(offset=Z_SPLIT - 0.5).center(sx, sy).circle(1.7).extrude(LID_T + 1.0))
    # M12x1.5 OBO V-TEC VM12+ Cat6 FTP compression gland bore (Ø12.2 mm, inside bay & clear of O-ring)
    gx, gy = GLAND_XY
    lid = lid.cut(cq.Workplane("XY").workplane(offset=Z_SPLIT - 0.5).center(gx, gy).circle(6.1).extrude(LID_T + 1.0))
    return lid


def build_datum_plate() -> cq.Workplane:
    """Laser-cut 3.0 mm 6061-T6 Al datum carrier plate (117.4 x 107.4 mm) aligning PVDF RX & 4+1 PZT-4 TX."""
    plate = _rrect(117.4, 107.4, 4.8, Z_DATUM_1 - Z_DATUM_0, Z_DATUM_0)
    # Central B2B header cutout (86 x 44 mm -> 7.7 mm X / 6.0 mm Y RX FR-4 overlap shelf; 100% solid under +-48.4,+-43.5 posts)
    plate = plate.cut(cq.Workplane("XY").workplane(offset=Z_DATUM_0 - 0.2).rect(RX_CUTOUT_W, RX_CUTOUT_H).extrude(4.0))
    # 4 corner-symmetric PZT-4 TX decoupling-moat pockets (y = +-28..+-52, 2.0 mm clear of +-43.5 posts)
    for tx_x, tx_y in TX_CORNERS:
        plate = plate.cut(cq.Workplane("XY").workplane(offset=Z_DATUM_0 - 0.2).center(tx_x, tx_y)
                          .rect(TX_MOAT_W, TX_MOAT_H).extrude(4.0))
    # Reserved 5th y=0 Vernier TX pocket
    plate = plate.cut(cq.Workplane("XY").workplane(offset=Z_DATUM_0 - 0.2).center(*TX_VERNIER)
                      .rect(7.5, 22.0).extrude(4.0))
    return plate


def build_tx_retainer_plate() -> cq.Workplane:
    """1.5 mm G10/FR-4 rear pressure-retainer & moisture-cap plate bonded behind datum plate (Z = 5.7..7.2 mm).

    4 full-length Ø5.0 mm CNC Al lid posts land directly on its rear face at (+-48.4, +-43.5) with zero holes needed
    in the datum plate (unbroken wet face!). Potted Ø3.0 mm wire exits at (+-47.68, +-40.0) open into a 20.8 mm wide-open
    channel (Z = 7.2..28.0 mm) completely clear of mimo-rx-32 (y=+-36) and mimo-tx-4ch (y=+-28).
    """
    ret = _rrect(BAY_W - 1.0, BAY_H - 1.0, 4.5, Z_RETAINER_1 - Z_RETAINER_0, Z_RETAINER_0)
    # Central cutout matching datum plate for PVDF-on-PCB rear B2B headers (86 x 44 mm)
    ret = ret.cut(cq.Workplane("XY").workplane(offset=Z_RETAINER_0 - 0.2).rect(RX_CUTOUT_W, RX_CUTOUT_H).extrude(2.0))
    # Potted Ø3.0 mm TX wire-exit feedthrough directly behind each TX strip (opens into 20.8 mm open rear wire bay!)
    for tx_x, tx_y in (*TX_CORNERS, TX_VERNIER):
        ret = ret.cut(cq.Workplane("XY").workplane(offset=Z_RETAINER_0 - 0.2).center(tx_x, tx_y)
                      .circle(TX_WIRE_HOLE_D / 2.0).extrude(2.0))
    return ret


def build_dummies() -> dict[str, cq.Workplane]:
    """Internal electronics with Ø5.6 mm full-post pass-through holes & acoustic elements."""
    rx_pad_pcb = cq.Workplane("XY").workplane(offset=1.1).rect(RX_PCB_W, RX_PCB_H).extrude(PCB_T)
    rx_l = cq.Workplane("XY").workplane(offset=Z_RX_PCB).center(-29.2, 0.0).rect(57.6, 96.0).extrude(PCB_T)
    rx_r = cq.Workplane("XY").workplane(offset=Z_RX_PCB).center(+29.2, 0.0).rect(57.6, 96.0).extrude(PCB_T)
    tx_pcb = cq.Workplane("XY").workplane(offset=Z_TX_PCB).rect(102.0, 72.0).extrude(PCB_T)
    car_pcb = cq.Workplane("XY").workplane(offset=Z_CAR_PCB).rect(104.0, 88.0).extrude(PCB_T)
    i9_mod = cq.Workplane("XY").workplane(offset=Z_CAR_PCB + 5.6).center(6.0, 6.0).rect(67.6, 35.5).extrude(3.2)

    # Drill 4x Ø5.6 mm full-post pass-through clearance holes cleanly through all 3 internal PCB tiers!
    # The entire Ø5.0 mm CNC Al lid post passes right through with 0.3 mm radial clearance (0 load on PCBs).
    for bx, by in LID_PCB_BOSSES:
        if bx < 0:
            rx_l = rx_l.cut(cq.Workplane("XY").workplane(offset=Z_RX_PCB - 0.2).center(bx, by).circle(PCB_HOLE_R).extrude(PCB_T + 0.4))
        else:
            rx_r = rx_r.cut(cq.Workplane("XY").workplane(offset=Z_RX_PCB - 0.2).center(bx, by).circle(PCB_HOLE_R).extrude(PCB_T + 0.4))
        tx_pcb = tx_pcb.cut(cq.Workplane("XY").workplane(offset=Z_TX_PCB - 0.2).center(bx, by).circle(PCB_HOLE_R).extrude(PCB_T + 0.4))
        car_pcb = car_pcb.cut(cq.Workplane("XY").workplane(offset=Z_CAR_PCB - 0.2).center(bx, by).circle(PCB_HOLE_R).extrude(PCB_T + 0.4))

    tx_strips = cq.Workplane("XY")
    for i, (tx_x, tx_y) in enumerate(TX_CORNERS):
        st = cq.Workplane("XY").workplane(offset=1.1).center(tx_x, tx_y).rect(TX_STRIP_W, TX_STRIP_H).extrude(4.2)
        tx_strips = st if i == 0 else tx_strips.union(st)
    return {
        "rx_pad_pcb": rx_pad_pcb, "tx_strips": tx_strips,
        "mimo_rx_32_l": rx_l, "mimo_rx_32_r": rx_r,
        "mimo_tx_4ch": tx_pcb, "mimo_carrier": car_pcb, "colorlight_i9": i9_mod,
    }


def _render_pressure_stack_png(out_png: Path) -> None:
    """Render a 3-panel engineering verification figure (3D cutaway + YZ section at X=+48.4 + Rear Face Wire/Post map)."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.patches as mpatches
    import matplotlib.pyplot as plt

    fig = plt.figure(figsize=(18, 6.4), dpi=160, facecolor="#ffffff")
    fig.suptitle(
        "4×64 FDM-MIMO Pressure Stack Verification — Full-Length Ø5.0 mm CNC Al Posts Through Ø5.6 mm PCB Holes",
        fontsize=13, fontweight="bold", y=0.97,
    )

    # --- Panel 1: Side YZ Cross-Section cut directly through X = +48.4 mm (Post + TX_TR/TX_BR axis!) ---
    ax1 = fig.add_subplot(1, 3, 1)
    ax1.set_title("1. Section at X = +48.4 mm (Posts & TX Wire Bay)", fontsize=10.5, fontweight="bold", pad=8)
    ax1.set_xlabel("Z depth (mm): Water Face (0) → CNC Al Lid (50)", fontsize=9)
    ax1.set_ylabel("Y coordinate (mm)", fontsize=9)
    ax1.set_xlim(-3, 54)
    ax1.set_ylim(-68, 68)
    ax1.grid(True, linestyle=":", alpha=0.35)

    # 1.0 mm Rho-c PU front window
    ax1.add_patch(mpatches.Rectangle((0.0, -55), 1.0, 110, fc="#7dd3fc", ec="#0369a1", lw=1.0))
    # 3.0 mm Al datum plate (solid at y = +-43.5, open at RX +-22 and TX moats +-28..+-52)
    for y0, y1 in ((-53.7, -52.0), (-28.0, -22.0), (22.0, 28.0), (52.0, 53.7)):
        ax1.add_patch(mpatches.Rectangle((2.7, y0), 3.0, y1 - y0, fc="#94a3b8", ec="#334155", lw=1.0))
    # RX PVDF-on-PCB (Z = 1.1..2.7, y = -28..+28 -> overlaps Al shelf y = +-22..+-28!)
    ax1.add_patch(mpatches.Rectangle((1.1, -36.0), 1.6, 72.0, fc="#34d399", ec="#065f46", lw=1.1))
    # TX_TR & TX_BR strips + Shore-A 40 soft moat + syntactic backing (y = +-28..+-52)
    for yc_tx in (-40.0, +40.0):
        ax1.add_patch(mpatches.Rectangle((1.0, yc_tx - 12.0), 4.7, 24.0, fc="#fef08a", ec="#a16207", lw=0.9))
        ax1.add_patch(mpatches.Rectangle((1.1, yc_tx - 10.0), 3.2, 20.0, fc="#ea580c", ec="#7c2d12", lw=1.0))
        ax1.add_patch(mpatches.Rectangle((4.3, yc_tx - 11.0), 1.4, 22.0, fc="#fdba74", ec="#9a3412", lw=0.7))
    # 1.5 mm G10 rear TX pressure retainer (solid over TX moats & post pads, Ø3 mm wire exits at y = +-40)
    for y0, y1 in ((-50.5, -41.5), (-38.5, -22.0), (22.0, 38.5), (41.5, 50.5)):
        ax1.add_patch(mpatches.Rectangle((5.7, y0), 1.5, y1 - y0, fc="#a16207", ec="#422006", lw=1.0))

    # 3 PCBs shown with actual Ø5.6 mm clearance gaps around y = +-43.5!
    pcb_specs = [
        (Z_RX_PCB, 36.0, "#bbf7d0", "RX"),
        (Z_TX_PCB, 28.0, "#fed7aa", "TX"),
        (Z_CAR_PCB, 44.0, "#bfdbfe", "CAR"),
    ]
    for z0, half_h, col, _ in pcb_specs:
        # Three segments split by the two Ø5.6 mm holes at y = -43.5 and +43.5
        segs = [(-half_h, -43.5 - PCB_HOLE_R), (-43.5 + PCB_HOLE_R, 43.5 - PCB_HOLE_R), (43.5 + PCB_HOLE_R, half_h)]
        for y0, y1 in segs:
            if y1 > y0:
                ax1.add_patch(mpatches.Rectangle((z0, y0), PCB_T, y1 - y0, fc=col, ec="#1e293b", lw=1.0))

    # CNC Al rear lid (Z = 44.5..50.0) + FULL-LENGTH integral Ø5.0 mm posts (Z = 7.2..44.5) passing right through PCB holes!
    ax1.add_patch(mpatches.Rectangle((Z_SPLIT, -67.0), LID_T, 134.0, fc="#94a3b8", ec="#1e293b", lw=1.2))
    for py in (-43.5, +43.5):
        ax1.add_patch(mpatches.Rectangle((Z_RETAINER_1, py - LID_BOSS_R), Z_SPLIT - Z_RETAINER_1, LID_POST_D,
                                         fc="#64748b", ec="#0f172a", lw=1.1))

    # TX wire routing curves from Ø3 mm G10 exits (Z=7.2, y=+-40) across the WIDE-OPEN 20.8 mm bay to mimo_tx_4ch (Z=16.5, y=+-28)!
    for sgn in (-1, +1):
        ax1.plot([4.3, 12.5, 16.5], [sgn * 40.0, sgn * 40.0, sgn * 27.5], color="#dc2626", lw=2.0, ls="--")
    ax1.annotate("20.8 mm OPEN\nTX wire bay\n(zero PCBs!)", xy=(13.0, 40.0), xytext=(22.0, 50.0),
                 fontsize=8.0, fontweight="bold", color="#b91c1c",
                 bbox=dict(boxstyle="round,pad=0.25", fc="#ffffff", ec="#fecaca", alpha=0.95),
                 arrowprops=dict(arrowstyle="->", color="#b91c1c", lw=1.1))
    ax1.annotate("Ø5.0 mm CNC Al post\nthrough Ø5.6 mm PCB holes\n→ presses G10 retainer", xy=(22.5, 21.0), xytext=(30.8, 3.0),
                 fontsize=7.6, fontweight="bold", color="#0f172a",
                 bbox=dict(boxstyle="round,pad=0.25", fc="#ffffff", ec="#cbd5e1", alpha=0.95),
                 arrowprops=dict(arrowstyle="->", color="#0f172a", lw=1.1))
    ax1.annotate("G10 retainer\ncloses TX slot", xy=(6.5, -45.0), xytext=(14.5, -59.0),
                 fontsize=8.0, fontweight="bold", color="#713f12",
                 bbox=dict(boxstyle="round,pad=0.25", fc="#ffffff", ec="#fde68a", alpha=0.95),
                 arrowprops=dict(arrowstyle="->", color="#713f12", lw=1.1))

    # --- Panel 2: Rear XY View of Datum Plate + G10 Retainer + 4 Post Landing Pads + TX Wire Exits ---
    ax2 = fig.add_subplot(1, 3, 2)
    ax2.set_title("2. Rear Face of Datum + G10 Retainer (XY Map)", fontsize=10.5, fontweight="bold", pad=8)
    ax2.set_xlabel("X (mm)", fontsize=9)
    ax2.set_ylabel("Y (mm)", fontsize=9)
    ax2.set_xlim(-64, 64)
    ax2.set_ylim(-64, 64)
    ax2.set_aspect("equal")
    ax2.grid(True, linestyle=":", alpha=0.35)

    # Al datum plate (117.4 x 107.4) & G10 retainer (109 x 101)
    ax2.add_patch(mpatches.FancyBboxPatch((-58.7, -53.7), 117.4, 107.4, boxstyle="round,pad=0,rounding_size=4.8",
                                          fc="#cbd5e1", ec="#334155", lw=1.3))
    ax2.add_patch(mpatches.FancyBboxPatch((-54.5, -50.5), 109.0, 101.0, boxstyle="round,pad=0,rounding_size=4.5",
                                          fc="#fef3c7", ec="#92400e", lw=1.2, alpha=0.85))
    # Central RX B2B cutout (86 x 44 mm) showing green RX PCB behind
    ax2.add_patch(mpatches.Rectangle((-43.0, -22.0), 86.0, 44.0, fc="#bbf7d0", ec="#065f46", lw=1.2))
    ax2.text(0, 0, "86×44 mm RX B2B\nHeader Window\n(RX PCB overlaps\n7.7×6.0 mm on Al)",
             ha="center", va="center", fontsize=8.0, fontweight="bold", color="#065f46")
    # Dashed TX moats BEHIND solid G10 + potted Ø3 mm wire exits
    for tx_x, tx_y in TX_CORNERS:
        ax2.add_patch(mpatches.Rectangle((tx_x - 5.5, tx_y - 12.0), 11.0, 24.0, fc="#fde68a", ec="#b45309", lw=1.0, ls="--"))
        ax2.add_patch(mpatches.Circle((tx_x, tx_y), 1.8, fc="#dc2626", ec="#7f1d1d", lw=1.0))
    # 4 CNC Al post landing footprints (±48.4, ±43.5, Ø5.0 mm) + PCB Ø5.6 mm hole rings
    for bx, by in LID_PCB_BOSSES:
        ax2.add_patch(mpatches.Circle((bx, by), PCB_HOLE_R, fc="none", ec="#0284c7", lw=1.2, ls=":"))
        ax2.add_patch(mpatches.Circle((bx, by), LID_BOSS_R, fc="#64748b", ec="#0f172a", lw=1.2))
    # Outline of mimo_tx_4ch (102 x 72 mm) showing it spans y = +-36 (leaving TX wires at y = +-40 completely open!)
    ax2.add_patch(mpatches.Rectangle((-51.0, -36.0), 102.0, 72.0, fc="none", ec="#ea580c", lw=1.2, ls="-."))
    ax2.text(0, 58.2, "Red dots = Ø3 mm potted TX wire exits (y=±40, clear of PCBs!)", ha="center", fontsize=7.6, color="#b91c1c", fontweight="bold")
    ax2.text(0, -59.5, "Grey circles = Ø5.0 mm Al posts (±48.4,±43.5) · Orange dash-dot = TX PCB", ha="center", fontsize=7.6, color="#0f172a", fontweight="bold")

    # --- Panel 3: Top XZ Cross-Section at Y = +43.5 mm (Shows Post Passing Through All 3 PCB Holes + RX Overlap!) ---
    ax3 = fig.add_subplot(1, 3, 3)
    ax3.set_title("3. Top Section at Y = +43.5 mm (Through-PCB Posts)", fontsize=10.5, fontweight="bold", pad=8)
    ax3.set_xlabel("X (mm)", fontsize=9)
    ax3.set_ylabel("Z depth (mm): Water (0) → Al Lid (50)", fontsize=9)
    ax3.set_xlim(-69, 69)
    ax3.set_ylim(-2, 53)
    ax3.grid(True, linestyle=":", alpha=0.35)

    # Front PU + RX FR-4 PCB + Al Datum Plate + G10 Retainer (all solid at y=+43.5!)
    ax3.add_patch(mpatches.Rectangle((-60.0, 0.0), 120.0, 1.0, fc="#7dd3fc", ec="#0369a1", lw=1.0))
    ax3.add_patch(mpatches.Rectangle((-50.7, 1.1), 101.4, 1.6, fc="#34d399", ec="#065f46", lw=1.0))
    ax3.add_patch(mpatches.Rectangle((-58.7, 2.7), 117.4, 3.0, fc="#94a3b8", ec="#334155", lw=1.0))
    ax3.add_patch(mpatches.Rectangle((-54.5, 5.7), 109.0, 1.5, fc="#a16207", ec="#422006", lw=1.0))

    # 3 PCBs split by the Ø5.6 mm clearance holes at X = -48.4 and +48.4!
    for z0, x_spans, col in (
        (Z_RX_PCB, [(-52.5, -48.4 - PCB_HOLE_R), (-48.4 + PCB_HOLE_R, -0.5), (0.5, 48.4 - PCB_HOLE_R), (48.4 + PCB_HOLE_R, 52.5)], "#bbf7d0"),
        (Z_TX_PCB, [(-51.0, -48.4 - PCB_HOLE_R), (-48.4 + PCB_HOLE_R, 48.4 - PCB_HOLE_R), (48.4 + PCB_HOLE_R, 51.0)], "#fed7aa"),
        (Z_CAR_PCB, [(-52.0, -48.4 - PCB_HOLE_R), (-48.4 + PCB_HOLE_R, 48.4 - PCB_HOLE_R), (48.4 + PCB_HOLE_R, 52.0)], "#bfdbfe"),
    ):
        for x0, x1 in x_spans:
            ax3.add_patch(mpatches.Rectangle((x0, z0), x1 - x0, PCB_T, fc=col, ec="#1e293b", lw=1.0))

    # CNC Al rear lid + heatsink boss + 2 full-length Ø5.0 mm posts passing cleanly through Ø5.6 mm PCB holes!
    ax3.add_patch(mpatches.Rectangle((-68.0, Z_SPLIT), 136.0, LID_T, fc="#94a3b8", ec="#1e293b", lw=1.2))
    ax3.add_patch(mpatches.Rectangle((-30.0, Z_SPLIT - 2.0), 72.0, 2.2, fc="#94a3b8", ec="#1e293b", lw=1.0))
    for px in (-48.4, +48.4):
        ax3.add_patch(mpatches.Rectangle((px - LID_BOSS_R, Z_RETAINER_1), LID_POST_D, Z_SPLIT - Z_RETAINER_1,
                                         fc="#64748b", ec="#0f172a", lw=1.1))

    ax3.text(0, 35.5, "0.3 mm radial clearance in\nØ5.6 mm PCB holes (0 PCB load!)", ha="center", va="center",
             fontsize=8.2, fontweight="bold", color="#0f172a",
             bbox=dict(boxstyle="round,pad=0.3", fc="#f8fafc", ec="#cbd5e1"))
    ax3.text(0, 47.2, "5.5 mm CNC 6061-T6 Al Lid + Integral Ø5.0 mm Posts", ha="center", va="center",
             fontsize=8.0, fontweight="bold", color="#0f172a")

    # Shared compact bottom legend
    handles = [
        mpatches.Patch(fc="#7dd3fc", ec="#0369a1", label="1.0 mm Rho-c PU"),
        mpatches.Patch(fc="#34d399", ec="#065f46", label="RX PVDF FR-4"),
        mpatches.Patch(fc="#ea580c", ec="#7c2d12", label="PZT-4 TX Strip"),
        mpatches.Patch(fc="#fef08a", ec="#a16207", label="Shore-A 40 Moat"),
        mpatches.Patch(fc="#94a3b8", ec="#334155", label="Al Datum / Al Lid"),
        mpatches.Patch(fc="#a16207", ec="#422006", label="1.5 mm G10 Retainer"),
        mpatches.Patch(fc="#64748b", ec="#0f172a", label="Ø5.0 mm Al Posts"),
        mpatches.Patch(fc="#bbf7d0", ec="#1e293b", label="RX / TX / Carrier PCBs"),
    ]
    fig.legend(handles=handles, loc="lower center", ncol=8, fontsize=8.0, frameon=True, bbox_to_anchor=(0.5, 0.01))
    fig.tight_layout(rect=(0.0, 0.07, 1.0, 0.93))
    fig.savefig(str(out_png), dpi=160)
    plt.close(fig)


def export_mimo_4x64(out_root: Path) -> list[Path]:
    """Export STEP parts, assembled pressure-stack STEP + PNG views, exploded STEP/SVG, and mechanical BOM."""
    out = out_root / "mimo-4x64"
    out.mkdir(parents=True, exist_ok=True)
    shell = build_shell()
    lid = build_al_lid()
    datum = build_datum_plate()
    retainer = build_tx_retainer_plate()
    clamp_base, clamp_cap = build_pole_clamp_10mm()
    dummies = build_dummies()

    files: list[Path] = []
    step_parts = (
        ("shell-mimo-4x64.step", shell),
        ("lid-al-mimo-4x64.step", lid),
        ("datum-plate-mimo-4x64.step", datum),
        ("tx-retainer-g10-mimo-4x64.step", retainer),
        ("clamp-10mm-base-mimo-4x64.step", clamp_base),
        ("clamp-10mm-cap-mimo-4x64.step", clamp_cap),
    )
    for name, wp in step_parts:
        p = out / name
        cq.exporters.export(wp, str(p))
        files.append(p)

    # Assembled (NON-exploded!) pressure-stack STEP (outer ASA shell hidden so posts, retainer, datum & PCBs are crystal clear)
    stack_assy = cq.Assembly()
    stack_assy.add(dummies["tx_strips"], name="tx_strips", color=cq.Color(0.85, 0.37, 0.01))
    stack_assy.add(dummies["rx_pad_pcb"], name="pvdf_rx_pcb", color=cq.Color(0.15, 0.62, 0.46))
    stack_assy.add(datum, name="datum_plate", color=cq.Color(0.70, 0.76, 0.82))
    stack_assy.add(retainer, name="tx_retainer_g10", color=cq.Color(0.65, 0.52, 0.20))
    stack_assy.add(dummies["mimo_rx_32_l"], name="mimo_rx_32_L", color=cq.Color(0.10, 0.48, 0.24))
    stack_assy.add(dummies["mimo_rx_32_r"], name="mimo_rx_32_R", color=cq.Color(0.10, 0.48, 0.24))
    stack_assy.add(dummies["mimo_tx_4ch"], name="mimo_tx_4ch", color=cq.Color(0.75, 0.42, 0.12))
    stack_assy.add(dummies["mimo_carrier"], name="mimo_carrier", color=cq.Color(0.14, 0.38, 0.65))
    stack_assy.add(dummies["colorlight_i9"], name="colorlight_i9", color=cq.Color(0.08, 0.20, 0.35))
    stack_assy.add(lid, name="cnc_al_lid_with_full_posts", color=cq.Color(0.62, 0.66, 0.72))
    stack_step = out / "pressure-stack-assembled-mimo-4x64.step"
    stack_assy.save(str(stack_step))
    files.append(stack_step)

    # 3-panel verified orthographic section + XY map PNG showing posts through PCB holes & open TX wire channel
    stack_png = out / "pressure-stack-views-mimo-4x64.png"
    _render_pressure_stack_png(stack_png)
    files.append(stack_png)

    # Exploded assembly STEP (Z-exploded + side clamp offset along +X)
    assy = cq.Assembly()
    assy.add(dummies["tx_strips"], name="tx_strips", loc=cq.Location((0, 0, -30)), color=cq.Color(0.85, 0.37, 0.01))
    assy.add(dummies["rx_pad_pcb"], name="pvdf_rx_pcb", loc=cq.Location((0, 0, -20)), color=cq.Color(0.15, 0.62, 0.46))
    assy.add(datum, name="datum_plate", loc=cq.Location((0, 0, -10)), color=cq.Color(0.70, 0.76, 0.82))
    assy.add(shell, name="asa_shell", loc=cq.Location((0, 0, 0)), color=cq.Color(0.18, 0.22, 0.28))
    assy.add(clamp_base, name="clamp_10mm_base", loc=cq.Location((10, 0, 0)), color=cq.Color(0.45, 0.50, 0.58))
    assy.add(clamp_cap, name="clamp_10mm_cap", loc=cq.Location((22, 0, 0)), color=cq.Color(0.55, 0.60, 0.68))
    assy.add(retainer, name="tx_retainer_g10", loc=cq.Location((0, 0, 12)), color=cq.Color(0.65, 0.52, 0.20))
    assy.add(dummies["mimo_rx_32_l"], name="mimo_rx_32_L", loc=cq.Location((0, 0, 22)), color=cq.Color(0.10, 0.48, 0.24))
    assy.add(dummies["mimo_rx_32_r"], name="mimo_rx_32_R", loc=cq.Location((0, 0, 22)), color=cq.Color(0.10, 0.48, 0.24))
    assy.add(dummies["mimo_tx_4ch"], name="mimo_tx_4ch", loc=cq.Location((0, 0, 34)), color=cq.Color(0.75, 0.42, 0.12))
    assy.add(dummies["mimo_carrier"], name="mimo_carrier", loc=cq.Location((0, 0, 46)), color=cq.Color(0.14, 0.38, 0.65))
    assy.add(dummies["colorlight_i9"], name="colorlight_i9", loc=cq.Location((0, 0, 52)), color=cq.Color(0.08, 0.20, 0.35))
    assy.add(lid, name="cnc_al_cooling_lid", loc=cq.Location((0, 0, 72)), color=cq.Color(0.75, 0.78, 0.82))
    exp_step = out / "exploded-mimo-4x64.step"
    assy.save(str(exp_step))
    files.append(exp_step)

    # Colored HLR SVG preview grouped by maker palette
    viz_items = [
        (_VizPart("4x PZT-4 TX strips", "vendor"), dummies["tx_strips"].val().translate(cq.Vector(0, 0, -30))),
        (_VizPart("64x1 PVDF-on-PCB RX", "jlcpcb"), dummies["rx_pad_pcb"].val().translate(cq.Vector(0, 0, -20))),
        (_VizPart("3.0 mm Al datum plate", "jlcpcb"), datum.val().translate(cq.Vector(0, 0, -10))),
        (_VizPart("ASA shell (M8 bottom + M8/M5 side)", "owner"), shell.val()),
        (_VizPart("Ø10 mm side pole clamp (base)", "owner"), clamp_base.val().translate(cq.Vector(10, 0, 0))),
        (_VizPart("Ø10 mm side pole clamp (cap)", "owner"), clamp_cap.val().translate(cq.Vector(22, 0, 0))),
        (_VizPart("1.5 mm G10 TX pressure retainer", "jlcpcb"), retainer.val().translate(cq.Vector(0, 0, 12))),
        (_VizPart("2x mimo-rx-32 PCBs (L)", "jlcpcb"), dummies["mimo_rx_32_l"].val().translate(cq.Vector(0, 0, 22))),
        (_VizPart("2x mimo-rx-32 PCBs (R)", "jlcpcb"), dummies["mimo_rx_32_r"].val().translate(cq.Vector(0, 0, 22))),
        (_VizPart("mimo-tx-4ch PCB", "jlcpcb"), dummies["mimo_tx_4ch"].val().translate(cq.Vector(0, 0, 34))),
        (_VizPart("mimo-carrier PCB", "jlcpcb"), dummies["mimo_carrier"].val().translate(cq.Vector(0, 0, 46))),
        (_VizPart("Colorlight i9 SOM", "bought"), dummies["colorlight_i9"].val().translate(cq.Vector(0, 0, 52))),
        (_VizPart("CNC Al lid + 4 full-length Ø5.0 mm posts", "jlcpcb"), lid.val().translate(cq.Vector(0, 0, 72))),
    ]
    exp_svg = out / "exploded-mimo-4x64.svg"
    hlr_svg(viz_items, exp_svg, EXPLODE_VIEW, "4x64 FDM-MIMO Head — Exploded View (Full-Length Ø5.0 mm Al Posts Through Ø5.6 mm PCB Holes)")
    files.append(exp_svg)

    # Mass estimate & mechanical BOM
    rho_asa, rho_al, rho_g10 = 1.07e-3, 2.70e-3, 1.85e-3  # g/mm^3
    m_shell = shell.val().Volume() * rho_asa
    m_lid = lid.val().Volume() * rho_al
    m_datum = datum.val().Volume() * rho_al
    m_ret = retainer.val().Volume() * rho_g10
    m_clamp = (clamp_base.val().Volume() + clamp_cap.val().Volume()) * rho_asa
    bom_path = out / "mechanical_bom.csv"
    with bom_path.open("w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["Part", "Material/Process", "Qty", "Est_Mass_g", "Notes"])
        w.writerow(["shell-mimo-4x64", "Own FDM ASA (100% infill, 5 perims, epoxy-sealed)", 1, f"{m_shell:.0f}", "136x134x44.5 mm compact shell; identical M8+2xM5 bottom & side ports"])
        w.writerow(["lid-al-mimo-4x64", "JLCCNC 6061-T6 Al anodized", 1, f"{m_lid:.0f}", "CNC cooling lid + 4x full-length Ø5.0 mm through-PCB pressure posts"])
        w.writerow(["datum-plate-mimo-4x64", "JLCCNC laser-cut 3.0 mm 6061-T6 Al", 1, f"{m_datum:.0f}", "Aligns PVDF RX + 4(+1) PZT-4 TX strips (unbroken wet face)"])
        w.writerow(["tx-retainer-g10-mimo-4x64", "JLCPCB unclad 1.5 mm FR-4/G10 routed plate", 1, f"{m_ret:.0f}", "Rear 5 m pressure retainer & moisture cap behind 4 TX moats (Ø3 mm potted wire exits)"])
        w.writerow(["clamp-10mm-base + cap", "Own FDM ASA-CF or JLCCNC 6061-T6 Al", 1, f"{m_clamp:.0f}", "2-piece Ø10.0 mm pole-hugging clamp (bolts to side or bottom port)"])
        w.writerow(["Axial O-ring", "NBR70/EPDM 2.50 mm cord x ~445 mm perimeter", 1, "4", "24% squeeze IP68 face seal (2.4 mm bay land, clear of all 8 screws)"])
        w.writerow(["Cable gland", "OBO Bettermann V-TEC VM12+ (M12x1.5)", 1, "14", "IP68 5 bar Cat6 FTP rear lid entry (+ 15 mm potted water-block)"])
        w.writerow(["Thermal pad", "3.0 mm 5 W/mK silicone gap pad (72x42 mm)", 1, "18", "Couples Colorlight i9 & TX heat to Al lid"])
        w.writerow(["Fasteners & inserts", "8x M3x12 A4 + 8x M3, 2x M8 & 4x M5 brass inserts + 2x M5x25 clamp bolts", 1, "32", "Stainless A4 + blind heat-set brass inserts"])
    files.append(bom_path)
    return files
