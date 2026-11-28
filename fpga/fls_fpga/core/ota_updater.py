"""Over-FTP Multiboot OTA updater FSM and OCP safety interlock inhibiting HV/TX during flashing."""

from __future__ import annotations

from amaranth import Array, Elaboratable, Module, Signal

from ..comms.fls1_framer import _crc32_next_byte
from ..domain.interfaces import ISafetyInterlock
from ..peripherals.spi_flash_ctrl import GOLDEN_PROTECT_END, W25q64FlashController

_MSG_OTA_CMD = 0x0008
_OP_BEGIN = 1
_OP_ERASE_BLOCK = 2
_OP_WRITE_PAGE = 3
_OP_VERIFY = 4
_OP_REBOOT = 5
_OTA_META_BYTES = 13


class OtaActiveInterlock(ISafetyInterlock):
    """OCP safety rule: unconditionally inhibits HV boost & TX pulser while OTA flashing is armed."""

    def __init__(self, bit_index: int = 4) -> None:
        self._bit_index = bit_index
        self.ota_active = Signal(name="il_ota_active")
        self._rearm = Signal(name="il_ota_rearm")
        self._tripped = Signal(name="il_ota_tripped")

    @property
    def name(self) -> str:
        return "ota_active"

    @property
    def bit_index(self) -> int:
        return self._bit_index

    @property
    def tripped(self) -> Signal:
        return self._tripped

    @property
    def rearm(self) -> Signal:
        return self._rearm

    def elaborate(self, platform) -> Module:
        m = Module()
        m.d.comb += self._tripped.eq(self.ota_active)
        return m


class OtaUpdater(Elaboratable):
    """Coordinates FLS1 OTA_CMD packets -> W25Q64 primary slot erase/program/CRC32-verify/reboot."""

    def __init__(self, page_buf_bytes: int = 256) -> None:
        self.page_buf_bytes = page_buf_bytes

        # Decoded command inputs from RgmiiUdpReceiver
        self.rx_frame_ok = Signal(name="ota_rx_ok")
        self.rx_msg_type = Signal(16, name="ota_rx_type")
        self.rx_seq = Signal(32, name="ota_rx_seq")
        self.rx_opcode = Signal(8, name="ota_rx_op")
        self.rx_addr = Signal(32, name="ota_rx_addr")
        self.rx_len = Signal(32, name="ota_rx_len")
        self.rx_crc32 = Signal(32, name="ota_rx_crc32")
        self.rx_pl_valid = Signal(name="ota_rx_pl_valid")
        self.rx_pl_byte = Signal(8, name="ota_rx_pl_byte")
        self.rx_pl_index = Signal(11, name="ota_rx_pl_idx")

        # Interface to W25q64FlashController
        self.fl_req_valid = Signal(name="ota_fl_req_valid")
        self.fl_req_op = Signal(2, name="ota_fl_req_op")
        self.fl_req_addr = Signal(24, name="ota_fl_req_addr")
        self.fl_req_len = Signal(24, name="ota_fl_req_len")
        self.fl_wr_byte = Signal(8, name="ota_fl_wr_byte")
        self.fl_wr_next = Signal(name="ota_fl_wr_next")
        self.fl_rd_valid = Signal(name="ota_fl_rd_valid")
        self.fl_rd_byte = Signal(8, name="ota_fl_rd_byte")
        self.fl_done = Signal(name="ota_fl_done")
        self.fl_guard_fault = Signal(name="ota_fl_guard_fault")

        # Status & response outputs
        self.ota_active = Signal(name="ota_active")
        self.verified_ok = Signal(name="ota_verified_ok")
        self.reboot_req = Signal(name="ota_reboot_req")
        self.ack_pulse = Signal(name="ota_ack_pulse")
        self.err_pulse = Signal(name="ota_err_pulse")
        self.resp_seq = Signal(32, name="ota_resp_seq")
        self.verify_crc = Signal(32, name="ota_verify_crc")

    def elaborate(self, platform) -> Module:
        m = Module()
        page_buf = Array(Signal(8, name=f"pg_{i}") for i in range(self.page_buf_bytes))
        rd_ptr = Signal(range(self.page_buf_bytes + 1))
        expected_crc = Signal(32)
        run_crc = Signal(32, init=0xFFFFFFFF)

        # Capture incoming WRITE_PAGE bytes (payload offset >= 13) into page buffer
        with m.If(self.rx_pl_valid & (self.rx_pl_index >= _OTA_META_BYTES)):
            buf_idx = Signal(range(self.page_buf_bytes))
            m.d.comb += buf_idx.eq((self.rx_pl_index - _OTA_META_BYTES)[:8])
            m.d.sync += page_buf[buf_idx].eq(self.rx_pl_byte)

        m.d.comb += self.fl_wr_byte.eq(page_buf[rd_ptr[:8]])
        with m.If(self.fl_wr_next):
            m.d.sync += rd_ptr.eq(rd_ptr + 1)

        m.d.sync += [self.fl_req_valid.eq(0), self.ack_pulse.eq(0), self.err_pulse.eq(0)]
        is_ota_frame = self.rx_frame_ok & (self.rx_msg_type == _MSG_OTA_CMD)

        with m.FSM(name="ota_fsm"):
            with m.State("IDLE"):
                m.d.comb += self.ota_active.eq(0)
                with m.If(is_ota_frame):
                    m.d.sync += self.resp_seq.eq(self.rx_seq)
                    with m.If((self.rx_opcode == _OP_BEGIN) & (self.rx_addr >= GOLDEN_PROTECT_END)):
                        m.d.sync += [
                            expected_crc.eq(self.rx_crc32),
                            self.verified_ok.eq(0),
                            self.reboot_req.eq(0),
                            self.ack_pulse.eq(1),
                        ]
                        m.next = "ARMED"
                    with m.Else():
                        m.d.sync += self.err_pulse.eq(1)

            with m.State("ARMED"):
                m.d.comb += self.ota_active.eq(1)
                with m.If(is_ota_frame):
                    m.d.sync += self.resp_seq.eq(self.rx_seq)
                    with m.Switch(self.rx_opcode):
                        with m.Case(_OP_BEGIN):
                            with m.If(self.rx_addr >= GOLDEN_PROTECT_END):
                                m.d.sync += [
                                    expected_crc.eq(self.rx_crc32),
                                    self.verified_ok.eq(0),
                                    self.ack_pulse.eq(1),
                                ]
                            with m.Else():
                                m.d.sync += self.err_pulse.eq(1)
                        with m.Case(_OP_ERASE_BLOCK):
                            m.d.sync += [
                                self.fl_req_op.eq(W25q64FlashController.OP_ERASE_64K),
                                self.fl_req_addr.eq(self.rx_addr[:24]),
                                self.fl_req_len.eq(0),
                                self.fl_req_valid.eq(1),
                            ]
                            m.next = "WAIT_FLASH"
                        with m.Case(_OP_WRITE_PAGE):
                            m.d.sync += [
                                rd_ptr.eq(0),
                                self.fl_req_op.eq(W25q64FlashController.OP_WRITE_PAGE),
                                self.fl_req_addr.eq(self.rx_addr[:24]),
                                self.fl_req_len.eq(self.rx_len[:24]),
                                self.fl_req_valid.eq(1),
                            ]
                            m.next = "WAIT_FLASH"
                        with m.Case(_OP_VERIFY):
                            m.d.sync += [
                                expected_crc.eq(self.rx_crc32),
                                run_crc.eq(0xFFFFFFFF),
                                self.fl_req_op.eq(W25q64FlashController.OP_READ),
                                self.fl_req_addr.eq(self.rx_addr[:24]),
                                self.fl_req_len.eq(self.rx_len[:24]),
                                self.fl_req_valid.eq(1),
                            ]
                            m.next = "WAIT_VERIFY"
                        with m.Case(_OP_REBOOT):
                            with m.If(self.verified_ok):
                                m.d.sync += [self.reboot_req.eq(1), self.ack_pulse.eq(1)]
                                m.next = "READY_REBOOT"
                            with m.Else():
                                m.d.sync += self.err_pulse.eq(1)
                        with m.Default():
                            m.d.sync += self.err_pulse.eq(1)

            with m.State("WAIT_FLASH"):
                m.d.comb += self.ota_active.eq(1)
                with m.If(self.fl_done):
                    with m.If(self.fl_guard_fault):
                        m.d.sync += self.err_pulse.eq(1)
                    with m.Else():
                        m.d.sync += self.ack_pulse.eq(1)
                    m.next = "ARMED"

            with m.State("WAIT_VERIFY"):
                m.d.comb += self.ota_active.eq(1)
                crc_after = Signal(32)
                with m.If(self.fl_rd_valid):
                    m.d.comb += crc_after.eq(_crc32_next_byte(run_crc, self.fl_rd_byte))
                    m.d.sync += run_crc.eq(crc_after)
                with m.Else():
                    m.d.comb += crc_after.eq(run_crc)
                with m.If(self.fl_done):
                    final_crc = Signal(32)
                    m.d.comb += final_crc.eq(~crc_after)
                    m.d.sync += self.verify_crc.eq(final_crc)
                    with m.If(final_crc == expected_crc):
                        m.d.sync += [self.verified_ok.eq(1), self.ack_pulse.eq(1)]
                    with m.Else():
                        m.d.sync += [self.verified_ok.eq(0), self.err_pulse.eq(1)]
                    m.next = "ARMED"

            with m.State("READY_REBOOT"):
                m.d.comb += self.ota_active.eq(1)

        return m
