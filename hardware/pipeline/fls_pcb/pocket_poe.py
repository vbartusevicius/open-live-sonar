"""Ultra-slim plug-and-play 4S 706090 (74 Wh) 4-layer pocket-poe PCB (70 x 48 x 6.0 mm, sharp square corners; ADR-0038).

Zero-solder battery & USB-C integration:
  - J2A..J2D (4x JST-PH 2.0 mm): plug 4 off-the-shelf 706090 pouches directly in series (Pin 1=+ Red, Pin 2=- Black)
  - Onboard 4S passive cell balancer: 4x HYCON HY2213-BB3A (4.20V +-25mV) + 4x AO3400A + 4x 62R + 4x B5819W bypass
  - J1 (JST-PH 6P): mates to waterproof IP67 panel-mount USB-C 6-wire pigtail (VBUS, GND, CC1, CC2, D+, D-)
  - TI BQ25798RQMR (3.6-24V buck-boost + NVDC) + WCH CH224K: charges from 5V wall charger OR 20V PD powerbank
  - J6/J7 (2x4 2.0 mm T568B headers) + J8 (FTP shield drain GND pad) + 2 edge RGB LEDs aligned to lid light pipes.
"""

import os
from ortools.sat.python import cp_model

from .circuit import Circuit
from .footprints import PARTS
from .layout import Rect
from .orient_passives import (
    add_4orient_passive_vars, is_symmetric_2pin, orientation_from_flags,
    pad_xy, shared_parent_targets, uncross_passives,
)
from .part_catalog import LIB, PartSpec

POCKET_W, POCKET_H, POCKET_CR = 70.0, 48.0, 0.0
POCKET_HOLES = ((3.5, 3.5, 2.7), (66.5, 3.5, 2.7), (3.5, 44.5, 2.7), (66.5, 44.5, 2.7))
LED_POSITIONS = ((29.0, 4.5), (39.0, 4.5))      # 2 big 5050 RGB LEDs on B.Cu facing UP into 0.4mm translucent lid windows

POCKET_LIB = {
    "CH224K": PartSpec("USB-C PD 3.0 5-20V Auto-Fallback Sink ESSOP-10", "CH224K", "WCH",
                       "C970725", "LCSC-C970725", "LCSC-C970725", "LCSC-C970725"),
    "JST_PH_6": PartSpec("6P 2.0mm JST-PH THT Header (IP67 USB-C 6-wire pigtail)", "B6B-PH-K-S(LF)(SN)", "JST",
                         "C131341", "306-B6BPHKSLFSN", "455-1708-ND", "B6B-PH-K-S"),
    "JST_PH_2": PartSpec("2P 2.0mm JST-PH THT Header (706090 battery cell plug)", "B2B-PH-K-S(LF)(SN)", "JST",
                         "C131337", "306-B2BPHKSLFSN", "455-1704-ND", "B2B-PH-K-S"),
    "SHLD_PAD": PartSpec("Cat6 FTP Shield Drain Wire Solder Pad (GND)", "SHLD-THT-1P", "Generic",
                         "C192576", "710-62000821121", "62000821121-ND", "ZL320-2X4P"),
    "BQ25798": PartSpec("3.6-24V 1-4S 5A Integrated Buck-Boost Charger w/ NVDC & NTC VQFN-29", "BQ25798RQMR",
                        "Texas Instruments", "C5350697", "595-BQ25798RQMR", "296-BQ25798RQMRCT-ND", "BQ25798RQMR"),
    "HY2213": PartSpec("4.20V +-25mV 1-Cell Li-Ion Balance IC SOT-23-6", "HY2213-BB3A", "HYCON",
                       "C113632", "LCSC-C113632", "LCSC-C113632", "LCSC-C113632"),
    "AO3400A": PartSpec("30V 5.7A 26mR N-Ch MOSFET SOT-23-3", "AO3400A", "Alpha & Omega",
                        "C20917", "512-AO3400A", "785-1000-1-ND", "AO3400A"),
    "AO3401A": PartSpec("-30V -4.0A 45mR P-Ch UVLO Cutoff MOSFET SOT-23-3", "AO3401A", "Alpha & Omega",
                        "C15127", "512-AO3401A", "785-1001-1-ND", "AO3401A"),
    "SRV05_4": PartSpec("5V 0.5pF 4-Ch 1000BASE-T ESD/Surge Array SOT-23-6", "SRV05-4", "ON Semiconductor",
                        "C7440136", "863-SRV05-4MR6T1G", "SRV05-4MR6T1GOSCT-ND", "SRV05-4-P-T7"),
    "RGB_5050": PartSpec("5.0x5.0mm 6-Pin J-Lead RGB LED (1=B-,2=R-,3=G-,4=G+,5=R+,6=B+)", "XL-5050RGBC",
                         "XINGLIGHT", "C2843868", "941-CLV6AFKBCK1F1", "CLV6A-FKB-CK1F1G1BB7R4S3CT-ND", "XL-5050RGBC"),
    "SS56": PartSpec("60V 5A Schottky Catch Diode SMB", "SS56", "MDD",
                     "C22452", "821-SS56", "SS56-TPMSCT-ND", "SS56-DIO"),
    "PTC_3A": PartSpec("3.0A 24V 1812 Resettable PTC Polyfuse", "1812L300/24GR", "Littelfuse",
                       "C20627123", "652-MF-MSMF300/24X-2", "MF-MSMF300/24X-2CT-ND", "MF-MSMF300/24X"),
    "PTC_1A5": PartSpec("1.5A 33V 1812 Resettable PTC Polyfuse", "1812L150/33GR", "Littelfuse",
                        "C18198333", "652-MF-MSMF150/24X-2", "MF-MSMF150/24X-2CT-ND", "MF-MSMF150/24X"),
    "R_62R_1206": PartSpec("62R +-1% 200V 250mW 1206 Cell Balance Bleed", "1206W4F620JT5E", "UNI-ROYAL",
                           "C17971", "603-RC1206FR-0762RL", "311-62.0FRCT-ND", "RC1206FR-0762RL"),
    "R_100K_0805": PartSpec("100kR +-1% 150V 0805", "0805W8F1003T5E", "UNI-ROYAL",
                            "C149504", "603-RC0805FR-07100KL", "311-100KCRCT-ND", "0805W8F1003T5E"),
    "R_57K6_0805": PartSpec("57.6kR +-1% 150V 0805", "RC0805FR-0757K6L", "Yageo",
                            "C163405", "603-RC0805FR-0757K6L", "311-57.6KCRCT-ND", "0805W8F5762T5E"),
    "R_56K_0805": PartSpec("56.0kR +-1% 150V 0805", "0805W8F5602T5E", "UNI-ROYAL",
                           "C17756", "603-RC0805FR-0756KL", "311-56.0KCRCT-ND", "0805W8F5602T5E"),
    "R_43K_0805": PartSpec("43.0kR +-1% 150V 0805", "0805W8F4302T5E", "UNI-ROYAL",
                           "C17695", "603-RC0805FR-0743KL", "311-43.0KCRCT-ND", "0805W8F4302T5E"),
    "R_36K_0805": PartSpec("36.0kR +-1% 150V 0805 (11.5V Hard UVLO)", "0805W8F3602T5E", "UNI-ROYAL",
                           "C4360", "603-RC0805FR-0736KL", "311-36.0KCRCT-ND", "0805W8F3602T5E"),
    "R_27K_0805": PartSpec("27.0kR +-1% 150V 0805 (BQ25798 4S PROG)", "0805W8F2702T5E", "UNI-ROYAL",
                           "C17593", "603-RC0805FR-0727KL", "311-27.0KCRCT-ND", "0805W8F2702T5E"),
    "R_10K_0805": PartSpec("10.0kR +-1% 150V 0805", "0805W8F1002T5E", "UNI-ROYAL",
                           "C17414", "603-RC0805FR-0710KL", "311-10.0KCRCT-ND", "0805W8F1002T5E"),
    "R_7K5_0805": PartSpec("7.50kR +-1% 150V 0805", "0805W8F7501T5E", "UNI-ROYAL",
                           "C17807", "603-RC0805FR-077K5L", "311-7.50KCRCT-ND", "0805W8F7501T5E"),
    "R_2K2_0805": PartSpec("2.20kR +-1% 150V 0805", "0805W8F2201T5E", "UNI-ROYAL",
                           "C17520", "603-RC0805FR-072K2L", "311-2.20KCRCT-ND", "0805W8F2201T5E"),
    "R_1K_0805": PartSpec("1.00kR +-1% 150V 0805", "0805W8F1001T5E", "UNI-ROYAL",
                          "C17513", "603-RC0805FR-071KL", "311-1.00KCRCT-ND", "0805W8F1001T5E"),
    "R_75R_0805": PartSpec("75R +-1% 150V 0805", "0805W8F750JT5E", "UNI-ROYAL",
                           "C17820", "603-RC0805FR-0775RL", "311-75.0CRCT-ND", "0805W8F750JT5E"),
    "C_100N_0805": PartSpec("100nF +-10% 50V X7R 0805", "CC0805KRX7R9BB104", "Yageo",
                            "C49678", "603-CC0805KRX7R9BB10", "311-1140-1-ND", "CC0805KRX7R9BB104"),
    "C_22N_0805": PartSpec("22nF +-10% 50V X7R 0805", "CL21B223KBANNNC", "Samsung",
                           "C1729", "603-CC0805KRX7R9BB22", "311-1137-1-ND", "CC0805KRX7R9BB223"),
    "C_1U_0805": PartSpec("1.0uF +-10% 50V X7R 0805", "CL21B105KBFNNNE", "Samsung",
                          "C28323", "187-CL21B105KBFNNNE", "1276-1066-1-ND", "CL21B105KBFNNNE"),
    "R_0R15": PartSpec("0.15R +-1% 50V 1206 PoE Shunt", "1206W4F150LT5E", "UNI-ROYAL",
                       "C37936", "603-RL1206FR-070R15L", "311-0.15FRCT-ND", "RL1206FR-070R15L"),
    "C_22U_35V": PartSpec("22uF +-10% 35V X5R 1206", "CL31A226KAHNNNE", "Samsung",
                          "C12891", "187-CL31A226KAHNNNE", "1276-2909-1-ND", "CL31A226KAHNNNE"),
    "IND_10U": PartSpec("10uH +-20% 4.5A Low-Profile Inductor 6x6x4.5mm", "SWPA6045S100MT", "Sunlord",
                        "", "652-SRP6050TA-100M", "SRP6050TA-100MCT-ND", "SRP6050TA-100M"),
}


def resolve_pocket_part(ref: str, kind: str) -> PartSpec:
    exact = {
        "J1": POCKET_LIB["JST_PH_6"], "J3": LIB["JST_SH_2"], "J4": LIB["JST_XH_2_THT"], "J5": LIB["JST_XH_2_THT"],
        "J6": LIB["HDR_2X4_THT"], "J7": LIB["HDR_2X4_THT"], "J8": POCKET_LIB["SHLD_PAD"],
        "J2A": POCKET_LIB["JST_PH_2"], "J2B": POCKET_LIB["JST_PH_2"],
        "J2C": POCKET_LIB["JST_PH_2"], "J2D": POCKET_LIB["JST_PH_2"],
        "U2": LIB["LMR14030"], "U3": LIB["COMP_OVP"], "U4": LIB["REF3025"],
        "U5": POCKET_LIB["CH224K"], "U6": POCKET_LIB["BQ25798"],
        "U7": POCKET_LIB["HY2213"], "U8": POCKET_LIB["HY2213"],
        "U9": POCKET_LIB["HY2213"], "U10": POCKET_LIB["HY2213"],
        "Q4": POCKET_LIB["AO3400A"], "Q5": POCKET_LIB["AO3400A"],
        "Q6": POCKET_LIB["AO3400A"], "Q7": POCKET_LIB["AO3400A"],
        "Q8": POCKET_LIB["AO3400A"], "Q9": POCKET_LIB["AO3401A"],
        "T1": LIB["ETH_XFMR"],
        "D4": LIB["SMBJ28A"], "D5": POCKET_LIB["SS56"],
        "D10": POCKET_LIB["SRV05_4"], "D11": POCKET_LIB["SRV05_4"],
        "D12": LIB["B5819W"], "D13": LIB["B5819W"], "D14": LIB["B5819W"], "D15": LIB["B5819W"],
        "LED1": POCKET_LIB["RGB_5050"], "LED2": POCKET_LIB["RGB_5050"],
        "F1": POCKET_LIB["PTC_3A"], "F2": POCKET_LIB["PTC_1A5"],
        "L1": LIB["IND_2U2"], "L2": POCKET_LIB["IND_10U"], "L3": LIB["IND_2U2"],
        "R4": POCKET_LIB["R_100K_0805"], "R5": POCKET_LIB["R_57K6_0805"], "R6": POCKET_LIB["R_10K_0805"],
        "R10": POCKET_LIB["R_75R_0805"], "R11": POCKET_LIB["R_75R_0805"],
        "R12": POCKET_LIB["R_43K_0805"], "R13": POCKET_LIB["R_10K_0805"],
        "R14": POCKET_LIB["R_1K_0805"], "R15": POCKET_LIB["R_2K2_0805"],
        "R16": POCKET_LIB["R_1K_0805"], "R17": POCKET_LIB["R_2K2_0805"],
        "R18": POCKET_LIB["R_1K_0805"], "R19": POCKET_LIB["R_2K2_0805"],
        "R20": POCKET_LIB["R_0R15"], "R21": POCKET_LIB["R_36K_0805"], "R22": POCKET_LIB["R_10K_0805"],
        "R25": POCKET_LIB["R_1K_0805"], "R26": POCKET_LIB["R_10K_0805"],
        "R30": POCKET_LIB["R_27K_0805"], "R31": POCKET_LIB["R_7K5_0805"], "R32": POCKET_LIB["R_56K_0805"],
        "R33": POCKET_LIB["R_10K_0805"], "R34": POCKET_LIB["R_10K_0805"],
        "R35": POCKET_LIB["R_10K_0805"], "R36": POCKET_LIB["R_10K_0805"],
        "R40": POCKET_LIB["R_62R_1206"], "R41": POCKET_LIB["R_62R_1206"],
        "R42": POCKET_LIB["R_62R_1206"], "R43": POCKET_LIB["R_62R_1206"],
        "R44": POCKET_LIB["R_10K_0805"], "R45": POCKET_LIB["R_10K_0805"], "R46": POCKET_LIB["R_100K_0805"],
        "C1": POCKET_LIB["C_22U_35V"], "C2": POCKET_LIB["C_22U_35V"],
        "C6": POCKET_LIB["C_22U_35V"], "C7": POCKET_LIB["C_22U_35V"],
        "C30": POCKET_LIB["C_22U_35V"], "C31": POCKET_LIB["C_22U_35V"], "C32": POCKET_LIB["C_22U_35V"],
        "C5": POCKET_LIB["C_22N_0805"], "C10": POCKET_LIB["C_1U_0805"], "C12": LIB["C_1N_2KV_1206"],
        "C33": LIB["C_4U7_50V_1206"],
    }
    if ref in exact:
        return exact[ref]
    if ref.startswith("C"):
        return POCKET_LIB["C_100N_0805"]
    raise KeyError(f"Unmapped pocket-poe part {ref} ({kind})")


def pocket_poe_keepouts() -> dict:
    holes = [Rect(x - 2.6, y - 2.6, x + 2.6, y + 2.6, "post") for x, y, _ in POCKET_HOLES]
    return {"F": list(holes), "B": list(holes)}


def pocket_poe_circuit() -> Circuit:
    c = Circuit("pocket-poe")
    # 1. Waterproof IP67 USB-C 6-wire pigtail header (J1 JST-PH 6P: 1=VBUS, 2=GND, 3=CC1, 4=CC2, 5=D+, 6=D-)
    c.add("J1", "jst_ph_6", "F", "pd", fixed=(16.5, 4.0, 0))
    c.connect("VBUS_IN", ("J1", "1")); c.connect("GND", ("J1", "2"))
    c.connect("USB_CC1", ("J1", "3")); c.connect("USB_CC2", ("J1", "4"))
    c.connect("USB_DP", ("J1", "5")); c.connect("USB_DM", ("J1", "6"))
    c.add("U5", "essop10_ep", "B", "pd")
    c.connect("GND", ("U5", "EP")); c.connect("PD_VDD", ("U5", "1"))
    c.connect("USB_DP", ("U5", "4")); c.connect("USB_DM", ("U5", "5"))
    c.connect("USB_CC2", ("U5", "6")); c.connect("USB_CC1", ("U5", "7"))
    c.connect("PD_VSNS", ("U5", "8")); c.connect("PD_PG_N", ("U5", "10"))
    c.passive("R25", "r0805", "B", "pd", "VBUS_IN", "PD_VDD")
    c.passive("C10", "c0805", "B", "pd", "PD_VDD", "GND")
    c.passive("R26", "r0805", "B", "pd", "VBUS_IN", "PD_VSNS")
    c.add("D4", "smb", "F", "pd")
    c.connect("GND", ("D4", "1")); c.connect("VBUS_IN", ("D4", "2"))

    # 2. 4x Plug-in JST-PH 2P 706090 cell sockets (J2A..J2D, Pin 1=+ Red, Pin 2=- Black) in series + onboard 4S balancer!
    #    Series chain: GND -> J2A -> BAT_B1 -> J2B -> BAT_B2 -> J2C -> BAT_B3 -> J2D -> VBAT_4S
    cell_nodes = ("GND", "BAT_B1", "BAT_B2", "BAT_B3", "VBAT_4S")
    for idx, (jref, jy) in enumerate((("J2A", 12.5), ("J2B", 20.0), ("J2C", 27.5), ("J2D", 35.0))):
        lo, hi = cell_nodes[idx], cell_nodes[idx + 1]
        c.add(jref, "jst_ph_2", "F", "bal", fixed=(4.8, jy, 90))
        c.connect(hi, (jref, "1")); c.connect(lo, (jref, "2"))
        # Reverse-bypass Schottky across each 1S PCM socket (protects tripped 1S FET from series reverse bias)
        dref = f"D{12 + idx}"
        c.add(dref, "sod123", "F", "bal")
        c.connect(lo, (dref, "1")); c.connect(hi, (dref, "2"))
        # Onboard HYCON HY2213-BB3A 4.20V +-25mV balancer (B.Cu: 2=VDD, 3=VSS, 6=OUT -> AO3400A Gate + 62R bleed)
        uref, qref, rref = f"U{7 + idx}", f"Q{4 + idx}", f"R{40 + idx}"
        c.add(uref, "sot23_6", "B", "bal")
        c.connect(hi, (uref, "2")); c.connect(lo, (uref, "3")); c.connect(f"BAL_G{idx}", (uref, "6"))
        c.add(qref, "sot23_3", "B", "bal")                              # AO3400A: 1=Gate, 2=Source, 3=Drain
        c.connect(f"BAL_G{idx}", (qref, "1")); c.connect(lo, (qref, "2")); c.connect(f"BAL_D{idx}", (qref, "3"))
        c.passive(rref, "r1206", "F", "bal", hi, f"BAL_D{idx}")         # 62 R -> ~68 mA balance bleed @ 4.20 V

    c.add("J3", "jst_sh_2", "F", "chg", fixed=(12.5, 43.2, 90))         # 10k NTC taped to 706090 pouches (PWR-3)
    c.connect("CHG_TS", ("J3", "1")); c.connect("GND", ("J3", "2"))

    # 3. TI BQ25798RQMR 3.6-24V -> 4S Integrated Buck-Boost Charger w/ NVDC Power Path & 0-45C NTC (VQFN-29, B.Cu)
    c.add("U6", "qfn29_4x4", "B", "chg")
    c.connect("CHG_STAT_N", ("U6", "1"))
    c.connect("VBUS_IN", ("U6", "2"), ("U6", "3"), ("U6", "8"), ("U6", "9"))
    c.connect("CHG_BT1", ("U6", "4")); c.connect("CHG_REGN", ("U6", "5"))
    c.connect("USB_DP", ("U6", "6")); c.connect("USB_DM", ("U6", "7"))
    c.connect("GND", ("U6", "13"), ("U6", "27"))
    c.connect("CHG_SCL", ("U6", "14")); c.connect("CHG_SDA", ("U6", "15"))
    c.connect("CHG_TS", ("U6", "16")); c.connect("CHG_ILIM", ("U6", "17"))
    c.connect("VBAT_4S", ("U6", "18"), ("U6", "22"), ("U6", "23"))
    c.connect("CHG_BT2", ("U6", "19")); c.connect("CHG_PROG", ("U6", "20"))
    c.connect("VSYS_NVDC", ("U6", "25")); c.connect("CHG_SW2", ("U6", "26"))
    c.connect("CHG_SW1", ("U6", "28")); c.connect("CHG_PMID", ("U6", "29"))

    c.passive("L3", "ind_4x4", "F", "chg", "CHG_SW1", "CHG_SW2")
    c.passive("C30", "c1206", "B", "chg", "CHG_PMID", "GND")
    c.passive("C31", "c1206", "B", "chg", "VBAT_4S", "GND")
    c.passive("C32", "c1206", "B", "chg", "VBUS_IN", "GND")
    c.passive("C33", "c1206", "B", "chg", "CHG_REGN", "GND")
    c.passive("C34", "c0805", "B", "chg", "CHG_BT1", "CHG_SW1")
    c.passive("C35", "c0805", "B", "chg", "CHG_BT2", "CHG_SW2")
    c.passive("R30", "r0805", "B", "chg", "CHG_PROG", "GND")
    c.passive("R31", "r0805", "B", "chg", "CHG_REGN", "CHG_TS")
    c.passive("R32", "r0805", "B", "chg", "CHG_TS", "GND")
    c.passive("R33", "r0805", "B", "chg", "CHG_REGN", "CHG_SCL")
    c.passive("R34", "r0805", "B", "chg", "CHG_REGN", "CHG_SDA")
    c.passive("R35", "r0805", "B", "chg", "CHG_REGN", "CHG_ILIM")
    c.passive("R36", "r0805", "B", "chg", "CHG_ILIM", "GND")

    # Master waterproof ON/OFF switch (J4) + Hard 11.50 V (2.88 V/cell) UVLO cutoff P-FET (Q9 AO3401A, protects bare cells!)
    c.passive("F1", "ptc_1812", "F", "in_pwr", "VSYS_NVDC", "VBUS_F")
    c.add("J4", "jst_xh_2", "F", "in_pwr", fixed=(22.0, 43.2, 90))       # IP67 M12 waterproof latching ON/OFF switch
    c.connect("VBUS_F", ("J4", "1")); c.connect("VBUS_PRE", ("J4", "2"))
    # Q9 (AO3401A P-FET: 1=Gate, 2=Source=VBUS_PRE, 3=Drain=VBUS_SW) driven via Q8 (AO3400A) + 10k/10k divider (|Vgs| <= 8.4V)
    c.add("Q9", "sot23_3", "F", "in_pwr")
    c.connect("UVLO_PG", ("Q9", "1")); c.connect("VBUS_PRE", ("Q9", "2")); c.connect("VBUS_SW", ("Q9", "3"))
    c.passive("R44", "r0805", "B", "in_pwr", "VBUS_PRE", "UVLO_PG")      # 10k pull-up turns Q9 OFF when Q8 is OFF
    c.passive("R45", "r0805", "B", "in_pwr", "UVLO_PG", "UVLO_Q8D")      # 10k divider keeps |Vgs| = VBUS/2 (<= 8.4V!)
    c.add("Q8", "sot23_3", "B", "in_pwr")                                # AO3400A: 1=Gate=UVLO_EN, 2=Source=GND, 3=Drain
    c.connect("UVLO_EN", ("Q8", "1")); c.connect("GND", ("Q8", "2")); c.connect("UVLO_Q8D", ("Q8", "3"))
    c.passive("R46", "r0805", "B", "in_pwr", "CHG_REGN", "UVLO_EN")      # 100k pull-up to always-on 5V REGN
    c.passive("C1", "c1206", "B", "in_pwr", "VBUS_SW", "GND")
    c.passive("C2", "c1206", "B", "in_pwr", "VBUS_SW", "GND")
    c.passive("C11", "c0805", "B", "in_pwr", "VBUS_SW", "GND")

    # 4. LMR14030SDDAR 5.07 V / 3.0 A buck for naked Cudy TR3000
    c.add("U2", "soic8_ep", "B", "buck")
    c.connect("B5_BOOT", ("U2", "1")); c.connect("VBUS_SW", ("U2", "2"), ("U2", "3"))
    c.connect("B5_RT", ("U2", "4")); c.connect("B5_FB", ("U2", "5")); c.connect("B5_SS", ("U2", "6"))
    c.connect("GND", ("U2", "7"), ("U2", "EP")); c.connect("B5_SW", ("U2", "8"))
    c.passive("R4", "r0805", "B", "buck", "B5_RT", "GND")
    c.passive("C4", "c0805", "B", "buck", "B5_BOOT", "B5_SW")
    c.passive("C5", "c0805", "B", "buck", "B5_SS", "GND")
    c.add("D5", "smb", "F", "buck")
    c.connect("GND", ("D5", "1")); c.connect("B5_SW", ("D5", "2"))
    c.passive("L1", "ind_4x4", "F", "buck", "B5_SW", "+5V_TR")
    c.passive("C6", "c1206", "B", "buck", "+5V_TR", "GND")
    c.passive("C7", "c1206", "B", "buck", "+5V_TR", "GND")
    c.passive("C8", "c0805", "B", "buck", "+5V_TR", "GND")
    c.passive("R5", "r0805", "B", "buck", "+5V_TR", "B5_FB")
    c.passive("R6", "r0805", "B", "buck", "B5_FB", "GND")
    c.add("J5", "jst_xh_2", "F", "buck", fixed=(52.0, 4.8, 90))
    c.connect("+5V_TR", ("J5", "1")); c.connect("GND", ("J5", "2"))

    # 5. Always-on REGN-powered LM393B/REF3025 monitor: Ch1 = 13.25V low-bat LED2 Red; Ch2 = 11.50V hard UVLO cutoff (Q8/Q9)!
    c.add("U4", "sot23_3", "B", "mon")
    c.connect("CHG_REGN", ("U4", "1")); c.connect("VREF_2V5", ("U4", "2")); c.connect("GND", ("U4", "3"))
    c.passive("C9", "c0805", "B", "mon", "VREF_2V5", "GND")
    c.add("U3", "soic8", "B", "mon")
    c.connect("BAT_LOW_N", ("U3", "1")); c.connect("VREF_2V5", ("U3", "2")); c.connect("VBAT_SNS", ("U3", "3"))
    c.connect("GND", ("U3", "4")); c.connect("UVLO_SNS", ("U3", "5")); c.connect("VREF_2V5", ("U3", "6"))
    c.connect("UVLO_EN", ("U3", "7")); c.connect("CHG_REGN", ("U3", "8"))
    c.passive("R12", "r0805", "B", "mon", "VBAT_4S", "VBAT_SNS")         # 43k/10k -> 2.50 V @ 13.25 V low-bat LED2 Red
    c.passive("R13", "r0805", "B", "mon", "VBAT_SNS", "GND")
    c.passive("R21", "r0805", "B", "mon", "VBAT_4S", "UVLO_SNS")         # 36k/10k -> 2.50 V @ 11.50 V hard UVLO cutoff!
    c.passive("R22", "r0805", "B", "mon", "UVLO_SNS", "GND")

    # 2 Big 5050 RGB LEDs on B.Cu (facing UP through 0.4mm translucent ASA lid windows; XL-5050RGBC: 1=B-,2=R-,3=G-,4=G+,5=R+,6=B+)
    c.add("LED1", "rgb_5050", "B", "mon", fixed=(LED_POSITIONS[0][0], LED_POSITIONS[0][1], 0))
    c.connect("CHG_REGN", ("LED1", "4"), ("LED1", "5"), ("LED1", "6"))
    c.passive("R14", "r0805", "B", "mon", "LED1_R", "CHG_STAT_N")
    c.passive("R15", "r0805", "B", "mon", "LED1_G", "GND")
    c.passive("R16", "r0805", "B", "mon", "LED1_B", "PD_PG_N")
    c.connect("LED1_B", ("LED1", "1")); c.connect("LED1_R", ("LED1", "2")); c.connect("LED1_G", ("LED1", "3"))

    c.add("LED2", "rgb_5050", "B", "mon", fixed=(LED_POSITIONS[1][0], LED_POSITIONS[1][1], 0))
    c.connect("+5V_TR", ("LED2", "4"), ("LED2", "5"), ("LED2", "6"))
    c.passive("R17", "r0805", "B", "mon", "LED2_R", "BAT_LOW_N")        # Red = Low Battery (< 13.25 V)
    c.passive("R18", "r0805", "B", "mon", "LED2_G", "GND")              # Green = Sonar Power + PoE Running
    c.passive("R19", "r0805", "B", "mon", "LED2_B", "PD_PG_N")          # Blue = High-Power PD Active while running
    c.connect("LED2_B", ("LED2", "1")); c.connect("LED2_R", ("LED2", "2")); c.connect("LED2_G", ("LED2", "3"))

    # 6. Low-profile 1000BASE-T Passive Gigabit PoE Injector (J6 -> TR3000 LAN, J7 -> Cat6 FTP + J8 FTP drain GND pad)
    c.add("J6", "hdr_2x4", "F", "eth", fixed=(63.5, 14.5, 0))
    c.add("J7", "hdr_2x4", "F", "eth", fixed=(63.5, 31.0, 0))
    c.add("J8", "shld_pad", "F", "eth", fixed=(63.5, 38.5, 0))          # Cat6 FTP foil drain wire GND bond pad
    c.connect("GND", ("J8", "1"))
    c.add("T1", "eth_xfmr_24", "F", "eth")
    c.add("D10", "sot23_6", "B", "eth"); c.add("D11", "sot23_6", "B", "eth")
    c.connect("GND", ("D10", "2"), ("D11", "2")); c.connect("ESD_VP", ("D10", "5"), ("D11", "5"))
    c.passive("C14", "c0805", "B", "eth", "ESD_VP", "GND")
    for idx, ((jp, jn), (tp, tn), ct, (pp, pn), pct, (ed, ep, en)) in enumerate((
        (("1", "2"), ("24", "23"), "22", ("1", "2"), "3", ("D10", "1", "3")),
        (("3", "4"), ("21", "20"), "19", ("4", "5"), "6", ("D10", "4", "6")),
        (("5", "6"), ("18", "17"), "16", ("7", "8"), "9", ("D11", "1", "3")),
        (("7", "8"), ("15", "14"), "13", ("10", "11"), "12", ("D11", "4", "6")),
    )):
        c.connect(f"TR_D{idx}_P", ("J6", jp), ("T1", pp), (ed, ep))
        c.connect(f"TR_D{idx}_N", ("J6", jn), ("T1", pn), (ed, en))
        c.connect(f"CAT_D{idx}_P", ("J7", jp), ("T1", tp))
        c.connect(f"CAT_D{idx}_N", ("J7", jn), ("T1", tn))
        c.passive(f"C{20 + idx}", "c0805", "B", "eth", f"TR_CT{idx}", "GND")
        c.connect(f"TR_CT{idx}", ("T1", pct))
        if idx < 2:
            c.connect(f"TCT{idx}", ("T1", ct))
            c.passive(f"R{10 + idx}", "r0805", "B", "eth", f"TCT{idx}", "BOB_SMITH")
        elif idx == 2:
            c.connect("POE_PLUS", ("T1", ct))
        else:
            c.connect("GND", ("T1", ct))
    c.passive("C12", "c1206", "B", "eth", "BOB_SMITH", "GND")
    c.passive("F2", "ptc_1812", "F", "eth", "VBUS_SW", "POE_F")
    c.passive("R20", "r1206", "B", "eth", "POE_F", "POE_SH")
    c.passive("L2", "ind_6x6_hv", "F", "eth", "POE_SH", "POE_PLUS")
    c.passive("C13", "c0805", "B", "eth", "POE_PLUS", "GND")
    return c


def place_pocket_poe(c: Circuit) -> tuple:
    """2-stage CP-SAT: Stage 1 ICs/diodes/balancers/magnetics -> Stage 2 4-orient per-pad passives + uncrossing."""
    scale = 5
    u = lambda v: int(round(v * scale))
    keep = pocket_poe_keepouts()
    fixed = {r: (pt.fixed[0], pt.fixed[1], pt.fixed[2], pt.side) for r, pt in c.parts.items() if pt.fixed}
    stage1_refs = [r for r, pt in sorted(c.parts.items()) if r not in fixed and not is_symmetric_2pin(r, pt.kind)]
    stage2_refs = [r for r, pt in sorted(c.parts.items()) if r not in fixed and is_symmetric_2pin(r, pt.kind)]

    targets = {
        "D12": (11.0, 12.5), "D13": (11.0, 20.0), "D14": (11.0, 27.5), "D15": (11.0, 35.0),
        "U7": (11.0, 13.0), "Q4": (15.5, 13.0), "U8": (11.0, 20.0), "Q5": (15.5, 20.0),
        "U9": (11.0, 27.5), "Q6": (15.5, 27.5), "U10": (11.0, 35.0), "Q7": (15.5, 35.0),
        "R40": (17.0, 13.0), "R41": (17.0, 20.0), "R42": (17.0, 27.5), "R43": (17.0, 35.0),
        "D4": (24.0, 12.0), "L3": (25.5, 24.0), "F1": (33.0, 24.0), "D5": (38.0, 15.0),
        "L1": (40.0, 24.0), "F2": (38.0, 34.0), "L2": (40.0, 41.0), "T1": (51.0, 24.0),
        "U5": (23.0, 12.0), "U6": (26.5, 26.0), "U2": (39.5, 22.0),
        "U3": (37.0, 9.5), "U4": (30.5, 9.5), "D10": (52.5, 15.0), "D11": (52.5, 25.0),
    }

    def _add_fixed_obs(model, ix, iy, base_placed: dict, tag: str) -> None:
        for side in ("F", "B"):
            boxes = [(r.x0, r.y0, r.x1, r.y1) for r in keep[side]]
            for ref, (cx, cy, rot, s) in base_placed.items():
                kind = c.parts[ref].kind
                cw, ch = PARTS[kind]["court"]
                w_, h_ = (ch, cw) if rot in (90, 270) else (cw, ch)
                if s == side or PARTS[kind].get("drill"):
                    m_ = (0.75 if kind in ("qfn29_4x4", "soic8", "soic8_ep", "essop10_ep", "sot23_6", "eth_xfmr_24") else 0.40) if s == side else 0.35
                    boxes.append((cx - w_ / 2 - m_, cy - h_ / 2 - m_, cx + w_ / 2 + m_, cy + h_ / 2 + m_))
            for k, (x0, y0, x1, y1) in enumerate(boxes):
                x0_, x1_ = max(0, u(x0)), min(u(POCKET_W), u(x1))
                y0_, y1_ = max(0, u(y0)), min(u(POCKET_H), u(y1))
                if x1_ > x0_ and y1_ > y0_:
                    ix[side].append(model.new_fixed_size_interval_var(x0_, x1_ - x0_, f"{tag}_{side}{k}_x"))
                    iy[side].append(model.new_fixed_size_interval_var(y0_, y1_ - y0_, f"{tag}_{side}{k}_y"))

    m1 = cp_model.CpModel()
    ix1, iy1 = {"F": [], "B": []}, {"F": [], "B": []}
    _add_fixed_obs(m1, ix1, iy1, fixed, "s1")
    v1, obj1 = {}, []
    for ref in stage1_refs:
        pt = c.parts[ref]
        cw0, ch0 = PARTS[pt.kind]["court"]
        pad = 0.75 if pt.kind in ("soic8", "soic8_ep", "qfn29_4x4", "essop10_ep", "sot23_6", "eth_xfmr_24") else 0.35
        iw, ih = u(cw0 + 2 * pad), u(ch0 + 2 * pad)
        vx0 = m1.new_int_var(u(1.0), u(POCKET_W - 1.0) - iw, f"{ref}_x0")
        vy0 = m1.new_int_var(u(1.0), u(POCKET_H - 1.0) - ih, f"{ref}_y0")
        ix1[pt.side].append(m1.new_interval_var(vx0, iw, vx0 + iw, f"{ref}_ix"))
        iy1[pt.side].append(m1.new_interval_var(vy0, ih, vy0 + ih, f"{ref}_iy"))
        vcx2, vcy2 = m1.new_int_var(0, 2 * u(POCKET_W), ""), m1.new_int_var(0, 2 * u(POCKET_H), "")
        m1.add(vcx2 == 2 * vx0 + iw); m1.add(vcy2 == 2 * vy0 + ih)
        v1[ref] = (vcx2, vcy2, pt.side)
        if ref in targets:
            tx, ty = targets[ref]
            dx, dy = m1.new_int_var(0, 2 * u(POCKET_W), ""), m1.new_int_var(0, 2 * u(POCKET_H), "")
            m1.add_abs_equality(dx, vcx2 - 2 * u(tx)); m1.add_abs_equality(dy, vcy2 - 2 * u(ty))
            obj1.append(10 * (dx + dy))
    for side in ("F", "B"):
        m1.add_no_overlap_2d(ix1[side], iy1[side])
    m1.minimize(sum(obj1))
    s1 = cp_model.CpSolver(); s1.parameters.max_time_in_seconds, s1.parameters.random_seed = 20.0, 42
    assert s1.solve(m1) in (cp_model.OPTIMAL, cp_model.FEASIBLE), "pocket-poe Stage 1 infeasible!"
    placed = dict(fixed)
    for ref, (vcx2, vcy2, side) in v1.items():
        placed[ref] = (round(s1.value(vcx2) / (2 * scale), 3), round(s1.value(vcy2) / (2 * scale), 3), 0, side)

    m2 = cp_model.CpModel()
    ix2, iy2 = {"F": [], "B": []}, {"F": [], "B": []}
    _add_fixed_obs(m2, ix2, iy2, placed, "s2")
    pvars, obj2 = {}, []
    max_x2, max_y2 = 2 * u(POCKET_W), 2 * u(POCKET_H)
    for ref in stage2_refs:
        pt = c.parts[ref]
        cw0, ch0 = PARTS[pt.kind]["court"]
        pad = 0.30
        w_h, h_h = u(cw0 + 2 * pad), u(ch0 + 2 * pad)
        is_v = m2.new_bool_var(f"{ref}_v")
        iw = m2.new_int_var(min(w_h, h_h), max(w_h, h_h), f"{ref}_w")
        ih = m2.new_int_var(min(w_h, h_h), max(w_h, h_h), f"{ref}_h")
        m2.add(iw == h_h).only_enforce_if(is_v); m2.add(ih == w_h).only_enforce_if(is_v)
        m2.add(iw == w_h).only_enforce_if(~is_v); m2.add(ih == h_h).only_enforce_if(~is_v)
        vx0 = m2.new_int_var(u(1.0), u(POCKET_W - 1.0), f"{ref}_x0")
        vy0 = m2.new_int_var(u(1.0), u(POCKET_H - 1.0), f"{ref}_y0")
        vx1 = m2.new_int_var(u(1.0), u(POCKET_W - 1.0), f"{ref}_x1")
        vy1 = m2.new_int_var(u(1.0), u(POCKET_H - 1.0), f"{ref}_y1")
        m2.add(vx1 == vx0 + iw); m2.add(vy1 == vy0 + ih)
        ix2[pt.side].append(m2.new_interval_var(vx0, iw, vx1, f"{ref}_ix"))
        iy2[pt.side].append(m2.new_interval_var(vy0, ih, vy1, f"{ref}_iy"))
        vcx2, vcy2 = m2.new_int_var(0, max_x2, ""), m2.new_int_var(0, max_y2, "")
        m2.add(vcx2 == vx0 + vx1); m2.add(vcy2 == vy0 + vy1)
        p1x2, p1y2, p2x2, p2y2, is_f = add_4orient_passive_vars(
            m2, ref, pt.kind, pt.side, vcx2, vcy2, scale, max_x2, max_y2, is_v
        )
        pvars[ref] = (vcx2, vcy2, is_v, is_f, pt.side)

        sh = shared_parent_targets(c, placed, ref, side=pt.side)
        if sh is not None:
            _, t1, t2 = sh
            for pxv, pyv, (tx, ty) in ((p1x2, p1y2, t1), (p2x2, p2y2, t2)):
                dx, dy = m2.new_int_var(0, 2 * max_x2, ""), m2.new_int_var(0, 2 * max_y2, "")
                m2.add_abs_equality(dx, pxv - int(round(2 * scale * tx)))
                m2.add_abs_equality(dy, pyv - int(round(2 * scale * ty)))
                obj2.append(16 * (dx + dy))
        else:
            for pin, net in ((p_, n_) for n_, ps in c.nets.items() for r_, p_ in ps if r_ == ref):
                if net == "GND":
                    continue
                pxv, pyv = (p1x2, p1y2) if pin == "1" else (p2x2, p2y2)
                for r2, pin2 in c.nets[net]:
                    if r2 in placed:
                        cx2, cy2, rot2, s2 = placed[r2]
                        tx, ty = pad_xy(c.parts[r2].kind, cx2, cy2, rot2, s2, pin2)
                        dx, dy = m2.new_int_var(0, 2 * max_x2, ""), m2.new_int_var(0, 2 * max_y2, "")
                        m2.add_abs_equality(dx, pxv - int(round(2 * scale * tx)))
                        m2.add_abs_equality(dy, pyv - int(round(2 * scale * ty)))
                        obj2.append(8 * (dx + dy))
        if ref in targets:
            tx, ty = targets[ref]
            dx, dy = m2.new_int_var(0, max_x2, ""), m2.new_int_var(0, max_y2, "")
            m2.add_abs_equality(dx, vcx2 - 2 * u(tx)); m2.add_abs_equality(dy, vcy2 - 2 * u(ty))
            obj2.append(4 * (dx + dy))

    for side in ("F", "B"):
        m2.add_no_overlap_2d(ix2[side], iy2[side])
    m2.minimize(sum(obj2))
    s2 = cp_model.CpSolver()
    s2.parameters.max_time_in_seconds, s2.parameters.random_seed = 30.0, 42
    s2.parameters.num_search_workers = min(8, os.cpu_count() or 4)
    assert s2.solve(m2) in (cp_model.OPTIMAL, cp_model.FEASIBLE), "pocket-poe Stage 2 infeasible!"
    for ref, (vcx2, vcy2, is_v, is_f, side) in pvars.items():
        rot = orientation_from_flags(s2.value(is_v), s2.value(is_f))
        placed[ref] = (round(s2.value(vcx2) / (2 * scale), 3), round(s2.value(vcy2) / (2 * scale), 3), rot, side)

    uncross_passives(c, placed, keep=keep, board_wh=(POCKET_W, POCKET_H), pad_margin=0.25)
    return c, placed, []
