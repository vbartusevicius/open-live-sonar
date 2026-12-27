# mimo-rx-32: state of 2026-12-27 (not orderable)

- Board: 6 layers, 57.6 x 96 mm, KiCad DRC with zone refill: 0 errors, 0 open.
- Calculated coupling (`hardware/pipeline/rx_coupling_solver.py`, 2-D finite differences, checked against the
  microstrip formula: 80 vs 89 pF/m; `rx_coupling.py` adds the via barrels): a data line may couple at most
  1.45 fF into an input for its noise to equal the receiver's own noise (7.2 nV/rtHz est.; SDO treated as random
  data, 74 pF element). 25 of 32 channels are above that, the worst about 60 times.
- Causes: input copper on B.Cu directly over data on In4.Cu, and data vias passing input tracks on In2.Cu.
- Tried: bias resistors R100-R131 moved to the front and all inputs kept on F.Cu/In2.Cu. The parts fit, but the
  inputs then don't fit on two layers with this placement (rip-up routing kept trading the same nets).
- Way out: 8 layers with a second shielded input layer, or preamplifiers on the sensor board.
- `tests/test_rx_crosstalk.py` isn't valid evidence: it ignores B.Cu to In4.Cu and has no ground plane in its formula.
