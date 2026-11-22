# 0012. Position from the phone; no GNSS in the puck for now

- Status: Accepted
- Date: 2026-11-15
- Amends: 0009 (its "GPS-tagged swath mapping" applies only where the phone is next to the puck)

## Context

Owner decision 2026-11-15: take GPS from the phone/tablet, no internal GNSS for now. It saves ~30 mW, a patch
antenna (~10 g, lid area) and cost.

## Decision

- Location, time and heading come from the phone. They are recorded with every frame (DAT-1).
- The puck PCB keeps a **not-fitted footprint** for a GNSS module + antenna, so adding it later is a population
  change, not a redesign.

## Consequences

- Boat, kayak and ice: the phone is within a few metres of the puck, so maps and pins are usable (≈ GPS accuracy +
  boat length).
- **Shore casting: the recorded position is the angler's, not the puck's** (20–60 m off). Live imaging is
  unaffected, but shore-side bottom mapping and "pin this fish" become P2 (needs the GNSS option or a
  bearing + distance estimate).
