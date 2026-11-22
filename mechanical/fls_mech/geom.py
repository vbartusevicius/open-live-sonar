"""Small CadQuery helpers: boxes, cylinders and rounded-rectangle prisms from absolute coordinates."""

import cadquery as cq


def box(x0, y0, z0, x1, y1, z1) -> cq.Solid:
    return cq.Solid.makeBox(x1 - x0, y1 - y0, z1 - z0, pnt=cq.Vector(x0, y0, z0))


def cyl(x, y, z0, z1, d, axis="Z") -> cq.Solid:
    if axis == "Z":
        return cq.Solid.makeCylinder(d / 2, z1 - z0, cq.Vector(x, y, z0))
    if axis == "Y":                                   # x, z fixed; spans y in [z0, z1]
        return cq.Solid.makeCylinder(d / 2, z1 - z0, cq.Vector(x, z0, y), cq.Vector(0, 1, 0))
    return cq.Solid.makeCylinder(d / 2, z1 - z0, cq.Vector(z0, x, y), cq.Vector(1, 0, 0))


def rr_prism(r: tuple, z0: float, z1: float) -> cq.Solid:
    x0, y0, x1, y1, rad = r
    wp = cq.Workplane("XY").workplane(offset=z0).center((x0 + x1) / 2, (y0 + y1) / 2)
    s = wp.rect(x1 - x0, y1 - y0).extrude(z1 - z0)
    if rad > 0.01:
        s = s.edges("|Z").fillet(rad)
    return s.val()


def rr_ring(outer: tuple, inner: tuple, z0: float, z1: float) -> cq.Solid:
    return rr_prism(outer, z0, z1).cut(rr_prism(inner, z0, z1))


def rect_ring(o: tuple, inset0: float, inset1: float, z0: float, z1: float) -> cq.Solid:
    """Rectangular band between insets inset0 < inset1 of rectangle o = (x0, y0, x1, y1)."""
    x0, y0, x1, y1 = o
    a = box(x0 + inset0, y0 + inset0, z0, x1 - inset0, y1 - inset0, z1)
    return a.cut(box(x0 + inset1, y0 + inset1, z0, x1 - inset1, y1 - inset1, z1))


def tapered_window(o: tuple, grow: float, z0: float, z1: float) -> cq.Solid:
    """Frustum: rectangle o grown by `grow` at z0, shrinking at 45° to o at z1 = z0 + grow."""
    x0, y0, x1, y1 = o
    wp = cq.Workplane("XY").workplane(offset=z0).center((x0 + x1) / 2, (y0 + y1) / 2)
    return wp.rect(x1 - x0 + 2 * grow, y1 - y0 + 2 * grow).extrude(z1 - z0, taper=45).val()


def slot_z(x, y, z0, z1, length, width) -> cq.Solid:
    wp = cq.Workplane("XY").workplane(offset=z0).center(x, y)
    if length - width < 0.01:
        return wp.circle(width / 2).extrude(z1 - z0).val()
    return wp.slot2D(length, width, 0).extrude(z1 - z0).val()


def compound(solids: list) -> cq.Compound:
    return cq.Compound.makeCompound(solids)


def cut_all(base: cq.Shape, tools: list) -> cq.Shape:
    return base.cut(*tools).clean() if tools else base


def fuse_all(base: cq.Shape, tools: list) -> cq.Shape:
    return base.fuse(*tools).clean() if tools else base
