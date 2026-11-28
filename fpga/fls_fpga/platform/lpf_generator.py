"""Lattice ECP5 .lpf constraint generator driven directly by BoardProfile."""

from __future__ import annotations

from ..domain.value_objects import BoardProfile, ClockPlan


class LpfGenerator:
    """Emits timing- and I/O-constrained Lattice .lpf files for nextpnr-ecp5."""

    _FAST_PREFIXES = ("HR_", "ETH_TX", "SCLK", "LO_")

    def __init__(self, profile: BoardProfile, clocks: ClockPlan | None = None) -> None:
        self._profile = profile
        self._clocks = clocks or ClockPlan()

    def render(self, active_ports: set[str] | None = None) -> str:
        lines = [
            f"# Auto-generated for Colorlight i9 v7.2 ({self._profile.name}, {self._profile.channels} ch)",
            "BLOCK RESETPATHS;",
            "BLOCK ASYNCPATHS;",
            "",
        ]
        all_pins = self._profile.all_pins
        selected = sorted(
            (name, ball)
            for name, ball in all_pins.items()
            if active_ports is None or name in active_ports
        )
        for port_name, ball in selected:
            lines.append(f'LOCATE COMP "{port_name}" SITE "{ball}";')
            slew = " SLEWRATE=FAST" if port_name.startswith(self._FAST_PREFIXES) else ""
            pull = " PULLMODE=UP" if port_name.endswith(("_SDA", "_SCL", "HV_TRIP_N", "HUM_INT")) else ""
            lines.append(f'IOBUF PORT "{port_name}" IO_TYPE=LVCMOS33{slew}{pull};')

        lines.append("")
        if active_ports is None or "FPGA_CLK16M" in active_ports:
            mhz = self._clocks.tcxo_hz / 1_000_000.0
            lines.append(f'FREQUENCY PORT "FPGA_CLK16M" {mhz:.3f} MHz;')
        if active_ports is None or "ETH_RX_CLK" in active_ports:
            lines.append('FREQUENCY PORT "ETH_RX_CLK" 125.000 MHz;')
        return "\n".join(lines) + "\n"
