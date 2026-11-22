# 0010. Thin puck: coherent I/Q baseband over Wi-Fi, processing on the phone

- Status: Proposed for the Float only (secondary product, ADR-0013); the stake head uses 0015
- Date: 2026-11-15
- Gate: G2
- Supersedes: 0002

## Context

The Float is castable and battery-powered (0009), so it has no cable, has a ~1 W budget, and has to fit a
€1,000 total budget. Direct RF sampling of 16 channels at ≥ 2 MSPS needs an expensive multichannel ADC and an
FPGA with real DSP. A modern phone has far more compute than any part we can put in the puck.

## Decision

- **Per-channel analog quadrature down-conversion** (LNA → band-pass → switching "Tayloe" I/Q mixer driven by one
  coherent 4·f₀ LO from the FPGA) → baseband I and Q.
- **Simultaneous-sampling 24-bit delta-sigma ADCs at 32 kSPS** (TI ADS131M08: 8 ch, 6 mW, ~$12, TQFP-32; 4 parts
  for 16 elements, 8 for 32), all clocked and synchronised from the FPGA. Complex bandwidth ≈ 17 kHz → ≈ 4.4 cm
  range resolution (est.), which is plenty for fish and lures. The 24-bit range carries most of the TVG digitally.
- **A separate wide-fan TX strip element** next to the receive array, driven by one H-bridge/pulser from a small
  boost converter. Receive elements are never driven, so there are no per-channel T/R switches and HV is kept away
  from the LNAs. The deep 200 kHz disc has its own TX/RX path into a spare ADC channel pair.
- **The puck streams raw I/Q frames over Wi-Fi** (its own 2.4 GHz access point; 2.4 GHz is chosen for range over water):
  4.4–6.6 Mbit/s for 16 ch (8.9–13.3 Mbit/s for 32 ch), with lossless packing/compression. **Beamforming, TVG,
  imaging, stabilisation, tracking and recording run on the phone** in the shared `dsp/` C++ core compiled to
  WebAssembly (SIMD). Recording raw I/Q means every session can be re-processed later.
- **Fallback when the link is weak:** the puck lowers the range bins/fps, or beamforms a reduced fan on the ESP32-S3
  and sends 8-bit beams. The protocol carries both frame types.
- **Power attachment:** the puck stays fully sealed. It charges and runs from external power through **wireless (Qi)
  power** in a clip-on cap or bracket, so there are no exposed contacts in water. Sealed magnetic pogo contacts are
  the alternative if Qi heating or efficiency fails the bench test.

## Consequences

- Narrowband processing: the pulse bandwidth is limited to about 17 kHz (no wideband CHIRP). Range resolution is
  cm-class, not mm-class.
- Channel phase matching depends on the mixer and filter tolerances, so a per-unit calibration table is required
  (sphere or plate target in a tank). The ADS131M08 has programmable per-channel phase delay (244 ns steps).
- Wi-Fi range from a floating puck is the main link risk (Deeper and Garmin claim 60–120 m). The antenna must ride
  high in the puck. It is measured at G2 (R-RF-1).
