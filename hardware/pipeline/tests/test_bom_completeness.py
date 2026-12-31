"""Distributor-SKU completeness of the shared part catalogue, which every board draws from.

The 4x64 MIMO boards have their own BOM and fab gate in `test_mimo_pcb_gate.py`.
"""

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT / "hardware" / "pipeline")]

from fls_pcb.part_catalog import LIB  # noqa: E402


def test_distributor_skus_complete_in_catalogue():
    # Every entry in LIB must have valid LCSC (or "" for Western-sourced specialty parts) + Mouser, DigiKey, TME
    for key, ps in LIB.items():
        assert ps.lcsc == "" or re.match(r"^C\d+$", ps.lcsc), key
        assert ps.mpn and ps.mfr and ps.mouser and ps.digikey and ps.tme, key
