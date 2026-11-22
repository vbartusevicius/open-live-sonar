"""The 2D drawings must show the current front and case: their dimensions come from params.py."""

import sys
from pathlib import Path

from fls_mech.params import for_channels

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools" / "drawings"))

import array_plate  # noqa: E402
import front_128  # noqa: E402
import stake_head  # noqa: E402


def test_rfq_drawing_matches_params():
    p = for_channels(32)
    assert (array_plate.W, array_plate.H) == (p.pzt_w, p.pzt_h)
    assert not hasattr(array_plate, "NOTCH_W"), "dowel datum notches removed (bolt + O-ring registration)"
    assert array_plate.CORNER_R == p.pzt_corner_r and array_plate.TAB_X == p.tab_x_from_piece_edge
    assert abs((array_plate.TXB * 2 + array_plate.TXW) - p.tx_pzt_w) < 1e-6 and array_plate.TXW == p.tx_active_w


def test_layout_and_stake_head_match_params():
    q = for_channels(128)
    assert (front_128.RXW, front_128.RXH, front_128.TXW, front_128.GAP) == (q.plate_w, q.plate_h, q.tx_w, q.tx_web)
    x0, y0, x1, y1, _ = q.outer
    assert abs(stake_head.L - (x1 - x0)) < 1e-9 and abs(stake_head.H - (y1 - y0)) < 1e-9
    assert stake_head.SEG == q.slot_pitch and stake_head.Z_MOD == q.z_mod and stake_head.Z_CAR == q.z_car


def test_rfq_drawings_show_rounded_plate_corners():
    import re

    import array_plate_128
    for mod, p in ((array_plate, for_channels(32)), (array_plate_128, for_channels(128))):
        mod.main()
        svg = mod.OUT.read_text(encoding="utf-8")
        assert "SUS304" not in svg and "O-ring" not in svg, "vendor RFQ drawing must show only the piezo vendor part"
        w = f'{p.pzt_w * 6:.2f}' if mod is array_plate_128 else None
        rounded = [m for m in re.finditer(r'<rect [^>]*width="([\d.]+)"[^>]*rx="([\d.]+)"', svg) if float(m.group(2)) > 0]
        assert rounded, mod.__name__
        if w:
            assert any(m.group(1) == w for m in rounded), "128-ch plate outline must be rounded"
