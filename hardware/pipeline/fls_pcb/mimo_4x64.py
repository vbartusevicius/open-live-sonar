"""Clean-sheet 4x64 Corner-Symmetric FDM-MIMO 4-layer zero-BGA PCBs (ADR-0039).

Three modular 4-layer JLCPCB boards matching mechanical/fls_mech/mimo_4x64.py:
  1. mimo-rx-32   (47.5 x 68.0 mm, qty 2): 16x OPA2810 + 16x TS5A23159 (+20/+40 dB TGC) + 32x ADS7046IRUGR
  2. mimo-tx-4ch  (102.0 x 56.0 mm, qty 1): 4x(+1 reserved y=0) MD1213 + TC6320 +-100 V pulsers, >=1.0 mm HV clr
  3. mimo-carrier (104.0 x 88.0 mm, qty 1): Colorlight i9 ECP5 + 2x 50P B2B (64 CMOS SDO) + 48 MHz TCXO + GbE PoE
"""

from __future__ import annotations

import os

from ortools.sat.python import cp_model

from .circuit import Circuit
from .footprints import PARTS
from .layout import Rect
from .mimo_catalog import MIMO_LIB, resolve_mimo_part  # noqa: F401
from .orient_passives import is_symmetric_2pin
from .pinouts import pinmap

# Mechanically locked to mechanical/fls_mech/mimo_4x64.py Ø5.0 mm CNC Al posts at X=±46.5 mm (Ø5.6 mm PCB holes -> X=±49.3 mm);
# trimming TX_W/CAR_W to <=100 mm would leave only 0.7 mm FR-4 edge web outside the Ø5.6 mm pass-through holes.
RX_W, RX_H = 57.6, 96.0   # 6-layer + locked-cell grid: 4 cols x 4 rows, 12.6 x 15.9 mm cell pitch
TX_W, TX_H = 102.0, 72.0
CAR_W, CAR_H = 104.0, 88.0

# Voltage-difference HV domains (TC6320 integrated VZGS 13.2-25 V keeps a gate within ~25 V of
# its own rail): G_Px rides on HV_POS, G_Nx on HV_NEG -> intra-domain pairs only need 0.2 mm.
MIMO_HVP_NETS = ("HV_POS", "G_P0", "G_P1", "G_P2", "G_P3", "G_P4")
MIMO_HVN_NETS = ("HV_NEG", "G_N0", "G_N1", "G_N2", "G_N3", "G_N4")
# True cross-domain HV: rails, switch node, pump node and +-82 V outputs (up to ~190 V).
MIMO_HVX_NETS = ("HV_SW", "HV_PUMP",
                 "MIMO_TX0_HV", "MIMO_TX1_HV", "MIMO_TX2_HV", "MIMO_TX3_HV", "MIMO_TX4_HV")
MIMO_HV_NETS = MIMO_HVP_NETS + MIMO_HVN_NETS + MIMO_HVX_NETS


def mimo_rx_32_circuit() -> Circuit:
    """32-ch wideband RX card: PVDF B2B -> 16x OPA2810 + 16x TS5A23159 TGC -> 32x ADS7046 -> 50P B2B."""
    c = Circuit("mimo-rx-32")
    # Front PVDF-on-PCB input header (F.Cu, centered top) & rear carrier stacker (B.Cu, centered bottom)
    c.add("J_PVDF", "b2b_50", "F", "conn", fixed=(RX_W / 2.0, 8.5, 90))
    c.add("J1", "b2b_50_mate", "B", "conn", fixed=(RX_W / 2.0, RX_H - 5.0, 90))
    # Map 32 RX inputs + 18 interleaved GNDs on J_PVDF; 32 SDO + clocks + power + GNDs on J1
    for i in range(32):
        c.connect(f"PVDF{i}", ("J_PVDF", str(i + 1)))
    for p in range(33, 51):
        c.connect("GND", ("J_PVDF", str(p)))
    # J1 escape-aware map (0.5 mm dual-row B2B): the edge-side inner row (pins 1-25)
    # is only reachable through the row corridor, so it carries just 7 SDOs plus the
    # daisy-chainable shared nets; the cell-side outer row (pins 26-50) gets SDO7-31
    # head-on. Carrier J_RXL/J_RXR uses the identical pin contract.
    for i in range(7):
        c.connect(f"SDO{i}", ("J1", str(i + 1)))
    for p in range(8, 18):
        c.connect("GND", ("J1", str(p)))
    c.connect("+5V_IN", ("J1", "18"), ("J1", "19"))
    c.connect("+3V3_IN", ("J1", "20"), ("J1", "21"))
    c.connect("SCLK_IN", ("J1", "22")); c.connect("CS_N_IN", ("J1", "23"))
    c.connect("GAIN_SEL", ("J1", "24")); c.connect("CAL", ("J1", "25"))
    for i in range(7, 32):
        c.connect(f"SDO{i}", ("J1", str(i + 19)))

    # +5VA = filtered +5V_IN (OPA2810 needs >= 4.75 V: TPS7A2045 4.5 V was out-of-spec, deleted)
    c.passive("FB_5VA", "r0603", "B", "pwr", "+5V_IN", "+5VA")          # BLM18PG121SN1D ferrite bead
    c.parts["FB_5VA"].fixed = (43.6, 10.4, 0)
    c.passive("C_5VA", "c1206", "B", "pwr", "+5VA", "GND")             # 4.7 uF bulk
    c.parts["C_5VA"].fixed = (38.5, 8.6, 0)
    c.passive("C_5VB", "c0402", "B", "pwr", "+5VA", "GND")             # 100 nF HF

    # +3V3A = TPS7A2033 fed from +5V_IN (was +3V3_IN: zero headroom, no regulation)
    ld3 = pinmap("TPS7A2033PDBVR")
    c.add("U_LDO3", "sot23_5", "B", "pwr")
    c.connect("+5V_IN", ("U_LDO3", ld3["VIN"]), ("U_LDO3", ld3["EN"]))
    c.connect("GND", ("U_LDO3", ld3["GND"]))
    c.connect("+3V3A", ("U_LDO3", ld3["VOUT"]))
    c.passive("C_L3A", "c0402", "B", "pwr", "+5V_IN", "GND")
    c.passive("C_L3B", "c0402", "B", "pwr", "+3V3A", "GND")

    vcm = pinmap("OPA320AIDBVR")
    c.add("U_VCM", "sot23_5", "F", "pwr")
    c.connect("+3V3A", ("U_VCM", vcm["VPOS"])); c.connect("GND", ("U_VCM", vcm["VNEG"]))
    c.connect("VCM_DIV", ("U_VCM", vcm["INP"])); c.connect("VCM", ("U_VCM", vcm["OUT"]), ("U_VCM", vcm["INN"]))
    c.passive("R_VCM1", "r0402", "F", "pwr", "+3V3A", "VCM_DIV")
    c.passive("R_VCM2", "r0402", "F", "pwr", "VCM_DIV", "GND")
    c.passive("C_VCM", "c0402", "F", "pwr", "VCM", "GND")
    # Locked to the frozen routed copper (rx32_stored_copper.json): the stored board was
    # placed/routed with exactly these coordinates; moving any of them shorts the replay.
    for ref, xy in {"U_LDO3": (40.5, 86.625, 0), "C_L3A": (36.375, 84.875, 0),
                    "U_VCM": (4.5, 86.625, 0), "R_VCM1": (7.625, 84.875, 0),
                    "R_VCM2": (7.625, 86.625, 0), "C_VCM": (13.125, 85.125, 0)}.items():
        c.parts[ref].fixed = xy

    lvc = pinmap("SN74LVC125APWR")
    c.add("U_CLK", "tssop14", "B", "clk", fixed=(17.6, 6.5, 0))
    c.connect("+3V3A", ("U_CLK", lvc["VCC"]))
    c.connect("GND", ("U_CLK", lvc["GND"]), ("U_CLK", lvc["OE1_N"]), ("U_CLK", lvc["OE2_N"]),
              ("U_CLK", lvc["OE3_N"]), ("U_CLK", lvc["OE4_N"]))
    c.connect("SCLK_IN", ("U_CLK", lvc["A1"]), ("U_CLK", lvc["A2"]))
    c.connect("SCLK_L", ("U_CLK", lvc["Y1"])); c.connect("SCLK_R", ("U_CLK", lvc["Y2"]))
    c.connect("CS_N_IN", ("U_CLK", lvc["A3"]), ("U_CLK", lvc["A4"]))
    c.connect("CS_L", ("U_CLK", lvc["Y3"])); c.connect("CS_R", ("U_CLK", lvc["Y4"]))
    c.passive("C_CLK", "c0402", "B", "clk", "+3V3A", "GND")

    # Bench/analog access: five 0.6 mm SMD probe pads in the bottom-left margin (the PTH
    # header could not fit between cell copper and the Ø5.6 post-hole keepout; BOM-1).
    ana_a, ana_b = RX_CHMAP[15]
    ana_pads = (("TP_AN_A", f"PVDF{ana_a}"), ("TP_AN_B", f"PVDF{ana_b}"),
                ("TP_AN_C", "CAL"), ("TP_AN_V", "VCM"), ("TP_AN_G", "GND"))
    for i, (ref, net) in enumerate(ana_pads):
        c.add(ref, "tap_pad", "F", "ana", fixed=(15.0 + i * 1.8, RX_H - 9.0, 0))
        c.connect(net, (ref, "1"))
    c.passive("C_CAL", "c0402", "F", "ana", "CAL", f"PVDF{ana_a}")    # 1 pF loop-back injection
    c.passive("R_CALPD", "r0402", "F", "ana", "CAL", "GND")           # CAL pull-down (FPGA Hi-Z safe)

    for pair, (cha, chb) in enumerate(RX_CHMAP):
        _rx_slice_parts(c, pair, cha, chb, "CS_L" if pair % 4 < 2 else "CS_R",
                        "SCLK_L" if pair % 4 < 2 else "SCLK_R")
    c.passive("R_GSPD", "r0402", "B", "pwr", "GAIN_SEL", "+3V3A")     # TGC safe state = +20 dB (IN high -> NO -> Rg 1k)
    c.passive("R_CSPD", "r0402", "B", "pwr", "CS_N_IN", "+3V3_IN")    # CS_N idle high (FPGA Hi-Z safe)
    return c


def _rx_slice_parts(c: Circuit, pair: int, cha: int, chb: int, cs_net: str, sclk_net: str) -> None:
    """One dual-channel slice: PVDF -> 1k + BAV99 clamp -> OPA2810 -> TS5A23159 (+20/+40 dB TGC)
    -> anti-alias RC -> ADS7046 -> SDO (all pins via datasheet tables)."""
    opa, swm, adc_m = pinmap("OPA2810IDR"), pinmap("TS5A23159DGSR"), pinmap("ADS7046IRUGR")
    lna = f"U{100 + pair}"
    sw = f"U{200 + pair}"
    c.add(lna, "soic8", "F", f"ch{pair}")
    c.connect("+5VA", (lna, opa["VPOS"])); c.connect("GND", (lna, opa["VNEG"]))
    c.passive(f"C{100 + pair}", "c0402", "F", f"ch{pair}", "+5VA", "GND")
    c.add(sw, "vssop10", "F", f"ch{pair}")
    c.connect("+3V3A", (sw, swm["VCC"])); c.connect("GND", (sw, swm["GND"]))
    c.connect("GAIN_SEL", (sw, swm["IN1"]), (sw, swm["IN2"]))
    for sub, ch in enumerate((cha, chb)):
        inp, inn, out = ((opa["INP_A"], opa["INN_A"], opa["OUTA"]),
                         (opa["INP_B"], opa["INN_B"], opa["OUTB"]))[sub]
        com, no_p, nc_p = ((swm["COM1"], swm["NO1"], swm["NC1"]),
                           (swm["COM2"], swm["NO2"], swm["NC2"]))[sub]
        # 1M PVDF DC bias on F.Cu: PVDF/LIN copper must stay off B.Cu (layer
        # rule: F+In2 sensitive, In4+B digital; see test_rx_crosstalk).
        c.passive(f"R{100 + ch}", "r0402", "F", f"ch{pair}", f"PVDF{ch}", "VCM")  # 1M PVDF DC bias
        c.passive(f"R{600 + ch}", "r0402", "F", f"ch{pair}", f"PVDF{ch}", f"LIN{ch}")  # 1k T/R limit
        c.add(f"D{ch}", "sot23_3", "F", f"ch{pair}")                              # BAV99 rail clamp
        bav = pinmap("BAV99")
        c.connect("GND", (f"D{ch}", bav["A1"]))
        c.connect(f"LIN{ch}", (f"D{ch}", bav["TAP"]))
        c.connect("+3V3A", (f"D{ch}", bav["K2"]))
        c.connect(f"LIN{ch}", (lna, inp))
        c.connect(f"FB{ch}", (lna, inn), (sw, com))
        c.connect(f"AO{ch}", (lna, out))
        c.passive(f"R{200 + ch}", "r0402", "F", f"ch{pair}", f"AO{ch}", f"FB{ch}")  # Rf 10k
        c.connect(f"RG20_{ch}", (sw, no_p))
        c.passive(f"R{300 + ch}", "r0402", "F", f"ch{pair}", f"RG20_{ch}", "VCM")   # Rg 1k -> +20.8 dB
        c.connect(f"RG40_{ch}", (sw, nc_p))
        c.passive(f"R{400 + ch}", "r0402", "F", f"ch{pair}", f"RG40_{ch}", "VCM")   # Rg 100R -> +40.1 dB
        # Anti-alias RC + ADS7046IRUGR on B.Cu directly under LNA
        c.passive(f"R{500 + ch}", "r0402", "B", f"adc{pair}", f"AO{ch}", f"AIN{ch}")
        c.passive(f"C{200 + ch}", "c0402", "B", f"adc{pair}", f"AIN{ch}", "GND")
        adc = f"U{300 + ch}"
        c.add(adc, "x2qfn8_15x15", "B", f"adc{pair}")
        c.connect("+3V3A", (adc, adc_m["AVDD"]), (adc, adc_m["DVDD"]))
        c.connect("GND", (adc, adc_m["GND"]), (adc, adc_m["AINM"]))
        c.connect(f"AIN{ch}", (adc, adc_m["AINP"]))
        c.connect(cs_net, (adc, adc_m["CS_N"]))
        c.connect(f"SDO{ch}", (adc, adc_m["SDO"]))
        c.connect(sclk_net, (adc, adc_m["SCLK"]))
        c.passive(f"C{300 + ch}", "c0402", "B", f"adc{pair}", "+3V3A", "GND")  # per-ADC AVDD/DVDD decap


# --- Tiled slice cell: placed once (SLICE_PLACE), routed once on the template board ---
# --- (build_rx_slice.py), then footprints + intra-slice copper replayed 16x by     ---
# --- translation (route.py replay). Cell is J_PVDF-end inputs -> J1-end SDO/bus.   ---
SLICE_W, SLICE_H = 12.4, 15.3
# PY leaves a 3.0 mm routing channel below each cell row for the In3 shared buses
SLICE_PX, SLICE_PY = 13.6, 18.3
SLICE_X0, SLICE_Y0 = 2.4, 11.0
# Cell-local placements checked against the real (margin-inflated) courtyards:
# r0402/c0402 2.36x1.0, sot23_3 3.26x3.76, soic8 8.0x5.5, vssop10 7.15x3.7, x2qfn8 3.0x3.0.
SLICE_PLACE = {  # (x, y, rot) in cell coords
    "D_a": (1.9, 2.2, 90), "D_b": (10.5, 2.2, 270),
    "R6_a": (5.0, 2.2, 0), "R6_b": (7.4, 2.2, 0),
    "R1_a": (4.8, 4.75, 0), "R1_b": (7.6, 4.75, 0),
    "LNA": (6.2, 6.9, 0), "C5VA": (11.45, 4.6, 0),
    "RF_a": (1.4, 6.4, 90), "RF_b": (11.0, 6.6, 90),
    "SW": (6.2, 11.8, 0),
    "R20_a": (1.4, 10.9, 0), "R20_b": (1.4, 12.5, 0),
    "R40_a": (10.98, 10.9, 0), "R40_b": (10.98, 12.5, 0),
    "ADC_a": (3.5, 7.1, 0), "ADC_b": (8.9, 7.1, 0),
    "RAA_a": (3.3, 3.3, 0), "CAA_a": (5.9, 3.3, 0),
    "RAA_b": (9.0, 3.3, 0), "CAA_b": (11.4, 3.3, 0),
    "CD_a": (2.0, 9.6, 0), "CD_b": (10.4, 9.6, 0),
}


def _slice_ref_map(pair: int, cha: int, chb: int) -> dict:
    return {
        "D_a": f"D{cha}", "D_b": f"D{chb}",
        "R6_a": f"R{600 + cha}", "R6_b": f"R{600 + chb}",
        "R1_a": f"R{100 + cha}", "R1_b": f"R{100 + chb}",
        "LNA": f"U{100 + pair}", "C5VA": f"C{100 + pair}",
        "RF_a": f"R{200 + cha}", "RF_b": f"R{200 + chb}",
        "SW": f"U{200 + pair}",
        "R20_a": f"R{300 + cha}", "R20_b": f"R{300 + chb}",
        "R40_a": f"R{400 + cha}", "R40_b": f"R{400 + chb}",
        "ADC_a": f"U{300 + cha}", "ADC_b": f"U{300 + chb}",
        "RAA_a": f"R{500 + cha}", "CAA_a": f"C{200 + cha}",
        "RAA_b": f"R{500 + chb}", "CAA_b": f"C{200 + chb}",
        "CD_a": f"C{300 + cha}", "CD_b": f"C{300 + chb}",
    }


# Tap pads = template-only edge terminals: feed (top, J_PVDF side) and bus/SDO (bottom, J1 side).
SLICE_TAPS = (  # (ref, template net, x, y) in cell coords; tap court 1.56 -> >=1.6 spacing
    ("T_PVA", "PVDF0", 4.6, 0.7), ("T_PVB", "PVDF1", 7.8, 0.7), ("T_VCMT", "VCM", 6.2, 0.7),
    ("T_5VA", "+5VA", 1.6, 14.0), ("T_SDOA", "SDO0", 3.0, 14.0), ("T_CS", "CS_L", 4.4, 14.0),
    ("T_SCK", "SCLK_L", 5.8, 14.0), ("T_VCM", "VCM", 7.2, 14.0), ("T_GS", "GAIN_SEL", 8.6, 14.0),
    ("T_SDOB", "SDO1", 10.0, 14.0), ("T_3V3", "+3V3A", 11.4, 14.0),
)


def mimo_rx_slice_circuit() -> Circuit:
    """One dual-channel slice + edge tap pads — routed once, copper replayed 16x."""
    c = Circuit("mimo-rx-slice")
    _rx_slice_parts(c, 0, 0, 1, "CS_L", "SCLK_L")
    for ref, net, x, y in SLICE_TAPS:
        c.add(ref, "tap_pad", "F", "tap", fixed=(x, y, 0))
        c.connect(net, (ref, "1"))
    return c


def _rx_pvdf_pin_x(pin: int) -> float:
    """J_PVDF pad x (abs) for pins 1-50 (rot 90): row A pins 1-25 -> x desc, row B 26-50 -> x asc."""
    if pin <= 25:
        return RX_W / 2 + 6.0 - (pin - 1) * 0.5
    return RX_W / 2 - 6.0 + (pin - 26) * 0.5


def _rx_chmap() -> list:
    """Channel -> slice slot assignment making PVDF feed order planar: J_PVDF pins sorted by x
    descending paired with slice input taps sorted x descending, top row first."""
    pins = sorted(range(1, 33), key=lambda p: -_rx_pvdf_pin_x(p))
    taps = sorted(((j, r, sub) for r in range(4) for j in range(4) for sub in range(2)),
                  key=lambda t: (-(SLICE_X0 + t[0] * SLICE_PX + (4.6 if t[2] == 0 else 7.8)), t[1]))
    chmap = [[None, None] for _ in range(16)]
    for pin, (j, r, sub) in zip(pins, taps):
        chmap[r * 4 + j][sub] = pin - 1
    return [tuple(x) for x in chmap]


RX_CHMAP = _rx_chmap()


def place_mimo_rx_slice() -> tuple:
    """Slice template board contents: cell parts + tap pads, all fixed (routed once by fastroute)."""
    c = mimo_rx_slice_circuit()
    ox, oy = 1.0, 1.0                                            # cell origin inside the template board
    placed = {}
    for key, (x, y, rot) in SLICE_PLACE.items():
        ref = _slice_ref_map(0, 0, 1)[key]
        placed[ref] = (x + ox, y + oy, rot, c.parts[ref].side)
    for ref, _, x, y in SLICE_TAPS:
        placed[ref] = (x + ox, y + oy, 0, "F")
    return c, placed, []


def mimo_tx_4ch_circuit() -> Circuit:
    """4x (+1 reserved y=0 Vernier) +-85 V LFM CHIRP TX pulser board, >= 1.0 mm HV creepage.

    HV generator (all hardware, no FPGA needed for safety):
      +12V -> UC3843B boost (ext 600V BSP125 NMOS + US1J) -> HV_POS ~+85 V regulated (FB 330k/10k, adj ~30..90 V)
      SW node -> inverting diode-cap pump (C_PUMP + 2x US1J) -> HV_NEG ~-82 V cross-regulated
      Cycle-by-cycle ISENSE 1 V trip (R_IS=0.5R -> ~2 A limit), 100k bleed < 5 s to < 50 V total.
      COMP is held LOW (switching OFF) unless TX_EN=1 AND no OVP fault:
        LM393 OC outputs + N-FET chain (TX_EN low -> HV_COMP=0).
      J_HVD jumper shorts HV_COMP to GND = physical HV kill for bench.
    """
    c = Circuit("mimo-tx-4ch")
    c.add("J_CTRL", "hdr_2x4", "F", "ctrl", fixed=(10.0, TX_H / 2.0, 0))
    c.connect("+12V", ("J_CTRL", "1")); c.connect("GND", ("J_CTRL", "2"))
    c.connect("TX_EN", ("J_CTRL", "3")); c.connect("HV_COMP", ("J_CTRL", "4"))   # OVP monitor (low = fault/disabled)
    c.connect("TX_NCO0", ("J_CTRL", "5")); c.connect("TX_NCO1", ("J_CTRL", "6"))
    c.connect("TX_NCO2", ("J_CTRL", "7")); c.connect("TX_NCO3", ("J_CTRL", "8"))
    c.add("J_CTRL2", "hdr_2x4", "F", "ctrl", fixed=(10.0, TX_H / 2.0 + 13.0, 0))
    c.connect("TX_NCO4", ("J_CTRL2", "1")); c.connect("+3V3", ("J_CTRL2", "2"))
    c.connect("+10V_DRV", ("J_CTRL2", "3"))
    # HV-present flags back to the carrier (open-drain, pulled up to +3V3_SYS on carrier side):
    # pins 4/5 = HV_MON_P / HV_MON_N; 6-8 stay GND (>=3 GND pins per contract).
    c.connect("HV_MON_P", ("J_CTRL2", "4")); c.connect("HV_MON_N", ("J_CTRL2", "5"))
    c.connect("GND", ("J_CTRL2", "6"), ("J_CTRL2", "7"), ("J_CTRL2", "8"))
    c.passive("R_TENPD", "r1206", "F", "ctrl", "TX_EN", "GND")                  # unconfigured FPGA -> TX off
    for k in range(5):
        c.passive(f"R_NPD{k}", "r0805", "F", "ctrl", f"TX_NCO{k}", "GND")       # NCO pull-downs

    # +9.6 V gate-drive rail: LP2951-50 in adjustable mode (SENSE+VTAP open, FB=1.235 V, 68k/10k)
    lp = pinmap("LP2951-50DR")
    c.add("U_DRV10", "soic8", "F", "pwr")
    c.connect("+12V", ("U_DRV10", lp["VIN"])); c.connect("GND", ("U_DRV10", lp["GND"]), ("U_DRV10", lp["SHDN"]))
    c.connect("+10V_DRV", ("U_DRV10", lp["OUT"]))
    c.connect("DRV_FB", ("U_DRV10", lp["FB"]))
    c.passive("R_DF1", "r0805", "F", "pwr", "+10V_DRV", "DRV_FB")               # 68k top
    c.passive("R_DF2", "r0805", "F", "pwr", "DRV_FB", "GND")                    # 10k bottom -> 9.63 V
    c.passive("C_D10", "c0805", "F", "pwr", "+10V_DRV", "GND")
    c.passive("C_D10B", "c0805", "F", "pwr", "+12V", "GND")

    # HV boost: UC3843B + BSP125 600V NMOS + US1J; negative rail from inverting pump on HV_SW
    uc = pinmap("UC3843B")
    c.add("U_HV", "soic8", "F", "hv")
    c.connect("HV_COMP", ("U_HV", uc["COMP"])); c.connect("HV_FB", ("U_HV", uc["VFB"]))
    c.connect("HV_IS", ("U_HV", uc["ISENSE"])); c.connect("HV_RC", ("U_HV", uc["RTCT"]))
    c.connect("GND", ("U_HV", uc["GND"])); c.connect("HV_GATE", ("U_HV", uc["OUT"]))
    c.connect("+12V", ("U_HV", uc["VCC"])); c.connect("VREF5", ("U_HV", uc["VREF"]))
    c.passive("C_HV_IN", "c1206", "F", "hv", "+12V", "GND")
    c.passive("C_VREF", "c0805", "F", "hv", "VREF5", "GND")
    c.passive("R_RT", "r0805", "F", "hv", "HV_RC", "GND")                       # RT -> ~100-130 kHz
    c.passive("C_CT", "c0805", "F", "hv", "HV_RC", "GND")                       # CT
    c.passive("R_FBT", "r1206", "F", "hv", "HV_POS", "HV_FB")                   # 330k -> ~85 V
    c.passive("R_FBB", "r0805", "F", "hv", "HV_FB", "GND")                      # 10k (Vfb=2.5V)
    c.passive("C_HVFB", "c0805", "F", "hv", "HV_FB", "HV_COMP")                 # comp zero/pole (est.)
    c.passive("R_HVC", "r0805", "F", "hv", "HV_COMP", "VREF5")                  # comp bias 10k (est.)
    c.passive("R_IS", "r2512", "F", "hv", "HV_IS", "GND")                       # 0.5R 2W -> ~2 A cycle limit
    c.passive("C_IS", "c0805", "F", "hv", "HV_IS", "GND")                       # 1nF leading-edge blanking
    c.passive("R_ISF", "r0805", "F", "hv", "HV_ISRC", "HV_IS")                  # 1k sense filter (est.)
    # Drain snubber across the boost switch: damps L leakage spike at turn-off
    # (SUD15N15 VDS = 150 V vs ~86 V rail + spike; 10R + 10nF 250V, est. values).
    c.passive("R_SN", "r0805", "F", "hv", "HV_SW", "SNB")
    c.passive("C_SN", "c1206", "F", "hv", "SNB", "GND")
    c.passive("L_HV", "ind_12x12_hv", "F", "hv", "+12V", "HV_SW")              # 220 uH Isat 6.5A (est. MSS1278)
    q = pinmap("SUD15N15-95-E3")
    c.add("Q_HV", "dpak_hv", "F", "hv")
    c.connect("HV_G", ("Q_HV", q["G"])); c.connect("HV_SW", ("Q_HV", q["D"]))
    c.connect("HV_ISRC", ("Q_HV", q["S"]))
    c.passive("R_GHV", "r0805", "F", "hv", "HV_GATE", "HV_G")                   # 10R gate
    d = pinmap("US2J-13-F")
    c.add("D_HVP", "sma_hv", "F", "hv")
    c.connect("HV_SW", ("D_HVP", d["A"])); c.connect("HV_POS", ("D_HVP", d["K"]))
    c.passive("C_PUMP", "c1206", "F", "hv", "HV_SW", "HV_PUMP")                 # 10 nF 250 V fly cap
    c.add("D_PNA", "sma_hv", "F", "hv")                                          # pump clamp
    c.connect("HV_PUMP", ("D_PNA", d["A"])); c.connect("GND", ("D_PNA", d["K"]))
    c.add("D_PNB", "sma_hv", "F", "hv")                                          # pump pull-down
    c.connect("HV_NEG", ("D_PNB", d["A"])); c.connect("HV_PUMP", ("D_PNB", d["K"]))
    for k in range(8):
        c.passive(f"C_HVP{k}", "c2220", "F", "hv", "HV_POS", "GND")             # 8x22uF=176uF nom/rail
        c.passive(f"C_HVN{k}", "c2220", "F", "hv", "HV_NEG", "GND")             #   ~105uF after DC bias (est.)
    c.add("R_BLDP", "r1210", "F", "hv", fixed=(64.0, 49.0, 0))                  # 22k 0.5W: tau~1.1s <5s bleed
    c.connect("HV_POS", ("R_BLDP", "1")); c.connect("GND", ("R_BLDP", "2"))
    c.add("R_BLDN", "r1210", "F", "hv", fixed=(84.0, 49.0, 0))
    c.connect("HV_NEG", ("R_BLDN", "1")); c.connect("GND", ("R_BLDN", "2"))

    # Hardware OVP: LM393 + ref divider; fault or TX_EN=0 pulls HV_COMP low -> converter off
    ovp = pinmap("LM393BIDR")
    c.add("U_OVP", "soic8", "F", "hv")
    c.connect("+10V_DRV", ("U_OVP", ovp["VCC"])); c.connect("GND", ("U_OVP", ovp["GND"]))
    c.connect("HV_P_SNS", ("U_OVP", ovp["IN1N"])); c.connect("OVP_REF", ("U_OVP", ovp["IN1P"]))
    c.connect("HV_N_SNS", ("U_OVP", ovp["IN2P"])); c.connect("OVP_REF", ("U_OVP", ovp["IN2N"]))
    c.connect("HV_COMP", ("U_OVP", ovp["OUT1"]), ("U_OVP", ovp["OUT2"]))
    c.passive("R_OVP1", "r1206", "F", "hv", "HV_POS", "HV_P_SNS")               # 1M
    c.passive("R_OVP2", "r0805", "F", "hv", "HV_P_SNS", "GND")                  # 10.5k -> trip ~95 V
    c.passive("R_OVN1", "r1206", "F", "hv", "HV_N_SNS", "+10V_DRV")             # 91k pull-up to +10V
    c.passive("R_OVN2", "r1206", "F", "hv", "HV_NEG", "HV_N_SNS")               # 1M -> trip ~-95 V
    c.passive("R_OVREF1", "r0805", "F", "hv", "+10V_DRV", "OVP_REF")            # 100k
    c.passive("R_OVREF2", "r0805", "F", "hv", "OVP_REF", "GND")                 # 10.5k -> 0.95 V ref
    c.passive("R_CPPU", "r0805", "F", "hv", "HV_COMP", "+10V_DRV")              # 10k OC pull-up
    nf = pinmap("2N7002")
    c.add("Q_EN1", "sot23_3", "F", "hv")                                        # invert TX_EN
    c.connect("TX_EN", ("Q_EN1", nf["G"])); c.connect("GND", ("Q_EN1", nf["S"]))
    c.connect("INV_EN", ("Q_EN1", nf["D"]))
    c.passive("R_INVPU", "r0805", "F", "hv", "INV_EN", "+10V_DRV")              # 47k
    c.add("Q_EN2", "sot23_3", "F", "hv")
    c.connect("INV_EN", ("Q_EN2", nf["G"])); c.connect("GND", ("Q_EN2", nf["S"]))
    c.connect("HV_COMP", ("Q_EN2", nf["D"]))
    # HV-present readout for the FPGA (contract addendum): second LM393 powered from +10V_DRV,
    # open-collector outputs pulled up to +3V3_SYS on the CARRIER (J_CTRL2 pins 4/5 -> J_I9
    # SODIMM 133/134). Flag HIGH = rail > ~49 V; absent/cable-off also reads HIGH (fail-safe:
    # unknown HV treated as present). Trips: P divider 1M/20k -> ~48.5 V; N divider 180k to
    # +10V + 1M to HV_NEG -> ~-49 V, both vs the existing 0.95 V OVP_REF.
    mon = pinmap("LM393BIDR")
    c.add("U_MON", "soic8", "F", "hv")
    c.connect("+10V_DRV", ("U_MON", mon["VCC"])); c.connect("GND", ("U_MON", mon["GND"]))
    # Gateware addendum 2026-12-26: sense on IN- / ref on IN+ for BOTH comparators so an
    # open-collector LOW = rail PROVEN present (assertion needs comparator power); released
    # HIGH = absent/unplugged/unproven -> hv_ready = ~p & ~n stays fail-safe.
    c.connect("OVP_REF", ("U_MON", mon["IN1P"])); c.connect("HVM_P_SNS", ("U_MON", mon["IN1N"]))
    c.connect("OVP_REF", ("U_MON", mon["IN2P"])); c.connect("HVM_N_SNS", ("U_MON", mon["IN2N"]))
    c.connect("HV_MON_P", ("U_MON", mon["OUT1"])); c.connect("HV_MON_N", ("U_MON", mon["OUT2"]))
    c.passive("R_MNP1", "r1206", "F", "hv", "HV_POS", "HVM_P_SNS")              # 1M
    c.passive("R_MNP2", "r0805", "F", "hv", "HVM_P_SNS", "GND")                 # 20k
    c.passive("R_MNN1", "r0805", "F", "hv", "+10V_DRV", "HVM_N_SNS")            # 180k
    c.passive("R_MNN2", "r1206", "F", "hv", "HV_NEG", "HVM_N_SNS")              # 1M
    # Single-Sided policy (test_mimo_tx_4ch_single_sided_top_smt_only): THT stays on F.Cu;
    # PTH pads still satisfy the 1.0 mm HV pad clearance to Q_TC4 drain pads on all layers.
    c.add("J_HVD", "jst_ph_2", "F", "hv", fixed=(TX_W - 2.45, 10.0, 90))
    c.connect("HV_COMP", ("J_HVD", "1")); c.connect("GND", ("J_HVD", "2"))
    for tp_net, x in (("HV_POS", 56.0), ("HV_NEG", 70.5), ("+10V_DRV", 76.0), ("HV_IS", 90.5)):
        tp = f"TP_{tp_net.replace('+', '').replace('_', '')}"
        c.add(tp, "shld_pad", "F", "hv", fixed=(x, 53.2, 0))
        c.connect(tp_net, (tp, "1"))

    # 5x TX pulser channels: MD1213 (VDD=VH=+10V_DRV, VL=VSS=GND) + 10nF AC gate coupling + TC6320
    md, tc = pinmap("MD1213K6-G"), pinmap("TC6320TG-G")
    tx_xs = (24.0, 41.5, 59.0, 76.5, 94.0)
    for ch, x_pos in enumerate(tx_xs):
        drv = f"U_MD{ch}"
        fet = f"Q_TC{ch}"
        hdr = f"J_TX{ch}"
        c.add(drv, "qfn12_4x4", "F", f"tx{ch}")
        c.connect("+10V_DRV", (drv, md["VDD1"]), (drv, md["VDD2"]), (drv, md["VH"]))
        c.connect("GND", (drv, md["GND"]), (drv, md["VSS1"]), (drv, md["VSS2"]),
                  (drv, md["VL"]), (drv, md["SUB"]))
        c.connect(f"TX_NCO{ch}", (drv, md["INA"]), (drv, md["INB"]))
        c.connect("TX_EN", (drv, md["OE"]))
        c.connect(f"OUTA{ch}", (drv, md["OUTA"])); c.connect(f"OUTB{ch}", (drv, md["OUTB"]))
        c.passive(f"C_MD{ch}", "c0805", "F", f"tx{ch}", "+10V_DRV", "GND")
        c.passive(f"C_GP{ch}", "c1206", "F", f"tx{ch}", f"OUTA{ch}", f"G_P{ch}")  # 10 nF 250 V AC couple
        c.passive(f"C_GN{ch}", "c1206", "F", f"tx{ch}", f"OUTB{ch}", f"G_N{ch}")
        # Q_TC is FIXED: the locked escape stubs fan out +-6.7 mm / +-4.3 mm around the part, so
        # its position must be deterministic and the corridor reserved below in place_mimo_tx_4ch.
        c.add(fet, "soic8_hv", "F", f"tx{ch}", fixed=(x_pos, 18.0, 0))
        c.connect("HV_NEG", (fet, tc["SN"])); c.connect(f"G_N{ch}", (fet, tc["GN"]))
        c.connect("HV_POS", (fet, tc["SP"])); c.connect(f"G_P{ch}", (fet, tc["GP"]))
        # DN/DP each occupy TWO pads (5+6, 7+8 per DS20005697A) — pinmap keeps only the
        # last pad per func, so short all four drain pads onto the TX output node explicitly.
        c.connect(f"MIMO_TX{ch}_HV", (fet, "5"), (fet, "6"), (fet, "7"), (fet, "8"))
        c.add(hdr, "jst_xh_2", "F", f"tx{ch}", fixed=(x_pos, 9.0, 0))
        c.connect(f"MIMO_TX{ch}_HV", (hdr, "1")); c.connect("GND", (hdr, "2"))
    return c


def mimo_carrier_circuit() -> Circuit:
    """ECP5 Colorlight i9 carrier: 2x 50P B2B (64 CMOS SDO) + 48 MHz TCXO + IMU/Mag/SHTC3 + GbE PoE.

    SODIMM map verified vs wuxx colorlight_i9_v7.2.md + fpga/fls_fpga/platform/colorlight_i9.py:
    5V in on pins 2-12 even; GND on odd 1-11, 39/40, 55/56, 105-108, 157/158, 199/200;
    ETH2 MDI on even pins 16-36; GPIO only on 41-156 (see /tmp/gate/sonar-contract.md).
    """
    c = Circuit("mimo-carrier")
    c.add("J_I9", "sodimm_200", "B", "fpga", fixed=(CAR_W / 2.0 + 4.0, 20.0, 0))
    # RX connector pitch: two 57.6 mm boards need >= 58.4 mm centre spacing (was 49.0 at
    # the old 56 mm board width); 22.8/81.2 keeps the pair centred on the array axis.
    c.add("J_RXL", "b2b_50", "F", "rx", fixed=(CAR_W / 2.0 - 29.2, 62.0, 90))
    c.add("J_RXR", "b2b_50", "F", "rx", fixed=(CAR_W / 2.0 + 29.2, 62.0, 90))
    c.add("J_ETH", "hdr_2x4", "B", "eth", fixed=(11.0, 26.0, 0))
    c.add("J_TX", "hdr_2x4", "F", "tx", fixed=(16.0, 50.0, 0))
    c.add("J_NTC", "jst_sh_2", "F", "sens", fixed=(11.0, 74.0, 0))
    c.add("J_FOIL", "jst_sh_2", "F", "sens", fixed=(22.0, 74.0, 0))
    c.add("J_TEN", "jst_ph_2", "F", "pwr", fixed=(22.0, 48.0, 0))         # external TX_EN kill: short = force off
    c.connect("TX_EN", ("J_TEN", "1")); c.connect("GND", ("J_TEN", "2"))

    # 64 CMOS SDO + shared SCLK/CS_N/GAIN_SEL/CAL -> verified i9 GPIO pins (sonar-contract.md)
    sdo_l = (42, 44, 46, 48, 49, 50, 51, 52, 54, 57, 58, 59, 60, 61, 62, 63,
             64, 65, 66, 67, 68, 69, 70, 71, 72, 73, 74, 75, 76, 77, 78, 79)
    sdo_r = (80, 81, 82, 83, 84, 85, 86, 87, 88, 90, 92, 93, 94, 95, 96, 97,
             98, 99, 100, 101, 102, 103, 104, 109, 110, 111, 112, 113, 114, 115, 116, 117)
    for jref, pfx, pins in (("J_RXL", "L", sdo_l), ("J_RXR", "R", sdo_r)):
        for ch in range(32):
            jp = str(ch + 1) if ch < 7 else str(ch + 19)
            c.connect(f"SDO_{pfx}{ch}", (jref, jp), ("J_I9", str(pins[ch])))
        for p in range(8, 18):
            c.connect("GND", (jref, str(p)))
        c.connect("+5V_SYS", (jref, "18"), (jref, "19")); c.connect("+3V3_SYS", (jref, "20"), (jref, "21"))
        c.connect("SCLK_2M4", (jref, "22")); c.connect("CS_N_2M4", (jref, "23"))
        c.connect("GAIN_SEL", (jref, "24")); c.connect("CAL", (jref, "25"))
    c.connect("SCLK_2M4", ("J_I9", "118")); c.connect("CS_N_2M4", ("J_I9", "119"))
    c.connect("GAIN_SEL", ("J_I9", "120")); c.connect("CAL", ("J_I9", "121"))
    c.connect("CLK_48M", ("J_I9", "89"))                                  # ball J20 = PCLKT global clock

    # Module power: +5V_SYS on even pins 2..12, GND on the odd/gnd pins + latches
    for p in (2, 4, 6, 8, 10, 12):
        c.connect("+5V_SYS", ("J_I9", str(p)))
    for p in (1, 3, 5, 7, 9, 11, 39, 40, 55, 56, 105, 106, 107, 108, 157, 158, 199, 200):
        c.connect("GND", ("J_I9", str(p)))
    c.connect("GND", ("J_I9", "MP1"), ("J_I9", "MP2"))

    # TX control bus -> J_TX (+12V through pin 1 doubles as bench supply input)
    c.connect("+12V_POE", ("J_TX", "1")); c.connect("GND", ("J_TX", "2"))
    for k, (net, pin) in enumerate((("TX_EN", 122), ("OVP_SNS", 123), ("TX_NCO0", 124),
                                    ("TX_NCO1", 125), ("TX_NCO2", 126), ("TX_NCO3", 127))):
        c.connect(net, ("J_TX", str(3 + k)), ("J_I9", str(pin)))
    c.add("J_TX2", "hdr_2x4", "F", "tx", fixed=(11.0, 34.0, 0))
    c.connect("TX_NCO4", ("J_TX2", "1"), ("J_I9", "128"))
    c.connect("+3V3_SYS", ("J_TX2", "2")); c.connect("DRV_MON", ("J_TX2", "3"))
    # HV-present flags from TX board U_MON (open-drain; pulled up to +3V3_SYS here so the pin
    # level is LVCMOS33-safe): J_TX2.4/5 -> SODIMM 133/134 = HV_MON_P / HV_MON_N.
    c.connect("HV_MON_P", ("J_TX2", "4"), ("J_I9", "133"))
    c.connect("HV_MON_N", ("J_TX2", "5"), ("J_I9", "134"))
    c.passive("R_MPU1", "r0402", "F", "tx", "+3V3_SYS", "HV_MON_P")             # 10k OC pull-up
    c.passive("R_MPU2", "r0402", "F", "tx", "+3V3_SYS", "HV_MON_N")
    for p in ("6", "7", "8"):
        c.connect("GND", ("J_TX2", p))
    c.add("TP_DRVM", "shld_pad", "F", "pwr", fixed=(18.0, 40.5, 0))
    c.connect("DRV_MON", ("TP_DRVM", "1"))
    c.passive("R_ENPD", "r0402", "F", "tx", "TX_EN", "GND")
    for k in range(5):
        c.passive(f"R_TCPD{k}", "r0402", "F", "tx", f"TX_NCO{k}", "GND")
    c.passive("R_CSPU", "r0402", "F", "tx", "CS_N_2M4", "+3V3_SYS")
    c.passive("R_GSPU", "r0402", "F", "tx", "GAIN_SEL", "+3V3_SYS")
    c.passive("R_CALPD", "r0402", "F", "tx", "CAL", "GND")

    # 48.000 MHz coherent TCXO (div20 = 2.400 MSPS -> fs/4 = 600 kHz DDC)
    tc = pinmap("ASTX-H11-48.000MHZ-T")
    c.add("Y1", "tcxo_3225", "F", "clk")
    c.connect("+3V3_SYS", ("Y1", tc["VDD"]), ("Y1", tc["OE"]))
    c.connect("GND", ("Y1", tc["GND"])); c.connect("CLK_48M", ("Y1", tc["OUT"]))
    c.passive("C_Y1", "c0402", "F", "clk", "+3V3_SYS", "GND")

    # Sensors: ICM-42688-P (I2C: CS->VDDIO, AD0/FSYNC->GND), MMC5983MA (CS->VDDIO, CAP 10uF), SHTC3
    imu = pinmap("ICM-42688-P")
    c.add("U_IMU", "lga14_25x3", "F", "sens")
    c.connect("+3V3_SYS", ("U_IMU", imu["VDD"]), ("U_IMU", imu["VDDIO"]), ("U_IMU", imu["AP_CS"]))
    c.connect("GND", ("U_IMU", imu["GND"]), ("U_IMU", imu["RESV7"]), ("U_IMU", imu["FSYNC_CLKIN"]),
              ("U_IMU", imu["AP_SDO_AD0"]))
    c.connect("I2C_SDA", ("U_IMU", imu["AP_SDA"])); c.connect("I2C_SCL", ("U_IMU", imu["AP_SCL"]))
    c.connect("IMU_INT", ("U_IMU", imu["INT1"])); c.connect("IMU_INT", ("J_I9", "135"))
    mag = pinmap("MMC5983MA")
    c.add("U_MAG", "lga16_3x3", "F", "sens")
    c.connect("+3V3_SYS", ("U_MAG", mag["VDD"]), ("U_MAG", mag["VDDIO"]), ("U_MAG", mag["SPI_CS"]))
    c.connect("GND", ("U_MAG", mag["GND"]))
    c.connect("I2C_SDA", ("U_MAG", mag["SDA"])); c.connect("I2C_SCL", ("U_MAG", mag["SCL"]))
    c.connect("MAG_CAP", ("U_MAG", mag["CAP"]))
    c.passive("C_MCAP", "c0805", "F", "sens", "MAG_CAP", "GND")             # 10 uF SET/RESET reservoir
    c.connect("MAG_INT", ("U_MAG", mag["INT"])); c.connect("MAG_INT", ("J_I9", "136"))
    sht = pinmap("SHTC3-TR-10KS")
    c.add("U_HDC", "dfn4_2x2", "F", "sens")
    c.connect("+3V3_SYS", ("U_HDC", sht["VDD"])); c.connect("GND", ("U_HDC", sht["VSS"]))
    c.connect("I2C_SDA", ("U_HDC", sht["SDA"])); c.connect("I2C_SCL", ("U_HDC", sht["SCL"]))
    c.passive("C_HDC", "c0402", "F", "sens", "+3V3_SYS", "GND")
    c.connect("I2C_SDA", ("J_I9", "129")); c.connect("I2C_SCL", ("J_I9", "130"))
    c.passive("R_SDA", "r0402", "F", "sens", "+3V3_SYS", "I2C_SDA")
    c.passive("R_SCL", "r0402", "F", "sens", "+3V3_SYS", "I2C_SCL")
    c.connect("NTC_SNS", ("J_NTC", "1"), ("J_I9", "131")); c.connect("GND", ("J_NTC", "2"))
    c.connect("FOIL_SNS", ("J_FOIL", "1"), ("J_I9", "132")); c.connect("GND", ("J_FOIL", "2"))

    # GbE: ETH2 (PHY U30) MDI on SODIMM -> T1 -> J_ETH. i9 v7.2 swaps P/N on pairs 2&4:
    #   pair1 P=16 N=18, pair2 P=24 N=22, pair3 P=28 N=30, pair4 P=36 N=34.
    c.add("T1", "eth_xfmr_24", "F", "eth")
    t1 = pinmap("G2474CE")
    for idx, (jp, jn) in enumerate((("1", "2"), ("3", "4"), ("5", "6"), ("7", "8"))):
        c.connect(f"ETH_C{idx}P", ("J_ETH", jp), ("T1", t1[f"M{idx + 1}P"]))
        c.connect(f"ETH_C{idx}N", ("J_ETH", jn), ("T1", t1[f"M{idx + 1}N"]))
    for idx, (pp, pn) in enumerate(((16, 18), (24, 22), (28, 30), (36, 34))):
        c.connect(f"PHY_D{idx}P", ("T1", t1[f"T{idx + 1}P"]), ("J_I9", str(pp)))
        c.connect(f"PHY_D{idx}N", ("T1", t1[f"T{idx + 1}N"]), ("J_I9", str(pn)))
    # Centre taps per B50612-style voltage-mode GbE PHY reference: PHY-side CTs -> 100nF to GND;
    # cable-side MCTs -> Bob-Smith 75R + 1nF to GND (terminates unused-pair common mode).
    # NOTE: G2474CE CT pad numbers are MANUAL-VERIFY (LCSC drawing is image-only) - see pinouts/small.yaml.
    for i in range(4):
        c.connect(f"CT_PHY{i}", ("T1", t1[f"CT{i + 1}"]))
        c.passive(f"C_CTP{i}", "c0402", "F", "eth", f"CT_PHY{i}", "GND")      # 100nF PHY CT bypass
        c.connect(f"CT_CAB{i}", ("T1", t1[f"MCT{i + 1}"]))
        c.passive(f"R_BS{i}", "r0402", "F", "eth", f"CT_CAB{i}", "BS_GND{i}") # 75R Bob-Smith
        c.passive(f"C_BS{i}", "c1206", "F", "eth", f"BS_GND{i}", "GND")      # 1nF/2kV Bob-Smith cap
    # GbE uses all 4 pairs for data -> bench/PoE injector 12V enters on 5.08mm screw terminal J_PWR
    # (>=10A rating; JST-PH 2A pin was undersized for ~1.3A + inrush). Reverse polarity: AO4407A
    # high-side P-FET (S=jack, D=+12V_POE, G=GND; |Vgs|=12V < +-25V max) + 2A PTC fuse upstream.
    c.add("J_PWR", "term_2p_508", "B", "pwr", fixed=(7.5, 44.0, 0))
    c.connect("+12V_IN", ("J_PWR", "1")); c.connect("GND", ("J_PWR", "2"))
    c.add("F_FUSE", "ptc_1812", "B", "pwr")
    c.connect("+12V_IN", ("F_FUSE", "1")); c.connect("+12V_F", ("F_FUSE", "2"))
    rp = pinmap("AO4407A")
    c.add("Q_REV", "soic8", "B", "pwr")
    c.connect("+12V_F", ("Q_REV", rp["S1"]), ("Q_REV", rp["S2"]), ("Q_REV", rp["S3"]))
    c.connect("+12V_POE", ("Q_REV", rp["D1"]), ("Q_REV", rp["D2"]), ("Q_REV", rp["D3"]), ("Q_REV", rp["D4"]))
    c.connect("REV_GS", ("Q_REV", rp["G"]))
    c.passive("R_RVG", "r0402", "B", "pwr", "GND", "REV_GS")                    # 100k gate pull-down
    c.passive("C_RVG", "c0402", "B", "pwr", "REV_GS", "+12V_F")                # soft-start gate RC (est.)

    # 2x LMR16030 60V bucks (+5V & +3.3V): BOOT cap to SW, RT ~2.1 MHz (out of 0.3-1.2 MHz RX band),
    # SS cap, proper FB divider (Vref = 0.75 V): 5V -> 56.2k/10k, 3.3V -> 34k/10k
    bk = pinmap("LMR16030SDDAR")
    for rail, uref in (("+5V_SYS", "U_BK5"), ("+3V3_SYS", "U_BK3")):
        c.add(uref, "soic8_ep", "F", "pwr")
        c.connect("+12V_POE", (uref, bk["VIN"]), (uref, bk["EN"]))
        c.connect("GND", (uref, bk["GND"]), (uref, bk["EP"]))
        c.connect(f"{uref}_SW", (uref, bk["SW"]))
        c.connect(f"{uref}_BOOT", (uref, bk["BOOT"]))
        c.connect(f"{uref}_FB", (uref, bk["FB"])); c.connect(f"{uref}_RT", (uref, bk["RT"]))
        c.connect(f"{uref}_SS", (uref, bk["SS"]))
        c.passive(f"C_{uref}B", "c0402", "F", "pwr", f"{uref}_BOOT", f"{uref}_SW")      # 100 nF boot
        c.passive(f"{uref}_IND", "ind_4x4", "F", "pwr", f"{uref}_SW", rail)           # 2.2 uH
        c.passive(f"{uref}_CO", "c1206", "F", "pwr", rail, "GND")                     # 4.7 uF out
        c.passive(f"{uref}_CI", "c1206", "F", "pwr", "+12V_POE", "GND")               # 4.7 uF in
        c.passive(f"{uref}_RT", "r0402", "F", "pwr", f"{uref}_RT", "GND")             # ~15k -> ~2 MHz (est.)
        c.passive(f"{uref}_SS", "c0402", "F", "pwr", f"{uref}_SS", "GND")             # 10 nF soft-start
        c.passive(f"{uref}_FT", "r0402", "F", "pwr", rail, f"{uref}_FB")              # FB top
        c.passive(f"{uref}_FB2", "r0402", "F", "pwr", f"{uref}_FB", "GND")            # 10k FB bottom
    c.add("D_TVS", "smb", "F", "pwr"); c.connect("+12V_POE", ("D_TVS", "1")); c.connect("GND", ("D_TVS", "2"))
    # +5V_SYS bulk next to J_I9 (i9 bursts ~1.6-2.4 A; contract watch item)
    c.passive("C_5VBK", "c1206", "F", "pwr", "+5V_SYS", "GND")                  # 4.7 uF bulk at SODIMM
    for tp_net, x in (("+12V_POE", 54.0), ("+5V_SYS", 61.0), ("+3V3_SYS", 68.0), ("CLK_48M", 75.0),
                      ("SCLK_2M4", 82.0), ("GND", 89.0)):
        tp = f"TP_{tp_net.replace('+', '').replace('_', '')}"
        c.add(tp, "shld_pad", "F", "pwr", fixed=(x, 84.0, 0))
        c.connect(tp_net, (tp, "1"))
    return c


def place_board_cpsat(
    c: Circuit, bw: float, bh: float, keep: dict, targets: dict, pad_ic: float = 0.45, pad_p: float = 0.25,
) -> tuple:
    """Generic 2-stage OR-Tools CP-SAT placer (Stage 1: ICs/connectors, Stage 2: passives)."""
    scale = 4
    u = lambda v: int(round(v * scale))
    fixed = {r: (pt.fixed[0], pt.fixed[1], pt.fixed[2], pt.side) for r, pt in c.parts.items() if pt.fixed}
    s1_refs = [r for r, pt in sorted(c.parts.items()) if r not in fixed and not is_symmetric_2pin(r, pt.kind)]
    s2_refs = [r for r, pt in sorted(c.parts.items()) if r not in fixed and is_symmetric_2pin(r, pt.kind)]

    def _add_obs(model, ix, iy, base: dict, tag: str) -> None:
        for side in ("F", "B"):
            boxes = [(r.x0, r.y0, r.x1, r.y1) for r in keep.get(side, ())]
            for ref, (cx, cy, rot, s) in base.items():
                kind = c.parts[ref].kind
                cw, ch = PARTS[kind]["court"]
                w_, h_ = (ch, cw) if rot in (90, 270) else (cw, ch)
                if s == side or PARTS[kind].get("drill"):
                    # No extra halo on placed-part obstacles: PARTS court already includes margins and
                    # overlapping obstacle intervals make AddNoOverlap2D infeasible (union-merge fallback).
                    m_ = 0.30 if s != side else 0.0
                    boxes.append((cx - w_ / 2 - m_, cy - h_ / 2 - m_, cx + w_ / 2 + m_, cy + h_ / 2 + m_))
            # Merge mutually-overlapping obstacle boxes: AddNoOverlap2D forbids ANY pair overlap,
            # so fixed parts/keepouts that legitimately touch must collapse into one union box.
            changed = True
            while changed:
                changed = False
                for i in range(len(boxes)):
                    for j in range(i + 1, len(boxes)):
                        a, b = boxes[i], boxes[j]
                        if a[0] <= b[2] and b[0] <= a[2] and a[1] <= b[3] and b[1] <= a[3]:
                            boxes[i] = (min(a[0], b[0]), min(a[1], b[1]), max(a[2], b[2]), max(a[3], b[3]))
                            del boxes[j]; changed = True; break
                    if changed:
                        break
            for k, (x0, y0, x1, y1) in enumerate(boxes):
                x0_, x1_ = max(0, u(x0)), min(u(bw), u(x1))
                y0_, y1_ = max(0, u(y0)), min(u(bh), u(y1))
                if x1_ > x0_ and y1_ > y0_:
                    ix[side].append(model.new_fixed_size_interval_var(x0_, x1_ - x0_, f"{tag}_{side}{k}_x"))
                    iy[side].append(model.new_fixed_size_interval_var(y0_, y1_ - y0_, f"{tag}_{side}{k}_y"))

    def _solve_stage(refs: list, base: dict, tag: str, pad_extra: float, tgts: dict) -> dict:
        if not refs:
            return dict(base)
        m = cp_model.CpModel()
        ix, iy = {"F": [], "B": []}, {"F": [], "B": []}
        _add_obs(m, ix, iy, base, tag)
        vs, obj = {}, []
        for ref in refs:
            pt = c.parts[ref]
            cw0, ch0 = PARTS[pt.kind]["court"]
            iw, ih = u(cw0 + 2 * pad_extra), u(ch0 + 2 * pad_extra)
            vx0 = m.new_int_var(u(2.2), max(u(2.2), u(bw - 2.2) - iw), f"{ref}_x")
            vy0 = m.new_int_var(u(2.2), max(u(2.2), u(bh - 2.2) - ih), f"{ref}_y")
            ix[pt.side].append(m.new_interval_var(vx0, iw, vx0 + iw, f"{ref}_ix"))
            iy[pt.side].append(m.new_interval_var(vy0, ih, vy0 + ih, f"{ref}_iy"))
            vcx, vcy = m.new_int_var(0, 2 * u(bw), ""), m.new_int_var(0, 2 * u(bh), "")
            m.add(vcx == 2 * vx0 + iw); m.add(vcy == 2 * vy0 + ih)
            vs[ref] = (vcx, vcy, pt.side)
            if ref in tgts:
                tx, ty = tgts[ref]
                dx, dy = m.new_int_var(0, 2 * u(bw), ""), m.new_int_var(0, 2 * u(bh), "")
                m.add_abs_equality(dx, vcx - 2 * u(tx)); m.add_abs_equality(dy, vcy - 2 * u(ty))
                obj.append(dx + dy)
        for side in ("F", "B"):
            m.add_no_overlap_2d(ix[side], iy[side])
        if obj:
            m.minimize(sum(obj))
        sol = cp_model.CpSolver()
        sol.parameters.random_seed = 42
        sol.parameters.num_search_workers = max(1, os.cpu_count() // 2)
        st = cp_model.UNKNOWN
        # Retry with a bigger budget: keepout-heavy boards (TX corridors) can hit the
        # first wall-clock limit and report UNKNOWN before finding a feasible packing.
        for budget in ((20.0, 60.0) if tag == "s1" else (30.0, 90.0)):
            sol.parameters.max_time_in_seconds = budget
            st = sol.solve(m)
            if st in (cp_model.OPTIMAL, cp_model.FEASIBLE):
                break
        if st not in (cp_model.OPTIMAL, cp_model.FEASIBLE):
            if os.environ.get("DEBUG_CPSAT"):
                import sys
                print(f"[cpsat] {c.name}/{tag} status={sol.status_name(st)} refs={len(refs)} "
                      f"obsF={sum(1 for _ in ix['F']) - len(refs)} obsB={sum(1 for _ in ix['B']) - len(refs)}",
                      file=sys.stderr)
        assert st in (cp_model.OPTIMAL, cp_model.FEASIBLE), f"{c.name} {tag} CP-SAT infeasible"
        out = dict(base)
        for ref, (vcx, vcy, side) in vs.items():
            out[ref] = (round(sol.value(vcx) / (2 * scale), 3), round(sol.value(vcy) / (2 * scale), 3), 0, side)
        return out

    p1 = _solve_stage(s1_refs, fixed, "s1", pad_ic, targets)
    # Build passive targets from explicit targets or connected already-placed ICs
    p_tgts = {r: targets[r] for r in s2_refs if r in targets}
    for ref in s2_refs:
        if ref in p_tgts:
            continue
        pts = []
        for net, pins in c.nets.items():
            if net in ("GND", "+5VA", "+3V3A", "+5V_SYS", "+3V3_SYS", "+12V", "+12V_POE", "VCM"):
                continue
            if any(r == ref for r, _ in pins):
                for r2, _ in pins:
                    if r2 in p1:
                        pts.append((p1[r2][0], p1[r2][1]))
        if pts:
            p_tgts[ref] = (sum(x for x, _ in pts) / len(pts), sum(y for _, y in pts) / len(pts))
    # Stage 2 in deterministic batches: a single 285-ref NoOverlap2D + L1 objective exceeds the
    # solver budget, so place passives in sorted chunks, each prior batch becoming obstacles.
    p2 = dict(p1)
    BATCH = 24
    for i in range(0, len(s2_refs), BATCH):
        chunk = s2_refs[i:i + BATCH]
        # Dense boards: shrink the extra pad margin for stubborn batches before failing.
        # Pad size (court) itself is never relaxed -- only the CP-SAT packing margin.
        for try_pad in (pad_p, 0.12, 0.0):
            try:
                p2 = _solve_stage(chunk, p2, f"s2b{i // BATCH}", try_pad, p_tgts)
                break
            except AssertionError:
                if try_pad == 0.0:
                    raise
    return c, p2, []


def hole_keepouts(holes: tuple) -> dict:
    boxes = [Rect(x - 3.2, y - 3.2, x + 3.2, y + 3.2) for x, y, _ in holes]
    return {"F": boxes, "B": boxes}


# Corner screws + Ø5.6 mm pass-through holes for the ±46.5/±41.5 mm CNC Al pressure posts.
# Posts moved from mech-y ±23.5 (mid-field, inside the 4x4 locked-cell grid — geometrically
# impossible) to ±41.5 (top/bottom margins); mech: LID_PCB_BOSSES updated to match.
# Board-local: post grid global (+/-48.4, +/-43.5) with board centres at +/-29.2 ->
# local x = centre_x + 19.2 / centre_x - 19.2; symmetric pair works for BOTH boards.
RX_HOLES = ((3.0, 3.0, 2.7), (RX_W - 3.0, 3.0, 2.7), (3.0, RX_H - 3.0, 2.7), (RX_W - 3.0, RX_H - 3.0, 2.7),
            (9.6, 4.5, 5.6), (RX_W - 9.6, 4.5, 5.6), (9.6, RX_H - 4.5, 5.6), (RX_W - 9.6, RX_H - 4.5, 5.6))
TX_HOLES = ((4.0, 4.0, 2.7), (TX_W - 4.0, 4.0, 2.7), (4.0, TX_H - 4.0, 2.7), (TX_W - 4.0, TX_H - 4.0, 2.7))
CAR_HOLES = ((4.0, 4.0, 2.7), (CAR_W - 4.0, 4.0, 2.7), (4.0, CAR_H - 4.0, 2.7), (CAR_W - 4.0, CAR_H - 4.0, 2.7))


def place_mimo_rx_32() -> tuple:
    """16 fixed slice cells on a 4x4 grid (copper replayed by kicad_board from the routed
    template JSON); only connectors/support parts go through CP-SAT."""
    c = mimo_rx_32_circuit()
    placed = {}
    for pair in range(16):
        col, row = pair % 4, pair // 4
        ox, oy = SLICE_X0 + col * SLICE_PX, SLICE_Y0 + row * SLICE_PY
        rmap = _slice_ref_map(pair, *RX_CHMAP[pair])
        for key, (x, y, rot) in SLICE_PLACE.items():
            ref = rmap[key]
            placed[ref] = (x + ox, y + oy, rot, c.parts[ref].side)
            c.parts[ref].fixed = placed[ref][:3]
    # Keep support parts clear of the J_PVDF inter-row corridor (x 21.5-33.5, y 7.2-9.8):
    # it must stay open for the far-row stub+via fanout and signal escapes.
    tgts = {"U_LDO3": (46.0, 10.5), "U_VCM": (10.0, 5.0), "U_CLK": (40.0, 6.5),
            "FB_5VA": (40.0, 9.5), "C_5VA": (37.0, 9.5)}
    keepouts = hole_keepouts(RX_HOLES)
    # Cell array + margin copper is locked copper: ban support parts from the whole field.
    cell_rect = Rect(SLICE_X0 - 0.2, SLICE_Y0 - 0.3,
                     SLICE_X0 + 3 * SLICE_PX + SLICE_W + 0.35,
                     SLICE_Y0 + 4 * SLICE_PY - 0.3)
    keepouts["F"].append(cell_rect); keepouts["B"].append(cell_rect)
    # J_PVDF inter-row corridor: placement-only keepout ("corridor" is not a hard why,
    # so no copper rule area is emitted — the fanout stubs/vias must live here).
    corr = Rect(21.0, 7.4, 35.0, 9.7, "corridor")
    keepouts["F"].append(corr); keepouts["B"].append(corr)
    c2, p2, failed = place_board_cpsat(c, RX_W, RX_H, keepouts, tgts, pad_ic=0.40)
    placed.update({r: v for r, v in p2.items() if r not in placed})
    return c2, placed, failed


def place_mimo_tx_4ch() -> tuple:
    c = mimo_tx_4ch_circuit()
    tgts = {
        "U_DRV10": (14.0, 14.0), "C_D10": (14.0, 20.0),
        "U_HV": (26.0, 44.0), "L_HV": (20.0, 36.0), "C_HV_IN": (18.0, 49.0),
        "D_HVP": (33.0, 38.0), "D_HVN": (33.0, 48.0), "U_OVP": (44.0, 44.0),
        "R_OVP1": (54.0, 42.0), "R_OVP2": (44.0, 50.0), "R_OVN1": (54.0, 48.0), "R_OVN2": (38.0, 51.0),
        "C_HVP0": (62.0, 39.0), "C_HVP1": (72.0, 39.0), "C_HVN0": (82.0, 39.0), "C_HVN1": (92.0, 39.0),
        "L_HV": (52.0, 30.0), "Q_HV": (52.0, 40.0), "U_MON": (36.0, 44.0),
    }
    for ch, x in enumerate((24.0, 41.5, 59.0, 76.5, 94.0)):
        tgts[f"U_MD{ch}"] = (x, 28.0)
        tgts[f"C_MD{ch}"] = (x, 33.5)
        # Gate coupling caps below the pulser row: the G_N/G_P escape stubs end on the left at
        # y ~= 17/21, so the caps' second pads sit on the open lane y ~= 24 instead of boxing
        # the MIMO_TX* descent channel at y ~= 12.7.
        tgts[f"C_GN{ch}"] = (x - 4.5, 24.5)
        tgts[f"C_GP{ch}"] = (x + 4.5, 24.5)
    keep = hole_keepouts(TX_HOLES)
    return place_board_cpsat(c, TX_W, TX_H, keep, tgts, pad_ic=0.90, pad_p=0.55)


def place_mimo_carrier() -> tuple:
    c = mimo_carrier_circuit()
    tgts = {
        "Y1": (52.0, 42.0), "U_IMU": (38.0, 76.0), "U_MAG": (48.0, 76.0), "U_HDC": (58.0, 76.0),
        "T1": (26.0, 26.0), "U_BK5": (88.0, 24.0), "U_BK3": (88.0, 40.0),
        # 12V input chain kept clear of J_PWR PTH pads (routed shorts/pth_in_courtyard otherwise)
        "Q_REV": (20.0, 53.0), "F_FUSE": (16.0, 50.0), "R_RVG": (24.0, 53.0),
        "C_RVG": (24.0, 56.0), "D_TVS": (16.0, 44.5),
    }
    return place_board_cpsat(c, CAR_W, CAR_H, hole_keepouts(CAR_HOLES), tgts, pad_ic=0.55)


# --- 4th board: mimo-pvdf-array (ADR-0019/0039, literal): 64 bare-ENIG strips, 1.49 mm pitch, ---
# --- 95.36 x 50 mm active face; uncut 110 um PVDF sheet glued by owner (outer electrode = GND). ---
PVDF_W, PVDF_H = 99.0, 56.0
PVDF_PITCH = 1.49                                   # 64 x 1.49 = 95.36 mm active width
# Corner holes inset to (2.6, 1.5)/(2.6, 54.5): clear of STRIP0/63 pads (y >= 3.0) and the side
# GND rails; the bonded PVDF sheet covers them anyway. 2.2 mm drill, M2 standoff stack.
PVDF_HOLES = ((2.6, 1.5, 2.2), (PVDF_W - 2.6, 1.5, 2.2),
              (2.6, PVDF_H - 1.5, 2.2), (PVDF_W - 2.6, PVDF_H - 1.5, 2.2))


def mimo_pvdf_array_circuit() -> Circuit:
    """Front: 64 Cu electrode strips (bare ENIG) + GND landing ring; back: 2x B0510 plugs to the
    RX boards' J_PVDF receptacles + PZT HV connector. Strip->via at the far (non-acoustic) edge;
    In1.Cu = solid GND plane between strips and backside routing (added ~8 pF/strip, see README)."""
    c = Circuit("mimo-pvdf-array")
    # RX pitch = 58.4 mm (two 57.6 mm boards, see carrier J_RXL/J_RXR): the two B0510
    # plugs sit at +/-29.2 mm on the array axis. Element order EL0..31 -> J_A pins 1..32
    # is 1:1 with J_PVDF pins 1..32 = PVDF0..31 on the LEFT board; pin-1 chirality of the
    # mirrored receptacle pair is covered by the b2b_50_mate mirror — VERIFY at EVT fit.
    c.add("J_A", "b2b_50_mate", "B", "conn", fixed=(PVDF_W / 2 - 29.2, PVDF_H - 4.5, 90))
    c.add("J_B", "b2b_50_mate", "B", "conn", fixed=(PVDF_W / 2 + 29.2, PVDF_H - 4.5, 90))
    for i in range(32):
        c.connect(f"EL{i}", ("J_A", str(i + 1)))
        c.connect(f"EL{i + 32}", ("J_B", str(i + 1)))
    for p in range(33, 51):
        c.connect("GND", ("J_A", str(p)), ("J_B", str(p)))
    # PZT-4 TX elements: JST-XH-4 (>=250 V rated): pins 1-4 = PZT0..3 HV (element hot side),
    # each element's wrap-around outer electrode -> GND (rule: outer/reflective face always GND).
    # PZT connectors sit below the connector row, outside the PVDF sheet area (sheet ends ~y52)
    # so their 0.95 mm drills never puncture the bonded film.
    c.add("J_PZT", "jst_xh_4", "B", "hv", fixed=(15.0, 54.2, 90))
    for k in range(4):
        c.connect(f"PZT{k}_HV", ( "J_PZT", str(k + 1)))
    c.add("J_PZTG", "jst_xh_4", "B", "hv", fixed=(84.0, 54.2, 90))
    for k in range(4):
        c.connect("GND", ("J_PZTG", str(k + 1)))
    x0 = (PVDF_W - 95.36) / 2 + PVDF_PITCH / 2
    for i in range(64):
        sref = f"STRIP{i}"
        c.add(sref, "pvdf_el", "F", "el", fixed=(x0 + i * PVDF_PITCH, PVDF_H / 2 - 3.0, 0))
        c.connect(f"EL{i}", (sref, "1"))                                # strip pad + merged via pad
    # 3-sided edge GND landing (conductive tape bonds the PVDF outer electrode to GND on the
    # top + left + right edges; bottom edge is reserved for connectors, outside the sheet).
    c.add("G_TOP", "gnd_rail", "F", "gnd", fixed=(PVDF_W / 2, 1.15, 0))
    c.add("G_L", "gnd_rail_v", "F", "gnd", fixed=(1.15, 27.0, 90))
    c.add("G_R", "gnd_rail_v", "F", "gnd", fixed=(PVDF_W - 1.15, 27.0, 90))
    for g in ("G_TOP", "G_L", "G_R"):
        c.connect("GND", (g, "1"))
    return c


def place_mimo_pvdf_array() -> tuple:
    c = mimo_pvdf_array_circuit()
    return c, {r: (pt.fixed[0], pt.fixed[1], pt.fixed[2], pt.side) for r, pt in c.parts.items()}, []
