#!/usr/bin/env python3
"""Generate end-to-end hardware-to-FPGA-to-FTP signal flow & firmware block diagram SVG.

    python3 tools/drawings/fpga_signal_flow.py
    -> build/drawings/v2-1row-120deg/fpga-signal-flow.svg
"""

from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "build" / "drawings" / "v2-1row-120deg" / "fpga-signal-flow.svg"

W, H = 1600, 960
ELEMENTS: list[str] = []


def _esc(s: str) -> str:
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def box(x: float, y: float, w: float, h: float, title: str, lines: list[str],
        fill: str = "#ffffff", stroke: str = "#2c3e50", title_fill: str = "#1a252f", rx: float = 8) -> None:
    ELEMENTS.append(
        f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" '
        f'fill="{fill}" stroke="{stroke}" stroke-width="1.8"/>'
    )
    ELEMENTS.append(
        f'<text x="{x + 10}" y="{y + 20}" font-size="13" font-weight="bold" fill="{title_fill}">'
        f'{_esc(title)}</text>'
    )
    for idx, ln in enumerate(lines):
        ELEMENTS.append(
            f'<text x="{x + 10}" y="{y + 38 + idx * 15}" font-size="11" fill="#2c3e50">{_esc(ln)}</text>'
        )


def zone(x: float, y: float, w: float, h: float, title: str, fill: str, stroke: str) -> None:
    ELEMENTS.append(
        f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="12" '
        f'fill="{fill}" stroke="{stroke}" stroke-width="2" stroke-dasharray="6,4"/>'
    )
    ELEMENTS.append(
        f'<text x="{x + 14}" y="{y + 22}" font-size="14" font-weight="bold" fill="{stroke}">'
        f'{_esc(title)}</text>'
    )


def arrow(x1: float, y1: float, x2: float, y2: float, color: str = "#1f5fbf",
          label: str = "", lx: float | None = None, ly: float | None = None, dash: str = "") -> None:
    d = f' stroke-dasharray="{dash}"' if dash else ""
    ELEMENTS.append(
        f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{color}" '
        f'stroke-width="2"{d} marker-end="url(#arr-{color.lstrip("#")})"/>'
    )
    if label:
        tx = lx if lx is not None else (x1 + x2) / 2
        ty = ly if ly is not None else (y1 + y2) / 2 - 5
        ELEMENTS.append(
            f'<text x="{tx}" y="{ty}" font-size="10.5" font-weight="bold" '
            f'text-anchor="middle" fill="{color}">{_esc(label)}</text>'
        )


def build_svg() -> str:
    ELEMENTS.clear()

    # Title banner
    ELEMENTS.append(
        '<text x="24" y="34" font-size="20" font-weight="bold" fill="#1a1a1a">'
        'Open Live Sonar — Signal Flow: Water → Analog Front-End → Colorlight i9 (ECP5) → Cat6 FTP → Pocket Pod</text>'
    )
    ELEMENTS.append(
        '<text x="24" y="54" font-size="12" fill="#555555">'
        'Baseline v2-1row-120deg (512 kHz, 1.49 mm pitch, 32ch 1-slot carrier / 128ch 1..4-slot carrier-128, '
        'LFE5U-45F-6BG381C + W25Q64 Multiboot OTA)</text>'
    )

    # Outer zones
    zone(20, 72, 330, 860, "1. WET FRONT & SPLIT RX MODULES (×1..4)", "#eef6fb", "#1f5fbf")
    zone(368, 72, 290, 860, "2. CARRIER ANALOG / TX / SENSORS", "#fdf4ec", "#b35c00")
    zone(676, 72, 620, 860, "3. COLORLIGHT i9 v7.2 (ECP5 LFE5U-45F GATEWARE)", "#eef8f0", "#1f6e45")
    zone(1314, 72, 266, 860, "4. CAT6 FTP & DRY POD", "#f5effa", "#6c3483")

    # Zone 1: Acoustic front & RX split boards
    box(36, 110, 298, 128, "Vendor PZT Array Plate (6.80 mm)", [
        "1.0 mm soft PU + 1.5 mm λ/4 + 4.3 mm PZT",
        "32×1 (51.7×57.2 mm) or 128×1 (194.7×57.2 mm)",
        "1.49 mm pitch -> 120° fan, ~2.8° thin slab",
        "32 signal + 4 GND gold spring pins / slot",
        "SUS304 L-bezel + Hard-PU + 2.5 mm O-ring",
    ], fill="#e3d3ef", stroke="#5a2a7d")

    box(36, 268, 298, 148, "rx-front-32 (4-layer, 0 digital clocks)", [
        "32× 10 nF C0G + 100 Ω R_prot + BAV99 clamp",
        "Stage 1: 16× OPA2836 (+20 dB low-noise LNA)",
        "Stage 2: 16× OPA2836 (+20 dB MFB LPF <700 kHz)",
        "1 pF CAL injection cap per ch (CAL_DRV)",
        "Quiet +5V_ANA_S1..4 LDO + VCM 2.50 V bias",
        "100-pin 0.4 mm B2B J2 (interleaved GND)",
    ], fill="#ffffff", stroke="#1f5fbf")

    box(36, 448, 298, 168, "rx-adc-32 (4-layer, per 32-ch slot)", [
        "16× SN74CBT3253 quadrature Tayloe mixers",
        "Driven by 512 kHz Gray LO_S0 / LO_S1",
        "8× ADS131M08 (24-bit, 8-ch simultaneous)",
        "32 kSPS (OSR=128), PGA=1, Global-Chop OFF",
        "4 complex (I,Q) sonar channels per ADC",
        "U511 24LC02B slot EEPROM (0x50 on S*_SDA)",
        "J1 50-pin stacker -> 8 parallel DOUT0..7",
    ], fill="#ffffff", stroke="#1f5fbf")

    box(36, 650, 298, 120, "Separate PZT-4 TX Strip + tx-board", [
        "5.5 × 57.2 mm low-loss PZT-4 (tan δ ≤ 0.4%)",
        "Wide ±60° TX fan, Q ≤ 12 (≥43 kHz BW)",
        "50–200 Vpp CW (60 µs) or LFM CHIRP (1.5 ms)",
        "J10 250 V JST-XH HV harness from carrier",
    ], fill="#fdecea", stroke="#c0392b")

    box(36, 796, 298, 114, "Water & Enclosure Sensors", [
        "J8: 20×40 mm Cu foil -> U53 SUB_OSC (J19)",
        "   ~85 kHz submerged vs ~250 kHz dry air",
        "J7: Bezel 10 kΩ NTC -> water temp (c(T))",
        "U54: HDC2080 internal leak / RH alarm",
    ], fill="#e8f6f3", stroke="#117864")

    # Zone 2: Carrier board hardware
    box(384, 110, 258, 152, "Coherent Clock Star (F.Cu Quiet)", [
        "Y1 16.384 MHz TCXO -> J5 Pin 89 (J20)",
        "U31 LVC74A: /2 -> 8.192 MHz ADC CLKIN",
        "U32 LVC74A: crystal-edge LO_S0/S1 retime",
        "U33..37 LVC125A + 27 Ω source terms",
        "128ch: S1..S4_CLK_EN_N Hi-Z empty slots",
        "U40/U41 LMR14030 synced @ 2.048 MHz",
    ], fill="#f8eefc", stroke="#8e44ad")

    box(384, 286, 258, 134, "J1..J4 Stackers -> J5 SODIMM-200", [
        "32ch carrier: 1 slot (J1), SPI_DIN",
        "128ch carrier-128: 4 slots (J1..J4),",
        "   supports 1, 2, 3, or 4 populated modules",
        "Per-slot: DOUT0..7, CS, DRDY, SDA, CLK_EN#",
        "TE 1827341-4 8 mm socket (FPGA facing lid)",
    ], fill="#ffffff", stroke="#b35c00")

    box(384, 444, 258, 118, "64 MB HyperRAM + I2C Sensors", [
        "U20/U21: 2×32 MB IS66WVH32M8DBLL (CS0/1)",
        "U50: ICM-42688-P IMU (0x68, 32.768 kHz)",
        "U51: MMC5983MA Mag (0x30) · U52: ADS1115",
        "U60: MCP4725 HV DAC (0x60) · U54: HDC2080",
    ], fill="#ffffff", stroke="#b35c00")

    box(384, 588, 258, 178, "50–200 Vpp CHIRP TX Pulser (HV_BOX)", [
        "LM5001 75 V flyback + DA2032 -> ±25..±100 V",
        "30 µF/rail (>=22 µF) + 99.8 kΩ <3.6 s bleed",
        "MD1213 + Q1/Q2 250 V FETs + 880 µH + 240 Ω",
        "U62 LM393B independent ±110 V HW OVP",
        "   trips HV_TRIP_N & cuts HV_HW_EN w/o FW",
        "RT1 pulser NTC -> ADS1115 over-temp trip",
    ], fill="#fdecea", stroke="#c0392b")

    box(384, 792, 258, 118, "Ethernet Magnetics & Passive PoE", [
        "T1 G2474CE 1.5 kVrms 1000BASE-T xfmr",
        "J5 even pins 16..36 -> Colorlight ETH2",
        "D400..403 bridge + SMBJ28A -> +12V_POE",
        "FTP shield FLOATING in wet head!",
    ], fill="#f5effa", stroke="#6c3483")

    # Zone 3: Inside Colorlight i9 ECP5 Gateware
    box(694, 110, 282, 118, "ClockTree & ClockGatePolicy", [
        "16.384 MHz (J20 PCLKT2_0) single clock",
        "BUCK_SYNC_2M (2.048 MHz) · IMU (32.768 kHz)",
        "512 kHz Gray LO_S0/S1 · 1 MHz timestamp_us",
        "32ch StaticClockGate / 128ch PerSlotClockGate",
    ], fill="#f8eefc", stroke="#8e44ad")

    box(996, 110, 282, 118, "SensorHub & PingScheduler FSM", [
        "I2cMaster probes S1..S4_SDA 24LC02B (0x50)",
        "Auto-detects 1..4 slots -> slot_present_mask",
        "FSM: BOOT_PROBE -> INIT_ADCS -> HV_CHARGE",
        "  -> JITTER -> TX -> BLANK -> RX -> STREAM",
    ], fill="#ffffff", stroke="#1f6e45")

    box(694, 254, 282, 146, "RxSlotBank (1..4 × Ads131m08Slot)", [
        "Boot WREG: CFG=0x0600 (Global-Chop OFF)",
        "DRDY↓ clocks 8 parallel DOUT lanes / slot",
        "Captures 32×(I,Q) Q15/slot in 14.6 µs",
        "Skips empty slots (idle-high DRDY ignored)",
        "Serializes global ch 0..31 or 0..127 stream",
    ], fill="#e8f4fd", stroke="#1f5fbf")

    box(996, 254, 282, 146, "Fixed-Point Q15 DSP Pipeline", [
        "1. DcCalStage: static DC sub + Q15 cal mul",
        "2. MatchedFilterFir: CW / LFM CHIRP FIR",
        "3. BistaticDasBeamformerRtl (or RawIq)",
        "   Complex MAC + Hann + Coherence Factor",
        "Bit-exact vs C++20 dsp/ golden vectors!",
    ], fill="#e8f4fd", stroke="#1f5fbf")

    box(694, 428, 282, 152, "CompositeSafetySupervisor (5 Rules)", [
        "• HardwareOvpInterlock (HV_TRIP_N sticky)",
        "• SubmersionInterlock (SUB_OSC fail-safe)",
        "• OverTempInterlock (pulser NTC raw max)",
        "• LeakHumidityInterlock (HUM_INT latch)",
        "• OtaActiveInterlock (locks HV/TX on OTA)",
        "Clamps 50–200 Vpp, ramps ≤ 20 V / ping",
    ], fill="#fdecea", stroke="#c0392b")

    box(996, 428, 282, 152, "TxPulserController (Strategy)", [
        "CwBurstStrategy (512 kHz short near-field)",
        "LfmChirpStrategy (504–520 kHz NCO sweep)",
        "Hard dead-time guard (TX_INA & TX_INB = 0)",
        "RX blanking window + 16-bit LFSR jitter",
        "Immediate cut-off when tx_inhibit == 1",
    ], fill="#fdecea", stroke="#c0392b")

    box(694, 608, 282, 134, "HyperRamController (64 MB)", [
        "Dual-CS: addr[25] -> HR_CS0_N / HR_CS1_N",
        "48-bit HyperBus CA + latency + 16-bit burst",
        "Stores beam frames for 16–32 ping",
        "Slow-Time Doppler & IMU stabilization",
    ], fill="#ffffff", stroke="#1f6e45")

    box(996, 608, 282, 134, "Fls1Framer + RgmiiUdpTx / Rx", [
        "TX: FLS1 v1.0 header + payload + IEEE CRC32",
        "    wrapped in Eth II + IPv4 + UDP + FCS",
        "RX: nibbles -> strip Eth/IP/UDP -> FLS1 CRC32",
        "ETH2 PHY1 (B50612D): G1..J3 TX, H2..P1 RX",
    ], fill="#f5effa", stroke="#6c3483")

    box(694, 768, 584, 142, "Over-FTP Multiboot OTA Updater + W25Q64JVSIQ (8 MB Flash)", [
        "OtaUpdater FSM: BEGIN -> ERASE_BLOCK -> WRITE_PAGE (256 B) -> VERIFY (HW CRC32) -> REBOOT",
        "W25q64FlashController: CS=R2, MOSI=W2, MISO=V2, SCK=ECP5 USRMCLK primitive",
        "HARD RTL GUARD: refuses any erase/write at addr < 0x200000 (Golden @ 0x000000 unbrickable!)",
        "One-time bench bootstrap via MuseLab Ext-Board pogo JTAG -> ecpmulti 64-Mbit multiboot image",
    ], fill="#fff9e6", stroke="#b7950b")

    # Zone 4: Cat6 FTP & Dry Pocket Pod
    box(1330, 140, 234, 188, "Potted Cat6 FTP (5–10 m)", [
        "OBO V-TEC VM12+ / VM16+ IP68",
        "TIA/EIA-568B 4-pair 1000BASE-T",
        "UP (Head -> Pod): UDP port 5120",
        "  • BEAM_FRAME (mag + meta)",
        "  • IQ_BLOCK (raw debug)",
        "  • STATUS + ACK / ERROR",
        "DOWN (Pod -> Head):",
        "  • CONTROL + OTA_CMD",
        "  • +13–17 V passive PoE (4/5,7/8)",
    ], fill="#ffffff", stroke="#6c3483")

    box(1330, 388, 234, 210, "Wader-Pocket Pod (ASA IP65)", [
        "pocket-poe PCB + 4S 606090 pack",
        "  • BQ25798 5–20 V USB-C charger",
        "  • CH224K PD + 4S BMS + 11.5V UVLO",
        "  • G2474CE PoE tee (shield -> GND!)",
        "Cudy TR3000 (MT7981B OpenWrt)",
        "  • AX3000 5 GHz Wi-Fi 6 AP bridge",
        "  • 500+ Mbit/s transparent UDP",
        "  • Zero custom dry-box firmware",
    ], fill="#eef8f0", stroke="#1f6e45")

    box(1330, 658, 234, 230, "Android App / Dev Laptop", [
        "5 GHz Wi-Fi 6 (FLS1 UDP / WS)",
        "Android App (Capacitor + WASM):",
        "  • Same C++20 dsp/ compiled WASM",
        "  • TVG, CFAR, tracking, WebGL2",
        "  • ±0.1° IMU level + phone GPS",
        "Dev PC:",
        "  • python3 tools/ota_flash.py",
        "  • Flashes .bit over Wi-Fi->FTP",
        "    in ~3–4 s (head stays sealed!)",
    ], fill="#e8f4fd", stroke="#1f5fbf")

    # Signal flow arrows
    arrow(185, 238, 185, 268, "#1f5fbf", "µV echo")
    arrow(185, 416, 185, 448, "#1f5fbf", "J2 100P (+40 dB)")
    arrow(334, 515, 384, 370, "#1f5fbf", "J1 50P", 356, 425)
    arrow(642, 340, 694, 325, "#1f5fbf", "DOUT0..7")
    arrow(976, 325, 996, 325, "#1f5fbf")
    arrow(1137, 400, 1137, 608, "#1f5fbf", "Beam / IQ", 1175, 595)
    arrow(996, 390, 880, 608, "#1f6e45", "Doppler buf", 910, 595, dash="4,3")

    # Clocks & safety arrows
    arrow(694, 165, 642, 165, "#8e44ad", "LO/CLK")
    arrow(384, 195, 334, 470, "#8e44ad", "Star", 355, 285)
    arrow(334, 835, 694, 495, "#c0392b", "SUB_OSC / NTC / HUM", 510, 780, dash="4,3")
    arrow(976, 495, 996, 495, "#c0392b", "inhibit")
    arrow(996, 560, 642, 650, "#c0392b", "TX_INA/B + HV_EN", 666, 578)
    arrow(384, 690, 334, 700, "#c0392b", "200 Vpp")

    # OTA & Ethernet arrows
    arrow(1137, 742, 1137, 768, "#b7950b", "OTA_CMD / ACK", 1192, 758)
    arrow(835, 768, 835, 580, "#c0392b", "ota_active", 795, 598, dash="4,3")
    arrow(1278, 675, 1330, 260, "#6c3483", "RGMII", 1304, 460)
    arrow(1447, 328, 1447, 388, "#6c3483", "Cat6 FTP + PoE", 1508, 362)
    arrow(1447, 598, 1447, 658, "#1f5fbf", "Wi-Fi 6 (5 GHz)", 1508, 632)

    markers = "".join(
        f'<marker id="arr-{c}" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto">'
        f'<path d="M 0 1 L 10 5 L 0 9 z" fill="#{c}"/></marker>'
        for c in ("1f5fbf", "1f6e45", "8e44ad", "c0392b", "6c3483", "b7950b")
    )
    body = "\n  ".join(ELEMENTS)
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" '
        f'font-family="DejaVu Sans, Arial, sans-serif">\n'
        f'  <defs>{markers}</defs>\n'
        f'  <rect width="{W}" height="{H}" fill="#fbfcfd"/>\n'
        f'  {body}\n'
        f'</svg>\n'
    )


def main() -> None:
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(build_svg(), encoding="utf-8")
    print(f"Wrote {OUT.relative_to(ROOT)} ({OUT.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
