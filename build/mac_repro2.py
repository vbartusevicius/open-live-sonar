import sys
sys.path.insert(0, "fpga"); sys.path.insert(0, "build")
from amaranth.sim import Simulator
from eth_mac_dbg import RgmiiPacketMac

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
    print("accepted_writes=64? emitted:", len(out))
    print("dbg_push", ctx.get(dut.dbg_push), "dbg_wok", ctx.get(dut.dbg_wok), "dbg_ren", ctx.get(dut.dbg_ren))
sim = Simulator(dut)
sim.add_clock(1e-8); sim.add_clock(8e-9, domain="eth_tx"); sim.add_clock(8e-9, domain="eth_rx")
sim.add_testbench(bench); sim.run()
