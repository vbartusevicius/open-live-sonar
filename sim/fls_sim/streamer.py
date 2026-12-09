"""FLS1 wire-protocol streamer emitting BEAM_FRAME & STATUS datagrams from simulated frames."""

from __future__ import annotations

import socket
import struct
import sys
from abc import ABC, abstractmethod
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from tools.protocol.fls1 import (  # noqa: E402
    BeamFramePayload,
    Fls1Codec,
    MessageType,
    StatusPayload,
)
from .domain import SimConfig, WaterEnv  # noqa: E402
from .dsp_bridge import BeamformedFrame  # noqa: E402


class IFrameSink(ABC):
    @abstractmethod
    def send(self, datagram: bytes) -> None:
        ...


class MemoryFrameSink(IFrameSink):
    def __init__(self) -> None:
        self.frames: list[bytes] = []

    def send(self, datagram: bytes) -> None:
        self.frames.append(datagram)


class UdpFrameSink(IFrameSink):
    def __init__(self, host: str, port: int = 5120) -> None:
        self._addr = (host, port)
        self._sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)

    def send(self, datagram: bytes) -> None:
        self._sock.sendto(datagram, self._addr)

    def close(self) -> None:
        self._sock.close()


class Fls1SimStreamer:
    """Serializes BeamformedFrame & WaterEnv into versioned FLS1 UDP datagrams (docs/protocol.md)."""

    def __init__(self, config: SimConfig, sink: IFrameSink, codec: Fls1Codec | None = None) -> None:
        self._cfg = config
        self._sink = sink
        self._codec = codec or Fls1Codec()
        self._seq = 1

    def emit_ping(
        self,
        frame: BeamformedFrame,
        water: WaterEnv,
        timestamp_us: int,
        settings_id: int = 1,
        calibration_id: int = 1,
        imu_deg: tuple[float, float, float] | None = None,
        housing_env: tuple[float, float] | None = None,
        target_depths: list[tuple[float, float, float, int]] | None = None,
    ) -> int:
        slots = self._cfg.channels // 32
        mask = (1 << slots) - 1
        sent = 0
        # Emit one BEAM_FRAME slice per beam across range bins (bounded cleanly inside 1400 B MTU)
        for b_idx in range(len(frame.angles_deg)):
            mags = tuple(min(65535, frame.grid[r][b_idx]) for r in range(len(frame.ranges_m)))
            payload = BeamFramePayload(
                settings_id=settings_id,
                calibration_id=calibration_id,
                active_slots_mask=mask,
                channel_count=self._cfg.channels,
                beam_index=b_idx,
                range_bin_start=0,
                magnitudes=mags,
            )
            self._sink.send(self._codec.encode_message(MessageType.BEAM_FRAME, self._seq, timestamp_us, payload))
            self._seq += 1
            sent += 1

        status = StatusPayload(
            active_slots_mask=mask,
            channel_count=self._cfg.channels,
            tx_vpp=self._cfg.tx_vpp,
            water_temp_c_x100=int(round(water.temperature_c * 100)),
            hv_pos_v_x10=self._cfg.tx_vpp * 5,
            hv_neg_v_x10=self._cfg.tx_vpp * 5,
            submersion_khz=85,
            trip_flags=0,
        )
        if imu_deg is not None or housing_env is not None or target_depths:
            # Additive v1.x trailing IMU (6 B) + HDC2080 env (4 B) + depth (4 B) + per-target depths
            pitch, roll, hdg = imu_deg if imu_deg is not None else (0.0, 0.0, 0.0)
            rh_pct, int_temp_c = housing_env if housing_env is not None else (33.0, 22.0)
            raw_pl = (
                self._codec._registry[MessageType.STATUS].encode(status)
                + struct.pack(
                    "<hhH", int(round(pitch * 100)), int(round(roll * 100)), int(round((hdg % 360.0) * 100))
                )
                + struct.pack("<Hh", int(round(rh_pct * 100)), int(round(int_temp_c * 100)))
                + struct.pack(
                    "<HH",
                    int(round(max(0.0, min(655.0, water.depth_m)) * 100)),
                    int(round(max(0.0, min(655.0, water.head_depth_m)) * 100)),
                )
            )
            if target_depths:
                capped = target_depths[:16]
                raw_pl += struct.pack("<B", len(capped))
                for r_m, brg_deg, d_m, sz_cm in capped:
                    raw_pl += struct.pack(
                        "<HhHB",
                        int(round(max(0.0, min(655.0, r_m)) * 100)),
                        int(round(max(-90.0, min(90.0, brg_deg)) * 100)),
                        int(round(max(0.0, min(655.0, d_m)) * 100)),
                        max(0, min(255, int(sz_cm))),
                    )
            self._sink.send(self._codec.encode_frame(MessageType.STATUS, self._seq, timestamp_us, raw_pl))
        else:
            self._sink.send(self._codec.encode_message(MessageType.STATUS, self._seq, timestamp_us, status))
        self._seq += 1
        return sent + 1
