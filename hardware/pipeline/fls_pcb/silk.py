"""Clean component silkscreen outlines and collision-free reference designator placement."""

import pcbnew

from .footprints import PARTS

MM = pcbnew.FromMM


def _v(x, y):
    return pcbnew.VECTOR2I(MM(x), MM(y))


def _silk_seg(fp, x0, y0, x1, y1, width=0.15):
    s = pcbnew.PCB_SHAPE(fp)
    s.SetShape(pcbnew.SHAPE_T_SEGMENT); s.SetStart(_v(x0, y0)); s.SetEnd(_v(x1, y1))
    s.SetLayer(pcbnew.F_SilkS); s.SetWidth(MM(width)); fp.Add(s)


def _silk_dot(fp, x, y, r=0.14):
    s = pcbnew.PCB_SHAPE(fp)
    s.SetShape(pcbnew.SHAPE_T_CIRCLE); s.SetCenter(_v(x, y)); s.SetEnd(_v(x + r, y))
    s.SetLayer(pcbnew.F_SilkS); s.SetWidth(MM(0.08)); s.SetFilled(True); fp.Add(s)


def add_fp_silk(fp, ref, kind, show_all_refs=False):
    pads = PARTS[kind]["pads"]
    ref_item = fp.Reference()
    small = kind in ("r0402", "c0402", "r0603", "c0603")
    sz = 0.48 if small else 0.58
    ref_item.SetTextSize(_v(sz, sz))
    ref_item.SetTextThickness(MM(0.10 if small else 0.12))
    if kind.startswith("pogo"):
        show = ref in ("J1A", "J32A", "J1", "J4", "J5") or ref.startswith("JG")
        ref_item.SetLayer(pcbnew.F_SilkS if show else pcbnew.F_Fab)
        ref_item.SetVisible(show)
        return
    if kind in ("r0402", "c0402", "r0603", "c0603", "r0805", "c0805", "r1206", "c1206", "c1812", "ptc_1812", "led0805", "sod123", "sod123_hv", "smb"):
        _, px1, _, pw, ph = pads[0]
        half = max(0.20, abs(px1) - pw / 2 - 0.22) if abs(px1) - pw / 2 > 0.40 else (0.32 if kind.endswith("0603") else 0.20)
        y = ph / 2 + 0.20
        _silk_seg(fp, -half, -y, half, -y, 0.12)
        _silk_seg(fp, -half, y, half, y, 0.12)
        if kind in ("led0805", "sod123", "sod123_hv", "smb"):
            kx = pads[1][1] - pw / 2 - 0.24
            _silk_seg(fp, kx, -y, kx, y, 0.15)
        on_silk = show_all_refs or kind == "led0805"
        ref_item.SetLayer(pcbnew.F_SilkS if on_silk else pcbnew.F_Fab)
        ref_item.SetVisible(True)
        return
    ref_item.SetLayer(pcbnew.F_SilkS)
    ref_item.SetVisible(True)
    if kind == "sodimm_200":
        # Socket housing + side stainless spring-latch arms (stepping clear of MP1/MP2 solder pads at y=9.4..14.6)
        _silk_seg(fp, -34.6, -5.4, 34.6, -5.4, 0.14)
        _silk_seg(fp, -29.8, 5.4, 29.8, 5.4, 0.14)
        for sx in (-1, 1):
            _silk_seg(fp, sx * 34.6, -5.4, sx * 34.6, 9.2, 0.14)
            _silk_seg(fp, sx * 30.0, 5.4, sx * 30.0, 9.2, 0.14)
            _silk_seg(fp, sx * 34.6, 14.8, sx * 34.6, 25.0, 0.14)
            _silk_seg(fp, sx * 31.8, 14.8, sx * 31.8, 25.0, 0.14)
            _silk_seg(fp, sx * 31.8, 25.0, sx * 34.6, 25.0, 0.14)
        _silk_dot(fp, 32.4, -4.1)
        return
    sig_pads = [p for p in pads if p[0] not in ("EP", "MP1", "MP2")]
    mx = max(abs(x) + w / 2 for _, x, _, w, _ in sig_pads)
    my = max(abs(y) + h / 2 for _, _, y, _, h in sig_pads)
    if kind.startswith(("qfn", "lga")):
        body = float(kind.split("_")[1].split("x")[0].replace("35", "3.5").replace("25", "2.5")) if "x" in kind else mx * 2
        b = body / 2 + 0.15
        for sx in (-1, 1):
            for sy in (-1, 1):
                _silk_seg(fp, sx * b, sy * b, sx * (b - 0.30), sy * b, 0.12)
                _silk_seg(fp, sx * b, sy * b, sx * b, sy * (b - 0.30), 0.12)
    else:
        ox, oy = mx + 0.25, my + 0.25
        for (ax, ay), (bx, by) in (((-ox, -oy), (ox, -oy)), ((ox, -oy), (ox, oy)),
                                   ((ox, oy), (-ox, oy)), ((-ox, oy), (-ox, -oy))):
            _silk_seg(fp, ax, ay, bx, by, 0.12)
    p1 = sig_pads[0]
    _silk_dot(fp, p1[1] - p1[3] / 2 - 0.32 if p1[1] <= 0 else p1[1] + p1[3] / 2 + 0.32, p1[2])


def board_text(board, text, x, y, layer, size=0.9):
    t = pcbnew.PCB_TEXT(board)
    t.SetText(text); t.SetPosition(_v(x, y)); t.SetLayer(layer)
    t.SetTextSize(_v(size, size)); t.SetTextThickness(MM(max(0.12, size * 0.16)))
    if layer == pcbnew.B_SilkS:
        t.SetMirrored(True)
    board.Add(t)


def add_board_silk(board, circuit, placed, w, h, cutouts=()):
    title = f"{circuit.name} v2-120deg"
    if circuit.name == "rx-front-32":
        board_text(board, title, w / 2, 2.2, pcbnew.F_SilkS, 0.70)
        board_text(board, title, w / 2, h / 2 - 2.3, pcbnew.B_SilkS, 0.65)
        board_text(board, "J2 B2B 100P", w / 2, h / 2 + 2.3, pcbnew.B_SilkS, 0.65)
    elif circuit.name == "rx-adc-32":
        board_text(board, title, w / 2, 1.8, pcbnew.F_SilkS, 0.70)
        board_text(board, title, w / 2, 1.8, pcbnew.B_SilkS, 0.70)
        board_text(board, "J2 B2B 100P", w / 2, h / 2 - 2.3, pcbnew.F_SilkS, 0.70)
        board_text(board, "J1 STACKER 50P", w / 2, h / 2 + 3.2, pcbnew.B_SilkS, 0.65)
    elif circuit.name == "tx-board":
        board_text(board, "tx-board", 12.8, 2.5, pcbnew.F_SilkS, 0.65)
        board_text(board, "tx-board", 12.8, 2.5, pcbnew.B_SilkS, 0.65)
        board_text(board, "TX1 HV", placed["J1"][0] + 3.5, placed["J1"][1], pcbnew.F_SilkS, 0.65)
        board_text(board, "TX_RTN", placed["J4"][0] + 3.5, placed["J4"][1], pcbnew.F_SilkS, 0.65)
        board_text(board, "J10 HV IN", placed["J10"][0], placed["J10"][1] + 5.2, pcbnew.B_SilkS, 0.65)
    elif circuit.name.startswith("carrier"):
        board_text(board, circuit.name, w - 25.0, h - 2.2, pcbnew.F_SilkS, 0.70)
        board_text(board, circuit.name, w - 25.0, 6.0, pcbnew.B_SilkS, 0.70)


def _board_seg(board, x0, y0, x1, y1, layer, width=0.15):
    s = pcbnew.PCB_SHAPE(board)
    s.SetShape(pcbnew.SHAPE_T_SEGMENT); s.SetStart(_v(x0, y0)); s.SetEnd(_v(x1, y1))
    s.SetLayer(layer); s.SetWidth(MM(width)); board.Add(s)


def _dashed_fence(board, x0, y0, x1, y1, layer, obs, step=1.8, duty=0.58):
    import math
    L = math.hypot(x1 - x0, y1 - y0)
    n = max(1, int(L / step))
    for i in range(n):
        t0, t1 = i / n, min(1.0, (i + duty) / n)
        ax, ay = x0 + (x1 - x0) * t0, y0 + (y1 - y0) * t0
        bx, by = x0 + (x1 - x0) * t1, y0 + (y1 - y0) * t1
        sx0, sy0, sx1, sy1 = min(ax, bx) - 0.25, min(ay, by) - 0.25, max(ax, bx) + 0.25, max(ay, by) + 0.25
        if not any(sx0 < o2 and o0 < sx1 and sy0 < o3 and o1 < sy1 for o0, o1, o2, o3 in obs):
            _board_seg(board, ax, ay, bx, by, layer, 0.15)


def place_silk_refs(board, w, h, hard_keep, corner_r=0.0, circuit_name="", cutouts=()):
    pads, silk_obs, placed_txt = {"F": [], "B": []}, {"F": [], "B": []}, {"F": [], "B": []}
    for fp in board.GetFootprints():
        for pad in fp.Pads():
            bb = pad.GetBoundingBox()
            x0, y0, x1, y1 = pcbnew.ToMM(bb.GetLeft()), pcbnew.ToMM(bb.GetTop()), pcbnew.ToMM(bb.GetRight()), pcbnew.ToMM(bb.GetBottom())
            for side, layer in (("F", pcbnew.F_Cu), ("B", pcbnew.B_Cu)):
                if pad.IsOnLayer(layer):
                    pads[side].append((x0 - 0.24, y0 - 0.24, x1 + 0.24, y1 + 0.24))
        for g in fp.GraphicalItems():
            if g.GetLayer() in (pcbnew.F_SilkS, pcbnew.B_SilkS):
                bb = g.GetBoundingBox()
                s = "B" if g.GetLayer() == pcbnew.B_SilkS else "F"
                silk_obs[s].append((pcbnew.ToMM(bb.GetLeft()) - 0.12, pcbnew.ToMM(bb.GetTop()) - 0.12,
                                    pcbnew.ToMM(bb.GetRight()) + 0.12, pcbnew.ToMM(bb.GetBottom()) + 0.12))
    for d in board.GetDrawings():
        if d.GetLayer() in (pcbnew.F_SilkS, pcbnew.B_SilkS):
            bb = d.GetBoundingBox()
            s = "B" if d.GetLayer() == pcbnew.B_SilkS else "F"
            placed_txt[s].append((pcbnew.ToMM(bb.GetLeft()) - 0.12, pcbnew.ToMM(bb.GetTop()) - 0.12,
                                  pcbnew.ToMM(bb.GetRight()) + 0.12, pcbnew.ToMM(bb.GetBottom()) + 0.12))
    keep_boxes = [(r.x0 - 0.2, r.y0 - 0.2, r.x1 + 0.2, r.y1 + 0.2) for r in hard_keep]
    if circuit_name.startswith("carrier"):
        fx_f = 24.4
        f_top = h - (58.0 if "128" in circuit_name else 50.2)
        for s_f, lyr_f, fy_f in (("F", pcbnew.F_SilkS, f_top), ("B", pcbnew.B_SilkS, h - 29.0)):
            obs_f = pads[s_f] + silk_obs[s_f] + keep_boxes + placed_txt[s_f]
            _dashed_fence(board, fx_f, fy_f, fx_f, h - 0.8, lyr_f, obs_f)
            _dashed_fence(board, 0.8, fy_f, fx_f, fy_f, lyr_f, obs_f)
        for d in board.GetDrawings():
            if d.GetClass() != "PCB_TEXT" and d.GetLayer() in (pcbnew.F_SilkS, pcbnew.B_SilkS):
                bb = d.GetBoundingBox()
                s = "B" if d.GetLayer() == pcbnew.B_SilkS else "F"
                silk_obs[s].append((pcbnew.ToMM(bb.GetLeft()) - 0.12, pcbnew.ToMM(bb.GetTop()) - 0.12,
                                    pcbnew.ToMM(bb.GetRight()) + 0.12, pcbnew.ToMM(bb.GetBottom()) + 0.12))
    radii_ic = (0.0, 1.4, 2.0, 2.6, 3.3, 4.1, 5.0, 6.0, 7.2, 8.6)
    radii_sm = (0.95, 1.25, 1.60, 2.0, 2.5, 3.1, 3.8, 4.7, 5.8)

    for fp in sorted(board.GetFootprints(), key=lambda f: f.GetReference()[0] in ("R", "C")):
        ri = fp.Reference()
        if not ri.IsVisible() or ri.GetLayer() not in (pcbnew.F_SilkS, pcbnew.B_SilkS):
            continue
        side = "B" if fp.IsFlipped() else "F"
        fab = pcbnew.B_Fab if fp.IsFlipped() else pcbnew.F_Fab
        fx, fy = pcbnew.ToMM(fp.GetPosition().x), pcbnew.ToMM(fp.GetPosition().y)
        kind = str(fp.GetFPID().GetLibItemName())
        is_conn = kind.startswith(("b2b_", "sodimm_"))
        obs = pads[side] + silk_obs[side] + keep_boxes + placed_txt[side]
        radii = tuple(r for r in radii_ic if r >= 3.2) if is_conn else (
            radii_sm if kind in ("r0402", "c0402", "r0603", "c0603") else radii_ic)
        placed_ok = False
        for rot_deg in (0.0, 90.0):
            ri.SetTextAngleDegrees(rot_deg)
            bb = ri.GetBoundingBox()
            nom_w, nom_h = 0.44 * len(fp.GetReference()), 0.60
            if rot_deg == 90.0:
                nom_w, nom_h = nom_h, nom_w
            tw, th = max(pcbnew.ToMM(bb.GetWidth()), nom_w) + 0.16, max(pcbnew.ToMM(bb.GetHeight()), nom_h) + 0.16
            for d in radii:
                pts = [(0.0, 0.0)] if d == 0 else [
                    (0, -d), (0, d), (-d, 0), (d, 0), (-0.75 * d, -0.75 * d), (0.75 * d, -0.75 * d),
                    (-0.75 * d, 0.75 * d), (0.75 * d, 0.75 * d), (-0.4 * d, -d), (0.4 * d, -d), (-0.4 * d, d), (0.4 * d, d),
                ]
                hit_spot = None
                for dx, dy in pts:
                    bx0, by0, bx1, by1 = fx + dx - tw / 2, fy + dy - th / 2, fx + dx + tw / 2, fy + dy + th / 2
                    if bx0 < 0.40 or by0 < 0.40 or bx1 > w - 0.40 or by1 > h - 0.40:
                        continue
                    if not any(bx0 < a1 and a0 < bx1 and by0 < b1 and b0 < by1 for a0, b0, a1, b1 in obs):
                        hit_spot = (fx + dx, fy + dy, (bx0 - 0.08, by0 - 0.08, bx1 + 0.08, by1 + 0.08))
                        break
                if hit_spot:
                    nx, ny, box_ = hit_spot
                    ri.SetPosition(_v(nx, ny))
                    placed_txt[side].append(box_)
                    placed_ok = True
                    break
            if placed_ok:
                break
        if not placed_ok:
            ri.SetTextAngleDegrees(0.0)
            ri.SetLayer(fab)
