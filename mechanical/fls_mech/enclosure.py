"""FDM ASA parts (ADR-0029): one shell (front wall with the plate and TX pockets, walls, posts, bosses) + rear lid."""

from .geom import box, cut_all, cyl, fuse_all, rr_prism, rr_ring, slot_z, tapered_window
from .params import Params, offset_rect


def pockets(p: Params) -> list:
    """Outer outlines (x0, y0, x1, y1, r) of the RX and TX SUS304 cartridge bezels (ADR-0035)."""
    return [p.rx_bezel_rect, p.tx_bezel_rect]


def edge_groove_z(p: Params) -> float:
    return p.eseal_z0


def lugs(p: Params) -> list:
    """(x, y) of the axial M3 lid screws, in external lugs at the rear rim; the bottom row avoids the -Y clamp pad."""
    x0, y0, x1, y1, _ = p.outer
    cx, e = (x0 + x1) / 2, p.lug_off
    n = 2 if p.n_modules == 1 else 4
    xs = [x0 + 20 + i * (x1 - x0 - 40) / (n - 1) for i in range(n)]
    bot = [x for x in xs if abs(x - cx) > p.clamp_pad / 2 + p.lug_d / 2 + 1]
    return [(x, y0 - e) for x in bot] + [(x, y1 + e) for x in xs] + [(x0 - e, (y0 + y1) / 2), (x1 + e, (y0 + y1) / 2)]


def _lug_solids(p: Params, z0: float, z1: float) -> list:
    return [cyl(x, y, z0, z1, p.lug_d) for x, y in lugs(p)]


def lid_groove_z(p: Params) -> float:
    return p.z_lid_flange - p.screw_zone - p.oring_groove_w


def tx_posts(p: Params) -> list:
    cx = p.tx_x0 + p.tx_w / 2
    return [(cx, -p.post_y), (cx, p.plate_h + p.post_y)]


def clamp_centre(p: Params) -> tuple:
    """Bottom (-Y) mounting pad centre (opposite the top +Y water-surface J8 foil pocket)."""
    x0, y0, x1, _, _ = p.outer
    return ((x0 + x1) / 2, y0, (p.z_front + p.z_lid_flange) / 2)


def _wire_clips(p: Params) -> tuple:
    """Internal FDM ASA wire-routing clips & channel cuts for J8 (foil), J7 (bezel NTC), and J10 (tx-board HV)."""
    bx0, by0, bx1, by1, _ = p.bore
    fx0, _, _, _ = p.foil_span()
    adds, cuts = [], []
    # J8 capacitive foil wire clip on top +Y dry wall (outside lid spigot & bezel chutes)
    adds.append(box(fx0 - 5.0, by1 - 3.2, 27.6, fx0 - 1.2, by1 + 0.2, 32.4))
    cuts += [box(fx0 - 5.2, by1 - 2.2, 28.8, fx0 - 1.0, by1 - 0.4, 31.2),
             box(fx0 - 5.2, by1 - 3.3, 29.4, fx0 - 1.0, by1 - 2.0, 30.6)]
    # J7 bezel NTC wire clips along bottom -Y dry wall between Slot 1 bottom posts
    for xc in (18.0, 30.0):
        adds.append(box(xc - 2.0, by0 - 0.2, 18.5, xc + 2.0, by0 + 3.0, 23.3))
        cuts += [box(xc - 2.2, by0 + 0.4, 19.7, xc + 2.2, by0 + 2.0, 22.1),
                 box(xc - 2.2, by0 + 1.9, 20.3, xc + 2.2, by0 + 3.1, 21.5)]
    # J10 250 V HV jumper clips isolated along right +X dry wall
    for yc in (21.0, 29.0):
        adds.append(box(bx1 - 3.6, yc - 2.0, 24.0, bx1 + 0.2, yc + 2.0, 31.5))
        cuts += [box(bx1 - 2.6, yc - 1.1, 23.8, bx1 - 0.5, yc + 1.1, 31.7),
                 box(bx1 - 3.7, yc - 0.6, 23.8, bx1 - 2.5, yc + 0.6, 31.7)]
    return adds, cuts


def shell(p: Params):
    c, t = p.pocket_clr, p.plate_t
    zr = p.z_lid_flange
    post_top = p.z_mod - p.shim_nom
    all_posts = [pt for k in range(p.n_modules) for pt in p.posts(k)] + tx_posts(p)
    posts = [cyl(x, y, t - 0.5, post_top, p.boss_d) for x, y in all_posts]
    body = rr_prism(p.outer, p.z_front, zr)
    cuts = [rr_prism(p.bore, t, zr).cut(*posts)]
    # Shallow 0.20 mm dry-side locator pocket on top +Y wall for 20 x 40 mm J8 capacitive submersion foil
    _, _, _, by1, _ = p.bore
    fx0, fz0, fx1, fz1 = p.foil_span()
    cuts.append(box(fx0, by1 - 0.1, fz0, fx1, by1 + p.foil_pocket_d, fz1))
    # Smooth straight pocket bores + rear D-flat insertion clearance past post inner edges
    for o in pockets(p):
        x0, y0, x1, y1, _ = o
        win = (x0 + p.lip_overlap, y0 + p.lip_overlap, x1 - p.lip_overlap, y1 - p.lip_overlap)
        cuts += [rr_prism(offset_rect(o, c), 0.0, zr),
                 box(win[0], win[1], p.z_front, win[2], win[3], 0.0),
                 tapered_window(win, p.lip_chamfer, p.z_front, p.z_front + p.lip_chamfer)]
    cuts += [cyl(x, y, post_top - p.insert_len - 1.0, post_top, p.insert_od) for x, y in all_posts]
    f = cut_all(body, cuts)
    clip_adds, clip_cuts = _wire_clips(p)
    adds = list(clip_adds)
    cx, cy, cz = clamp_centre(p)
    h, hz = p.clamp_pad / 2, min(p.clamp_pad, zr - p.z_front - 2.0) / 2
    adds.append(box(cx - h, cy - p.clamp_pad_t, cz - hz, cx + h, cy + 1.0, cz + hz))
    adds += _lug_solids(p, zr - p.lug_len, zr)
    f = fuse_all(f, adds)
    bot = cy - p.clamp_pad_t
    holes = list(clip_cuts) + [cyl(cx, cz, bot, bot + p.clamp_insert_len, p.clamp_insert_od, "Y"),
                               cyl(cx + 15.0, cz, bot, bot + 4.0, 4.0, "Y")]
    holes += [cyl(x, y, zr - p.m3_insert_len - 1.0, zr, p.m3_insert_od) for x, y in lugs(p)]
    return cut_all(f, holes)


def wetlink_xy(p: Params) -> tuple:
    x0, y0, x1, y1, _ = p.ring_inner
    return ((x0 + x1) / 2 - 20.0, y0 + 14.0)


def lid(p: Params):
    zf = p.z_lid_flange
    wx, wy = wetlink_xy(p)
    sx0, sy0, sz0, sx1, sy1, sz1 = p.strain_relief_box()
    dx0, dy0, dz0, dx1, dy1, dz1 = p.desiccant_box()
    bosses = [
        cyl(wx, wy, zf, zf + p.wetlink_panel, p.wetlink_spot),
        box(sx0, sy0, sz0, sx1, sy1, sz1 + 0.2),
        box(dx0, dy0, dz0, dx1, dy1, dz1 + 0.2),
    ]
    body = rr_prism(p.outer, zf, zf + p.lid_t).fuse(
        rr_ring(p.spigot, p.ring_inner, p.z_lid_spigot, zf), *_lug_solids(p, zf, zf + p.lid_t), *bosses
    )
    cuts = [
        rr_ring(p.spigot, p.groove_bottom, lid_groove_z(p), lid_groove_z(p) + p.oring_groove_w),
        cyl(wx, wy, zf - 1.0, zf + p.wetlink_panel + 1.0, p.wetlink_hole),
        # Zip-tie eyelet through internal Cat6 strain-relief tie-down boss (never enters lid thickness)
        box(sx0 + 1.1, sy0 - 0.1, sz0 + 1.4, sx1 - 1.1, sy1 + 0.1, sz0 + 3.2),
        # Ventilated desiccant-pack cage cavity + top drop-in slot + 3 horizontal breather slots
        box(dx0 + 0.9, dy0 + 1.0, dz0 + 1.0, dx1 - 0.9, dy1 + 0.1, dz1 - 1.0),
        *[box(dx0 - 0.1, dy0 + 2.5 + i * 6.0, dz0 + 2.2, dx0 + 1.1, dy0 + 5.5 + i * 6.0, dz1 - 2.2) for i in range(3)],
    ]
    cuts += [cyl(x, y, zf, zf + p.lid_t, 3.4) for x, y in lugs(p)]
    return cut_all(body, cuts)


def module_screw_slot(p: Params, x: float, y: float, z0: float, z1: float):
    return cyl(x, y, z0, z1, p.screw_hole_d)
