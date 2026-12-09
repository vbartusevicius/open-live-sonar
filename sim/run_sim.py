#!/usr/bin/env python3
"""CLI entrypoint for the Gate G0 synthetic shallow-river sonar simulator & bidirectional FLS1 UDP streamer."""

from __future__ import annotations

import argparse
import math
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(Path(__file__).resolve().parent), str(ROOT)]

from fls_sim.domain import SimConfig, WaterEnv, wc_sphere_38mm  # noqa: E402
from fls_sim.dsp_bridge import CppDspBridge  # noqa: E402
from fls_sim.echo_synth import BistaticEchoSynthesizer  # noqa: E402
from fls_sim.river_scene import build_neris_river_targets  # noqa: E402
from fls_sim.streamer import Fls1SimStreamer, MemoryFrameSink, UdpFrameSink  # noqa: E402
from tools.protocol.fls1 import ControlPayload, Fls1Codec, Fls1Error, MessageType  # noqa: E402


def _targets_for_ping(scenario: str, ping: int, water: WaterEnv):
    if scenario == "gate-g0":
        return [wc_sphere_38mm(15.0, 12.0, 0.75)]
    return build_neris_river_targets(ping, water)


def _poll_control(sink: UdpFrameSink, codec: Fls1Codec) -> ControlPayload | None:
    """Non-blocking poll for incoming FLS1 CONTROL packets from app/ via UdpWsBridge."""
    latest: ControlPayload | None = None
    sock = sink._sock
    sock.setblocking(False)
    while True:
        try:
            raw, addr = sock.recvfrom(2048)
        except BlockingIOError:
            break
        try:
            frame = codec.decode_frame(raw)
            if frame.header.msg_type == MessageType.CONTROL:
                pl = codec.decode_payload(frame)
                if isinstance(pl, ControlPayload):
                    latest = pl
                    ack = codec.encode_frame(MessageType.ACK, frame.header.sequence, int(time.time() * 1e6), b"")
                    sock.sendto(ack, addr)
        except Fls1Error:
            continue
    return latest


def main() -> int:
    ap = argparse.ArgumentParser(description="Run Open Live Sonar synthetic river simulator (Gate G0)")
    ap.add_argument("--channels", type=int, choices=(32, 64, 96, 128), default=32)
    ap.add_argument("--mode", choices=("das", "fresnel"), default="fresnel")
    ap.add_argument("--scenario", choices=("gate-g0", "neris-fish"), default="gate-g0")
    ap.add_argument("--pings", type=int, default=1)
    ap.add_argument("--loop", action="store_true", help="Stream continuously until interrupted")
    ap.add_argument("--fps", type=float, default=0.0, help="Optional target ping rate (Hz)")
    ap.add_argument("--udp", default=None, help="Optional host:port to stream live FLS1 UDP datagrams")
    args = ap.parse_args()

    hd = args.scenario == "neris-fish"
    range_end_m = 20.0
    tx_vpp = 100
    rx_pga_code = 0
    burst_cycles = 16
    blanking_m = 0.6 if hd else 0.0
    cf_exponent = 0.0
    window_mode = 1
    waveform_chirp = True
    settings_id = 1

    def make_cfg() -> SimConfig:
        step = max(0.06, (range_end_m - 1.0) / 237.0) if hd else 0.5
        return SimConfig(
            channels=args.channels,
            # Wide 3-D vertical fan (~12 deg) in neris-fish so surface-to-bed fish stay visible on radar
            element_height_m=0.012 if hd else 0.050,
            range_start_m=1.0,
            range_end_m=range_end_m,
            range_step_m=round(step, 4),
            tx_vpp=tx_vpp,
            noise_std_q15=8.0 if hd else 12.0,
        )

    cfg = make_cfg()
    water = WaterEnv(temperature_c=4.0, salinity_psu=0.0, depth_m=1.5, head_depth_m=0.75)
    angles = (
        [round(-60.0 + i * 0.75, 2) for i in range(161)]
        if hd
        else [round(-55.0 + i * 2.5, 2) for i in range(45)]
    )

    synth = BistaticEchoSynthesizer(cfg)
    dsp = CppDspBridge(cfg)
    codec = Fls1Codec()
    sink = UdpFrameSink(*args.udp.split(":")[0:1], int(args.udp.split(":")[1])) if args.udp else MemoryFrameSink()
    streamer = Fls1SimStreamer(cfg, sink, codec)

    ping = 0
    try:
        while args.loop or ping < args.pings:
            t0 = time.monotonic()
            if isinstance(sink, UdpFrameSink):
                ctrl = _poll_control(sink, codec)
                if ctrl is not None:
                    settings_id = ctrl.settings_id
                    range_end_m = max(5.0, min(60.0, ctrl.range_m_x10 / 10.0))
                    tx_vpp = max(50, min(200, ctrl.tx_vpp))
                    waveform_chirp = ctrl.waveform_mode == 1
                    rx_pga_code = ctrl.rx_pga_code & 7
                    burst_cycles = max(4, min(64, ctrl.burst_cycles))
                    blanking_m = ctrl.blanking_dm / 10.0
                    cf_exponent = ctrl.cf_exponent_x10 / 10.0
                    window_mode = ctrl.window_mode & 3
                    cfg = make_cfg()
                    synth = BistaticEchoSynthesizer(cfg)
                    dsp = CppDspBridge(cfg)
                    streamer._cfg = cfg
                    print(
                        f"CONTROL applied: range={range_end_m:.1f}m vpp={tx_vpp}V pga={1 << rx_pga_code}x "
                        f"burst={burst_cycles} blank={blanking_m:.1f}m cf^{cf_exponent:.1f} win={window_mode}",
                        flush=True,
                    )

            if hd:
                # Stake head planted firmly in riverbed: steady level/heading with <=0.1 deg current tremor (MEC-3)
                water = WaterEnv(temperature_c=4.0, salinity_psu=0.0, depth_m=1.7, head_depth_m=0.80)
                imu = (
                    0.08 * math.sin(ping * 0.21),
                    0.06 * math.cos(ping * 0.17),
                    52.0,
                )
            else:
                imu = (0.18 * math.sin(ping * 0.22), 0.12 * math.cos(ping * 0.17), (52.0 + ping * 0.15) % 360.0)

            targets = _targets_for_ping(args.scenario, ping, water)
            pga_gain = float(1 << min(4, rx_pga_code))
            cube = synth.synthesize_ping(
                water,
                targets,
                ping_index=ping,
                rx_pga_gain=pga_gain,
                burst_cycles=burst_cycles,
                blanking_m=blanking_m,
                waveform_chirp=waveform_chirp,
                head_pitch_deg=imu[0] if hd else 0.0,
            )
            frame = dsp.beamform(
                cube, water, angles, mode=args.mode, window_mode=window_mode, cf_exponent=cf_exponent
            )
            r_pk, a_pk, mag_pk = frame.peak_range_bearing()
            # Extract individual fish, baitfish cluster, and lure centers with live depth & size
            fish_sizes = {
                "salmon_2": 85,
                "asp_2": 68,
                "shallow_asp_2": 62,
                "shallow_chub_a_2": 42,
                "shallow_chub_b_2": 38,
                "deep_barbel_a_2": 66,
                "deep_barbel_b_2": 58,
                "deep_salmon_2": 74,
                "lure": 30,
                "bait_0": 55,
                "bait_6": 55,
                "bait_12": 55,
            }
            target_depths = [
                (t_obj.range_m, t_obj.bearing_deg, t_obj.depth_m, fish_sizes[t_obj.name])
                for t_obj in targets
                if t_obj.name in fish_sizes
            ]
            # U54 HDC2080 internal housing telemetry (desiccant-dried ~33% RH, ~22 C carrier PCB temp)
            housing_env = (33.2 + 0.3 * math.sin(ping * 0.05), 21.8 + 0.2 * math.cos(ping * 0.03))
            n_pkts = streamer.emit_ping(
                frame,
                water,
                timestamp_us=int(time.time() * 1e6),
                settings_id=settings_id,
                imu_deg=imu,
                housing_env=housing_env,
                target_depths=target_depths,
            )
            print(
                f"ping={ping} ch={args.channels} mode={args.mode} c={frame.sound_speed_mps:.1f}m/s "
                f"peak=({r_pk:.2f}m, {a_pk:+.1f}deg, mag={mag_pk}) fls1_pkts={n_pkts}",
                flush=True,
            )
            ping += 1
            if args.fps > 0:
                dt = (1.0 / args.fps) - (time.monotonic() - t0)
                if dt > 0:
                    time.sleep(dt)
    except KeyboardInterrupt:
        pass
    finally:
        if isinstance(sink, UdpFrameSink):
            sink.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
