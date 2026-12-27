"""ECP5 IOLOGIC (ODDRX1F/IDDRX1F) wrapper for RGMII on the B50612D PHY.

RGMII (RGMII 2.0 / HP/Broadcom spec) is DDR at 125 MHz: TXD[3:0] carries the
low nibble on the rising edge and the high nibble on the falling edge; TX_CTL
carries TX_EN on the rising edge and TX_EN^TX_ERR on the falling edge.
The transmitter must delay GTXCLK >= 1.2 ns vs data (TskewT 1.5..2.0 ns) unless
the PHY applies its internal RX delay. B50612D RGMII delay mode is set by
strap pins on the i9 board (bench item: check straps; LiteX colorlight boards
work edge-aligned with the PHY strapped for internal RX delay). We expose
`clk90`: when the PLL provides a 90-degree-shifted 125 MHz copy the FPGA adds
the skew itself, which is correct for either strap setting only if the PHY
delay is OFF -- choose per bench result, default = PHY-delay (aligned).

`use_iologic=False` builds an SDR behavioral model for simulation.
"""

from __future__ import annotations

from amaranth import ClockSignal, Const, Elaboratable, Instance, Module, Signal


class RgmiiIoLogic(Elaboratable):
    """Pin-level RGMII DDR adapter between MAC domains and PHY pins.

    eth_tx domain inputs:  tx_en, tx_err, tx_byte (one byte per clk)
    eth_rx domain outputs: rx_dv, rx_err, rx_byte (one byte per rx clk)
    """

    def __init__(self, use_iologic: bool = True) -> None:
        self.use_iologic = use_iologic

        # Pin side
        self.txc_o = Signal(name="rgmii_txc")
        self.tx_ctl_o = Signal(name="rgmii_tx_ctl")
        self.txd_o = Signal(4, name="rgmii_txd")
        self.rxc_i = Signal(name="rgmii_rxc")
        self.rx_ctl_i = Signal(name="rgmii_rx_ctl")
        self.rxd_i = Signal(4, name="rgmii_rxd")
        self.clk90 = Signal(name="rgmii_clk90")  # optional 90deg TX clock

        # MAC side (eth_tx / eth_rx clock domains)
        self.tx_en = Signal(name="mac_tx_en")
        self.tx_err = Signal(name="mac_tx_err")
        self.tx_byte = Signal(8, name="mac_tx_byte")
        self.rx_dv = Signal(name="mac_rx_dv")
        self.rx_err = Signal(name="mac_rx_err")
        self.rx_byte = Signal(8, name="mac_rx_byte")

    def elaborate(self, platform) -> Module:
        m = Module()
        if not self.use_iologic:
            # Behavioral model: forward SDR (sim replaces DDR with 2x sampling)
            m.d.comb += [
                self.txc_o.eq(ClockSignal("eth_tx")),
                self.tx_ctl_o.eq(self.tx_en),
                self.txd_o.eq(self.tx_byte[0:4]),
                self.rx_dv.eq(self.rx_ctl_i),
                self.rx_err.eq(0),
                self.rx_byte.eq((self.rxd_i << 4) | self.rxd_i),
            ]
            return m

        txc_sclk = Signal()
        m.d.comb += txc_sclk.eq(self.clk90)

        def oddr(out_sig, d0, d1, sclk=None):
            inst = Instance(
                "ODDRX1F",
                i_D0=d0, i_D1=d1,
                i_SCLK=ClockSignal("eth_tx") if sclk is None else sclk,
                i_RST=Const(0),
                o_Q=out_sig,
            )
            m.submodules += inst

        oddr(self.txc_o, Const(1, 1), Const(0, 1), sclk=txc_sclk)
        oddr(self.tx_ctl_o, self.tx_en, self.tx_en ^ self.tx_err)
        for i in range(4):
            oddr(self.txd_o[i], self.tx_byte[i], self.tx_byte[4 + i])

        # RX: IDDRX1F Q0 = rising-edge sample (low nibble), Q1 = falling (high)
        rx_ctl_q0 = Signal()
        rx_ctl_q1 = Signal()
        m.submodules += Instance(
            "IDDRX1F",
            i_D=self.rx_ctl_i, i_SCLK=ClockSignal("eth_rx"), i_RST=Const(0),
            o_Q0=rx_ctl_q0, o_Q1=rx_ctl_q1,
        )
        rx_lo = Signal(4)
        rx_hi = Signal(4)
        for i in range(4):
            m.submodules += Instance(
                "IDDRX1F",
                i_D=self.rxd_i[i], i_SCLK=ClockSignal("eth_rx"), i_RST=Const(0),
                o_Q0=rx_lo[i], o_Q1=rx_hi[i],
            )
        m.d.comb += [
            self.rx_dv.eq(rx_ctl_q0),
            self.rx_err.eq(rx_ctl_q0 ^ rx_ctl_q1),
            self.rx_byte.eq((rx_hi << 4) | rx_lo),
        ]
        return m
