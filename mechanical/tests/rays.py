"""Measure built solids: material intervals along a line (ray casting through the B-rep)."""

from OCP.gp import gp_Dir, gp_Lin, gp_Pnt
from OCP.IntCurvesFace import IntCurvesFace_ShapeIntersector


def intervals(shape, origin: tuple, direction: tuple, length: float = 1000.0) -> list:
    """Sorted (enter, exit) parameters along the ray where it is inside material."""
    it = IntCurvesFace_ShapeIntersector()
    it.Load(shape.wrapped, 1e-6)
    it.Perform(gp_Lin(gp_Pnt(*origin), gp_Dir(*direction)), 0.0, length)
    ws = sorted({round(it.WParameter(i), 6) for i in range(1, it.NbPnt() + 1)})
    assert len(ws) % 2 == 0, f"odd hit count {ws} from {origin} along {direction}"
    return list(zip(ws[0::2], ws[1::2]))


def first_wall(shape, origin: tuple, direction: tuple) -> float:
    iv = intervals(shape, origin, direction)
    assert iv, f"no material from {origin} along {direction}"
    return iv[0][1] - iv[0][0]
