# Case of the large fixed head (draft)

Status: **drawing only, nothing was printed, glued or put in water.** 64 receivers, one sender, eight `rx8` boards, one `tx1`, one LED-wall card.
Crosstalk results and reasons: [`product/reviews/crosstalk-and-case-2027-01-02.md`](../../product/reviews/crosstalk-and-case-2027-01-02.md).

| File | What it does |
|---|---|
| `head.py` | every case part with cadquery: STL files, `head.step`, size and weight |
| `scene.js`, `views.js`, `render.mjs` | labelled pictures, with the real boards from KiCad |
| `connectors.html` | wiring picture |

```sh
python3 mechanical/fixed_head/head.py build/head
kicad-cli pcb export glb --include-tracks --include-pads --include-zones --include-silkscreen --include-soldermask -o build/rx8/rx8.glb build/rx8/rx8.kicad_pcb    # and tx1
THREE_DIR=node_modules/three node mechanical/fixed_head/render.mjs build/head/pictures
```

- Case 278 x 77 x 145 mm with the lid's rim. It should fit a 256 mm printer standing on its back, turned diagonally.
- It weighs about 1.4 kg and displaces 2.6 litres (est.), so it floats: add about 1.5 kg of steel under the clamp.
- Dry inside, 18 screws and a 3 mm round seal. Every board can be taken out.
- The places of the card's ribbon sockets are from memory of photos. Measure the real card before printing; its outline, 143.64 x 91.69 mm, is from the maker.
- Not checked: water tightness, the glue line at the ceramics, stiffness of the clamp.
