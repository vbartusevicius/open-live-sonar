"""cocotb TB for the eth_mac packet buffer with a real DP16KD instance
(behavioural vendor model in dp16kd_model.v). Verifies write->read
latency and byte-exact frame emission through the primitive, which
Amaranth sims only exercise via the Memory fallback."""

import cocotb
from cocotb.clock import Clock
from cocotb.triggers import FallingEdge, RisingEdge, Timer


async def _write_frame(dut, frame: bytes):
    # ready is FF-derived so it is stable across a full clk cycle, but a
    # read immediately after RisingEdge may race the DUT's updates under
    # Verilator.  Sample it mid-cycle (falling edge), then assert en for
    # exactly one rising edge — en is never high while ready is low, so
    # tx_w_ovf must stay clear and no byte can be rejected.
    for i, b in enumerate(frame):
        while True:
            await FallingEdge(dut.clk)
            if dut.mac_tx_w_ready.value:
                break
        dut.mac_tx_w_data.value = b
        dut.mac_tx_w_last.value = 1 if i == len(frame) - 1 else 0
        dut.mac_tx_w_en.value = 1
        await RisingEdge(dut.clk)
        dut.mac_tx_w_en.value = 0
    dut.mac_tx_w_last.value = 0


async def _collect_frame(dut, timeout_edges: int = 8000) -> bytes:
    """Collect tx_byte while tx_en is high; a frame may contain
    mid-stream gaps, so stop only after a long idle tail."""
    got = []
    idle = 0
    cycle = 0
    for _ in range(timeout_edges):
        await RisingEdge(dut.eth_tx_clk)
        cycle += 1
        if dut.mac_tx_en.value:
            got.append(int(dut.mac_tx_byte.value))
            idle = 0
        else:
            idle += 1
            if got and idle > 40:
                break
    print("emit cycles:", cycle, "pulses:", len(got))
    return bytes(got)


@cocotb.test()
async def test_eth_mac_dp16kd_frame_roundtrip(dut):
    cocotb.start_soon(Clock(dut.clk, 12, units="ns").start())
    cocotb.start_soon(Clock(dut.eth_tx_clk, 8, units="ns").start())
    cocotb.start_soon(Clock(dut.eth_rx_clk, 8, units="ns").start())

    dut.rst.value = 1
    dut.eth_tx_rst.value = 1
    dut.eth_rx_rst.value = 1
    dut.mac_rx_dv_i.value = 0
    dut.mac_rx_err_i.value = 0
    dut.mac_rx_byte_i.value = 0
    dut.mac_tx_w_en.value = 0
    dut.mac_tx_w_last.value = 0
    dut.mac_tx_w_data.value = 0
    await Timer(300, units="ns")
    for _ in range(4):
        await RisingEdge(dut.clk)
    dut.rst.value = 0
    dut.eth_tx_rst.value = 0
    dut.eth_rx_rst.value = 0
    for _ in range(10):
        await RisingEdge(dut.clk)

    # flag any write presented while ready is low: the DUT drops it and
    # latches tx_w_ovf — a producer bug, not packet corruption.
    rejects = []
    async def _cmon():
        while True:
            await RisingEdge(dut.clk)
            if int(dut.mac_tx_w_en.value) and not int(dut.mac_tx_w_ready.value):
                rejects.append(int(dut.mac_tx_w_data.value))
    cocotb.start_soon(_cmon())

    frames = [bytes(range(32)), bytes(range(64)),
              bytes((0xA5 ^ i) & 0xFF for i in range(300))]
    for frame in frames:
        await _write_frame(dut, frame)
        got = await _collect_frame(dut)
        missing = [b for b in frame if b not in got]
        assert got == frame, (
            f"DP16KD path corrupted frame: {len(got)} B vs {len(frame)} B; "
            f"missing {[hex(b) for b in missing]}; "
            f"head {got[:8].hex()} vs {frame[:8].hex()}"
        )
        # inter-frame gap: give the CDC handshake room before the next burst
        for _ in range(40):
            await RisingEdge(dut.clk)

    assert not rejects, f"writes presented while !ready: {rejects}"
    assert int(dut.mac_tx_w_ovf.value) == 0
