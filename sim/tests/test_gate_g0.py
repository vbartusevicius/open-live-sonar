"""Gate G0 end-to-end verification tests (sim -> C++20 dsp -> FLS1 protocol)."""

from __future__ import annotations

import math
import statistics
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "sim"), str(ROOT)]

from fls_sim.acoustics import ShallowRiverMultipathModel, sound_speed_mps, vertical_beam_gain
from fls_sim.domain import SimConfig, WaterEnv, boulder_target, fish_target, wc_sphere_38mm
from fls_sim.dsp_bridge import CppDspBridge
from fls_sim.echo_synth import BistaticEchoSynthesizer
from fls_sim.river_scene import build_neris_river_targets
from fls_sim.streamer import Fls1SimStreamer, MemoryFrameSink
from tools.protocol.fls1 import BeamFramePayload, Fls1Codec, MessageType, StatusPayload, StreamTracker


def test_gate_g0_wc_sphere_15m_in_1p5m_4c_fresh_water():
    """Gate G0: simulated 38.1 mm WC sphere at 15 m in 1.5 m, 4 C water appears at predicted range & bearing."""
    water = WaterEnv(temperature_c=4.0, salinity_psu=0.0, depth_m=1.5, head_depth_m=0.75)
    sphere = wc_sphere_38mm(range_m=15.0, bearing_deg=12.0, depth_m=0.75)
    angles = [round(-40.0 + i * 0.5, 2) for i in range(161)]  # 0.5 deg grid

    for channels in (32, 128):
        cfg = SimConfig(channels=channels, range_start_m=13.5, range_end_m=16.5, range_step_m=0.25)
        cube = BistaticEchoSynthesizer(cfg, include_multipath=True).synthesize_ping(water, [sphere])
        dsp = CppDspBridge(cfg)

        for mode in ("das", "fresnel"):
            frame = dsp.beamform(cube, water, angles, mode=mode)
            r_pk, a_pk, mag_pk = frame.peak_range_bearing()
            assert abs(r_pk - 15.0) <= 0.25, f"{channels}ch {mode}: range {r_pk} != 15.0"
            tol_deg = 0.5 if channels == 128 else 1.5
            assert abs(a_pk - 12.0) <= tol_deg, f"{channels}ch {mode}: bearing {a_pk} != 12.0"

            all_mags = [v for row in frame.grid for v in row]
            med = max(statistics.median(all_mags), 1.0)
            snr_db = 20.0 * math.log10(mag_pk / med)
            assert snr_db >= 20.0, f"{channels}ch {mode}: SNR {snr_db:.1f} dB < 20 dB"


def test_gate_g0_fresnel_fft_matches_das_within_1db_and_0p2_bw_beyond_1m():
    """Gate G0: bistatic Fresnel-FFT matches exact DAS within 1 dB and 0.2 beamwidths beyond 1 m."""
    water = WaterEnv(temperature_c=4.0, salinity_psu=0.0, depth_m=1.5, head_depth_m=0.75)
    c = sound_speed_mps(water)

    for channels in (32, 128):
        bw_deg = math.degrees(0.886 * (c / 512_000.0) / (channels * 0.00149))
        for range_m, bearing_deg in ((2.0, 0.0), (15.0, 15.0), (15.0, -35.0)):
            cfg = SimConfig(
                channels=channels,
                range_start_m=range_m,
                range_end_m=range_m + 0.5,
                range_step_m=0.5,
                noise_std_q15=0.0,
            )
            tgt = wc_sphere_38mm(range_m=range_m, bearing_deg=bearing_deg, depth_m=0.75)
            cube = BistaticEchoSynthesizer(cfg, include_multipath=False).synthesize_ping(water, [tgt])
            angles = [round(bearing_deg + (i - 10) * 0.25, 3) for i in range(21)]
            dsp = CppDspBridge(cfg)

            f_das = dsp.beamform(cube, water, angles, mode="das")
            f_fft = dsp.beamform(cube, water, angles, mode="fresnel")

            _, a_das, m_das = f_das.peak_range_bearing()
            _, a_fft, m_fft = f_fft.peak_range_bearing()
            db_diff = abs(20.0 * math.log10(max(m_fft, 1) / max(m_das, 1)))
            assert db_diff <= 1.0, f"{channels}ch ({range_m}m,{bearing_deg}deg): {db_diff:.2f} dB > 1.0 dB"
            assert abs(a_fft - a_das) <= max(0.2 * bw_deg, 0.25), (
                f"{channels}ch ({range_m}m,{bearing_deg}deg): |{a_fft}-{a_das}| > 0.2 BW ({bw_deg:.2f} deg)"
            )


def test_thin_50mm_row_suppresses_shallow_river_multipath_vs_20deg_beam():
    """Verify 50 mm (~2.8 deg) row rejects 1.5 m river surface/bottom bounce far better than an 8 mm (~20 deg) beam."""
    water = WaterEnv(temperature_c=4.0, depth_m=1.5, head_depth_m=0.75)
    lam = sound_speed_mps(water) / 512_000.0
    rays = ShallowRiverMultipathModel().rays(wc_sphere_38mm(range_m=10.0, bearing_deg=0.0, depth_m=0.75), water)
    surf_ray = next(r for r in rays if r.label == "surface")

    g_thin_2way = vertical_beam_gain(0.050, lam, surf_ray.elevation_rad) ** 2
    g_wide_2way = vertical_beam_gain(0.008, lam, surf_ray.elevation_rad) ** 2
    suppression_db = 20.0 * math.log10(g_wide_2way / max(g_thin_2way, 1e-9))
    assert suppression_db >= 15.0, f"Expected >= 15 dB multipath suppression, got {suppression_db:.1f} dB"


def test_moving_fish_vs_static_boulder_slow_time_doppler():
    """Verify consecutive-ping MTI subtraction cancels a static boulder while retaining a moving salmon."""
    water = WaterEnv(temperature_c=4.0, depth_m=1.5, head_depth_m=0.75)
    cfg = SimConfig(channels=32, range_start_m=8.0, range_end_m=12.0, range_step_m=0.5, noise_std_q15=0.0)
    boulder = boulder_target("boulder", range_m=8.0, bearing_deg=20.0, depth_m=0.75)
    salmon = fish_target("salmon", range_m=11.5, bearing_deg=-15.0, depth_m=0.75, length_cm=75.0, vel_mps=0.45)

    synth = BistaticEchoSynthesizer(cfg, include_multipath=False)
    p0 = synth.synthesize_ping(water, [boulder, salmon], ping_index=0)
    p1 = synth.synthesize_ping(water, [boulder, salmon], ping_index=1)

    boulder_bin = p0.ranges_m.index(8.0)
    salmon_bin = p0.ranges_m.index(11.5)

    def mti_energy(bin_idx: int) -> int:
        return sum(
            (p1.iq_rows[bin_idx][ch][0] - p0.iq_rows[bin_idx][ch][0]) ** 2
            + (p1.iq_rows[bin_idx][ch][1] - p0.iq_rows[bin_idx][ch][1]) ** 2
            for ch in range(cfg.channels)
        )

    assert mti_energy(boulder_bin) == 0
    assert mti_energy(salmon_bin) > 10_000


def test_sim_to_dsp_to_fls1_protocol_stream_roundtrip():
    """Verify sim -> C++20 dsp -> FLS1 BEAM_FRAME + STATUS decodes losslessly through tools/protocol/fls1.py."""
    water = WaterEnv(temperature_c=4.0, depth_m=1.5, head_depth_m=0.75)
    cfg = SimConfig(channels=128, range_start_m=14.0, range_end_m=16.0, range_step_m=0.5)
    angles = [-12.0, 0.0, 12.0, 24.0]

    cube = BistaticEchoSynthesizer(cfg).synthesize_ping(water, [wc_sphere_38mm(15.0, 12.0, 0.75)])
    frame = CppDspBridge(cfg).beamform(cube, water, angles, mode="fresnel")

    sink = MemoryFrameSink()
    codec = Fls1Codec()
    n_sent = Fls1SimStreamer(cfg, sink, codec).emit_ping(frame, water, timestamp_us=42_000)
    assert n_sent == len(angles) + 1

    tracker = StreamTracker(codec)
    beams: dict[int, BeamFramePayload] = {}
    status_seen: StatusPayload | None = None
    for raw in sink.frames:
        decoded = tracker.ingest(raw)
        assert decoded is not None
        pl = codec.decode_payload(decoded)
        if decoded.header.msg_type == MessageType.BEAM_FRAME:
            assert isinstance(pl, BeamFramePayload)
            beams[pl.beam_index] = pl
        elif decoded.header.msg_type == MessageType.STATUS:
            assert isinstance(pl, StatusPayload)
            status_seen = pl

    assert tracker.health.received == n_sent and tracker.health.malformed == 0 and tracker.health.lost == 0
    assert status_seen is not None and status_seen.water_temp_c_x100 == 400 and status_seen.channel_count == 128
    # Beam index 2 (+12 deg) at range index 2 (15.0 m) must dominate all other beams
    assert beams[2].magnitudes[2] > max(beams[0].magnitudes[2], beams[1].magnitudes[2], beams[3].magnitudes[2]) * 5


def test_neris_scene_has_multi_depth_fish_and_pitch_selects_depth_stratum():
    """Verify emulator fish move vertically across shallow/mid/deep strata and pitch selects each layer."""
    water = WaterEnv(temperature_c=4.0, depth_m=1.8, head_depth_m=0.80)
    salmon_depths = [
        next(t.depth_m for t in build_neris_river_targets(ping_index=p, water=water) if t.name == "salmon_2")
        for p in range(0, 120, 4)
    ]
    assert min(salmon_depths) <= 0.45 and max(salmon_depths) >= 1.20, "Salmon must rise shallow and dive deep"
    all_depths = [
        t.depth_m
        for p in (0, 20, 40)
        for t in build_neris_river_targets(ping_index=p, water=water)
        if any(k in t.name for k in ("salmon", "asp", "chub", "barbel"))
    ]
    assert any(d <= 0.35 for d in all_depths) and any(d >= 1.45 for d in all_depths)

    cfg = SimConfig(channels=32, range_start_m=9.5, range_end_m=10.5, range_step_m=0.5, noise_std_q15=0.0)
    synth = BistaticEchoSynthesizer(cfg, include_multipath=False)
    shallow = fish_target("shallow_test", range_m=10.0, bearing_deg=0.0, depth_m=0.25, length_cm=60.0)
    deep = fish_target("deep_test", range_m=10.0, bearing_deg=0.0, depth_m=1.55, length_cm=60.0)

    def energy(cube):
        row = cube.iq_rows[1]  # 10.0 m bin
        return sum(i * i + q * q for i, q in row)

    e_shallow_up = energy(synth.synthesize_ping(water, [shallow], head_pitch_deg=2.8))
    e_shallow_down = energy(synth.synthesize_ping(water, [shallow], head_pitch_deg=-3.5))
    e_deep_down = energy(synth.synthesize_ping(water, [deep], head_pitch_deg=-4.5))
    e_deep_up = energy(synth.synthesize_ping(water, [deep], head_pitch_deg=2.8))

    assert e_shallow_up > e_shallow_down * 10
    assert e_deep_down > e_deep_up * 10
