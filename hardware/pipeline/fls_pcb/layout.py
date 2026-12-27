"""Axis-aligned rectangle helper shared by the 4x64 MIMO and pocket-poe circuit placers (pure Python, no KiCad)."""

from dataclasses import dataclass


@dataclass
class Rect:
    x0: float
    y0: float
    x1: float
    y1: float
    why: str = ""

    def hits(self, o) -> bool:
        return self.x0 < o.x1 and o.x0 < self.x1 and self.y0 < o.y1 and o.y0 < self.y1
