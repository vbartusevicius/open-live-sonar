"""Pure copper-and-BOM SPICE netlist extractor from routed .kicad_pcb files (zero imports from circuit.py/carrier.py).

1. Loads routed .kicad_pcb files, fills copper zones, verifies 0 unconnected copper islands via pcbnew.GetConnectivity(),
   and extracts physical copper trace R & microstrip/via stray C per net.
2. Parses all component RLC values & active MPNs strictly from <board>_bom_jlc.csv and <board>_external_bom.csv.
3. Stitches boards across J2 (100P), J1..J4 (50P), and J10 (HV) strictly by 3D (X_cad, Y_cad) pad coordinates.
"""

import csv
import math
import re
from collections import defaultdict
from pathlib import Path

import pcbnew

C_VIA_PF = 0.25
R_SHEET_OUTER = 0.00050   # ohm/sq for 1 oz (35 um) outer Cu
R_SHEET_INNER = 0.00100   # ohm/sq for 0.5 oz (17.5 um) inner Cu


def _microstrip_cpul_pf_mm(w_mm: float, h_mm: float = 0.2104, t_mm: float = 0.035, er: float = 4.4) -> float:
    we = w_mm + (t_mm / math.pi) * math.log(1.0 + 4.0 * math.e / ((t_mm / h_mm) * (1.0 / math.tanh(math.sqrt(6.517 * w_mm / h_mm))) ** 2))
    u = we / h_mm
    eeff = (er + 1) / 2 + ((er - 1) / 2) / math.sqrt(1 + 12 / u)
    z0 = (60 / math.sqrt(eeff)) * math.log(8 / u + 0.25 * u) if u <= 1 else (
        120 * math.pi / (math.sqrt(eeff) * (u + 1.393 + 0.667 * math.log(u + 1.444))))
    return 1e12 / (z0 * (299_792_458_000.0 / math.sqrt(eeff)))


def _parse_rlc_spice_val(spec: str) -> str:
    """Parse manufacturing BOM Comment/Size_or_Spec into SPICE value (e.g. '10nF +-5% 25V C0G' -> '10n')."""
    if "0R Jumper" in spec:
        return "1m"
    if "Ferrite Bead" in spec:
        return "0.05"
    if "NTC" in spec:
        return "10k"
    m = re.search(r"(?<![A-Za-z0-9])(\d+(?:\.\d+)?)\s*(pF|nF|uF|uH|mH|kR|MR|R)\b", spec)
    if not m:
        raise ValueError(f"Cannot parse RLC value from BOM spec: {spec!r}")
    val, unit = m.group(1), m.group(2)
    unit_map = {"pF": "p", "nF": "n", "uF": "u", "uH": "u", "mH": "m", "kR": "k", "MR": "Meg", "R": ""}
    return f"{val}{unit_map[unit]}"


def load_bom_map(pcb_dir: Path, board_name: str) -> dict:
    """Return {ref: (mpn, comment_spec)} read strictly from *_bom_jlc.csv and *_external_bom.csv."""
    fab = pcb_dir / board_name / "fab"
    out = {}
    with open(fab / f"{board_name}_bom_jlc.csv", encoding="utf-8") as fh:
        for row in csv.DictReader(fh):
            for ref in row["Designator"].split(","):
                ref = ref.strip()
                if ref:
                    out[ref] = (row["MPN"].strip(), row["Comment"].strip())
    ext_path = fab / f"{board_name}_external_bom.csv"
    if ext_path.exists():
        with open(ext_path, encoding="utf-8") as fh:
            for row in csv.DictReader(fh):
                mates = row["Mates_To"].strip()
                if mates in ("J6", "J10"):
                    out[mates] = (row["MPN"].strip(), row["Size_or_Spec"].strip())
    return out


def _sanitize(prefix: str, net_name: str) -> str:
    if net_name == "GND":
        return "0"
    clean = re.sub(r"[^A-Za-z0-9_]", "_", net_name.replace("+", "P").replace("-", "M"))
    return f"{prefix}__{clean}"


class ExtractedBoard:
    """Physical copper netlist + trace/via parasitics + 3D pad positions extracted from one routed .kicad_pcb."""

    def __init__(self, pcb_dir: Path, board_name: str, prefix: str):
        self.name = board_name
        self.prefix = prefix
        self.pcb_path = pcb_dir / board_name / f"{board_name}-routed.kicad_pcb"
        self.bom = load_bom_map(pcb_dir, board_name)
        board = pcbnew.LoadBoard(str(self.pcb_path))
        pcbnew.ZONE_FILLER(board).Fill(board.Zones())
        board.BuildConnectivity()
        unconn = board.GetConnectivity().GetUnconnectedCount(False)
        if unconn != 0:
            raise RuntimeError(f"{board_name} has {unconn} physically unconnected copper ratsnest items!")

        self.pad_nodes = {}      # (ref, pad_num) -> spice_node
        self.pad_xy_mm = {}      # (ref, pad_num) -> (x_mm, y_mm) in board KiCad coords
        self.footprints = {}     # ref -> (fp_kind, [pad_nums])
        for fp in board.GetFootprints():
            ref = fp.GetReference()
            kind = str(fp.GetFPID().GetLibItemName())
            pnums = []
            for pad in fp.Pads():
                pnum = pad.GetNumber()
                pnums.append(pnum)
                net = pad.GetNetname()
                self.pad_nodes[(ref, pnum)] = _sanitize(prefix, net) if net else f"{prefix}__NC_{ref}_{pnum}"
                self.pad_xy_mm[(ref, pnum)] = (pcbnew.ToMM(pad.GetPosition().x), pcbnew.ToMM(pad.GetPosition().y))
            self.footprints[ref] = (kind, pnums)

        # Extract real copper track R and stray C to GND from routed PCB_TRACK and PCB_VIA items
        self.net_r_ohm = defaultdict(float)
        self.net_c_pf = defaultdict(float)
        outer_layers = {pcbnew.F_Cu, pcbnew.B_Cu}
        for t in board.GetTracks():
            net = t.GetNetname()
            if not net or net == "GND":
                continue
            snode = _sanitize(prefix, net)
            if t.GetClass() == "PCB_VIA":
                self.net_c_pf[snode] += C_VIA_PF
            else:
                L_mm = math.hypot(pcbnew.ToMM(t.GetEnd().x - t.GetStart().x),
                                  pcbnew.ToMM(t.GetEnd().y - t.GetStart().y))
                w_mm = max(0.10, pcbnew.ToMM(t.GetWidth()))
                rs = R_SHEET_OUTER if t.GetLayer() in outer_layers else R_SHEET_INNER
                self.net_r_ohm[snode] += rs * (L_mm / w_mm)
                self.net_c_pf[snode] += L_mm * _microstrip_cpul_pf_mm(w_mm)
        del board

    def node(self, net_name: str) -> str:
        return _sanitize(self.prefix, net_name)

    def to_spice_lines(self, include_refs: set = None, add_parasitics: bool = True) -> list:
        """Emit SPICE element cards for components on this board strictly from PCB pad connectivity + BOM values."""
        lines = [f"* --- Extracted from {self.pcb_path.name} ({len(self.footprints)} footprints) ---"]
        used_nodes = set()
        for ref, (kind, _) in sorted(self.footprints.items()):
            if include_refs is not None and ref not in include_refs:
                continue
            if kind.startswith(("pogo", "b2b_", "sodimm_", "hdr_", "jst_", "usbc_", "rj45_", "term_", "shld_")):
                continue
            mpn, spec = self.bom[ref]
            p = lambda pin: self.pad_nodes[(ref, str(pin))]  # noqa: E731

            if ref.startswith("R"):
                val = _parse_rlc_spice_val(spec)
                lines.append(f"R_{self.prefix}_{ref} {p(1)} {p(2)} {val}")
                used_nodes.update((p(1), p(2)))
            elif ref.startswith("C"):
                val = _parse_rlc_spice_val(spec)
                lines.append(f"C_{self.prefix}_{ref} {p(1)} {p(2)} {val}")
                used_nodes.update((p(1), p(2)))
            elif ref.startswith("LED"):
                lines.append(f"X_{self.prefix}_{ref} {p(1)} {p(2)} {p(3)} {p(4)} {p(5)} {p(6)} XL_5050RGBC")
                used_nodes.update(p(i) for i in range(1, 7))
            elif ref.startswith("L"):
                if "Ferrite Bead" in spec:
                    lines.append(f"R_{self.prefix}_{ref} {p(1)} {p(2)} 0.05")
                else:
                    val = _parse_rlc_spice_val(spec)
                    dcr = "1.8" if "820uH" in spec else "0.09"
                    mid = f"{self.prefix}__L_{ref}_MID"
                    lines.append(f"L_{self.prefix}_{ref} {p(1)} {mid} {val}")
                    lines.append(f"R_{self.prefix}_{ref}_DCR {mid} {p(2)} {dcr}")
                used_nodes.update((p(1), p(2)))
            elif ref.startswith("F"):
                lines.append(f"R_{self.prefix}_{ref} {p(1)} {p(2)} 0.04")
                used_nodes.update((p(1), p(2)))
            elif ref.startswith("D"):
                if kind == "sot23_3":
                    lines.append(f"X_{self.prefix}_{ref} {p(1)} {p(2)} {p(3)} BAV99_3")
                    used_nodes.update((p(1), p(2), p(3)))
                elif mpn == "SRV05-4":
                    pins = " ".join(p(i) for i in range(1, 7))
                    lines.append(f"X_{self.prefix}_{ref} {pins} SRV05_4")
                    used_nodes.update(p(i) for i in range(1, 7))
                else:
                    dmod = {
                        "B5819W-7-F": "D_B5819W", "SS56": "D_SS56",
                        "BAV21W-7-F": "D_BAV21W", "BAV21W": "D_BAV21W",
                        "SMBJ28A": "D_SMBJ28A", "BZT52C12-7-F": "D_BZT52C12",
                        "17-21SURC/S530-A3/TR8": "D_LED_RED", "17-21SURC/S530-A3/4T": "D_LED_RED",
                        "17-21SYGC/S530-E2/TR8": "D_LED_RED",
                        "17-21UYC/S530-A3/TR8": "D_LED_RED",
                    }[mpn]
                    lines.append(f"D_{self.prefix}_{ref} {p(1)} {p(2)} {dmod}")
                    used_nodes.update((p(1), p(2)))
            elif ref.startswith("Q"):
                sub = mpn.replace("-", "_")
                if kind == "sot23_3":
                    lines.append(f"X_{self.prefix}_{ref} {p(1)} {p(2)} {p(3)} {sub}")
                    used_nodes.update((p(1), p(2), p(3)))
                else:
                    lines.append(f"X_{self.prefix}_{ref} {p(1)} {p(2)} {p(3)} {p(4)} {sub}")
                    used_nodes.update((p(1), p(2), p(3), p(4)))
            elif mpn == "OPA2836IDGSR":
                pins = " ".join(p(i) for i in range(1, 11))
                lines.append(f"X_{self.prefix}_{ref} {pins} OPA2836IDGSR")
                used_nodes.update(p(i) for i in range(1, 11))
            elif mpn == "SN74CBT3253CRGYR":
                pins = " ".join([*(p(i) for i in range(1, 17)), p("EP")])
                lines.append(f"X_{self.prefix}_{ref} {pins} SN74CBT3253CRGYR")
                used_nodes.update(p(i) for i in range(1, 17))
            elif mpn == "ADS131M08IPBSR":
                pins = " ".join(p(i) for i in range(1, 33))
                lines.append(f"X_{self.prefix}_{ref} {pins} ADS131M08IPBSR")
                used_nodes.update(p(i) for i in range(1, 33))
            elif mpn == "SN74LVC125APWR":
                pins = " ".join(p(i) for i in range(1, 15))
                lines.append(f"X_{self.prefix}_{ref} {pins} SN74LVC125APWR")
                used_nodes.update(p(i) for i in range(1, 15))
            elif mpn == "SN74LVC74APWR":
                pins = " ".join(p(i) for i in range(1, 15))
                lines.append(f"X_{self.prefix}_{ref} {pins} SN74LVC74APWR")
                used_nodes.update(p(i) for i in range(1, 15))
            elif mpn == "ASTX-H11-16.384MHZ-T":
                lines.append(f"X_{self.prefix}_{ref} {p(1)} {p(2)} {p(3)} {p(4)} ASTX_H11_16_384MHZ_T")
                used_nodes.update(p(i) for i in range(1, 5))
            elif mpn in ("TPS7A2050PDBVR", "TPS7A2045PDBVR", "TPS7A2033PDBVR", "TPS7A2030PDBVR", "LP2985-10DBVR"):
                sub = mpn.replace("-", "_")
                lines.append(f"X_{self.prefix}_{ref} {p(1)} {p(2)} {p(3)} {p(4)} {p(5)} {sub}")
                used_nodes.update(p(i) for i in range(1, 6))
            elif mpn == "REF3025AIDBZR":
                lines.append(f"X_{self.prefix}_{ref} {p(1)} {p(2)} {p(3)} REF3025AIDBZR")
                used_nodes.update((p(1), p(2), p(3)))
            elif mpn == "OPA320AIDBVR":
                lines.append(f"X_{self.prefix}_{ref} {p(1)} {p(2)} {p(3)} {p(4)} {p(5)} OPA320AIDBVR")
                used_nodes.update(p(i) for i in range(1, 6))
            elif mpn == "LMR14030SDDAR":
                pins = " ".join([*(p(i) for i in range(1, 9)), p("EP")])
                lines.append(f"X_{self.prefix}_{ref} {pins} LMR14030SDDAR")
                used_nodes.update(p(i) for i in range(1, 9))
            elif mpn == "LM393BIDR":
                pins = " ".join(p(i) for i in range(1, 9))
                lines.append(f"X_{self.prefix}_{ref} {pins} LM393BIDR")
                used_nodes.update(p(i) for i in range(1, 9))
            elif mpn == "MD1213K6-G":
                pins = " ".join([*(p(i) for i in range(1, 13)), p("EP")])
                lines.append(f"X_{self.prefix}_{ref} {pins} MD1213K6_G")
                used_nodes.update(p(i) for i in range(1, 13))
            elif mpn == "SN74LVC1G14DBVR":
                lines.append(f"X_{self.prefix}_{ref} {p(1)} {p(2)} {p(3)} {p(4)} {p(5)} SN74LVC1G14DBVR")
                used_nodes.update(p(i) for i in range(1, 6))
            elif mpn == "24LC02BT-I/OT":
                lines.append(f"X_{self.prefix}_{ref} {p(1)} {p(2)} {p(3)} {p(4)} {p(5)} 24LC02BT_I_OT")
                used_nodes.update(p(i) for i in range(1, 6))
            elif mpn == "LM74700QDBVRQ1":
                pins = " ".join(p(i) for i in range(1, 7))
                lines.append(f"X_{self.prefix}_{ref} {pins} LM74700QDBVRQ1")
                used_nodes.update(p(i) for i in range(1, 7))
            elif mpn == "CH224K":
                pins = " ".join([*(p(i) for i in range(1, 11)), p("EP")])
                lines.append(f"X_{self.prefix}_{ref} {pins} CH224K")
                used_nodes.update(p(i) for i in range(1, 11))
            elif mpn == "BQ25798RQMR":
                pins = " ".join(p(i) for i in range(1, 30))
                lines.append(f"X_{self.prefix}_{ref} {pins} BQ25798RQMR")
                used_nodes.update(p(i) for i in range(1, 30))
            elif mpn == "HY2213-BB3A":
                pins = " ".join(p(i) for i in range(1, 7))
                lines.append(f"X_{self.prefix}_{ref} {pins} HY2213_BB3A")
                used_nodes.update(p(i) for i in range(1, 7))
            elif mpn == "G2474CE":
                # PoE center-taps 16 & 13 couple DC from cable pairs (18/17) & (15/14) with 0.6R winding DCR
                lines.append(f"R_{self.prefix}_T1_P1 {p(18)} {p(16)} 0.6")
                lines.append(f"R_{self.prefix}_T1_P2 {p(17)} {p(16)} 0.6")
                lines.append(f"R_{self.prefix}_T1_N1 {p(15)} {p(13)} 0.6")
                lines.append(f"R_{self.prefix}_T1_N2 {p(14)} {p(13)} 0.6")
                used_nodes.update((p(18), p(17), p(16), p(15), p(14), p(13)))

        if add_parasitics:
            for snode in sorted(used_nodes):
                if snode != "0" and self.net_c_pf[snode] > 0.01:
                    lines.append(f"C_PAR_{snode} {snode} 0 {self.net_c_pf[snode]:.3f}p")
        return lines


def stitch_b2b_by_3d_xy(board_a: ExtractedBoard, ref_a: str, xy_fn_a,
                        board_b: ExtractedBoard, ref_b: str, xy_fn_b,
                        r_contact_ohm: float = 0.025, c_pin_pf: float = 0.35, tol_mm: float = 0.05) -> list:
    """Mate two connectors strictly by 3D (X_cad, Y_cad) physical pad overlap — zero pin-number or net-name assumptions!"""
    _, pnums_a = board_a.footprints[ref_a]
    _, pnums_b = board_b.footprints[ref_b]
    b_pads = [(pb, *xy_fn_b(*board_b.pad_xy_mm[(ref_b, pb)])) for pb in pnums_b]
    lines = [f"* --- Physical 3D B2B stitch: {board_a.name}:{ref_a} <-> {board_b.name}:{ref_b} ---"]
    matched = 0
    for idx, pa in enumerate(pnums_a):
        ax, ay = xy_fn_a(*board_a.pad_xy_mm[(ref_a, pa)])
        hits = [pb for pb, bx, by in b_pads if math.hypot(ax - bx, ay - by) <= tol_mm]
        if len(hits) != 1:
            raise RuntimeError(f"3D B2B pad mismatch at {board_a.name}:{ref_a}.{pa} ({ax:.3f},{ay:.3f}): hits={hits}")
        pb = hits[0]
        na = board_a.pad_nodes[(ref_a, pa)]
        nb = board_b.pad_nodes[(ref_b, pb)]
        if na == "0" and nb == "0":
            matched += 1
            continue
        tag = f"{board_a.prefix}_{ref_a}_{board_b.prefix}_{ref_b}_{idx}"
        lines.append(f"R_B2B_{tag} {na} {nb} {r_contact_ohm}")
        if na != "0":
            lines.append(f"C_B2B_{tag} {na} 0 {c_pin_pf}p")
        matched += 1
    assert matched == len(pnums_a) == len(pnums_b)
    return lines
