# Ceramic row of the fixed head, simulated

Status: **simulated only.** Used for the [crosstalk review](../../product/reviews/crosstalk-and-case-2027-01-02.md).

`ceramic_fem.py` is a two-dimensional finite element model: ceramic strips, filler, epoxy front, backing, water. `study.py` runs the comparisons:

| Run | Question |
|---|---|
| `python3 sim/head/study.py row` | gap filler, middle cut and thickness: how far does sound creep into the next strip, and how wide does a strip hear |
| `... fine` | does a finer grid, another front or a shallower cut change the answer |
| `... sender` | electrical impedance of the eight sender strips, used by `hardware/pipeline/tx1/tx_chain.py` |
| `... leak` | sender into receivers through the case |
| `... ghost` | echoes inside the case after the first arrival, with foam or potted |

`build_study.py web` asks how deep the saw must go, `build_study.py ledge` how much of the sender leaks through the ledge that carries the fronts.

Limits: textbook material data, strips endless in the third direction, no cutting faults. Measure a cut piece before trusting the frequency.
