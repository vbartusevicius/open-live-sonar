"""Automated PCB gate tests for clean-sheet 4x64 FDM-MIMO 4-layer zero-BGA boards (ADR-0039)."""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "hardware" / "pipeline"))

from bench_score import score  # noqa: E402
from fls_pcb.mimo_4x64 import (  # noqa: E402
    MIMO_LIB,
    mimo_carrier_circuit,
    mimo_rx_32_circuit,
    mimo_tx_4ch_circuit,
)


def test_mimo_4x64_circuits_zero_bga_and_expected_channel_counts():
    rx = mimo_rx_32_circuit()
    tx = mimo_tx_4ch_circuit()
    car = mimo_carrier_circuit()

    for c in (rx, tx, car):
        for ref, pt in c.parts.items():
            assert "bga" not in pt.kind.lower(), f"{c.name} contains BGA part {ref} ({pt.kind})"

    # 32x ADS7046 + 16x OPA2810 + 16x TS5A23159 on mimo-rx-32
    assert sum(1 for pt in rx.parts.values() if pt.kind == "x2qfn8_15x15") == 32
    assert sum(1 for pt in rx.parts.values() if pt.kind == "soic8") == 16
    assert sum(1 for pt in rx.parts.values() if pt.kind == "vssop10") == 16
    # 5x MD1213 + 5x TC6320 (4 active corner + 1 reserved y=0 Vernier) on mimo-tx-4ch
    assert sum(1 for r in tx.parts if r.startswith("U_MD")) == 5
    assert sum(1 for r in tx.parts if r.startswith("Q_TC")) == 5
    # 64 plain CMOS SDO lines (32 left + 32 right) routed into ECP5 SODIMM on mimo-carrier
    sdo_nets = [n for n in car.nets if n.startswith("SDO_L") or n.startswith("SDO_R")]
    assert len(sdo_nets) == 64
    # All new MIMO silicon parts carry LCSC + >= 2 distributor SKUs
    for key, spec in MIMO_LIB.items():
        assert spec.lcsc.startswith("C") and spec.mouser and spec.digikey, f"Incomplete SKU for {key}"


def test_mimo_4x64_routed_boards_zero_unrouted_zero_drc_violations():
    base = ROOT / "build" / "pcb" / "mimo-4x64"
    for board in ("mimo-rx-32", "mimo-tx-4ch", "mimo-carrier"):
        routed = base / board / f"{board}-routed.kicad_pcb"
        assert routed.exists(), f"Missing routed board: {routed}"
        res = score(routed)
        assert res["unrouted"] == 0, f"{board} has {res['unrouted']} unrouted airwires"
        assert res["violations"] == 0, f"{board} has {res['violations']} DRC violations: {res['kinds']}"
        sc_file = routed.with_suffix(".score.json")
        if sc_file.exists():
            saved = json.loads(sc_file.read_text(encoding="utf-8"))
            assert saved["unrouted"] == 0 and saved["violations"] == 0
