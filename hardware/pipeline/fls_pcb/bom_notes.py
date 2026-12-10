"""Human-readable component & connector reference CSV export per board (<board>_components.csv)."""

import csv
from pathlib import Path

import pcbnew

from .part_catalog import resolve_part

CARRIER_NOTES = {
    "J1": ("RX Stacker", "Slot 1 50-pin 0.5 mm B2B receptacle (12 mm stack): auto-detected via S1_SDA EEPROM & S1_DRDY; skipped if empty"),
    "J2": ("RX Stacker", "Slot 2 50-pin 0.5 mm B2B receptacle (128-ch): auto-detected via S2_SDA EEPROM & S2_DRDY; skipped & clocks Hi-Z if empty"),
    "J3": ("RX Stacker", "Slot 3 50-pin 0.5 mm B2B receptacle (128-ch): auto-detected via S3_SDA EEPROM & S3_DRDY; skipped & clocks Hi-Z if empty"),
    "J4": ("RX Stacker", "Slot 4 50-pin 0.5 mm B2B receptacle (128-ch): auto-detected via S4_SDA EEPROM & S4_DRDY; skipped & clocks Hi-Z if empty"),
    "J5": ("FPGA Module", "TE 1827341-4 8.0 mm high-profile 1.8V DDR2-200 SODIMM socket (5.6 mm under card, MP1/MP2 spring-latch pads soldered to GND)"),
    "J6": ("Cat6 + PoE", "2x4 2.0 mm THT Cat6 FTP header (T568B, Pin 1=top-left at silk dot on back view): 1=Wht/Org, 2=Org (RJ45 1/2); 3=Wht/Grn, 4=Grn (RJ45 3/6); 5=Blu, 6=Wht/Blu (RJ45 4/5, PoE+); 7=Wht/Brn, 8=Brn (RJ45 7/8, PoE-); FTP drain grounded at dry box only (insulate inside head)"),
    "J7": ("Bezel NTC", "2-pin JST-SH 1.0 mm header for rx-bezel water-temp NTC (Pin 1=BEZEL_NTC_SNS, Pin 2=GND)"),
    "J8": ("Water Foil", "2-pin JST-SH 1.0 mm header for internal top-wall capacitive foil: 20x40 mm rec (15x15 mm min), Cu EMI or Al HVAC foil (Pin 1=SUB_PAD, Pin 2=GND)"),
    "J10": ("TX HV Out", "2-pin JST-XH 2.50 mm 250 V header to tx-board J10 (Pin 1=TX1_HV 50-200 Vpp CHIRP, Pin 2=TX_RTN)"),
    "U20": ("HyperRAM", "32 MB (256 Mbit) 3.3 V HyperRAM BGA-24 rank 0 (CS0#) for uncompressed Slow-Time Doppler & stabilization frames"),
    "U21": ("HyperRAM", "32 MB (256 Mbit) 3.3 V HyperRAM BGA-24 rank 1 (CS1#); 64 MB total across U20+U21 using 12 SODIMM pins"),
    "Y1": ("Clock Star", "16.384 MHz low-jitter 3.3 V CMOS TCXO master reference oscillator"),
    "U30": ("Clock Star", "Dedicated ultra-low-noise 3.3 V LDO (+5V -> +3V3_CLK) isolating TCXO & clock dividers from digital switching noise"),
    "U31": ("Clock Star", "SN74LVC74A dual D flip-flop: FF1 divides 16.384 MHz -> 8.192 MHz ADC CLKIN; FF2 retimes SYNC to crystal edge"),
    "U32": ("Clock Star", "SN74LVC74A dual D flip-flop retiming quadrature Tayloe mixer LO_S0 & LO_S1 to the 16.384 MHz crystal edge"),
    "U33": ("Clock Star", "SN74LVC125A star fan-out buffer (CLK_IN on 128-ch; clocks on 32-ch; per-slot OE# S1..S4_CLK_EN_N)"),
    "U34": ("Clock Star", "SN74LVC125A star fan-out buffer (LO_S0 on 128-ch; SYNC on 32-ch; per-slot OE# S1..S4_CLK_EN_N)"),
    "U35": ("Clock Star", "SN74LVC125A star fan-out buffer driving source-terminated LO_S1 (per-slot OE# S1..S4_CLK_EN_N)"),
    "U36": ("Clock Star", "SN74LVC125A star fan-out buffer driving source-terminated SCLK (per-slot OE# S1..S4_CLK_EN_N)"),
    "U37": ("Clock Star", "SN74LVC125A star fan-out buffer driving source-terminated SYNC (per-slot OE# S1..S4_CLK_EN_N)"),
    "U38": ("Analog Ref", "REF3025AIDBZR SOT-23-3 precision 2.50 V reference (1=IN,2=OUT,3=GND) + 160 Hz RC noise filter feeding U39 & U62"),
    "U39": ("Analog Ref", "OPA320AIDBVR low-noise unity buffer + 10R Riso (R330) driving VCM_OUT unconditionally stably into RX module"),
    "T1": ("GbE + PoE", "G2474CE 1000BASE-T PoE isolation magnetics (1.5 kVrms); extracts 12-24 V passive PoE from cable center taps"),
    "D400": ("GbE + PoE", "Passive PoE reverse-polarity Schottky bridge diode"),
    "D401": ("GbE + PoE", "Passive PoE reverse-polarity Schottky bridge diode"),
    "D402": ("GbE + PoE", "Passive PoE reverse-polarity Schottky bridge diode"),
    "D403": ("GbE + PoE", "Passive PoE reverse-polarity Schottky bridge diode"),
    "D404": ("GbE + PoE", "SMBJ28A 28 V transient surge suppressor on +12V_RAW PoE input"),
    "L400": ("GbE + PoE", "PoE input EMI LC filter inductor (+12V_RAW -> +12V_POE)"),
    "U40": ("Power", "LMR14030SDDAR 40V 3.5A buck (+12V_POE -> +5V): 1.9 MHz RT self-start + AC-coupled 2.048 MHz PLL clock sync"),
    "L401": ("Power", "NR4018T2R2M 2.2 uH low-profile shielded inductor for +5V buck U40"),
    "L402": ("Power", "Ferrite bead pre-filter feeding ultra-low-noise +5V_ANA LDO U42"),
    "U42": ("Power", "TPS7A2045PDBVR 300 mA ultra-low-noise LDO (6.5 uVrms, >55 dB PSRR @ 2 MHz) generating quiet +5V_ANA (Slot #1)"),
    "U43": ("Power", "TPS7A2045PDBVR 300 mA ultra-low-noise LDO generating isolated +5V_ANA_S2 for RX Slot #2 (6.5 uA idle if slot empty)"),
    "U44": ("Power", "TPS7A2045PDBVR 300 mA ultra-low-noise LDO generating isolated +5V_ANA_S3 for RX Slot #3 (6.5 uA idle if slot empty)"),
    "U45": ("Power", "TPS7A2045PDBVR 300 mA ultra-low-noise LDO generating isolated +5V_ANA_S4 for RX Slot #4 (6.5 uA idle if slot empty)"),
    "U41": ("Power", "LMR14030SDDAR 3.5A buck (+5V -> +3V3): 1.9 MHz RT self-start + AC-coupled 2.048 MHz PLL clock sync"),
    "L403": ("Power", "NR4018T2R2M 2.2 uH low-profile shielded inductor for +3V3 buck U41"),
    "U50": ("Sensors", "ICM-42688-P 6-axis IMU (CS=+3V3 I2C, AD0=GND 0x68, CLKIN=32.768 kHz TCXO/500 for drift-free stabilization)"),
    "U51": ("Sensors", "MMC5983MA 3-axis AMR magnetometer (SPI_CS=+3V3 I2C 0x30, Pin 10 CAP=10 uF SET/RESET degauss)"),
    "U52": ("Sensors", "ADS1115 16-bit I2C ADC reading +HV_SNS, -HV_SNS, pulser NTC (RT1), and bezel water-temp NTC (J7)"),
    "U54": ("Sensors", "HDC2080DMBR +-2%RH I2C internal humidity & leak-detection sensor (0x40, built-in heater + HUM_INT threshold alarm)"),
    "U53": ("Water Foil", "SN74LVC1G14 Schmitt-trigger RC relaxation oscillator (~85-250 kHz) sensing water capacitance on J8 foil pad"),
    "D50": ("Water Foil", "BAV99 dual ESD clamp protecting J8 submersion sensor input"),
    "U60": ("TX Pulser LV", "MCP4725A0T 12-bit I2C DAC (0x60) trimming LM5001 FB node for 50-200 Vpp per ping"),
    "U61": ("TX Pulser LV", "LM5001MAX/NOPB 75 V internal-MOSFET flyback regulator charging +-HV rails; hardware-gated by HV_HW_EN"),
    "U62": ("TX Pulser LV", "LM393BIDR SOIC-8 dual open-collector OVP comparator tripping HV_TRIP_N low at +110.3 V or -110.2 V without firmware"),
    "D606": ("TX Pulser LV", "B5819W hardware OVP trip pull-down diode forcing HV_HW_EN low immediately on U62 fault"),
    "U63": ("TX Pulser LV", "LP2985-10DBVR 10.0 V low-noise LDO (+12V_POE -> +10V_DRV) powering MD1213 MOSFET gate drivers"),
    "U64": ("TX Pulser LV", "Microchip MD1213K6-G high-speed 2 A dual ultrasound gate driver"),
    "RT1": ("TX Pulser LV", "NCP15XH103F03RC 0402 10k +-1% NTC thermistor monitoring TX pulser MOSFET temperature"),
    "T2": ("HV Fence", "DA2032-AL 1:8 coupled flyback transformer stepping +12V_POE across the HV fence to +-25..+-100 V"),
    "C620": ("HV Fence", "10 nF 250 V C0G 1206 level-shift capacitor coupling MD1213 OUTA to Q1 high-side gate"),
    "C621": ("HV Fence", "10 nF 250 V C0G 1206 level-shift capacitor coupling MD1213 OUTB to Q2 low-side gate"),
    "R600": ("HV Fence", "220k 200 V 1206 upper resistor 1/2 of +HV +-110 V OVP & telemetry divider"),
    "R601": ("HV Pulser", "220k 200 V 1206 upper resistor 2/2 of +HV divider (440k total)"),
    "R603": ("HV Fence", "220k 200 V 1206 upper resistor 1/2 of -HV +-110 V OVP & telemetry divider"),
    "R604": ("HV Pulser", "220k 200 V 1206 upper resistor 2/2 of -HV divider (440k total)"),
    "R609": ("HV Fence", "0R 1206 single-point star tie between TX_RTN and main GND plane"),
    "D600": ("HV Pulser", "BAV21W-7-F 250 V rectifier charging +HV storage bank"),
    "D601": ("HV Pulser", "BAV21W-7-F 250 V rectifier charging -HV storage bank"),
    "Q1": ("HV Pulser", "BSP92PH6327XTSA1 -250 V SOT-223 P-channel HV MOSFET pulling TX_DRV to +HV (+25..+100 V)"),
    "Q2": ("HV Pulser", "STN3NF25 250 V SOT-223 N-channel HV MOSFET pulling TX_DRV to -HV (-25..-100 V)"),
    "D602": ("HV Pulser", "BZT52C12-7-F 12 V Zener gate-to-source clamp & DC restorer for Q1"),
    "D603": ("HV Pulser", "BZT52C12-7-F 12 V Zener gate-to-source clamp & DC restorer for Q2"),
    "R652": ("HV Pulser", "120R 1206 series damping resistor 1/2 (240R total -> loaded Q <= 11.8 for 16.8 kHz CHIRP)"),
    "R653": ("HV Pulser", "120R 1206 series damping resistor 2/2"),
    "L602": ("HV Pulser", "880 uH HV series tuning inductor resonating PZT-4 TX strip C0 (~110 pF) at 512 kHz"),
    "D604": ("HV Pulser", "BAV21W 250 V clamp diode on TX1_HV to +HV"),
    "D605": ("HV Pulser", "BAV21W 250 V clamp diode on TX1_HV to -HV"),
    "D610": ("HV Pulser", "0805 red HV-present warning LED (glows whenever +HV > 15 V)"),
}


def _describe(board_name: str, ref: str, group: str, kind: str) -> tuple:
    if board_name.startswith("carrier"):
        if ref in CARRIER_NOTES:
            return CARRIER_NOTES[ref]
        if ref.startswith("C63"):
            rail = "+HV" if int(ref[1:]) < 633 else "-HV"
            return ("HV Pulser", f"10 uF 250 V 1812 X7T storage capacitor on {rail} (3x10 uF = 30 uF >= 22 uF CHIRP reservoir)")
        if ref in ("R640", "R641", "R642", "R643"):
            return ("HV Pulser", "49.9k 200 V 1206 passive bleeder (2x49.9k = 99.8k discharges 30 uF < 30 V in 3.6 s < 5 s)")
        if ref in ("R644", "R645"):
            return ("HV Pulser", "100k 200 V 1206 current-limiting resistor for HV-present LED D610")
        if ref in ("R650", "R651"):
            return ("HV Pulser", "1206 gate-to-source bias resistor for HV MOSFET Q1/Q2")
        if ref.startswith(("R31", "R32")):
            return ("Clock Star", "27R 0402 series source-termination resistor matching SN74LVC125A output to microstrip Z0")
    return (group, f"{kind} ({group})")


EXTERNAL_BOM = {
    "carrier": [
        ("PAD1_CU", "J8", "1", "20x40 mm (15x15 mm min, <= 20x45 mm)", "3M", '1181 X 1"',
         "517-1181-1.0", "3M1181C-ND", "3M-1181-25", "",
         "Recommended: 0.066 mm solderable copper EMI foil tape on dry inside of 3.0 mm top ASA wall (>= 5 mm from internal GND metal; dC ~ +6.8 pF at 20x40 mm); pre-tin J8 Pin 1 off-shell before sticking"),
        ("PAD1_AL_ALT", "J8", "1 (alt)", "20x40 mm (15x15 mm min, <= 20x45 mm)", "3M", '425-2"x60yd-Bulk',
         "517-425", "3M9755-ND", "", "Local HVAC (3M 425 / tesa 50565)",
         "Alternative: 0.07 mm dead-soft aluminum HVAC foil tape; terminate J8 Pin 1 via crimped M2 ring lug + brass screw or MG 8331 silver epoxy + RTV seal (never plain SAC305/SnPb solder)"),
        ("W_J8_HSG", "J8,J7", "2", "JST-SH 2P 1.0 mm receptacle housing", "JST", "SHR-02V-S-B",
         "306-SHR-02V-S-B", "455-1377-ND", "SHR-02V-S-B", "LCSC C145967",
         "Mating 2-pin 1.0 mm housings for J8 water-foil harness and J7 bezel-NTC harness"),
        ("W_J8_CNT", "J8,J7", "4+", "JST-SH 26-30 AWG female crimp contact", "JST", "SSHL-002T-P0.2",
         "306-SSHL-002T-P0.2", "455-1606-1-ND", "SSHL-002T-P0.2", "LCSC C136656",
         "Crimp socket contacts for J8 and J7 SHR-02V-S-B housings"),
        ("NTC_BEZEL", "J7", "1", "10k +-1% B=3988K PTFE-insulated bead NTC", "TDK / EPCOS", "B57861S0103F040",
         "871-B57861S0103F040", "495-2142-ND", "B57861S0103F040", "LCSC C209896",
         "Active AEC-Q200 insulated-lead mini bead NTC bonded to dry rear corner of SUS304 rx-bezel (< 10 s thermal response)"),
        ("EPOXY_NTC", "J7", "1", "2-part thermal insulating epoxy (6 mL)", "MG Chemicals", "8329TCM-6ML",
         "590-8329TCM-6ML", "473-1220-ND", "MG-8329TCM-6ML", "",
         "1.4 W/(m*K) electrically insulating epoxy bonding NTC_BEZEL to SUS304 rx-bezel"),
        ("SOM1", "J5", "1 (+1 spare)", "67.6 x 35.5 mm DDR2-200 ECP5 SOM", "Colorlight / Muse Lab", "Colorlight i9 v7.2",
         "", "", "", "Muse Lab / AliExpress",
         "LFE5U-45F-6BG381C module plugging into J5 8.0 mm high-profile SODIMM socket; verify v7.2 PCB revision"),
        ("SOM1_PROG_DOCK", "Bench JTAG", "1", "MuseLab Colorlight i9 Extension Board (DDR2-200 socket + 4x spring pogo-pin JTAG + USB-C CMSIS-DAP)", "Muse Lab", "Colorlight-i9-ExtBoard",
         "", "", "", "Muse Lab / AliExpress (buy 1x Colorlight i9 v7.2 + Ext-Board bundle)",
         "Zero-solder pogo-pin bench flashing dock for one-time SPI Flash unlock & Golden/Multiboot bootstrap (openFPGALoader -b colorlight-i9 --unprotect-flash -f) before sealing head; all subsequent updates go over Cat6 FTP OTA"),
        ("J10_THT", "J10", "1", "JST-XH 2P 2.50 mm 250 V vertical THT header", "JST", "B2B-XH-A(LF)(SN)",
         "306-B2BXHABKLFSNP", "455-2247-ND", "B2B-XH-A", "LCSC C158012",
         "Hand-soldered THT HV output header on carrier B.Cu (excluded from SMD PCBA BOM)"),
        ("W_J10_HSG", "J10", "2", "JST-XH 2P 2.50 mm 250 V receptacle housing", "JST", "XHP-2",
         "306-XHP-2", "455-2266-ND", "XHP-2", "LCSC C158014",
         "250 V HV jumper housings (both ends of carrier J10 <-> tx-board J10 24 AWG harness)"),
        ("W_J10_CNT", "J10", "4+", "JST-XH 22-28 AWG female crimp contact", "JST", "SXH-001T-P0.6",
         "306-SXH-001T-P0.6", "455-1135-1-ND", "SXH-001T-P0.6", "LCSC C158016",
         "Crimp socket contacts for XHP-2 HV jumper"),
        ("J6_THT", "J6", "1", "2x4 2.00 mm straight THT pin header", "Wurth Elektronik", "62000821121",
         "710-62000821121", "62000821121-ND", "ZL320-2X4P", "LCSC C192576",
         "T568B Cat6 FTP pinout on back view (1,3,5,7=left edge col; 2,4,6,8=right inner col, top->bottom): 1=Wht/Org 2=Org | 3=Wht/Grn 4=Grn | 5=Blu 6=Wht/Blu (PoE+) | 7=Wht/Brn 8=Brn (PoE-); ground FTP drain at dry box only"),
    ],
    "tx-board": [
        ("J10_THT", "J10", "1", "JST-XH 2P 2.50 mm 250 V vertical THT header", "JST", "B2B-XH-A(LF)(SN)",
         "306-B2BXHABKLFSNP", "455-2247-ND", "B2B-XH-A", "LCSC C158012",
         "Hand-soldered THT HV input header on tx-board B.Cu rising past carrier right edge (excluded from SMD PCBA BOM)"),
        ("W_J10_HSG", "J10", "1", "JST-XH 2P 2.50 mm 250 V receptacle housing", "JST", "XHP-2",
         "306-XHP-2", "455-2266-ND", "XHP-2", "LCSC C158014",
         "Mating 250 V HV plug to carrier J10"),
        ("W_J10_CNT", "J10", "2+", "JST-XH 22-28 AWG female crimp contact", "JST", "SXH-001T-P0.6",
         "306-SXH-001T-P0.6", "455-1135-1-ND", "SXH-001T-P0.6", "LCSC C158016",
         "Crimp socket contacts for XHP-2"),
        ("SO_TX", "Mounting", "5", "M2 x 3.0 mm SMT steel internal-thread spacer", "Wurth Elektronik", "9774030243R",
         "710-9774030243R", "732-7085-1-ND", "SMTSO-M2-3ET", "LCSC C2918231",
         "Spaces tx-board B.Cu 3.0 mm from SUS304 tx-stiffener bar (docs/mechanical-fixing.md)"),
        ("PZT_TX", "J1,J4", "1", "5.50 x 57.20 x 6.80 mm PZT-4 TX strip + PU face", "Custom Piezo Vendor", "FLS-TX-512K-1ROW",
         "", "", "", "Piezo RFQ (docs/rfq-array-plate.md)",
         "Separate continuous PZT-4 TX strip contacted by spring pins J1 (TX1_HV) and J4 (TX_RTN)"),
    ],
    "rx-front-32": [
        ("SO_FRONT", "Mounting", "10", "M2 x 3.0 mm SMT steel internal-thread spacer", "Wurth Elektronik", "9774030243R",
         "710-9774030243R", "732-7085-1-ND", "SMTSO-M2-3ET", "LCSC C2918231",
         "3.0 mm inter-board standoffs matching J2 100-pin B2B stack height to rx-adc-32"),
        ("PZT_RX32", "J1A..J32A,JG1..4", "1", "32x1 diced PZT-5H + lambda/4 + PU array plate (6.80 mm)", "Custom Piezo Vendor", "FLS-RX32-512K-1ROW",
         "", "", "", "Piezo RFQ (docs/rfq-array-plate.md)",
         "Finished vendor 32-element receive plate contacted by 32 signal + 4 ground spring pins"),
    ],
    "rx-adc-32": [
        ("SO_BAR", "Mounting", "4", "M2 x 3.0 mm SMT steel internal-thread spacer", "Wurth Elektronik", "9774030243R",
         "710-9774030243R", "732-7085-1-ND", "SMTSO-M2-3ET", "LCSC C2918231",
         "3.0 mm spacers between rx-adc-32 B.Cu and the two SUS304 module stiffener bars"),
    ],
    "pocket-poe": [
        ("TR3000_PCB", "J5,J6", "1", "Cudy TR3000 (v1, MT7981B AX3000) shucked bare PCB (~105x68x16 mm, 5V/3A)",
         "Cudy", "TR3000-V1", "", "", "", "EU retailers / Amazon / AliExpress (~35-45 EUR; flash official OpenWrt cudy,tr3000-v1)",
         "Naked Wi-Fi 6 5 GHz AP bridge inside IP65 ASA pocket pod (ADR-0038)"),
        ("WIFI_FPC_ANT", "TR3000 IPEX-1", "2", "Dual-band 2.4/5 GHz FPC adhesive internal Wi-Fi antenna (42x20 mm, IPEX-1, 100-150 mm RG1.13)",
         "Aboosty / Generic", "IPEX1-2458G-FPC", "712-ANT-DB1-FPC", "1475-1039-ND", "ANT-2.4-5G-FPC",
         "AliExpress (search: 2.4G 5G dual band FPC WiFi antenna IPEX 1)",
         "Replaces external folding paddles on shucked Cudy TR3000; sticks inside pocket pod lid"),
        ("GLAND_POD_M16", "Pod -X Port #1 (Cat6 FTP)", "1", "OBO V-TEC VM16+ M16x1.5 IP68 (5 bar) compression cable gland w/ locknut & gasket (4.5-10 mm OD)",
         "OBO Bettermann", "V-TEC VM16+ (2022764)", "536-2022764", "OBO-2022764-ND", "OBO-2022764",
         "elietkabelis.lt (OBO V-TEC VM16 IP68) / Lemona / TME",
         "Clamps continuous Cat6 FTP cable watertight straight to internal pocket-poe J7"),
        ("USBC_IP67_BH", "Pod -X Port #2 (J1 6-wire JST-PH)", "1", "IP67 waterproof screw-lock/threaded panel-mount USB-C female socket w/ 6 bare wire leads (VBUS, GND, CC1, CC2, D+, D-; 22AWG) + JST-PH 6P plug",
         "JBL-EC / Generic", "USB-20C-F-06F159L-6W", "306-PHR-6", "455-1163-ND", "PHR-6",
         "JBL-EC USB-20C-F-06F159L (Option 4: 6-wire) / AliExpress IP67 waterproof USB-C female 6-pin pigtail + LCSC C131341",
         "Wires directly into pocket-poe J1 (1=VBUS, 2=GND, 3=CC1, 4=CC2, 5=D+, 6=D-) — zero bulky molded USB-C plug inside pod"),
        ("VENT_M12_IP68", "Pod -X Port #4 (PWR-3 Vent)", "1", "Amphenol LTW M12x1.5 IP68 hydrophobic ePTFE breather / pressure-relief vent (3157 in TME stock)",
         "Amphenol LTW", "VENT-PS1NBK-N8001", "523-VENT-PS1NBK-N80", "VENT-PS1NBK-N8001-ND", "VENT-PS1NBK-N8001",
         "TME VENT-PS1NBK-N8001 (2.44 USD, EU stock)",
         "Mandatory PWR-3 pressure relief & barometric equalization for sealed battery enclosure"),
        ("SW_M12_IP67", "Pod -X Port #3 (J4 ON/OFF)", "1", "IP67 waterproof M12 latching stainless pushbutton switch (3A/125V, Ø12mm cutout + O-ring, e.g. ONPOW GQ12/DS12) + JST-XH 2P lead",
         "ONPOW / Generic", "GQ12-11E-IP67-LATCH", "611-7101SYZQE", "CKN1059-ND", "GQ12-IP67-L",
         "AliExpress / TME (IP67 M12 latching metal pushbutton switch 3A-5A + JST-XH 2P XHP-2)",
         "Master sonar ON/OFF wired to pocket-poe J4; when OFF, TR3000 & PoE are 0mA while USB-C still charges & LED1 glows"),
        ("CELL_606090_LIPO", "J2A..J2D (Reused JST-PH 2P)", "4", "606090 flat rectangular 3.7V 4000mAh Li-Po pouch (6.0x60x90mm, 2x2 = 122x90x12.4mm, 4S1P = 59.2Wh -> ~4.8h @ 128ch / ~7h @ 32ch)",
         "ASOL / DNK / Generic", "LP606090-4000", "", "", "LP606090",
         "AliExpress / eBay / DNK (606090 3.7V 4000mAh Li-Po, 6x60x90mm, ~72g each; desolder built-in 1S PCM & reuse JST-PH 2P plug onto bare cell tabs!)",
         "Widely stocked flat pouch; pocket-poe onboard 4S BMS handles 4.20V balancing (4x HY2213), 11.5V hard UVLO (Q9), 3A PTC & 0-45C NTC"),
        ("NTC_PACK_10K", "J3 (BQ25798 TS)", "1", "10kR B=3950 insulated NTC thermistor w/ JST-SH 2P plug (taped to 706090 pouches for 0-45C charge window)",
         "TDK / Murata", "B57861S0103F040", "871-B57861S103F40", "495-2142-ND", "B57861S103F40",
         "LCSC C160388 (JST-SH 2P) + TDK 10k NTC",
         "Mandatory PWR-3 hardware 0-45C charge inhibit wired to BQ25798 Pin 16 (TS)"),
        ("PD_CHARGER_ANY", "USBC_IP67_BH", "1", "Any 5V USB wall charger (overnight boost charge) OR 45-100W 20V USB-C PD powerbank (live fishing + fast charge)",
         "Anker / UGREEN", "USB-C-5V-TO-20V-PD", "", "", "",
         "Any existing 5V phone charger at home + optional 20V USB-C PD power bank in the field",
         "BQ25798 buck-boost charges 4S pack from 5V wall chargers AND runs/fast-charges from 20V PD power banks"),
        ("TR3000_PATCH", "J6 <-> TR3000 LAN", "1", "100 mm ultra-slim flat Cat6 patch cable (cut 1 end -> 8-pin 2x4 2.0mm T568B on J6; RJ45 plug into TR3000 LAN) + JST-XH 2P 5V lead (J5)",
         "Generic / JST", "PATCH-CAT6-FLAT-10CM", "306-XHP-2", "455-2266-ND", "XHP-2",
         "AliExpress / Local (10cm flat Cat6 patch w/ right-angle or slim RJ45 + 18AWG USB-C 5V pigtail)",
         "J6/J7 T568B colors: 1=Wht/Org 2=Org | 3=Wht/Grn 4=Grn | 5=Blu 6=Wht/Blu (PoE+) | 7=Wht/Brn 8=Brn (PoE-); solder Cat6 FTP drain wire to J8 (GND)"),
        ("CAT6_FTP", "J7 -> Head J6", "1", "5-10 m Cat6 FTP stranded 24-26 AWG outdoor PUR/PE shielded cable (OD 6.0-6.5 mm)",
         "Belden / Lapp", "CAT6-FTP-OUTDOOR", "566-2183R-100", "BEL1600-100-ND", "BIT-ICAT6-FTP",
         "Local / TME / AliExpress (verify OD 6.0-6.5 mm for WetLink M10 seal)",
         "Carries 1000BASE-T + 12-24 V passive PoE from pocket pod to Stake head"),
        ("PD_BANK", "J1", "1", "74-99 Wh (20000-27000 mAh) certified USB-C PD 3.0 power bank (>= 45 W, 12 V / 20 V profiles)",
         "Anker / UGREEN", "PD-BANK-74WH", "", "", "",
         "Retail (Anker 737 / UGREEN Nexode 20000 mAh 65W+ with 12V & 20V PD)",
         "Primary field power source; or use any 12 V EC5 / 12-24 V DC 5.5x2.5 battery"),
        ("POCKET_ORING", "Pocket Pod Lid", "1", "NBR70 O-ring 2.5 mm CS x 118 mm ID (371 mm perimeter groove) + 6x M2.5x4 heat-set + M2.5x10 A4",
         "Trelleborg / Bossard", "OR-118x2.5-NBR70", "", "", "OR-118X2.5-NBR",
         "123Bearing / AliExpress (2.5 mm NBR70 cord/O-ring) + M2.5 inserts/screws",
         "IP65 splash seal & hardware for printed ASA pocket pod enclosure"),
    ],
}


def write_order_elsewhere_csv(
    out_csv: Path,
    mech_bom_csv: Path | None = None,
    non_lcsc_smd: list[tuple] | None = None,
) -> int:
    """Write one unified order_elsewhere.csv matching: Item,Quantity,Part,Mouser,Digi-Key,TME,Other sources."""
    seen = {}
    order = []

    def add_row(key, item, qty, part, mouser, digikey, tme, other):
        if key in seen:
            return
        seen[key] = (item, qty, part, mouser, digikey, tme, other)
        order.append(key)

    for bname in ("carrier", "tx-board", "rx-front-32", "rx-adc-32", "pocket-poe"):
        for item, mates, qty, sz, mfr, mpn, mouser, digikey, tme, other, notes in EXTERNAL_BOM.get(bname, []):
            # Skip items whose primary source is LCSC (already in per-board order_lcsc.csv) unless off-board/pigtail
            part_desc = f"{mfr} {mpn} ({sz}) — {notes}" if mpn else f"{sz} — {notes}"
            add_row((bname, item), f"{bname}:{item} ({mates})", qty, part_desc, mouser, digikey, tme, other)

    for bname, mpn, qty, part_desc, mouser, digikey, tme, refs in (non_lcsc_smd or []):
        add_row(("smd", bname, mpn), f"{bname}:SMD:{mpn} ({refs})", str(qty), part_desc,
                mouser, digikey, tme, "Non-LCSC SMT — procure from Mouser/DigiKey/TME")

    if mech_bom_csv and mech_bom_csv.exists():
        with open(mech_bom_csv, encoding="utf-8") as fh:
            for row in csv.DictReader(fh):
                add_row(
                    ("mech", row["Item"]),
                    f"mech-32ch:{row['Item']} ({row['Category']})",
                    row["Qty"],
                    f"{row['Manufacturer']} {row['MPN']} ({row['Size_or_Spec']}) — {row['Notes']}",
                    row["Mouser_SKU"], row["DigiKey_SKU"], row["TME_SKU"], row["JLCMC_BlueRobotics_Other"],
                )

    with open(out_csv, "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["Item", "Quantity", "Part", "Mouser", "Digi-Key", "TME", "Other sources"])
        for k in order:
            w.writerow(seen[k])
    return len(order)


def _ext_rows(board_name: str) -> list:
    key = "carrier" if board_name.startswith("carrier") else board_name
    return EXTERNAL_BOM.get(key, [])


def write_external_bom_csv(board_name: str, out_csv: Path) -> None:
    rows = _ext_rows(board_name)
    if not rows:
        return
    with open(out_csv, "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["Item", "Mates_To", "Qty", "Size_or_Spec", "Manufacturer", "MPN",
                    "Mouser_SKU", "DigiKey_SKU", "TME_SKU", "Other_Source", "Notes"])
        for row in rows:
            w.writerow(row)


def write_components_csv(board_name: str, pcb_path: Path, circ, out_csv: Path) -> None:
    b = pcbnew.LoadBoard(str(pcb_path))
    pos = {}
    for fp in b.GetFootprints():
        p = fp.GetPosition()
        pos[fp.GetReference()] = ("Back" if fp.IsFlipped() else "Front",
                                  f"{pcbnew.ToMM(p.x):.2f}", f"{pcbnew.ToMM(p.y):.2f}")
    del b
    with open(out_csv, "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["Ref", "Side", "PosX_mm", "PosY_mm", "Footprint", "Value_Spec", "MPN", "Manufacturer",
                    "LCSC", "Mouser_SKU", "DigiKey_SKU", "TME_SKU", "Subsystem", "Function"])
        for ref, pt in sorted(circ.parts.items(), key=lambda kv: (kv[0][0], int("".join(c for c in kv[0] if c.isdigit()) or 0), kv[0])):
            side, x, y = pos.get(ref, (pt.side, "", ""))
            ps = resolve_part(board_name, ref, pt.kind)
            sub, desc = _describe(board_name, ref, pt.group, pt.kind)
            if desc == f"{pt.kind} ({pt.group})":
                desc = f"{ps.spec} ({pt.group})"
            w.writerow([ref, side, x, y, pt.kind, ps.spec, ps.mpn, ps.mfr,
                        ps.lcsc, ps.mouser, ps.digikey, ps.tme, sub, desc])
        for item, mates, _, sz, mfr, mpn, mouser, digikey, tme, other, notes in _ext_rows(board_name):
            w.writerow([item, f"Off-board ({mates})", "", "", sz, sz, mpn, mfr,
                        other, mouser, digikey, tme, "External BOM", notes])
