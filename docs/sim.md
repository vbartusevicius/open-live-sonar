# Acoustic River & Tank Simulator (`sim/`)

Status: active (Gate G0). `sim/` synthesizes bistatic complex Q15 channel echoes for the Stake head
(`32 / 64 / 96 / 128 ch`, `512 kHz`, `1.49 mm` pitch, `50 mm` tall row), processes them through the compiled **C++20
`dsp/`** beamformers (`das` and `fresnel`), and streams versioned **`FLS1`** UDP datagrams (`docs/protocol.md`).

> **Evidence boundary (ADR-0005):** `sim/` validates fixed-point DSP accuracy (`DAT-3`), `FLS1` protocol framing
> (`DAT-2`), and `app/` integration without water. It is **not** physical evidence — real SNR, crosstalk, and shallow
> river reach are retired only by bench/tank/river captures in `bench/results/`.

## 1. Architecture & Data Flow

```text
sim/fls_sim/
  domain.py      -> WaterEnv, AcousticTarget (WC sphere, fish, boulder), SimConfig
  acoustics.py   -> Marczak c(T, S), Francois-Garrison 4 °C α, 50 mm vertical sinc, ShallowRiverMultipathModel
  echo_synth.py  -> BistaticEchoSynthesizer -> SyntheticEchoCube (Q15 per-channel range matrix)
  dsp_bridge.py  -> CppDspBridge -> build/dsp/fls_dsp_sim (C++20 BistaticDas / BistaticFresnelFft)
  streamer.py    -> Fls1SimStreamer -> FLS1 BEAM_FRAME + STATUS datagrams (UDP or MemoryFrameSink)
sim/run_sim.py   -> CLI runner for Gate G0 / Neris scenarios & live UDP streaming
sim/tests/       -> test_gate_g0.py (5 automated Gate G0 checks)
```

- **Single DSP implementation (`DAT-3`):** `sim/` never re-implements beamforming in Python; `CppDspBridge` invokes the
  compiled C++20 binary `build/dsp/fls_dsp_sim` directly.
- **Physics defaults (`AGENTS.md`):**
  - Speed of sound always comes from measured water temperature + salinity (`MarczakSoundSpeedModel`, `1421.6 m/s` at
    `4 °C` fresh water), never a hardcoded constant.
  - Absorption defaults to worst-case `4 °C` fresh water (`~0.104 dB/m` at `512 kHz`).
  - Vertical beam pattern models the `50 mm` (`~2.8°`) row + `1.5 m` shallow-river surface (`R = -0.95`) and stony
    riverbed (`R = +0.45`) 1st-order multipath rays (**est.**).
  - Target strengths (`38.1 mm` WC sphere `-41.5 dB`, fish swim-bladder regression `20 log10(L_cm) - 72 dB`, **est.**)
    follow `docs/acoustics.md` §5.

## 2. Commands (Docker `fpga` image)

Build the C++20 `dsp/` binaries once (if `build/dsp/fls_dsp_sim` does not exist yet):

```bash
docker compose run --rm -T --entrypoint bash fpga -c \
  "cmake -S dsp -B build/dsp -DCMAKE_BUILD_TYPE=Release && cmake --build build/dsp -j"
```

Run scenarios and stream `FLS1` UDP packets:

```bash
# Gate G0 scenario: 38.1 mm WC sphere @ 15 m, +12° in 1.5 m deep, 4 °C fresh water
docker compose run --rm -T fpga sim/run_sim.py --channels 32  --mode fresnel --scenario gate-g0
docker compose run --rm -T fpga sim/run_sim.py --channels 128 --mode das     --scenario gate-g0

# Neris river scenario: WC sphere + moving 75 cm salmon (0.45 m/s) + static boulder
docker compose run --rm -T fpga sim/run_sim.py --channels 128 --mode fresnel --scenario neris-fish --pings 10

# Stream live FLS1 UDP datagrams (BEAM_FRAME + STATUS) to a local listener or app/
docker compose run --rm -T fpga sim/run_sim.py \
  --channels 128 --mode fresnel --scenario neris-fish --pings 100 --udp host.docker.internal:5120

# Run all 5 Gate G0 automated verification tests
docker compose run --rm -T fpga -m pytest -c sim/pytest.ini sim/tests -v
```

## 3. Custom Python Usage

```python
from fls_sim.domain import SimConfig, WaterEnv, fish_target, wc_sphere_38mm
from fls_sim.dsp_bridge import CppDspBridge
from fls_sim.echo_synth import BistaticEchoSynthesizer

water = WaterEnv(temperature_c=4.0, salinity_psu=0.0, depth_m=1.5, head_depth_m=0.75)
cfg = SimConfig(channels=128, range_start_m=1.0, range_end_m=25.0, range_step_m=0.25)
targets = [wc_sphere_38mm(15.0, 12.0), fish_target("asp", 18.0, -22.0, 0.6, length_cm=60.0, vel_mps=0.6)]

cube = BistaticEchoSynthesizer(cfg).synthesize_ping(water, targets, ping_index=0)
frame = CppDspBridge(cfg).beamform(cube, water, angles_deg=[-45.0 + i for i in range(91)], mode="fresnel")
print("Peak (range_m, bearing_deg, mag):", frame.peak_range_bearing())
```

## 4. What `sim/tests/test_gate_g0.py` Verifies in CI

1. **Gate G0 sphere detection:** `38.1 mm` WC sphere at `15.0 m, +12.0°` in `1.5 m`, `4 °C` water appears at predicted
   range/bearing with `> 20 dB` SNR for both `32ch` and `128ch` (`das` and `fresnel`).
2. **Fresnel-FFT vs. DAS parity:** Bistatic Fresnel-FFT matches exact bistatic DAS within `≤ 1.0 dB` and `≤ 0.2`
   beamwidths beyond `1 m` across `32ch` and `128ch`.
3. **Shallow-river multipath suppression:** The `50 mm` (`~2.8°`) row suppresses `1.5 m` surface/bottom bounce by
   `≥ 15 dB` compared to an `8 mm` (`~20°`) vertical element.
4. **Slow-time MTI Doppler separation:** Consecutive-ping subtraction cancels a stationary boulder (`0`) while
   retaining a moving salmon (`0.45 m/s`).
5. **End-to-end `FLS1` round-trip:** `Fls1SimStreamer` output decodes cleanly with `0` lost/malformed frames through
   `tools/protocol/fls1.py` (`StreamTracker`).
