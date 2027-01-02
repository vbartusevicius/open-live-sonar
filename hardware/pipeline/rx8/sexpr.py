"""Write KiCad schematics from code: symbols placed by pin position, wires, labels."""
import re
import uuid

LIB = "/usr/share/kicad/symbols/"
NS = uuid.UUID("5b1c8f0e-0000-4000-8000-000000000008")
SYM = {"R": ("Device", "R"), "C": ("Device", "C"), "L": ("Device", "L"), "FB": ("Device", "FerriteBead"), "BAV99": ("Diode", "BAV99"),
       "PCM1865": ("Audio", "PCM1864DBT"), "OPA1679": ("Amplifier_Operational", "LM2902"), "AP2112K-3.3": ("Regulator_Linear", "AP2204K-1.5"),
       "J16": ("Connector_Generic", "Conn_02x08_Odd_Even"), "J2": ("Connector_Generic", "Conn_01x02"), "FLAG": ("power", "PWR_FLAG"), "HOLE": ("Mechanical", "MountingHole"),
       "UCC27524D": ("Driver_FET", "UCC27524D"), "TL431": ("Reference_Voltage", "TL431DBZ"), "PMOS": ("Transistor_FET", "TP0610T"), "L78L12": ("Regulator_Linear", "MC78L05_SOT89"), "XFMR": ("Device", "Transformer_1P_1S"),
       "DS": ("Device", "D_Schottky"), "TVS": ("Device", "D_TVS"), "CP": ("Device", "C_Polarized"), "LED": ("Device", "LED")}
BOX = """(symbol "NAME" (pin_names (offset 1.016)) (exclude_from_sim no) (in_bom yes) (on_board yes)
 (property "Reference" "U" (at 0 8.89 0) (effects (font (size 1.27 1.27)))) (property "Value" "NAME" (at 0 -8.89 0) (effects (font (size 1.27 1.27))))
 (symbol "NAME_0_1" (rectangle (start -7.62 7.62) (end 7.62 -7.62) (stroke (width 0.254) (type default)) (fill (type background))))
 (symbol "NAME_1_1" PINS))"""
BOXES = {"SN74LVC1G3157": (("4", "A", "passive", -10.16, 2.54, 0), ("6", "S", "input", -10.16, -2.54, 0), ("1", "B2", "passive", 10.16, 2.54, 180),
                           ("3", "B1", "passive", 10.16, -2.54, 180), ("5", "VCC", "power_in", 0, 10.16, 270), ("2", "GND", "power_in", 0, -10.16, 90)),
         "LMR14030S": (("2", "VIN", "power_in", -10.16, 5.08, 0), ("3", "EN", "input", -10.16, 0, 0), ("4", "RT", "passive", -10.16, -5.08, 0), ("1", "BOOT", "passive", 10.16, 5.08, 180), ("8", "SW", "power_out", 10.16, 2.54, 180),
                       ("5", "FB", "input", 10.16, -2.54, 180), ("6", "SS", "passive", 10.16, -5.08, 180), ("7", "GND", "power_in", -2.54, -10.16, 90), ("9", "PAD", "passive", 2.54, -10.16, 90))}
PROJECT = ["rx8"]           # name of the board being written; tx1 changes it


def uid(*k): return str(uuid.uuid5(NS, "/".join(map(str, k))))


def symbol(name):
    if name in BOXES:
        f = "(effects (font (size 1.27 1.27)))"
        return BOX.replace("NAME", name).replace("PINS", " ".join(f'(pin {t} line (at {x} {y} {a}) (length 2.54) (name "{n}" {f}) (number "{k}" {f}))' for k, n, t, x, y, a in BOXES[name]))
    lib, src = SYM[name]; s = open(f"{LIB}{lib}.kicad_sym").read(); i = s.index(f'\n\t(symbol "{src}"'); j = s.find('\n\t(symbol "', i + 5)
    t = s[i:j] if j > 0 else s[i:s.rindex(")")]
    if name == "UCC27524D": t = t.replace("(pin output line", "(pin passive line")          # the maker allows joining both outputs; KiCad's check does not know that
    return t.replace(f'(symbol "{src}', f'(symbol "{name}').strip()


def pins(text):
    """{(unit, number): (x, y)} in symbol coordinates, y up."""
    out = {}
    for m in re.finditer(r'\(symbol "[^"]*_(\d+)_\d+"(.*?)(?=\(symbol "|\Z)', text, re.S):
        for p in re.findall(r'\(pin \S+ \S+\s+\(at ([-\d.]+) ([-\d.]+) [-\d.]+\).*?\(number "([^"]*)"', m.group(2), re.S): out[int(m.group(1)), p[2]] = (float(p[0]), float(p[1]))
    return out


class Sheet:
    def __init__(self, name, title, paper="A3"):
        self.name, self.title, self.paper, self.items, self.used, self.seen = name, title, paper, [], {}, {}; self.n = 0

    def key(self): self.n += 1; return uid(self.name, self.n)

    def add(self, sym, refs, value, at, rot=0, fp="", unit=1, lcsc="", bom=True):
        """refs: {sheet path: reference}. Returns pin(number) -> sheet position."""
        t = self.used.setdefault(sym, symbol(sym)); p = self.seen.setdefault(sym, pins(t)); x, y = at; f = "(effects (font (size 1.27 1.27)))"; h = "(effects (font (size 1.27 1.27)) (hide yes))"
        inst = "".join(f'(path "{k}" (reference "{r}") (unit {unit}))' for k, r in refs.items()); r0 = next(iter(refs.values())); side = {0: (3.8, -1.3, 1.3), 90: (0, -3.2, 3.2)}.get(rot % 180, (0, -3, 3))
        if sym in ("PCM1865", "J16", "OPA1679", *BOXES, "AP2112K-3.3"): side = (0, -12.0, -9.5) if sym in BOXES else (0, -35.5, -33) if sym == "PCM1865" else (0, -13, 13) if sym == "J16" else (3, -7.5, 7.5)
        num = "".join(f'(pin "{k}" (uuid "{self.key()}"))' for (u, k) in p if u in (0, unit))
        self.items.append(f'(symbol (lib_id "{PROJECT[0]}:{sym}") (at {x} {y} {rot}) (unit {unit}) (exclude_from_sim no) (in_bom {"yes" if bom else "no"}) (on_board {"no" if sym == "FLAG" else "yes"}) (dnp no) (uuid "{self.key()}")'
                          f'(property "Reference" "{r0}" (at {x + side[0]} {y + side[1]} {rot % 180}) {h if sym == "FLAG" else f}) (property "Value" "{value}" (at {x + side[0]} {y + side[2]} {rot % 180}) {h if sym == "FLAG" else f})'
                          f'(property "Footprint" "{fp}" (at {x} {y} 0) {h}) (property "LCSC" "{lcsc}" (at {x} {y} 0) {h}) {num} (instances (project "{PROJECT[0]}" {inst})))')

        def pin(k):
            a, b = next(v for (u, n), v in p.items() if n == str(k) and u in (0, unit)); c, s = {0: (1, 0), 90: (0, 1), 180: (-1, 0), 270: (0, -1)}[rot]
            return round(x + a * c - b * s, 2), round(y - (a * s + b * c), 2)
        return pin

    def wire(self, *pts):
        for a, b in zip(pts, pts[1:]):
            if a != b: self.items.append(f'(wire (pts (xy {a[0]} {a[1]}) (xy {b[0]} {b[1]})) (stroke (width 0) (type default)) (uuid "{self.key()}"))')

    def dot(self, *pts):
        for p in pts: self.items.append(f'(junction (at {p[0]} {p[1]}) (diameter 0) (color 0 0 0 0) (uuid "{self.key()}"))')

    def label(self, net, at, rot=0, kind="global_label", shape="passive"):
        j = "left" if rot in (0, 90) else "right"; sh = "" if kind == "label" else f"(shape {shape})"
        self.items.append(f'({kind} "{net}" {sh} (at {at[0]} {at[1]} {rot}) (effects (font (size 1.27 1.27)) (justify {j})) (uuid "{self.key()}"))')

    def nc(self, *pts):
        for p in pts: self.items.append(f'(no_connect (at {p[0]} {p[1]}) (uuid "{self.key()}"))')

    def text(self, s, at, size=2): self.items.append(f'(text "{s}" (exclude_from_sim no) (at {at[0]} {at[1]} 0) (effects (font (size {size} {size})) (justify left)) (uuid "{self.key()}"))')

    def sheet(self, name, file, at, size, ports, page):
        x, y = at; f = "(effects (font (size 1.27 1.27)) (justify left))"; u = uid("sheet", name); pos = {}; ps = ""
        for i, (p, left) in enumerate(ports):
            if p is None: continue
            a = (x if left else x + size[0], y + 3.81 + 2.54 * (i // 2)); pos[p] = a; ps += f'(pin "{p}" passive (at {a[0]} {a[1]} {180 if left else 0}) (uuid "{self.key()}") (effects (font (size 1.27 1.27)) (justify {"left" if left else "right"})))'
        self.items.append(f'(sheet (at {x} {y}) (size {size[0]} {size[1]}) (exclude_from_sim no) (in_bom yes) (on_board yes) (dnp no) (stroke (width 0.15) (type solid)) (fill (color 0 0 0 0)) (uuid "{u}")'
                          f'(property "Sheetname" "{name}" (at {x} {y - .7} 0) {f}) (property "Sheetfile" "{file}" (at {x} {y + size[1] + 1.5} 0) {f}) {ps} (instances (project "{PROJECT[0]}" (path "/{uid("root")}" (page "{page}")))))')
        return pos

    def write(self, path, root=False):
        lib = "\n".join(re.sub(r'\(symbol "', f'(symbol "{PROJECT[0]}:', t, count=1) for t in self.used.values()); u = uid("root") if root else uid("file", self.name)
        page = '(sheet_instances (path "/" (page "1")))' if root else ""
        path.write_text(f'(kicad_sch (version 20250114) (generator "eeschema") (generator_version "9.0") (uuid "{u}") (paper "{self.paper}") (title_block (title "{self.title}") (date "2027-01-02") (rev "A") (comment 1 "Simulated only, not built"))\n(lib_symbols {lib})\n' + "\n".join(self.items) + f"\n{page} (embedded_fonts no))\n")


def library(path, sheets):
    allsym = {k: v for s in sheets for k, v in s.used.items()}; path.write_text('(kicad_symbol_lib (version 20241209) (generator "rx8") (generator_version "9.0")\n' + "\n".join(allsym.values()) + "\n)\n")
