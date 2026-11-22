# 0006. Generated artifacts and datasets live outside git history

- Status: Accepted
- Date: 2026-11-15
- Gate: continuous

## Context

The weather-station repository reached 203 MB in four weeks from regenerated releases and committed generated code
(lessons F5). Sonar recordings will be GBs per session.

## Decision

- Commit sources only. Generated code (embedded web assets, version headers, FPGA bitstreams, firmware images) is
  built in CI and never committed.
- Fab packages and firmware are CI artifacts / release assets built from a **tag**.
- Datasets: `test-data/<set>/manifest.yaml` (description, conditions, sha256, size, location) is committed; the
  data lives in Git LFS or object storage. Small (< 5 MB) fixture files used by unit tests may be committed via LFS.
- `.gitignore` covers build directories, IDE caches, `compile_commands.json` and `.cache/`.
