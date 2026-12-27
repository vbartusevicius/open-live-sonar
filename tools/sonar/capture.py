#!/usr/bin/env python3
"""UDP capture client for the MIMO head: receive RAW_CHUNK datagrams, resend
missing chunks, write a `.flscap` file.

Usage: python3 tools/sonar/capture.py --out bench/results/<set>/cap.flscap \
          [--head 10.51.2.10] [--port 5120] [--timeout 10] [--meta meta.json]
"""

from __future__ import annotations

import argparse
import json
import socket
import struct
import sys
import time
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "tools"))

from protocol.fls1 import Fls1Codec, MessageType  # noqa: E402
from sonar.flscap import chunk_words_to_samples, write_flscap  # noqa: E402

CODEC = Fls1Codec()


def send_resend(sock: socket.socket, head: str, port: int, chunk_idx: int, seq: int) -> None:
    payload = struct.pack("<H", chunk_idx & 0xFFFF)
    frame = CODEC.encode_frame(MessageType.RESEND_REQ, seq, 0, payload)
    sock.sendto(frame, (head, port))


def capture_window(sock: socket.socket, head: str, port: int, timeout_s: float,
                   meta_extra: dict, out_path: Path) -> dict:
    sock.settimeout(0.5)
    chunks: dict[int, tuple[object, bytes]] = {}
    meta_ref = None
    deadline = time.time() + timeout_s
    resends = 0
    while time.time() < deadline:
        try:
            data, _ = sock.recvfrom(2048)
        except socket.timeout:
            continue
        try:
            frame = CODEC.decode_frame(data)
        except Exception:
            continue
        if frame.header.msg_type != MessageType.RAW_CHUNK:
            continue
        meta, payload = CODEC.decode_payload(frame)
        chunks[meta.chunk_idx] = (meta, payload)
        meta_ref = meta
        # request missing predecessors once
        for idx in range(meta.chunk_idx):
            if idx not in chunks:
                send_resend(sock, head, port, idx, frame.header.sequence)
                resends += 1
    if meta_ref is None:
        raise SystemExit("no RAW_CHUNK frames received (check head/link/beacon)")
    total = meta_ref.chunk_count
    missing = [i for i in range(total) if i not in chunks]
    # resend round for stragglers
    for idx in missing:
        send_resend(sock, head, port, idx, 0)
        resends += 1
    end = time.time() + 2.0
    while missing and time.time() < end:
        try:
            data, _ = sock.recvfrom(2048)
        except socket.timeout:
            continue
        try:
            frame = CODEC.decode_frame(data)
        except Exception:
            continue
        if frame.header.msg_type == MessageType.RAW_CHUNK:
            m2, pl2 = CODEC.decode_payload(frame)
            chunks[m2.chunk_idx] = (m2, pl2)
            missing = [i for i in range(total) if i not in chunks]

    # chunk boundaries are word-aligned, not sample-aligned (dense packing)
    # — concatenate the whole window, then decode once
    data = b"".join(chunks[idx][1] for idx in range(total)) if all(
        idx in chunks for idx in range(total)) else None
    if data is None:
        raise SystemExit(f"missing chunk(s) after resend: {missing}")
    samples = chunk_words_to_samples(data)

    meta = {
        "format": "flscap",
        "board": "fls-mimo-head",
        "fs_hz": meta_ref.fs_hz,
        "n_samples": len(samples),
        "channels": 64,
        "ping_seq": meta_ref.ping_seq,
        "temp_raw": meta_ref.temp_raw,
        "hv_raw": meta_ref.hv_raw,
        "settings_id": meta_ref.settings_id,
        "gain_hi": meta_ref.gain_hi,
        "overflow": meta_ref.overflow,
        "chunk_stats": {"total": total, "resent": resends, "lost": len(missing)},
        **meta_extra,
    }
    write_flscap(out_path, meta, samples)
    return meta


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--head", default="10.51.2.10")
    ap.add_argument("--port", type=int, default=5120)
    ap.add_argument("--timeout", type=float, default=10.0)
    ap.add_argument("--meta", type=Path, default=None,
                    help="extra JSON merged into the capture metadata")
    args = ap.parse_args()
    extra = json.loads(args.meta.read_text()) if args.meta else {}
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    sock.bind(("0.0.0.0", args.port))
    meta = capture_window(sock, args.head, args.port, args.timeout, extra, args.out)
    print(json.dumps(meta, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
