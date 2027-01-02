#!/usr/bin/env python3
"""Board of the 8-receiver rx8: 31.2 x 100 mm, 4 layers, parts on one side only (for a heating table).

python3 board.py place OUT_DIR    footprints from the schematic netlist, placement, planes, router input
python3 board.py finish OUT_DIR   router result, filled planes, saved board
python3 board.py plan OUT_DIR     soldering plan with the value of every part
"""
import re
import sys
from pathlib import Path

import pcbnew as k

W, H, PITCH, X0 = 31.2, 100.0, 3.8, 2.3
MM = k.FromMM; FPS = "/usr/share/kicad/footprints/"; AT = lambda x, y: k.VECTOR2I(MM(100 + x), MM(50 + y))
# y of each part of one receiver, top to bottom
ROWS = {"R01": 6.7, "D": 9.85, "R02": 13.0, "C01": 15.0, "R04": 17.0, "R03": 19.0, "R05": 32.48, "C02": 34.47, "L": 37.79, "R06": 41.11, "R07": 43.05, "C03": 45.02, "C08": 47.0, "U": 50.1,
        "R08": 53.39, "R09": 55.3, "C04": 57.27, "C05": 59.24, "C06": 61.21, "C07": 63.18}


# every second receiver has its coil lower down: side by side, 3.8 mm apart, the open coils would talk to each other
ODD = {"R05": 32.48, "R06": 34.42, "R07": 36.34, "C03": 38.28, "C02": 40.26, "L": 43.58}


def places():
    p = {"J1": (W / 2, 2.0, 0), "J2": None, "H1": (3.2, 84.6, 0), "H2": (27.8, 84.6, 0)}
    for ch in range(8):
        x = X0 + PITCH * ch
        for key, y in {**ROWS, **(ODD if ch % 2 else {})}.items():
            ref = f"{key[0]}{ch + 1}{key[1:]}" if len(key) == 3 else f"U{11 + ch}" if key == "U" else f"{key}{ch + 1}"; p[ref] = (x, y, {"D": 90, "U": 90, "L": 90}.get(key, 0))
    for n in range(4): x = X0 + PITCH * (2 * n + .5); p[f"U{n + 1}"] = (x, 24.9, 0); p[f"C{31 + n}"] = (x - 1.9, 30.53, 0); p[f"C{35 + n}"] = (x + 1.9, 30.53, 180)
    for a, (x, l, r) in enumerate(((7.8, 2.2, 13.5), (23.2, 17.5, 28.8))):
        p[f"U{5 + a}"] = (x, 69.0, 0); c = 11 + 10 * a
        for i, (k2, side) in enumerate(((7, l), (0, l), (1, l), (5, l), (6, l), (3, l), (2, l), (4, r))): p[f"C{c + k2}"] = (side, (65.6 + 1.98 * i) if side == l else 73.1, 0)
        for i in range(3): p[f"R{1 + 3 * a + i}"] = (r, 71.1 - 1.97 * i, 0)
    p.update({"R7": (13.5, 65.15, 0), "R8": (28.8, 65.15, 0), "R9": (28.8, 75.2, 0), "R10": (28.8, 77.2, 0), "C5": (25.2, 75.2, 0), "C6": (25.2, 77.2, 0), "J3": (16.4, 85.2, 180), "FB1": (21.8, 83.6, 0), "C1": (21.8, 81.6, 0), "C2": (21.8, 85.6, 0),
              "C3": (21.8, 79.6, 0), "U7": (13.2, 76.6, 0), "C4": (13.0, 79.5, 180), "FB2": (8.6, 79.5, 180), "J2": (6.61, 94.9, 90)}); return p


def elements():
    """Row of holes for the ceramic wires: signal at the edge, ground behind it."""
    f = k.FOOTPRINT(None); f.SetFPID(k.LIB_ID("rx8", "Elements_8x3.8mm")); f.SetAttributes(k.FP_THROUGH_HOLE | k.FP_EXCLUDE_FROM_BOM | k.FP_EXCLUDE_FROM_POS_FILES)
    for i in range(16):
        q = k.PAD(f); q.SetNumber(str(i + 1)); q.SetAttribute(k.PAD_ATTRIB_PTH); q.SetShape(k.PAD_SHAPE_OVAL if i % 2 else k.PAD_SHAPE_RECT); q.SetSize(k.VECTOR2I(MM(1.7), MM(1.5))); q.SetDrillSize(k.VECTOR2I(MM(.9), MM(.9)))
        q.SetLayerSet(q.PTHMask()); q.SetPosition(k.VECTOR2I(MM(X0 - W / 2 + PITCH * (i // 2)), MM(2.4 * (i % 2)))); f.Add(q)
    return f


def netlist(path):
    s = path.read_text(); comps = re.findall(r'\(comp\s+\(ref "([^"]+)"\)\s+\(value "([^"]*)"\)\s+\(footprint "([^"]*)"\)(.*?)(?=\(comp\s|\(libparts)', s, re.S); nets = {}
    for name, body in re.findall(r'\(net\s+\(code "[^"]*"\)\s+\(name "([^"]*)"\)(.*?)(?=\(net\s+\(code|\Z)', s, re.S):
        for ref, pin in re.findall(r'\(node\s+\(ref "([^"]+)"\)\s+\(pin "([^"]+)"\)', body): nets[ref, pin] = name
    return [(r, v, f, "".join(re.findall(r'\(field\s+\(name "LCSC"\)\s+"([^"]*)"\)', b)[:1]), "".join(re.findall(r'\(sheetpath\s+\(names "[^"]*"\)\s+\(tstamps "([^"]*)"\)', b)[:1]), re.findall(r'\(tstamps "([^"]*)"\)', b)[-1]) for r, v, f, b in comps], nets


def zone(b, net, layer, pts, pri=0, name=""):
    z = k.ZONE(b); z.SetLayer(layer); z.SetNet(b.FindNet(net)); z.Outline().NewOutline(); [z.Outline().Append(AT(x, y)) for x, y in pts]
    z.SetLocalClearance(MM(.2)); z.SetMinThickness(MM(.2)); z.SetAssignedPriority(pri); z.SetPadConnection(k.ZONE_CONNECTION_THERMAL); z.SetThermalReliefGap(MM(.25)); z.SetThermalReliefSpokeWidth(MM(.35)); z.SetIslandRemovalMode(k.ISLAND_REMOVAL_MODE_ALWAYS); z.SetZoneName(name); b.Add(z)


def box(x0, y0, x1, y1): return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]


def orient(b):
    """Turn two-pin parts end for end where that shortens the connections; ground and supplies go down to planes and do not count."""
    flip = [f for f in b.GetFootprints() if f.GetReference()[0] in "RCLF" and len(list(f.Pads())) == 2]; nets = {}
    for q in (q for f in b.GetFootprints() for q in f.Pads() if q.GetNetname() not in ("", "GND", "+5VA", "+3V3A")): nets.setdefault(q.GetNetname(), []).append(q)

    def length(f):
        t = 0
        for q in f.Pads():
            a = q.GetPosition(); d = [abs(a.x - o.GetPosition().x) + abs(a.y - o.GetPosition().y) for o in nets.get(q.GetNetname(), []) if o.GetParentFootprint().GetReference() != f.GetReference()]; t += min(d) + .3 * sum(d) / len(d) if d else 0
        return t
    for _ in range(4):
        for f in flip:
            a = length(f); f.SetOrientationDegrees(f.GetOrientationDegrees() + 180)
            if length(f) >= a: f.SetOrientationDegrees(f.GetOrientationDegrees() + 180)


def place(out):
    b = k.NewBoard(str(out / "rx8-placed.kicad_pcb")); b.SetCopperLayerCount(4); ds = b.GetDesignSettings(); ds.m_TrackMinWidth = MM(.1); ds.m_MinClearance = MM(.15); ds.m_ViasMinSize = MM(.5); ds.m_CopperEdgeClearance = MM(.3); ds.m_HoleToHoleMin = MM(.25); ds.m_MinResolvedSpokes = 1
    nc = ds.m_NetSettings.GetDefaultNetclass(); nc.SetClearance(MM(.15)); nc.SetTrackWidth(MM(.2)); nc.SetViaDiameter(MM(.5)); nc.SetViaDrill(MM(.3))
    comps, nets = netlist(out / "rx8.net"); info = {n: k.NETINFO_ITEM(b, n) for n in sorted(set(nets.values()))}; [b.Add(n) for n in info.values()]; where = places(); io = k.PCB_IO_KICAD_SEXPR()
    e = elements(); k.PCB_IO_KICAD_SEXPR().FootprintSave(str(out / "rx8.pretty"), e)
    for ref, val, fp, lcsc, sheet, ts in comps:
        lib, name = fp.split(":"); f = io.FootprintLoad(str(out / "rx8.pretty") if lib == "rx8" else f"{FPS}{lib}.pretty", name); f.SetFPID(k.LIB_ID(lib, name)); f.SetReference(ref); f.SetValue(val); f.SetPath(k.KIID_PATH(sheet + ts)); b.Add(f)
        x, y, r = where.pop(ref); f.SetPosition(AT(x, y)); f.SetOrientationDegrees(r)
        for q in f.Pads():
            n = nets.get((ref, q.GetNumber()))
            if n: q.SetNet(info[n])
        f.SetField("LCSC", lcsc); [g.SetVisible(False) for g in f.GetFields()]; t = f.Reference(); t.SetTextSize(k.VECTOR2I(MM(.8), MM(.8))); t.SetTextThickness(MM(.12)); t.SetVisible(ref in ("U1", "U2", "U3", "U4", "U5", "U6", "J2", "J3")); t.SetPosition(f.GetBoundingBox(False).GetCenter() + k.VECTOR2I(0, MM(1.9 if ref == "J3" else 0))); t.SetTextAngleDegrees(0)
    assert not where, where
    orient(b)
    for (x0, y0), (x1, y1) in zip(box(0, 0, W, H), box(0, 0, W, H)[1:] + [(0, 0)]): s = k.PCB_SHAPE(b); s.SetShape(k.SHAPE_T_SEGMENT); s.SetStart(AT(x0, y0)); s.SetEnd(AT(x1, y1)); s.SetLayer(k.Edge_Cuts); s.SetWidth(MM(.1)); b.Add(s)
    full = box(.3, .3, W - .3, H - .3); zone(b, "GND", k.In1_Cu, full, 0, "ground"); zone(b, "+5VA", k.In2_Cu, box(.3, .3, W - .3, 36), 0, "5V"); zone(b, "+3V3A", k.In2_Cu, box(.3, 36.3, W - .3, 79), 0, "3V3"); zone(b, "GND", k.In2_Cu, box(.3, 79.3, W - .3, H - .3), 0, "ground low")
    k.SaveBoard(str(out / "rx8-placed.kicad_pcb"), b); k.ExportSpecctraDSN(b, str(out / "rx8.dsn")); d = out / "rx8.dsn"; t = d.read_text()
    for l in ("In1.Cu", "In2.Cu"): t = re.sub(rf"(\(layer {l}\s+\(type) signal", r"\1 power", t)
    i = t.index("(boundary"); j = t.index(")", i); t = t[:i] + t[i:j].replace("100000", "100150").replace("131200", "131050").replace("-50000", "-50150").replace("-150000", "-149850") + t[j:]; d.write_text(t)


def finish(out):
    b = k.LoadBoard(str(out / "rx8-placed.kicad_pcb")); assert k.ImportSpecctraSES(b, str(out / "rx8.ses"))
    for t in b.GetTracks():
        if t.GetClass() == "PCB_TRACK" and t.GetWidth() < MM(.15): t.SetWidth(MM(.15))    # the router leaves a few slivers at pins
    for l in (k.F_Cu, k.B_Cu): zone(b, "GND", l, box(.3, .3, W - .3, H - .3), 0, "ground fill")
    k.ZONE_FILLER(b).Fill(b.Zones()); t = k.PCB_TEXT(b); t.SetText("rx8 rev A  not built, not tested"); t.SetLayer(k.B_SilkS); t.SetMirrored(True); t.SetPosition(AT(W / 2, 60)); t.SetTextSize(k.VECTOR2I(MM(1), MM(1))); t.SetTextThickness(MM(.15)); b.Add(t)
    (out / "rx8.kicad_pro").write_text((out / "rx8-placed.kicad_pro").read_text().replace("rx8-placed", "rx8")); k.SaveBoard(str(out / "rx8.kicad_pcb"), b)


def plan(out):
    """Soldering plan for A4 paper: every part with its value."""
    b = k.LoadBoard(str(out / "rx8.kicad_pcb")); o = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W * 2.75}mm" height="{H * 2.75}mm" viewBox="0 0 {W} {H}" font-family="sans-serif" text-anchor="middle"><rect width="{W}" height="{H}" fill="#fff" stroke="#000" stroke-width=".1"/>']
    for f in b.GetFootprints():
        ref, val = f.GetReference(), f.GetValue().replace(" C0G", "").replace(" 1A", ""); c = f.GetBoundingBox(False).GetCenter() if ref[0] in "UJ" else f.GetPosition(); x, y = k.ToMM(c.x) - 100, k.ToMM(c.y) - 50
        color = {"C": "#f3d9c4", "R": "#cfe0f5", "L": "#ddd", "F": "#ddd"}.get(ref[0], "#eee")
        for q in f.Pads():
            r = q.GetBoundingBox(); o.append(f'<rect x="{k.ToMM(r.GetX()) - 100:.2f}" y="{k.ToMM(r.GetY()) - 50:.2f}" width="{k.ToMM(r.GetWidth()):.2f}" height="{k.ToMM(r.GetHeight()):.2f}" fill="{"#c33" if q.GetNumber() == "1" and ref[0] in "UJ" else color}"/>')
        big = ref[:2] in ("U1", "U2", "U3", "U4", "U5", "U6") and len(ref) == 2; t = f"{ref} {val}" if big or ref[0] == "J" else "switch" if len(ref) == 3 and ref[0] == "U" else val
        o.append(f'<text x="{x:.2f}" y="{y + .35:.2f}" font-size="{1.1 if ref[0] != "D" else .9}"' + (f' transform="rotate(-90 {x:.2f} {y:.2f})"' if big else "") + f'>{t if ref[0] != "H" else ""}</text>')
    (out / "soldering-plan.svg").write_text("\n".join(o) + "</svg>\n")


if __name__ == "__main__": {"place": place, "finish": finish, "plan": plan}[sys.argv[1]](Path(sys.argv[2]))
