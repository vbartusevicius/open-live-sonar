"""IEEE 802.3 Clause 22 MDIO controller initializing Broadcom B50612D 1000BASE-T PHY1 (ETH2)."""

from __future__ import annotations

from amaranth import Elaboratable, Module, Signal


class MdioController(Elaboratable):
    """Configures B50612D PHY (ETH_MDC=N5, ETH_MDIO=P5) for RGMII GbE auto-negotiation & link polling."""

    def __init__(self, phy_addr: int = 1, clk_div: int = 8) -> None:
        self.phy_addr = phy_addr & 0x1F
        self.clk_div = max(2, clk_div)

        self.start = Signal(name="mdio_start")
        self.is_read = Signal(name="mdio_is_read")
        self.reg_addr = Signal(5, name="mdio_reg_addr")
        self.wr_data = Signal(16, name="mdio_wr_data")

        self.busy = Signal(name="mdio_busy")
        self.done = Signal(name="mdio_done")
        self.rd_data = Signal(16, name="mdio_rd_data")
        self.link_up = Signal(name="mdio_link_up")

        # External PHY management pins
        self.mdc = Signal(init=0, name="eth_mdc")
        self.mdio_o = Signal(init=1, name="eth_mdio_o")
        self.mdio_oe = Signal(init=0, name="eth_mdio_oe")
        self.mdio_i = Signal(init=1, name="eth_mdio_i")

    def elaborate(self, platform) -> Module:
        m = Module()
        div_cnt = Signal(range(self.clk_div))
        tick = Signal()
        m.d.comb += tick.eq(div_cnt == self.clk_div - 1)
        with m.If(tick):
            m.d.sync += div_cnt.eq(0)
        with m.Else():
            m.d.sync += div_cnt.eq(div_cnt + 1)

        # 64-bit Clause 22 frame: 32x'1' preamble + ST(01) + OP(10=rd,01=wr) + PHY(5) + REG(5) + TA(2) + DATA(16)
        frame = Signal(64)
        bit_cnt = Signal(6)
        rd_sh = Signal(16)
        rx_mode = Signal()
        reading_bmsr = Signal()

        m.d.sync += self.done.eq(0)

        with m.FSM(name="mdio_fsm"):
            with m.State("IDLE"):
                m.d.comb += self.busy.eq(0)
                m.d.sync += [self.mdc.eq(0), self.mdio_oe.eq(0), self.mdio_o.eq(1)]
                with m.If(self.start):
                    op = Signal(2)
                    ta = Signal(2)
                    with m.If(self.is_read):
                        m.d.comb += [op.eq(0b10), ta.eq(0b11)]
                    with m.Else():
                        m.d.comb += [op.eq(0b01), ta.eq(0b10)]
                    body = (
                        (0xFFFFFFFF << 32)
                        | (0b01 << 30)
                        | (op << 28)
                        | (self.phy_addr << 23)
                        | (self.reg_addr << 18)
                        | (ta << 16)
                        | self.wr_data
                    )
                    m.d.sync += [
                        frame.eq(body),
                        bit_cnt.eq(63),
                        rx_mode.eq(self.is_read),
                        reading_bmsr.eq(self.is_read & (self.reg_addr == 1)),
                        rd_sh.eq(0),
                    ]
                    m.next = "SHIFT_LO"

            with m.State("SHIFT_LO"):
                m.d.comb += self.busy.eq(1)
                with m.If(tick):
                    # Release MDIO during turnaround + 16-bit read data (bits 17..0) on reads
                    driving = ~rx_mode | (bit_cnt >= 18)
                    m.d.sync += [self.mdc.eq(0), self.mdio_oe.eq(driving), self.mdio_o.eq(frame[63])]
                    m.next = "SHIFT_HI"

            with m.State("SHIFT_HI"):
                m.d.comb += self.busy.eq(1)
                with m.If(tick):
                    m.d.sync += [self.mdc.eq(1), frame.eq(frame << 1)]
                    with m.If(rx_mode & (bit_cnt < 16)):
                        m.d.sync += rd_sh.eq((rd_sh[:15] << 1) | self.mdio_i)
                    with m.If(bit_cnt == 0):
                        final_rd = (rd_sh[:15] << 1) | self.mdio_i
                        m.d.sync += [self.done.eq(1), self.mdio_oe.eq(0)]
                        with m.If(rx_mode):
                            m.d.sync += self.rd_data.eq(final_rd)
                            # IEEE 802.3 BMSR (reg 1) bit 2 = Link Status
                            with m.If(reading_bmsr):
                                m.d.sync += self.link_up.eq(final_rd[2])
                        m.next = "IDLE"
                    with m.Else():
                        m.d.sync += bit_cnt.eq(bit_cnt - 1)
                        m.next = "SHIFT_LO"

        return m
