"""Simulation tests for over-FTP Multiboot OTA: RGMII RX, W25Q64 Golden guard, and OtaUpdater FSM."""

from __future__ import annotations

import sys
import zlib
from pathlib import Path

from amaranth import Module
from amaranth.sim import Simulator

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "fpga"), str(ROOT)]

from fls_fpga.comms.rgmii_rx import RgmiiUdpReceiver
from fls_fpga.core.ota_updater import OtaActiveInterlock, OtaUpdater
from fls_fpga.peripherals.spi_flash_ctrl import GOLDEN_PROTECT_END, W25q64FlashController
from fls_fpga.safety.supervisor import CompositeSafetySupervisor
from tools.protocol.fls1 import Fls1Codec, MessageType, OtaCommandPayload, OtaOpcode


def _wrap_eth_udp(fls1_bytes: bytes) -> bytes:
    return b"\x55" * 7 + b"\xD5" + bytes(42) + fls1_bytes


async def _feed_rgmii_frame(ctx, rx: RgmiiUdpReceiver, raw_wire: bytes) -> None:
    ctx.set(rx.rx_ctl, 1)
    for b in raw_wire:
        ctx.set(rx.rxd, b & 0x0F)
        await ctx.tick()
        ctx.set(rx.rxd, (b >> 4) & 0x0F)
        await ctx.tick()
    ctx.set(rx.rx_ctl, 0)
    ctx.set(rx.rxd, 0)
    for _ in range(3):
        await ctx.tick()


class _W25q64BehavioralMock:
    """SPI Mode 0 W25Q64JVSIQ slave model: samples MOSI on SCK rise, updates MISO on SCK fall."""

    def __init__(self) -> None:
        self.mem: dict[int, int] = {}
        self.wel = False
        self.busy_polls = 0
        self.prev_sck = 0
        self.prev_cs = 1
        self.tx_bits: list[int] = []
        self.bytes_in: list[int] = []
        self.read_cursor: int | None = None
        self.pending_byte: int | None = None
        self.out_byte = 0
        self.out_bit = 7

    def step(self, cs_n: int, sck: int, mosi: int) -> int:
        if cs_n == 1:
            if self.prev_cs == 0 and self.bytes_in:
                self._commit_cmd()
            self.bytes_in.clear()
            self.tx_bits.clear()
            self.read_cursor = None
            self.pending_byte = None
            self.out_byte = 0
            self.prev_cs = 1
            self.prev_sck = sck
            return 0

        if self.prev_cs == 1:
            self.bytes_in.clear()
            self.tx_bits.clear()
            self.read_cursor = None
            self.pending_byte = None
            self.out_byte = 0
            self.out_bit = 7

        # Sample MOSI on SCK rising edge; launch next MISO bit on SCK falling edge
        if self.prev_sck == 0 and sck == 1:
            self.tx_bits.append(mosi)
            if len(self.tx_bits) == 8:
                val = int("".join(str(b) for b in self.tx_bits), 2)
                self.bytes_in.append(val)
                self.tx_bits.clear()
                self._queue_next_miso()
        elif self.prev_sck == 1 and sck == 0:
            if self.pending_byte is not None:
                self.out_byte = self.pending_byte
                self.pending_byte = None
                self.out_bit = 7
            elif self.out_bit > 0:
                self.out_bit -= 1

        self.prev_cs = cs_n
        self.prev_sck = sck
        return (self.out_byte >> self.out_bit) & 1

    def _queue_next_miso(self) -> None:
        cmd = self.bytes_in[0]
        if cmd == 0x05:  # RDSR1
            busy = 1 if self.busy_polls > 0 else 0
            if self.busy_polls > 0:
                self.busy_polls -= 1
            self.pending_byte = busy
        elif cmd == 0x03 and len(self.bytes_in) == 4:
            self.read_cursor = (self.bytes_in[1] << 16) | (self.bytes_in[2] << 8) | self.bytes_in[3]
            self.pending_byte = self.mem.get(self.read_cursor, 0xFF)
        elif cmd == 0x03 and self.read_cursor is not None and len(self.bytes_in) > 4:
            self.read_cursor += 1
            self.pending_byte = self.mem.get(self.read_cursor, 0xFF)

    def _commit_cmd(self) -> None:
        cmd = self.bytes_in[0]
        if cmd == 0x06:
            self.wel = True
        elif cmd == 0xD8 and self.wel and len(self.bytes_in) >= 4:
            base = (self.bytes_in[1] << 16) | (self.bytes_in[2] << 8) | self.bytes_in[3]
            for k in list(self.mem):
                if base <= k < base + 65536:
                    del self.mem[k]
            self.wel = False
            self.busy_polls = 1
        elif cmd == 0x02 and self.wel and len(self.bytes_in) >= 5:
            base = (self.bytes_in[1] << 16) | (self.bytes_in[2] << 8) | self.bytes_in[3]
            for i, b in enumerate(self.bytes_in[4:]):
                self.mem[base + i] = b
            self.wel = False
            self.busy_polls = 1


def test_rgmii_udp_receiver_parses_fls1_ota_and_rejects_bad_crc():
    codec = Fls1Codec()
    cmd = OtaCommandPayload(OtaOpcode.WRITE_PAGE, GOLDEN_PROTECT_END, 4, 0x11223344, b"\xCA\xFE\xBA\xBE")
    good_pkt = codec.encode_message(MessageType.OTA_CMD, 77, 1234, cmd)
    bad_pkt = bytearray(good_pkt)
    bad_pkt[-1] ^= 0x01

    dut = RgmiiUdpReceiver()
    seen_ok = False
    seen_bad = False
    latched: dict[str, int] = {}

    async def bench(ctx):
        nonlocal seen_ok, seen_bad
        ctx.set(dut.rx_ctl, 1)
        for b in _wrap_eth_udp(good_pkt):
            ctx.set(dut.rxd, b & 0x0F)
            await ctx.tick()
            ctx.set(dut.rxd, (b >> 4) & 0x0F)
            await ctx.tick()
            if ctx.get(dut.frame_ok) == 1:
                seen_ok = True
        ctx.set(dut.rx_ctl, 0)
        for _ in range(4):
            await ctx.tick()
            if ctx.get(dut.frame_ok) == 1:
                seen_ok = True
        latched["type"] = ctx.get(dut.msg_type)
        latched["seq"] = ctx.get(dut.sequence)
        latched["op"] = ctx.get(dut.ota_opcode)
        latched["addr"] = ctx.get(dut.ota_addr)
        latched["len"] = ctx.get(dut.ota_len)
        latched["crc"] = ctx.get(dut.ota_crc32)

        ctx.set(dut.rx_ctl, 1)
        for b in _wrap_eth_udp(bytes(bad_pkt)):
            ctx.set(dut.rxd, b & 0x0F)
            await ctx.tick()
            ctx.set(dut.rxd, (b >> 4) & 0x0F)
            await ctx.tick()
            if ctx.get(dut.frame_bad_crc) == 1:
                seen_bad = True
        ctx.set(dut.rx_ctl, 0)
        for _ in range(4):
            await ctx.tick()
            if ctx.get(dut.frame_bad_crc) == 1:
                seen_bad = True

    sim = Simulator(dut)
    sim.add_clock(1 / 16.384e6)
    sim.add_testbench(bench)
    sim.run()

    assert seen_ok and seen_bad
    assert latched == {
        "type": int(MessageType.OTA_CMD),
        "seq": 77,
        "op": int(OtaOpcode.WRITE_PAGE),
        "addr": GOLDEN_PROTECT_END,
        "len": 4,
        "crc": 0x11223344,
    }


def test_w25q64_golden_slot_guard_and_spi_erase_program_read():
    dut = W25q64FlashController(use_usrmclk=False)
    flash = _W25q64BehavioralMock()
    read_back: list[int] = []
    golden_cs_dropped = False
    guard_tripped = False

    async def bench(ctx):
        nonlocal golden_cs_dropped, guard_tripped
        # 1. Attempt erase inside protected Golden region (< 0x200000) -> MUST refuse without asserting CS!
        ctx.set(dut.req_op, W25q64FlashController.OP_ERASE_64K)
        ctx.set(dut.req_addr, 0x000000)
        ctx.set(dut.req_valid, 1)
        await ctx.tick()
        ctx.set(dut.req_valid, 0)
        for _ in range(6):
            if ctx.get(dut.cs_n) == 0:
                golden_cs_dropped = True
            if ctx.get(dut.guard_fault) == 1:
                guard_tripped = True
            await ctx.tick()

        # 2. Program 4 bytes at 0x200000 (Primary slot) and read them back
        payload = [0xDE, 0xAD, 0xBE, 0xEF]
        wr_idx = 0
        ctx.set(dut.req_op, W25q64FlashController.OP_WRITE_PAGE)
        ctx.set(dut.req_addr, GOLDEN_PROTECT_END)
        ctx.set(dut.req_len, len(payload))
        ctx.set(dut.wr_byte, payload[0])
        ctx.set(dut.req_valid, 1)
        await ctx.tick()
        ctx.set(dut.req_valid, 0)

        for _ in range(500):
            miso = flash.step(ctx.get(dut.cs_n), ctx.get(dut.sck), ctx.get(dut.mosi))
            ctx.set(dut.miso, miso)
            adv = ctx.get(dut.wr_next) == 1
            await ctx.tick()
            if adv and wr_idx + 1 < len(payload):
                wr_idx += 1
                ctx.set(dut.wr_byte, payload[wr_idx])
            if ctx.get(dut.done) == 1:
                flash.step(ctx.get(dut.cs_n), ctx.get(dut.sck), ctx.get(dut.mosi))
                break

        ctx.set(dut.req_op, W25q64FlashController.OP_READ)
        ctx.set(dut.req_addr, GOLDEN_PROTECT_END)
        ctx.set(dut.req_len, len(payload))
        ctx.set(dut.req_valid, 1)
        await ctx.tick()
        ctx.set(dut.req_valid, 0)

        for _ in range(400):
            miso = flash.step(ctx.get(dut.cs_n), ctx.get(dut.sck), ctx.get(dut.mosi))
            ctx.set(dut.miso, miso)
            await ctx.tick()
            if ctx.get(dut.rd_valid) == 1:
                read_back.append(ctx.get(dut.rd_byte))
            if ctx.get(dut.done) == 1:
                break

    sim = Simulator(dut)
    sim.add_clock(1 / 16.384e6)
    sim.add_testbench(bench)
    sim.run()

    assert guard_tripped and not golden_cs_dropped
    assert read_back == [0xDE, 0xAD, 0xBE, 0xEF]


def test_end_to_end_ota_over_rgmii_with_crc_verify_and_hv_safety_lockout():
    codec = Fls1Codec()
    rx = RgmiiUdpReceiver()
    ota = OtaUpdater()
    fl = W25q64FlashController(use_usrmclk=False)
    ota_il = OtaActiveInterlock(bit_index=4)
    sup = CompositeSafetySupervisor([ota_il])

    top = Module()
    top.submodules.rx = rx
    top.submodules.ota = ota
    top.submodules.fl = fl
    top.submodules.sup = sup
    top.d.comb += [
        ota.rx_frame_ok.eq(rx.frame_ok),
        ota.rx_msg_type.eq(rx.msg_type),
        ota.rx_seq.eq(rx.sequence),
        ota.rx_opcode.eq(rx.ota_opcode),
        ota.rx_addr.eq(rx.ota_addr),
        ota.rx_len.eq(rx.ota_len),
        ota.rx_crc32.eq(rx.ota_crc32),
        ota.rx_pl_valid.eq(rx.pl_valid),
        ota.rx_pl_byte.eq(rx.pl_byte),
        ota.rx_pl_index.eq(rx.pl_index),
        fl.req_valid.eq(ota.fl_req_valid),
        fl.req_op.eq(ota.fl_req_op),
        fl.req_addr.eq(ota.fl_req_addr),
        fl.req_len.eq(ota.fl_req_len),
        fl.wr_byte.eq(ota.fl_wr_byte),
        ota.fl_wr_next.eq(fl.wr_next),
        ota.fl_rd_valid.eq(fl.rd_valid),
        ota.fl_rd_byte.eq(fl.rd_byte),
        ota.fl_done.eq(fl.done),
        ota.fl_guard_fault.eq(fl.guard_fault),
        ota_il.ota_active.eq(ota.ota_active),
    ]

    image = b"ECP5-BITSTREAM-PAYLOAD-TEST-1234"
    img_crc = zlib.crc32(image) & 0xFFFFFFFF
    flash = _W25q64BehavioralMock()
    acks: list[int] = []
    hv_blocked_during_ota = True
    reboot_seen = False

    async def send_and_wait_ack(ctx, seq: int, payload: OtaCommandPayload) -> None:
        nonlocal hv_blocked_during_ota
        raw = _wrap_eth_udp(codec.encode_message(MessageType.OTA_CMD, seq, seq * 10, payload))
        ctx.set(rx.rx_ctl, 1)
        for b in raw:
            ctx.set(rx.rxd, b & 0x0F)
            ctx.set(fl.miso, flash.step(ctx.get(fl.cs_n), ctx.get(fl.sck), ctx.get(fl.mosi)))
            await ctx.tick()
            ctx.set(rx.rxd, (b >> 4) & 0x0F)
            ctx.set(fl.miso, flash.step(ctx.get(fl.cs_n), ctx.get(fl.sck), ctx.get(fl.mosi)))
            await ctx.tick()
        ctx.set(rx.rx_ctl, 0)
        for _ in range(1500):
            ctx.set(fl.miso, flash.step(ctx.get(fl.cs_n), ctx.get(fl.sck), ctx.get(fl.mosi)))
            await ctx.tick()
            if ctx.get(ota.ota_active) == 1 and ctx.get(sup.hv_bst_en_safe) != 0:
                hv_blocked_during_ota = False
            if ctx.get(ota.ack_pulse) == 1:
                acks.append(ctx.get(ota.resp_seq))
                return
            assert ctx.get(ota.err_pulse) == 0, f"Unexpected ERROR on seq={seq}"
        raise AssertionError(f"Timeout waiting ACK for seq={seq}")

    async def bench(ctx):
        nonlocal reboot_seen
        ctx.set(sup.hv_bst_req, 1)
        await send_and_wait_ack(ctx, 1, OtaCommandPayload(OtaOpcode.BEGIN, GOLDEN_PROTECT_END, len(image), img_crc))
        await send_and_wait_ack(ctx, 2, OtaCommandPayload(OtaOpcode.ERASE_BLOCK, GOLDEN_PROTECT_END, 65536))
        await send_and_wait_ack(ctx, 3, OtaCommandPayload(OtaOpcode.WRITE_PAGE, GOLDEN_PROTECT_END, len(image), 0, image))
        await send_and_wait_ack(ctx, 4, OtaCommandPayload(OtaOpcode.VERIFY, GOLDEN_PROTECT_END, len(image), img_crc))
        assert ctx.get(ota.verified_ok) == 1
        await send_and_wait_ack(ctx, 5, OtaCommandPayload(OtaOpcode.REBOOT, GOLDEN_PROTECT_END, 0, img_crc))
        reboot_seen = ctx.get(ota.reboot_req) == 1

    sim = Simulator(top)
    sim.add_clock(1 / 16.384e6)
    sim.add_testbench(bench)
    sim.run()

    assert acks == [1, 2, 3, 4, 5]
    assert hv_blocked_during_ota
    assert reboot_seen
    assert bytes(flash.mem[GOLDEN_PROTECT_END + i] for i in range(len(image))) == image
