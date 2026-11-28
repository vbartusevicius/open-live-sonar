"""Colorlight i9 W25Q64JVSIQ 8 MB SPI Flash controller with ECP5 USRMCLK and Golden-slot guard."""

from __future__ import annotations

from amaranth import Const, Elaboratable, Instance, Module, Signal

# W25Q64JVSIQ opcodes
_CMD_WRITE_ENABLE = 0x06
_CMD_READ_SR1 = 0x05
_CMD_PAGE_PROG = 0x02
_CMD_READ_DATA = 0x03
_CMD_BLOCK_ERASE_64K = 0xD8

# Hardwired Golden rescue region (0x000000..0x1FFFFF) cannot be erased or programmed over OTA
GOLDEN_PROTECT_END = 0x00200000


class W25q64FlashController(Elaboratable):
    """SPI Mode 0 flash controller enforcing addr >= 0x200000 on all write/erase commands."""

    OP_READ = 1
    OP_ERASE_64K = 2
    OP_WRITE_PAGE = 3

    def __init__(self, use_usrmclk: bool = False) -> None:
        self.use_usrmclk = use_usrmclk

        # Command interface
        self.req_valid = Signal(name="fl_req_valid")
        self.req_op = Signal(2, name="fl_req_op")
        self.req_addr = Signal(24, name="fl_req_addr")
        self.req_len = Signal(24, name="fl_req_len")

        # Page write data feed (pull interface)
        self.wr_byte = Signal(8, name="fl_wr_byte")
        self.wr_next = Signal(name="fl_wr_next")

        # Streaming read-back output
        self.rd_valid = Signal(name="fl_rd_valid")
        self.rd_byte = Signal(8, name="fl_rd_byte")

        # Status outputs
        self.busy = Signal(name="fl_busy")
        self.done = Signal(name="fl_done")
        self.guard_fault = Signal(name="fl_guard_fault")

        # External W25Q64 SPI pins (CS=R2, MOSI=W2, MISO=V2, SCK=USRMCLK)
        self.cs_n = Signal(init=1, name="fl_cs_n")
        self.sck = Signal(init=0, name="fl_sck")
        self.mosi = Signal(init=0, name="fl_mosi")
        self.miso = Signal(init=0, name="fl_miso")

    def elaborate(self, platform) -> Module:
        m = Module()
        if self.use_usrmclk:
            # ECP5 user access to dedicated CCLK/MCLK pin (U3 on Colorlight i9 v7.2)
            m.submodules.usrmclk = Instance(
                "USRMCLK",
                i_USRMCLKI=self.sck,
                i_USRMCLKTS=Const(0),
            )

        op_reg = Signal(2)
        addr_reg = Signal(24)
        rem_reg = Signal(24)
        sh_tx = Signal(8)
        sh_rx = Signal(8)
        bit_cnt = Signal(3)
        hdr_idx = Signal(3)
        sub_phase = Signal()
        need_wren = Signal()
        poll_phase = Signal(2)  # 0=send 0x05, 1=read SR1

        m.d.sync += [self.done.eq(0), self.guard_fault.eq(0), self.rd_valid.eq(0)]
        m.d.comb += self.wr_next.eq(0)

        is_write_op = (self.req_op == self.OP_ERASE_64K) | (self.req_op == self.OP_WRITE_PAGE)
        violates_golden = is_write_op & (self.req_addr < GOLDEN_PROTECT_END)

        with m.FSM(name="w25q64_fsm"):
            with m.State("IDLE"):
                m.d.comb += self.busy.eq(0)
                m.d.sync += [self.cs_n.eq(1), self.sck.eq(0), self.mosi.eq(0)]
                with m.If(self.req_valid):
                    with m.If(violates_golden):
                        # Hard hardware refusal: CS never asserts, WREN never issued
                        m.d.sync += [self.guard_fault.eq(1), self.done.eq(1)]
                    with m.Elif(self.req_op != 0):
                        m.d.sync += [
                            op_reg.eq(self.req_op),
                            addr_reg.eq(self.req_addr),
                            rem_reg.eq(self.req_len),
                            need_wren.eq(is_write_op),
                            sub_phase.eq(0),
                            bit_cnt.eq(7),
                        ]
                        with m.If(is_write_op):
                            m.d.sync += [self.cs_n.eq(0), sh_tx.eq(_CMD_WRITE_ENABLE)]
                            m.next = "WREN_SHIFT"
                        with m.Else():
                            m.d.sync += [self.cs_n.eq(0), hdr_idx.eq(0), sh_tx.eq(_CMD_READ_DATA)]
                            m.next = "HDR_SHIFT"

            with m.State("WREN_SHIFT"):
                m.d.comb += self.busy.eq(1)
                with m.If(~sub_phase):
                    m.d.sync += [self.sck.eq(0), self.mosi.eq(sh_tx[7]), sub_phase.eq(1)]
                with m.Else():
                    m.d.sync += [self.sck.eq(1), sub_phase.eq(0)]
                    with m.If(bit_cnt == 0):
                        m.next = "WREN_CS_HIGH"
                    with m.Else():
                        m.d.sync += [bit_cnt.eq(bit_cnt - 1), sh_tx.eq(sh_tx << 1)]

            with m.State("WREN_CS_HIGH"):
                m.d.comb += self.busy.eq(1)
                cmd = Signal(8)
                with m.If(op_reg == self.OP_ERASE_64K):
                    m.d.comb += cmd.eq(_CMD_BLOCK_ERASE_64K)
                with m.Else():
                    m.d.comb += cmd.eq(_CMD_PAGE_PROG)
                m.d.sync += [self.cs_n.eq(1), self.sck.eq(0), hdr_idx.eq(0), bit_cnt.eq(7), sh_tx.eq(cmd)]
                m.next = "HDR_CS_LOW"

            with m.State("HDR_CS_LOW"):
                m.d.comb += self.busy.eq(1)
                m.d.sync += [self.cs_n.eq(0), sub_phase.eq(0)]
                m.next = "HDR_SHIFT"

            with m.State("HDR_SHIFT"):
                m.d.comb += self.busy.eq(1)
                with m.If(~sub_phase):
                    m.d.sync += [self.sck.eq(0), self.mosi.eq(sh_tx[7]), sub_phase.eq(1)]
                with m.Else():
                    m.d.sync += [self.sck.eq(1), sub_phase.eq(0)]
                    with m.If(bit_cnt == 0):
                        m.d.sync += bit_cnt.eq(7)
                        with m.Switch(hdr_idx):
                            with m.Case(0):
                                m.d.sync += [hdr_idx.eq(1), sh_tx.eq(addr_reg[16:24])]
                            with m.Case(1):
                                m.d.sync += [hdr_idx.eq(2), sh_tx.eq(addr_reg[8:16])]
                            with m.Case(2):
                                m.d.sync += [hdr_idx.eq(3), sh_tx.eq(addr_reg[0:8])]
                            with m.Case(3):
                                with m.If(op_reg == self.OP_ERASE_64K):
                                    m.next = "POLL_CS_HIGH"
                                with m.Elif(rem_reg == 0):
                                    m.d.sync += [self.cs_n.eq(1), self.sck.eq(0), self.done.eq(1)]
                                    m.next = "IDLE"
                                with m.Elif(op_reg == self.OP_WRITE_PAGE):
                                    m.d.sync += sh_tx.eq(self.wr_byte)
                                    m.d.comb += self.wr_next.eq(1)
                                    m.next = "DATA_SHIFT"
                                with m.Else():
                                    m.d.sync += [sh_tx.eq(0), sh_rx.eq(0)]
                                    m.next = "DATA_SHIFT"
                    with m.Else():
                        m.d.sync += [bit_cnt.eq(bit_cnt - 1), sh_tx.eq(sh_tx << 1)]

            with m.State("DATA_SHIFT"):
                m.d.comb += self.busy.eq(1)
                with m.If(~sub_phase):
                    m.d.sync += [self.sck.eq(0), self.mosi.eq(sh_tx[7]), sub_phase.eq(1)]
                with m.Else():
                    next_rx = (sh_rx[:7] << 1) | self.miso
                    m.d.sync += [self.sck.eq(1), sh_rx.eq(next_rx), sub_phase.eq(0)]
                    with m.If(bit_cnt == 0):
                        m.d.sync += bit_cnt.eq(7)
                        with m.If(op_reg == self.OP_READ):
                            m.d.sync += [self.rd_byte.eq(next_rx), self.rd_valid.eq(1)]
                        with m.If(rem_reg == 1):
                            with m.If(op_reg == self.OP_WRITE_PAGE):
                                m.next = "POLL_CS_HIGH"
                            with m.Else():
                                m.d.sync += [self.cs_n.eq(1), self.sck.eq(0), self.done.eq(1)]
                                m.next = "IDLE"
                        with m.Else():
                            m.d.sync += rem_reg.eq(rem_reg - 1)
                            with m.If(op_reg == self.OP_WRITE_PAGE):
                                m.d.sync += sh_tx.eq(self.wr_byte)
                                m.d.comb += self.wr_next.eq(1)
                    with m.Else():
                        m.d.sync += [bit_cnt.eq(bit_cnt - 1), sh_tx.eq(sh_tx << 1)]

            with m.State("POLL_CS_HIGH"):
                m.d.comb += self.busy.eq(1)
                m.d.sync += [
                    self.cs_n.eq(1),
                    self.sck.eq(0),
                    poll_phase.eq(0),
                    bit_cnt.eq(7),
                    sh_tx.eq(_CMD_READ_SR1),
                ]
                m.next = "POLL_CS_LOW"

            with m.State("POLL_CS_LOW"):
                m.d.comb += self.busy.eq(1)
                m.d.sync += [self.cs_n.eq(0), sub_phase.eq(0), sh_rx.eq(0)]
                m.next = "POLL_SHIFT"

            with m.State("POLL_SHIFT"):
                m.d.comb += self.busy.eq(1)
                with m.If(~sub_phase):
                    m.d.sync += [self.sck.eq(0), self.mosi.eq(sh_tx[7]), sub_phase.eq(1)]
                with m.Else():
                    next_sr = (sh_rx[:7] << 1) | self.miso
                    m.d.sync += [self.sck.eq(1), sh_rx.eq(next_sr), sub_phase.eq(0)]
                    with m.If(bit_cnt == 0):
                        m.d.sync += bit_cnt.eq(7)
                        with m.If(poll_phase == 0):
                            m.d.sync += [poll_phase.eq(1), sh_tx.eq(0)]
                        with m.Else():
                            # SR1 bit 0 = BUSY/WIP; keep polling until flash internal cycle finishes
                            with m.If(next_sr[0]):
                                m.next = "POLL_CS_HIGH"
                            with m.Else():
                                m.d.sync += [self.cs_n.eq(1), self.sck.eq(0), self.done.eq(1)]
                                m.next = "IDLE"
                    with m.Else():
                        m.d.sync += [bit_cnt.eq(bit_cnt - 1), sh_tx.eq(sh_tx << 1)]

        return m
