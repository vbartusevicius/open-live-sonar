"""Tolerance, stroke, force, seal and stiffness budgets (pure Python, no CAD). Feeds docs/mechanical-fixing.md."""

import math

from .params import Params

RHO_G = 1000 * 9.81 * 1e-6                     # N/mm² per m of fresh water
E_FR4, E_AL, E_STEEL = 20e3, 70e3, 193e3        # MPa (est. FR4 in-plane flexural; Al 5052; 304)


def rss(terms: list) -> float:
    return math.sqrt(sum(t * t for t in terms))


def pin_force(p: Params, s: float) -> float:
    (s0, s1), (f0, f1) = p.pin_work, p.pin_force
    return f0 + (s - s0) * (f1 - f0) / (s1 - s0)


def pin_count(p: Params) -> tuple:
    return p.n_modules * p.cols_per_module * p.rows, len(p.tabs())


def x_terms(p: Params) -> list:
    """Lateral (X) error of a pin tip vs its gold spot: pocket O-ring self-centring + 4-bolt insert alignment."""
    far_mod = p.mod_w / 2
    far_slot = (p.n_modules - 1) / 2 * p.slot_pitch
    bolt_play = (p.screw_hole_d - p.screw_d) / 2 / math.sqrt(4)
    scale_err = p.proc["tol_rel"] * far_slot
    cold = (p.cte_fr4 - p.cte_pzt) * p.dt_cold * far_mod + (p.proc["cte"] - p.cte_pzt) * p.dt_cold * far_slot
    return [
        ("spot vs ground plate edge (same saw program)", p.spot_pos_tol, "RFQ ±20 µm"),
        ("O-ring self-centring in pocket bore", p.proc["tol_abs"] / 2, p.proc["name"]),
        ("4 × M2.5 heat-set inserts in shell posts (4-post avg)", p.proc["tol_abs"] / math.sqrt(4) + scale_err, p.proc["name"]),
        ("4 × M2.5 bolts in Ø2.60 PCB holes (4-bolt avg)", bolt_play, "params"),
        ("PCB hole to copper pad", p.pcb_reg_tol, "est."),
        ("pin placement on its pad", p.pin_place_tol, "est."),
        ("plunger radial play", p.pin_play, "est."),
        ("cold shrink (FR4 + shell vs PZT, 22 K)", cold, "CTE est."),
    ]


def lip_clear_angle(p: Params) -> float:
    """Angle from the face normal (z = bezel_lip_t) at which the shell lip or bezel L-lip shadows edge elements."""
    rx0, _, _, _, _ = p.rx_bezel_rect
    win_x0 = rx0 + p.lip_overlap
    edge_gap_shell = p.border - win_x0
    at_chamfer = math.degrees(math.atan2(edge_gap_shell, p.bezel_lip_t + p.lip_t - p.lip_chamfer))
    at_front = math.degrees(math.atan2(edge_gap_shell + p.lip_chamfer, p.bezel_lip_t + p.lip_t))
    at_bezel_lip = math.degrees(math.atan2(p.border - p.pzt_inset_x - p.bezel_lip_overlap, p.bezel_lip_t))
    return min(at_chamfer, at_front, at_bezel_lip)


def x_limits(p: Params) -> dict:
    electrode = p.element_w - 2 * p.electrode_inset
    return {"tip on electrode (worst case)": electrode / 2 - p.pin_tip_d / 2,
            "tip fully on gold (RSS)": p.spot_w / 2 - p.pin_tip_d / 2}


def x_stack(p: Params) -> dict:
    vals = [t for _, t, _ in x_terms(p)]
    systematic = vals[-1]
    return {"worst": sum(vals), "rss": rss(vals[:-1]) + systematic}


def y_stack(p: Params) -> dict:
    far_y = p.plate_h / 2 + p.post_y
    cold_y = (p.proc["cte"] - p.cte_pzt) * p.dt_cold * far_y
    bolt_play = (p.screw_hole_d - p.screw_d) / 2 / math.sqrt(4)
    vals = [p.spot_pos_tol, p.proc["tol_abs"], bolt_play, p.pcb_reg_tol, p.pin_place_tol, p.pin_play, cold_y]
    return {"worst": sum(vals), "limit": p.spot_h / 2 - p.pin_tip_d / 2}


def stiffener_name(p: Params) -> str:
    if p.stiff_material in ("al", "steel"):
        return (f"2 {'SUS304' if p.stiff_material == 'steel' else 'Al'} bars, {p.stiff_layers} × {p.stiff_w:g} × "
                f"{p.stiff_t:g} stacked, on {p.standoff_h:g} mm standoffs")
    return f"ASA ladder {p.stiff_w:g} × {p.stiff_t:g} + {p.xbeam_w:g} mm cross-beams"


def stroke_terms(p: Params) -> list:
    return [
        ("post top vs lip face, measured + shimmed", p.shim_tol, "est. (procedure)"),
        ("plate thickness", p.plate_t_tol, "RFQ"),
        ("plate flatness", p.plate_flatness, "RFQ"),
        ("pin free length", p.pin_free_tol, "est."),
        ("solder/pad height", p.solder_h_tol, "est."),
        ("PCB bow between stiffeners", p.pcb_bow, "est."),
    ]


def module_sag(p: Params, force: float) -> float:
    """Centre sag of the module under the pin reaction: simply supported beam, post to post (upper bound)."""
    span = p.plate_h + 2 * p.post_y
    e = {"al": E_AL, "steel": E_STEEL}.get(p.stiff_material, p.e_print)
    layers = p.stiff_layers if p.stiff_material != "asa" else 1
    ei = E_FR4 * p.mod_w * p.mod_t ** 3 / 12 + 2 * layers * e * p.stiff_w * p.stiff_t ** 3 / 12
    return 5 * (force / span) * span ** 4 / (384 * ei)


def tx_sag(p: Params) -> float:
    """TX board (11 mm wide) + its back bar, post to post, under the TX strip's water load + pins at maximum."""
    span = p.plate_h + 2 * p.post_y
    f = RHO_G * max(p.depths) * p.tx_w * p.tx_h + p.rows * p.pin_force[1]
    e = {"al": E_AL, "steel": E_STEEL}.get(p.stiff_material, p.e_print)
    layers = p.stiff_layers if p.stiff_material != "asa" else 1
    ei = E_FR4 * p.tx_pcb_w * p.mod_t ** 3 / 12 + layers * e * p.tx_bar_w * p.stiff_t ** 3 / 12
    return 5 * f * span ** 3 / (384 * ei)


def stroke_window(p: Params) -> dict:
    tol = sum(t for _, t, _ in stroke_terms(p))
    sag = module_sag(p, module_load(p)) + rib_sag(p)
    bond_tol = p.shim_tol + p.rib_h_tol + 0.02 + p.pad_tol
    return {"nominal": p.pin_stroke_nom, "min": p.pin_stroke_nom - tol - sag, "max": p.pin_stroke_nom + tol,
            "sag": sag, "tol": tol, "window": p.pin_work, "bond": p.rib_bond,
            "bond_range": (p.rib_bond - bond_tol, p.rib_bond + bond_tol)}


def seal_area(p: Params) -> float:
    """Face area inside the edge O-ring = the whole rounded plate outline (the O-ring seals on the plate edge)."""
    r = p.plate_corner_r
    return p.plate_w * p.plate_h - (4 - math.pi) * r * r


def edge_seal(p: Params) -> dict:
    """Radial O-ring on the ground plate edge: gland = groove bottom (printed, ±tol per side) − plate edge (±size/2)."""
    tol = p.proc["tol_abs"] / 2 + p.plate_size_tol / 2
    cs, ct, gl = p.eseal_cs, p.eseal_cs_tol, p.eseal_l
    fill = math.pi * (cs / 2) ** 2 / (gl * p.eseal_groove_w)
    return {"nominal": (cs - gl) / cs, "min": (cs - ct - (gl + tol)) / (cs - ct),
            "max": (cs + ct - (gl - tol)) / (cs + ct), "fill": fill, "gap": p.pocket_clr}


def transmission(z1: float, z2: float) -> float:
    return 4 * z1 * z2 / (z1 + z2) ** 2


Z_PZT, Z_ASA, Z_RTV, Z_STEEL = 34.0, 2.4, 1.05, 45.0  # MRayl (PZT-5A class; ASA ≈ 1.07 g/cm³ × 2.2 km/s; 304, est.)


def crosstalk(p: Params, z_pad: float = None, z_rib: float = None) -> float:
    """Neighbour coupling through the rib path (dB, energy, worst case: no loss in the rib or pad).
    element back → pad → rib → pad → neighbour; only the share of the element's back on the pad couples."""
    z = p.pad_z if z_pad is None else z_pad
    el_len = p.row_pitch - 0.25
    frac = 2 * (p.rib_w / 2 - 0.125) / el_len
    zr = z_rib if z_rib is not None else (Z_STEEL if p.rib_material == "steel" else Z_ASA)
    t = transmission(Z_PZT, z) * transmission(z, zr)
    return 10 * math.log10(frac * t * t)


def water(p: Params, depth: float) -> float:
    return RHO_G * depth * seal_area(p)


def module_load(p: Params) -> float:
    """Rearward load on one module at the design depth: its share of the water + its pins at maximum stroke."""
    n_sig, n_gnd = pin_count(p)
    return water(p, max(p.depths)) / p.n_modules + (n_sig + n_gnd) / p.n_modules * p.pin_force[1]


def rib_line_load(p: Params) -> float:
    """N/mm on an inner rib (each element bar rests on two ribs: half its water load per rib)."""
    return RHO_G * max(p.depths) * p.row_pitch


def rib_sag(p: Params) -> float:
    """Sag of a rib line between the two Y-beams. A steel rib bridges it itself; a printed rib is a spacer and the
    ladder cross-beam behind the board bridges it; with neither, the board must (plate strip)."""
    span = 2 * p.post_dx - p.stiff_w
    if p.rib_material == "steel":
        return 5 * rib_line_load(p) * span ** 4 / (384 * E_STEEL * p.rib_w * p.rib_h ** 3 / 12)
    if p.stiff_material == "asa":
        return 5 * rib_line_load(p) * span ** 4 / (384 * p.e_print * p.xbeam_w * p.stiff_t ** 3 / 12)
    q = module_load(p) / (p.mod_w * p.plate_h)
    return 5 * q * (2 * p.post_dx) ** 4 / (384 * E_FR4 * p.mod_t ** 3 / 12)


def plate_motion(p: Params, depth: float) -> float:
    """Plate interior movement into the head at `depth`: module sag + rib sag + RTV compression."""
    rib_pressure = rib_line_load(p) * depth / max(p.depths) / p.rib_w
    pad = rib_pressure * p.pad_t / p.pad_e
    frac = depth / max(p.depths)
    return module_sag(p, module_load(p)) * frac + rib_sag(p) * frac + pad


def strip(p: Params, span: float, t: float) -> tuple:
    """Flat printed wall as a simply supported strip under the design depth: (sag mm, stress MPa)."""
    q = RHO_G * max(p.depths)
    d = p.e_print * t ** 3 / (12 * (1 - 0.35 ** 2))
    return 5 * q * span ** 4 / (384 * d), 0.75 * q * span ** 2 / t ** 2


def walls(p: Params) -> dict:
    x0, y0, x1, y1, _ = p.ring_inner
    return {"lid": strip(p, min(x1 - x0, y1 - y0), p.lid_t),
            "side wall": strip(p, p.z_lid_spigot - p.plate_t, p.housing_wall)}


def cold_drift(p: Params) -> list:
    """Cold shift of each module slot centre (clamped on the shrinking shell) relative to the PZT plate."""
    d = (p.proc["cte"] - p.cte_pzt) * p.dt_cold
    return [d * abs(p.slot_centre(k) - p.plate_w / 2) for k in range(p.n_modules)]


def tx_chirp(p: Params, f_hz: float = 512_000.0, vpp: float = 200.0, prf_hz: float = 20.0,
             chirp_bw_hz: float = 16_800.0) -> dict:
    """TX PZT-4 bar capacitance, tuning inductance, 3 % CHIRP dielectric heating, bandwidth @ Q_max, and HV droop."""
    eps0 = 8.8541878128e-12
    area_m2 = (p.tx_active_w * 1e-3) * ((p.rows * p.row_pitch - p.tx_kerf_margin) * 1e-3)
    c0_f = eps0 * p.tx_pzt_er_clamped * area_m2 / (p.pzt_t * 1e-3)
    omega = 2.0 * math.pi * f_hz
    l_tune_h = 1.0 / (omega * omega * c0_f)
    duty = (p.tx_chirp_ms * 1e-3) * prf_hz
    v_rms = (vpp / 2.0) / math.sqrt(2.0)
    p_dielectric_mw = duty * omega * c0_f * (v_rms ** 2) * p.tx_pzt_tand * 1e3
    bw_3db_hz = f_hz / p.tx_q_max
    i_avg_rail_a = f_hz * c0_f * vpp * min(p.tx_q_max, 4.0)
    droop_v = i_avg_rail_a * (p.tx_chirp_ms * 1e-3) / (p.tx_hv_cap_uf * 1e-6)
    return {
        "c0_pf": c0_f * 1e12,
        "l_tune_mh": l_tune_h * 1e3,
        "duty": duty,
        "p_dielectric_mw": p_dielectric_mw,
        "bw_3db_hz": bw_3db_hz,
        "chirp_bw_hz": chirp_bw_hz,
        "hv_droop_v": droop_v,
    }


def bezel_stiffness(p: Params, mu_oring: float = 0.15) -> dict:
    """ADR-0035: radial O-ring squeeze deflection & longitudinal out-of-plane bending of L-shaped SUS304 + epoxy bezel."""
    h_ep = p.plate_t - p.bezel_lip_t
    sigma_radial_mpa = p.oring_line_load / h_ep
    fill_compress_mm = sigma_radial_mpa * p.bezel_gap / p.bezel_fill_e
    core_compress_mm = sigma_radial_mpa * (p.plate_h - 2 * (p.bezel_wall + p.bezel_gap)) / 1500.0
    radial_deflect_mm = 2.0 * fill_compress_mm + core_compress_mm

    # Out-of-plane (Z) flexural rigidity of 2 flat L-shaped SUS304 rails + 2 solid PZT inactive borders
    pzt_border_w = max(0.5, p.border - p.pzt_inset_y)
    zc_groove = p.eseal_z0 + p.eseal_groove_w / 2.0
    dg = abs(p.plate_t / 2.0 - zc_groove)
    iz_groove = p.bezel_groove_depth * (p.eseal_groove_w ** 3) / 12.0 + (p.bezel_groove_depth * p.eseal_groove_w) * (dg ** 2)
    iz_wall = p.bezel_wall * (p.plate_t ** 3) / 12.0 - iz_groove
    lip_ext = p.bezel_gap + p.bezel_lip_overlap
    iz_lip = lip_ext * (p.bezel_lip_t ** 3) / 12.0 + (lip_ext * p.bezel_lip_t) * ((p.plate_t / 2.0 - p.bezel_lip_t / 2.0) ** 2)
    iz_steel = 2.0 * (iz_wall + iz_lip)
    iz_pzt = 2.0 * (pzt_border_w * (p.pzt_t ** 3) / 12.0)
    e_pzt = 70_000.0
    ei_z = E_STEEL * iz_steel + e_pzt * iz_pzt
    perim = 2.0 * (p.plate_w + p.plate_h)
    f_insert_n = mu_oring * p.oring_line_load * perim
    span_total = p.plate_w
    sag_insert_mm = 5.0 * f_insert_n * (span_total ** 3) / (384.0 * ei_z)
    m_max = f_insert_n * span_total / 8.0
    pzt_stress_insert_mpa = e_pzt * (m_max / ei_z) * (p.pzt_t / 2.0)

    q_water = water(p, max(p.depths)) / p.plate_w
    sag_5m_mm = 5.0 * q_water * (p.slot_pitch ** 4) / (384.0 * ei_z)
    return {
        "root_wall_mm": p.bezel_wall - p.bezel_groove_depth,
        "fill_compress_mm": fill_compress_mm,
        "radial_deflect_mm": radial_deflect_mm,
        "ei_z_nmm2": ei_z,
        "f_insert_n": f_insert_n,
        "sag_insert_mm": sag_insert_mm,
        "pzt_stress_insert_mpa": pzt_stress_insert_mpa,
        "sag_5m_mm": sag_5m_mm,
        "land_front_mm": p.eseal_z0,
        "land_back_mm": p.plate_t - (p.eseal_z0 + p.eseal_groove_w) - 0.30,
    }


def forces(p: Params) -> dict:
    n_sig, n_gnd = pin_count(p)
    n = n_sig + n_gnd
    sw = stroke_window(p)
    f = {k: n * pin_force(p, s) for k, s in (("min", sw["min"]), ("nom", sw["nominal"]), ("max", sw["max"]))}
    w = {h: water(p, h) for h in p.depths}
    motion = {h: plate_motion(p, h) for h in p.depths}
    lip_area = 2 * (p.plate_w + p.plate_h) * p.lip_overlap
    return {"n_pins": n, "pins": f, "water": w, "motion": motion,
            "lip_mpa": f["max"] / lip_area, "per_screw": module_load(p) / 4, "module_load": module_load(p),
            "rib_mpa": rib_line_load(p) / p.rib_w, "rib_sag": rib_sag(p),
            "per_element": {h: RHO_G * h * p.pitch * p.row_pitch for h in p.depths}}


def oring(p: Params) -> dict:
    nom = (p.oring_cs - p.gland_l) / p.oring_cs
    lo = (p.oring_cs - p.oring_cs_tol - (p.gland_l + 2 * p.gland_tol)) / (p.oring_cs - p.oring_cs_tol)
    hi = (p.oring_cs + p.oring_cs_tol - (p.gland_l - 2 * p.gland_tol)) / (p.oring_cs + p.oring_cs_tol)
    fill = math.pi * (p.oring_cs / 2) ** 2 / (p.gland_l * p.oring_groove_w)
    x0, y0, x1, y1, r = p.groove_bottom
    perim = 2 * (x1 - x0 + y1 - y0) - 8 * r + 2 * math.pi * r
    return {"nominal": nom, "min": lo, "max": hi, "fill": fill, "perimeter": perim,
            "id_2pct": perim / math.pi / 1.02}
