"""Schematic as code: parts (ref, footprint kind, side, group) and nets (name → [(ref, pin)]).

Part choices are the smallest catalogue packages (est.) until the real schematic review; pin numbers follow the
generic footprints in footprints.py. The legacy 32-ch RX module and TX contact board builders lived here before
ADR-0041 archived the stake head; the 4x64 MIMO and pocket-poe circuits build their own `Circuit` instances.
"""

from dataclasses import dataclass, field


@dataclass
class Part:
    ref: str
    kind: str                 # footprint kind in footprints.py
    side: str                 # "F" (faces the plate) or "B" (faces the carrier)
    group: str                # placement group (channel cell, ADC block, power, connector)
    fixed: tuple = None       # (x, y) for mechanically placed parts (spring pins), module coordinates


@dataclass
class Circuit:
    name: str
    parts: dict = field(default_factory=dict)
    nets: dict = field(default_factory=dict)

    def add(self, ref, kind, side, group, fixed=None):
        assert ref not in self.parts, f"duplicate part ref {ref}"
        self.parts[ref] = Part(ref, kind, side, group, fixed)
        return ref

    def connect(self, net, *pins):
        self.nets.setdefault(net, []).extend(pins)

    def passive(self, ref, kind, side, group, a, b):
        self.add(ref, kind, side, group)
        self.connect(a, (ref, "1"))
        self.connect(b, (ref, "2"))
