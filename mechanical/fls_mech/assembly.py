"""Assembly: every body with its maker (colour code) and explode offset; STEP/STL export."""

from dataclasses import dataclass
from pathlib import Path

import cadquery as cq

from . import dummies as d
from . import mech_bom
from .enclosure import lid, shell
from .geom import box, compound, cyl
from .makers import MATERIALS, material_of
from .params import Params


@dataclass
class Part:
    name: str
    maker: str
    shape: object
    explode: float = 0.0
    printed: bool = False


def build(p: Params, active_slots: tuple = None) -> list:
    slots = tuple(range(p.n_modules)) if active_slots is None else tuple(active_slots)
    tb, tpins, tribs, trtv, tshims, tbar, tso = d.tx_board(p)
    wlp_body, wlp_or = d.wetlink_penetrator(p)
    clamp = d.clamp_parts(p)
    parts = [
        Part("shell", "owner", shell(p), 0.0, True),
        Part("submersion-foil", "owner", d.submersion_foil(p), 0.0),
        Part("clamp-base-plate", "jlcpcb", clamp["clamp-base-plate"], 0.0),
        Part("clamp-tilt-swivel", "jlcpcb", clamp["clamp-tilt-swivel"], 0.0),
        Part("clamp-jaw-fixed", "jlcpcb", clamp["clamp-jaw-fixed"], 0.0),
        Part("clamp-jaw-cap", "jlcpcb", clamp["clamp-jaw-cap"], 0.0),
        Part("edge-orings", "bought", d.edge_orings(p), 15.0),
        Part("rx-bezel", "jlcpcb", d.rx_bezel(p), 30.0, True),
        Part("rx-epoxy-fill", "owner", d.rx_epoxy(p), 30.0),
        Part("array-plate", "vendor", d.plate(p), 30.0),
        Part("tx-bezel", "jlcpcb", d.tx_bezel(p), 30.0),
        Part("tx-epoxy-fill", "owner", d.tx_epoxy(p), 30.0),
        Part("tx-strip", "vendor", d.tx_strip(p), 30.0),
        Part("tx-board", "jlcpcb", tb, 75.0),
        Part("tx-pins", "bought", tpins, 75.0),
        Part("tx-ribs", "jlcpcb", tribs, 75.0),
        Part("tx-rtv", "owner", trtv, 52.0),
        Part("tx-stiffener", "jlcpcb", tbar, 105.0),
        Part("tx-standoffs", "jlcpcb", tso, 90.0),
        Part("tx-shims", "bought", tshims, 50.0),
        Part("tx-connector", "bought", d.tx_connector(p), 120.0),
        Part("carrier", "jlcpcb", d.carrier(p), 145.0),
        Part("colorlight-i9", "bought", d.colorlight(p), 165.0),
        Part("oring-lid", "bought", d.orings(p)[0], 190.0),
        Part("desiccant-pack", "bought", d.desiccant_pack(p), 205.0),
        Part("lid", "owner", lid(p), 205.0, True),
        Part("wetlink-oring", "bought", wlp_or, 220.0),
        Part("wetlink-m10", "bought", wlp_body, 225.0),
    ]
    pop_posts = {pt for k in slots for pt in p.posts(k)}
    active_car_mounts = [xy for xy in p.carrier_mounts() if xy in pop_posts]
    empty_car_mounts = [xy for xy in p.carrier_mounts() if xy not in pop_posts]
    if active_car_mounts:
        cso = compound([cyl(x, y, p.z_bar_top, p.z_car, 4.5).cut(cyl(x, y, p.z_bar_top, p.z_car, 2.6))
                        for x, y in active_car_mounts])
        parts.append(Part("carrier-standoffs", "bought", cso, 130.0))
    if empty_car_mounts:
        esp = compound([cyl(x, y, p.z_mod, p.z_car, 6.0).cut(cyl(x, y, p.z_mod, p.z_car, 2.7))
                        for x, y in empty_car_mounts])
        esh = compound([cyl(x, y, p.z_mod - p.shim_nom, p.z_mod, 5.0).cut(cyl(x, y, p.z_mod - p.shim_nom, p.z_mod, 2.7))
                        for x, y in empty_car_mounts])
        parts += [Part("empty-slot-spacer", "jlcpcb", esp, 105.0), Part("empty-slot-shims", "bought", esh, 50.0)]
    for k in slots:
        n = f"m{k + 1}"
        parts += [
            Part(f"pads-{n}", "owner", d.pads(p, k), 52.0),
            Part(f"module-{n}", "jlcpcb", d.module_board(p, k), 75.0),
            Part(f"pins-{n}", "bought", d.pins(p, k), 75.0),
            Part(f"ribs-{n}", "jlcpcb", d.ribs(p, k), 75.0),
            Part(f"shims-{n}", "bought", d.shims(p, k), 50.0),
            Part(f"stiffeners-{n}", "jlcpcb", d.stiffeners(p, k), 105.0),
            Part(f"standoffs-{n}", "jlcpcb", d.standoffs(p, k), 90.0),
            Part(f"stacker-{n}", "bought", d.stacker(p, k), 125.0),
            Part(f"adc-board-{n}", "jlcpcb", d.adc_board(p, k), 95.0),
            Part(f"b2b-{n}", "bought", d.b2b(p, k), 85.0),
        ]
    return parts


def rgb(hex_colour: str) -> cq.Color:
    h = hex_colour.lstrip("#")
    return cq.Color(*(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)), 1.0)


def tag(p: Params) -> str:
    return f"{p.channels}ch"


def _to_origin(sh):
    bb = sh.BoundingBox()
    return sh.translate((-bb.xmin, -bb.ymin, -bb.zmin))


def _export_step_and_dxf(sh, sub: Path, stem: str, dxf_axis: str = "Z", z_frac: float = 0.5) -> list:
    s0 = _to_origin(sh)
    f_step = sub / f"{stem}.step"
    cq.exporters.export(s0, str(f_step))
    proj = s0.rotate((0, 0, 0), (1, 0, 0), -90) if dxf_axis == "Y" else s0
    proj = _to_origin(proj)
    bb = proj.BoundingBox()
    zm = bb.zmin + z_frac * (bb.zmax - bb.zmin)
    slab = proj.intersect(box(bb.xmin - 1.0, bb.ymin - 1.0, zm - 0.05, bb.xmax + 1.0, bb.ymax + 1.0, zm + 0.05))
    f_dxf = sub / f"{stem}.dxf"
    cq.exporters.export(cq.Workplane(obj=slab).faces(">Z").wires(), str(f_dxf))
    return [f_step, f_dxf]


def _standalone_sus304_exports(p: Params, parts: list, sub: Path) -> list:
    by_name = {pt.name: pt.shape for pt in parts}
    clamp = d.clamp_parts(p)
    items = [
        ("rx-rib", by_name["ribs-m1"].Solids()[0], "Z", 0.5),
        ("tx-rib", by_name["tx-ribs"].Solids()[0], "Z", 0.5),
        ("module-stiffener-bar", by_name["stiffeners-m1"].Solids()[0], "Z", 0.5),
        ("tx-stiffener-bar", by_name["tx-stiffener"].Solids()[0], "Z", 0.5),
        ("empty-slot-spacer", d.empty_slot_spacer(p), "Z", 0.5),
        ("clamp-base-plate", clamp["clamp-base-plate"], "Y", 0.90),
        ("clamp-tilt-swivel", clamp["clamp-tilt-swivel"], "Y", 0.10),
        ("clamp-jaw-fixed", clamp["clamp-jaw-fixed"], "Y", 0.50),
        ("clamp-jaw-cap", clamp["clamp-jaw-cap"], "Y", 0.50),
    ]
    written = []
    for stem, sh, ax, zf in items:
        written += _export_step_and_dxf(sh, sub, stem, dxf_axis=ax, z_frac=zf)
    return written


def export(p: Params, parts: list, out: Path) -> list:
    """STEP/DXF + BOM: printed parts, JLCCNC SUS304 parts + pole clamp, exploded assembly, and mechanical_bom.csv."""
    sub = out / tag(p)
    sub.mkdir(parents=True, exist_ok=True)
    written = []
    for part in parts:
        if part.printed:
            sh = part.shape
            if part.name == "rx-bezel":
                bb = sh.BoundingBox()
                sh = sh.translate((-bb.xmin, -bb.ymin, 0.0))
            f = sub / f"{part.name}-{tag(p)}.step"
            cq.exporters.export(sh, str(f))
            written.append(f)
    tx_bz = next((pt.shape for pt in parts if pt.name == "tx-bezel"), None)
    if tx_bz is not None:
        bb_tx = tx_bz.BoundingBox()
        f_tx = sub / "tx-bezel.step"
        cq.exporters.export(tx_bz.translate((-bb_tx.xmin, -bb_tx.ymin, 0.0)), str(f_tx))
        written.append(f_tx)
    written += _standalone_sus304_exports(p, parts, sub)
    written.append(mech_bom.write_mechanical_bom(p, sub / "mechanical_bom.csv"))
    asm = cq.Assembly(name=f"stake-head-exploded-{tag(p)}")
    for part in parts:
        loc = cq.Location(cq.Vector(0, 0, part.explode))
        col = rgb(MATERIALS[material_of(part.name, p)][0])
        solids = part.shape.Solids()
        if len(solids) == 1:
            asm.add(solids[0], name=part.name, color=col, loc=loc)
        else:                                   # colour every solid: viewers drop colours on compounds
            grp = cq.Assembly(name=part.name, loc=loc)
            for i, sol in enumerate(solids):
                grp.add(sol, name=f"{part.name}-{i + 1}", color=col)
            asm.add(grp)
    f = sub / f"exploded-{tag(p)}.step"
    asm.save(str(f))
    written.append(f)
    return written
