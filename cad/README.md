# CAD files

| File | What it is |
|---|---|
| `spirographic_wdt_51mm.3mf` / `.step` / `.sc` | **Revision 5, the current design.** 0.6 mm of plastic around every needle hole (17T needle gear, 15T idler, 5 posts), evenness-optimised needle layout, 0.3 mm root fillets, 10 mm teeth, 40° herringbone, offset post necks, thrust collars, crank knob, carrier dust floor, revision 3 housing wall. For budget printers (Ender 3 V3 SE class) |
| `coupon/test_coupon.3mf` | **Print this first.** Test coupon: a 120° slice of the ring, one 14T gear like revision 4's needle gear (40° helix), the carrier and a 31.6 mm bridge (revision 5's longest is 33.0 mm). 41 min, 10.3 g. Tells you whether to print standard, tight or loose. See `docs/GETTING_STARTED.md` |
| `variants/tight/spirographic_wdt_51mm.3mf` | Revision 5 with tighter clearances, for well-tuned printers (±0.10 mm). **Don't print on a budget printer** |
| `variants/loose/spirographic_wdt_51mm.3mf` | Revision 5 with looser clearances, for sloppy or over-extruding printers (±0.20 mm). Turn on elephant-foot compensation |
| `alternatives/B_hardened/spirographic_wdt_51mm.3mf` | Revision B (recommended in revision 3): robust layout, no dust floor, 30° helix |
| `alternatives/A_robust/spirographic_wdt_51mm.3mf` | Alternative A: robust needle layout, original gears and teeth |
| `alternatives/C_lean/spirographic_wdt_51mm.3mf` | Alternative C: 3 gears, no child gear (for comparison; worse coverage) |
| `alternatives/original/spirographic_wdt_51mm.3mf` | The original layout (revision 1), with the revision 3 housing wall |
| `needle_jig.3mf` / `.step` | Cut-to-length jig for the 0.4 mm needles |

Print any 3MF as-is, on one plate, with no supports.

**The alternatives (original, A, B, C) have a known fault:** the 14T gear's needle holes are open grooves over their
lowest 3–4.5 mm, so those needles are poorly held near the bottom. Revision 4 (`alternatives/rev4`, print file only) closes them but leaves walls as thin as 0.2 mm. Print revision 5. Settings are in `docs/MECHANISM.md`.

Only the 3MF print files of the alternatives and variants are committed. Regenerate any of them,
including STEP and SolidCraft files, with `tools/build_cad.py`:

```bash
cd tools
```

```bash
GEAR_P="$(cat ../results/rev5_params.json)" python3 build_cad.py ../results/rev5_layout.json ../cad
```

```bash
GEAR_P="$(cat ../results/rev4_params.json)" python3 build_coupon.py ../cad/coupon
```

The coupon is unchanged since revision 4 and is built with `rev4_params.json` (the same parameters as revision 5). If its bridge sags onto the gear, add `"web_gap":1.3` to the parameters and rebuild both.

The tight and loose parameter sets are in `tools/variants_check.py` (revision 5 plus the listed changes). Revision 4 uses `results/rev4_layout.json` with `results/rev4_params.json`.
B uses `results/alt_B_hardened.json` with `{"root_fillet":0.3,"face":10.0,"collar_h":0.5,"post_offset_neck":true,"knob_at_r":20.0,"knob_r":5.5,"housing_top":21.0}`;
the original, A and C use `results/gearspresso_final.json`, `results/alt_A_robust.json` and `results/alt_C_lean.json` with no parameters.
