#!/usr/bin/env python3
"""Board of the power and transmitter tx1: 31.2 x 100 mm, 4 layers, all parts on one side.

python3 board.py place|finish|plan OUT_DIR   same three steps as the receiver board, whose helpers it uses
"""
import importlib.util
import re
import sys
from pathlib import Path

import pcbnew as k

_s = importlib.util.spec_from_file_location("rx8board", Path(__file__).resolve().parents[1] / "rx8" / "board.py"); rx = importlib.util.module_from_spec(_s); _s.loader.exec_module(rx)
W, H, MM, AT, FPS, box, zone = rx.W, rx.H, rx.MM, rx.AT, rx.FPS, rx.box, rx.zone
WIDE = {"Power": (1.0, ("BAT", "VP", "VSW", "+5V", "SW")), "Sender": (.6, ("+12V", "OUTA", "OUTB", "PRI", "SEC", "SEND"))}
#      battery and 5 V terminals face the top edge, the sender terminal the bottom edge
PLACES = {"J1": (9.6, 6.0, 180), "J2": (26.7, 6.0, 180), "H1": (15.6, 14.2, 0), "H2": (12.6, 96.6, 0),
          "Q1": (3.4, 14.4, 90), "R10": (7.6, 13.4, 0), "R11": (7.6, 15.5, 0), "D1": (4.8, 19.2, 0), "Q2": (10.8, 19.2, 0), "R4": (3.0, 23.2, 0), "R5": (7.2, 23.2, 0), "U2": (11.2, 23.6, 0),
          "R1": (3.0, 25.4, 0), "R2": (7.2, 25.4, 0), "R3": (3.0, 27.5, 0), "C5": (7.2, 27.5, 0), "C1": (4.0, 33.6, 0),
          "C8": (19.8, 15.4, 90), "C9": (22.2, 15.4, 90), "C10": (24.6, 15.4, 90), "R6": (28.6, 13.6, 0), "D3": (28.6, 16.0, 0), "L1": (26.0, 21.0, 0), "D2": (26.0, 27.0, 180), "U1": (18.0, 27.4, 0), "C7": (18.0, 22.9, 0),
          "C2": (12.8, 28.0, 90), "C3": (12.6, 33.6, 90), "C4": (16.0, 32.2, 0), "R7": (16.0, 34.4, 0), "C6": (20.2, 32.2, 0), "R9": (24.4, 31.0, 0), "R8": (28.6, 31.0, 0), "R12": (28.6, 33.2, 0), "C18": (20.2, 34.4, 0), "R18": (16.0, 36.5, 0), "R19": (20.2, 36.5, 0),
          "C11": (26.0, 36.0, 0), "U5": (26.0, 40.0, 0), "C12": (10.0, 44.6, 0), "C13": (19.0, 47.0, 90), "C15": (28.4, 47.0, 90), "U3": (16.0, 53.8, 0), "U4": (25.4, 53.8, 0), "C14": (22.6, 47.0, 90), "C16": (25.0, 47.0, 90),
          "J4": (3.6, 56.8, 0), "R13": (16.0, 59.0, 0), "R14": (16.0, 61.0, 0), "R15": (25.4, 59.0, 0), "R16": (25.4, 61.0, 0), "C17": (20.6, 64.2, 0), "T1": (21.0, 73.6, 0), "L2": (15.0, 85.0, 0), "R17": (20.4, 85.0, 0), "J3": (21.0, 93.6, 0)}

# broad copper where the 5 V converter carries its full current
POURS = (("+5V", [(18.6, 12.9), (25.6, 12.9), (25.6, 23.4), (21.6, 23.4), (21.6, 16), (18.6, 16)]), ("SW", [(19.2, 24.7), (26.5, 24.7), (26.5, 18.9), (30.7, 18.9), (30.7, 28.7), (26.5, 28.7), (26.5, 26.1), (19.2, 26.1)]),
         ("VSW", [(11.1, 18.4), (14.6, 18.4), (14.6, 25.2), (16.9, 25.2), (16.9, 28.4), (11.9, 28.4), (11.9, 25.6), (13.3, 25.6), (13.3, 20), (11.1, 20)]))


def toroid():
    """12.7 mm ring core lying flat, held by its four wires and a drop of epoxy."""
    f = k.FOOTPRINT(None); f.SetFPID(k.LIB_ID("tx1", "Toroid_4_wires")); f.SetAttributes(k.FP_THROUGH_HOLE)
    for n, x, y in (("1", -8, -4), ("2", -8, 4), ("3", 8, 4), ("4", 8, -4)):
        q = k.PAD(f); q.SetNumber(n); q.SetAttribute(k.PAD_ATTRIB_PTH); q.SetShape(k.PAD_SHAPE_CIRCLE); q.SetSize(k.VECTOR2I(MM(2), MM(2))); q.SetDrillSize(k.VECTOR2I(MM(1), MM(1))); q.SetLayerSet(q.PTHMask()); q.SetPosition(k.VECTOR2I(MM(x), MM(y))); f.Add(q)
    for layer, r in ((k.F_SilkS, 6.4), (k.F_CrtYd, 6.9)): s = k.PCB_SHAPE(f); s.SetShape(k.SHAPE_T_CIRCLE); s.SetCenter(k.VECTOR2I(0, 0)); s.SetEnd(k.VECTOR2I(MM(r), 0)); s.SetLayer(layer); s.SetWidth(MM(.12 if layer == k.F_SilkS else .05)); f.Add(s)
    return f


def place(out):
    b = k.NewBoard(str(out / "tx1-placed.kicad_pcb")); b.SetCopperLayerCount(4); ds = b.GetDesignSettings(); ds.m_TrackMinWidth = MM(.15); ds.m_MinClearance = MM(.18); ds.m_ViasMinSize = MM(.5); ds.m_CopperEdgeClearance = MM(.3); ds.m_HoleToHoleMin = MM(.25); ds.m_MinThroughDrill = MM(.2); ds.m_MinResolvedSpokes = 1
    ns = ds.m_NetSettings; nc = ns.GetDefaultNetclass(); nc.SetClearance(MM(.2)); nc.SetTrackWidth(MM(.25)); nc.SetViaDiameter(MM(.6)); nc.SetViaDrill(MM(.3))
    for name, (w, members) in WIDE.items():
        c = k.NETCLASS(name); c.SetClearance(MM(.2)); c.SetTrackWidth(MM(w)); c.SetViaDiameter(MM(.8)); c.SetViaDrill(MM(.4)); ns.SetNetclass(name, c); [ns.SetNetclassPatternAssignment(n, name) for n in members]
    comps, nets = rx.netlist(out / "tx1.net"); info = {n: k.NETINFO_ITEM(b, n) for n in sorted(set(nets.values()))}; [b.Add(n) for n in info.values()]; where = dict(PLACES); io = k.PCB_IO_KICAD_SEXPR(); io.FootprintSave(str(out / "tx1.pretty"), toroid())
    for ref, val, fp, lcsc, sheet, ts in comps:
        lib, name = fp.split(":"); f = k.PCB_IO_KICAD_SEXPR().FootprintLoad(str(out / "tx1.pretty") if lib == "tx1" else f"{FPS}{lib}.pretty", name); f.SetFPID(k.LIB_ID(lib, name)); f.SetReference(ref); f.SetValue(val); f.SetPath(k.KIID_PATH(sheet + ts)); b.Add(f)
        x, y, r = where.pop(ref); f.SetPosition(AT(x, y)); f.SetOrientationDegrees(r)
        for q in f.Pads():
            n = nets.get((ref, q.GetNumber()))
            if n: q.SetNet(info[n])
        f.SetField("LCSC", lcsc); [g.SetVisible(False) for g in f.GetFields()]
    assert not where, where
    rx.orient(b); [b.FindFootprintByReference(r).SetOrientationDegrees(0) for r in ("C1", "C12")]; edge = box(0, 0, W, H)
    for (x0, y0), (x1, y1) in zip(edge, edge[1:] + edge[:1]): s = k.PCB_SHAPE(b); s.SetShape(k.SHAPE_T_SEGMENT); s.SetStart(AT(x0, y0)); s.SetEnd(AT(x1, y1)); s.SetLayer(k.Edge_Cuts); s.SetWidth(MM(.1)); b.Add(s)
    for l in (k.In1_Cu, k.In2_Cu): zone(b, "GND", l, box(.3, .3, W - .3, H - .3), 0, "ground")
    for text, x, y, size in (("- M18 +", 7, 12.0, .8), ("- 5V +", 24.2, 12.0, .8), ("SENDER", 23.5, 87.3, 1)): t = k.PCB_TEXT(b); t.SetText(text); t.SetLayer(k.F_SilkS); t.SetPosition(AT(x, y)); t.SetTextSize(k.VECTOR2I(MM(size), MM(size))); t.SetTextThickness(MM(.15)); b.Add(t)
    k.SaveBoard(str(out / "tx1-placed.kicad_pcb"), b); k.ExportSpecctraDSN(b, str(out / "tx1.dsn")); d = out / "tx1.dsn"; t = d.read_text()
    for l in ("In1.Cu", "In2.Cu"): t = re.sub(rf"(\(layer {l}\s+\(type) signal", r"\1 power", t)
    i = t.index("(boundary"); j = t.index(")", i); t = t[:i] + t[i:j].replace("100000", "100150").replace("131200", "131050").replace("-50000", "-50150").replace("-150000", "-149850") + t[j:]; d.write_text(t)


def finish(out):
    b = k.LoadBoard(str(out / "tx1-placed.kicad_pcb")); assert k.ImportSpecctraSES(b, str(out / "tx1.ses"))
    for t in b.GetTracks():
        if t.GetClass() == "PCB_TRACK" and t.GetWidth() < MM(.25): t.SetWidth(MM(.25))    # the router leaves slivers at pins
    for net, pts in POURS: zone(b, net, k.F_Cu, pts, 2, "power")
    for z in b.Zones():
        if z.GetZoneName() == "power": z.SetPadConnection(k.ZONE_CONNECTION_FULL)
    for l in (k.F_Cu, k.B_Cu): zone(b, "GND", l, box(.3, .3, W - .3, H - .3), 0, "ground fill")
    k.ZONE_FILLER(b).Fill(b.Zones()); t = k.PCB_TEXT(b); t.SetText("tx1 rev A  not built, not tested"); t.SetLayer(k.B_SilkS); t.SetMirrored(True); t.SetPosition(AT(W / 2, 40)); t.SetTextSize(k.VECTOR2I(MM(1), MM(1))); t.SetTextThickness(MM(.15)); b.Add(t)
    (out / "tx1.kicad_pro").write_text((out / "tx1-placed.kicad_pro").read_text().replace("tx1-placed", "tx1")); k.SaveBoard(str(out / "tx1.kicad_pcb"), b)


def plan(out):
    """Soldering plan for A4 paper: every part with its value."""
    b = k.LoadBoard(str(out / "tx1.kicad_pcb")); o = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W * 2.75}mm" height="{H * 2.75}mm" viewBox="0 0 {W} {H}" font-family="sans-serif" text-anchor="middle"><rect width="{W}" height="{H}" fill="#fff" stroke="#000" stroke-width=".1"/>']
    for f in b.GetFootprints():
        ref = f.GetReference(); c = f.GetBoundingBox(False).GetCenter(); x, y = k.ToMM(c.x) - 100, k.ToMM(c.y) - 50; mark = ref[0] in "UJQT" or ref in ("C1", "C12", "D1", "D2", "D3")
        for q in f.Pads():
            r = q.GetBoundingBox(); o.append(f'<rect x="{k.ToMM(r.GetX()) - 100:.2f}" y="{k.ToMM(r.GetY()) - 50:.2f}" width="{k.ToMM(r.GetWidth()):.2f}" height="{k.ToMM(r.GetHeight()):.2f}" fill="{"#c33" if q.GetNumber() == "1" and mark else {"C": "#f3d9c4", "R": "#cfe0f5"}.get(ref[0], "#ddd")}"/>')
        if ref[0] != "H": o.append(f'<text x="{x:.2f}" y="{y + .35:.2f}" font-size=".95">{f.GetValue() if ref[0] in "RCL" else ref + " " + f.GetValue()}</text>')
    (out / "soldering-plan.svg").write_text("\n".join(o) + "</svg>\n")


if __name__ == "__main__": {"place": place, "finish": finish, "plan": plan}[sys.argv[1]](Path(sys.argv[2]))
