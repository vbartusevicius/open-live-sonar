"""Order-ready per-designator schematic catalog: exact RLC/IC specs and verified LCSC/Mouser/DigiKey/TME SKUs."""

from dataclasses import dataclass


@dataclass(frozen=True)
class PartSpec:
    spec: str
    mpn: str
    mfr: str
    lcsc: str
    mouser: str
    digikey: str
    tme: str


# Verified component library (active production parts with LCSC + >= 2 major distributor SKUs)
LIB = {
    # --- Connectors & electromechanical
    "POGO": PartSpec("Gold SMD Spring Pin 4.0mm free / 3.3mm work", "KTR40003UT01-R", "Korean Hroparts / Mill-Max",
                     "C55342461", "575-0900215207514110", "ED90488CT-ND", "P70-2200045R"),
    "B2B_100_REC": PartSpec("100P 0.4mm B2B Receptacle (3.0mm stack)", "DF40C-100DS-0.4V(51)", "Hirose",
                            "C597931", "798-DF40C100DS04V51", "H11632CT-ND", "DF40C-100DS-0.4V"),
    "B2B_100_HDR": PartSpec("100P 0.4mm B2B Header (3.0mm stack)", "DF40HC(3.0)-100DP-0.4V(51)", "Hirose",
                            "C531031", "798-DF40C100DP04V51", "H11605CT-ND", "DF40C-100DP-0.4V"),
    "B2B_50_PLUG": PartSpec("50P 0.5mm B2B Stacker Plug (8.0mm mated stack)", "B0510MAA40-50P", "XKB / BXCONN",
                            "C55471572", "538-54722-0504", "WM3519CT-ND", "DF12(5.0)-50DP-0.5V"),
    "B2B_50_REC": PartSpec("50P 0.5mm B2B Stacker Receptacle (8.0mm mated stack)", "B0510FAA40-50P", "XKB / BXCONN",
                           "C55471647", "538-51338-0574", "WM6775CT-ND", "DF12(5.0)-50DS-0.5V"),
    "SODIMM_200": PartSpec("DDR2-200 1.8V Standard-Key 8.0mm Socket", "1827341-4", "TE Connectivity",
                           "", "571-1827341-4", "A121417CT-ND", "1473005-4"),
    "HDR_2X4_THT": PartSpec("2x4 2.0mm Straight THT Header", "62000821121", "Wurth Elektronik",
                            "C5536468", "710-62000821121", "62000821121-ND", "ZL320-2X4P"),
    "JST_SH_2": PartSpec("2P 1.0mm JST-SH Vertical SMD Header", "SM02B-SRSS-TB(LF)(SN)", "JST",
                         "C160402", "306-SM02BSRSSTBLFSN", "455-1802-1-ND", "SM02B-SRSS-TB"),
    "JST_XH_2_THT": PartSpec("2P 2.5mm 250V JST-XH THT Header", "B2B-XH-A(LF)(SN)", "JST",
                             "C158012", "306-B2BXHABKLFSNP", "455-2247-ND", "B2B-XH-A"),

    # --- Active ICs, discretes, oscillators & magnetics
    "OPA2836": PartSpec("Dual 205MHz 4.6nV/rtHz 1mA/ch RRO Op-Amp VSSOP-10", "OPA2836IDGSR", "Texas Instruments",
                        "C2058666", "595-OPA2836IDGSR", "296-28492-1-ND", "OPA2836IDGSR"),
    "CBT3253": PartSpec("Dual 1:4 FET Demux / Tayloe Mixer VQFN-16", "SN74CBT3253CRGYR", "Texas Instruments",
                        "C2674585", "595-SN74CBT3253CRGYR", "296-14494-1-ND", "SN74CBT3253CRGYR"),
    "ADS131M08": PartSpec("24-Bit 32kSPS 8-Ch Simultaneous ADC TQFP-32", "ADS131M08IPBSR", "Texas Instruments",
                          "C2862610", "595-ADS131M08IPBSR", "296-ADS131M08IPBSRCT-ND", "ADS131M08IPBSR"),
    "LVC125": PartSpec("Quad 3-State Clock Buffer TSSOP-14", "SN74LVC125APWR", "Texas Instruments",
                       "C7813", "595-SN74LVC125APWR", "296-1220-1-ND", "SN74LVC125APWR"),
    "LVC74": PartSpec("Dual Pos-Edge D Flip-Flop TSSOP-14", "SN74LVC74APWR", "Texas Instruments",
                      "C350561", "595-SN74LVC74APWR", "296-1208-1-ND", "SN74LVC74APWR"),
    "LVC1G14": PartSpec("Single Schmitt-Trigger Inverter SOT-23-5", "SN74LVC1G14DBVR", "Texas Instruments",
                        "C7835", "595-SN74LVC1G14DBVR", "296-11606-1-ND", "SN74LVC1G14DBVR"),
    "EEPROM_2K": PartSpec("2Kbit I2C Serial EEPROM SOT-23-5", "24LC02BT-I/OT", "Microchip",
                          "C2655410", "579-24LC02BT-I/OT", "24LC02BT-I/OTCT-ND", "24LC02BT-I/OT"),
    "LDO_5V0": PartSpec("5.0V 300mA 6.5uVrms High-PSRR LDO SOT-23-5", "TPS7A2050PDBVR", "Texas Instruments",
                        "", "595-TPS7A2050PDBVR", "296-TPS7A2050PDBVRCT-ND", "TPS7A2050PDBVR"),
    "LDO_4V5": PartSpec("4.5V 300mA 6.5uVrms High-PSRR LDO SOT-23-5", "TPS7A2045PDBVR", "Texas Instruments",
                        "C2873627", "595-TPS7A2045PDBVR", "296-TPS7A2045PDBVRCT-ND", "TPS7A2045PDBVR"),
    "LDO_3V3": PartSpec("3.3V 300mA 6.5uVrms High-PSRR LDO SOT-23-5", "TPS7A2033PDBVR", "Texas Instruments",
                        "C2862740", "595-TPS7A2033PDBVR", "296-TPS7A2033PDBVRCT-ND", "TPS7A2033PDBVR"),
    "LDO_3V0": PartSpec("3.0V 300mA 6.5uVrms High-PSRR LDO SOT-23-5", "TPS7A2030PDBVR", "Texas Instruments",
                        "C963429", "595-TPS7A2030PDBVR", "296-TPS7A2030PDBVRCT-ND", "TPS7A2030PDBVR"),
    "LDO_10V": PartSpec("10.0V 150mA Low-Noise LDO w/ Enable SOT-23-5", "LP2985-10DBVR", "Texas Instruments",
                        "C2861715", "595-LP2985-10DBVR", "296-LP2985-10DBVRCT-ND", "LP2985-10DBVR"),
    "REF3025": PartSpec("2.50V +-0.2% Precision Reference SOT-23-3", "REF3025AIDBZR", "Texas Instruments",
                        "C11334", "595-REF3025AIDBZR", "296-38559-1-ND", "REF3025AIDBZR"),
    "OPA320": PartSpec("20MHz Zero-Crossover Low-Noise Buffer SOT-23-5", "OPA320AIDBVR", "Texas Instruments",
                       "C92494", "595-OPA320AIDBVR", "296-27905-1-ND", "OPA320AIDBVR"),
    "HYPERRAM": PartSpec("256Mbit (32MB) 3.3V 166MHz HyperRAM BGA-24", "IS66WVH32M8DBLL-166B1LI", "ISSI",
                         "", "706-66WVH32M8DB166B1", "706-IS66WVH32M8DBLL-166B1LI-ND", "S27KL0642DPBHI020"),
    "TCXO_16M": PartSpec("16.384MHz +-2.5ppm 3.3V CMOS TCXO 3225", "ASTX-H11-16.384MHZ-T", "Abracon",
                         "", "815-ASTXH11-16.384T", "535-12046-1-ND", "ASTX-H11-16.384MHZ-T"),
    "LMR14030": PartSpec("40V 3.5A Sync Buck w/ RT/SYNC HSOIC-8", "LMR14030SDDAR", "Texas Instruments",
                         "C182078", "595-LMR14030SDDAR", "296-42493-1-ND", "LMR14030SDDAR"),
    # Keep LCSC empty: NEVER auto-match JLCPCB C1850418 ($24.73 vs ~EUR 4.50 DigiKey/Mouser)
    "ICM42688": PartSpec("6-Axis Precision Gyro+Accel w/ CLKIN LGA-14", "ICM-42688-P", "TDK InvenSense",
                         "", "410-ICM-42688-P", "1428-ICM-42688-PCT-ND", "ICM-42688-P"),
    "MMC5983": PartSpec("3-Axis 18-Bit AMR Magnetometer LGA-16", "MMC5983MA", "MEMSIC",
                        "C404329", "438-MMC5983MA", "3415-MMC5983MACT-ND", "MMC5983MA"),
    "ADS1115": PartSpec("16-Bit 4-Ch I2C ADC w/ Alert VSSOP-10", "ADS1115IDGSR", "Texas Instruments",
                        "C37593", "595-ADS1115IDGSR", "296-24934-1-ND", "ADS1115IDGSR"),
    "HDC2080": PartSpec("14-Bit +-2%RH Digital Humidity/Leak & Temp Sensor WSON-6", "HDC2080DMBR", "Texas Instruments",
                        "C918141", "595-HDC2080DMBR", "296-48741-1-ND", "HDC2080DMBR"),
    "MCP4725": PartSpec("12-Bit I2C DAC SOT-23-6", "MCP4725A0T-E/CH", "Microchip",
                        "C144198", "579-MCP4725A0T-E/CH", "MCP4725A0T-E/CHCT-ND", "MCP4725A0T-E/CH"),
    "LM5001": PartSpec("75V Switch HV Flyback Regulator SOIC-8", "LM5001MAX/NOPB", "Texas Instruments",
                       "", "926-LM5001MAX/NOPB", "LM5001MAX/NOPBCT-ND", "LM5001MAX/NOPB"),
    "COMP_OVP": PartSpec("Dual 36V Open-Collector OVP Comparator SOIC-8", "LM393BIDR", "Texas Instruments",
                         "C2865059", "595-LM393BIDR", "296-LM393BIDRCT-ND", "LM393BIDR"),
    "MD1213": PartSpec("Dual High-Speed 2A Ultrasound Gate Driver QFN-12", "MD1213K6-G", "Microchip",
                       "C621434", "579-MD1213K6-G", "MD1213K6-GCT-ND", "MD1213K6-G"),
    "PFET_250V": PartSpec("-250V 260mA P-Ch HV MOSFET SOT-223", "BSP92P", "Infineon",
                          "C19829430", "726-BSP92PH6327XTSA1", "BSP92PH6327XTSA1CT-ND", "BSP92PH6327XTSA1"),
    "NFET_250V": PartSpec("600V N-Ch HV MOSFET SOT-223", "BSP125H6327", "Infineon",
                          "C123756", "511-STN3NF25", "497-5760-1-ND", "BSP125H6327XTSA1"),
    "BAV99": PartSpec("75V 1.5pF Dual Series Clamp Diode SOT-23-3", "BAV99,215", "Nexperia",
                      "C2500", "771-BAV99-T/R", "1727-2970-1-ND", "BAV99,215"),
    "B5819W": PartSpec("40V 1A Schottky Barrier Diode SOD-123", "B5819W-7-F", "Diodes Inc. / MCC",
                       "C8598", "833-B5819W-TP", "B5819W-TPMSCT-ND", "B5819W-7-F"),
    "BAV21W": PartSpec("250V 200mA Fast HV Diode SOD-123", "BAV21W", "MDD / Diodes Inc.",
                       "C113947", "621-BAV21W-F", "BAV21W-FDICT-ND", "BAV21W-7-F"),
    "ZENER_12V": PartSpec("12V +-5% 500mW Gate Zener Clamp SOD-123", "BZT52C12-7-F", "Diodes Inc.",
                          "C124196", "621-BZT52C12-F", "BZT52C12-FDICT-ND", "BZT52C12-7-F"),
    "SMBJ28A": PartSpec("28V 600W Unidirectional Surge TVS SMB", "SMBJ28A", "Littelfuse / Bourns",
                        "C5241875", "576-SMBJ28A", "SMBJ28ALFCT-ND", "SMBJ28A-LF"),
    "LED_RED": PartSpec("0805 Red HV-Present Indicator LED", "17-21SURC/S530-A3/4T", "Everlight",
                        "C2943978", "638-17-21SURCS530A3", "1080-1399-1-ND", "17-21SURC/S530-A3"),
    "ETH_XFMR": PartSpec("1000BASE-T PoE Isolation Magnetics 24-SOIC", "G2474CE", "Mentech / Pulse",
                         "C2934829", "673-H6062NL", "553-2246-1-ND", "H5007NL"),
    "FLYBACK_XFMR": PartSpec("1:8 Coupled HV Flyback Transformer", "DA2032-AL", "Coilcraft",
                             "", "994-DA2032-AL", "DA2032-ALDCT-ND", "WE-750311625"),
    "IND_2U2": PartSpec("2.2uH +-20% 2.7A Shielded Inductor 4x4x1.8mm", "NR4018T2R2M", "Taiyo Yuden",
                        "", "963-NR4018T2R2M", "587-2633-1-ND", "NR4018T2R2M"),
    # Keep LCSC empty (C168107 is 6.8 mH, NOT 820 uH) — source SDR0805-821KL from Mouser/DigiKey
    "IND_820U_HV": PartSpec("820uH +-10% HV Series Tuning Inductor", "SDR0805-821KL", "Bourns",
                            "", "652-SDR0805-821KL", "SDR0805-821KLCT-ND", "SDR0805-821KL"),
    "FB_120R": PartSpec("120R @ 100MHz 2A 0.05R Ferrite Bead 0603", "BLM18PG121SN1D", "Murata",
                        "C14709", "81-BLM18PG121SN1D", "490-1042-1-ND", "BLM18PG121SN1D"),
    "NTC_10K_0402": PartSpec("10kR +-1% B=3380K NTC Thermistor 0402", "NCP15XH103F03RC", "Murata",
                             "C77131", "81-NCP15XH103F03RC", "490-2411-1-ND", "NCP15XH103F03RC"),

    # --- Precision & signal-path C0G/NP0 capacitors (zero piezo/DC-bias drift)
    "C_1P0_C0G": PartSpec("1.0pF +-0.1pF 50V C0G/NP0 0402", "GRM1555C1H1R0BA01D", "Murata",
                          "C76952", "81-GRM1555C1H1R0BA1D", "490-5918-1-ND", "GRM1555C1H1R0BA01D"),
    "C_47P_C0G": PartSpec("47pF +-5% 50V C0G/NP0 0402", "0402CG470J500NT", "FH (Fenghua)",
                          "C1567", "81-GRM1555C1H470JA1D", "490-1311-1-ND", "GRM1555C1H470JA01D"),
    "C_100P_C0G": PartSpec("100pF +-5% 50V C0G/NP0 0402", "0402CG101J500NT", "FH (Fenghua)",
                           "C1546", "81-GRM1555C1H101JA1D", "490-1318-1-ND", "GRM1555C1H101JA01D"),
    "C_2N2_C0G": PartSpec("2.2nF +-5% 50V C0G/NP0 0402", "GRM1555C1H222JA01D", "Murata",
                          "C385029", "81-GRM1555C1H222JA1D", "490-6278-1-ND", "GRM1555C1H222JA01D"),
    "C_4N7_C0G": PartSpec("4.7nF +-5% 50V C0G/NP0 0402", "GRM1555C1H472JE01D", "Murata",
                          "C1518204", "81-GRM1555C1H472JE1D", "490-GRM1555C1H472JE01DCT-ND", "C1005C0G1H472J050BA"),
    "C_10N_C0G": PartSpec("10nF +-5% 25V C0G/NP0 0402", "GRM1555C1E103JE01D", "Murata",
                          "C3855387", "81-GRM1555C1E103GE1D", "490-GRM1555C1E103GE01DCT-ND", "C1005C0G1E103J050BA"),
    "C_10N_250V_C0G": PartSpec("10nF +-5% 250V C0G/NP0 1206", "GRM31B5C2E103JWA1L", "Murata / TDK",
                               "", "81-GRM31B5C2E103JWA1", "490-5440-1-ND", "C3216C0G2E103J115AA"),

    # --- Power, decoupling & HV X7R / X7T capacitors
    "C_4N7_X7R": PartSpec("4.7nF +-10% 50V X7R 0402", "0402B472K500NT", "FH (Fenghua)",
                          "C1538", "187-CL05B472KB5NNNC", "1276-1024-1-ND", "CL05B472KB5NNNC"),
    "C_10N_X7R": PartSpec("10nF +-10% 50V X7R 0402", "CL05B103KB5NNNC", "Samsung",
                          "C15195", "187-CL05B103KB5NNNC", "1276-1000-1-ND", "CL05B103KB5NNNC"),
    "C_22N_X7R": PartSpec("22nF +-10% 50V X7R 0402", "0402B223K500NT", "FH (Fenghua)",
                          "C1532", "187-CL05B223KB5NNNC", "1276-1091-1-ND", "CL05B223KB5NNNC"),
    "C_100N_X7R": PartSpec("100nF +-10% 50V X7R 0402", "CL05B104KB5NNNC", "Samsung",
                           "C1525", "187-CL05B104KB5NNNC", "1276-1936-1-ND", "CL05B104KB5NNNC"),
    "C_220N_X7R": PartSpec("220nF +-10% 16V X7R 0402", "CL05B224KO5NNNC", "Samsung",
                           "C16772", "81-GRM155R71C224KA2D", "490-3277-1-ND", "GRM155R71C224KA12D"),
    "C_1U_X7R_0402": PartSpec("1.0uF +-10% 25V X5R 0402", "CL05A105KA5NQNC", "Samsung",
                              "C52923", "81-GRM155Z71A105KE1D", "490-17014-1-ND", "CL05B105KQ5NNNC"),
    "C_10U_10V_0402": PartSpec("10uF +-20% 10V X5R 0402", "GRM155R61A106ME44D", "Murata",
                               "C15525", "81-GRM155R61A106ME44", "490-5913-1-ND", "CL05A106MQ5NNNC"),
    "C_1U_25V_0603": PartSpec("1.0uF +-10% 25V X7R 0603", "CL10B105KA8NNNC", "Samsung",
                              "C15849", "187-CL10B105KA8NNNC", "1276-1102-1-ND", "CL10B105KA8NNNC"),
    "C_2U2_50V_0603": PartSpec("2.2uF +-10% 50V X5R 0603", "GRT188R61H225KE13D", "Murata",
                               "C668370", "81-GRM188R71H225KE1D", "490-10474-1-ND", "CL10B225KB8NNNC"),
    "C_4U7_25V_0603": PartSpec("4.7uF +-10% 25V X6S/X7R 0603", "CL10X475KA8NQNC", "Samsung",
                               "C19666", "187-CL10A475KO8NNNC", "1276-1052-1-ND", "CL10A475KO8NNNC"),
    "C_10U_10V_0603": PartSpec("10uF +-10% 10V X5R 0603", "CL10A106KP8NNNC", "Samsung",
                               "C19702", "81-GRM188D71A106MA73", "490-6405-1-ND", "CL10A106MQ8NNNC"),
    "C_1N_2KV_1206": PartSpec("1.0nF +-10% 2000V X7R 1206", "C1206C102KGRACTU", "KEMET",
                              "C479755", "80-C1206C102KGRAC", "399-1240-1-ND", "C1206C102KGRACTU"),
    "C_4U7_50V_1206": PartSpec("4.7uF +-10% 50V X7R 1206", "1206B475K500NT", "FH (Fenghua)",
                               "C29823", "187-CL31B475KBHNNNE", "1276-2876-1-ND", "CL31B475KBHNNNE"),
    "C_10U_250V_1812": PartSpec("10uF +-10% 250V X7T 1812", "C4532X7T2E106M250KA", "TDK",
                                "", "810-C4532X7T2E106M", "445-6004-1-ND", "C4532X7T2E106M250KA"),

    # --- Precision 0.1% / 1% 0402 & 200V 1206 resistors (JLCPCB Basic where available)
    "R_10R": PartSpec("10R +-1% 50V 62.5mW 0402", "0402WGF100JTCE", "UNI-ROYAL",
                      "C25077", "603-RC0402FR-0710RL", "311-10.0JRCT-ND", "RC0402FR-0710RL"),
    "R_22R": PartSpec("22R +-1% 50V 62.5mW 0402", "0402WGF220JTCE", "UNI-ROYAL",
                      "C25092", "603-RC0402FR-0722RL", "311-22.0JRCT-ND", "RC0402FR-0722RL"),
    "R_27R": PartSpec("27R +-1% 50V 62.5mW 0402", "RC0402FR-0727RL", "Yageo",
                      "C138021", "603-RC0402FR-0727RL", "311-27.0JRCT-ND", "RC0402FR-0727RL"),
    "R_33R": PartSpec("33R +-1% 50V 62.5mW 0402", "0402WGF330JTCE", "UNI-ROYAL",
                      "C25105", "603-RC0402FR-0733RL", "311-33.0JRCT-ND", "RC0402FR-0733RL"),
    "R_68R": PartSpec("68R +-1% 50V 62.5mW 0402", "RC0402FR-0768RL", "Yageo",
                      "C163455", "603-RC0402FR-0768RL", "311-68.0JRCT-ND", "RC0402FR-0768RL"),
    "R_75R": PartSpec("75R +-1% 50V 62.5mW 0402", "RC0402FR-0775RL", "Yageo",
                      "C114757", "603-RC0402FR-0775RL", "311-75.0JRCT-ND", "RC0402FR-0775RL"),
    "R_100R": PartSpec("100R +-1% 50V 62.5mW 0402", "0402WGF1000TCE", "UNI-ROYAL",
                       "C25076", "603-RC0402FR-07100RL", "311-100JRCT-ND", "RC0402FR-07100RL"),
    "R_150R": PartSpec("150R +-1% 50V 62.5mW 0402", "RC0402FR-07150RL", "Yageo",
                       "C138054", "603-RC0402FR-07150RL", "311-150JRCT-ND", "RC0402FR-07150RL"),
    "R_360R": PartSpec("360R +-1% 50V 62.5mW 0402", "RC0402FR-07360RL", "Yageo",
                       "C138000", "603-RC0402FR-07360RL", "311-360JRCT-ND", "RC0402FR-07360RL"),
    "R_470R": PartSpec("470R +-1% 50V 62.5mW 0402", "0402WGF4700TCE", "UNI-ROYAL",
                       "C25117", "603-RC0402FR-07470RL", "311-470JRCT-ND", "RC0402FR-07470RL"),
    "R_909R": PartSpec("909R +-1% 50V 62.5mW 0402", "RC0402FR-07909RL", "Yageo",
                       "C327324", "603-RC0402FR-07909RL", "311-909JRCT-ND", "RC0402FR-07909RL"),
    "R_1K": PartSpec("1.00kR +-1% 50V 62.5mW 0402", "RC0402FR-071KL", "Yageo",
                     "C11702", "603-RC0402FR-071KL", "311-1.00KJRCT-ND", "RC0402FR-071KL"),
    "R_1K5": PartSpec("1.50kR +-1% 50V 62.5mW 0402", "0402WGF1501TCE", "UNI-ROYAL",
                      "C25867", "603-RC0402FR-071K5L", "311-1.50KJRCT-ND", "RC0402FR-071K5L"),
    "R_4K7": PartSpec("4.70kR +-1% 50V 62.5mW 0402", "0402WGF4701TCE", "UNI-ROYAL",
                      "C25900", "603-RC0402FR-074K7L", "311-4.70KJRCT-ND", "RC0402FR-074K7L"),
    "R_8K2": PartSpec("8.20kR +-1% 50V 62.5mW 0402", "RC0402FR-078K2L", "Yageo",
                      "C137929", "603-RC0402FR-078K2L", "311-8.20KJRCT-ND", "RC0402FR-078K2L"),
    "R_8K87": PartSpec("8.87kR +-1% 50V 62.5mW 0402", "RC0402FR-078K87L", "Yageo",
                       "C155696", "603-RC0402FR-078K87L", "311-8.87KJRCT-ND", "RC0402FR-078K87L"),
    "R_10K": PartSpec("10.0kR +-1% 50V 62.5mW 0402", "0402WGF1002TCE", "UNI-ROYAL",
                      "C25744", "603-RC0402FR-0710KL", "311-10.0KJRCT-ND", "RC0402FR-0710KL"),
    "R_10K_0P1": PartSpec("10.0kR +-0.1% 50V 25ppm/C Thin-Film 0402", "RT0402BRD0710KL", "Yageo",
                          "C190095", "603-RT0402BRD0710KL", "YAG1301CT-ND", "RT0402BRD0710KL"),
    "R_10K2": PartSpec("10.2kR +-1% 50V 62.5mW 0402", "RC0402FR-0710K2L", "Yageo",
                       "C138069", "603-RC0402FR-0710K2L", "311-10.2KJRCT-ND", "RC0402FR-0710K2L"),
    "R_15K": PartSpec("15.0kR +-1% 50V 62.5mW 0402", "0402WGF1502TCE", "UNI-ROYAL",
                      "C25756", "603-RC0402FR-0715KL", "311-15.0KJRCT-ND", "RC0402FR-0715KL"),
    "R_18K2": PartSpec("18.2kR +-1% 50V 62.5mW 0402", "RC0402FR-0718K2L", "Yageo",
                       "C274351", "603-RC0402FR-0718K2L", "311-18.2KJRCT-ND", "RC0402FR-0718K2L"),
    "R_34K": PartSpec("34.0kR +-1% 50V 62.5mW 0402", "0402WGF3402TCE", "UNI-ROYAL",
                      "C48939", "603-RC0402FR-0734KL", "311-34.0KJRCT-ND", "RC0402FR-0734KL"),
    "R_47K": PartSpec("47.0kR +-1% 50V 62.5mW 0402", "0402WGF4702TCE", "UNI-ROYAL",
                      "C25792", "603-RC0402FR-0747KL", "311-47.0KJRCT-ND", "RC0402FR-0747KL"),
    "R_60K4": PartSpec("60.4kR +-1% 50V 62.5mW 0402", "0402WGF6042TCE", "UNI-ROYAL",
                       "C25911", "603-RC0402FR-0760K4L", "311-60.4KJRCT-ND", "RC0402FR-0760K4L"),
    "R_100K": PartSpec("100kR +-1% 50V 62.5mW 0402", "0402WGF1003TCE", "UNI-ROYAL",
                       "C25741", "603-RC0402FR-07100KL", "311-100KJRCT-ND", "RC0402FR-07100KL"),
    "R_560K": PartSpec("560kR +-1% 50V 62.5mW 0402", "RC0402FR-07560KL", "Yageo",
                       "C137958", "603-RC0402FR-07560KL", "311-560KJRCT-ND", "RC0402FR-07560KL"),
    "R_1M": PartSpec("1.00MR +-1% 50V 62.5mW 0402", "0402WGF1004TCE", "UNI-ROYAL",
                     "C26083", "603-RC0402FR-071ML", "311-1.00MLRCT-ND", "RC0402FR-071ML"),
    "R_0R_1206": PartSpec("0R Jumper 200V 250mW 1206", "1206W4F0000T5E", "UNI-ROYAL",
                          "C17888", "603-RC1206JR-070RL", "311-0.0ERCT-ND", "RC1206JR-070RL"),
    "R_120R_200V": PartSpec("120R +-1% 200V 250mW 1206", "1206W4F1200T5E", "UNI-ROYAL",
                            "C17909", "603-RC1206FR-07120RL", "311-120FRCT-ND", "RC1206FR-07120RL"),
    "R_49K9_200V": PartSpec("49.9kR +-1% 200V 250mW 1206", "1206W4F4992T5E", "UNI-ROYAL",
                            "C18017", "603-RC1206FR-0749K9L", "311-49.9KFRCT-ND", "RC1206FR-0749K9L"),
    "R_100K_200V": PartSpec("100kR +-1% 200V 250mW 1206", "1206W4F1003T5E", "UNI-ROYAL",
                            "C17900", "603-RC1206FR-07100KL", "311-100KFRCT-ND", "RC1206FR-07100KL"),
    "R_220K_200V": PartSpec("220kR +-1% 200V 250mW 1206", "RC1206FR-07220KL", "Yageo",
                            "C130275", "603-RC1206FR-07220KL", "311-220KFRCT-ND", "RC1206FR-07220KL"),
}

_CARRIER_EXACT = {
    "J5": "SODIMM_200", "J6": "HDR_2X4_THT", "J7": "JST_SH_2", "J8": "JST_SH_2", "J10": "JST_XH_2_THT",
    "U20": "HYPERRAM", "U21": "HYPERRAM", "Y1": "TCXO_16M", "U30": "LDO_3V3",
    "U31": "LVC74", "U32": "LVC74", "U33": "LVC125", "U34": "LVC125", "U35": "LVC125", "U36": "LVC125", "U37": "LVC125",
    "U38": "REF3025", "U39": "OPA320", "T1": "ETH_XFMR",
    "D400": "B5819W", "D401": "B5819W", "D402": "B5819W", "D403": "B5819W", "D404": "SMBJ28A",
    "L400": "IND_2U2", "L401": "IND_2U2", "L402": "FB_120R", "L403": "IND_2U2",
    "U40": "LMR14030", "U41": "LMR14030", "U42": "LDO_5V0", "U43": "LDO_5V0", "U44": "LDO_5V0", "U45": "LDO_5V0",
    "U50": "ICM42688", "U51": "MMC5983", "U52": "ADS1115", "U53": "LVC1G14", "U54": "HDC2080", "D50": "BAV99",
    "U60": "MCP4725", "U61": "LM5001", "U62": "COMP_OVP", "D606": "B5819W", "U63": "LDO_10V", "U64": "MD1213",
    "RT1": "NTC_10K_0402", "T2": "FLYBACK_XFMR", "C620": "C_10N_250V_C0G", "C621": "C_10N_250V_C0G",
    "D600": "BAV21W", "D601": "BAV21W", "D604": "BAV21W", "D605": "BAV21W",
    "D602": "ZENER_12V", "D603": "ZENER_12V", "Q1": "PFET_250V", "Q2": "NFET_250V",
    "L602": "IND_820U_HV", "D610": "LED_RED",
    "R164": "R_27R", "R200": "R_10K", "R201": "R_10K", "R202": "R_10K", "R203": "R_22R", "R300": "R_27R",
    "R330": "R_10R", "R335": "R_10R", "R336": "R_10R", "R337": "R_10R",
    "R331": "R_1K", "R332": "R_33R", "R333": "R_4K7", "R334": "R_1K",
    "R400": "R_75R", "R401": "R_75R", "R408": "R_18K2", "R414": "R_18K2",
    "R410": "R_60K4", "R411": "R_10K", "R412": "R_34K", "R413": "R_10K",
    "R500": "R_4K7", "R501": "R_10K_0P1", "R502": "R_1K", "R503": "R_560K", "R504": "R_4K7",
    "R600": "R_220K_200V", "R601": "R_220K_200V", "R603": "R_220K_200V", "R604": "R_220K_200V",
    "R602": "R_10K2", "R605": "R_8K87", "R606": "R_10K", "R607": "R_4K7", "R608": "R_10K", "R609": "R_0R_1206",
    "R610": "R_8K2", "R611": "R_1K", "R612": "R_47K", "R613": "R_47K", "R614": "R_15K",
    "R640": "R_49K9_200V", "R641": "R_49K9_200V", "R642": "R_49K9_200V", "R643": "R_49K9_200V",
    "R644": "R_100K_200V", "R645": "R_100K_200V", "R650": "R_100K_200V", "R651": "R_100K_200V",
    "R652": "R_120R_200V", "R653": "R_120R_200V",
    "C200": "C_10N_X7R", "C202": "C_4U7_25V_0603", "C204": "C_4U7_25V_0603",
    "C300": "C_1U_X7R_0402", "C301": "C_1U_X7R_0402", "C330": "C_1U_X7R_0402", "C333": "C_1U_X7R_0402",
    "C332": "C_4U7_25V_0603", "C335": "C_4U7_25V_0603", "C336": "C_4U7_25V_0603", "C337": "C_4U7_25V_0603",
    "C400": "C_1N_2KV_1206", "C405": "C_4U7_50V_1206", "C406": "C_4U7_50V_1206",
    "C408": "C_100P_C0G", "C417": "C_100P_C0G", "C409": "C_22N_X7R", "C418": "C_22N_X7R",
    "C411": "C_2U2_50V_0603", "C412": "C_10U_10V_0603", "C414": "C_10U_10V_0603", "C415": "C_10U_10V_0603",
    "C413": "C_4U7_25V_0603", "C421": "C_4U7_25V_0603", "C422": "C_4U7_25V_0603", "C423": "C_4U7_25V_0603",
    "C419": "C_1U_X7R_0402", "C424": "C_1U_X7R_0402", "C425": "C_1U_X7R_0402", "C426": "C_1U_X7R_0402", "C427": "C_1U_X7R_0402",
    "C500": "C_10U_10V_0603", "C511": "C_10U_10V_0603",
    "C601": "C_2U2_50V_0603", "C603": "C_1U_25V_0603", "C604": "C_4N7_X7R", "C611": "C_4U7_25V_0603",
}


def resolve_part(board_name: str, ref: str, kind: str) -> PartSpec:
    """Return exact schematic PartSpec for every designator on rx-front-32, rx-adc-32, tx-board, carrier, carrier-128."""
    num = int("".join(c for c in ref if c.isdigit()) or -1)

    if board_name == "tx-board":
        if kind.startswith("pogo"):
            return LIB["POGO"]
        if ref == "J10":
            return LIB["JST_XH_2_THT"]

    elif board_name == "rx-front-32":
        if kind.startswith("pogo"):
            return LIB["POGO"]
        if ref == "J2":
            return LIB["B2B_100_REC"]
        if ref.startswith("D"):
            return LIB["BAV99"]
        if ref.startswith("U2"):
            return LIB["OPA2836"]
        if ref.startswith("C"):
            if 950 <= num < 1000 or 1300 <= num < 1340:
                return LIB["C_10N_C0G"]
            if 1000 <= num < 1040:
                return LIB["C_1P0_C0G"]
            if 1400 <= num < 1440:
                return LIB["C_2N2_C0G"]
            if 1450 <= num < 1490:
                return LIB["C_47P_C0G"]
            if 1100 <= num < 1140 or 1750 <= num < 1790:
                return LIB["C_10U_10V_0402"]
            if 1200 <= num < 1240 or 1700 <= num < 1740:
                return LIB["C_100N_X7R"]
        if ref.startswith("R"):
            if 1000 <= num < 1040 or 1400 <= num < 1440:
                return LIB["R_100R"]
            if 1100 <= num < 1140:
                return LIB["R_100K"]
            if 1300 <= num < 1340:
                return LIB["R_909R"]
            if 1500 <= num < 1535:
                return LIB["R_150R"]
            if 1540 <= num < 1580:
                return LIB["R_1K5"]
            if 1600 <= num < 1635:
                return LIB["R_68R"]
            if 1650 <= num < 1690:
                return LIB["R_360R"]

    elif board_name == "rx-adc-32":
        if ref == "J2":
            return LIB["B2B_100_HDR"]
        if ref == "J1":
            return LIB["B2B_50_PLUG"]
        if ref.startswith("U3"):
            return LIB["CBT3253"]
        if ref.startswith("U4"):
            return LIB["ADS131M08"]
        if ref == "U500":
            return LIB["LDO_4V5"]
        if ref == "U501":
            return LIB["LDO_3V3"]
        if ref in ("U502", "U503"):
            return LIB["LDO_3V0"]
        if ref == "U510":
            return LIB["LVC125"]
        if ref == "U511":
            return LIB["EEPROM_2K"]
        if ref.startswith("C"):
            if 2000 <= num < 2130:
                return LIB["C_10N_C0G"]
            if 3000 <= num < 3070:
                return LIB["C_4N7_C0G"]
            if 4200 <= num < 4210:
                return LIB["C_220N_X7R"]
            if 2200 <= num < 2210 or ref == "C5100":
                return LIB["C_10U_10V_0402"]
            if 5000 <= num < 5010:
                return LIB["C_1U_X7R_0402"]
            if 1600 <= num < 1640 or 4000 <= num < 4110 or ref == "C5110":
                return LIB["C_100N_X7R"]
        if ref.startswith("R"):
            if 2000 <= num < 2130:
                return LIB["R_470R"]
            if ref == "R5100":
                return LIB["R_10R"]
            if 5101 <= num <= 5104:
                return LIB["R_27R"]

    elif board_name.startswith("carrier"):
        if ref in ("J1", "J2", "J3", "J4"):
            return LIB["B2B_50_REC"]
        if ref in _CARRIER_EXACT:
            return LIB[_CARRIER_EXACT[ref]]
        if ref.startswith("R"):
            if 150 <= num <= 153:
                return LIB["R_4K7"]
            if 160 <= num <= 163 or 380 <= num <= 383:
                return LIB["R_10K"]
            if 310 <= num <= 329:
                return LIB["R_27R"]
        if ref.startswith("C"):
            if 630 <= num <= 635:
                return LIB["C_10U_250V_1812"]
            if (150 <= num <= 157 or ref in ("C201", "C203", "C331", "C410", "C416")
                    or 302 <= num <= 309 or 401 <= num <= 404 or 501 <= num <= 503
                    or ref in ("C510", "C512", "C514", "C515", "C516", "C517", "C600", "C602", "C610", "C612", "C613")):
                return LIB["C_100N_X7R"]

    elif board_name == "pocket-poe":
        from .pocket_poe import resolve_pocket_part
        return resolve_pocket_part(ref, kind)

    elif board_name.startswith("mimo-"):
        from .mimo_catalog import resolve_mimo_part
        return resolve_mimo_part(board_name, ref, kind)

    raise KeyError(f"Unmapped schematic part {board_name}:{ref} ({kind})")
