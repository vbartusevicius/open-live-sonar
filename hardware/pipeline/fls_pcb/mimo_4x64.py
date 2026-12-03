"""Clean-sheet 4x64 Corner-Symmetric FDM-MIMO 4-layer zero-BGA PCBs (ADR-0039).

Three modular 4-layer JLCPCB boards matching mechanical/fls_mech/mimo_4x64.py:
  1. mimo-rx-32   (47.5 x 68.0 mm, qty 2): 16x OPA2810 + 16x TS5A23159 (+20/+40 dB TGC) + 32x ADS7046IRUGR
  2. mimo-tx-4ch  (102.0 x 56.0 mm, qty 1): 4x(+1 reserved y=0) MD1213 + TC6320 +-100 V pulsers, >=1.0 mm HV clr
  3. mimo-carrier (104.0 x 88.0 mm, qty 1): Colorlight i9 ECP5 + 2x 50P B2B (64 CMOS SDO) + 48 MHz TCXO + GbE PoE
"""

from __future__ import annotations

from ortools.sat.python import cp_model

from .circuit import Circuit
from .footprints import PARTS
from .layout import Rect
from .orient_passives import is_symmetric_2pin
from .part_catalog import PartSpec

RX_W, RX_H = 52.0, 72.0
TX_W, TX_H = 102.0, 56.0
CAR_W, CAR_H = 104.0, 88.0

MIMO_HV_NETS = (
    "HV_POS", "HV_NEG", "HV_SW",
    "MIMO_TX0_HV", "MIMO_TX1_HV", "MIMO_TX2_HV", "MIMO_TX3_HV", "MIMO_TX4_HV",
)

MIMO_LIB = {
    "OPA2810": PartSpec("Dual 120MHz 5.7nV/rtHz 5fA FET-Input Op-Amp SOIC-8", "OPA2810IDR", "Texas Instruments",
                        "C2654806", "595-OPA2810IDR", "296-OPA2810IDRCT-ND", "OPA2810IDR"),
    "TS5A23159": PartSpec("Dual SPDT 0.9R Analog Switch (+20/+40dB TGC) VSSOP-10", "TS5A23159DGSR", "Texas Instruments",
                          "C111604", "595-TS5A23159DGSR", "296-17527-1-ND", "TS5A23159DGSR"),
    "ADS7046": PartSpec("12-Bit 3.0MSPS SE SPI SAR ADC X2QFN-8 (zero BGA)", "ADS7046IRUGR", "Texas Instruments",
                        "C543003", "595-ADS7046IRUGR", "296-46894-1-ND", "ADS7046IRUGR"),
    "TC6320": PartSpec("Dual +-200V +-2A N+P HV Ultrasound MOSFET Pair SOIC-8", "TC6320TG-G", "Microchip",
                       "C434394", "579-TC6320TG-G", "TC6320TG-GCT-ND", "TC6320TG-G"),
    "TCXO_48M": PartSpec("48.000MHz +-2.5ppm 3.3V CMOS TCXO 3225 (div20=2.40MSPS)", "ASTX-H11-48.000MHZ-T", "Abracon",
                         "C1518229", "815-ASTXH11-48.000T", "535-12054-1-ND", "ASTX-H11-48.000MHZ-T"),
}


def mimo_rx_32_circuit() -> Circuit:
    """32-ch wideband RX card: PVDF B2B -> 16x OPA2810 + 16x TS5A23159 TGC -> 32x ADS7046 -> 50P B2B."""
    c = Circuit("mimo-rx-32")
    # Front PVDF-on-PCB input header (F.Cu, centered top) & rear carrier stacker (B.Cu, centered bottom)
    c.add("J_PVDF", "b2b_50", "F", "conn", fixed=(RX_W / 2.0, 8.5, 90))
    c.add("J1", "b2b_50_mate", "B", "conn", fixed=(RX_W / 2.0, RX_H - 8.5, 90))
    # Map 32 RX inputs + 18 interleaved GNDs on J_PVDF; 32 SDO + clocks + power + GNDs on J1
    for i in range(32):
        c.connect(f"PVDF{i}", ("J_PVDF", str(i + 1)))
        c.connect(f"SDO{i}", ("J1", str(i + 1)))
    for p in range(33, 51):
        c.connect("GND", ("J_PVDF", str(p)))
    c.connect("SCLK_IN", ("J1", "33")); c.connect("CS_N_IN", ("J1", "34"))
    c.connect("GAIN_SEL", ("J1", "35")); c.connect("CAL", ("J1", "36"))
    c.connect("+5V_IN", ("J1", "37"), ("J1", "38"))
    c.connect("+3V3_IN", ("J1", "39"), ("J1", "40"))
    for p in range(41, 51):
        c.connect("GND", ("J1", str(p)))

    # Local high-PSRR LDOs + VCM 1.65V mid-rail reference + shared SPI clock buffer
    c.add("U_LDO5", "sot23_5", "B", "pwr")
    c.connect("+5V_IN", ("U_LDO5", "1"), ("U_LDO5", "3")); c.connect("GND", ("U_LDO5", "2"))
    c.connect("+5VA", ("U_LDO5", "5"))
    c.passive("C_L5A", "c0402", "B", "pwr", "+5V_IN", "GND")
    c.passive("C_L5B", "c0402", "B", "pwr", "+5VA", "GND")

    c.add("U_LDO3", "sot23_5", "B", "pwr")
    c.connect("+3V3_IN", ("U_LDO3", "1"), ("U_LDO3", "3")); c.connect("GND", ("U_LDO3", "2"))
    c.connect("+3V3A", ("U_LDO3", "5"))
    c.passive("C_L3A", "c0402", "B", "pwr", "+3V3_IN", "GND")
    c.passive("C_L3B", "c0402", "B", "pwr", "+3V3A", "GND")

    c.add("U_VCM", "sot23_5", "F", "pwr")
    c.connect("+3V3A", ("U_VCM", "5")); c.connect("GND", ("U_VCM", "2"))
    c.connect("VCM_DIV", ("U_VCM", "3")); c.connect("VCM", ("U_VCM", "1"), ("U_VCM", "4"))
    c.passive("R_VCM1", "r0402", "F", "pwr", "+3V3A", "VCM_DIV")
    c.passive("R_VCM2", "r0402", "F", "pwr", "VCM_DIV", "GND")
    c.passive("C_VCM", "c0402", "F", "pwr", "VCM", "GND")

    c.add("U_CLK", "tssop14", "B", "clk")
    c.connect("+3V3A", ("U_CLK", "14")); c.connect("GND", ("U_CLK", "7"), ("U_CLK", "1"), ("U_CLK", "4"), ("U_CLK", "10"), ("U_CLK", "13"))
    c.connect("SCLK_IN", ("U_CLK", "2"), ("U_CLK", "5")); c.connect("SCLK_L", ("U_CLK", "3")); c.connect("SCLK_R", ("U_CLK", "6"))
    c.connect("CS_N_IN", ("U_CLK", "9"), ("U_CLK", "12")); c.connect("CS_L", ("U_CLK", "8")); c.connect("CS_R", ("U_CLK", "11"))
    c.passive("C_CLK", "c0402", "B", "clk", "+3V3A", "GND")

    # 16 dual channel slices (32 total channels): OPA2810 + TS5A23159 (+20/+40 dB TGC) + 2x ADS7046
    for pair in range(16):
        lna = f"U{100 + pair}"
        sw = f"U{200 + pair}"
        c.add(lna, "soic8", "F", f"ch{pair}")
        c.connect("+5VA", (lna, "8")); c.connect("GND", (lna, "4"))
        c.passive(f"C{100 + pair}", "c0402", "F", f"ch{pair}", "+5VA", "GND")
        c.add(sw, "vssop10", "F", f"ch{pair}")
        c.connect("+3V3A", (sw, "10")); c.connect("GND", (sw, "5"))
        c.connect("GAIN_SEL", (sw, "4"), (sw, "6"))
        for sub in range(2):
            ch = pair * 2 + sub
            inp, inn, out = (("3", "2", "1"), ("5", "6", "7"))[sub]
            com, no_p, nc_p = (("1", "2", "3"), ("9", "8", "7"))[sub]
            c.passive(f"R{100 + ch}", "r0402", "F", f"ch{pair}", f"PVDF{ch}", "VCM")  # 1M PVDF DC bias
            c.connect(f"PVDF{ch}", (lna, inp))
            c.connect(f"FB{ch}", (lna, inn), (sw, com))
            c.connect(f"AO{ch}", (lna, out))
            c.passive(f"R{200 + ch}", "r0402", "F", f"ch{pair}", f"AO{ch}", f"FB{ch}")  # Rf
            c.passive(f"R{300 + ch}", "r0402", "F", f"ch{pair}", (sw, no_p) if False else f"RG20_{ch}", "VCM")
            c.connect(f"RG20_{ch}", (sw, no_p))
            c.passive(f"R{400 + ch}", "r0402", "F", f"ch{pair}", f"RG40_{ch}", "VCM")
            c.connect(f"RG40_{ch}", (sw, nc_p))
            # Anti-alias RC + ADS7046IRUGR on B.Cu directly under LNA
            c.passive(f"R{500 + ch}", "r0402", "B", f"adc{pair}", f"AO{ch}", f"AIN{ch}")
            c.passive(f"C{200 + ch}", "c0402", "B", f"adc{pair}", f"AIN{ch}", "GND")
            adc = f"U{300 + ch}"
            c.add(adc, "x2qfn8_15x15", "B", f"adc{pair}")
            c.connect("+3V3A", (adc, "1"), (adc, "8"))          # AVDD, DVDD
            c.connect("GND", (adc, "2"), (adc, "4"))            # GND
            c.connect(f"AIN{ch}", (adc, "3"))                   # AINP
            c.connect("CS_L" if ch < 16 else "CS_R", (adc, "5"))
            c.connect(f"SDO{ch}", (adc, "6"))
            c.connect("SCLK_L" if ch < 16 else "SCLK_R", (adc, "7"))
    return c


def mimo_tx_4ch_circuit() -> Circuit:
    """4x (+1 reserved y=0 Vernier) +-100 V LFM CHIRP TX pulser board w/ >= 1.0 mm HV creepage & PWR-3 OVP/bleed."""
    c = Circuit("mimo-tx-4ch")
    c.add("J_CTRL", "hdr_2x4", "F", "ctrl", fixed=(10.0, TX_H / 2.0, 0))
    c.connect("+12V", ("J_CTRL", "1")); c.connect("GND", ("J_CTRL", "2"))
    c.connect("TX_EN", ("J_CTRL", "3")); c.connect("OVP_FAULT", ("J_CTRL", "4"))
    c.connect("TX_NCO0", ("J_CTRL", "5")); c.connect("TX_NCO1", ("J_CTRL", "6"))
    c.connect("TX_NCO2", ("J_CTRL", "7")); c.connect("TX_NCO3", ("J_CTRL", "8"))
    c.add("J_CTRL2", "hdr_2x4", "F", "ctrl", fixed=(10.0, TX_H / 2.0 + 13.0, 0))
    c.connect("TX_NCO4", ("J_CTRL2", "1")); c.connect("+3V3", ("J_CTRL2", "2"))
    c.connect("+10V_DRV", ("J_CTRL2", "3")); c.connect("GND", ("J_CTRL2", "4"), ("J_CTRL2", "5"), ("J_CTRL2", "6"), ("J_CTRL2", "7"), ("J_CTRL2", "8"))

    # Local 10V gate-drive LDO (SOIC-8 so entire HV TX board supports uniform >= 0.45 mm creepage)
    c.add("U_DRV10", "soic8", "F", "pwr")
    c.connect("+12V", ("U_DRV10", "8")); c.connect("GND", ("U_DRV10", "4")); c.connect("TX_EN", ("U_DRV10", "3"))
    c.connect("+10V_DRV", ("U_DRV10", "1"))
    c.passive("C_D10", "c0805", "F", "pwr", "+10V_DRV", "GND")

    c.add("U_HV", "soic8", "F", "hv")
    c.connect("+12V", ("U_HV", "8")); c.connect("GND", ("U_HV", "4")); c.connect("TX_EN", ("U_HV", "3"))
    c.connect("HV_SW", ("U_HV", "1")); c.connect("HV_FB", ("U_HV", "5"))
    c.passive("C_HV_IN", "c1206", "F", "hv", "+12V", "GND")
    c.passive("L_HV", "ind_6x6_hv", "F", "hv", "+12V", "HV_SW")
    c.add("D_HVP", "sod123_hv", "F", "hv"); c.connect("HV_SW", ("D_HVP", "1")); c.connect("HV_POS", ("D_HVP", "2"))
    c.add("D_HVN", "sod123_hv", "F", "hv"); c.connect("HV_NEG", ("D_HVN", "1")); c.connect("HV_SW", ("D_HVN", "2"))
    for k in range(2):
        c.passive(f"C_HVP{k}", "c1812", "F", "hv", "HV_POS", "GND")  # >= 22 uF HV storage bank
        c.passive(f"C_HVN{k}", "c1812", "F", "hv", "HV_NEG", "GND")
    c.add("R_BLDP", "r1206", "B", "hv", fixed=(64.0, 44.0, 0))  # < 5 s bleed (PWR-3)
    c.connect("HV_POS", ("R_BLDP", "1")); c.connect("GND", ("R_BLDP", "2"))
    c.add("R_BLDN", "r1206", "B", "hv", fixed=(84.0, 44.0, 0))
    c.connect("HV_NEG", ("R_BLDN", "1")); c.connect("GND", ("R_BLDN", "2"))

    c.add("U_OVP", "soic8", "B", "hv")
    c.connect("+10V_DRV", ("U_OVP", "8")); c.connect("GND", ("U_OVP", "4"))
    c.connect("HV_P_SNS", ("U_OVP", "3")); c.connect("HV_N_SNS", ("U_OVP", "5"))
    c.connect("OVP_FAULT", ("U_OVP", "1"), ("U_OVP", "7"))
    c.passive("R_OVP1", "r1206", "B", "hv", "HV_POS", "HV_P_SNS")
    c.passive("R_OVP2", "r0805", "B", "hv", "HV_P_SNS", "GND")
    c.passive("R_OVN1", "r1206", "B", "hv", "HV_NEG", "HV_N_SNS")
    c.passive("R_OVN2", "r0805", "B", "hv", "HV_N_SNS", "GND")

    # 5x TX pulser channels (4 corner active + 1 reserved y=0 Vernier): MD1213 + TC6320 + JST-XH HV header
    tx_xs = (26.0, 42.0, 58.0, 74.0, 90.0)
    for ch, x_pos in enumerate(tx_xs):
        drv = f"U_MD{ch}"
        fet = f"Q_TC{ch}"
        hdr = f"J_TX{ch}"
        c.add(drv, "qfn12_4x4", "F", f"tx{ch}")
        c.connect("+10V_DRV", (drv, "1"), (drv, "2")); c.connect("GND", (drv, "3"), (drv, "4"), (drv, "EP"))
        c.connect(f"TX_NCO{ch}", (drv, "5"), (drv, "6")); c.connect("TX_EN", (drv, "7"))
        c.connect(f"G_P{ch}", (drv, "10")); c.connect(f"G_N{ch}", (drv, "11"))
        c.passive(f"C_MD{ch}", "c0805", "F", f"tx{ch}", "+10V_DRV", "GND")
        c.add(fet, "soic8", "F", f"tx{ch}")
        c.connect(f"G_N{ch}", (fet, "1")); c.connect("HV_NEG", (fet, "2"))
        c.connect(f"G_P{ch}", (fet, "3")); c.connect("HV_POS", (fet, "4"))
        c.connect(f"MIMO_TX{ch}_HV", (fet, "5"), (fet, "6"), (fet, "7"), (fet, "8"))
        c.add(hdr, "jst_xh_2", "F", f"tx{ch}", fixed=(x_pos, 9.0, 0))
        c.connect(f"MIMO_TX{ch}_HV", (hdr, "1")); c.connect("GND", (hdr, "2"))
    return c


def mimo_carrier_circuit() -> Circuit:
    """ECP5 Colorlight i9 carrier: 2x 50P B2B (64 CMOS SDO) + 48 MHz TCXO + IMU/Mag/NTC + 1000BASE-T PoE."""
    c = Circuit("mimo-carrier")
    c.add("J_I9", "sodimm_200", "B", "fpga", fixed=(CAR_W / 2.0 + 4.0, 20.0, 0))
    c.add("J_RXL", "b2b_50", "F", "rx", fixed=(27.5, 62.0, 90))
    c.add("J_RXR", "b2b_50", "F", "rx", fixed=(76.5, 62.0, 90))
    c.add("J_ETH", "hdr_2x4", "B", "eth", fixed=(11.0, 26.0, 0))
    c.add("J_TX", "hdr_2x4", "F", "tx", fixed=(11.0, 48.0, 0))
    c.add("J_NTC", "jst_sh_2", "F", "sens", fixed=(11.0, 74.0, 0))
    c.add("J_FOIL", "jst_sh_2", "F", "sens", fixed=(22.0, 74.0, 0))

    # Connect 64 plain CMOS SDO lines (32 left + 32 right) + shared SCLK, CS_N, GAIN_SEL directly to ECP5 SODIMM
    for side_i, (jref, pfx, base_pin) in enumerate((("J_RXL", "L", 1), ("J_RXR", "R", 71))):
        for ch in range(32):
            net = f"SDO_{pfx}{ch}"
            c.connect(net, (jref, str(ch + 1)), ("J_I9", str(base_pin + ch * 2)))
        c.connect("SCLK_2M4", (jref, "33")); c.connect("CS_N_2M4", (jref, "34"))
        c.connect("GAIN_SEL", (jref, "35")); c.connect("CAL", (jref, "36"))
        c.connect("+5V_SYS", (jref, "37"), (jref, "38")); c.connect("+3V3_SYS", (jref, "39"), (jref, "40"))
        for p in range(41, 51):
            c.connect("GND", (jref, str(p)))

    c.connect("SCLK_2M4", ("J_I9", "140")); c.connect("CS_N_2M4", ("J_I9", "142"))
    c.connect("GAIN_SEL", ("J_I9", "144")); c.connect("CAL", ("J_I9", "146"))
    c.connect("CLK_48M", ("J_I9", "148"))
    c.connect("+5V_SYS", ("J_I9", "190"), ("J_I9", "192")); c.connect("+3V3_SYS", ("J_I9", "194"), ("J_I9", "196"))
    c.connect("GND", ("J_I9", "198"), ("J_I9", "200"), ("J_I9", "MP1"), ("J_I9", "MP2"))

    # TX control bus -> J_TX
    c.connect("+12V_POE", ("J_TX", "1")); c.connect("GND", ("J_TX", "2"))
    for k, net in enumerate(("TX_EN", "OVP_FAULT", "TX_NCO0", "TX_NCO1", "TX_NCO2", "TX_NCO3")):
        c.connect(net, ("J_TX", str(3 + k)), ("J_I9", str(150 + k * 2)))

    # 48.000 MHz coherent TCXO (div20 = 2.400 MSPS -> fs/4 = 600 kHz DDC)
    c.add("Y1", "tcxo_3225", "F", "clk")
    c.connect("+3V3_SYS", ("Y1", "4"), ("Y1", "1")); c.connect("GND", ("Y1", "2")); c.connect("CLK_48M", ("Y1", "3"))
    c.passive("C_Y1", "c0402", "F", "clk", "+3V3_SYS", "GND")

    # Sensors: ICM-42688-P IMU, MMC5983MA compass, HDC2080 leak/temp, water NTC & submersion foil
    c.add("U_IMU", "lga14_25x3", "F", "sens")
    c.connect("+3V3_SYS", ("U_IMU", "8"), ("U_IMU", "13")); c.connect("GND", ("U_IMU", "6"), ("U_IMU", "7"))
    c.connect("I2C_SDA", ("U_IMU", "14")); c.connect("I2C_SCL", ("U_IMU", "1"))
    c.add("U_MAG", "lga16_3x3", "F", "sens")
    c.connect("+3V3_SYS", ("U_MAG", "1"), ("U_MAG", "14")); c.connect("GND", ("U_MAG", "7"), ("U_MAG", "8"))
    c.connect("I2C_SDA", ("U_MAG", "16")); c.connect("I2C_SCL", ("U_MAG", "2"))
    c.add("U_HDC", "wson6_3x3", "F", "sens")
    c.connect("+3V3_SYS", ("U_HDC", "5")); c.connect("GND", ("U_HDC", "2"))
    c.connect("I2C_SDA", ("U_HDC", "1")); c.connect("I2C_SCL", ("U_HDC", "6"))
    c.connect("I2C_SDA", ("J_I9", "164")); c.connect("I2C_SCL", ("J_I9", "166"))
    c.passive("R_SDA", "r0402", "F", "sens", "+3V3_SYS", "I2C_SDA")
    c.passive("R_SCL", "r0402", "F", "sens", "+3V3_SYS", "I2C_SCL")
    c.connect("NTC_SNS", ("J_NTC", "1"), ("J_I9", "168")); c.connect("GND", ("J_NTC", "2"))
    c.connect("FOIL_SNS", ("J_FOIL", "1"), ("J_I9", "170")); c.connect("GND", ("J_FOIL", "2"))

    # 1000BASE-T passive PoE magnetics + 2x LMR14030 synced bucks (+5V & +3.3V)
    c.add("T1", "eth_xfmr_24", "F", "eth")
    for idx, ((jp, jn), (tp, tn), ct, (pp, pn)) in enumerate((
        (("1", "2"), ("24", "23"), "22", ("1", "2")),
        (("3", "4"), ("21", "20"), "19", ("4", "5")),
        (("5", "6"), ("18", "17"), "16", ("7", "8")),
        (("7", "8"), ("15", "14"), "13", ("10", "11")),
    )):
        c.connect(f"ETH_C{idx}P", ("J_ETH", jp), ("T1", tp)); c.connect(f"ETH_C{idx}N", ("J_ETH", jn), ("T1", tn))
        c.connect(f"PHY_D{idx}P", ("T1", pp), ("J_I9", str(172 + idx * 4)))
        c.connect(f"PHY_D{idx}N", ("T1", pn), ("J_I9", str(174 + idx * 4)))
        if idx == 2:
            c.connect("+12V_POE", ("T1", ct))
        elif idx == 3:
            c.connect("GND", ("T1", ct))

    for rail, uref, lref, cref in (("+5V_SYS", "U_BK5", "L_BK5", "C_BK5"), ("+3V3_SYS", "U_BK3", "L_BK3", "C_BK3")):
        c.add(uref, "soic8_ep", "F", "pwr")
        c.connect("+12V_POE", (uref, "2"), (uref, "3")); c.connect("GND", (uref, "7"), (uref, "EP"))
        c.connect(f"{uref}_SW", (uref, "8")); c.connect(rail, (uref, "5"))
        c.passive(lref, "ind_4x4", "F", "pwr", f"{uref}_SW", rail)
        c.passive(cref, "c1206", "F", "pwr", rail, "GND")
    c.add("D_TVS", "smb", "F", "pwr"); c.connect("+12V_POE", ("D_TVS", "1")); c.connect("GND", ("D_TVS", "2"))
    return c


def place_board_cpsat(c: Circuit, bw: float, bh: float, keep: dict, targets: dict, pad_ic: float = 0.45) -> tuple:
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
                    m_ = pad_ic if s == side else 0.30
                    boxes.append((cx - w_ / 2 - m_, cy - h_ / 2 - m_, cx + w_ / 2 + m_, cy + h_ / 2 + m_))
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
        sol = cp_model.CpSolver(); sol.parameters.max_time_in_seconds, sol.parameters.random_seed = 20.0, 42
        st = sol.solve(m)
        assert st in (cp_model.OPTIMAL, cp_model.FEASIBLE), f"{c.name} {tag} CP-SAT infeasible"
        out = dict(base)
        for ref, (vcx, vcy, side) in vs.items():
            out[ref] = (round(sol.value(vcx) / (2 * scale), 3), round(sol.value(vcy) / (2 * scale), 3), 0, side)
        return out

    p1 = _solve_stage(s1_refs, fixed, "s1", pad_ic, targets)
    # Build passive targets from connected already-placed ICs
    p_tgts = {}
    for ref in s2_refs:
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
    p2 = _solve_stage(s2_refs, p1, "s2", 0.25, p_tgts)
    return c, p2, []


def hole_keepouts(holes: tuple) -> dict:
    boxes = [Rect(x - 3.2, y - 3.2, x + 3.2, y + 3.2) for x, y, _ in holes]
    return {"F": boxes, "B": boxes}


RX_HOLES = ((3.0, 3.0, 2.7), (RX_W - 3.0, 3.0, 2.7), (3.0, RX_H - 3.0, 2.7), (RX_W - 3.0, RX_H - 3.0, 2.7))
TX_HOLES = ((4.0, 4.0, 2.7), (TX_W - 4.0, 4.0, 2.7), (4.0, TX_H - 4.0, 2.7), (TX_W - 4.0, TX_H - 4.0, 2.7))
CAR_HOLES = ((4.0, 4.0, 2.7), (CAR_W - 4.0, 4.0, 2.7), (4.0, CAR_H - 4.0, 2.7), (CAR_W - 4.0, CAR_H - 4.0, 2.7))


def place_mimo_rx_32() -> tuple:
    c = mimo_rx_32_circuit()
    tgts = {"U_LDO5": (11.0, 62.5), "U_LDO3": (41.0, 62.5), "U_VCM": (11.0, 9.5), "U_CLK": (26.0, 56.0)}
    for pair in range(16):
        col, row = pair % 4, pair // 4
        x, y = 9.2 + col * 11.2, 17.5 + row * 11.2
        tgts[f"U{100 + pair}"] = (x, y)
        tgts[f"U{200 + pair}"] = (x + 5.0, y)
        tgts[f"U{300 + pair * 2}"] = (x - 1.6, y)
        tgts[f"U{300 + pair * 2 + 1}"] = (x + 1.6, y)
    return place_board_cpsat(c, RX_W, RX_H, hole_keepouts(RX_HOLES), tgts, pad_ic=0.40)


def place_mimo_tx_4ch() -> tuple:
    c = mimo_tx_4ch_circuit()
    tgts = {"U_DRV10": (14.0, 14.0), "U_HV": (26.0, 44.0), "U_OVP": (44.0, 44.0)}
    for ch, x in enumerate((26.0, 42.0, 58.0, 74.0, 90.0)):
        tgts[f"U_MD{ch}"] = (x, 28.0)
        tgts[f"Q_TC{ch}"] = (x, 18.0)
    return place_board_cpsat(c, TX_W, TX_H, hole_keepouts(TX_HOLES), tgts, pad_ic=0.90)


def place_mimo_carrier() -> tuple:
    c = mimo_carrier_circuit()
    tgts = {
        "Y1": (52.0, 42.0), "U_IMU": (38.0, 76.0), "U_MAG": (48.0, 76.0), "U_HDC": (58.0, 76.0),
        "T1": (26.0, 26.0), "U_BK5": (88.0, 24.0), "U_BK3": (88.0, 40.0),
    }
    return place_board_cpsat(c, CAR_W, CAR_H, hole_keepouts(CAR_HOLES), tgts, pad_ic=0.55)
