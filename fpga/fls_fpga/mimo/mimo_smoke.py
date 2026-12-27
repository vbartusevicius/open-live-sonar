"""Smoke-test top for the Colorlight i9 MIMO carrier: needs only power + ETH.

What it proves on the bench (no ADC/TX/SDRAM needed):
  * FPGA configured from flash (USER_LED blinks at ~1 Hz => clocks alive)
  * 1000BASE-T link: ARP reply + ICMP echo -> `ping 10.51.2.10` works
  * Register read: any valid FLS1 datagram to UDP/5120 triggers a STATUS
    reply (msg 0x0003) with payload = board_id "FLS0" | trip_flags<<24
    => host `tools/sonar/smoke.py board-id` can read registers.
  * Periodic 1 s discovery beacon (STATUS broadcast).

Uses the production clock plan (80 MHz sync / 125 MHz eth_tx / 90deg
GTXCLK, two EHXPLLLs — 80 and 125 share no legal common VCO) and the
production MAC/IOLOGIC/services so smoke exercises the same CDC paths
as the full build.
"""

from __future__ import annotations

from amaranth import Cat, ClockDomain, ClockSignal, Const, Elaboratable, Instance, Module, Mux, Signal
from amaranth.lib import io as glio
from amaranth.lib.fifo import SyncFIFO

from ..comms.eth_mac import RgmiiPacketMac
from ..comms.fls1_framer import Fls1Framer
from ..comms.rgmii_phy import RgmiiIoLogic
from ..comms.rgmii_rx import RgmiiUdpReceiver
from ..comms.rgmii_udp import RgmiiUdpTransmitter
from .eth_services import EthServices


class Ecp5SmokeTop(Elaboratable):
    def __init__(self, use_pll: bool = True, use_iologic: bool = True) -> None:
        self.use_pll = use_pll
        self.io = RgmiiIoLogic(use_iologic=use_iologic)
        self.mac = RgmiiPacketMac()
        self.rx = RgmiiUdpReceiver()
        self.svc = EthServices()
        self.fr = Fls1Framer()
        self.udp = RgmiiUdpTransmitter()

        self.CLK_48M = Signal(name="CLK_48M")
        self.ETH_RST_N = Signal(name="ETH_RST_N")
        self.ETH_MDC = Signal(name="ETH_MDC")
        self.ETH_MDIO = glio.IOPort(1, name="ETH_MDIO")
        self.ETH_TX_CLK = Signal(name="ETH_TX_CLK")
        self.ETH_TX_CTL = Signal(name="ETH_TX_CTL")
        self.ETH_TXD = Signal(4, name="ETH_TXD")
        self.ETH_RX_CLK = Signal(name="ETH_RX_CLK")
        self.ETH_RX_CTL = Signal(name="ETH_RX_CTL")
        self.ETH_RXD = Signal(4, name="ETH_RXD")
        self.USER_LED_N = Signal(name="USER_LED_N")

        self._ports = [
            self.CLK_48M, self.ETH_RST_N, self.ETH_MDC, self.ETH_MDIO,
            self.ETH_TX_CLK, self.ETH_TX_CTL, self.ETH_TXD,
            self.ETH_RX_CLK, self.ETH_RX_CTL, self.ETH_RXD, self.USER_LED_N,
        ]

    def ports(self):
        return list(self._ports)

    def port_names(self):
        return {p.name for p in self._ports}

    def elaborate(self, platform) -> Module:
        m = Module()
        io, mac, rx, svc, fr = self.io, self.mac, self.rx, self.svc, self.fr
        udp = self.udp
        m.submodules += io, mac, rx, svc, fr, udp

        m.domains.sync = ClockDomain("sync")
        m.domains.eth_tx = ClockDomain("eth_tx")
        m.domains.eth_rx = ClockDomain("eth_rx")
        if self.use_pll:
            clk_fb = Signal()
            clk80 = Signal()
            clk125 = Signal()
            clk90 = Signal()
            clk_fb2 = Signal()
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
            m.submodules.pll_eth = Instance(
                "EHXPLLL",
                p_PLLRST_ENA="DISABLED", p_INTFB_WAKE="DISABLED",
                p_STDBY_ENABLE="DISABLED", p_DPHASE_SOURCE="DISABLED",
                p_CLKOP_FPHASE=0, p_CLKOP_CPHASE=0,
                p_CLKOS_FPHASE=0, p_CLKOS_CPHASE=0,
                p_CLKOS2_FPHASE=0, p_CLKOS2_CPHASE=1,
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
                io.clk90.eq(clk90),
            ]
        else:
            m.d.comb += [
                ClockSignal("sync").eq(self.CLK_48M),
                ClockSignal("eth_tx").eq(self.CLK_48M),
                io.clk90.eq(self.CLK_48M),
            ]
        m.d.comb += ClockSignal("eth_rx").eq(self.ETH_RX_CLK)

        # PHY reset ~12.5 ms after config (rst_cnt at 80 MHz)
        rst_cnt = Signal(21)
        phy_rst = Signal()
        with m.If(rst_cnt != 1_000_000):
            m.d.sync += [rst_cnt.eq(rst_cnt + 1), phy_rst.eq(0)]
        with m.Else():
            m.d.sync += phy_rst.eq(1)

        # Heartbeat LED ~1 Hz
        hb = Signal(27)
        m.d.sync += hb.eq(hb + 1)

        m.d.comb += [
            self.USER_LED_N.eq(~hb[26]),
            self.ETH_RST_N.eq(phy_rst),
            self.ETH_TX_CLK.eq(io.txc_o),
            self.ETH_TX_CTL.eq(io.tx_ctl_o),
            self.ETH_TXD.eq(io.txd_o),
            self.ETH_MDC.eq(0),
            io.rx_ctl_i.eq(self.ETH_RX_CTL),
            io.tx_en.eq(mac.tx_en),
            io.tx_err.eq(mac.tx_err),
            io.tx_byte.eq(mac.tx_byte),
            mac.rx_dv_i.eq(io.rx_dv),
            mac.rx_err_i.eq(io.rx_err),
            mac.rx_byte_i.eq(io.rx_byte),
        ]
        for i in range(4):
            m.d.comb += io.rxd_i[i].eq(self.ETH_RXD[i])
        mdio_buf = glio.Buffer("io", glio.SingleEndedPort(self.ETH_MDIO))
        m.submodules.mdio_bb = mdio_buf
        m.d.comb += [mdio_buf.o.eq(0), mdio_buf.oe.eq(0)]

        # RX byte stream taps
        m.d.comb += [
            rx.rx_valid.eq(mac.rx_valid), rx.rx_byte_in.eq(mac.rx_byte),
            rx.rx_last.eq(mac.rx_last),
            svc.rx_valid.eq(mac.rx_valid), svc.rx_byte.eq(mac.rx_byte),
            svc.rx_last.eq(mac.rx_last),
        ]

        # STATUS reply on any valid FLS1 frame + periodic beacon
        uptime = Signal(32)
        m.d.sync += uptime.eq(uptime + 1)
        reply_payload = Signal(32)
        m.d.comb += reply_payload.eq(0x464C5330 | (Cat(uptime[21:25])))  # "FLS0" + nibble
        pl_idx = Signal(4)
        tx_src_svc = Signal()

        beacon_timer = Signal(27)
        want_reply = Signal()
        pending = Signal()
        with m.If(rx.frame_ok):
            m.d.sync += pending.eq(1)
        with m.If(beacon_timer == 50_000_000):
            m.d.sync += [beacon_timer.eq(0), pending.eq(1)]
        with m.Else():
            m.d.sync += beacon_timer.eq(beacon_timer + 1)

        with m.If(pending & ~fr.busy & ~svc.busy & ~svc.tx_req):
            m.d.sync += [
                fr.start.eq(1), fr.msg_type.eq(0x0003),
                fr.sequence.eq(uptime), fr.payload_len.eq(4),
                fr.timestamp_us.eq(uptime), pending.eq(0), pl_idx.eq(0),
            ]
        with m.Else():
            m.d.sync += fr.start.eq(0)
        m.d.comb += [
            fr.payload_valid.eq(1),
            fr.payload_byte.eq(reply_payload.word_select(pl_idx, 8)),
        ]
        with m.If(fr.payload_ready):
            m.d.sync += pl_idx.eq(pl_idx + 1)

        # Byte streams: SyncFIFO skids between framer -> UDP and both
        # producers -> MAC, plus a registered-owner arbiter — mirrors the
        # capture top so no producer-select mux or back-pressure net crosses
        # modules in one cycle (the 100 MHz critical path there).
        def reg_stage(prod, fifo):
            bq = Signal(9)
            vq = Signal()
            can_take = Signal()
            m.d.comb += [
                can_take.eq(fifo.w_rdy | ~vq),
                prod.out_ready.eq(can_take),
                fifo.w_en.eq(vq & fifo.w_rdy),
                fifo.w_data.eq(bq),
            ]
            with m.If(prod.out_valid & can_take):
                m.d.sync += [bq.eq((prod.out_last << 8) | prod.out_byte),
                             vq.eq(1)]
            with m.Elif(fifo.w_rdy):
                m.d.sync += vq.eq(0)

        skid_fr = SyncFIFO(width=9, depth=4)
        skid_udp = SyncFIFO(width=9, depth=4)
        skid_svc = SyncFIFO(width=9, depth=4)
        m.submodules.skid_fr = skid_fr
        m.submodules.skid_udp = skid_udp
        m.submodules.skid_svc = skid_svc
        reg_stage(fr, skid_fr)
        m.d.comb += [
            udp.in_valid.eq(skid_fr.r_rdy),
            udp.in_byte.eq(skid_fr.r_data[0:8]),
            udp.in_last.eq(skid_fr.r_data[8]),
            skid_fr.r_en.eq(skid_fr.r_rdy & udp.in_ready),
            udp.udp_payload_len.eq(fr.payload_len + 28),
        ]
        reg_stage(udp, skid_udp)
        reg_stage(svc, skid_svc)
        # svc must still not start while a reply frame is being assembled;
        # once bytes are queued in a skid the arbiter drains one frame fully.
        m.d.comb += svc.tx_grant.eq(~(fr.busy | udp.busy | skid_fr.r_rdy | skid_udp.r_rdy))
        arb = Signal(2)   # 0 idle, 1 udp, 2 svc
        with m.If(arb == 0):
            with m.If(skid_svc.r_rdy):
                m.d.sync += arb.eq(2)
            with m.Elif(skid_udp.r_rdy):
                m.d.sync += arb.eq(1)
        with m.Elif(arb == 1):
            m.d.comb += [
                mac.tx_w_en.eq(skid_udp.r_rdy),
                mac.tx_w_data.eq(skid_udp.r_data[0:8]),
                mac.tx_w_last.eq(skid_udp.r_data[8]),
                skid_udp.r_en.eq(skid_udp.r_rdy & mac.tx_w_ready),
            ]
            with m.If(skid_udp.r_rdy & mac.tx_w_ready & skid_udp.r_data[8]):
                m.d.sync += arb.eq(0)
        with m.Else():
            m.d.comb += [
                mac.tx_w_en.eq(skid_svc.r_rdy),
                mac.tx_w_data.eq(skid_svc.r_data[0:8]),
                mac.tx_w_last.eq(skid_svc.r_data[8]),
                skid_svc.r_en.eq(skid_svc.r_rdy & mac.tx_w_ready),
            ]
            with m.If(skid_svc.r_rdy & mac.tx_w_ready & skid_svc.r_data[8]):
                m.d.sync += arb.eq(0)
        return m
