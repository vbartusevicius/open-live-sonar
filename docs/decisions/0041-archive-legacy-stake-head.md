# 0041. Archive the legacy 32/64/128-channel stake head from the working tree

- Status: Accepted (owner decision 2026-12-27)
- Amends: 0034, 0035, 0037, 0038, 0040
- Note 2026-12-31: the pocket pod kept here was dropped by 0042
- Related: 0006 (generated artifacts outside git history)

## Context

ADR-0040 made the `4×64` wideband FDM-MIMO architecture the primary product model and demoted the legacy
`32/64/128`-channel modular PZT stake head (`v2-1row-120deg`) to a fallback. The legacy head was never built
and nothing was measured on it; its PCB pipeline, mechanical enclosure, tools, tests, and CI/release wiring
remained in the working tree alongside the surviving `4×64` MIMO and pocket-pod designs, doubling the surface
area that every change had to keep consistent. The owner asked to delete all legacy files, keep their
information in docs, and put the code and files into a ZIP.

## Decision

1. The legacy `32/64/128`-channel stake head is **archived**. Its full code, generated output, tools, tests,
   fpga, docker, workflows, and key docs are preserved in `archive/legacy-32-128ch-2026-12-27.zip`
   (SHA-256 recorded in `docs/legacy-32-128ch.md`). The ZIP is an owner-approved exception to ADR-0006: it is
   a read-only backup, never modified, moved, or deleted.
2. Legacy-only code is removed from the working tree: the `v2-1row-120deg` PCB pipeline modules
   (`cpsat_*`, `place`, `split`, `carrier`, `module32`/`tx_board`/`stats` in `circuit.py`, legacy helpers in
   `layout.py`), `build_boards.py`, the legacy mechanical `fls_mech` modules (`assembly`, `budget`, `dummies`,
   `enclosure`, `mech_bom`, `params`, `pcb_area`, `report`), legacy `tools/drawings/*`, and the legacy-only
   tests. Shared code (`Rect`, `Circuit`/`Part`, `spice_extract`/`spice_models`, `nets.py`, `geom.py`,
   `makers.py`, `render.py` HLR) stays and behaves the same for `4×64` and the pocket pod.
3. The `fpga/`, `dsp/`, `sim/`, and `app/` trees are **not** touched: the FPGA 32/128 OTA, HyperRAM, telemetry,
   and PLL code is reused by `4×64`. CI builds the `4×64` MIMO bitstream (`fpga/build_mimo_bitstream.py`)
   instead of the legacy 32/128 bitstreams.
4. `docs/legacy-32-128ch.md` records what the legacy head was, why it was retired, its board/enclosure/BOM
   data (read from the actual files before deletion), how to restore from the ZIP, and the base commit
   (`321177a`). The existing legacy docs (`build-plan-32ch`, `modular-design`, `rfq-array-plate`,
   `acoustic-stack`, `mechanical-fixing`, ADRs 0034/0035/0037/0038) stay as historical reference.
5. The fallback stays available: if PVDF sensitivity/crosstalk, wideband MIMO phase coherence, or the
   zero-BGA assembly path fails measured gates, the legacy head can be restored from the ZIP into an empty
   folder and rebuilt with the original commands documented in `docs/legacy-32-128ch.md`.

## Consequences

- The working tree serves only the `4×64` MIMO and pocket-pod designs; CI, release packaging, and tests no
  longer carry legacy 32/128 steps.
- `tools/package_release.py` ships the `4×64` firmware, the pocket-pod enclosure + `pocket-poe` fab, and the
  Android APK. The `4×64` MIMO boards are pre-prototype and are not presented as orderable.
- ADR-0034/0035/0037/0038/0040 remain the authoritative reasoning for the legacy design; this ADR only
  records its archival and the ZIP exception to ADR-0006.
