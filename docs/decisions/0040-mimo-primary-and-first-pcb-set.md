# 0040. `4×64` MIMO is the primary model; first PCB set allowed before bench data

- Status: Accepted (owner decision 2026-12-26)
- Amends: 0005, 0034, 0035, 0039
- Does **not** amend: housing/CNC gates, measured-data requirements, electrical ordering gates

## Context

ADR-0005 correctly prevented spending on custom boards before the acoustic physics was measured, but ADR-0039 changed
the risk shape: the first `4×64` MIMO board set is itself the measurement instrument needed for Gate G1. Waiting for
tank data before building the only board that can capture that data creates a circular blocker. The legacy
`32/64/128`-channel Stake head remains technically documented but is no longer the primary path.

## Decision

1. The **`4×64` corner-symmetric wideband simultaneous FDM-MIMO architecture of ADR-0039 is the primary product
   model**. The `32/64/128`-channel modular PZT Stake head becomes the fallback if PVDF sensitivity/crosstalk,
   wideband MIMO phase coherence, or the zero-BGA assembly path fails measured gates.
2. The owner authorizes **one first `4×64` PCB set before Gate-G1 bench data**. Its purpose is measurement and risk
   retirement, not proof of performance.
3. The first order remains conditional on the normal pre-order gates that do not require the missing prototype:
   generator-independent electrical audit, ERC/DRC and connectivity, assembly/CPL/BOM audit, supply and price check,
   high-voltage safety review, owner-safety review, and independent pre-order review. A board audit is in progress;
   this ADR does **not** mark the boards ready.
4. Bench-data gates still pass only on measured evidence committed in `bench/results/`. Nothing in this ADR converts
   simulation, SPICE, DRC, or review output into acoustic proof.
5. Remain forbidden before measured G1 data: housing/CNC spend, a second board spin, more than one board set, production
   or pilot-sale spend, and any claim that the sonar performance is proven.
6. The original Gate-G1 measurements remain mandatory before scale-up. The first board set may be ordered only because
   it is required to make those measurements.

## Consequences

- `docs/roadmap.md`, requirements, architecture, build-plan index material, `product/state.yaml`, and
  `product/economics.yaml` describe `4×64` as primary and the legacy head as fallback.
- Gate language distinguishes **pre-first-order gates** (electrical, assembly, supply, firmware existence, owner
  safety) from **post-prototype gates** (measured acoustic performance, waterproofing, endurance).
- Any conflict with older text that says "no custom PCB before phase 2" is resolved by this ADR for exactly one
  measurement-first `4×64` PCB set; broader spend remains forbidden.
