# Roadmap and phase gates

Principle (ADR-0005/0040): separate **gates before the first prototype order** from **gates that need the prototype**.
Electrical, assembly, supply, firmware-existence and owner-safety gates must pass before any board order. Acoustic,
waterproofing, endurance and performance gates still pass only on measured evidence committed under `bench/results/`
(raw capture/manifest + analysis script + summary).

## Phase 0: Desk, physics, DSP, PCB foundations (no production spend)

- Primary architecture: `4×64` corner-symmetric wideband simultaneous FDM-MIMO (ADR-0039/0040): `64×` PVDF-on-PCB RX,
  `4×` PZT-4 TX strips, zero-BGA `OPA2810` + `ADS7046` AFE cards, ECP5 in-head DDC.
- Phase-0 acoustic/link budgets and C++20/Python simulation evidence are listed in ADR-0039. They are design evidence,
  not bench proof.
- Legacy modular `32/64/128`-channel PZT Stake head CAD/PCB work remains the fallback path.
- The MIMO PCB implementation is under audit. This roadmap does not mark the boards ready.

**Gate G0 / pre-first-order:** generator-independent electrical audit, ERC/DRC/connectivity, assembly/CPL/BOM audit,
supply and price check, high-voltage and owner-safety review, flashable firmware/gateware existence, independent
pre-order review, and documentation checks pass with zero open blockers.

## Phase 1: one measurement-first `4×64` PCB set

Owner decision 2026-12-26 (ADR-0040): exactly **one** first `4×64` PCB set may be ordered before Gate-G1 bench data
because that board set is the instrument needed to make the measurements. This is not a production release.

Allowed: bare PCB/PCBA, required connectors/cables, bench adapters/instruments, safety parts, and minimal mechanical
support needed for safe bench/tank measurement.

Forbidden before measured G1 data: housing/CNC spend, a second board spin, more than one board set, production or
pilot-sale spend, and any claim that acoustic performance is proven.

## Phase 2: bench and shallow-water Gate G1

- Measure real `110 µm` PVDF-on-PCB element sensitivity, capacitance, nearest-neighbour crosstalk and `OPA2810` +
  `ADS7046` noise floor in water.
- Measure real PZT-4 strip TVR, usable bandwidth across each `95 kHz` CHIRP band, TX→RX recovery, high-voltage OVP,
  bleed time and out-of-water/over-temperature inhibit.
- Verify cross-band phase coherence on real targets and decide whether the reserved 5th `y = 0` Vernier TX footprint is
  populated.
- Bank/tank test in shallow water, then Neris water; compare measured reach/SNR with the committed model.

**Gate G1:** measured shallow-water reach within `1.5×` of model; measured SNR/crosstalk/phase spread meet the values
stated in ADR-0039 or an approved revision; hardware OVP, bleed and submersion TX inhibit pass on the physical board.

## Phase 3: `4×64` imaging prototype hardening

- Close FPGA/gateware timing at the full `64 × 2.4 MSPS` capture and `1000BASE-T` complex-baseband stream.
- Tank array calibration and first Neris river-pole sessions; evaluate 2-D/3-D imaging, MTI, velocity unwrapping and
  left/right discrimination against the simulation reference.

**Gate G2:** live sector at the target frame rate, beamwidth/sidelobes within approved limits, target detection at the
Gate-G1-derived range, and bit-exact replay (`DAT-3`).

## Phase 4: sealed MVP and fallback decision

Only after measured Gate-G1/G2 data: design or approve the hydrofoil/enclosure, cooling lid, sealing and pressure/thermal
test program. If PVDF sensitivity/crosstalk, wideband phase coherence, or zero-BGA assembly fails, re-evaluate the
legacy `32/64/128`-channel PZT Stake head as the fallback using its existing documentation.

**Gate G3:** full sealing, thermal, endurance, safety, compliance and commercial-feasibility review. No certification or
performance claim without lab/bench evidence.
