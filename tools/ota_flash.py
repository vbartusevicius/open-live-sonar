#!/usr/bin/env python3
"""Host-side Colorlight i9 over-FTP Ethernet OTA flasher (FLS1 UDP -> W25Q64 primary slot 0x200000)."""

from __future__ import annotations

import argparse
import socket
import sys
import time
import zlib
from abc import ABC, abstractmethod
from dataclasses import dataclass
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from tools.protocol.fls1 import (  # noqa: E402
    GOLDEN_PROTECT_END_ADDR,
    Fls1Codec,
    Fls1Error,
    MessageType,
    OtaCommandPayload,
    OtaOpcode,
)

W25Q64_PAGE_SIZE = 256
W25Q64_BLOCK_SIZE = 65_536
W25Q64_SIZE_BYTES = 8 * 1024 * 1024


class IUdpTransport(ABC):
    """Transport abstraction enabling deterministic offline testing of FlsOtaFlasher."""

    @abstractmethod
    def exchange(self, packet: bytes, timeout_s: float) -> bytes | None:
        ...


class SocketUdpTransport(IUdpTransport):
    def __init__(self, host: str, port: int = 5120) -> None:
        self._addr = (host, port)
        self._sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)

    def exchange(self, packet: bytes, timeout_s: float) -> bytes | None:
        self._sock.settimeout(timeout_s)
        self._sock.sendto(packet, self._addr)
        try:
            data, _ = self._sock.recvfrom(2048)
            return data
        except socket.timeout:
            return None

    def close(self) -> None:
        self._sock.close()


@dataclass(frozen=True)
class OtaFlashConfig:
    base_addr: int = GOLDEN_PROTECT_END_ADDR
    max_retries: int = 5
    timeout_s: float = 0.5
    reboot_after: bool = True

    def __post_init__(self) -> None:
        if self.base_addr < GOLDEN_PROTECT_END_ADDR:
            raise ValueError(f"base_addr 0x{self.base_addr:06x} violates Golden slot guard (>= 0x200000)")
        if self.base_addr % W25Q64_BLOCK_SIZE != 0:
            raise ValueError("base_addr must be 64 KB block-aligned")


@dataclass(frozen=True)
class OtaFlashResult:
    bytes_written: int
    blocks_erased: int
    pages_written: int
    retries: int
    crc32: int
    rebooted: bool


class FlsOtaFlasher:
    """Transfers an ECP5 .bit file over FLS1/UDP into Colorlight i9 W25Q64 primary slot."""

    def __init__(
        self,
        transport: IUdpTransport,
        codec: Fls1Codec | None = None,
        config: OtaFlashConfig | None = None,
    ) -> None:
        self._transport = transport
        self._codec = codec or Fls1Codec()
        self._cfg = config or OtaFlashConfig()
        self._seq = 1
        self._retries = 0

    def flash_bytes(self, image: bytes) -> OtaFlashResult:
        if not image:
            raise ValueError("bitstream image is empty")
        if self._cfg.base_addr + len(image) > W25Q64_SIZE_BYTES:
            raise ValueError("bitstream exceeds W25Q64 8 MB flash capacity")

        crc32 = zlib.crc32(image) & 0xFFFFFFFF
        self._send_cmd(OtaCommandPayload(OtaOpcode.BEGIN, self._cfg.base_addr, len(image), crc32))

        blocks = (len(image) + W25Q64_BLOCK_SIZE - 1) // W25Q64_BLOCK_SIZE
        for blk in range(blocks):
            blk_addr = self._cfg.base_addr + blk * W25Q64_BLOCK_SIZE
            self._send_cmd(OtaCommandPayload(OtaOpcode.ERASE_BLOCK, blk_addr, W25Q64_BLOCK_SIZE))

        pages = (len(image) + W25Q64_PAGE_SIZE - 1) // W25Q64_PAGE_SIZE
        for page in range(pages):
            off = page * W25Q64_PAGE_SIZE
            chunk = image[off : off + W25Q64_PAGE_SIZE]
            self._send_cmd(OtaCommandPayload(OtaOpcode.WRITE_PAGE, self._cfg.base_addr + off, len(chunk), 0, chunk))

        self._send_cmd(OtaCommandPayload(OtaOpcode.VERIFY, self._cfg.base_addr, len(image), crc32))

        if self._cfg.reboot_after:
            self._send_cmd(OtaCommandPayload(OtaOpcode.REBOOT, self._cfg.base_addr, 0, crc32))

        return OtaFlashResult(len(image), blocks, pages, self._retries, crc32, self._cfg.reboot_after)

    def _send_cmd(self, cmd: OtaCommandPayload) -> None:
        seq = self._seq
        self._seq += 1
        pkt = self._codec.encode_message(MessageType.OTA_CMD, seq, int(time.monotonic() * 1e6), cmd)
        for attempt in range(self._cfg.max_retries):
            raw = self._transport.exchange(pkt, self._cfg.timeout_s)
            if raw is not None:
                try:
                    resp = self._codec.decode_frame(raw)
                except Fls1Error:
                    resp = None
                if resp is not None and resp.header.sequence == seq:
                    if resp.header.msg_type == MessageType.ACK:
                        return
                    if resp.header.msg_type == MessageType.ERROR:
                        raise RuntimeError(f"Head rejected {cmd.opcode.name} at 0x{cmd.address:06x}: {resp.payload!r}")
            if attempt + 1 < self._cfg.max_retries:
                self._retries += 1
        raise TimeoutError(f"No ACK for {cmd.opcode.name} seq={seq} after {self._cfg.max_retries} attempts")


def main() -> int:
    ap = argparse.ArgumentParser(description="Flash Colorlight i9 ECP5 bitstream over Cat6 FTP UDP (FLS1 OTA)")
    ap.add_argument("bitstream", type=Path, help="Path to compressed .bit file")
    ap.add_argument("--host", default="10.51.2.10", help="Stake head IP (via Pocket Pod Wi-Fi 6 bridge)")
    ap.add_argument("--port", type=int, default=5120)
    ap.add_argument("--no-reboot", action="store_true")
    args = ap.parse_args()

    transport = SocketUdpTransport(args.host, args.port)
    try:
        res = FlsOtaFlasher(transport, config=OtaFlashConfig(reboot_after=not args.no_reboot)).flash_bytes(
            args.bitstream.read_bytes()
        )
        print(
            f"OTA OK: {res.bytes_written} B ({res.blocks_erased} blocks, {res.pages_written} pages, "
            f"retries={res.retries}, crc32=0x{res.crc32:08x}, rebooted={res.rebooted})"
        )
    finally:
        transport.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
