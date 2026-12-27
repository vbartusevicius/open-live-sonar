"""Pin map for the 4x64 MIMO capture head -- FROM CONTRACT
/tmp/gate/sonar-contract.md (2026-12-26), NOT provisional anymore.

Port names match Ecp5MimoTop; bus bits are emitted as "NAME[i]" LPF comps.
"""

from __future__ import annotations

from ..platform.colorlight_i9 import ETH_PHY_ACTIVE_PINS, SODIMM_TO_BALL

CONTRACT = True  # from /tmp/gate/sonar-contract.md; no longer provisional

_SDO_L_PINS = [42, 44, 46, 48, 49, 50, 51, 52, 54, 57, 58, 59, 60, 61, 62, 63,
               64, 65, 66, 67, 68, 69, 70, 71, 72, 73, 74, 75, 76, 77, 78, 79]
_SDO_R_PINS = [80, 81, 82, 83, 84, 85, 86, 87, 88, 90, 92, 93, 94, 95, 96, 97,
               98, 99, 100, 101, 102, 103, 104, 109, 110, 111, 112, 113, 114,
               115, 116, 117]

_CONTRACT_SODIMM = {
    "CLK_48M": 89,      # J20, PCLKT
    "SCLK_2M4": 118, "CS_N_2M4": 119, "GAIN_SEL": 120, "CAL": 121,
    "TX_EN": 122, "OVP_FAULT": 123,
    "TX_NCO[0]": 124, "TX_NCO[1]": 125, "TX_NCO[2]": 126, "TX_NCO[3]": 127,
    "I2C_SDA": 129, "I2C_SCL": 130, "NTC_SNS": 131, "FOIL_SNS": 132,
    "HV_MON_P": 133, "HV_MON_N": 134,
}

# i9 onboard SDRAM U18 M12L64322A balls (from wuxx colorlight_i9_v7.2.md)
SDRAM_PINS = {
    "SD_CLK": "B9", "SD_RAS_N": "B10", "SD_CAS_N": "A9", "SD_WE_N": "A10",
    "SD_BA[0]": "B11", "SD_BA[1]": "C8",
    "SD_A[0]": "B13", "SD_A[1]": "C14", "SD_A[2]": "A16", "SD_A[3]": "A17",
    "SD_A[4]": "B16", "SD_A[5]": "B15", "SD_A[6]": "A14", "SD_A[7]": "A13",
    "SD_A[8]": "A12", "SD_A[9]": "A11", "SD_A[10]": "B12",
    "SD_DQ[0]": "B6", "SD_DQ[1]": "A5", "SD_DQ[2]": "A6", "SD_DQ[3]": "A7",
    "SD_DQ[4]": "C7", "SD_DQ[5]": "B8", "SD_DQ[6]": "B5", "SD_DQ[7]": "A8",
    "SD_DQ[8]": "D8", "SD_DQ[9]": "D7", "SD_DQ[10]": "E8", "SD_DQ[11]": "D6",
    "SD_DQ[12]": "C6", "SD_DQ[13]": "D5", "SD_DQ[14]": "E7", "SD_DQ[15]": "C5",
    "SD_DQ[16]": "C10", "SD_DQ[17]": "D9", "SD_DQ[18]": "E11", "SD_DQ[19]": "D11",
    "SD_DQ[20]": "C11", "SD_DQ[21]": "D12", "SD_DQ[22]": "E9", "SD_DQ[23]": "C12",
    "SD_DQ[24]": "E14", "SD_DQ[25]": "C15", "SD_DQ[26]": "E13", "SD_DQ[27]": "D15",
    "SD_DQ[28]": "E12", "SD_DQ[29]": "B17", "SD_DQ[30]": "D14", "SD_DQ[31]": "D13",
}

_ETH = {
    "ETH_TX_CLK": "G1", "ETH_TX_CTL": "K1",
    "ETH_TXD[0]": "G2", "ETH_TXD[1]": "H1", "ETH_TXD[2]": "J1", "ETH_TXD[3]": "J3",
    "ETH_RX_CLK": "H2", "ETH_RX_CTL": "P2",
    "ETH_RXD[0]": "K2", "ETH_RXD[1]": "L1", "ETH_RXD[2]": "N1", "ETH_RXD[3]": "P1",
}


def build_mimo_pin_map() -> dict[str, str]:
    pin_map: dict[str, str] = {}
    for ch, pin in enumerate(_SDO_L_PINS):
        pin_map[f"SDO_L[{ch}]"] = SODIMM_TO_BALL[pin]
    for ch, pin in enumerate(_SDO_R_PINS):
        pin_map[f"SDO_R[{ch}]"] = SODIMM_TO_BALL[pin]
    for name, pin in _CONTRACT_SODIMM.items():
        pin_map[name] = SODIMM_TO_BALL[pin]
    pin_map.update(SDRAM_PINS)
    pin_map.update(_ETH)
    # ETH_PHY_ACTIVE_PINS also names the TXD/RXD balls without brackets; add
    # only entries whose ball is not already claimed (keep ETH_RST_N/MDC/MDIO).
    for name, ball in ETH_PHY_ACTIVE_PINS.items():
        if name not in pin_map and ball not in pin_map.values():
            pin_map[name] = ball
    pin_map["USER_LED_N"] = "L2"
    return pin_map


def _port_key(name: str) -> str:
    """Map 'SDO_L[3]' -> top-level port 'SDO_L'."""
    return name.split("[")[0]


def render_contract_lpf(active_ports: set[str] | None = None) -> str:
    pin_map = build_mimo_pin_map()
    lines = [
        "# Pin map from /tmp/gate/sonar-contract.md (2026-12-26)",
        "BLOCK RESETPATHS;",
        "BLOCK ASYNCPATHS;",
        "",
    ]
    for name, ball in sorted(pin_map.items()):
        if active_ports is not None and _port_key(name) not in active_ports:
            continue
        lines.append(f'LOCATE COMP "{name}" SITE "{ball}";')
        base = _port_key(name)
        slew = " SLEWRATE=FAST" if base.startswith(
            ("SCLK", "TX_NCO", "SD_", "ETH_TX")) else ""
        pull = " PULLMODE=UP" if base.endswith(
            "_N") or base in ("I2C_SDA", "I2C_SCL", "OVP_FAULT",
                             "HV_MON_P") else ""
        # HV_MON_P/N are LM393LV open-collector comparator flags on the
        # carrier — LVCMOS33 inputs with pull-ups (released = HV present).
        iotype = "LVCMOS33"
        lines.append(f'IOBUF PORT "{name}" IO_TYPE={iotype}{slew}{pull};')
    lines += [
        "",
        'FREQUENCY PORT "CLK_48M" 48.000 MHz;',
        'FREQUENCY PORT "ETH_RX_CLK" 125.000 MHz;',
        'FREQUENCY NET "clk80" 80.000 MHz;',
        'FREQUENCY NET "clk125" 125.000 MHz;',
        'FREQUENCY NET "clk90" 125.000 MHz;',
    ]
    return "\n".join(lines) + "\n"
