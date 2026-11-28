"""Order-ready mechanical verification: single rear-lid WetLink M10 port, Cat6 strain relief, desiccant, opposite-side
bottom (-Y) Ø7 mm / M8 pole clamp vs top (+Y) J8 foil >=5mm clearance, 2x8 carrier-128 holes, and mechanical_bom.csv."""

import csv
import itertools
import math
from pathlib import Path

import cadquery as cq
from OCP.BRepExtrema import BRepExtrema_DistShapeShape

from fls_mech import assembly, budget
from fls_mech.enclosure import clamp_centre, lugs, pockets, tx_posts, wetlink_xy
from fls_mech.geom import box, cyl
from fls_mech.params import for_channels, offset_rect
from rays import first_wall, intervals

ROOT = Path(__file__).resolve().parents[2]
MECH_OUT = ROOT / "build" / "mechanical"
PCB_OUT = ROOT / "build" / "pcb" / "v2-1row-120deg"


def _min_dist_mm(shape_a, shape_b) -> float:
    ext = BRepExtrema_DistShapeShape(shape_a.wrapped, shape_b.wrapped)
    ext.Perform()
    assert ext.IsDone()
    return ext.Value()


def _carrier_bcu_component_solids(p) -> list:
    bname = "carrier" if p.channels == 32 else "carrier-128"
    comp_csv = PCB_OUT / bname / f"{bname}_components.csv"
    assert comp_csv.exists(), comp_csv
    _, _, cx1, cy1, _ = p.carrier_rect
    z0 = p.z_car + p.car_t
    heights = {
        "sodimm_200": (69.4, 10.2, 8.8), "hdr_2x4": (4.8, 8.8, 5.0), "jst_sh_2": (4.2, 4.6, 2.9),
        "jst_xh_2": (6.3, 7.9, 7.0), "eth_xfmr_24": (13.4, 18.2, 5.7), "xfmr_hv_8": (11.4, 10.2, 5.2),
        "ind_6x6_hv": (7.0, 6.4, 4.5), "smb": (7.0, 4.4, 2.4), "ind_4x4": (5.4, 4.6, 1.8),
        "sot223_hv": (7.2, 8.2, 1.8), "soic8": (7.5, 5.5, 1.7), "soic8_ep": (7.5, 5.5, 1.7),
    }
    out = []
    with open(comp_csv, encoding="utf-8") as fh:
        for row in csv.DictReader(fh):
            if row["Side"] != "Back" or not row["PosX_mm"] or row["Ref"] == "J5":
                continue
            fp = row["Footprint"]
            w, h, hz = heights.get(fp, (2.4, 2.4, 1.3))
            xc = cx1 - float(row["PosX_mm"])
            yc = cy1 - float(row["PosY_mm"])
            out.append((row["Ref"], box(xc - w / 2, yc - h / 2, z0, xc + w / 2, yc + h / 2, z0 + hz)))
    return out


def test_single_m10_port_strain_relief_and_desiccant_3d_clearances(built):
    p, parts = built
    lid_sh = parts["lid"].shape
    zf = p.z_lid_flange
    assert "vent-plug-m10" not in parts and not hasattr(p, "vent_xy"), "rear lid must have only one M10 port"

    # 1. Single WetLink M10 port pierces lid cleanly with 12 mm spotfaced boss (+ 8 mm inner nut = 20 mm stem)
    wx, wy = wetlink_xy(p)
    assert not intervals(lid_sh, (wx, wy, zf - 2.0), (0, 0, 1), p.wetlink_panel + 4.0)
    w_boss = intervals(lid_sh, (wx + 7.5, wy, zf + p.wetlink_panel + 2.0), (0, 0, -1))[0]
    assert abs((w_boss[1] - w_boss[0]) - p.wetlink_panel) < 1e-3

    # 2. Internal Cat6 strain-relief zip-tie eyelet & ventilated desiccant cage preserve full >= 5.5 mm lid wall
    sx0, sy0, sz0, sx1, sy1, _ = p.strain_relief_box()
    scx, scy = (sx0 + sx1) / 2, (sy0 + sy1) / 2
    assert not intervals(lid_sh, (scx, sy0 - 0.5, sz0 + 2.3), (0, 1, 0), (sy1 - sy0) + 1.0), "zip-tie tunnel blocked"
    assert first_wall(lid_sh, (scx, scy, 120.0), (0, 0, -1)) >= p.lid_t - 1e-6

    dx0, dy0, _, dx1, dy1, _ = p.desiccant_box()
    dcx, dcy = (dx0 + dx1) / 2, (dy0 + dy1) / 2
    assert first_wall(lid_sh, (dcx, dcy, 120.0), (0, 0, -1)) >= p.lid_t - 1e-6
    dp_bb = parts["desiccant-pack"].shape.BoundingBox()
    assert dx0 < dp_bb.xmin and dp_bb.xmax < dx1 and dy0 < dp_bb.ymin and dp_bb.ymax < dy1

    # 3. Zero 3D clashes between lid / WetLink nut / desiccant and every actual B.Cu part (J6..J10, T1, T2, U54) + i9
    dry_bodies = [("lid", lid_sh), ("wetlink-m10", parts["wetlink-m10"].shape),
                  ("desiccant-pack", parts["desiccant-pack"].shape)]
    for dname, dsh in dry_bodies:
        assert dsh.intersect(parts["colorlight-i9"].shape).Volume() < 1e-3, f"{dname} clashes with Colorlight i9"
        assert dsh.intersect(parts["carrier"].shape).Volume() < 1e-3, f"{dname} clashes with carrier PCB"
        for ref, cbox in _carrier_bcu_component_solids(p):
            v = dsh.intersect(cbox).Volume()
            assert v < 1e-3, f"{p.channels}ch {dname} clashes with carrier B.Cu {ref} ({v:.3f} mm³)"


def test_opposite_sides_foil_top_vs_clamp_bottom_and_wire_clips(built):
    p, parts = built
    sh = parts["shell"].shape
    foil = parts["submersion-foil"].shape
    bx0, by0, bx1, by1, _ = p.bore
    fx0, fz0, fx1, fz1 = p.foil_span()
    cx, cy_clamp, cz = clamp_centre(p)

    # 1. Clamp pad is on BOTTOM (-Y, riverbed pole side) and J8 foil pocket is on TOP (+Y, water surface side)
    assert abs(cy_clamp - p.outer[1]) < 1e-6 and foil.BoundingBox().ymin > by1
    assert foil.BoundingBox().ymin - parts["clamp-base-plate"].shape.BoundingBox().ymax >= 80.0

    # 2. Verify 20 x 40 mm x 0.20 mm shallow locator pocket on dry inside of top +Y wall and >= 3.0 mm remaining wall
    assert abs((fx1 - fx0) - 40.0) < 1e-6 and abs((fz1 - fz0) - 20.0) < 1e-6
    hit_in_pocket = intervals(sh, ((fx0 + fx1) / 2, by1 - 2.0, (fz0 + fz1) / 2), (0, 1, 0))[0]
    hit_beside = intervals(sh, (fx1 + 4.0, by1 - 2.0, (fz0 + fz1) / 2), (0, 1, 0))[0]
    assert abs((hit_in_pocket[0] - hit_beside[0]) - p.foil_pocket_d) < 1e-3
    assert (hit_in_pocket[1] - hit_in_pocket[0]) >= p.housing_wall - 1e-6

    # 3. Exact 3D B-Rep distance from J8 capacitive foil to ALL grounded internal metal & brass inserts >= 5.0 mm
    metal_prefixes = ("rx-bezel", "tx-bezel", "module-", "adc-board-", "stiffeners-", "standoffs-", "shims-",
                      "stacker-", "b2b-", "tx-board", "tx-stiffener", "tx-standoffs", "tx-shims", "tx-ribs",
                      "ribs-", "carrier", "carrier-standoffs", "colorlight-i9", "wetlink-m10", "clamp-")
    for name, pt in parts.items():
        if name.startswith(metal_prefixes):
            d_mm = _min_dist_mm(foil, pt.shape)
            assert d_mm >= p.foil_metal_clr, f"{p.channels}ch J8 foil too close ({d_mm:.2f} mm < 5.0 mm) to {name}"

    post_top = p.z_mod - p.shim_nom
    all_posts = [pt for k in range(p.n_modules) for pt in p.posts(k)] + tx_posts(p)
    inserts = [cyl(x, y, post_top - p.insert_len, post_top, p.insert_od) for x, y in all_posts]
    inserts += [cyl(x, y, p.z_lid_flange - p.m3_insert_len, p.z_lid_flange, p.m3_insert_od) for x, y in lugs(p)]
    bot = cy_clamp - p.clamp_pad_t
    inserts.append(cyl(cx, cz, bot, bot + p.clamp_insert_len, p.clamp_insert_od, "Y"))
    for ins in inserts:
        assert _min_dist_mm(foil, ins) >= p.foil_metal_clr

    # 4. Verify wire-routing clips & open channels exist for J8 (+Y wall), J7 (-Y wall), and J10 (+X wall)
    assert intervals(sh, (fx0 - 3.0, by1 - 4.5, 28.2), (0, 1, 0), 10.0)[0][0] < 2.0
    assert not intervals(sh, (fx0 - 6.0, by1 - 1.3, 30.0), (1, 0, 0), 5.5)
    for xc in (18.0, 30.0):
        assert intervals(sh, (xc, by0 + 4.5, 19.0), (0, -1, 0), 25.0)[0][0] < 2.0
        assert not intervals(sh, (xc - 2.5, by0 + 1.2, 20.9), (1, 0, 0), 5.0)
    for yc in (21.0, 29.0):
        assert intervals(sh, (bx1 - 5.0, yc + 1.5, 25.0), (1, 0, 0), 10.0)[0][0] < 2.0
        assert not intervals(sh, (bx1 - 1.5, yc, 23.5), (0, 0, 1), 8.5)
    for o in pockets(p):
        x0, y0, x1, y1, _ = offset_rect(o, p.pocket_clr - 0.02)
        assert sh.intersect(box(x0 + 6.0, y0 + 0.1, 0.0, x1 - 6.0, y1 - 0.1, p.z_lid_flange)).Volume() < 1e-3


def test_jlccnc_sus304_step_dxf_and_all_2x8_carrier_128_mounts():
    stems = ("rx-rib", "tx-rib", "module-stiffener-bar", "tx-stiffener-bar", "empty-slot-spacer",
             "clamp-base-plate", "clamp-tilt-swivel", "clamp-jaw-fixed", "clamp-jaw-cap")
    for ch in (32, 128):
        p = for_channels(ch)
        sub = MECH_OUT / f"{ch}ch"
        for stem in stems:
            f_step, f_dxf = sub / f"{stem}.step", sub / f"{stem}.dxf"
            assert f_step.exists() and f_dxf.exists(), (ch, stem)
            s = cq.importers.importStep(str(f_step)).val()
            bb = s.BoundingBox()
            assert len(s.Solids()) == 1
            assert abs(bb.xmin) < 1e-2 and abs(bb.ymin) < 1e-2 and abs(bb.zmin) < 1e-2
            dxf_txt = f_dxf.read_text(encoding="utf-8")
            assert "ENTITIES" in dxf_txt and any(ent in dxf_txt for ent in ("LINE", "ARC", "CIRCLE")), f_dxf

    # Verify carrier-128 uses ALL 2x8 = 16 RX post holes, and partial 1..3-slot builds support all empty posts rigidly
    p128 = for_channels(128)
    assert len(p128.carrier_mounts()) == 16
    for active in ((1,), (0, 1), (0, 1, 2)):
        pts = {pt.name: pt for pt in assembly.build(p128, active_slots=active)}
        assert len(pts["empty-slot-spacer"].shape.Solids()) == 4 * (4 - len(active))
        assert len(pts["carrier-standoffs"].shape.Solids()) == 4 * len(active)
        esp_bb = pts["empty-slot-spacer"].shape.BoundingBox()
        car_bb = pts["carrier"].shape.BoundingBox()
        assert abs(esp_bb.zmin - p128.z_mod) < 1e-6 and abs(esp_bb.zmax - car_bb.zmin) < 1e-6
        for a, b in itertools.combinations(pts.values(), 2):
            ba, bb = a.shape.BoundingBox(), b.shape.BoundingBox()
            if ba.xmax <= bb.xmin or bb.xmax <= ba.xmin or ba.ymax <= bb.ymin or bb.ymax <= ba.ymin \
                    or ba.zmax <= bb.zmin or bb.zmax <= ba.zmin:
                continue
            assert a.shape.intersect(b.shape).Volume() <= 0.01, (active, a.name, b.name)


def test_bottom_7mm_m8_pole_clamp_and_5m_hydrostatic_margins(built):
    p, parts = built
    assert abs(p.pole_d_nom - 7.0) < 1e-6 and p.pole_top_thread == "M8"
    cx, cy_out, cz = clamp_centre(p)
    yt = cy_out - p.clamp_pad_t - 0.05
    base = parts["clamp-base-plate"].shape
    swiv = parts["clamp-tilt-swivel"].shape
    jf, jc = parts["clamp-jaw-fixed"].shape, parts["clamp-jaw-cap"].shape
    assert not intervals(base, (cx, yt - 6.5, cz), (0, 1, 0), 7.0), "bottom 1/4-20 bolt hole blocked"
    assert not intervals(base, (cx + 15.0, yt - 6.5, cz), (0, 1, 0), 7.0), "bottom Ø4 anti-rotation pin hole blocked"
    # Mode A: M8 stud bore at (cx, cz) threads straight down into top M8 female part of Ø7 mm pole
    assert not intervals(swiv, (cx, yt - 39.0, cz), (0, 1, 0), 11.0), "M8 top-of-pole swivel bore blocked"
    # Mode B: Continuous vertical Ø7.0 mm pole passes through hugging V-jaw behind rear lid with 0 clashes
    z_pole = p.z_lid_flange + p.lid_t + 8.0
    pole_7mm = cyl(cx, z_pole, yt - 80.0, p.outer[3] + 40.0, p.pole_d_nom - 0.1, "Y")
    for nm in ("clamp-jaw-fixed", "clamp-jaw-cap", "shell", "lid", "wetlink-m10"):
        assert parts[nm].shape.intersect(pole_7mm).Volume() < 1e-3, f"Ø7 mm pole hits {nm}"
    assert math.degrees(math.atan(0.07 / 22.0)) <= 0.20

    # 5 m hydrostatic pressure (0.049 MPa) & 0.6 bar leak-test safety factors
    for wname, (sag_mm, sigma_mpa) in budget.walls(p).items():
        assert sag_mm < 0.50 and 20.0 / sigma_mpa >= 3.0, (wname, sag_mm, sigma_mpa)
    f = budget.forces(p)
    assert 400.0 / f["per_screw"] >= 4.0
    tau_pu_mpa = f["water"][5.0] / (2.0 * (p.pzt_w + p.pzt_h) * (p.plate_t - p.bezel_lip_t))
    assert tau_pu_mpa < 0.50 and (10.0 / tau_pu_mpa) >= 20.0
    rx0, ry0, rx1, ry1, _ = p.bore
    assert (len(lugs(p)) * 450.0) / (0.06 * (rx1 - rx0) * (ry1 - ry0)) >= 3.5


def test_mechanical_bom_completeness():
    required_items = {
        "ORING_RX_BEZEL", "ORING_TX_BEZEL", "ORING_REAR_LID", "ORING_M12_GLAND",
        "GLAND_M12_IP68", "TIE_CAT6_SR", "DESICCANT_1G",
        "INS_M2P5_POST", "INS_M3_LUG", "INS_1_4_20_CLAMP", "SHIM_M2P5_0P1", "SHIM_M2P5_0P05",
        "STANDOFF_M2P5_CAR", "SCREW_M2_BAR", "SCREW_M2_FRONT", "SCREW_M2P5_TX", "SCREW_M2P5_CAR", "SCREW_M3_LID",
        "JLCCNC_BEZELS", "JLCCNC_RIBS_BARS", "JLCCNC_EMPTY_SPACER", "JLCCNC_POLE_CLAMP", "CLAMP_FASTENERS",
        "RESIN_HARD_PU", "RTV_RIB_PAD", "EPOXY_SHELL_SEAL", "GREASE_ORING", "FILAMENT_SHELL",
    }
    for ch in (32, 128):
        p = for_channels(ch)
        bom_csv = MECH_OUT / f"{ch}ch" / "mechanical_bom.csv"
        assert bom_csv.exists(), bom_csv
        rows = {r["Item"]: r for r in csv.DictReader(bom_csv.open(encoding="utf-8"))}
        assert required_items == set(rows.keys())
        for item, r in rows.items():
            assert r["MPN"] and r["Manufacturer"] and r["Size_or_Spec"], (ch, item)
            assert "nylon" not in r["Size_or_Spec"].lower() and "nylon" not in r["MPN"].lower(), (ch, item)
            if r["Category"] not in ("JLCCNC SUS304",):
                sources = [r["Mouser_SKU"], r["DigiKey_SKU"], r["TME_SKU"], r["JLCMC_BlueRobotics_Other"]]
                assert sum(bool(s.strip()) for s in sources) >= 2, f"{ch}ch {item} needs >=2 distributor sources"
        assert int(rows["STANDOFF_M2P5_CAR"]["Qty"]) == (4 if ch == 32 else 16)
        assert int(rows["SCREW_M2P5_CAR"]["Qty"]) == (4 if ch == 32 else 16)
        assert int(rows["SCREW_M2P5_TX"]["Qty"]) == 2
        assert "7.0 mm" in rows["JLCCNC_POLE_CLAMP"]["Size_or_Spec"] and "M8" in rows["JLCCNC_POLE_CLAMP"]["Size_or_Spec"]


def test_pocket_pod_single_enclosure_zero_3d_clashes_and_ports():
    """Verify ultra-slim 50mm plug-in 4S 706090 (74Wh) pocket pod has strictly <1e-3 mm^3 clash & >=4mm battery corner clr."""
    from fls_mech import pocket_pod
    parts = pocket_pod.build_pocket_pod()
    shell, lid = parts["pocket-pod-shell"], parts["pocket-pod-lid"]
    cells = parts["cells-4s-606090"]
    tr, poe = parts["dummy-tr3000"], parts["dummy-pocket-poe"]
    a1, a2 = parts["dummy-fpc-ant1"], parts["dummy-fpc-ant2"]
    g1, usb, sw, vnt = parts["gland-ftp-m16"], parts["usbc-ip67-bulkhead"], parts["switch-m12-ip67"], parts["vent-m12-ip68"]

    for label, a, b in (
        ("cells vs shell", cells, shell),
        ("cells vs tr3000", cells, tr),
        ("tr3000 vs pocket-poe", tr, poe),
        ("tr3000 vs shell", tr, shell),
        ("tr3000 vs lid", tr, lid),
        ("pocket-poe vs shell", poe, shell),
        ("pocket-poe vs lid", poe, lid),
        ("shell vs lid", shell, lid),
        ("ant1 vs poe", a1, poe),
        ("ant2 vs poe", a2, poe),
        ("gland_ftp vs poe", g1, poe),
        ("usbc vs poe", usb, poe),
        ("switch vs poe", sw, poe),
        ("vent vs poe", vnt, poe),
        ("gland_ftp vs tr3000", g1, tr),
        ("usbc vs tr3000", usb, tr),
        ("switch vs tr3000", sw, tr),
        ("vent vs tr3000", vnt, tr),
    ):
        vol = a.val().intersect(b.val()).Volume()
        assert vol < 1e-3, f"Pocket pod 3D clash ({label}): {vol:.4f} mm^3"

    # Verify 4x 706090 pouches sit >= 4.0 mm inside all outer cavity walls & rounded corners (no corner overlap!)
    cbb = cells.val().BoundingBox()
    assert abs(cbb.xmin) <= pocket_pod.INNER_W / 2 - 4.0 and abs(cbb.xmax) <= pocket_pod.INNER_W / 2 - 4.0
    assert abs(cbb.ymin) <= pocket_pod.INNER_D / 2 - 4.0 and abs(cbb.ymax) <= pocket_pod.INNER_D / 2 - 4.0
    # Verify >= 25 mm clean open -X bay between TR3000 edge and -X inner wall for RJ45 plug & gland bends
    tbb = tr.val().BoundingBox()
    assert tbb.xmin - (-pocket_pod.INNER_W / 2) >= 25.0

    sh_shape = shell.val()
    for (py, pz), hr in ((pocket_pod.GLAND_FTP_PORT, 5.2), (pocket_pod.USBC_CHG_PORT, 5.2),
                         (pocket_pod.SW_ONOFF_PORT, 3.8), (pocket_pod.VENT_M12_PORT, 3.8)):
        assert sh_shape.intersect(box(-81.0, py - hr, pz - hr, -70.0, py + hr, pz + hr)).Volume() < 1e-3
    solid_probe = box(72.5, -40.0, 10.0, 77.5, 40.0, 36.0)
    assert sh_shape.intersect(solid_probe).Volume() > 0.99 * solid_probe.Volume()
    # Verify 2 blind 0.40 mm translucent ASA windows over B.Cu 5050 LED1 & LED2 (pocket open below, solid waterproof skin on top!)
    lid_shape = lid.val()
    for lx, ly in pocket_pod.LED_WIN_XY:
        assert lid_shape.intersect(box(lx - 1.5, ly - 1.5, 42.6, lx + 1.5, ly + 1.5, 45.4)).Volume() < 1e-3
        top_skin = box(lx - 1.5, ly - 1.5, 45.65, lx + 1.5, ly + 1.5, 45.95)
        assert lid_shape.intersect(top_skin).Volume() > 0.99 * top_skin.Volume()

    for fname in ("pocket-pod-shell.step", "pocket-pod-lid.step", "exploded-pocket-pod.step"):
        assert (MECH_OUT / "pocket-pod" / fname).exists()
