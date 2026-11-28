"""Reusable open-drain I2C master supporting device probing (ACK/NACK), single-byte write, and read."""

from __future__ import annotations

from amaranth import Elaboratable, Module, Signal


class I2cMaster(Elaboratable):
    """Minimal deterministic I2C master (4-phase SCL clock) with explicit ACK status."""

    def __init__(self, clk_div: int = 10) -> None:
        if clk_div < 1:
            raise ValueError("clk_div must be >= 1")
        self.clk_div = clk_div

        self.start = Signal(name="i2c_start")
        self.addr7 = Signal(7, name="i2c_addr7")
        self.rw = Signal(name="i2c_rw")  # 0=write, 1=read
        self.probe_only = Signal(name="i2c_probe_only")
        self.tx_data = Signal(8, name="i2c_tx_data")

        self.busy = Signal(name="i2c_busy")
        self.done = Signal(name="i2c_done")
        self.ack_ok = Signal(name="i2c_ack_ok")
        self.rx_data = Signal(8, name="i2c_rx_data")

        # Open-drain pin interface (oe=1 pulls low; oe=0 releases to pull-up)
        self.scl_oe = Signal(name="i2c_scl_oe")
        self.sda_oe = Signal(name="i2c_sda_oe")
        self.sda_in = Signal(init=1, name="i2c_sda_in")

    def elaborate(self, platform) -> Module:
        m = Module()
        div_cnt = Signal(range(self.clk_div))
        tick = Signal()
        m.d.comb += tick.eq(div_cnt == self.clk_div - 1)
        with m.If(tick):
            m.d.sync += div_cnt.eq(0)
        with m.Else():
            m.d.sync += div_cnt.eq(div_cnt + 1)

        phase = Signal(2)
        bit_idx = Signal(3)
        shreg = Signal(8)
        rx_sh = Signal(8)
        is_read = Signal()
        is_probe = Signal()
        in_data_byte = Signal()
        saved_tx = Signal(8)

        m.d.sync += self.done.eq(0)

        with m.FSM(name="i2c_fsm"):
            with m.State("IDLE"):
                m.d.comb += self.busy.eq(0)
                m.d.sync += [self.scl_oe.eq(0), self.sda_oe.eq(0)]
                with m.If(self.start):
                    m.d.sync += [
                        shreg.eq((self.addr7 << 1) | self.rw),
                        is_read.eq(self.rw),
                        is_probe.eq(self.probe_only),
                        saved_tx.eq(self.tx_data),
                        in_data_byte.eq(0),
                        phase.eq(0),
                        bit_idx.eq(7),
                        self.ack_ok.eq(0),
                    ]
                    m.next = "START_COND"

            with m.State("START_COND"):
                m.d.comb += self.busy.eq(1)
                with m.If(tick):
                    with m.If(phase == 0):
                        m.d.sync += [self.sda_oe.eq(1), self.scl_oe.eq(0), phase.eq(1)]
                    with m.Else():
                        m.d.sync += [self.scl_oe.eq(1), phase.eq(0)]
                        m.next = "SEND_BYTE"

            with m.State("SEND_BYTE"):
                m.d.comb += self.busy.eq(1)
                with m.If(tick):
                    with m.Switch(phase):
                        with m.Case(0):
                            m.d.sync += [self.scl_oe.eq(1), self.sda_oe.eq(~shreg[7]), phase.eq(1)]
                        with m.Case(1):
                            m.d.sync += [self.scl_oe.eq(0), phase.eq(2)]
                        with m.Case(2):
                            m.d.sync += [self.scl_oe.eq(1), phase.eq(0)]
                            with m.If(bit_idx == 0):
                                m.next = "READ_ACK"
                            with m.Else():
                                m.d.sync += [bit_idx.eq(bit_idx - 1), shreg.eq(shreg << 1)]

            with m.State("READ_ACK"):
                m.d.comb += self.busy.eq(1)
                with m.If(tick):
                    with m.Switch(phase):
                        with m.Case(0):
                            m.d.sync += [self.sda_oe.eq(0), self.scl_oe.eq(1), phase.eq(1)]
                        with m.Case(1):
                            m.d.sync += [self.scl_oe.eq(0), phase.eq(2)]
                        with m.Case(2):
                            acked = ~self.sda_in
                            m.d.sync += [self.scl_oe.eq(1), phase.eq(0)]
                            with m.If(~in_data_byte):
                                m.d.sync += self.ack_ok.eq(acked)
                                with m.If(~acked | is_probe):
                                    m.next = "STOP_COND"
                                with m.Elif(is_read):
                                    m.d.sync += [bit_idx.eq(7), rx_sh.eq(0)]
                                    m.next = "RECV_BYTE"
                                with m.Else():
                                    m.d.sync += [shreg.eq(saved_tx), bit_idx.eq(7), in_data_byte.eq(1)]
                                    m.next = "SEND_BYTE"
                            with m.Else():
                                m.d.sync += self.ack_ok.eq(self.ack_ok & acked)
                                m.next = "STOP_COND"

            with m.State("RECV_BYTE"):
                m.d.comb += self.busy.eq(1)
                with m.If(tick):
                    with m.Switch(phase):
                        with m.Case(0):
                            m.d.sync += [self.sda_oe.eq(0), self.scl_oe.eq(1), phase.eq(1)]
                        with m.Case(1):
                            m.d.sync += [self.scl_oe.eq(0), phase.eq(2)]
                        with m.Case(2):
                            next_rx = (rx_sh[:7] << 1) | self.sda_in
                            m.d.sync += [self.scl_oe.eq(1), rx_sh.eq(next_rx), phase.eq(0)]
                            with m.If(bit_idx == 0):
                                m.d.sync += self.rx_data.eq(next_rx)
                                m.next = "SEND_NACK"
                            with m.Else():
                                m.d.sync += bit_idx.eq(bit_idx - 1)

            with m.State("SEND_NACK"):
                m.d.comb += self.busy.eq(1)
                with m.If(tick):
                    with m.Switch(phase):
                        with m.Case(0):
                            m.d.sync += [self.sda_oe.eq(0), self.scl_oe.eq(1), phase.eq(1)]
                        with m.Case(1):
                            m.d.sync += [self.scl_oe.eq(0), phase.eq(2)]
                        with m.Case(2):
                            m.d.sync += [self.scl_oe.eq(1), phase.eq(0)]
                            m.next = "STOP_COND"

            with m.State("STOP_COND"):
                m.d.comb += self.busy.eq(1)
                with m.If(tick):
                    with m.Switch(phase):
                        with m.Case(0):
                            m.d.sync += [self.sda_oe.eq(1), self.scl_oe.eq(1), phase.eq(1)]
                        with m.Case(1):
                            m.d.sync += [self.scl_oe.eq(0), phase.eq(2)]
                        with m.Case(2):
                            m.d.sync += [self.sda_oe.eq(0), self.done.eq(1), phase.eq(0)]
                            m.next = "IDLE"

        return m
