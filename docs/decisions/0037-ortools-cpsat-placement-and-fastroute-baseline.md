# 0037. OR-Tools CP-SAT placement, FastRoute 0.1.14, planar loop pruning, and PCB/CAD build layout

- Status: Accepted (proven 0/0 DRC-clean on `rx-front-32`, `rx-adc-32`, `tx-board`, and `carrier` 2026-11-21; amends 0008)
- Date: 2026-11-21

## Context

1. **Placement & Routing:** On dense 4-layer mixed-signal boards (`rx-front-32` `581` parts, `rx-adc-32` `415` parts,
   `carrier` `170` parts), Google `OR-Tools CP-SAT` (`AddNoOverlap2D` across `F.Cu`, `B.Cu`, `tall_F/B`, and cross-face
   `F↔B`) + `FastRoute 0.1.14` (`FANOUT=false`) achieved **`0` unrouted / `0` DRC violations** across every board locally
   in Docker.
2. **Same-net serpentine self-crossings missed by KiCad DRC:** When `FastRoute 0.1.14 --tune` tuned 3-pin multi-drop nets
   (`HR_DQ*` on `carrier`, `A*` on `rx-adc-32`), it laid horizontal meanders across vertical branches of the **same net**
   on the same layer. Because all crossing segments shared one net name, KiCad DRC reported `0` violations even though
   the shorted waffle loops defeated delay matching.
3. **CAD ↔ KiCad coordinate orientation:** Mapping CAD (`+Y` up, `+X` right from rear lid) to KiCad (`+Y` down) without
   inverting `X` and `Y` rotated SVG views `180°` relative to `exploded-*.step`.

## Decision

1. **Two-Stage `OR-Tools CP-SAT` Placement + `FastRoute 0.1.14` (`FANOUT=false`):**
   - Stage 1 places ICs/connectors/magnetics/HV parts with `AddNoOverlap2D` on `F`, `B`, `tall_F`, `tall_B`, and `F↔B`;
     Stage 2 places passives (`0°/90°/180°/270°`) with pad-level net-length minimization.
   - Export Specctra `.dsn` with `In1.Cu` solid `GND` marked `power`, `HV` (`1.03 mm` DSN clearance → `≥ 1.00 mm` KiCad
     DRC), `Power` (`0.24 mm`), and **`Quiet` (`0.25 mm` `> 3W` wire-to-wire spacing on master/star clocks, `VCM_OUT`,
     `VREF_2V5`, `+5V_ANA`, `+3V3_CLK`, `SUB_PAD`)**. Keep `.tune` groups strictly on 2-pin pairs/stars.
2. **Planar Self-Crossing & Loop Eliminator (`fls_pcb/clean_tracks.py`) + Gate Check:**
   - Every `.ses` import splits intersecting/collinear or non-locally overlapping same-layer segments on signal nets and
     extracts a cycle-free, stub-free Steiner/spanning tree (matching partner length on differential pairs), gated by
     `test_zero_same_layer_trace_overlaps` across all 4 boards in `test_pcb_gate.py`.
3. **CAD-Aligned Carrier Coordinates & Organized `build/` Layout:**
   - `to_carrier(x, y) = (cx1 − x, cy1 − y)` keeps `+Y` (SODIMM) at the top and `HV` on the bottom-right of `B.Cu` views,
     matching `exploded-*.step` 1:1 while preserving `50 / 50` 3D `(X_cad, Y_cad)` pad parity on `J1`.
   - Per-board PCB folders `build/pcb/v2-1row-120deg/<board>/` own `.kicad_*`, `.dsn/.ses`, logs, `<board>_components.csv`,
     and `fab/` (`*_gerbers.zip`, `*_bom_jlc.csv`, `*_cpl_jlc.csv`, plus `<board>_external_bom.csv` carrying verified
     **Mouser, DigiKey, and TME SKUs**); views live in `views/<board>/`; mechanical outputs live in
     `build/mechanical/<32ch|128ch>/`.

## Consequences

- Every board builds, routes, cleans, exports views/Gerbers/BOMs, and passes `8 / 8` PCB gate tests + `46 / 46` CAD tests
  from single scripted commands with zero manual GUI edits.
