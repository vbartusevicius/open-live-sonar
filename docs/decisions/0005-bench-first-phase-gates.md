# 0005. Bench-first phase gates

- Status: Accepted
- Date: 2026-11-15
- Gate: all

## Context

All three previous projects reached release packages with large passing test suites and no hardware built
(lessons F1). For a sonar the transducer, AFE noise and link budget are the product and cannot be validated by
models alone.

## Decision

Work follows `docs/roadmap.md`. A gate passes only with measured evidence committed under `bench/results/`
(procedure, script, summary, dataset manifest). Custom PCBs start at phase 2, the potted head at phase 3. Tests
that check a model against itself do not count as evidence.

## Consequences

Early spending goes to EVMs, a tank and test targets instead of PCBs and prints. Schedules are expressed as gates,
not dates.
