import sys
sys.path.insert(0, "fpga"); sys.path.insert(0, "build")
from amaranth.sim import Simulator
from eth_mac_dbg import RgmiiPacketMac

dut = RgmiiPacketMac()
frame = bytes(range(64))
pushes, woks = [], []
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
    lastp = lastw = 0
    for _ in range(2000):
        await ctx.tick()
        p, w = ctx.get(dut.dbg_push), ctx.get(dut.dbg_wok)
        if p != lastp:
            pushes.append(ctx.get(dut.dbg_pushw)); lastp = p
        if w != lastw:
            woks.append(ctx.get(dut.dbg_wokw)); lastw = w
    print("pushes:", len(pushes), pushes[:20])
    print("pkt words:", len(woks), [hex(x) for x in woks[:20]])
sim = Simulator(dut)
sim.add_clock(1e-8); sim.add_clock(8e-9, domain="eth_tx"); sim.add_clock(8e-9, domain="eth_rx")
sim.add_testbench(bench); sim.run()
