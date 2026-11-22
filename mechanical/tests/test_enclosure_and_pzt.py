"""Enclosure sealing, axial clamping force chain, and RX/TX PZT CHIRP physics tests (32 ch & 128 ch)."""

import math

from fls_mech import budget
from fls_mech import dummies as d
from fls_mech.enclosure import edge_groove_z, pockets, tx_posts
from rays import intervals


def test_tx_strip_front_seal_and_lip_retention(built):
    p, parts = built
    _, tx_pocket = pockets(p)
    x0, y0, x1, y1, _ = tx_pocket
    xc, yc = (x0 + x1) / 2, (y0 + y1) / 2
    zc = edge_groove_z(p) + p.eseal_groove_w / 2
    for direction in ((0, -1, 0), (0, 1, 0), (1, 0, 0), (-1, 0, 0)):
        bore_r = intervals(parts["shell"].shape, (xc, yc, zc), direction)[0][0]
        bz_groove_r = max(iv[1] for iv in intervals(parts["tx-bezel"].shape, (xc, yc, zc), direction))
        gland = bore_r - bz_groove_r
        squeeze = (p.eseal_cs - gland) / p.eseal_cs
        assert 0.20 <= squeeze <= 0.30, (direction, gland, squeeze)
    assert parts["shell"].shape.intersect(parts["tx-strip"].shape).Volume() < 1e-3
    # Front lip overlaps TX bezel rim on all 4 sides to retain it against spring-pin preload at 0 m depth
    tx_outer_half = (x1 - x0) / 2
    for sx in (-1, 1):
        lip_hit = intervals(parts["shell"].shape, (xc + sx * (tx_outer_half - 1.0), yc, -10.0), (0, 0, 1))
        assert lip_hit and abs(lip_hit[0][0] - (10.0 + p.z_front)) < 1e-3


def test_firm_clamping_contact_force_and_seal_retention(built):
    p, parts = built
    sw = budget.stroke_window(p)
    # Every spring pin maintains >= 0.30 N positive contact force at both 0 m (air) and 5 m (water)
    f_pin_min = budget.pin_force(p, sw["min"])
    f_pin_max = budget.pin_force(p, sw["max"])
    assert f_pin_min >= 0.30 and f_pin_max <= 1.00

    # Radial front O-ring groove sits right near the front face of the monolithic 6.8 mm SUS304 bezel (0.65..1.0 mm front flange)
    z_groove_start = edge_groove_z(p)
    z_groove_end = z_groove_start + p.eseal_groove_w + budget.plate_motion(p, max(p.depths))
    assert 0.60 <= z_groove_start <= 1.05, "O-ring groove must sit right behind the 1.0 mm front bezel flange"
    assert z_groove_end <= p.plate_t - 0.30

    # Axial Z stackup continuity: front module -> 3 mm J2/standoff -> ADC board -> 3 mm standoff -> bars -> 3 mm -> carrier
    for k in range(p.n_modules):
        m_bb = parts[f"module-m{k + 1}"].shape.BoundingBox()
        b2b_bb = parts[f"b2b-m{k + 1}"].shape.BoundingBox()
        adc_bb = parts[f"adc-board-m{k + 1}"].shape.BoundingBox()
        bar_bb = parts[f"stiffeners-m{k + 1}"].shape.BoundingBox()
        stk_bb = parts[f"stacker-m{k + 1}"].shape.BoundingBox()
        car_bb = parts["carrier"].shape.BoundingBox()
        assert abs(b2b_bb.zmin - m_bb.zmax) < 1e-6 and abs(b2b_bb.zmax - adc_bb.zmin) < 1e-6
        assert abs((adc_bb.zmin - m_bb.zmax) - p.standoff_h) < 1e-6
        assert abs((bar_bb.zmin - adc_bb.zmax) - p.standoff_h) < 1e-6
        assert abs(stk_bb.zmin - adc_bb.zmax) < 1e-6 and abs(stk_bb.zmax - car_bb.zmin) < 1e-6
        assert abs((car_bb.zmin - adc_bb.zmax) - p.stacker_h) < 1e-6
        # Outer post spacers pass freely through Ø4.8 mm clearance holes in adc-board (0 solid intersection)
        assert parts[f"standoffs-m{k + 1}"].shape.intersect(parts[f"adc-board-m{k + 1}"].shape).Volume() < 1e-3

    # TX pins land on TX strip active centre + 2 ground tabs at exact working stroke
    tx_bb = parts["tx-board"].shape.BoundingBox()
    tx_stroke = p.pin_free - (tx_bb.zmin - p.plate_t)
    assert p.pin_work[0] <= tx_stroke <= p.pin_work[1]
    cx = p.tx_x0 + p.tx_w / 2
    tips = [s.Center() for s in parts["tx-pins"].shape.Solids() if s.BoundingBox().zmin < p.plate_t + 0.01]
    assert any(abs(t.x - cx) < 0.01 and abs(t.y - p.plate_h / 2) < 0.01 for t in tips)

    # Colorlight i9 clears rear lid inner face by >= lid_clr; TX HV connector passes cleanly through carrier cutout
    i9_bb = parts["colorlight-i9"].shape.BoundingBox()
    assert p.z_lid_flange - i9_bb.zmax >= p.lid_clr - 1e-6
    assert parts["tx-connector"].shape.intersect(parts["carrier"].shape).Volume() < 1e-3
    for _, y in tx_posts(p):
        assert p.bore[1] < y < p.bore[3]


def test_pzt_rx_array_and_tx_chirp_physics(built):
    p, _ = built
    # Worst-case 4 deg C fresh water (AGENTS.md physics rule 2): c = 1424.8 m/s -> 120 deg (±60 deg) grating-lobe limit
    c_4c = 1424.8
    f0_hz = 512_000.0
    lam_mm = (c_4c / f0_hz) * 1e3
    max_pitch_120deg = lam_mm / (1.0 + math.sin(math.radians(60.0)))
    assert p.pitch <= max_pitch_120deg + 1e-3

    # RX PZT-5A element capacitance (~140–220 pF) for 1.29 x 49.75 x 4.30 mm bar
    eps0 = 8.8541878128e-12
    rx_area = (p.element_w * 1e-3) * ((p.row_pitch - 0.25) * 1e-3)
    c_rx_pf = eps0 * 1200.0 * rx_area / (p.pzt_t * 1e-3) * 1e12
    assert 120.0 <= c_rx_pf <= 240.0

    # TX PZT-4 CHIRP ratings: Q <= 12 covers 16.8 kHz LFM CHIRP (>= 2.5x BW), low dielectric heating, < 3.5 V HV droop
    tc = budget.tx_chirp(p, f_hz=f0_hz, vpp=200.0, prf_hz=20.0, chirp_bw_hz=16_800.0)
    assert 80.0 <= tc["c0_pf"] <= 130.0
    assert 0.70 <= tc["l_tune_mh"] <= 1.30
    assert tc["duty"] <= 0.035
    assert tc["p_dielectric_mw"] < 2.0
    assert tc["bw_3db_hz"] >= 2.5 * tc["chirp_bw_hz"]
    assert tc["hv_droop_v"] < 3.5
    assert len(d.tx_ribs(p)) == 2


def test_sus304_cartridge_bezel_and_epoxy_fill_stiffness(built):
    """ADR-0035: verify SUS304 bezel + rigid structural epoxy fill stiffness on both 32-ch and 200.72 mm 128-ch heads."""
    p, parts = built
    for name in ("rx-bezel", "rx-epoxy-fill", "tx-bezel", "tx-epoxy-fill"):
        assert name in parts
        assert parts["shell"].shape.intersect(parts[name].shape).Volume() < 1e-3

    rb = parts["rx-bezel"].shape.BoundingBox()
    rx0, ry0, rx1, ry1, _ = p.rx_bezel_rect
    assert abs((rb.xmax - rb.xmin) - (rx1 - rx0)) < 1e-3 and abs((rb.ymax - rb.ymin) - (ry1 - ry0)) < 1e-3
    assert abs((rb.zmax - rb.zmin) - p.plate_t) < 1e-3

    tb = parts["tx-bezel"].shape.BoundingBox()
    tx0, ty0, tx1, ty1, _ = p.tx_bezel_rect
    assert abs((tb.xmax - tb.xmin) - (tx1 - tx0)) < 1e-3 and abs((tb.ymax - tb.ymin) - (ty1 - ty0)) < 1e-3

    # Verify galvanic water isolation: all RX & TX ground spring pins land strictly on PZT ground pads (clear of SUS304 bezel)
    for k in range(p.n_modules):
        assert parts[f"pins-m{k + 1}"].shape.intersect(parts["rx-bezel"].shape).Volume() < 1e-6
        for gx, gy in p.ground_xy(k):
            assert p.pzt_inset_x + 0.3 <= gx <= p.plate_w - p.pzt_inset_x - 0.3
            assert p.pzt_inset_y + 0.3 <= gy <= p.plate_h - p.pzt_inset_y - 0.3
    assert parts["tx-pins"].shape.intersect(parts["tx-bezel"].shape).Volume() < 1e-6
    for _, gy in p.tx_tabs():
        assert p.pzt_inset_y + 0.3 <= gy <= p.tx_h - p.pzt_inset_y - 0.3

    bz = budget.bezel_stiffness(p)
    assert abs(p.bezel_gap - 1.00) < 1e-6 and p.bezel_lip_t >= 0.75 and p.bezel_lip_overlap >= 0.80
    assert bz["root_wall_mm"] >= 1.00
    xc, yc = p.plate_w / 2, p.plate_h / 2
    r_front_lip = intervals(parts["rx-bezel"].shape, (xc, yc, 0.40), (0, 1, 0))[0][0]
    r_back_wall = intervals(parts["rx-bezel"].shape, (xc, yc, 5.5), (0, 1, 0))[0][0]
    assert abs((r_back_wall - r_front_lip) - (p.bezel_gap + p.bezel_lip_overlap)) < 1e-3
    # Verify flat unstepped L-lip reaches z = 0.00 mm both under PC lip and at inner L-lip edge
    z_lip_inner = intervals(parts["rx-bezel"].shape, (xc, p.pzt_inset_y + 0.5, -5.0), (0, 0, 1))[0][0] - 5.0
    assert abs(z_lip_inner - 0.0) < 1e-3
    r_flange_od = intervals(parts["rx-bezel"].shape, (xc, yc, 5.5), (0, 1, 0))[0][1]
    r_groove_od = intervals(parts["rx-bezel"].shape, (xc, yc, edge_groove_z(p) + p.eseal_groove_w / 2), (0, 1, 0))[0][1]
    assert abs((r_flange_od - r_groove_od) - p.bezel_groove_depth) < 1e-3

    assert p.bezel_fill_e >= 1500.0
    assert bz["fill_compress_mm"] < 0.001
    assert bz["radial_deflect_mm"] < 0.025
    assert 0.60 <= bz["land_front_mm"] <= 1.05 and bz["land_back_mm"] >= 3.00
    assert bz["ei_z_nmm2"] >= 20.0e6
    assert bz["sag_insert_mm"] < 0.50
    assert bz["pzt_stress_insert_mpa"] < p.pzt_sigma_max * 0.50
    assert bz["sag_5m_mm"] < 0.015


def test_carrier_j1_sodimm_and_cutout_3d_alignment(built):
    """Verify pure rectangular carrier, J1 stacker(s), Colorlight i9 SODIMM, and TX wire-chute 3D alignment."""
    from fls_mech.enclosure import wetlink_xy
    from fls_mech.geom import box, cyl

    p, parts = built
    car = parts["carrier"].shape
    i9 = parts["colorlight-i9"].shape
    tx_conn = parts["tx-connector"].shape

    # 1. Pure rectangular carrier stops left of tx-connector so TX HV wires rise past the straight right edge
    tbb = tx_conn.BoundingBox()
    cbb = car.BoundingBox()
    assert cbb.xmax <= tbb.xmin - 0.50
    chute = box(tbb.xmin - 0.4, tbb.ymin - 0.4, p.z_mod + p.mod_t, tbb.xmax + 0.4, tbb.ymax + 0.4, p.z_lid_flange)
    assert car.intersect(chute).Volume() < 1e-3, "rectangular carrier must stay clear of TX HV wire chute"
    assert i9.intersect(chute).Volume() < 1e-3, "Colorlight i9 SODIMM + socket must clear TX HV wire chute"

    # 2. Colorlight i9 stays strictly inside lid ring_inner, clears WetLink nut, and clears J1 stackers in XY
    rx0, ry0, rx1, ry1, _ = p.ring_inner
    ibb = i9.BoundingBox()
    assert rx0 <= ibb.xmin and ibb.xmax <= rx1 and ry0 <= ibb.ymin and ibb.ymax <= ry1
    assert p.z_lid_flange - ibb.zmax >= p.lid_clr - 1e-6
    wx, wy = wetlink_xy(p)
    nut = cyl(wx, wy, p.z_car + p.car_t, p.z_lid_flange, p.wetlink_nut_clr)
    assert i9.intersect(nut).Volume() < 1e-3, "Colorlight i9 must clear WetLink M10 bulkhead nut"

    scx, _, sy_sock = p.sodimm_xy
    for k in range(p.n_modules):
        stk = parts[f"stacker-m{k + 1}"].shape.BoundingBox()
        assert abs((stk.xmin + stk.xmax) / 2 - p.slot_centre(k)) < 1e-6
        assert abs((stk.ymin + stk.ymax) / 2 - p.plate_h / 2) < 1e-6
        # SODIMM SMD socket strip sits >= 15 mm in +Y from J1 stackers (zero opposing F/B connector overlap)
        assert (sy_sock - 3.0) - stk.ymax >= 14.0


def test_standalone_bezel_step_files():
    from pathlib import Path
    import cadquery as cq
    from fls_mech.params import for_channels

    mech = Path(__file__).resolve().parents[2] / "build" / "mechanical"
    assert not list(mech.glob("*.step")), "root build/mechanical must have no loose STEP files"
    for ch in (32, 128):
        p = for_channels(ch)
        sub = mech / f"{ch}ch"
        assert not (sub / f"assembly-{ch}ch.step").exists(), "assembly-*.step should not be generated"
        assert (sub / f"exploded-{ch}ch.step").exists()
        assert (sub / f"shell-{ch}ch.step").exists() and (sub / f"lid-{ch}ch.step").exists()
        rx0, ry0, rx1, ry1, _ = p.rx_bezel_rect
        f = sub / f"rx-bezel-{ch}ch.step"
        assert f.exists(), f
        s = cq.importers.importStep(str(f)).val()
        bb = s.BoundingBox()
        assert len(s.Solids()) == 1 and abs(bb.xmin) < 1e-2 and abs(bb.ymin) < 1e-2
        assert abs((bb.xmax - bb.xmin) - (rx1 - rx0)) < 1e-2
        assert abs((bb.ymax - bb.ymin) - (ry1 - ry0)) < 1e-2
        assert abs((bb.zmax - bb.zmin) - p.plate_t) < 1e-2
        tx0, ty0, tx1, ty1, _ = p.tx_bezel_rect
        ftx = sub / "tx-bezel.step"
        assert ftx.exists(), ftx
        stx = cq.importers.importStep(str(ftx)).val()
        bb_tx = stx.BoundingBox()
        assert len(stx.Solids()) == 1 and abs(bb_tx.xmin) < 1e-2 and abs(bb_tx.ymin) < 1e-2
        assert abs((bb_tx.xmax - bb_tx.xmin) - (tx1 - tx0)) < 1e-2
        assert abs((bb_tx.ymax - bb_tx.ymin) - (ty1 - ty0)) < 1e-2
