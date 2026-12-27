"""EthServices ARP/ICMP reply check: template RAM + LOAD fill FSM."""
import sys

sys.path.insert(0, "fpga")

from amaranth.sim import Simulator  # noqa: E402

from fls_fpga.mimo.eth_services import EthServices, OUR_IP, OUR_MAC  # noqa: E402

THEIR_MAC = [0xAA, 0xBB, 0xCC, 0xDD, 0xEE, 0xFF]
THEIR_IP = [192, 168, 1, 5]


def _arp_request() -> list[int]:
    return ([0xFF] * 6 + THEIR_MAC + [0x08, 0x06,
            0, 1, 0x08, 0, 6, 4, 0, 1] + THEIR_MAC + THEIR_IP +
            [0] * 6 + list(OUR_IP))


def _run(svc: EthServices, frame: list[int], cycles: int = 1200) -> list[int]:
    out: list[int] = []

    async def drive(ctx):
        ctx.set(svc.tx_grant, 1)
        ctx.set(svc.out_ready, 1)
        for i, b in enumerate(frame):
            ctx.set(svc.rx_valid, 1)
            ctx.set(svc.rx_byte, b)
            ctx.set(svc.rx_last, 1 if i == len(frame) - 1 else 0)
            await ctx.tick()
        ctx.set(svc.rx_valid, 0)
        ctx.set(svc.rx_last, 0)

    async def capture(ctx):
        for _ in range(cycles):
            await ctx.tick()
            if ctx.get(svc.out_valid) and ctx.get(svc.out_ready):
                out.append(ctx.get(svc.out_byte))

    sim = Simulator(svc)
    sim.add_clock(10e-9)
    sim.add_testbench(drive)
    sim.add_testbench(capture)
    sim.run()
    return out


def test_arp_reply_is_unicast_and_correct():
    out = _run(EthServices(), _arp_request())
    assert out[:8] == [0x55] * 7 + [0xD5]
    assert out[8:14] == THEIR_MAC                     # unicast back to sender
    assert out[14:20] == list(OUR_MAC)
    assert out[20:22] == [0x08, 0x06]
    assert out[8 + 20:8 + 22] == [0x00, 0x02]         # ARP reply
    assert out[8 + 22:8 + 28] == list(OUR_MAC)        # SHA
    assert out[8 + 28:8 + 32] == list(OUR_IP)         # SPA
    assert out[8 + 32:8 + 38] == THEIR_MAC            # THA
    assert out[8 + 38:8 + 42] == THEIR_IP             # TPA
    assert len(out) == 8 + 42 + 4                     # preamble+frame+FCS


def _icmp_echo(payload: bytes) -> list[int]:
    ip_len = 20 + 8 + len(payload)
    hdr = ([0x45, 0, ip_len >> 8, ip_len & 0xFF, 0, 0, 0x40, 0, 64, 1,
            0, 0] + list(THEIR_IP) + list(OUR_IP))
    icmp = [8, 0, 0xAB, 0xCD, 0x12, 0x34, 0, 1]
    return [0xFF] * 6 + THEIR_MAC + [0x08, 0x00] + hdr + icmp + list(payload)


def test_icmp_echo_reply():
    payload = bytes(range(1, 9))
    out = _run(EthServices(), _icmp_echo(payload))
    assert out[:8] == [0x55] * 7 + [0xD5]
    assert out[8:14] == THEIR_MAC
    assert out[20:22] == [0x08, 0x00]                 # IPv4
    ip = 8 + 14                                     # IPv4 header base
    assert out[ip] == 0x45
    assert out[ip + 12:ip + 16] == list(OUR_IP)       # src IP
    assert out[ip + 16:ip + 20] == list(THEIR_IP)     # dst IP
    assert out[ip + 20] == 0 and out[ip + 21] == 0    # echo reply type/code
    assert out[ip + 24:ip + 26] == [0x12, 0x34]       # id echo
    assert out[ip + 26:ip + 28] == [0x00, 0x01]       # seq echo
    assert bytes(out[ip + 28:ip + 28 + 8]) == payload
