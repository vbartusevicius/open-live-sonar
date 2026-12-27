import sys
sys.path.insert(0, "fpga")
from amaranth.sim import Simulator
from fls_fpga.comms.eth_mac import RgmiiPacketMac

dut = RgmiiPacketMac()
frame = bytes(range(64))
out = []
async def bench(ctx):
    for i, b in enumerate(frame):
        ctx.set(dut.tx_w_data, b)
        ctx.set(dut.tx_w_last, i == len(frame) - 1)
        ctx.set(dut.tx_w_en, 1)
        while not ctx.get(dut.tx_w_ready):
            await ctx.tick()
        await ctx.tick()
        ctx.set(dut.tx_w_en, 0)
        ctx.set(dut.tx_w_last, 0)
    for _ in range(3000):
        await ctx.tick()
        if ctx.get(dut.tx_en):
            out.append(ctx.get(dut.tx_byte))
    missing = [b for b in frame if b not in out]
    print("emitted:", len(out), "missing", [hex(b) for b in missing][:8])
sim = Simulator(dut)
P = 1e-8
sim.add_clock(P)
sim.add_clock(P, domain="eth_tx")
sim.add_clock(P, domain="eth_rx")
sim.add_testbench(bench)
sim.run()
