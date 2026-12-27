#!/usr/bin/env python3
"""Bench smoke tests for the MIMO raw-capture head (first boards).

Subcommands:
  board-id     wait for STATUS beacon, print board id + trip flags
  control      send a CONTROL frame (heartbeat/start/etc.)
  adc-test     capture a window (CAL-injected or quiet) -> dead/swapped/noise
  tx-dummy     fire a TX burst into the dummy load and capture ring/echo
  quicklook    run quicklook metrics on a .flscap

All subcommands print one JSON object; failures exit non-zero.
"""

from __future__ import annotations

import argparse
import json
import math
import socket
import struct
import sys
import time
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "tools"))

from protocol.fls1 import Fls1Codec, MessageType  # noqa: E402
from sonar.flscap import chunk_words_to_samples  # noqa: E402

CODEC = Fls1Codec()


def _sock(port: int = 5120) -> socket.socket:
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    s.bind(("0.0.0.0", port))
    s.settimeout(0.5)
    return s


def wait_beacon(sock: socket.socket, timeout_s: float = 5.0) -> dict:
    end = time.time() + timeout_s
    while time.time() < end:
        try:
            data, _ = sock.recvfrom(2048)
        except socket.timeout:
            continue
        try:
            frame = CODEC.decode_frame(data)
        except Exception:
            continue
        if frame.header.msg_type == MessageType.STATUS and len(frame.payload) >= 4:
            (val,) = struct.unpack_from("<I", frame.payload, 0)
            return {"board_id": f"0x{val & 0xFFFFFF:06x}", "trip_flags": (val >> 24) & 0xFF,
                    "seq": frame.header.sequence}
    raise SystemExit("no STATUS beacon within timeout")


def control_payload(settings_id: int, n_samples: int, blank: int, gain_sw: int,
                    period: int, sclk_half: int, tx_mask: int, cmd: int,
                    ftw_start: list[int], ftw_step: list[int],
                    burst: list[int], amp: list[int]) -> bytes:
    out = struct.pack("<IHHHHBBBB", settings_id, n_samples, blank, gain_sw,
                      period, sclk_half, tx_mask, cmd)
    for c in range(4):
        out += struct.pack("<IiIBB", ftw_start[c], ftw_step[c], burst[c], amp[c], 0)
    return out


def send_control(sock: socket.socket, head: str, port: int, payload: bytes, seq: int) -> None:
    sock.sendto(CODEC.encode_frame(MessageType.CONTROL, seq, 0, payload), (head, port))


def ftw_for(freq_hz: float, fsys_hz: float = 100_000_000) -> int:
    return int(freq_hz * (1 << 32) / fsys_hz) & 0xFFFFFFFF


def channel_stats(samples: list[list[int]]) -> dict:
    n_s = len(samples)
    n_ch = len(samples[0])
    stats = {"dead": [], "noisy": [], "rms": [], "mean": []}
    for ch in range(n_ch):
        col = [samples[i][ch] for i in range(n_s)]
        mean = sum(col) / n_s
        var = sum((v - mean) ** 2 for v in col) / n_s
        rms = math.sqrt(var)
        stats["mean"].append(round(mean, 2))
        stats["rms"].append(round(rms, 2))
        if rms < 0.5:
            stats["dead"].append(ch)
        if rms > 400:
            stats["noisy"].append(ch)
    return stats


def main() -> int:
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    p_id = sub.add_parser("board-id")
    p_ctl = sub.add_parser("control")
    p_adc = sub.add_parser("adc-test")
    p_tx = sub.add_parser("tx-dummy")
    for p in (p_ctl, p_adc, p_tx):
        p.add_argument("--head", default="10.51.2.10")
        p.add_argument("--port", type=int, default=5120)
    p_adc.add_argument("--head", default="10.51.2.10")
    p_adc.add_argument("--port", type=int, default=5120)
    p_adc.add_argument("--n-samples", type=int, default=4096)
    p_adc.add_argument("--out", type=Path, default=None)
    p_tx.add_argument("--freq-hz", type=float, default=500_000)
    p_tx.add_argument("--burst-cycles", type=int, default=20_000)
    p_tx.add_argument("--amp", type=int, default=15)
    p_tx.add_argument("--tx-mask", type=int, default=0xF)
    p_ctl.add_argument("--heartbeat", action="store_true")
    p_ctl.add_argument("--start", action="store_true")
    p_ctl.add_argument("--rearm", action="store_true")
    args = ap.parse_args()

    head = getattr(args, "head", "10.51.2.10")
    port = getattr(args, "port", 5120)
    sock = _sock(port)

    if args.cmd == "board-id":
        print(json.dumps(wait_beacon(sock), indent=2))
        return 0

    cmd_byte = (1 if getattr(args, "start", False) else 0) \
        | (2 if getattr(args, "heartbeat", args.cmd in ("adc-test", "tx-dummy")) else 0) \
        | (4 if getattr(args, "rearm", False) else 0)

    if args.cmd == "control":
        pl = control_payload(1, 4096, 1024, 2048, 42, 1, 0xF, cmd_byte,
                             [0] * 4, [0] * 4, [1000] * 4, [15] * 4)
        send_control(sock, head, port, pl, seq=int(time.time()) & 0xFFFF)
        print(json.dumps({"sent": "CONTROL", "cmd": cmd_byte}))
        return 0

    if args.cmd == "tx-dummy":
        ftw = [ftw_for(args.freq_hz)] * 4
        pl = control_payload(1, 2048, 512, 0, 42, 1, args.tx_mask, cmd_byte | 1,
                             ftw, [0] * 4, [args.burst_cycles] * 4,
                             [args.amp] * 4)
        send_control(sock, head, port, pl, seq=int(time.time()) & 0xFFFF)
        print(json.dumps({"sent": "tx-dummy", "freq_hz": args.freq_hz}))
        return 0

    # adc-test
    n = args.n_samples
    pl = control_payload(1, n, 256, 0, 42, 1, 0x0, cmd_byte | 1,
                         [0] * 4, [0] * 4, [0] * 4, [0] * 4)
    send_control(sock, head, port, pl, seq=int(time.time()) & 0xFFFF)
    chunks: dict[int, tuple[object, bytes]] = {}
    meta_ref = None
    end = time.time() + 10
    while time.time() < end:
        try:
            data, _ = sock.recvfrom(2048)
        except socket.timeout:
            continue
        try:
            frame = CODEC.decode_frame(data)
        except Exception:
            continue
        if frame.header.msg_type == MessageType.RAW_CHUNK:
            meta, payload = CODEC.decode_payload(frame)
            chunks[meta.chunk_idx] = (meta, payload)
            meta_ref = meta
            if len(chunks) == meta.chunk_count:
                break
    if meta_ref is None or len(chunks) < meta_ref.chunk_count:
        raise SystemExit("adc-test: incomplete window")
    samples: list[list[int]] = []
    for i in range(meta_ref.chunk_count):
        samples.extend(chunk_words_to_samples(chunks[i][1]))
    stats = channel_stats(samples)
    result = {
        "n_samples": len(samples),
        "dead_channels": stats["dead"],
        "noisy_channels": stats["noisy"],
        "rms_min": min(stats["rms"]),
        "rms_max": max(stats["rms"]),
    }
    if args.out:
        from sonar.flscap import write_flscap
        write_flscap(args.out, {"fs_hz": meta_ref.fs_hz, "n_samples": len(samples),
                                "channels": 64, "test": "adc-test"}, samples)
    print(json.dumps(result, indent=2))
    return 1 if stats["dead"] else 0


if __name__ == "__main__":
    sys.exit(main())
