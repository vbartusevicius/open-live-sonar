"""Fit-check bodies (never printed): plate, TX strip, module + pins, stiffeners, carrier, Colorlight i5, seals."""

import cadquery as cq

from .geom import box, compound, cut_all, cyl, fuse_all, rect_ring, rr_prism, rr_ring
from .params import Params, offset_rect
from .enclosure import clamp_centre, edge_groove_z, lid_groove_z, module_screw_slot, pockets, tx_posts, wetlink_xy


def _cartridge_parts(inner_wall: tuple, p: Params, bw: float, lip_ov: float) -> tuple:
    """Flat L-shaped SUS304 bezel + 1.0 mm Hard PU perimeter fill + uniform 6.80 mm vendor plate resting on L-lip."""
    ix0, iy0, ix1, iy1, _ = inner_wall
    bg, lt = p.bezel_gap, p.bezel_lip_t
    outer = offset_rect(inner_wall, bw)
    inner_pzt = (ix0 + bg, iy0 + bg, ix1 - bg, iy1 - bg, p.pzt_corner_r)
    inner_lip = (ix0 + bg + lip_ov, iy0 + bg + lip_ov, ix1 - bg - lip_ov, iy1 - bg - lip_ov, max(0.8, p.pzt_corner_r - lip_ov))

    blank = cq.Workplane(obj=rr_prism(outer, 0.0, p.plate_t)).faces(">Z").edges().chamfer(0.3).val()
    bezel = blank.cut(rr_prism(inner_lip, -0.1, p.plate_t + 0.1)).cut(rr_prism(inner_wall, lt, p.plate_t + 0.1))
    gz = edge_groove_z(p)
    groove = rr_ring(offset_rect(outer, 0.5), offset_rect(outer, -p.bezel_groove_depth), gz, gz + p.eseal_groove_w)
    bezel = bezel.cut(groove).clean()

    # 1.0 mm rigid Hard PU channel (z = lt..plate_t) poured from the back; dammed at z = lt by the soft PU resting on L-lip
    hard_pu = rr_ring(inner_wall, inner_pzt, lt, p.plate_t)
    # Uniform flat 6.80 mm vendor plate (1.0 mm soft PU + 1.5 mm matching + 4.3 mm PZT) from z = lt..plate_t
    core = rr_prism(inner_pzt, lt, p.plate_t)
    return bezel, hard_pu, core


def rx_bezel(p: Params):
    return _cartridge_parts(p.rx_inner_wall, p, p.bezel_wall, p.bezel_lip_overlap)[0]


def rx_epoxy(p: Params):
    return _cartridge_parts(p.rx_inner_wall, p, p.bezel_wall, p.bezel_lip_overlap)[1]


def plate(p: Params):
    return _cartridge_parts(p.rx_inner_wall, p, p.bezel_wall, p.bezel_lip_overlap)[2]


def spot_centres(p: Params) -> list:
    """Gold spot centres (x, y) on the plate back, from the RFQ grid: column centre, row centre."""
    return [(p.spot_x(c), p.row_y(r)) for c in range(p.n_modules * p.cols_per_module) for r in range(p.rows)]


def tx_bezel(p: Params):
    return _cartridge_parts(p.tx_inner_wall, p, p.bezel_wall_32, p.bezel_lip_overlap_32)[0]


def tx_epoxy(p: Params):
    return _cartridge_parts(p.tx_inner_wall, p, p.bezel_wall_32, p.bezel_lip_overlap_32)[1]


def tx_strip(p: Params):
    return _cartridge_parts(p.tx_inner_wall, p, p.bezel_wall_32, p.bezel_lip_overlap_32)[2]


def module_board(p: Params, k: int):
    x0, z = p.mod_x0(k), p.z_mod
    b = box(x0, -p.mod_ear, z, x0 + p.mod_w, p.plate_h + p.mod_ear, z + p.mod_t)
    cuts = [module_screw_slot(p, x, y, z - 0.1, z + p.mod_t + 0.1) for x, y in p.posts(k)]
    return cut_all(b, cuts)


def pin_xy(p: Params, k: int) -> list:
    return p.pin_xy(k)


def ground_xy(p: Params, k: int) -> list:
    return p.ground_xy(k)


def pins(p: Params, k: int):
    zb = p.z_mod - 2.0
    out = []
    for x, y in pin_xy(p, k) + ground_xy(p, k):
        out += [cyl(x, y, zb, p.z_mod, p.pin_barrel_d), cyl(x, y, p.plate_t, zb, p.pin_tip_d)]
    return compound(out)


def ribs(p: Params, k: int):
    """Support ribs on the module front: border lines + row kerfs; every element bar rests on two (ADR-0029)."""
    x0, x1 = p.rib_span(k)
    z1 = p.z_mod
    return compound([box(x0, y - p.rib_w / 2, z1 - p.rib_h, x1, y + p.rib_w / 2, z1) for y in p.rib_lines()])


def pads(p: Params, k: int):
    """Cork-rubber isolation pads on the ribs, bonded to rib and plate: the only contact with the element backs."""
    x0, x1 = p.rib_span(k)
    return compound([box(x0, y - p.rib_w / 2, p.plate_t, x1, y + p.rib_w / 2, p.plate_t + p.pad_t)
                     for y in p.rib_lines()])


def tx_ribs(p: Params) -> list:
    """TX support: two vertical ribs + RTV on the strip's solid border either side of the element (owner choice).
    Returns (x0, y0, x1, y1) footprints."""
    cx, h = p.tx_x0 + p.tx_w / 2, p.rib_w / 2
    return [(cx + s * 3.5 - h, p.rib_end_clr + p.plate_corner_r, cx + s * 3.5 + h,
             p.plate_h - p.rib_end_clr - p.plate_corner_r) for s in (-1, 1)]


def tx_board(p: Params):
    """Small TX contact PCB on two posts: spring pin(s) + 2 ground-tab pins, ribs + RTV as on the modules."""
    cx, z = p.tx_x0 + p.tx_w / 2, p.z_mod
    b = box(cx - p.tx_pcb_in, -p.mod_ear, z, cx + p.tx_pcb_out, p.plate_h + p.mod_ear, z + p.mod_t)
    b = cut_all(b, [cyl(x, y, z - 0.1, z + p.mod_t + 0.1, p.screw_hole_d) for x, y in tx_posts(p)])
    pins_ = []
    for x, y in [(cx, p.border + (sec + 0.5) * p.row_pitch) for sec in range(p.rows)] + p.tx_tabs():
        pins_ += [cyl(x, y, z - 2.0, z, p.pin_barrel_d), cyl(x, y, p.plate_t, z - 2.0, p.pin_tip_d)]
    fp = tx_ribs(p)
    ribs_ = [box(a, b_, z - p.rib_h, c, d, z) for a, b_, c, d in fp]
    ribs_ = ribs_[0].fuse(*ribs_[1:]).clean()
    rtv_ = [box(a, b_, p.plate_t, c, d, p.plate_t + p.pad_t) for a, b_, c, d in fp]
    rtv_ = rtv_[0].fuse(*rtv_[1:]).clean()
    shims_ = [cyl(x, y, z - p.shim_nom, z, 5.0).cut(cyl(x, y, z - p.shim_nom, z, 2.7)) for x, y in tx_posts(p)]
    h = p.tx_bar_w / 2
    so_xy = p.tx_standoffs()
    post_ys = {-p.post_y, p.plate_h + p.post_y}
    layers = []
    for layer in range(p.stiff_layers):
        zb = p.z_tx_bar0 + layer * p.stiff_t
        bl = box(cx - h, -p.mod_ear, zb, cx + h, p.plate_h + p.mod_ear, zb + p.stiff_t)
        holes = [cyl(x, y, zb, zb + p.stiff_t, 2.7 if any(abs(y - py) < 1e-6 for py in post_ys) else 2.4)
                 for x, y in so_xy]
        layers.append(cut_all(bl, holes))
    z1 = z + p.mod_t
    so = compound([cyl(x, y, z1, z1 + p.standoff_h, p.standoff_d).cut(cyl(x, y, z1, z1 + p.standoff_h, 2.2))
                   for x, y in so_xy])
    bar = compound(layers)
    return b, compound(pins_), ribs_, rtv_, compound(shims_), bar, so


def tx_connector(p: Params):
    """JST XH 2-pin (or 4-pin) HV connector + mated plug, in the strip beside the TX bar (matches place.tx)."""
    x = p.tx_x0 + p.tx_w / 2 + p.tx_bar_w / 2 + 4.25
    z1 = p.z_mod + p.mod_t
    hy = 3.7 if p.rows == 1 else 6.2
    return box(x - 2.875, p.plate_h / 2 - hy, z1, x + 2.875, p.plate_h / 2 + hy, z1 + p.tx_conn_h)


def shims(p: Params, k: int):
    z = p.z_mod
    rings = [cyl(x, y, z - p.shim_nom, z, 5.0).cut(cyl(x, y, z - p.shim_nom, z, 2.7)) for x, y in p.posts(k)]
    return compound(rings)


def stiffeners(p: Params, k: int):
    """Metal: 2 bars of stacked sheet layers on standoffs, post to post. ASA: one printed ladder on the board."""
    c, h = p.slot_centre(k), p.stiff_w / 2
    if p.stiff_material == "asa":
        z0 = p.z_adc + p.adc_t
        beams = [box(c + s * p.post_dx - h, -p.mod_ear, z0, c + s * p.post_dx + h, p.plate_h + p.mod_ear, z0 + p.stiff_t)
                 for s in (-1, 1)]
        xi = p.post_dx - h
        cross = [box(c - xi, y - p.xbeam_w / 2, z0, c + xi, y + p.xbeam_w / 2, z0 + p.stiff_t) for y in p.rib_lines()]
        return beams[0].fuse(beams[1], *cross).clean()
    post_ys = {-p.post_y, p.plate_h + p.post_y}
    bars = []
    for s in (-1, 1):
        x = c + s * p.post_dx
        for layer in range(p.stiff_layers):
            z0 = p.z_bar0 + layer * p.stiff_t
            bar = box(x - h, -p.mod_ear, z0, x + h, p.plate_h + p.mod_ear, z0 + p.stiff_t)
            holes = [cyl(xx, y, z0, z0 + p.stiff_t, 2.7 if any(abs(y - py) < 1e-6 for py in post_ys) else 2.4)
                     for xx, y in p.standoffs(k) if abs(xx - x) < 1e-6]
            bars.append(cut_all(bar, holes))
    return compound(bars)


def standoffs(p: Params, k: int):
    """Inner rib-line rows clamp the ADC board; outer post columns span directly from module to bar/ladder."""
    z_m = p.z_mod + p.mod_t
    rows = [z_m] + ([p.z_adc + p.adc_t] if p.stiff_material != "asa" else [])
    inner = [cyl(x, y, z0, z0 + p.standoff_h, p.standoff_d).cut(cyl(x, y, z0, z0 + p.standoff_h, 2.2))
             for z0 in rows for x, y in p.adc_standoffs(k)]
    z_post_top = p.z_bar0 if p.stiff_material != "asa" else p.z_adc + p.adc_t
    outer = [cyl(x, y, z_m, z_post_top, p.standoff_d).cut(cyl(x, y, z_m, z_post_top, 2.6))
             for x, y in p.posts(k)]
    return compound(inner + outer)


def adc_board(p: Params, k: int):
    """Per-module back board (Tayloe, anti-alias, ADCs, power, clock, stacker; ADR-0032), full 75 mm with post holes."""
    x0, z = p.mod_x0(k), p.z_adc
    y0, y1 = -p.mod_ear + p.adc_trim, p.plate_h + p.mod_ear - p.adc_trim
    b = box(x0, y0, z, x0 + p.mod_w, y1, z + p.adc_t)
    cuts = [cyl(x, y, z - 0.1, z + p.adc_t + 0.1, 2.4) for x, y in p.adc_standoffs(k)]
    if p.adc_trim < p.mod_ear - p.post_y + (p.standoff_d + 0.8) / 2:
        cuts += [cyl(x, y, z - 0.1, z + p.adc_t + 0.1, p.standoff_d + 0.8) for x, y in p.posts(k)]
    return cut_all(b, cuts)


def b2b(p: Params, k: int):
    """Front ↔ ADC board connector pair (mated), at the slot centre between the bar lines."""
    c, y = p.slot_centre(k), p.plate_h / 2
    return box(c - p.b2b_w / 2, y - p.b2b_d / 2, p.z_mod + p.mod_t, c + p.b2b_w / 2, y + p.b2b_d / 2, p.z_adc)


def stacker(p: Params, k: int):
    c, y = p.slot_centre(k), p.plate_h / 2
    return box(c - 12, y - 3, p.z_adc + p.adc_t, c + 12, y + 3, p.z_car)


def carrier_standoffs(p: Params):
    """4 x 3 mm M2.5 standoffs atop the outer corner post/bar stacks carrying the carrier PCB."""
    return compound([cyl(x, y, p.z_bar_top, p.z_car, 4.5).cut(cyl(x, y, p.z_bar_top, p.z_car, 2.6))
                     for x, y in p.carrier_mounts()])


def carrier(p: Params):
    x0, y0, x1, y1, _ = p.carrier_rect
    b = box(x0, y0, p.z_car, x1, y1, p.z_car + p.car_t)
    holes = [cyl(x, y, p.z_car - 0.1, p.z_car + p.car_t + 0.1, 2.7) for x, y in p.carrier_mounts()]
    return cut_all(b, holes)


def colorlight(p: Params):
    cx, cy, sy_sock = p.sodimm_xy
    z = p.z_car + p.car_t
    w, h = p.i5_w / 2, p.i5_h / 2
    sock = box(cx - w - 0.9, sy_sock - 5.0, z, cx + w + 0.9, sy_sock + 3.6, z + p.socket_h)
    arms = [box(cx + s * (w - 0.4) - 1.3, sy_sock - 25.0, z, cx + s * (w - 0.4) + 1.3, sy_sock - 5.0, z + p.socket_h)
            for s in (-1, 1)]
    board = box(cx - w, cy - h, z + p.socket_h, cx + w, cy + h, z + p.socket_h + p.i5_t)
    bot_parts = box(cx - w + 3, cy - h + 2, z + p.socket_h - p.i5_bot_parts_h, cx + w - 3, sy_sock - 5.2, z + p.socket_h)
    zt = z + p.socket_h + p.i5_t
    top_parts = box(cx - w + 4, cy - h + 2, zt, cx + w - 4, cy + h - 2, zt + p.i5_parts_h)
    return compound([sock, *arms, board, bot_parts, top_parts])


def oring(p: Params, z_groove: float):
    width = 3.14159 * (p.oring_cs / 2) ** 2 / p.gland_l      # compressed, area-preserving
    zc = z_groove + p.oring_groove_w / 2
    return rr_ring(p.bore, p.groove_bottom, zc - width / 2, zc + width / 2)


def orings(p: Params) -> list:
    return [oring(p, lid_groove_z(p))]


def edge_orings(p: Params):
    """Front seals: radial O-rings seated in the external bezel perimeter grooves, compressed against smooth shell bores."""
    width = 3.14159 * (p.eseal_cs / 2) ** 2 / p.eseal_l
    zc = edge_groove_z(p) + p.eseal_groove_w / 2
    return compound([rr_ring(offset_rect(o, p.pocket_clr), offset_rect(o, -p.bezel_groove_depth), zc - width / 2,
                             zc + width / 2) for o in pockets(p)])


def _m10_nut(x: float, y: float, z0: float, z1: float, od: float = 18.0, flats: float = 16.0, slot_w: float = 0.0):
    n = cyl(x, y, z0, z1, od)
    cuts = [box(x - od, y + flats / 2, z0 - 0.1, x + od, y + od, z1 + 0.1),
            box(x - od, y - od, z0 - 0.1, x + od, y - flats / 2, z1 + 0.1)]
    if slot_w > 0:
        cuts.append(box(x - od, y - slot_w / 2, z0 - 0.1, x, y + slot_w / 2, z1 + 0.1))
    return cut_all(n, cuts)


def wetlink_penetrator(p: Params) -> tuple:
    """Blue Robotics WetLink M10 penetrator + inner slotted M10 nut + AS568-013 bulkhead O-ring."""
    wx, wy = wetlink_xy(p)
    zf = p.z_lid_flange
    z_out = zf + p.wetlink_panel
    nut_h = p.m10_stem_l - p.wetlink_panel
    stem = cyl(wx, wy, zf - nut_h, z_out + 0.05, 9.9)
    nut = _m10_nut(wx, wy, zf - nut_h, zf - 0.04, p.m10_nut_od, p.m10_nut_flats, slot_w=5.0)
    flange = _m10_nut(wx, wy, z_out + 0.04, z_out + 8.0, p.m10_nut_od, p.m10_nut_flats)
    flange = flange.cut(cyl(wx, wy, z_out + 0.02, z_out + 1.40, 14.4)).clean()
    plug = cyl(wx, wy, z_out + 8.0, z_out + 20.0, 14.0)
    body = fuse_all(stem, [nut, flange, plug]).cut(cyl(wx, wy, zf - nut_h - 0.1, z_out + 20.1, 4.8)).clean()
    oring_wlp = cyl(wx, wy, z_out + 0.06, z_out + 1.34, 14.2).cut(cyl(wx, wy, z_out, z_out + 1.4, 10.2)).clean()
    return body, oring_wlp


def submersion_foil(p: Params):
    """20 x 40 mm 3M 1181 copper capacitive submersion foil seated in the 0.20 mm dry-side +Y wall pocket."""
    _, _, _, by1, _ = p.bore
    fx0, fz0, fx1, fz1 = p.foil_span()
    return box(fx0 + 0.15, by1 + 0.08, fz0 + 0.15, fx1 - 0.15, by1 + 0.16, fz1 - 0.15)


def desiccant_pack(p: Params):
    """0.5-1.0 g Tyvek silica-gel desiccant packet seated inside the lid's ventilated dry-cavity cage."""
    dx0, dy0, dz0, dx1, dy1, dz1 = p.desiccant_box()
    return box(dx0 + 1.1, dy0 + 1.2, dz0 + 1.2, dx1 - 1.1, dy1 - 1.2, dz1 - 1.2)


def empty_slot_spacer(p: Params):
    """Orderable JLCCNC SUS304 post spacer (Ø6.0 x Ø2.70 x 18.20 mm) for unpopulated slots under carrier-128."""
    h = p.empty_slot_spacer_h
    return cyl(0.0, 0.0, 0.0, h, 6.0).cut(cyl(0.0, 0.0, -0.1, h + 0.1, 2.7)).clean()


def clamp_parts(p: Params) -> dict:
    """Bottom (-Y) SUS304 360-deg rotation + +-30-deg fine-tilt mount for Ø7.0 mm riverbed pole w/ M8 female top."""
    cx, cy_out, cz = clamp_centre(p)
    yt = cy_out - p.clamp_pad_t - 0.05
    # 1. Base plate + downward clevis ears + M4 fine-tilt micrometer tab (mates to bottom -Y pad, opposite +Y foil)
    base_pl = box(cx - 19.5, yt - 6.0, cz - 19.0, cx + 19.5, yt, cz + 19.0)
    ears = [box(cx + s * 11.0 - 3.0, yt - 28.0, cz - 14.0, cx + s * 11.0 + 3.0, yt - 6.0, cz + 14.0) for s in (-1, 1)]
    tab = box(cx - 7.5, yt - 16.0, cz + 11.0, cx + 7.5, yt - 6.0, cz + 19.0)
    base = cut_all(fuse_all(base_pl, [*ears, tab]), [
        cyl(cx, cz, yt - 6.1, yt + 0.1, 6.6, "Y"),
        cyl(cx + 15.0, cz, yt - 6.1, yt + 0.1, 4.0, "Y"),
        cyl(yt - 19.0, cz, cx - 15.0, cx + 15.0, 6.2, "X"),
        cyl(yt - 19.0, cz - 9.5, cx - 15.0, cx + 15.0, 6.2, "X"),
        cyl(cx, yt - 12.0, cz + 10.9, cz + 19.1, 3.3, "Z"),
    ])
    # 2. Tilt tongue + Ø34 mm 360-deg azimuth swivel hub: central M8 bore threads onto pole's top M8 female socket
    tongue = box(cx - 7.6, yt - 32.0, cz - 12.5, cx + 7.6, yt - 12.5, cz + 10.5)
    hub = cyl(cx, cz, yt - 38.0, yt - 32.0, 34.0, "Y")
    swivel = cut_all(fuse_all(tongue, [hub]), [
        cyl(yt - 19.0, cz, cx - 8.0, cx + 8.0, 6.2, "X"),
        cyl(cx, cz, yt - 32.1, yt - 25.0, 13.5, "Y"),
        cyl(cx, cz, yt - 38.1, yt - 31.9, 8.2, "Y"),
    ])
    # 3. Split Ø7.0 mm pole-hugging V-jaw (bolts under M8 swivel hub; hugs Ø7.0 mm shaft at z_pole behind rear lid)
    z_pole = p.z_lid_flange + p.lid_t + 8.0
    jaw_arm = box(cx - 14.0, yt - 44.2, cz - 12.0, cx + 14.0, yt - 38.2, z_pole - 0.5)
    jaw_back = box(cx - 14.0, yt - 56.2, z_pole - 8.5, cx + 14.0, yt - 32.2, z_pole - 0.5)
    jaw_fixed = cut_all(fuse_all(jaw_arm, [jaw_back]), [
        cyl(cx, cz, yt - 44.3, yt - 38.1, 8.2, "Y"),
        cyl(cx, z_pole, yt - 56.5, yt - 32.0, p.pole_d_nom, "Y"),
        *[cyl(cx + s * 9.5, yt - 44.2, z_pole - 8.6, z_pole - 0.4, 4.2, "Z") for s in (-1, 1)],
    ])
    jaw_cap = cut_all(box(cx - 14.0, yt - 56.2, z_pole + 0.5, cx + 14.0, yt - 32.2, z_pole + 8.5), [
        cyl(cx, z_pole, yt - 56.5, yt - 32.0, p.pole_d_nom, "Y"),
        *[cyl(cx + s * 9.5, yt - 44.2, z_pole + 0.4, z_pole + 8.6, 5.3, "Z") for s in (-1, 1)],
    ])
    return {
        "clamp-base-plate": base,
        "clamp-tilt-swivel": swivel,
        "clamp-jaw-fixed": jaw_fixed,
        "clamp-jaw-cap": jaw_cap,
    }
