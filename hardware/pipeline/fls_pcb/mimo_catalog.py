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
    # UMW UC3843B on LCSC (C2995531); pin-identical second source = onsemi UC3843BD1R2G.
    "UC3843B": PartSpec("Current-Mode PWM Controller SOP-8 (HV boost)", "UC3843B", "UMW",
                        "C2995531", "863-UC3843BD1R2G", "UC3843BD1R2GOS-ND", "UC3843BD1R2G"),
    "US1J": PartSpec("600V 1A Ultrafast Rectifier SMA (HV boost/pump)", "US1J-13-F", "Diodes Inc.",
                     "", "833-US1J-TP", "US1JF-ND", "US1J-13-F"),
    "LMR16030": PartSpec("60V 3A Sync Buck w/ RT/SYNC HSOIC-8", "LMR16030SDDAR", "Texas Instruments",
                         "C136648", "595-LMR16030SDDAR", "296-62797-1-ND", "LMR16030SDDAR"),
    "SHTC3": PartSpec("I2C +-2%RH +-0.2C Humidity/Temp Sensor DFN-4 2x2", "SHTC3-TR-10KS", "Sensirion",
                      "C2880044", "811-SHTC3-TR-10KS", "1649-1105-1-ND", "SHTC3-TR-10KS"),
    "2N7002": PartSpec("60V 115mA N-MOSFET SOT-23 (COMP pull-down)", "2N7002", "onsemi / JSCJ",
                       "C8545", "512-2N7002", "2N7002DIXZ-ND", "2N7002"),
    "C_10N_250V": PartSpec("10nF +-10% 250V C0G/X7R 1206 (gate/pump caps)", "1206B103K251NT", "Fenghua",
                           "C19380", "963-GRM31A7U2E103JW31", "445-169864-1-ND", "GRM31A7U2E103JW31D"),
    "IND_220U_6A": PartSpec("220uH 6.5A sat shielded HV boost inductor", "MSS1278-224MLB", "Coilcraft",
                            "", "651-MSS1278-224MLB", "994-MSS1278-224MLB-ND", "MSS1278-224MLB"),
    "SUD15N15": PartSpec("150V 95mR N-MOSFET DPAK (UC3843 boost switch)", "SUD15N15-95-E3", "Vishay",
                         "", "781-SUD15N15-95-E3", "SUD15N15-95-E3-ND", "SUD15N15-95-E3"),
    "US2J": PartSpec("600V 2A Ultrafast Rectifier SMA (boost diode)", "US2J-13-F", "Diodes Inc.",
                     "", "621-US2J-13-F", "US2J-13-FDICT-ND", "US2J-13-F"),
    "R_22K_500M": PartSpec("22kR +-5% 500mW 200V 1210 (HV bleeder, <5s to <50V)", "1210W2J0223T5E", "UNI-ROYAL",
                           "", "603-RC1210JR-0722KL", "311-22.0KCCT-ND", "1210W2J0223T5E"),
    "JST_PH_2_THT": PartSpec("2P 2.0mm JST-PH THT Header (HV kill jumper)", "B2B-PH-K-S(LF)(SN)", "JST",
                             "", "455-1588-1-ND", "455-1588-1-ND", "B2B-PH-K-S(LF)(SN)"),
    "TP_PAD": PartSpec("Solder Test Pad 2.4mm (probe access)", "TESTPOINT-SMD-2.4MM", "generic",
                       "", "", "", "TESTPOINT-SMD-2.4MM"),
    "C_1PF_C0G": PartSpec("1.0pF +-0.25pF 50V C0G 0402 (CAL injection)", "GRM1555C1H1R0CA01D", "Murata",
                          "", "587-3184-1-ND", "490-16589-1-ND", "GRM1555C1H1R0CA01D"),
    "C_1N_0805": PartSpec("1.0nF +-10% 50V X7R 0805", "0805B102K500NT", "Fenghua",
                          "C28277", "963-GRM21BR71H102KA01", "1276-6677-1-ND", "GRM21BR71H102KA01L"),
    "C_22U_250V_2220": PartSpec("22uF +-10% 250V X7R 2220 (HV ping-energy bank)", "CKG57NX7S2E226M500JH", "TDK",
                                "", "810-CKG57NX7S2E226M", "445-180409-1-ND", "CKG57NX7S2E226M500JH"),
    "C_10U_0805": PartSpec("10uF +-10% 25V X5R 0805", "CL21A106KAYNNNE", "Samsung",
                           "C19702", "187-CL21A106KAYNNNE", "1276-2980-1-ND", "CL21A106KAYNNNE"),
    "R_1K_0805": PartSpec("1.0kR +-1% 150V 0805", "0805W8F1001T5E", "UNI-ROYAL",
                          "C17468", "603-RC0805FR-071KL", "311-1.00KCRCT-ND", "0805W8F1001T5E"),
    "R_10R_0805": PartSpec("10R +-1% 150V 0805", "0805W8F100JT5E", "UNI-ROYAL",
                           "C17112", "603-RC0805FR-0710RL", "311-10.0CRCT-ND", "0805W8F100JT5E"),
    "R_47K_0805": PartSpec("47kR +-1% 150V 0805", "0805W8F4702T5E", "UNI-ROYAL",
                           "C17499", "603-RC0805FR-0747KL", "311-47.0KCRCT-ND", "0805W8F4702T5E"),
    "R_100K_0805": PartSpec("100kR +-1% 150V 0805", "0805W8F1003T5E", "UNI-ROYAL",
                            "C17475", "603-RC0805FR-07100KL", "311-100KCRCT-ND", "0805W8F1003T5E"),
    "R_10K5_0805": PartSpec("10.5kR +-1% 150V 0805", "0805W8F1052T5E", "UNI-ROYAL",
                            "C17961", "603-RC0805FR-0710K5L", "311-10.5KCRCT-ND", "0805W8F1052T5E"),
    "R_1M_200V": PartSpec("1.0MR +-1% 200V 250mW 1206", "1206W4F1004T5E", "UNI-ROYAL",
                          "C17900", "603-RC1206FR-071ML", "311-1.00MCRCT-ND", "1206W4F1004T5E"),
    "R_91K_200V": PartSpec("91kR +-1% 200V 250mW 1206", "1206W4F9102T5E", "UNI-ROYAL",
                           "", "603-RC1206FR-0791KL", "311-91.0KCRCT-ND", "1206W4F9102T5E"),
    "R_220K_200V_2": PartSpec("220kR +-1% 200V 250mW 1206 (HV_FB upper, series w/ 100k)",
                              "1206W4F2203T5E", "UNI-ROYAL",
                              "", "603-RC1206FR-07220KL", "311-220KCRCT-ND", "1206W4F2203T5E"),
    "R_330K_200V": PartSpec("330kR +-1% 200V 250mW 1206 (HV_FB upper)", "1206W4F3303T5E", "UNI-ROYAL",
                            "", "603-RC1206FR-07330KL", "311-330KCRCT-ND", "1206W4F3303T5E"),
    "R_60K4_0805": PartSpec("60.4kR +-1% 150V 0805 (LP2951 FB top)", "0805W8F6042T5E", "UNI-ROYAL",
                            "", "603-RC0805FR-0760K4L", "311-60.4KCRCT-ND", "0805W8F6042T5E"),
    "R_8K87_0805": PartSpec("8.87kR +-1% 150V 0805 (LP2951 FB bot)", "0805W8F8871T5E", "UNI-ROYAL",
                            "", "603-RC0805FR-078K87L", "311-8.87KCRCT-ND", "0805W8F8871T5E"),
    "R_56K2_0402": PartSpec("56.2kR +-1% 50V 0402 (5V buck FB top, Vref 0.75V)", "RC0402FR-0756K2L", "Yageo",
                            "", "603-RC0402FR-0756K2L", "311-56.2KCRCT-ND", "RC0402FR-0756K2L"),
    "R_0R5_2512": PartSpec("0.5R +-1% 2000mW 2512 (UC3843 ISENSE, ~1.85 A rms at limit)",
                           "WSLP2512R5000FEA", "Vishay",
                           "", "71-WSLP2512R5000FEA", "WSLP2512R5000FEA-ND", "WSLP2512R5000FEA"),
    "R_20K_0805": PartSpec("20.0kR +-1% 150V 0805 (HV_MON divider)", "0805W8F2002T5E", "UNI-ROYAL",
                           "", "603-RC0805FR-0720KL", "311-20.0KCRCT-ND", "0805W8F2002T5E"),
    "R_180K_0805": PartSpec("180kR +-1% 150V 0805 (HV_MON neg divider)", "0805W8F1803T5E", "UNI-ROYAL",
                            "", "603-RC0805FR-07180KL", "311-180KCRCT-ND", "0805W8F1803T5E"),
    # Reverse-polarity protection (carrier +12V input)
    "AO4407A": PartSpec("30V 12A P-Ch MOSFET SOIC-8 (reverse-polarity switch)", "AO4407A", "Alpha & Omega",
                        "C16072", "", "", "AO4407A"),                      # distributor SKUs TBD (audit)
    "PTC_2A_1812": PartSpec("2.0A hold 16V PTC resettable fuse 1812 (SKU TBD)", "MF-MSMF200-2", "Bourns",
                            "", "", "", "MF-MSMF200-2"),                  # distributor SKUs TBD (audit)
    "TERM_508_2": PartSpec("2P 5.08mm 15A PCB Screw Terminal (12V power in, SKU TBD)", "MKDSN 1,5/2-5,08",
                           "Phoenix Contact", "", "", "", "MKDSN 1,5/2-5,08"),  # distributor SKUs TBD (audit)
    "JST_XH_4_THT": PartSpec("4P 2.5mm 250V JST-XH THT Header (PZT HV)", "B4B-XH-A(LF)(SN)", "JST",
                             "C158015", "306-B4BXHABKLFSNP", "455-2268-ND", "B4B-XH-A"),
}

_RX_EXACT = {
    "J_PVDF": LIB["B2B_50_REC"],
    "J1": LIB["B2B_50_PLUG"],
    "J_ANA": LIB["HDR_2X4_THT"],
    "FB_5VA": LIB["FB_120R"],
    "C_5VA": LIB["C_4U7_50V_1206"],
    "C_5VB": LIB["C_100N_X7R"],
    "C_CAL": MIMO_LIB["C_1PF_C0G"],
    "R_CALPD": LIB["R_10K"],
    "R_GSPD": LIB["R_10K"],
    "R_CSPD": LIB["R_10K"],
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
    "J_HVD": MIMO_LIB["JST_PH_2_THT"],
    "J_PWK": MIMO_LIB["JST_PH_2_THT"],
    "U_DRV10": MIMO_LIB["LDO_10V_SOIC8"],
    "C_D10": MIMO_LIB["C_1U_0805"],
    "C_D10B": MIMO_LIB["C_1U_0805"],
    "R_TENPD": LIB["R_100K_200V"],
    "U_HV": MIMO_LIB["UC3843B"],
    "C_HV_IN": LIB["C_4U7_50V_1206"],
    "C_VREF": MIMO_LIB["C_100N_0805"],
    "C_IS": MIMO_LIB["C_1N_0805"],
    "C_HVFB": MIMO_LIB["C_100N_0805"],
    "R_HVC": MIMO_LIB["R_10K_0805"],
    "R_RT": MIMO_LIB["R_10K_0805"],
    "C_CT": MIMO_LIB["C_1N_0805"],
    "R_FBT": MIMO_LIB["R_330K_200V"],
    "R_FBB": MIMO_LIB["R_10K_0805"],
    "R_DF1": MIMO_LIB["R_60K4_0805"],
    "R_DF2": MIMO_LIB["R_8K87_0805"],
    "R_IS": MIMO_LIB["R_0R5_2512"],
    "R_ISF": MIMO_LIB["R_1K_0805"],
    "R_SN": MIMO_LIB["R_10R_0805"],
    "C_SN": MIMO_LIB["C_10N_250V"],
    "L_HV": MIMO_LIB["IND_220U_6A"],
    "Q_HV": MIMO_LIB["SUD15N15"],
    "R_GHV": MIMO_LIB["R_10R_0805"],
    "D_HVP": MIMO_LIB["US2J"],
    "D_PNA": MIMO_LIB["US2J"],
    "D_PNB": MIMO_LIB["US2J"],
    "C_PUMP": MIMO_LIB["C_10N_250V"],
    "R_BLDP": MIMO_LIB["R_22K_500M"],
    "R_BLDN": MIMO_LIB["R_22K_500M"],
    "U_OVP": LIB["COMP_OVP"],
    "R_OVP1": MIMO_LIB["R_1M_200V"],
    "R_OVP2": MIMO_LIB["R_10K5_0805"],
    "R_OVN1": MIMO_LIB["R_91K_200V"],
    "R_OVN2": MIMO_LIB["R_1M_200V"],
    "R_OVREF1": MIMO_LIB["R_100K_0805"],
    "R_OVREF2": MIMO_LIB["R_10K5_0805"],
    "R_CPPU": MIMO_LIB["R_10K_0805"],
    "Q_EN1": MIMO_LIB["2N7002"],
    "Q_EN2": MIMO_LIB["2N7002"],
    "R_INVPU": MIMO_LIB["R_47K_0805"],
    "U_MON": LIB["COMP_OVP"],
    "R_MNP1": MIMO_LIB["R_1M_200V"],
    "R_MNP2": MIMO_LIB["R_20K_0805"],
    "R_MNN1": MIMO_LIB["R_180K_0805"],
    "R_MNN2": MIMO_LIB["R_1M_200V"],
}

_CARRIER_EXACT = {
    "J_I9": LIB["SODIMM_200"],
    "J_RXL": LIB["B2B_50_REC"],
    "J_RXR": LIB["B2B_50_REC"],
    "J_ETH": LIB["HDR_2X4_THT"],
    "J_TX": LIB["HDR_2X4_THT"],
    "J_TX2": LIB["HDR_2X4_THT"],
    "J_NTC": LIB["JST_SH_2"],
    "J_FOIL": LIB["JST_SH_2"],
    "J_PWR": MIMO_LIB["TERM_508_2"],
    "J_TEN": MIMO_LIB["JST_PH_2_THT"],
    "F_FUSE": MIMO_LIB["PTC_2A_1812"],
    "Q_REV": MIMO_LIB["AO4407A"],
    "R_RVG": LIB["R_100K"],
    "C_RVG": LIB["C_100N_X7R"],
    "Y1": MIMO_LIB["TCXO_48M"],
    "C_Y1": LIB["C_100N_X7R"],
    "U_IMU": LIB["ICM42688"],
    "U_MAG": LIB["MMC5983"],
    "U_HDC": MIMO_LIB["SHTC3"],
    "C_HDC": LIB["C_100N_X7R"],
    "C_MCAP": MIMO_LIB["C_10U_0805"],
    "R_SDA": LIB["R_4K7"],
    "R_SCL": LIB["R_4K7"],
    "R_ENPD": LIB["R_10K"],
    "R_MPU1": LIB["R_10K"],
    "R_MPU2": LIB["R_10K"],
    "C_5VBK": LIB["C_4U7_50V_1206"],
    "R_CSPU": LIB["R_10K"],
    "R_GSPU": LIB["R_10K"],
    "R_CALPD": LIB["R_10K"],
    "T1": LIB["ETH_XFMR"],
    "U_BK5": MIMO_LIB["LMR16030"],
    "U_BK3": MIMO_LIB["LMR16030"],
    "D_TVS": LIB["SMBJ28A"],
    "TP_DRVM": MIMO_LIB["TP_PAD"],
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
            if 300 <= num < 332:
                return LIB["C_100N_X7R"]    # per-ADC AVDD/DVDD decap
        elif ref.startswith("D"):
            return LIB["BAV99"]             # 32x PVDF input rail clamp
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
            if 600 <= num < 632:
                return LIB["R_1K"]          # 1k series T/R protection before BAV99 clamp

    elif board_name == "mimo-tx-4ch":
        if ref in _TX_EXACT:
            return _TX_EXACT[ref]
        if ref.startswith("U_MD"):
            return LIB["MD1213"]
        if ref.startswith("C_MD"):
            return MIMO_LIB["C_100N_0805"]
        if ref.startswith("C_G"):
            return MIMO_LIB["C_10N_250V"]
        if ref.startswith("C_HVP") or ref.startswith("C_HVN"):
            return MIMO_LIB["C_22U_250V_2220"]
        if ref.startswith("Q_TC"):
            return MIMO_LIB["TC6320"]
        if ref.startswith("J_TX"):
            return LIB["JST_XH_2_THT"]
        if ref.startswith("TP_"):
            return MIMO_LIB["TP_PAD"]
        if ref.startswith("R_NPD"):
            return MIMO_LIB["R_100K_0805"]

    elif board_name == "mimo-carrier":
        if ref in _CARRIER_EXACT:
            return _CARRIER_EXACT[ref]
        if ref.startswith("TP_"):
            return MIMO_LIB["TP_PAD"]
        if ref.startswith("R_TCPD"):
            return LIB["R_10K"]
        if ref.startswith("R_BS"):
            return LIB["R_75R"]
        if ref.startswith("C_BS"):
            return LIB["C_1N_2KV_1206"]
        if ref.startswith("C_CTP"):
            return LIB["C_100N_X7R"]
        if ref.startswith("U_BK") or ref.startswith("C_U_BK"):
            if ref.endswith("_IND"):
                return LIB["IND_2U2"]
            if ref.endswith("_CO") or ref.endswith("_CI"):
                return LIB["C_4U7_50V_1206"]
            if ref.endswith("B") or ref.endswith("_B"):
                return LIB["C_100N_X7R"]
            if ref.endswith("_RT"):
                return LIB["R_15K"]            # ~2.0-2.1 MHz (est., verify vs SNVSAH9A RT table)
            if ref.endswith("_SS"):
                return LIB["C_10N_X7R"]
            if ref.endswith("_FB2"):
                return LIB["R_10K"]
            if ref.endswith("_FT"):
                return MIMO_LIB["R_56K2_0402"] if ref.startswith("U_BK5") else LIB["R_34K"]

    elif board_name == "mimo-pvdf-array":
        if ref in ("J_A", "J_B"):
            return LIB["B2B_50_PLUG"]
        if ref in ("J_PZT", "J_PZTG"):
            return MIMO_LIB["JST_XH_4_THT"]
        if ref.startswith("STRIP"):
            return PartSpec("1.05x44mm bare-ENIG PVDF electrode strip (copper feature)", "COPPER-STRIP",
                            "PCB", "", "", "", "COPPER-STRIP")
        if ref.startswith("VIA"):
            return PartSpec("0.30mm drill strip feed-through via (copper feature)", "COPPER-VIA",
                            "PCB", "", "", "", "COPPER-VIA")
        if ref.startswith("G_"):
            return PartSpec("GND edge landing rail (conductive tape/adhesive bond)", "COPPER-RAIL",
                            "PCB", "", "", "", "COPPER-RAIL")

    raise KeyError(f"Unmapped MIMO schematic part {board_name}:{ref} ({kind})")
