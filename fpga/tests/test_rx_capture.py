"""Simulation tests for parallel 8-lane ADS131M08 capture (32ch, 64ch partial, and 128ch full)."""

from __future__ import annotations

import sys
from pathlib import Path

from amaranth.sim import Simulator

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "fpga"))

from fls_fpga.rx.ads131m08_slot import Ads131m08SlotCapture
from fls_fpga.rx.slot_bank import RxSlotBank


def _expected_iq(slot: int, ch: int) -> tuple[int, int]:
    i_val = ((slot + 1) * 1000 + ch * 37) - 2000
    q_val = -((slot + 1) * 500 + ch * 19) + 1000
    return i_val, q_val


def _slot_lane_words(slot: int) -> list[list[int]]:
    """Build 8 lanes x 10 24-bit ADS131M08 words (word 0=status, 1..8=4x(I,Q), 9=CRC)."""
    lanes: list[list[int]] = []
    for lane in range(8):
        words = [0x050000]  # status word
        for sub in range(4):
            ch = lane * 4 + sub
            iv, qv = _expected_iq(slot, ch)
            words.append(((iv & 0xFFFF) << 8) | 0x3A)
            words.append(((qv & 0xFFFF) << 8) | 0x5C)
        words.append(0x000000)  # CRC word
        lanes.append(words)
    return lanes


def test_ads131m08_boot_init_disables_global_chop_and_captures_32ch():
    dut = Ads131m08SlotCapture(slot_id=0)
    words_per_lane = _slot_lane_words(0)
    captured: dict[int, tuple[int, int]] = {}
    din_bits: list[int] = []

    async def bench(ctx):
        ctx.set(dut.slot_enable, 1)
        ctx.set(dut.drdy_n, 1)

        # 1. Trigger ADS131M08 CFG register write and verify Global-Chop bit (bit 8 of CFG) is 0
        ctx.set(dut.init_cfg_req, 1)
        await ctx.tick()
        ctx.set(dut.init_cfg_req, 0)
        for _ in range(120):
            await ctx.tick()
            if ctx.get(dut.sclk) == 1:
                din_bits.append(ctx.get(dut.din))
            if ctx.get(dut.cfg_sent) == 1:
                break
        assert ctx.get(dut.cfg_sent) == 1
        assert len(din_bits) == 48
        wreg_val = int("".join(str(b) for b in din_bits[24:48]), 2)
        assert wreg_val == 0x060000
        assert (wreg_val & (1 << 16)) == 0  # GC_EN bit is strictly 0

        # 2. Pulse DRDY falling edge and stream 8 parallel DOUT lanes
        ctx.set(dut.capture_arm, 1)
        await ctx.tick()
        ctx.set(dut.drdy_n, 0)
        await ctx.tick()
        ctx.set(dut.drdy_n, 1)

        bit_count = 0
        prev_sclk = 0
        for _ in range(620):
            w_idx = bit_count // 24
            b_idx = 23 - (bit_count % 24)
            if w_idx < 10:
                lane_mask = 0
                for lane in range(8):
                    if (words_per_lane[lane][w_idx] >> b_idx) & 1:
                        lane_mask |= 1 << lane
                ctx.set(dut.dout, lane_mask)
            await ctx.tick()
            cur_sclk = ctx.get(dut.sclk)
            # SPI Mode 1: slave shifts out next bit after SCLK falling edge (DUT samples in SHIFT_FALL)
            if prev_sclk == 1 and cur_sclk == 0:
                bit_count += 1
            prev_sclk = cur_sclk
            if ctx.get(dut.out_valid) == 1:
                ch = ctx.get(dut.out_ch)
                captured[ch] = (ctx.get(dut.out_i), ctx.get(dut.out_q))
                if ctx.get(dut.out_last) == 1:
                    break

    sim = Simulator(dut)
    sim.add_clock(1 / 16.384e6)
    sim.add_testbench(bench)
    sim.run()

    assert len(captured) == 32
    for ch in range(32):
        assert captured[ch] == _expected_iq(0, ch), f"Channel {ch} mismatch"


def test_rx_slot_bank_supports_partial_64ch_and_full_128ch():
    for mask, expected_channels in ((0b0101, 64), (0b1111, 128)):
        dut = RxSlotBank(slots=4)
        slot_words = [_slot_lane_words(s) for s in range(4)]
        captured: dict[int, tuple[int, int]] = {}

        async def bench(ctx):
            ctx.set(dut.slot_enable_mask, mask)
            ctx.set(dut.capture_arm, 1)
            ctx.set(dut.drdy_n, 0b1111)
            await ctx.tick()
            assert ctx.get(dut.active_channel_count) == expected_channels

            # Empty slots stay idle-high DRDY=1; only populated slots pulse DRDY low
            ctx.set(dut.drdy_n, (~mask) & 0xF)
            await ctx.tick()
            ctx.set(dut.drdy_n, 0b1111)

            bit_count = 0
            prev_sclk = 0
            for _ in range(800):
                w_idx = bit_count // 24
                b_idx = 23 - (bit_count % 24)
                if w_idx < 10:
                    for s in range(4):
                        if not ((mask >> s) & 1):
                            continue
                        lm = 0
                        for lane in range(8):
                            if (slot_words[s][lane][w_idx] >> b_idx) & 1:
                                lm |= 1 << lane
                        ctx.set(dut.dout_lanes[s], lm)
                await ctx.tick()
                cur_sclk = ctx.get(dut.sclk)
                if prev_sclk == 1 and cur_sclk == 0:
                    bit_count += 1
                prev_sclk = cur_sclk
                if ctx.get(dut.out_valid) == 1:
                    captured[ctx.get(dut.out_ch)] = (ctx.get(dut.out_i), ctx.get(dut.out_q))
                    if ctx.get(dut.out_last) == 1:
                        break

        sim = Simulator(dut)
        sim.add_clock(1 / 16.384e6)
        sim.add_testbench(bench)
        sim.run()

        assert len(captured) == expected_channels
        for s in range(4):
            if (mask >> s) & 1:
                for ch in range(32):
                    assert captured[s * 32 + ch] == _expected_iq(s, ch)
            else:
                for ch in range(32):
                    assert (s * 32 + ch) not in captured
