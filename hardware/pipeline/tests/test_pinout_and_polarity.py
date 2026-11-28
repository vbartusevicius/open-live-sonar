"""Independent datasheet pinout, 3D F.Cu/B.Cu pad chirality, diode/TVS/Zener polarity, I2C address uniqueness,
and passive topology verification directly on the routed .kicad_pcb files across all 5 boards."""

import math
import sys
from pathlib import Path

import pcbnew

ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT / "hardware" / "pipeline"), str(ROOT / "mechanical")]

from fls_pcb.part_catalog import resolve_part  # noqa: E402

PCB_DIR = ROOT / "build" / "pcb" / "v2-1row-120deg"
BOARDS = ("rx-front-32", "rx-adc-32", "tx-board", "carrier", "carrier-128", "pocket-poe")

RAILS_3V3 = {"+3V3", "+3V3_IN", "+3V3_CLK", "AVDD", "DVDD"}
RAILS_5V = {"+5V", "+5V_IN", "+5V_FILT", "+5VA", "+5V_TR", "CHG_REGN", "+5V_ANA", "+5V_ANA_S1", "+5V_ANA_S2", "+5V_ANA_S3", "+5V_ANA_S4"}
GNDS = {"GND", "TX_RTN"}


def _pads_map(fp) -> dict:
    return {p.GetNumber(): p.GetNetname() for p in fp.Pads()}


def _mount_view_xy(fp, pad) -> tuple:
    """Pad (x, y) relative to footprint center as seen looking onto the mounting face (+X right, +Y down)."""
    dx = pcbnew.ToMM(pad.GetPosition().x - fp.GetPosition().x)
    dy = pcbnew.ToMM(pad.GetPosition().y - fp.GetPosition().y)
    return (-dx if fp.IsFlipped() else dx, dy)


def test_3d_pad_winding_chirality_on_fcu_and_bcu():
    """Ensure multi-pin ICs are never mirrored on F.Cu or B.Cu: pins 1..N must wind counter-clockwise in mount view."""
    ccw_kinds = {
        "vssop10", "tssop14", "soic8", "soic8_ep", "qfn12_4x4", "qfn16_35x4", "tqfp32_5x5",
        "lga14_25x3", "lga16_3x3", "wson6_3x3", "sot23_3", "sot23_5", "sot23_6", "tcxo_3225", "sot223_hv",
    }
    for bname in BOARDS:
        board = pcbnew.LoadBoard(str(PCB_DIR / bname / f"{bname}-routed.kicad_pcb"))
        for fp in board.GetFootprints():
            kind = str(fp.GetFPID().GetLibItemName())
            ref = fp.GetReference()
            if kind in ccw_kinds:
                pts_by_num = {int(p.GetNumber()): _mount_view_xy(fp, p) for p in fp.Pads() if p.GetNumber().isdigit()}
                pts = [pts_by_num[k] for k in sorted(pts_by_num)]
                # Shoelace signed area in right-handed (+X right, +Y down): CCW on screen has negative signed area!
                signed_area = 0.5 * sum(x0 * y1 - x1 * y0 for (x0, y0), (x1, y1) in zip(pts, pts[1:] + pts[:1]))
                assert signed_area < -0.2, f"{bname} {ref} ({kind}, flip={fp.IsFlipped()}) pads are MIRRORED (area={signed_area:.2f})"
            elif kind == "bga24_6x8":
                # Verify BGA top-view handedness: vector (A2->A5) cross (A2->E2) < 0 in (+X right, +Y down) mount view
                pm = {p.GetNumber(): _mount_view_xy(fp, p) for p in fp.Pads()}
                vx = (pm["A5"][0] - pm["A2"][0], pm["A5"][1] - pm["A2"][1])
                vy = (pm["E2"][0] - pm["A2"][0], pm["E2"][1] - pm["A2"][1])
                cross = vx[0] * vy[1] - vx[1] * vy[0]
                assert cross > 4.0, f"{bname} {ref} BGA-24 ball grid is MIRRORED (cross={cross:.2f})"


def test_independent_ic_datasheet_pinouts_across_all_5_boards():
    """Verify every IC, MOSFET, oscillator, and transformer pin against manufacturer datasheet electrical roles."""
    for bname in BOARDS:
        board = pcbnew.LoadBoard(str(PCB_DIR / bname / f"{bname}-routed.kicad_pcb"))
        i2c_addrs_used = set()

        for fp in board.GetFootprints():
            ref = fp.GetReference()
            kind = str(fp.GetFPID().GetLibItemName())
            pm = _pads_map(fp)
            mpn = resolve_part(bname, ref, kind).mpn

            if mpn == "OPA2836IDGSR":
                # TI OPA2836 DGS-10: 1=OUT1, 2=IN1-, 3=IN1+, 4=PD1, 5=VS-, 6=PD2, 7=IN2+, 8=IN2-, 9=OUT2, 10=VS+
                assert pm["5"] == "GND" and pm["10"] == "+5VA" and pm["4"] == "+5VA" and pm["6"] == "+5VA"
                assert pm["1"] != pm["2"] and pm["9"] != pm["8"] and pm["3"] != "GND" and pm["7"] != "GND"

            elif mpn == "SN74CBT3253CRGYR":
                # TI CBT3253 RGY-16: 1=1OE#, 2=S1, 3..6=1B4..1, 7=1A, 8=GND, 9=2A, 10..13=2B1..4, 14=S0, 15=2OE#, 16=VCC
                assert pm["1"] == "GND" and pm["8"] == "GND" and pm["15"] == "GND" and pm["EP"] == "GND"
                assert pm["16"] == "+5VA" and pm["2"] == "LO_S1" and pm["14"] == "LO_S0"
                assert pm["7"].startswith("MX") and pm["9"].startswith("MX")

            elif mpn == "ADS131M08IPBSR":
                # TI ADS131M08 PBS-32: 13=AGND, 15=AVDD(<=3.6V!), 16=SYNC#, 17=CS#, 18=DRDY#, 19=SCLK, 20=DOUT, 21=DIN, 23=CLKIN, 24=CAP, 25/28=DGND, 26=DVDD
                assert pm["13"] == "GND" and pm["25"] == "GND" and pm["28"] == "GND"
                assert pm["15"] == "AVDD" and pm["26"] == "DVDD" and pm["24"].startswith("CAP")
                assert pm["16"] == "SYNC" and pm["17"] == "CS" and pm["19"] == "SCLK" and pm["21"] == "DIN"
                assert pm["20"].startswith("DOUT") and pm["23"] == "CLKIN"

            elif mpn == "SN74LVC125APWR":
                # TI LVC125A PW-14: 1,4,10,13=OE#; 2->3, 5->6, 9->8, 12->11; 7=GND; 14=VCC(<=3.6V)
                assert pm["7"] == "GND" and pm["14"] in RAILS_3V3
                for oe in ("1", "4", "10", "13"):
                    assert pm[oe] == "GND" or pm[oe].endswith("_CLK_EN_N")

            elif mpn == "SN74LVC74APWR":
                # TI LVC74A PW-14: 1=1CLR#, 2=1D, 3=1CLK, 4=1PRE#, 5=1Q, 6=1Q#, 7=GND, 8=2Q#, 9=2Q, 10=2PRE#, 11=2CLK, 12=2D, 13=2CLR#, 14=VCC
                assert pm["7"] == "GND" and all(pm[p] == "+3V3_CLK" for p in ("1", "4", "10", "13", "14"))
                assert pm["3"] == "TCXO_16M" and pm["11"] == "TCXO_16M"

            elif mpn == "24LC02BT-I/OT":
                # Microchip 24LC02B SOT-23-5: 1=SCL, 2=VSS, 3=SDA, 4=NC, 5=VCC
                assert pm["1"] == "SCL" and pm["2"] == "GND" and pm["3"] == "SDA" and pm["4"] == "" and pm["5"] in RAILS_3V3

            elif mpn in ("TPS7A2050PDBVR", "TPS7A2045PDBVR", "TPS7A2033PDBVR", "TPS7A2030PDBVR", "LP2985-10DBVR"):
                # TI SOT-23-5 LDO: 1=IN, 2=GND, 3=EN, 4=NC/BYP, 5=OUT
                assert pm["2"] == "GND" and pm["1"] == pm["3"] and pm["4"] == ""
                if mpn.startswith("TPS7A20"):
                    assert pm["1"] in (RAILS_5V | RAILS_3V3)
                else:
                    assert pm["1"] == "+12V_POE" and pm["5"] == "+10V_DRV"

            elif mpn == "REF3025AIDBZR":
                # TI REF3025 SOT-23-3: 1=IN, 2=OUT, 3=GND
                assert pm["1"] in RAILS_5V and pm["2"] == "VREF_2V5" and pm["3"] == "GND"

            elif mpn == "OPA320AIDBVR":
                # TI OPA320 SOT-23-5: 1=OUT, 2=V-, 3=+IN, 4=-IN, 5=V+ (unity buffer: 1==4)
                assert pm["2"] == "GND" and pm["5"] in RAILS_5V and pm["3"] == "VREF_FILT" and pm["1"] == pm["4"] == "VCM_BUF"

            elif mpn == "SN74LVC1G14DBVR":
                # TI LVC1G14 SOT-23-5: 1=NC, 2=A, 3=GND, 4=Y, 5=VCC
                assert pm["1"] == "" and pm["2"] == "SUB_IN" and pm["3"] == "GND" and pm["4"] == "SUB_OSC" and pm["5"] == "+3V3"

            elif mpn == "ASTX-H11-16.384MHZ-T":
                # Abracon 3225 TCXO: 1=Tri-state, 2=GND, 3=OUT, 4=VDD
                assert pm["1"] == "+3V3_CLK" and pm["2"] == "GND" and pm["3"] == "TCXO_16M" and pm["4"] == "+3V3_CLK"

            elif mpn == "IS66WVH32M8DBLL-166B1LI":
                # ISSI FBGA-24 HyperRAM: A3=CS#, A4=RST#, B2=CK, B3/C1/E5=VSS, B4/D1/E4=VCC, C3=RWDS, D3/D2/C4/D4/D5/E3/E2/E1=DQ0..7
                assert pm["A3"].startswith("HR_CS") and pm["A4"] == "HR_RST_N" and pm["B2"] == "HR_CK" and pm["C3"] == "HR_RWDS"
                assert all(pm[b] == "GND" for b in ("B3", "C1", "E5")) and all(pm[b] == "+3V3" for b in ("B4", "D1", "E4"))
                for bit, ball in enumerate(("D3", "D2", "C4", "D4", "D5", "E3", "E2", "E1")):
                    assert pm[ball] == f"HR_DQ{bit}"

            elif mpn == "LMR14030SDDAR":
                # TI LMR14030 HSOIC-8: 1=BOOT, 2=VIN, 3=EN, 4=RT/SYNC, 5=FB, 6=SS, 7=GND, 8=SW, EP=GND
                assert pm["7"] == "GND" and pm["EP"] == "GND" and pm["2"] == pm["3"]
                assert pm["1"].endswith("_BOOT") and pm["4"].endswith(("_SYNC", "_RT")) and pm["5"].endswith("_FB")
                assert pm["6"].endswith("_SS") and pm["8"].endswith("_SW")

            elif mpn == "ICM-42688-P":
                # TDK ICM-42688-P LGA-14: 1=AD0(0->0x68), 4=INT1, 5=VDDIO, 6=GND, 8=VDD, 9=CLKIN, 12=CS(1->I2C), 13=SCL, 14=SDA
                assert pm["1"] == "GND" and pm["6"] == "GND" and all(pm[p] == "+3V3" for p in ("5", "8", "12"))
                assert pm["4"] == "IMU_INT1" and pm["9"] == "IMU_CLK32K" and pm["13"] == "I2C_SCL" and pm["14"] == "SENS_SDA"
                assert all(pm[nc] == "" for nc in ("2", "3", "7", "10", "11"))
                i2c_addrs_used.add(0x68)

            elif mpn == "MMC5983MA":
                # MEMSIC MMC5983MA LGA-16: 1=SCL, 2=VDD, 4=SPI_CS(1->I2C 0x30), 9/11=GND, 10=CAP, 13=VDDIO, 15=INT, 16=SDA
                assert pm["1"] == "I2C_SCL" and pm["16"] == "SENS_SDA" and pm["15"] == "MAG_INT" and pm["10"] == "MAG_CAP"
                assert pm["9"] == "GND" and pm["11"] == "GND" and all(pm[p] == "+3V3" for p in ("2", "4", "13"))
                i2c_addrs_used.add(0x30)

            elif mpn == "ADS1115IDGSR":
                # TI ADS1115 VSSOP-10: 1=ADDR(GND->0x48), 2=ALERT, 3=GND, 4..7=AIN0..3, 8=VDD, 9=SDA, 10=SCL
                assert pm["1"] == "GND" and pm["3"] == "GND" and pm["8"] == "+3V3"
                assert pm["2"] == "HK_ALRT" and pm["9"] == "SENS_SDA" and pm["10"] == "I2C_SCL"
                i2c_addrs_used.add(0x48)

            elif mpn == "HDC2080DMBR":
                # TI HDC2080 WSON-6: 1=SDA, 2=GND, 3=ADDR(GND->0x40), 4=DRDY/INT, 5=VDD, 6=SCL
                assert pm["1"] == "SENS_SDA" and pm["2"] == "GND" and pm["3"] == "GND"
                assert pm["4"] == "HUM_INT" and pm["5"] == "+3V3" and pm["6"] == "I2C_SCL"
                i2c_addrs_used.add(0x40)

            elif mpn == "MCP4725A0T-E/CH":
                # Microchip MCP4725A0 SOT-23-6: 1=VOUT, 2=VSS, 3=VDD, 4=SDA, 5=SCL, 6=A0(GND->0x60)
                assert pm["1"] == "HV_CTRL" and pm["2"] == "GND" and pm["3"] == "+3V3"
                assert pm["4"] == "SENS_SDA" and pm["5"] == "I2C_SCL" and pm["6"] == "GND"
                i2c_addrs_used.add(0x60)

            elif mpn == "LM5001MAX/NOPB":
                # TI LM5001 SOIC-8: 1=SW, 2=VIN, 3=VCC, 4=GND, 5=RT, 6=FB, 7=COMP, 8=EN
                assert pm["1"] == "BST_PRI_SW" and pm["2"] == "+12V_POE" and pm["3"] == "BST_VCC" and pm["4"] == "GND"
                assert pm["5"] == "BST_RT" and pm["6"] == "BST_FB" and pm["7"] == "BST_COMP" and pm["8"] == "HV_HW_EN"

            elif mpn == "LM393BIDR":
                # TI LM393B SOIC-8 (SLCS005AH Table 4-1): 1=1OUT, 2=1IN-, 3=1IN+, 4=GND, 5=2IN+, 6=2IN-, 7=2OUT, 8=VCC!
                if bname == "pocket-poe":
                    assert pm["1"] == "BAT_LOW_N" and pm["2"] == "VREF_2V5" and pm["3"] == "VBAT_SNS" and pm["4"] == "GND"
                    assert pm["5"] == "UVLO_SNS" and pm["6"] == "VREF_2V5" and pm["7"] == "UVLO_EN" and pm["8"] == "CHG_REGN"
                else:
                    assert pm["1"] == pm["7"] == "HV_TRIP_N" and pm["4"] == "GND" and pm["8"] == "+5V"
                    assert pm["2"] == "HV_SNS_P" and pm["3"] == "VREF_2V5" and pm["5"] == "HV_SNS_N" and pm["6"] == "HV_NEG_TH"

            elif mpn == "MD1213K6-G":
                # Microchip MD1213 QFN-12: 1=INA, 2=VL, 3=INB, 4=GND, 5=VSS1, 6=VSS2, 7=OUTB, 8=VH, 9=OUTA, 10=VDD2, 11=VDD1, 12=OE
                assert pm["1"] == "TX_INA" and pm["3"] == "TX_INB" and pm["12"] == "HV_HW_EN"
                assert all(pm[p] == "GND" for p in ("2", "4", "5", "6", "EP"))
                assert all(pm[p] == "+10V_DRV" for p in ("8", "10", "11"))
                assert pm["9"] == "DRV_OUTA" and pm["7"] == "DRV_OUTB"

            elif mpn == "BSP92PH6327XTSA1":
                # Infineon -250V P-MOSFET SOT-223: 1=Gate, 2=Drain, 3=Source(+HV!), 4=Drain
                assert pm["1"] == "HV_GP" and pm["2"] == pm["4"] == "TX_DRV" and pm["3"] == "+HV"

            elif mpn == "CH224K":
                assert pm["EP"] == "GND" and pm["1"] == "PD_VDD" and pm["8"] == "PD_VSNS" and pm["10"] == "PD_PG_N"
                assert pm["4"] == "USB_DP" and pm["5"] == "USB_DM" and pm["6"] == "USB_CC2" and pm["7"] == "USB_CC1"

            elif mpn == "BQ25798RQMR":
                # TI BQ25798RQMR VQFN-29: 1=STAT,2/3=VBUS,4=BT1,5=REGN,6=D+,7=D-,8/9=VAC,13=CE#,16=TS,18/22/23=BAT,20=PROG,25=SYS,26=SW2,27=GND,28=SW1,29=PMID
                assert pm["1"] == "CHG_STAT_N" and pm["2"] == pm["3"] == pm["8"] == pm["9"] == "VBUS_IN"
                assert pm["5"] == "CHG_REGN" and pm["6"] == "USB_DP" and pm["7"] == "USB_DM"
                assert pm["13"] == pm["27"] == "GND" and pm["16"] == "CHG_TS" and pm["20"] == "CHG_PROG"
                assert pm["18"] == pm["22"] == pm["23"] == "VBAT_4S" and pm["25"] == "VSYS_NVDC"
                assert pm["26"] == "CHG_SW2" and pm["28"] == "CHG_SW1" and pm["29"] == "CHG_PMID"

            elif mpn == "HY2213-BB3A":
                # HYCON HY2213-BB3A SOT-23-6: 2=VDD (cell+), 3=VSS (cell-), 6=OUT (balance gate)
                assert pm["2"] and pm["3"] and pm["2"] != pm["3"] and pm["6"].startswith("BAL_G")

            elif mpn == "AO3400A":
                # AO3400A SOT-23-3: 1=Gate, 2=Source, 3=Drain
                if ref == "Q8":
                    assert pm["1"] == "UVLO_EN" and pm["2"] == "GND" and pm["3"] == "UVLO_Q8D"
                else:
                    assert pm["1"].startswith("BAL_G") and pm["3"].startswith("BAL_D") and pm["2"]

            elif mpn == "AO3401A":
                # AO3401A P-Ch SOT-23-3: 1=Gate, 2=Source(VBUS_PRE), 3=Drain(VBUS_SW)
                assert pm["1"] == "UVLO_PG" and pm["2"] == "VBUS_PRE" and pm["3"] == "VBUS_SW"

            elif mpn == "SRV05-4":
                # ON Semi SRV05-4 (5V) MUST sit on isolated TR3000 PHY side of T1 (0V DC, never 24V PoE cable side!)
                assert pm["2"] == "GND" and pm["5"] == "ESD_VP"
                assert all(pm[p].startswith("TR_D") for p in ("1", "3", "4", "6"))

            elif mpn == "XL-5050RGBC":
                # XINGLIGHT XL-5050RGBC (C2843868): 1=B-, 2=R-, 3=G-, 4=G+, 5=R+, 6=B+
                assert pm["4"] == pm["5"] == pm["6"] and pm["4"] in ("CHG_REGN", "+5V_TR")
                assert pm["1"].endswith("_B") and pm["2"].endswith("_R") and pm["3"].endswith("_G")

            elif mpn == "STN3NF25":
                # ST 250V N-MOSFET SOT-223: 1=Gate, 2=Drain, 3=Source(-HV!), 4=Drain
                assert pm["1"] == "HV_GN" and pm["2"] == pm["4"] == "TX_DRV" and pm["3"] == "-HV"

        if bname.startswith("carrier"):
            assert i2c_addrs_used == {0x30, 0x40, 0x48, 0x60, 0x68}, f"{bname} I2C bus collision/missing: {i2c_addrs_used}"


def test_diode_led_tvs_zener_polarity_and_passives_topology():
    """Verify Pin 1 (Anode) vs Pin 2 (Cathode) polarity + silkscreen cathode bar on all diodes, and no shorted passives."""
    # Expected (Anode_Pin1_Net, Cathode_Pin2_Net) on carrier & carrier-128
    expected_diodes = {
        "D400": ("POE_RAW_P", "+12V_RAW"),   # PoE bridge upper-A: conducts into +12V_RAW
        "D401": ("POE_RAW_N", "+12V_RAW"),   # PoE bridge upper-B: conducts into +12V_RAW
        "D402": ("GND", "POE_RAW_P"),        # PoE bridge lower-A: conducts from GND
        "D403": ("GND", "POE_RAW_N"),        # PoE bridge lower-B: conducts from GND
        "D404": ("GND", "+12V_RAW"),         # SMBJ28A unidirectional TVS: Cathode MUST be on +12V_RAW, Anode on GND!
        "D606": ("HV_HW_EN", "HV_TRIP_N"),   # Pulls HV_HW_EN low immediately when active-low HV_TRIP_N trips to 0 V
        "D600": ("HV_SECP", "+HV"),          # Positive HV rail rectifier
        "D601": ("-HV", "HV_SECN"),          # Negative HV rail rectifier
        "D602": ("HV_GP", "+HV"),            # P-FET gate DC-restorer & -12 V Zener clamp (Source = +HV)
        "D603": ("-HV", "HV_GN"),            # N-FET gate DC-restorer & +12 V Zener clamp (Source = -HV)
        "D604": ("TX1_HV", "+HV"),           # Output clamp to +HV
        "D605": ("-HV", "TX1_HV"),           # Output clamp from -HV
        "D610": ("HV_LED_A", "TX_RTN"),      # Red HV-present LED: Anode -> HV_LED_A, Cathode -> TX_RTN
        # pocket-poe BQ25798 SMBJ28A + LMR14030 catch + 4x 1S-PCM reverse-bypass Schottkys
        "D4": ("GND", "VBUS_IN"),
        "D5": ("GND", "B5_SW"),
        "D12": ("GND", "BAT_B1"),
        "D13": ("BAT_B1", "BAT_B2"),
        "D14": ("BAT_B2", "BAT_B3"),
        "D15": ("BAT_B3", "VBAT_4S"),
    }
    for bname in BOARDS:
        board = pcbnew.LoadBoard(str(PCB_DIR / bname / f"{bname}-routed.kicad_pcb"))
        for fp in board.GetFootprints():
            ref = fp.GetReference()
            kind = str(fp.GetFPID().GetLibItemName())
            pm = _pads_map(fp)

            if kind == "sot23_3" and ref.startswith("D"):
                # BAV99: 1=Anode1(GND), 2=Cathode2(+5VA/+3V3), 3=Common(Signal)
                assert pm["1"] == "GND" and pm["2"] in (RAILS_5V | RAILS_3V3) and pm["3"] not in (GNDS | RAILS_5V | RAILS_3V3)

            elif kind in ("sod123", "sod123_hv", "smb", "led0805"):
                assert expected_diodes[ref] == (pm["1"], pm["2"]), f"{bname} {ref} REVERSED POLARITY: {(pm['1'], pm['2'])}"
                # Verify physical silkscreen cathode bar sits closer to Pin 2 (Cathode) than Pin 1 (Anode)
                p1_pos = next(p.GetPosition() for p in fp.Pads() if p.GetNumber() == "1")
                p2_pos = next(p.GetPosition() for p in fp.Pads() if p.GetNumber() == "2")
                silk_segs = [g for g in fp.GraphicalItems() if g.GetLayer() in (pcbnew.F_SilkS, pcbnew.B_SilkS)
                             and g.GetClass() == "PCB_SHAPE"]
                assert len(silk_segs) >= 3, f"{bname} {ref} ({kind}) missing silkscreen cathode bar!"
                # One of the 3 segments is perpendicular to the pad axis and lies near Pin 2
                dists_p2 = [math.hypot(pcbnew.ToMM((g.GetStart().x + g.GetEnd().x) // 2 - p2_pos.x),
                                       pcbnew.ToMM((g.GetStart().y + g.GetEnd().y) // 2 - p2_pos.y)) for g in silk_segs]
                dists_p1 = [math.hypot(pcbnew.ToMM((g.GetStart().x + g.GetEnd().x) // 2 - p1_pos.x),
                                       pcbnew.ToMM((g.GetStart().y + g.GetEnd().y) // 2 - p1_pos.y)) for g in silk_segs]
                assert min(dists_p2) + 0.3 < min(dists_p1), f"{bname} {ref} silkscreen cathode bar on wrong end!"

            elif ref[0] in ("R", "C", "L") and not ref.startswith("LED"):
                assert len(pm) == 2 and pm["1"] and pm["2"] and pm["1"] != pm["2"], f"{bname} {ref} shorted/open: {pm}"
