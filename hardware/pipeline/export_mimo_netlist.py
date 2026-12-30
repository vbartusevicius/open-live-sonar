#!/usr/bin/env python3
"""Export KiCad-style .net netlists for the MIMO boards from the Circuit objects.

    docker compose run --rm -T eda "python3 hardware/pipeline/export_mimo_netlist.py"
Writes build/pcb/mimo-4x64/<board>.net — feed to scripts/schematic_erc_audit.py.
"""
from __future__ import annotations
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "hardware" / "pipeline")]

from fls_pcb.mimo_4x64 import (  # noqa: E402
    mimo_carrier_circuit, mimo_pvdf_array_circuit, mimo_rx_32_circuit, mimo_tx_4ch_circuit)
from fls_pcb.mimo_catalog import resolve_mimo_part  # noqa: E402


def emit_net(c) -> str:
    lines = ["(export (version D)", "  (design", f'    (source "fls_pcb.mimo_4x64:{c.name}")']
    lines.append("  (components")
    for ref in sorted(c.parts, key=lambda r: (r[0], r)):
        pt = c.parts[ref]
        spec = resolve_mimo_part(c.name, ref, pt.kind)
        lines.append(f'    (comp (ref {ref}) (value "{spec.spec}")'
                     f' (footprint "fls:{pt.kind}") (libsource (lib mimo) (part {spec.mpn})))')
    lines.append("  )")
    lines.append("  (nets")
    for i, (net, pins) in enumerate(sorted(c.nets.items())):
        lines.append(f'    (net (code {i + 1}) (name "{net}")')
        for ref, pad in sorted(pins):
            lines.append(f'      (node (ref {ref}) (pin {pad}))')
        lines.append("    )")
    lines.append("  )")
    lines.append(")")
    return "\n".join(lines)


def main() -> None:
    out = ROOT / "build" / "pcb" / "mimo-4x64"
    for fn in (mimo_rx_32_circuit, mimo_tx_4ch_circuit, mimo_carrier_circuit, mimo_pvdf_array_circuit):
        c = fn()
        d = out / c.name
        d.mkdir(parents=True, exist_ok=True)
        p = d / f"{c.name}.net"
        p.write_text(emit_net(c))
        print(p, len(c.parts), "parts", len(c.nets), "nets")


if __name__ == "__main__":
    main()
