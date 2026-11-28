#!/usr/bin/env python3
"""CLI entrypoint for the Gate G0 synthetic shallow-river sonar simulator & FLS1 UDP streamer."""

from __future__ import annotations

import argparse
import math
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from fls_sim.domain import SimConfig, WaterEnv, boulder_target, fish_target, wc_sphere_38mm  # noqa: E402
from fls_sim.dsp_bridge import CppDspBridge  # noqa: E402
from fls_sim.echo_synth import BistaticEchoSynthesizer  # noqa: E402
from fls_sim.streamer import Fls1SimStreamer, MemoryFrameSink, UdpFrameSink  # noqa: E402


def _targets_for_ping(scenario: str, ping: int):
    if scenario == "gate-g0":
        return [wc_sphere_38mm(15.0, 12.0, 0.75)]
    t = ping * 0.25
    salmon_r = 10.5 + 3.2 * math.sin(t * 0.35)
    salmon_az = -26.0 + 34.0 * math.sin(t * 0.28)
    asp_r = 14.0 - 2.2 * math.cos(t * 0.42)
    asp_az = 18.0 - 28.0 * math.cos(t * 0.22)
    return [
        wc_sphere_38mm(15.0, 12.0, 0.75),
        fish_target("salmon", salmon_r, salmon_az, 0.75, length_cm=75.0, vel_mps=0.45),
        fish_target("asp", asp_r, asp_az, 0.55, length_cm=58.0, vel_mps=0.60),
        boulder_target("boulder", 8.0, 28.0, 1.40),
        boulder_target("boulder2", 6.5, -34.0, 1.35),
    ]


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

    cfg = SimConfig(channels=args.channels, range_start_m=1.0, range_end_m=20.0, range_step_m=0.5)
    water = WaterEnv(temperature_c=4.0, salinity_psu=0.0, depth_m=1.5, head_depth_m=0.75)
    angles = (
        [round(-60.0 + i * 1.5, 2) for i in range(81)]
        if args.scenario == "neris-fish"
        else [round(-55.0 + i * 2.5, 2) for i in range(45)]
    )

    synth = BistaticEchoSynthesizer(cfg)
    dsp = CppDspBridge(cfg)
    sink = UdpFrameSink(*args.udp.split(":")[0:1], int(args.udp.split(":")[1])) if args.udp else MemoryFrameSink()
    streamer = Fls1SimStreamer(cfg, sink)

    ping = 0
    try:
        while args.loop or ping < args.pings:
            t0 = time.monotonic()
            targets = _targets_for_ping(args.scenario, ping)
            cube = synth.synthesize_ping(water, targets, ping_index=ping)
            frame = dsp.beamform(cube, water, angles, mode=args.mode)
            r_pk, a_pk, mag_pk = frame.peak_range_bearing()
            imu = (0.18 * math.sin(ping * 0.22), 0.12 * math.cos(ping * 0.17), (42.5 + ping * 0.15) % 360.0)
            n_pkts = streamer.emit_ping(frame, water, timestamp_us=int(time.time() * 1e6), imu_deg=imu)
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
