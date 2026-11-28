# CAD files

| File | What it is |
|---|---|
| `spirographic_wdt_51mm.3mf` / `.step` / `.sc` | **Original design (revision 1)**, as released |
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

The tight and loose parameter sets are in `tools/variants_check.py`. Alternatives A and C use
`results/alt_A_robust.json` and `results/alt_C_lean.json` with no `GEAR_P`.
