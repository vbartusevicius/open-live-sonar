"""Verified Colorlight i9 v7.2 (LFE5U-45F-6BG381C) SODIMM-200 and onboard peripheral ball map.

Sources:
- https://github.com/wuxx/Colorlight-FPGA-Projects/blob/master/colorlight_i9_v7.x.md
- https://github.com/litex-hub/litex-boards/blob/master/litex_boards/platforms/colorlight_i5.py
- docs/decisions/0036-ecp5-capabilities-submersion-sensing-and-bezel-ntc.md
"""

from __future__ import annotations

DEVICE = "LFE5U-45F"
PACKAGE = "CABGA381"
SPEED_GRADE = "6"

# Verified Lattice CABGA381 True Primary Global Clock inputs (ADR-0036)
PCLKT_BALLS = frozenset({"P3", "J20", "J19", "L19", "H2", "G1", "U19"})

# Onboard Colorlight i9 v7.2 fixed pins
ONBOARD_PINS: dict[str, str] = {
    "CLK25_IN": "P3",
    "USER_LED_N": "L2",  # Shared with SODIMM Pin 41 (left unconnected on carrier per ADR-0036)
}

# Onboard W25Q64JVSIQ 8 MB SPI Flash (U31); SCK (U3) is driven via ECP5 USRMCLK primitive
SPI_FLASH_PINS: dict[str, str] = {
    "FLASH_CS_N": "R2",
    "FLASH_MOSI": "W2",
    "FLASH_MISO": "V2",
}

# Broadcom B50612D PHY1 (ETH2, SODIMM even pins 16/18, 22/24, 28/30, 34/36 — active on carrier!)
ETH_PHY_ACTIVE_PINS: dict[str, str] = {
    "ETH_RST_N": "P4",
    "ETH_MDC": "N5",
    "ETH_MDIO": "P5",
    "ETH_TX_CLK": "G1",
    "ETH_TX_CTL": "K1",
    "ETH_TXD0": "G2",
    "ETH_TXD1": "H1",
    "ETH_TXD2": "J1",
    "ETH_TXD3": "J3",
    "ETH_RX_CLK": "H2",
    "ETH_RX_CTL": "P2",
    "ETH_RXD0": "K2",
    "ETH_RXD1": "L1",
    "ETH_RXD2": "N1",
    "ETH_RXD3": "P1",
}

# Complete DDR2-SODIMM-200 GPIO pin -> ECP5 CABGA381 ball map (Colorlight i9 v7.2)
SODIMM_TO_BALL: dict[int, str] = {
    41: "L2",
    42: "R1", 44: "T1", 46: "U1", 48: "Y2",
    49: "K18", 50: "W1", 51: "C18", 52: "V1", 54: "M1",
    57: "T18", 58: "N2", 59: "R18", 60: "N3", 61: "R17", 62: "T2",
    63: "P17", 64: "M3", 65: "M17", 66: "T3", 67: "T17", 68: "R3",
    69: "U18", 70: "N4", 71: "U17", 72: "M4", 73: "P18", 74: "L4",
    75: "N17", 76: "L5", 77: "N18", 78: "P16", 79: "M18", 80: "J16",
    81: "L20", 82: "J18", 83: "L18", 84: "J17", 85: "K20", 86: "H18",
    87: "K19", 88: "H17", 89: "J20", 90: "G18", 91: "J19", 92: "H16",
    93: "H20", 94: "F18", 95: "G20", 96: "G16", 97: "G19", 98: "E18",
    99: "F20", 100: "F17", 101: "F19", 102: "F16", 103: "E20", 104: "E16",
    109: "E19", 110: "E17", 111: "D20", 112: "D18", 113: "D19", 114: "D17",
    115: "C20", 116: "G5", 117: "B20", 118: "D16", 119: "B19", 120: "F5",
    121: "B18", 122: "E6", 123: "A19", 124: "E5", 125: "C17", 126: "F4",
    127: "A18", 128: "E4", 129: "D3", 130: "F1", 131: "C4", 132: "F3",
    133: "B4", 134: "G3", 135: "C3", 136: "H3", 137: "E3", 138: "H4",
    139: "A3", 140: "H5", 141: "C2", 142: "J4", 143: "B1", 144: "J5",
    145: "C1", 146: "K3", 147: "D2", 148: "K4", 149: "D1", 150: "K5",
    151: "E2", 152: "B3", 153: "E1", 154: "A2", 155: "F2", 156: "B2",
}
