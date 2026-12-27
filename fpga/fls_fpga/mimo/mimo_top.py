"""ECP5 pin adapter + clock plan for the MIMO capture head (Colorlight i9).

Clock plan (CLK_48M, ball J20 PCLKT). Two EHXPLLLs — 80 and 125 MHz share
no common VCO within the 400..800 MHz range (lcm(80,125)=2000), so they
cannot come from one PLL:

  PLL_SYS: VCO = 48 x 20/12 x DIV... CLKOP = 48 x 20/12 = 80 MHz -> sync
           (CLKOP_DIV=6 -> VCO 480 MHz). Dense-packed capture needs
           24w x 2.16 MSPS = 51.9 Mword/s = 65 % of the 80 MHz bus;
           refresh (~7.8 us period, ~1.2 %) + row-wrap/ACT gaps leave
           >30 % SDRAM headroom. SDRAM is M12L64322A -7 (tCK 7 ns ->
           143 MHz max; 80 MHz = 12.5 ns).
           ADS7046: SCLK = sys/2 = 40 MHz (tCLK 25 ns >= 16.66 ns);
           frame 15 SCLK (tCONV = 15 tSCLK) + CS-high >= 80 ns
           -> 37 sys cycles -> fs = 2.162 MSPS; SDO sampled mid-bit
           ~12.5 ns after launch (td_CKDO <= 10 ns + skew — thin,
           bench-check).
  PLL_ETH: VCO 500 MHz (48 x 25/12 = 100 MHz CLKOP, DIV=5):
           CLKOS  = 500/4 = 125 MHz -> eth_tx (RGMII TX serializer)
           CLKOS2 = 125 MHz, CPHASE=1 -> 90deg (2 ns) -> RgmiiIoLogic.clk90.

RGMII TX skew: RGMII needs >=1.2 ns TXC-vs-data skew at the receiver. The i9's
B50612D is strap-configured (bench check: RGMII RX internal delay ON?). We
drive GTXCLK with the 90deg-shifted CLKOS2 by default (FPGA-side 2 ns delay,
spec-compliant regardless of strap) -- set `tx_clk_90=False` to rely on PHY
delay instead.

SDRAM DQ is a bidirectional bus: split into DQ_O/DQ_I/DQ_OE ports and left to
the generated LPF/Platform IO as inout.
"""

from __future__ import annotations

from amaranth import Cat, ClockDomain, ClockSignal, Const, Elaboratable, Instance, Module, Signal
from amaranth.lib import io as glio

from ..comms.rgmii_phy import RgmiiIoLogic
from .core import MimoCaptureCore


class Ecp5MimoTop(Elaboratable):
    """Binds MimoCaptureCore + RGMII IOLOGIC to contract pin names."""

    def __init__(self, core: MimoCaptureCore | None = None, use_pll: bool = True,
                 tx_clk_90: bool = True, use_iologic: bool = True) -> None:
        self.core = core or MimoCaptureCore()
        self.use_pll = use_pll
        self.tx_clk_90 = tx_clk_90
        self.use_iologic = use_iologic
        self.io = RgmiiIoLogic(use_iologic=use_iologic)

        self.CLK_48M = Signal(name="CLK_48M")
        # Onboard SDRAM (U18 M12L64322A); SD_DQ is a real inout ($tribuf)
        self.SD_CLK = Signal(name="SD_CLK")
        self.SD_RAS_N = Signal(name="SD_RAS_N")
        self.SD_CAS_N = Signal(name="SD_CAS_N")
        self.SD_WE_N = Signal(name="SD_WE_N")
        self.SD_BA = Signal(2, name="SD_BA")
        self.SD_A = Signal(11, name="SD_A")
        self.SD_DQ = glio.IOPort(32, name="SD_DQ")
        # Onboard ETH PHY1 (U30 B50612D)
        self.ETH_RST_N = Signal(name="ETH_RST_N")
        self.ETH_MDC = Signal(name="ETH_MDC")
        self.ETH_MDIO = glio.IOPort(1, name="ETH_MDIO")
        self.ETH_TX_CLK = Signal(name="ETH_TX_CLK")
        self.ETH_TX_CTL = Signal(name="ETH_TX_CTL")
        self.ETH_TXD = Signal(4, name="ETH_TXD")
        self.ETH_RX_CLK = Signal(name="ETH_RX_CLK")
        self.ETH_RX_CTL = Signal(name="ETH_RX_CTL")
        self.ETH_RXD = Signal(4, name="ETH_RXD")
        # Contract carrier pins
        self.SDO_L = Signal(32, name="SDO_L")
        self.SDO_R = Signal(32, name="SDO_R")
        self.SCLK_2M4 = Signal(name="SCLK_2M4")
        self.CS_N_2M4 = Signal(name="CS_N_2M4")
        self.GAIN_SEL = Signal(name="GAIN_SEL")
        self.CAL = Signal(name="CAL")
        self.TX_EN = Signal(name="TX_EN")
        self.OVP_FAULT = Signal(init=1, name="OVP_FAULT")
        self.TX_NCO = Signal(4, name="TX_NCO")
        self.I2C_SDA = glio.IOPort(1, name="I2C_SDA")
        self.I2C_SCL = glio.IOPort(1, name="I2C_SCL")
        self.NTC_SNS = Signal(name="NTC_SNS")
        self.FOIL_SNS = Signal(name="FOIL_SNS")
        self.HV_MON_P = Signal(name="HV_MON_P")
        self.HV_MON_N = Signal(name="HV_MON_N")
        self.USER_LED_N = Signal(name="USER_LED_N")

        self._ports = [
            self.CLK_48M, self.SD_CLK, self.SD_RAS_N, self.SD_CAS_N, self.SD_WE_N,
            self.SD_BA, self.SD_A, self.SD_DQ,
            self.ETH_RST_N, self.ETH_MDC, self.ETH_MDIO, self.ETH_TX_CLK,
            self.ETH_TX_CTL, self.ETH_TXD, self.ETH_RX_CLK, self.ETH_RX_CTL,
            self.ETH_RXD,
            self.SDO_L, self.SDO_R, self.SCLK_2M4, self.CS_N_2M4,
            self.GAIN_SEL, self.CAL, self.TX_EN, self.OVP_FAULT, self.TX_NCO,
            self.I2C_SDA, self.I2C_SCL, self.NTC_SNS,
            self.FOIL_SNS, self.HV_MON_P, self.HV_MON_N, self.USER_LED_N,
        ]

    def ports(self) -> list[Signal]:
        return list(self._ports)

    def port_names(self) -> set[str]:
        return {p.name for p in self._ports}

    def elaborate(self, platform) -> Module:
        m = Module()
        c = self.core
        s = c.sub
        io = self.io
        m.submodules.io = io

        m.domains.sync = ClockDomain("sync")
        m.domains.eth_tx = ClockDomain("eth_tx")
        m.domains.eth_rx = ClockDomain("eth_rx")
        clk90 = Signal()

        if self.use_pll:
            clk_fb = Signal()
            clk80 = Signal()
            clk125 = Signal()
            # PLL_SYS: 48 -> 80 MHz. CLKOP = CLKI x CLKFB/CLKI = 80;
            # INT_OP feedback taps the CLKOP divider: VCO = 80x6 = 480.
            m.submodules.pll_sys = Instance(
                "EHXPLLL",
                p_PLLRST_ENA="DISABLED", p_INTFB_WAKE="DISABLED",
                p_STDBY_ENABLE="DISABLED", p_DPHASE_SOURCE="DISABLED",
                p_CLKOP_FPHASE=0, p_CLKOP_CPHASE=0,
                p_CLKOS_FPHASE=0, p_CLKOS_CPHASE=0,
                p_CLKOS2_FPHASE=0, p_CLKOS2_CPHASE=0,
                p_OUTDIVIDER_MUXA="DIVA", p_CLKOP_ENABLE="ENABLED",
                p_OUTDIVIDER_MUXB="DIVB", p_CLKOS_ENABLE="DISABLED",
                p_OUTDIVIDER_MUXC="DIVC", p_CLKOS2_ENABLE="DISABLED",
                p_OUTDIVIDER_MUXD="DIVD", p_CLKOS3_ENABLE="DISABLED",
                p_CLKOP_DIV=6, p_CLKFB_DIV=20, p_CLKI_DIV=12,
                p_CLKOS_DIV=4, p_CLKOS2_DIV=4, p_CLKOS3_DIV=8,
                p_FEEDBK_PATH="INT_OP",
                i_CLKI=self.CLK_48M, i_CLKFB=clk_fb, i_RST=Const(0),
                i_STDBY=Const(0),
                i_PHASESEL0=Const(0), i_PHASESEL1=Const(0),
                i_PHASEDIR=Const(0), i_PHASESTEP=Const(0),
                i_PHASELOADREG=Const(0), i_PLLWAKESYNC=Const(0),
                i_ENCLKOP=Const(0), i_ENCLKOS=Const(0), i_ENCLKOS2=Const(0),
                i_ENCLKOS3=Const(0),
                o_CLKOP=clk80, o_CLKINTFB=clk_fb,
            )
            # PLL_ETH: 48 -> 125 MHz + 90deg copy. VCO = 500 MHz
            # (CLKOP = 100 x DIV5), CLKOS = 500/4.
            clk_fb2 = Signal()
            m.submodules.pll_eth = Instance(
                "EHXPLLL",
                p_PLLRST_ENA="DISABLED", p_INTFB_WAKE="DISABLED",
                p_STDBY_ENABLE="DISABLED", p_DPHASE_SOURCE="DISABLED",
                p_CLKOP_FPHASE=0, p_CLKOP_CPHASE=0,
                p_CLKOS_FPHASE=0, p_CLKOS_CPHASE=0,
                p_CLKOS2_FPHASE=0, p_CLKOS2_CPHASE=1,   # 90deg of 125 MHz = 2 ns
                p_OUTDIVIDER_MUXA="DIVA", p_CLKOP_ENABLE="ENABLED",
                p_OUTDIVIDER_MUXB="DIVB", p_CLKOS_ENABLE="ENABLED",
                p_OUTDIVIDER_MUXC="DIVC", p_CLKOS2_ENABLE="ENABLED",
                p_OUTDIVIDER_MUXD="DIVD", p_CLKOS3_ENABLE="DISABLED",
                p_CLKOP_DIV=5, p_CLKFB_DIV=25, p_CLKI_DIV=12,
                p_CLKOS_DIV=4, p_CLKOS2_DIV=4, p_CLKOS3_DIV=8,
                p_FEEDBK_PATH="INT_OP",
                i_CLKI=self.CLK_48M, i_CLKFB=clk_fb2, i_RST=Const(0),
                i_STDBY=Const(0),
                i_PHASESEL0=Const(0), i_PHASESEL1=Const(0),
                i_PHASEDIR=Const(0), i_PHASESTEP=Const(0),
                i_PHASELOADREG=Const(0), i_PLLWAKESYNC=Const(0),
                i_ENCLKOP=Const(0), i_ENCLKOS=Const(0), i_ENCLKOS2=Const(0),
                i_ENCLKOS3=Const(0),
                o_CLKOS=clk125, o_CLKOS2=clk90,
                o_CLKINTFB=clk_fb2,
            )
            m.d.comb += [
                ClockSignal("sync").eq(clk80),
                ClockSignal("eth_tx").eq(clk125),
            ]
        else:
            m.d.comb += [
                ClockSignal("sync").eq(self.CLK_48M),
                ClockSignal("eth_tx").eq(self.CLK_48M),
                clk90.eq(self.CLK_48M),
            ]

        # PHY RX clock is the eth_rx domain
        m.d.comb += ClockSignal("eth_rx").eq(self.ETH_RX_CLK)

        m.submodules.core = c

        # RGMII IOLOGIC hookup
        m.d.comb += [
            io.clk90.eq(clk90 if self.tx_clk_90 else ClockSignal("eth_tx")),
            io.tx_en.eq(s.mac.tx_en),
            io.tx_err.eq(s.mac.tx_err),
            io.tx_byte.eq(s.mac.tx_byte),
            s.mac.rx_dv_i.eq(io.rx_dv),
            s.mac.rx_err_i.eq(io.rx_err),
            s.mac.rx_byte_i.eq(io.rx_byte),
            io.rx_ctl_i.eq(self.ETH_RX_CTL),
        ]
        for i in range(4):
            m.d.comb += io.rxd_i[i].eq(self.ETH_RXD[i])
        m.d.comb += [
            self.ETH_RST_N.eq(c.phy_rst_n),
            self.ETH_TX_CLK.eq(io.txc_o),
            self.ETH_TX_CTL.eq(io.tx_ctl_o),
            self.ETH_TXD.eq(io.txd_o),
        ]

        # SDRAM pins (DQ via real tristate buffer -> TRELLIS_IO BIDIR)
        # SD_CLK is forwarded through ODDRX1F (clock-forwarding output), not a
        # data net: nextpnr otherwise times it as a logic path and fails.
        m.submodules.sd_clk_out = Instance(
            "ODDRX1F",
            i_SCLK=ClockSignal("sync"), i_RST=Const(0),
            i_D0=Const(1), i_D1=Const(0),
            o_Q=self.SD_CLK,
        )
        m.d.comb += [
            self.SD_RAS_N.eq(s.sdram.sd_ras_n),
            self.SD_CAS_N.eq(s.sdram.sd_cas_n),
            self.SD_WE_N.eq(s.sdram.sd_we_n),
            self.SD_BA.eq(s.sdram.sd_ba),
            self.SD_A.eq(s.sdram.sd_a),
        ]
        dq_buf = glio.Buffer("io", glio.SingleEndedPort(self.SD_DQ))
        m.submodules.sd_dq = dq_buf
        m.d.comb += [
            dq_buf.o.eq(s.sdram.sd_dq_o),
            dq_buf.oe.eq(s.sdram.sd_dq_oe),
            s.sdram.sd_dq_i.eq(dq_buf.i),
        ]

        # Contract carrier wiring
        hv_p = Signal()
        hv_n = Signal()
        m.d.comb += [
            self.CS_N_2M4.eq(s.adc.cs_n[0]),
            self.SCLK_2M4.eq(s.adc.sclk[0]),
            self.GAIN_SEL.eq(c.gain_hi),
            self.CAL.eq(c.cal_drv),
            self.TX_EN.eq(c.hv_en),
            self.USER_LED_N.eq(~s.safety.tx_inhibit),
            c.sdo.eq(Cat(self.SDO_L, self.SDO_R)),
            c.sub_osc.eq(self.FOIL_SNS),
            c.hv_trip_n.eq(self.OVP_FAULT),
            c.ntc_sns.eq(self.NTC_SNS),
            c.hv_mon_p.eq(hv_p),
            c.hv_mon_n.eq(hv_n),
        ]
        # Open-drain I2C + parked MDIO through real bidir buffers
        sda_buf = glio.Buffer("io", glio.SingleEndedPort(self.I2C_SDA))
        scl_buf = glio.Buffer("io", glio.SingleEndedPort(self.I2C_SCL))
        mdio_buf = glio.Buffer("io", glio.SingleEndedPort(self.ETH_MDIO))
        m.submodules += sda_buf, scl_buf, mdio_buf
        m.d.comb += [
            sda_buf.o.eq(0), sda_buf.oe.eq(~c.i2c_sda_o),
            c.i2c_sda_i.eq(sda_buf.i),
            scl_buf.o.eq(0), scl_buf.oe.eq(~c.i2c_scl_o),
            mdio_buf.o.eq(0), mdio_buf.oe.eq(0),  # parked input (no MDIO cfg)
            self.ETH_MDC.eq(0),
        ]
        if self.use_iologic:
            # HV_MON_P/N are open-collector LM393LV comparator flags
            # (released/high = rail within the HV-present window)
            m.submodules.hv_ib_p = Instance(
                "IB", i_I=self.HV_MON_P, o_O=hv_p)
            m.submodules.hv_ib_n = Instance(
                "IB", i_I=self.HV_MON_N, o_O=hv_n)
        else:
            m.d.comb += hv_p.eq(self.HV_MON_P)
            m.d.comb += hv_n.eq(self.HV_MON_N)
        for i in range(4):
            m.d.comb += self.TX_NCO[i].eq(s.txbank.lanes[i].nco)
        return m
