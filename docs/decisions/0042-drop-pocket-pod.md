# 0042. Drop the pocket pod; power the head from a bought 12.8 V LiFePO4 pack

- Status: Accepted (owner decision 2026-12-31)
- Date: 2026-12-31
- Supersedes: 0038, except its decision 3 (formats of `order_lcsc.csv` and `order_elsewhere.csv`)
- Amends: 0036 (pocket pod, power over the Cat6), 0041 (pocket pod kept in the working tree), `PWR-1`, `PWR-2`, `LNK-1`

## Context

The pocket pod of ADR-0038 was a self-made battery and network box: the `pocket-poe` board, a printed case and a
wiring guide. It was never built. The circuit audit `product/reviews/circuit-audit-2026-12-31.md` gave it a NO-GO:

1. **No output on battery.** The output switch is supplied from the charger's REGN pin, and the charger turns REGN off
   when no USB supply is present.
2. **Fire hazard.** The guide told the builder to remove the protection boards of the four lithium cells, and the pod
   had no protection for each cell in their place. That guide is deleted. Never follow old copies of it, and never
   remove a protection board from a lithium cell.
3. **Nothing to feed.** The pod sent power over the network cable, but the `4×64` carrier has no PoE input. It takes
   12 V on its own connector (`J_PWR`).

The audit lists further faults of the pod that nobody checked a second time.

## Decision

1. The pocket pod is dropped: board, case, wiring guide, built files, pictures, tests and release package are deleted.
   Git history keeps them.
2. First tests use a bench supply set to 12 V with a 3 A current limit.
3. In the field the head runs from a **bought 12.8 V LiFePO4 pack with a built-in BMS**, charged only with the charger
   made for that pack.
4. A **3 A fuse sits at the pack**, before the cable.
5. Power goes through a **two-core cable beside the Cat6** to the carrier's 12 V connector. The Cat6 carries data only.
6. No own lithium battery or charger board is designed for the head. The Float puck keeps its own rules (`PWR-3`).

## Open points

- Pack model and capacity: choose them after the head's current is measured. The present figure of 12–16 W (est.)
  comes from `docs/mimo-virtual-array.md`.
- Wire size and voltage drop of the two-core cable over 5–10 m, and its waterproof entry into the head.
- The network bridge. The pod also held the Wi-Fi router. On the bench the Cat6 goes straight to a computer; for the
  phone a bought router is needed and no model is chosen.
- Where the Cat6 shield is grounded. ADR-0036 grounded it only in the pod.

## Consequences

- One custom board and one printed case less to design, check, order and test.
- The cell protection is the pack maker's, not ours. Check on arrival that the pack really has a BMS.
- `tools/package_release.py` ships only the `4×64` firmware and the Android app.
- The fuse at the pack does not replace the fuse on the carrier.
