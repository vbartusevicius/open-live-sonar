"""Lattice ECP5 DDR RGMII I/O adapter (ODDRX1F / IDDRX1F) for Broadcom B50612D 1000BASE-T."""

from __future__ import annotations

from amaranth import ClockSignal, Const, Elaboratable, Instance, Module, Signal


class RgmiiDdrPhyAdapter(Elaboratable):
    """Adapts byte-wide GMII TX/RX to DDR RGMII pins via ECP5 ODDRX1F/IDDRX1F (or behavioral sim)."""

    def __init__(self, use_ecp5_ddr: bool = False) -> None:
        self.use_ecp5_ddr = use_ecp5_ddr

        # Internal 8-bit TX/RX data + control
        self.tx_en = Signal(name="gmii_tx_en")
        self.tx_data = Signal(8, name="gmii_tx_data")
        self.rx_dv = Signal(name="gmii_rx_dv")
        self.rx_data = Signal(8, name="gmii_rx_data")

        # External RGMII pins (4-bit DDR data + ctl + clocks)
        self.rgmii_tx_clk = Signal(name="rgmii_tx_clk")
        self.rgmii_tx_ctl = Signal(name="rgmii_tx_ctl")
        self.rgmii_txd = Signal(4, name="rgmii_txd")
        self.rgmii_rx_clk = Signal(name="rgmii_rx_clk")
        self.rgmii_rx_ctl = Signal(name="rgmii_rx_ctl")
        self.rgmii_rxd = Signal(4, name="rgmii_rxd")

    def elaborate(self, platform) -> Module:
        m = Module()
        if self.use_ecp5_ddr:
            clk = ClockSignal("sync")
            m.submodules.tx_clk_ddr = Instance(
                "ODDRX1F", i_SCLK=clk, i_RST=Const(0), i_D0=Const(1), i_D1=Const(0), o_Q=self.rgmii_tx_clk
            )
            m.submodules.tx_ctl_ddr = Instance(
                "ODDRX1F", i_SCLK=clk, i_RST=Const(0), i_D0=self.tx_en, i_D1=self.tx_en, o_Q=self.rgmii_tx_ctl
            )
            for i in range(4):
                m.submodules[f"txd_ddr_{i}"] = Instance(
                    "ODDRX1F",
                    i_SCLK=clk,
                    i_RST=Const(0),
                    i_D0=self.tx_data[i],
                    i_D1=self.tx_data[i + 4],
                    o_Q=self.rgmii_txd[i],
                )
            rx_dv_lo = Signal()
            rx_dv_hi = Signal()
            m.submodules.rx_ctl_ddr = Instance(
                "IDDRX1F", i_SCLK=self.rgmii_rx_clk, i_RST=Const(0), i_D=self.rgmii_rx_ctl, o_Q0=rx_dv_lo, o_Q1=rx_dv_hi
            )
            m.d.comb += self.rx_dv.eq(rx_dv_lo & rx_dv_hi)
            for i in range(4):
                m.submodules[f"rxd_ddr_{i}"] = Instance(
                    "IDDRX1F",
                    i_SCLK=self.rgmii_rx_clk,
                    i_RST=Const(0),
                    i_D=self.rgmii_rxd[i],
                    o_Q0=self.rx_data[i],
                    o_Q1=self.rx_data[i + 4],
                )
        else:
            # Behavioral SDR nibble-compatible fallback for Verilator/Amaranth simulation
            m.d.comb += [
                self.rgmii_tx_clk.eq(ClockSignal("sync")),
                self.rgmii_tx_ctl.eq(self.tx_en),
                self.rgmii_txd.eq(self.tx_data[0:4]),
                self.rx_dv.eq(self.rgmii_rx_ctl),
                self.rx_data[0:4].eq(self.rgmii_rxd),
                self.rx_data[4:8].eq(self.rgmii_rxd),
            ]
        return m
