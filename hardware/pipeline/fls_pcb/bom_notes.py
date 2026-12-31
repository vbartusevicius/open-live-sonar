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
}


def _ext_rows(board_name: str) -> list:
    key = "carrier" if board_name.startswith("carrier") else board_name
    return EXTERNAL_BOM.get(key, [])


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
