# CAD files

| File | What it is |
|---|---|
| `coupon/test_coupon.3mf` | **Print this first.** Test coupon: a 120° slice of the ring, one 12T gear, the carrier and the longest bridge. 37 min, 9.6 g. Tells you whether to print standard, tight or loose. See `docs/GETTING_STARTED.md` |
| `spirographic_wdt_51mm.3mf` / `.step` / `.sc` | Original layout, with the revision 3 housing wall, kept for comparison |
| `alternatives/A_robust/spirographic_wdt_51mm.3mf` | Alternative A: robust needle layout, original gears and teeth |
| `alternatives/C_lean/spirographic_wdt_51mm.3mf` | Alternative C: 3 gears, no child gear (for comparison; worse coverage) |
| `alternatives/B_hardened/spirographic_wdt_51mm.3mf` | **Recommended revision B**: robust needle layout, 0.3 mm root fillets, 10 mm teeth, offset post necks, thrust collars, crank knob. For budget printers (Ender 3 V3 SE class) |
| `variants/tight/spirographic_wdt_51mm.3mf` | B with tighter clearances, for well-tuned printers (±0.10 mm). **Don't print on a budget printer** |
| `variants/loose/spirographic_wdt_51mm.3mf` | B with looser clearances, for sloppy or over-extruding printers (±0.20 mm). Turn on elephant-foot compensation |
| `needle_jig.3mf` / `.step` | Cut-to-length jig for the 0.4 mm needles |

Print any 3MF as-is, on one plate, with no supports. Settings are in `docs/MECHANISM.md`.

Only the 3MF print files of the alternatives and variants are committed. Regenerate any of them,
including STEP and SolidCraft files, with `tools/build_cad.py`:

```bash
cd tools
```

```bash
GEAR_P='{"root_fillet":0.3,"face":10.0,"collar_h":0.5,"post_offset_neck":true,"knob_at_r":20.0,"knob_r":5.5,"housing_top":21.0}' python3 build_cad.py ../results/alt_B_hardened.json ../cad/alternatives/B_hardened
```

The coupon is built with `GEAR_P='<same as the tool>' python3 build_coupon.py ../cad/coupon`.

If the coupon's bridge sags onto the gear, add `"web_gap":1.3` to `GEAR_P` and rebuild both.

All layouts carry the revision 3 housing wall (`thick_shoulder`, `neck_h` = 4.5 mm, 1 mm shoulder fillet).
The tight and loose parameter sets are in `tools/variants_check.py`. Alternatives A and C use
`results/alt_A_robust.json` and `results/alt_C_lean.json` with no `GEAR_P`.
