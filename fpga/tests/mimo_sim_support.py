"""Shared sim infra for the MIMO e2e tests: pin-level SDRAM model,
adc+seq+sdram+udp+mac harness, ADS7046 SDO driver, UDP frame parser."""

from __future__ import annotations

import sys
import zlib
from pathlib import Path

from amaranth import Elaboratable, Module
from amaranth.lib.fifo import SyncFIFO

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "fpga"))
sys.path.insert(0, str(ROOT))

from fls_fpga.comms.eth_mac import RgmiiPacketMac  # noqa: E402
from fls_fpga.comms.rgmii_udp import RgmiiUdpTransmitter  # noqa: E402
from fls_fpga.mimo.ads7046 import Ads7046Bank  # noqa: E402
from fls_fpga.mimo.capture_seq import PingCaptureSequencer  # noqa: E402
from fls_fpga.mimo.fdm_tx import FdmTxBank  # noqa: E402
from fls_fpga.mimo.sdram import SdramStreamCtrl  # noqa: E402
from sim.fls_sim.ads7046 import ads7046_frame_bits  # noqa: E402

PERIOD = 1 / 100e6

# ---------------- pin-level SDRAM model (command/BL4 subset) ----------------
CMD_ACT, CMD_RD, CMD_WR, CMD_PRE, CMD_REF, CMD_LMR, CMD_NOP = \
    0b011, 0b101, 0b100, 0b010, 0b001, 0b000, 0b111


class SdramModel:
    """Minimal M12L64322A: decode commands, honor CL2/BL4, dict storage."""

    CL = 3  # dummy ticks between RD cmd visible and first beat on the bus

    def __init__(self) -> None:
        self.mem: dict[int, int] = {}
        self.rows = [0] * 4
        self.writes = 0
        self.reads = 0
        self.refreshes = 0
        self.rd_queue: list[int] = []  # addresses pending readout
        self.wr_burst: list[int] = []
        self.a10_term = False

    def tick(self, ctx, dut):
        cmd = (ctx.get(dut.sd_ras_n) << 2) | (ctx.get(dut.sd_cas_n) << 1) \
            | ctx.get(dut.sd_we_n)
        a = ctx.get(dut.sd_a)
        ba = ctx.get(dut.sd_ba)
        # drive read data
        if self.rd_queue:
            addr = self.rd_queue.pop(0)
            ctx.set(dut.sd_dq_i, self.mem.get(addr, 0))
            self.reads += 1
        else:
            ctx.set(dut.sd_dq_i, 0)
        if cmd == CMD_ACT:
            self.rows[ba] = a & 0x7FF
        elif cmd == CMD_WR:
            col = a & 0xFF
            self.a10_term = bool(a & 0x400)
            self.wr_burst = [
                (self.rows[ba] << 10) | (ba << 8) | ((col + k) & 0xFF)
                for k in range(4)
            ]
        elif cmd == CMD_RD:
            col = a & 0xFF
            base = (self.rows[ba] << 10) | (ba << 8)
            for k in range(self.CL):
                self.rd_queue.append(-1)
            self.rd_queue += [(base | ((col + k) & 0xFF)) for k in range(4)]
        elif cmd == CMD_REF:
            self.refreshes += 1
        if ctx.get(dut.sd_dq_oe):
            w = ctx.get(dut.sd_dq_o)
            if self.wr_burst:
                self.mem[self.wr_burst.pop(0)] = w
                self.writes += 1


class PingHarness(Elaboratable):
    """adc + seq + sdram + udp tx + mac, all in sim-visible domains."""

    def __init__(self, adc_period: int = 37, n_samples: int = 96,
                 cap_words: int | None = None) -> None:
        self.adc_period = adc_period
        self.n_samples = n_samples
        self.adc = Ads7046Bank(channels=64, groups=1)
        self.cap_words = cap_words
        kw = {} if cap_words is None else {"cap_words": cap_words}
        self.seq = PingCaptureSequencer(**kw)
        self.sdram = SdramStreamCtrl()
        self.udp = RgmiiUdpTransmitter()
        self.mac = RgmiiPacketMac()
        self.tx = FdmTxBank(channels=4)
        # same registered byte skids as MimoCaptureCore wiring
        self.skid_in = SyncFIFO(width=9, depth=4)
        self.skid_out = SyncFIFO(width=9, depth=4)

        from amaranth import Signal
        self.sdo = Signal(64)
        self.cmd_start = Signal()
        self.tx_busy0 = Signal()

    def elaborate(self, platform) -> Module:
        m = Module()
        for nm in ("adc", "seq", "sdram", "udp", "mac", "tx",
                   "skid_in", "skid_out"):
            m.submodules[nm] = getattr(self, nm)
        a, q, sd, u, mc = self.adc, self.seq, self.sdram, self.udp, self.mac
        m.d.comb += [
            a.enable.eq(q.adc_enable), a.sdo.eq(self.sdo),
            # 37 cycles @ 80 MHz = 2.16 MSPS: full-rate capture. The chained
            # BL4 write path (~78 Mw/s) sustains 64 ch * 24 w * 2.16 MSPS
            # (~52 Mw/s) across refresh and row-wrap stalls.
            a.sclk_half_cycles.eq(1), a.sample_period_cycles.eq(self.adc_period),
            q.sample_valid.eq(a.sample_valid), q.sample_data.eq(a.sample_data),
            q.cmd_start.eq(self.cmd_start), q.tx_active.eq(self.tx_busy0),
            q.safety_inhibit.eq(0), q.temp_raw.eq(0x1234),
            q.sensor_valid.eq(1), q.hv_raw.eq(0), q.settings_id.eq(0xABCD),
            # swapped-input wiring: line LOW = rail proven up (hv_raw=0)
            q.hv_valid.eq(1), q.hv_present.eq(1), q.hv_ready.eq(1),
            q.n_samples.eq(self.n_samples), q.blank_samples.eq(4), q.gain_sample.eq(50),
            q.fs_hz.eq(2_162_162),
            sd.wr_start.eq(q.sd_wr_start), sd.wr_addr.eq(q.sd_wr_addr),
            sd.wr_valid.eq(q.sd_wr_valid), sd.wr_data.eq(q.sd_wr_data),
            sd.wr_stop.eq(q.sd_wr_stop), q.sd_wr_ready.eq(sd.wr_ready),
            sd.rd_start_req.eq(q.sd_rd_start), sd.rd_addr.eq(q.sd_rd_addr),
            sd.rd_len.eq(q.sd_rd_len), q.sd_rd_valid.eq(sd.rd_valid),
            q.sd_rd_data.eq(sd.rd_data), q.sd_rd_done.eq(sd.rd_done),
            sd.rd_ready.eq(q.sd_rd_ready),
            q.pl_ready.eq(q.framer.payload_ready),
            q.framer.payload_valid.eq(q.pl_valid),
            q.framer.payload_byte.eq(q.pl_byte),
            # framer -> skid_in -> udp -> skid_out -> mac (mirrors core.py)
            self.skid_in.w_en.eq(q.framer.out_valid & self.skid_in.w_rdy),
            self.skid_in.w_data.eq((q.framer.out_last << 8) | q.framer.out_byte),
            q.framer.out_ready.eq(self.skid_in.w_rdy),
            u.in_valid.eq(self.skid_in.r_rdy),
            u.in_byte.eq(self.skid_in.r_data[0:8]),
            u.in_last.eq(self.skid_in.r_data[8]),
            self.skid_in.r_en.eq(self.skid_in.r_rdy & u.in_ready),
            u.udp_payload_len.eq(q.framer.payload_len + 28),
            self.skid_out.w_en.eq(u.out_valid & self.skid_out.w_rdy),
            self.skid_out.w_data.eq((u.out_last << 8) | u.out_byte),
            u.out_ready.eq(self.skid_out.w_rdy),
            mc.tx_w_en.eq(self.skid_out.r_rdy),
            mc.tx_w_data.eq(self.skid_out.r_data[0:8]),
            mc.tx_w_last.eq(self.skid_out.r_data[8]),
            self.skid_out.r_en.eq(self.skid_out.r_rdy & mc.tx_w_ready),
        ]
        return m


def _parse_udp_frames(collected: list[tuple[int, int]]):
    """collected: (byte, en) pairs in eth_tx order -> UDP payload list."""
    frames = []
    cur = []
    for b, en in collected:
        if en:
            cur.append(b)
        elif cur:
            frames.append(bytes(cur))
            cur = []
    payloads = []
    for f in frames:
        # strip 8B preamble, 14 eth, 20 ip, 8 udp, 4 fcs
        assert f[:7] == b"\x55" * 7 and f[7] == 0xD5
        # independent FCS check: Ethernet CRC-32 over dst..payload
        fcs = int.from_bytes(f[-4:], "little")
        assert fcs == zlib.crc32(f[8:-4]) & 0xFFFFFFFF, "bad frame FCS"
        udp = f[8 + 14 + 20:-4]
        assert len(udp) >= 8
        payloads.append(udp[8:])
    return payloads


class _SdoDriver:
    """ADS7046 pin model: drive per-lane SDO after each SCLK rising edge."""

    def __init__(self, dut, expected_fn, n_samples: int) -> None:
        self.dut = dut
        self.fn = expected_fn
        self.n = n_samples
        self.sample_no = 0
        self.fall = 0
        self.prev = 0
        self._bits_cache: list[list[int]] | None = None
        self._bits_s = -1

    def tick(self, ctx) -> None:
        dut = self.dut
        cur = ctx.get(dut.adc.sclk[0])
        if self.prev == 0 and cur == 1:
            self.fall += 1
            if self._bits_s != self.sample_no:
                s = min(self.sample_no, self.n - 1)
                self._bits_cache = [
                    ads7046_frame_bits(self.fn(s, ch)) for ch in range(64)]
                self._bits_s = self.sample_no
            word = 0
            for ch in range(64):
                bits = self._bits_cache[ch]
                if self.fall < len(bits) and bits[self.fall]:
                    word |= 1 << ch
            ctx.set(dut.sdo, word)
        self.prev = cur
        if ctx.get(dut.adc.sample_valid):
            # expected_fn indexes ACQ-captured samples only (state 3)
            if ctx.get(dut.seq.state_code) == 3:
                self.sample_no = min(self.sample_no + 1, self.n - 1)
            self.fall = 0


async def _wait_sdram_ready(ctx, dut, model):
    for _ in range(30_000):
        if ctx.get(dut.sdram.ready):
            return
        await ctx.tick()
        model.tick(ctx, dut.sdram)
    raise AssertionError("SDRAM never became ready")
