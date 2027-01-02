# Case of the large fixed head (draft)

Status: **drawing only, nothing was printed, glued or put in water.** 64 receivers, one sender, eight `rx8` boards, one `tx1`, one LED-wall card.
Crosstalk results and reasons: [`product/reviews/crosstalk-and-case-2027-01-02.md`](../../product/reviews/crosstalk-and-case-2027-01-02.md).

| File | What it does |
|---|---|
| `head.py` | every case part with cadquery: STL files, `head.step`, size and weight |
| `scene.js`, `views.js`, `render.mjs` | labelled pictures, with the real boards from KiCad |
| `connectors.html`, `joints.html` | wiring picture; wires and seals at the ceramics |
| `pressure.py` | water pressure on fronts, lid and walls |

```sh
python3 mechanical/fixed_head/head.py build/head
kicad-cli pcb export glb --include-tracks --include-pads --include-zones --include-silkscreen --include-soldermask -o build/rx8/rx8.glb build/rx8/rx8.kicad_pcb    # and tx1
THREE_DIR=node_modules/three node mechanical/fixed_head/render.mjs build/head/pictures
```

- Case 280 x 84 x 149 mm with the lid. The printed part fits a 256 mm printer standing on its back, turned diagonally, with 3 mm to spare. The lid is an aluminium sheet.
- It weighs about 1.8 kg and lifts 2.7 kg (est.), so it floats: add about 1.2 kg of steel under the clamp.
- Dry inside. How it is wired, sealed and leak-tested: [wiring and sealing](../../product/reviews/wiring-and-sealing-2027-01-02.md).
- The places of the card's ribbon sockets are from memory of photos. Measure the real card before printing; its outline, 143.64 x 91.69 mm, is from the maker.
- Not checked on a real part: water tightness, the glue line at the ceramics, stiffness of the clamp.
