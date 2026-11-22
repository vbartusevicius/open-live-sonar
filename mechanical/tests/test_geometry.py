"""Geometry checks on the built CAD bodies (ADR-0028, docs/mechanical-fixing.md). MEC-1 relevant items only."""

import itertools
import math

from fls_mech import budget
from fls_mech import dummies as d
from fls_mech.dummies import spot_centres
from fls_mech.enclosure import edge_groove_z, lid_groove_z
from rays import first_wall, intervals

EPS_VOL = 0.01                                     # mm³: touching faces give 0, any real overlap is larger


def centres(compound, zmin=None):
    out = []
    for s in compound.Solids():
        bb = s.BoundingBox()
        if zmin is None or abs(bb.zmin - zmin) < 1e-6:
            out.append(((bb.xmin + bb.xmax) / 2, (bb.ymin + bb.ymax) / 2))
    return out


def test_pins_land_on_spot_centres(built):
    p, parts = built
    tips = []
    for k in range(p.n_modules):
        tips += centres(parts[f"pins-m{k + 1}"].shape, zmin=p.plate_t)
    spots = spot_centres(p)
    tab_pts = p.tabs()
    signal = [t for t in tips if min(math.dist(t, s) for s in spots) < 0.5]
    ground = [t for t in tips if t not in signal]
    assert len(signal) == len(spots) == p.channels * p.rows
    assert max(min(math.dist(t, s) for t in signal) for s in spots) < 1e-6
    assert len(ground) == len(tab_pts)
    for t in ground:
        assert min(math.dist(t, g) for g in tab_pts) < 1e-6
    xs, lim = budget.x_stack(p), list(budget.x_limits(p).values())
    assert xs["worst"] <= lim[0] and xs["rss"] <= lim[1]
    ys = budget.y_stack(p)
    assert ys["worst"] <= ys["limit"]


def test_pin_stroke_and_rib_support(built):
    p, parts = built
    plate_back = parts["array-plate"].shape.BoundingBox().zmax
    for k in range(p.n_modules):
        board = parts[f"module-m{k + 1}"].shape.BoundingBox()
        shim_top = parts[f"shims-m{k + 1}"].shape.BoundingBox().zmax
        assert abs(board.zmin - shim_top) < 1e-6, "module must sit on the shimmed posts"
        stroke = p.pin_free - (board.zmin - plate_back)
        assert p.pin_work[0] <= stroke <= p.pin_work[1]
        ribs = parts[f"ribs-m{k + 1}"].shape.Solids()
        pads = parts[f"pads-m{k + 1}"].shape.BoundingBox()
        assert len(ribs) == p.rows + 1
        assert abs(pads.zmin - plate_back) < 1e-6 and abs(pads.zmax - min(r.BoundingBox().zmin for r in ribs)) < 1e-6
        assert p.pin_free - (board.zmin - ribs[0].BoundingBox().zmin) <= p.pin_stroke_max, "rib = hard stop"
    ribs_y = sorted({round((r.BoundingBox().ymin + r.BoundingBox().ymax) / 2, 6)
                     for r in parts["ribs-m1"].shape.Solids()})
    rows = [(p.border + r * p.row_pitch, p.border + (r + 1) * p.row_pitch) for r in range(p.rows)]
    for y0, y1 in rows:                                 # every element bar rests on a rib at both ends
        assert any(abs(y - y0) < 1e-6 for y in ribs_y) and any(abs(y - y1) < 1e-6 for y in ribs_y)
    tx = d.tx_ribs(p)                                   # TX: two vertical ribs on the solid border, clear of the element
    el0, el1 = p.tx_x0 + p.tx_w / 2 - 0.75, p.tx_x0 + p.tx_w / 2 + 0.75
    assert len(tx) == 2 and all(r[3] - r[1] > 40 and (r[2] <= el0 or r[0] >= el1) for r in tx)
    for k in range(p.n_modules):                        # RX ribs stay within their module board
        bb, rb = parts[f"module-m{k + 1}"].shape.BoundingBox(), parts[f"ribs-m{k + 1}"].shape.BoundingBox()
        assert rb.xmin >= bb.xmin and rb.xmax <= bb.xmax
    tx_bb = parts["tx-rtv"].shape.BoundingBox()
    assert abs(tx_bb.zmin - plate_back) < 1e-6
    px, py = p.posts(0)[0]
    ring = (p.insert_od + p.boss_d) / 4
    post_top = intervals(parts["shell"].shape, (px + ring, py, 100.0), (0, 0, -1))[0]
    assert abs((100.0 - post_top[0]) - (p.z_mod - p.shim_nom)) < 1e-6
    for k in range(p.n_modules):                       # screwdriver access from the rear opening to every post
        for x, y in p.posts(k):
            assert not intervals(parts["shell"].shape, (x, y, p.z_mod), (0, 0, 1), p.z_lid_flange - p.z_mod)
    sw = budget.stroke_window(p)
    assert p.pin_work[0] <= sw["min"] and sw["max"] <= p.pin_work[1] and sw["bond_range"][0] > 0.1


def test_no_interference_between_bodies(built):
    _, parts = built
    clashes = []
    for a, b in itertools.combinations(parts.values(), 2):
        ba, bb = a.shape.BoundingBox(), b.shape.BoundingBox()
        if ba.xmax <= bb.xmin or bb.xmax <= ba.xmin or ba.ymax <= bb.ymin or bb.ymax <= ba.ymin \
                or ba.zmax <= bb.zmin or bb.zmax <= ba.zmin:
            continue
        v = a.shape.intersect(b.shape).Volume()
        if v > EPS_VOL:
            clashes.append((a.name, b.name, round(v, 3)))
    assert not clashes


def test_walls_at_least_3mm(built):
    p, parts = built
    x0, y0, x1, y1, _ = p.outer
    xc, yc = (x0 + x1) / 2, (y0 + y1) / 2
    h = parts["shell"].shape
    zs = [p.plate_t + f * (p.z_lid_flange - p.plate_t) for f in (0.05, 0.3, 0.5, 0.7, 0.95)]
    for z in zs:
        for xx in (x0 + 32, xc + 7, x1 - 32):            # clear of the lid lugs at x0 + 20, x1 - 20
            assert first_wall(h, (xx, y0 - 10, z), (0, 1, 0)) >= p.housing_wall - 1e-6
            assert first_wall(h, (xx, y1 + 30, z), (0, -1, 0)) >= p.housing_wall - 1e-6
        assert first_wall(h, (x0 - 10, yc - 12, z), (1, 0, 0)) >= p.housing_wall - 1e-6
        assert first_wall(h, (x1 + 10, yc - 12, z), (-1, 0, 0)) >= p.housing_wall - 1e-6
    for xx, yy in ((x0 + 2, yc), (xc, y0 + 2), (x1 - 2, yc + 12)):
        assert first_wall(h, (xx, yy, -50.0), (0, 0, 1)) >= p.housing_wall - 1e-6
    lid = parts["lid"].shape
    for xx, yy in ((x0 + 15, y0 + 15), (xc + 20, yc + 20), (x1 - 15, y1 - 15)):
        assert first_wall(lid, (xx, yy, 200.0), (0, 0, -1)) >= p.lid_t - 1e-6
    for name, (sag, stress) in budget.walls(p).items():
        assert sag < 0.5 and stress < 10.0, name           # PETG FDM, interlayer strength ≈ 20–30 MPa (est.)


def _gland(p, parts, part, z):
    x0, y0, x1, y1, _ = p.outer
    xc = (x0 + x1) / 2
    bore = intervals(parts["shell"].shape, (xc, y0 - 10, z), (0, 1, 0))[0][1] + y0 - 10
    groove = intervals(parts[part].shape, (xc, y0 - 10, z), (0, 1, 0))[0][0] + y0 - 10
    return groove - bore


def test_front_edge_seal(built):
    """The SUS304 bezel carries an external radial O-ring groove sealing against the smooth shell pocket bore (ADR-0035)."""
    p, parts = built
    zc = edge_groove_z(p) + p.eseal_groove_w / 2
    xc, yc = p.plate_w / 2, p.plate_h / 2
    for direction in ((0, -1, 0), (0, 1, 0), (-1, 0, 0), (1, 0, 0)):
        bore_r = intervals(parts["shell"].shape, (xc, yc, zc), direction)[0][0]
        bz_groove_r = max(iv[1] for iv in intervals(parts["rx-bezel"].shape, (xc, yc, zc), direction))
        gland = bore_r - bz_groove_r
        squeeze = (p.eseal_cs - gland) / p.eseal_cs
        assert 0.20 <= squeeze <= 0.30, (direction, gland, squeeze)
    es = budget.edge_seal(p)
    assert 0.15 <= es["min"] and es["max"] <= 0.35 and es["fill"] <= 0.85
    shell_vs_plate = parts["shell"].shape.intersect(parts["array-plate"].shape).Volume()
    assert shell_vs_plate < 1e-3, "the plate is not clamped or glued into the shell"
    assert "seal-bead" not in parts


def test_oring_compression_in_range(built):
    p, parts = built
    for part, z0 in (("lid", lid_groove_z(p)),):
        gland = _gland(p, parts, part, z0 + p.oring_groove_w / 2)
        squeeze = (p.oring_cs - gland) / p.oring_cs
        assert 0.20 <= squeeze <= 0.25, (part, gland, squeeze)
    o = budget.oring(p)
    assert 0.15 <= o["min"] and o["max"] <= 0.30 and o["fill"] <= 0.85


def test_slot_pitch_and_bolt_alignment(built):
    p, parts = built
    xs = [(parts[f"module-m{k + 1}"].shape.BoundingBox().xmin + parts[f"module-m{k + 1}"].shape.BoundingBox().xmax) / 2
          for k in range(p.n_modules)]
    for a, b in zip(xs, xs[1:]):
        assert abs((b - a) - 32 * p.pitch) < 1e-6         # 47.68 mm (ADR-0033): identical swappable modules
        assert abs((b - a) - 47.68) < 0.05
    for k in range(p.n_modules - 1):
        gap = parts[f"module-m{k + 2}"].shape.BoundingBox().xmin - parts[f"module-m{k + 1}"].shape.BoundingBox().xmax
        assert gap > 0.3
    assert all("dowels" not in name for name in parts)
    assert p.screw_hole_d == p.screw_slot[0] == p.screw_slot[1] and p.screw_d < p.screw_hole_d <= 2.70


def test_step_colours_by_material(built):
    from fls_mech.makers import MATERIALS, material_of
    p, parts = built
    mats = {name: material_of(name, p) for name in parts}
    colours = {m: MATERIALS[m][0] for m in set(mats.values())}
    case_mat = "pc" if p.frame_process == "cnc-pc" else "asa"
    groups = ("fr4", case_mat, "steel", "silicone", "elastomer", "pzt")
    assert all(g in colours for g in groups)
    assert len({colours[g] for g in groups}) == len(groups), "PCB, case, steel, RTV, O-rings, PZT must differ"


def test_tx_board_built_like_the_modules(built):
    """TX board = module recipe on an 11 mm board: ribs + RTV, standoffs (own part, brass), stacked bar, shims."""
    from fls_mech.makers import material_of
    p, parts = built
    for name in ("tx-ribs", "tx-rtv", "tx-standoffs", "tx-stiffener", "tx-shims"):
        assert name in parts, name
    assert material_of("tx-standoffs", p) == material_of("standoffs-m1", p) == "brass"
    assert material_of("tx-stiffener", p) == material_of("stiffeners-m1", p)
    assert len(parts["tx-stiffener"].shape.Solids()) == p.stiff_layers       # bar layers only, no standoffs inside


def test_tx_return_has_ground_pins(built):
    """The TX strip's common front electrode needs a return path: 2 ground tabs, each under a TX-board pin, clear of
    the TX ribs and inside the strip's end borders."""
    p, parts = built
    tabs = p.tx_tabs()
    assert len(tabs) == 2
    tips = [s.Center() for s in parts["tx-pins"].shape.Solids() if s.BoundingBox().zmin < p.plate_t + 0.01]
    for x, y in tabs:
        assert any(abs(t.x - x) < 0.01 and abs(t.y - y) < 0.01 for t in tips), (x, y)
        assert p.tab_h / 2 <= y <= p.border - p.tab_h / 2 or p.tx_h - p.border + p.tab_h / 2 <= y
        for x0, _, x1, _ in d.tx_ribs(p):
            assert x + p.tab_w / 2 <= x0 or x - p.tab_w / 2 >= x1, "tab under a TX rib"


def test_edge_pins_clear_the_module_board_edge(built):
    """Edge-column spots + pins move inward: the 0.9 mm edge pad keeps ≥ 0.2 mm copper (JLCPCB min) to the board
    edge, and the shifted spot stays inside the element electrode for the widest kerf."""
    p, _ = built
    for k in range(p.n_modules):
        x0, x1 = p.mod_x0(k), p.mod_x0(k) + p.mod_w
        gap = min(min(x - x0, x1 - x) for x, _ in p.pin_xy(k)) - 0.9 / 2
        assert gap >= 0.2, gap
    el_half = (p.pitch - 0.25) / 2 - p.electrode_inset
    assert p.edge_spot_shift + p.spot_w / 2 <= el_half + 1e-9
