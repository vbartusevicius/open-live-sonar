"""Exact per-designator schematic catalog for 4x64 FDM-MIMO boards (ADR-0039): zero generic fallback."""

from __future__ import annotations

from .part_catalog import LIB, PartSpec

# Verified MIMO silicon & 0805 passives (live-verified LCSC SKUs + >= 2 distributor SKUs)
MIMO_LIB = {
    "OPA2810": PartSpec("Dual 120MHz 5.7nV/rtHz 5fA FET-Input Op-Amp SOIC-8", "OPA2810IDR", "Texas Instruments",
                        "C1849413", "595-OPA2810IDR", "296-OPA2810IDRCT-ND", "OPA2810IDR"),
    "TS5A23159": PartSpec("Dual SPDT 0.9R Analog Switch (+20/+40dB TGC) VSSOP-10", "TS5A23159DGSR", "Texas Instruments",
                          "C42751", "595-TS5A23159DGSR", "296-17527-1-ND", "TS5A23159DGSR"),
    "ADS7046": PartSpec("12-Bit 3.0MSPS SE SPI SAR ADC X2QFN-8 (zero BGA)", "ADS7046IRUGR", "Texas Instruments",
                        "C543003", "595-ADS7046IRUGR", "296-46894-1-ND", "ADS7046IRUGR"),
    "TC6320": PartSpec("Dual +-200V +-2A N+P HV Ultrasound MOSFET Pair SOIC-8", "TC6320TG-G", "Microchip",
                       "C624992", "579-TC6320TG-G", "TC6320TG-GCT-ND", "TC6320TG-G"),
    # LCSC C55862917 = 8132H-Y48.000MK33DTL (48 MHz 3225 CMOS TCXO); Mouser/DigiKey/TME = Abracon ASTX-H11-48.000MHZ-T
    "TCXO_48M": PartSpec("48.000MHz +-2.5ppm 3.3V CMOS TCXO 3225 (div20=2.40MSPS)", "ASTX-H11-48.000MHZ-T", "Abracon",
                         "C55862917", "815-ASTXH11-48.000T", "535-12054-1-ND", "ASTX-H11-48.000MHZ-T"),
    "LDO_10V_SOIC8": PartSpec("30V 100mA Adj/5V Low-Noise LDO w/ Enable SOIC-8", "LP2951-50DR", "Texas Instruments",
                              "C109380", "595-LP2951-50DR", "296-31677-1-ND", "LP2951-50DR"),
    "R_10K_0805": PartSpec("10.0kR +-1% 150V 0805", "0805W8F1002T5E", "UNI-ROYAL",
                           "C17414", "603-RC0805FR-0710KL", "311-10.0KCRCT-ND", "0805W8F1002T5E"),
    "C_100N_0805": PartSpec("100nF +-10% 50V X7R 0805", "CC0805KRX7R9BB104", "Yageo",
                            "C49678", "603-CC0805KRX7R9BB10", "311-1140-1-ND", "CC0805KRX7R9BB104"),
    "C_1U_0805": PartSpec("1.0uF +-10% 50V X7R 0805", "CL21B105KBFNNNE", "Samsung",
                          "C28323", "187-CL21B105KBFNNNE", "1276-1066-1-ND", "CL21B105KBFNNNE"),
}

_RX_EXACT = {
    "J_PVDF": LIB["B2B_50_REC"],
    "J1": LIB["B2B_50_PLUG"],
    "U_LDO5": LIB["LDO_4V5"],
    "C_L5A": LIB["C_1U_X7R_0402"],
    "C_L5B": LIB["C_1U_X7R_0402"],
    "U_LDO3": LIB["LDO_3V3"],
    "C_L3A": LIB["C_1U_X7R_0402"],
    "C_L3B": LIB["C_1U_X7R_0402"],
    "U_VCM": LIB["OPA320"],
    "R_VCM1": LIB["R_10K_0P1"],
    "R_VCM2": LIB["R_10K_0P1"],
    "C_VCM": LIB["C_1U_X7R_0402"],
    "U_CLK": LIB["LVC125"],
    "C_CLK": LIB["C_100N_X7R"],
}

_TX_EXACT = {
    "J_CTRL": LIB["HDR_2X4_THT"],
    "J_CTRL2": LIB["HDR_2X4_THT"],
    "U_DRV10": MIMO_LIB["LDO_10V_SOIC8"],
    "C_D10": MIMO_LIB["C_1U_0805"],
    "U_HV": LIB["LM5001"],
    "C_HV_IN": LIB["C_4U7_50V_1206"],
    "L_HV": LIB["IND_820U_HV"],
    "D_HVP": LIB["BAV21W"],
    "D_HVN": LIB["BAV21W"],
    "C_HVP0": LIB["C_10U_250V_1812"],
    "C_HVP1": LIB["C_10U_250V_1812"],
    "C_HVN0": LIB["C_10U_250V_1812"],
    "C_HVN1": LIB["C_10U_250V_1812"],
    "R_BLDP": LIB["R_100K_200V"],
    "R_BLDN": LIB["R_100K_200V"],
    "U_OVP": LIB["COMP_OVP"],
    "R_OVP1": LIB["R_220K_200V"],
    "R_OVP2": MIMO_LIB["R_10K_0805"],
    "R_OVN1": LIB["R_220K_200V"],
    "R_OVN2": MIMO_LIB["R_10K_0805"],
}

_CARRIER_EXACT = {
    "J_I9": LIB["SODIMM_200"],
    "J_RXL": LIB["B2B_50_REC"],
    "J_RXR": LIB["B2B_50_REC"],
    "J_ETH": LIB["HDR_2X4_THT"],
    "J_TX": LIB["HDR_2X4_THT"],
    "J_NTC": LIB["JST_SH_2"],
    "J_FOIL": LIB["JST_SH_2"],
    "Y1": MIMO_LIB["TCXO_48M"],
    "C_Y1": LIB["C_100N_X7R"],
    "U_IMU": LIB["ICM42688"],
    "U_MAG": LIB["MMC5983"],
    "U_HDC": LIB["HDC2080"],
    "R_SDA": LIB["R_4K7"],
    "R_SCL": LIB["R_4K7"],
    "T1": LIB["ETH_XFMR"],
    "U_BK5": LIB["LMR14030"],
    "L_BK5": LIB["IND_2U2"],
    "C_BK5": LIB["C_4U7_50V_1206"],
    "U_BK3": LIB["LMR14030"],
    "L_BK3": LIB["IND_2U2"],
    "C_BK3": LIB["C_4U7_50V_1206"],
    "D_TVS": LIB["SMBJ28A"],
}


def resolve_mimo_part(board_name: str, ref: str, kind: str) -> PartSpec:
    """Return exact schematic PartSpec for every designator on mimo-rx-32, mimo-tx-4ch, and mimo-carrier."""
    if board_name == "mimo-rx-32":
        if ref in _RX_EXACT:
            return _RX_EXACT[ref]
        num = int("".join(ch for ch in ref if ch.isdigit()) or -1)
        if ref.startswith("U"):
            if 100 <= num < 116:
                return MIMO_LIB["OPA2810"]
            if 200 <= num < 216:
                return MIMO_LIB["TS5A23159"]
            if 300 <= num < 332:
                return MIMO_LIB["ADS7046"]
        elif ref.startswith("C"):
            if 100 <= num < 116:
                return LIB["C_100N_X7R"]
            if 200 <= num < 232:
                return LIB["C_2N2_C0G"]     # 68R + 2.2 nF C0G -> 1.06 MHz AA filter (400-800 kHz FDM-MIMO)
        elif ref.startswith("R"):
            if 100 <= num < 132:
                return LIB["R_1M"]          # 1.0 M PVDF DC bias resistor
            if 200 <= num < 232:
                return LIB["R_10K"]         # Rf feedback resistor (+20.8 / +40.1 dB TGC)
            if 300 <= num < 332:
                return LIB["R_1K"]          # Rg20 (+20.8 dB near-range step)
            if 400 <= num < 432:
                return LIB["R_100R"]        # Rg40 (+40.1 dB far-range step)
            if 500 <= num < 532:
                return LIB["R_68R"]         # AA series resistor before ADS7046

    elif board_name == "mimo-tx-4ch":
        if ref in _TX_EXACT:
            return _TX_EXACT[ref]
        if ref.startswith("U_MD"):
            return LIB["MD1213"]
        if ref.startswith("C_MD"):
            return MIMO_LIB["C_100N_0805"]
        if ref.startswith("Q_TC"):
            return MIMO_LIB["TC6320"]
        if ref.startswith("J_TX"):
            return LIB["JST_XH_2_THT"]

    elif board_name == "mimo-carrier":
        if ref in _CARRIER_EXACT:
            return _CARRIER_EXACT[ref]

    raise KeyError(f"Unmapped MIMO schematic part {board_name}:{ref} ({kind})")
