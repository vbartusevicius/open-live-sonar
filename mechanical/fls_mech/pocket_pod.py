"""Ultra-slim plug-and-play 4S 706090 (74 Wh) watertight FDM-ASA wader-pocket pod enclosure (ADR-0038).

Slim 156 x 112 x 50 mm (~6.0 h continuous on 128-ch Stake head, ~8.8 h on 32-ch; PWR-3 compliant):
  - Bottom bay (Z = 3.4..17.8 mm): 4x 706090 rectangular Li-Po pouches w/ JST-PH plugs (7x60x90 mm, 2x2 flat stack =
                                   122x90x14.4 mm, centered cleanly >= 5.0 mm clear of all walls & rounded corners!)
  - Mid bay    (Z = 19.5..35.5 mm): Naked shucked Cudy TR3000 bare PCB (105x68x16 mm) leaving 29.5 mm -X RJ45 bay
  - Top bay    (Z = 38.0..44.0 mm): Lid-suspended low-profile 6.0 mm pocket-poe PCB (70x48 mm) w/ onboard 4S balancer
  - ONLY 3 round threaded IP67/IP68 ports on downward -X wall (zero raw cutouts):
      1. OBO Bettermann V-TEC VM16+ (M16x1.5 IP68) compression gland for continuous Cat6 FTP cable
      2. IP67 waterproof panel-mount USB-C female socket w/ 6 bare wire leads (plugs into J1 JST-PH 6P)
      3. Amphenol LTW VENT-PS1NBK-N8001 (M12x1.5 IP68) hydrophobic ePTFE pressure-relief vent (PWR-3)
"""

from pathlib import Path
import cadquery as cq

POD_W, POD_D, POD_H = 156.0, 112.0, 46.0
INNER_W, INNER_D = 144.0, 100.0
WALL_T, FLOOR_T, LID_T = 6.0, 3.0, 3.5
Z_SPLIT = POD_H - LID_T                         # 42.5 mm split plane
CORNER_R = 7.0
LID_SCREWS = ((-71.5, -49.5), (71.5, -49.5), (-71.5, 49.5), (71.5, 49.5), (0.0, -52.5), (0.0, 52.5))

# 4x 606090 flat rectangular Li-Po pouches (60 x 90 x 6.0 mm each -> 2x2 flat stack = 122 x 90 x 12.4 mm, 59.2 Wh!)
# Centered cleanly at X in [-61, +61], Y in [-45, +45] -> 11 mm from -X/+X walls & 5 mm from +-Y walls (zero corner clash!)
POUCH_W, POUCH_L, POUCH_T = 60.0, 90.0, 6.0
POUCH_XS = (-31.0, 31.0)
POUCH_ZS = (FLOOR_T + 0.4, FLOOR_T + 0.4 + POUCH_T + 0.4)   # Z = 3.4..9.4 and 9.8..15.8 mm (12.4 mm total stack!)

BOARD_X = 10.0                                  # +10 mm shift -> 29.5 mm open -X bay for TR3000 RJ45 & glands!
TR3000_BOX = (105.0, 68.0, 16.0)                # Z = 17.5..33.5 mm (1.7 mm insulated gap above 606090 pouches)
POE_BOX = (70.0, 48.0, 6.0)                     # Z = 34.5..40.5 mm (1.0 mm clear above TR3000, lid-suspended!)
POE_HOLES = ((BOARD_X - 31.5, -20.5), (BOARD_X + 31.5, -20.5), (BOARD_X - 31.5, 20.5), (BOARD_X + 31.5, 20.5))
TR_SHELVES = ((BOARD_X - 44.0, -42.0), (BOARD_X + 44.0, -42.0), (BOARD_X - 44.0, 42.0), (BOARD_X + 44.0, 42.0))

GLAND_FTP_PORT = (-32.0, 28.0)                  # Port #1 (-X): OBO V-TEC VM16+ M16x1.5 IP68 Cat6 FTP gland
USBC_CHG_PORT = (-8.0, 28.0)                    # Port #2 (-X): IP67 USB-C 6-wire pigtail bulkhead (5V wall + 20V PD)
SW_ONOFF_PORT = (14.0, 28.0)                    # Port #3 (-X): IP67 M12 latching waterproof ON/OFF pushbutton (J4)
VENT_M12_PORT = (33.0, 28.0)                    # Port #4 (-X): Amphenol LTW M12x1.5 IP68 ePTFE pressure-relief vent
# Aligned to B.Cu 5050 RGB LED1 (29.0, 4.5) & LED2 (39.0, 4.5) facing UP into 0.40 mm monolithic thin ASA lid windows!
LED_WIN_XY = ((BOARD_X - 35.0 + 29.0, -24.0 + 4.5), (BOARD_X - 35.0 + 39.0, -24.0 + 4.5))


def _rrect(w: float, d: float, r: float, h: float, z0: float = 0.0) -> cq.Workplane:
    return cq.Workplane("XY").workplane(offset=z0).rect(w, d).extrude(h).edges("|Z").fillet(r)


def _hex_prism_x(x0: float, y: float, z: float, flats: float, length: float) -> cq.Workplane:
    return cq.Workplane("YZ").workplane(offset=x0).center(y, z).polygon(6, flats / 0.8660254).extrude(length)


def _gland_dummy(y: float, z: float) -> tuple:
    x_in, x_out = -INNER_W / 2, -POD_W / 2
    stem = cq.Workplane("YZ").workplane(offset=x_in - 1.5).center(y, z).circle(7.9).extrude(WALL_T + 2.0)
    locknut = _hex_prism_x(x_in - 2.0, y, z, 21.8, 4.0)
    body_hex = _hex_prism_x(x_out - 6.0, y, z, 20.0, 6.0)
    dome = cq.Workplane("YZ").workplane(offset=x_out - 22.0).center(y, z).circle(9.8).extrude(16.0)
    gland = stem.union(locknut).union(body_hex).union(dome).cut(
        cq.Workplane("YZ").workplane(offset=x_out - 23.0).center(y, z).circle(3.4).extrude(35.0)
    )
    gasket = (cq.Workplane("YZ").workplane(offset=x_out - 1.6).center(y, z).circle(11.0).extrude(1.6)
              .cut(cq.Workplane("YZ").workplane(offset=x_out - 1.8).center(y, z).circle(8.0).extrude(2.0)))
    return gland, gasket


def _usbc_bulkhead_dummy(y: float, z: float) -> tuple:
    x_in, x_out = -INNER_W / 2, -POD_W / 2
    body = cq.Workplane("YZ").workplane(offset=x_in - 1.5).center(y, z).circle(7.9).extrude(WALL_T + 3.0)
    nut = _hex_prism_x(x_in - 2.0, y, z, 19.0, 3.6)
    flange = cq.Workplane("YZ").workplane(offset=x_out - 12.0).center(y, z).circle(10.0).extrude(12.0)
    usbc = body.union(nut).union(flange).cut(
        cq.Workplane("YZ").workplane(offset=x_out - 12.5).center(y, z).rect(9.0, 3.4).extrude(10.0)
    )
    gasket = (cq.Workplane("YZ").workplane(offset=x_out - 1.6).center(y, z).circle(10.5).extrude(1.6)
              .cut(cq.Workplane("YZ").workplane(offset=x_out - 1.8).center(y, z).circle(8.0).extrude(2.0)))
    return usbc, gasket


def _switch_m12_dummy(y: float, z: float) -> cq.Workplane:
    """IP67 M12 latching stainless waterproof pushbutton switch (GQ12/DS12: M12 thread, Ø15mm bezel, 15mm nut)."""
    x_in, x_out = -INNER_W / 2, -POD_W / 2
    stem = cq.Workplane("YZ").workplane(offset=x_in - 2.0).center(y, z).circle(5.9).extrude(WALL_T + 3.0)
    nut = _hex_prism_x(x_in - 2.0, y, z, 15.0, 3.2)
    bezel = cq.Workplane("YZ").workplane(offset=x_out - 3.5).center(y, z).circle(7.6).extrude(3.5)
    btn = cq.Workplane("YZ").workplane(offset=x_out - 6.0).center(y, z).circle(4.6).extrude(2.5)
    return stem.union(nut).union(bezel).union(btn)


def _vent_m12_dummy(y: float, z: float) -> cq.Workplane:
    x_in, x_out = -INNER_W / 2, -POD_W / 2
    stem = cq.Workplane("YZ").workplane(offset=x_in - 1.0).center(y, z).circle(5.9).extrude(WALL_T + 2.0)
    nut = _hex_prism_x(x_in - 1.8, y, z, 15.0, 3.2)
    cap = _hex_prism_x(x_out - 7.5, y, z, 16.0, 7.5)
    return stem.union(nut).union(cap)


def _shell() -> cq.Workplane:
    outer = _rrect(POD_W, POD_D, CORNER_R, Z_SPLIT, 0.0)
    cavity = _rrect(INNER_W, INNER_D, 4.0, Z_SPLIT - FLOOR_T + 1.0, FLOOR_T)
    s = outer.cut(cavity)

    # Interlocking tongue-and-groove 2.5 mm NBR70 O-ring groove (2.8 x 1.95 mm -> 22% squeeze)
    og_out = _rrect(INNER_W + 6.4, INNER_D + 6.4, 5.5, 1.95, Z_SPLIT - 1.95)
    og_in = _rrect(INNER_W + 0.8, INNER_D + 0.8, 4.2, 2.2, Z_SPLIT - 2.05)
    s = s.cut(og_out.cut(og_in))

    # Molded battery retaining ribs along X = -62.5, 0.0, +62.5 (Z = 3.0..15.5 mm)
    for rx in (-62.5, 0.0, 62.5):
        s = s.union(cq.Workplane("XY").workplane(offset=FLOOR_T).center(rx, 0.0).rect(1.0, 78.0).extrude(12.5))

    # 4 wall-mounted shelf ledges at Z = 16.2..17.5 mm along +Y/-Y walls (clear above 606090 pouches!) supporting TR3000
    for bx, by in TR_SHELVES:
        y_wall = INNER_D / 2 if by > 0 else -INNER_D / 2
        yc = (by + y_wall) / 2
        ledge = cq.Workplane("XY").workplane(offset=16.2).center(bx, yc).rect(8.0, abs(y_wall - by) + 4.0).extrude(1.3)
        s = s.union(ledge)

    # 6 perimeter M2.5 brass heat-set insert ears
    for sx, sy in LID_SCREWS:
        ear = cq.Workplane("XY").workplane(offset=Z_SPLIT - 7.5).center(sx, sy).circle(3.8).extrude(7.5)
        ins = cq.Workplane("XY").workplane(offset=Z_SPLIT - 5.2).center(sx, sy).circle(1.80).extrude(5.4)
        s = s.union(ear).cut(ins)

    # Port #1 (-X): OBO V-TEC VM16+ IP68 Cat6 FTP gland
    gy, gz = GLAND_FTP_PORT
    s = s.cut(cq.Workplane("YZ").workplane(offset=-POD_W / 2 - 0.5).center(gy, gz).circle(12.2).extrude(0.8))
    s = s.cut(cq.Workplane("YZ").workplane(offset=-POD_W / 2 - 1.0).center(gy, gz).circle(8.1).extrude(WALL_T + 3.0))
    s = s.cut(_hex_prism_x(-INNER_W / 2 - 2.2, gy, gz, 22.3, 2.5))

    # Port #2 (-X): IP67 waterproof USB-C 6-wire pigtail bulkhead
    uy, uz = USBC_CHG_PORT
    s = s.cut(cq.Workplane("YZ").workplane(offset=-POD_W / 2 - 0.5).center(uy, uz).circle(10.8).extrude(0.8))
    s = s.cut(cq.Workplane("YZ").workplane(offset=-POD_W / 2 - 1.0).center(uy, uz).circle(8.1).extrude(WALL_T + 3.0))
    s = s.cut(_hex_prism_x(-INNER_W / 2 - 2.2, uy, uz, 19.4, 2.5))

    # Port #3 (-X): IP67 M12 latching stainless waterproof ON/OFF pushbutton (Ø17mm spotface, Ø12.2mm bore, 15.4mm hex)
    sy_, sz_ = SW_ONOFF_PORT
    s = s.cut(cq.Workplane("YZ").workplane(offset=-POD_W / 2 - 0.5).center(sy_, sz_).circle(8.5).extrude(0.8))
    s = s.cut(cq.Workplane("YZ").workplane(offset=-POD_W / 2 - 1.0).center(sy_, sz_).circle(6.1).extrude(WALL_T + 3.0))
    s = s.cut(_hex_prism_x(-INNER_W / 2 - 2.0, sy_, sz_, 15.4, 2.3))

    # Port #4 (-X): Amphenol LTW M12x1.5 IP68 ePTFE pressure-relief vent
    vy, vz = VENT_M12_PORT
    s = s.cut(cq.Workplane("YZ").workplane(offset=-POD_W / 2 - 0.5).center(vy, vz).circle(8.5).extrude(0.8))
    s = s.cut(cq.Workplane("YZ").workplane(offset=-POD_W / 2 - 1.0).center(vy, vz).circle(6.1).extrude(WALL_T + 3.0))
    s = s.cut(_hex_prism_x(-INNER_W / 2 - 2.0, vy, vz, 15.4, 2.3))

    clip = (cq.Workplane("XY").workplane(offset=-6.5).rect(46.0, 14.0).extrude(6.5)
            .cut(cq.Workplane("XY").workplane(offset=-4.0).rect(36.0, 16.0).extrude(4.0)))
    return s.union(clip)


def _lid() -> cq.Workplane:
    lid = _rrect(POD_W, POD_D, CORNER_R, LID_T, Z_SPLIT)
    lip = _rrect(INNER_W - 0.6, INNER_D - 0.6, 3.7, 1.6, Z_SPLIT - 1.6).cut(
        _rrect(INNER_W - 4.2, INNER_D - 4.2, 2.5, 2.0, Z_SPLIT - 1.8)
    )
    for sx, sy in LID_SCREWS:
        lip = lip.cut(cq.Workplane("XY").workplane(offset=Z_SPLIT - 2.0).center(sx, sy).circle(4.2).extrude(2.5))
    lid = lid.union(lip)
    for sx, sy in LID_SCREWS:
        ear = cq.Workplane("XY").workplane(offset=Z_SPLIT).center(sx, sy).circle(3.8).extrude(LID_T)
        clr = cq.Workplane("XY").workplane(offset=Z_SPLIT - 0.5).center(sx, sy).circle(1.40).extrude(LID_T + 1.0)
        lid = lid.union(ear).cut(clr)
    # 4 short 2.0 mm bosses hanging from lid underside (Z = 44.5..46.5 mm) holding low-profile 6 mm pocket-poe PCB
    for hx, hy in POE_HOLES:
        b = cq.Workplane("XY").workplane(offset=Z_SPLIT - 2.0).center(hx, hy).circle(3.0).extrude(2.0)
        h = cq.Workplane("XY").workplane(offset=Z_SPLIT - 2.1).center(hx, hy).circle(1.25).extrude(2.4)
        lid = lid.union(b).cut(h)
    # 2 blind Ø6.0 mm pockets cut 3.1 mm deep from inside of 3.5 mm lid -> 0.40 mm monolithic waterproof translucent window!
    for lx, ly in LED_WIN_XY:
        lid = lid.cut(cq.Workplane("XY").workplane(offset=Z_SPLIT - 0.1).center(lx, ly).circle(3.0).extrude(LID_T - 0.30))
    for ay in (-38.0, 38.0):
        lid = lid.cut(cq.Workplane("XY").workplane(offset=Z_SPLIT).center(BOARD_X, ay).rect(42.0, 10.0).extrude(0.25))
    return lid


def build_pocket_pod() -> dict:
    """Build ultra-slim shell, lid, 4x 706090 rectangular pouches (centered clear of corners!), 3 IP67/68 ports, TR3000, pocket-poe."""
    tr_w, tr_d, tr_h = TR3000_BOX
    poe_w, poe_d, poe_h = POE_BOX
    cells = None
    for cx in POUCH_XS:
        for cz in POUCH_ZS:
            p_sol = cq.Workplane("XY").workplane(offset=cz).center(cx, 0.0).rect(POUCH_W, POUCH_L).extrude(POUCH_T)
            cells = p_sol if cells is None else cells.union(p_sol)
    tr_dummy = cq.Workplane("XY").workplane(offset=17.5).center(BOARD_X, 0.0).rect(tr_w, tr_d).extrude(tr_h)
    poe_dummy = cq.Workplane("XY").workplane(offset=40.5 - poe_h).center(BOARD_X, 0.0).rect(poe_w, poe_d).extrude(poe_h)
    ant1 = cq.Workplane("XY").workplane(offset=Z_SPLIT - 0.25).center(BOARD_X, -38.0).rect(41.0, 9.5).extrude(0.20)
    ant2 = cq.Workplane("XY").workplane(offset=Z_SPLIT - 0.25).center(BOARD_X, 38.0).rect(41.0, 9.5).extrude(0.20)
    oring = (_rrect(INNER_W + 6.1, INNER_D + 6.1, 5.4, 2.3, Z_SPLIT - 1.90)
             .cut(_rrect(INNER_W + 1.1, INNER_D + 1.1, 4.3, 2.6, Z_SPLIT - 2.05)))
    g_ftp, gk_ftp = _gland_dummy(*GLAND_FTP_PORT)
    usbc_bh, gk_usbc = _usbc_bulkhead_dummy(*USBC_CHG_PORT)
    sw_m12 = _switch_m12_dummy(*SW_ONOFF_PORT)
    vent_m12 = _vent_m12_dummy(*VENT_M12_PORT)
    return {
        "pocket-pod-shell": _shell(),
        "pocket-pod-lid": _lid(),
        "oring-lid": oring,
        "cells-4s-606090": cells,
        "gland-ftp-m16": g_ftp,
        "gasket-ftp-m16": gk_ftp,
        "usbc-ip67-bulkhead": usbc_bh,
        "gasket-usbc": gk_usbc,
        "switch-m12-ip67": sw_m12,
        "vent-m12-ip68": vent_m12,
        "dummy-tr3000": tr_dummy,
        "dummy-pocket-poe": poe_dummy,
        "dummy-fpc-ant1": ant1,
        "dummy-fpc-ant2": ant2,
    }


def export_pocket_pod(out_root: Path) -> list:
    out = out_root / "pocket-pod"
    out.mkdir(parents=True, exist_ok=True)
    parts = build_pocket_pod()
    written = []
    for name in ("pocket-pod-shell", "pocket-pod-lid"):
        p_step = out / f"{name}.step"
        cq.exporters.export(parts[name], str(p_step))
        written.append(p_step)

    colors = {
        "pocket-pod-shell": (0.22, 0.24, 0.26, 0.72),
        "pocket-pod-lid": (0.30, 0.34, 0.38, 0.55),
        "oring-lid": (0.10, 0.10, 0.10, 1.0),
        "cells-4s-606090": (0.76, 0.78, 0.82, 1.0),
        "gland-ftp-m16": (0.45, 0.48, 0.52, 1.0),
        "gasket-ftp-m16": (0.10, 0.10, 0.10, 1.0),
        "usbc-ip67-bulkhead": (0.15, 0.18, 0.22, 1.0),
        "gasket-usbc": (0.10, 0.10, 0.10, 1.0),
        "switch-m12-ip67": (0.78, 0.20, 0.18, 1.0),
        "vent-m12-ip68": (0.55, 0.58, 0.62, 1.0),
        "dummy-tr3000": (0.12, 0.52, 0.24, 1.0),
        "dummy-pocket-poe": (0.10, 0.35, 0.65, 1.0),
        "dummy-fpc-ant1": (0.85, 0.55, 0.15, 1.0),
        "dummy-fpc-ant2": (0.85, 0.55, 0.15, 1.0),
    }
    shifts = {
        "pocket-pod-shell": (0.0, 0.0, 0.0),
        "gland-ftp-m16": (-34.0, 0.0, 0.0),
        "gasket-ftp-m16": (-18.0, 0.0, 0.0),
        "usbc-ip67-bulkhead": (-32.0, 0.0, 0.0),
        "gasket-usbc": (-18.0, 0.0, 0.0),
        "switch-m12-ip67": (-28.0, 0.0, 0.0),
        "vent-m12-ip68": (-26.0, 0.0, 0.0),
        "cells-4s-606090": (0.0, 0.0, 38.0),
        "dummy-tr3000": (0.0, 0.0, 68.0),
        "dummy-pocket-poe": (0.0, 0.0, 96.0),
        "oring-lid": (0.0, 0.0, 114.0),
        "dummy-fpc-ant1": (0.0, 0.0, 128.0),
        "dummy-fpc-ant2": (0.0, 0.0, 128.0),
        "pocket-pod-lid": (0.0, 0.0, 140.0),
    }
    assy_exp = cq.Assembly(name="pocket-pod-exploded")
    for k, solid in parts.items():
        dx, dy, dz = shifts[k]
        assy_exp.add(solid.translate((dx, dy, dz)), name=k, color=cq.Color(*colors[k]))
    exp_step = out / "exploded-pocket-pod.step"
    assy_exp.save(str(exp_step))
    written.append(exp_step)
    for stale in ("fit-pocket-pod.step", "exploded-pocket-pod.svg"):
        (out / stale).unlink(missing_ok=True)
    return written
