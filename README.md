# Gearspresso

**A print-in-place spirographic WDT tool for 51 mm portafilters.** It comes off the printer
in one piece and already spins. Push in 14 needles, drop it on the basket, turn the knob three
times.

![How to use it](renders/gearspresso_howto.gif)

**New here? Start with [docs/GETTING_STARTED.md](docs/GETTING_STARTED.md)**: what you need
(printer, filament, one pack of needles, cutters), then calibrate flow, print the 37-minute
test coupon, print the tool, fit the needles.

## Result

Planetary gears drive the needles through the coffee bed, so each one traces a spirograph
curve (hypotrochoid). I modelled that kinematics exactly and measured the coverage of a leading commercial
spirographic tool ("the benchmark") from its maker's own published simulation images. Then I optimized the gear train and needle layout
under print-in-place constraints.

| Carrier turns | **Gearspresso** | Commercial benchmark (its published sim) |
|---|---|---|
| 1 | **95.4 %** | 90.3 % |
| 2 | **99.3 %** | 98.9 % |
| 3 | **99.9 %** | 99.9 % |
| 4 | **100 %** | 100 % |

These numbers use the same *relative* stir width as the benchmark's sim (3.1 % of the bed diameter),
which is the strict comparison. With the benchmark's physical 1.8 mm stir width, Gearspresso stirs
98.8 % in one turn. The bed is stirred evenly: the coefficient of variation of the stirring
density is 0.11, and the rim gets 0.88× the mean, with no rim starvation or build-up.

![Coverage vs the commercial benchmark](renders/gearspresso_coverage.png)

### How many gears and needles

**4 herringbone gears and 14 needles** (10 on gears, 4 on fixed carrier posts):

| Gear | Teeth | Meshes | Spin per turn | Needles |
|---|---|---|---|---|
| 1 | 12 | ring | −3.33 | 0 (centres the carrier) |
| 2 | 12 | ring | −3.33 | 0 (centres the carrier, drives gear 4) |
| 3 | 14 | ring | −2.71 | 6 |
| 4 | 20 | gear 2 | **+3.60** | 4 |
| posts | — | carrier | +1 (circles) | 4 (keep the rim stirred) |

Gear 4 is driven *through* a ring gear, so it spins forwards at `1 + 52/20`. Commercial
spirographic tools use the same trick. With the benchmark's ~10 needles, the best layout I found
stirred about 77 % in one turn, so beating it took 14.

## The model

![Top](renders/iso_top.png) ![Underside](renders/iso_bottom.png)

Built in [SolidCraft](https://solidcraft.io/) over its MCP server: involute profiles as
spline/arc sketches, swept with twist and mirrored into herringbones. SolidCraft reports
**0 interferences**. Overall size is 68 × 68 × 25.5 mm (B: 27 mm) and about 22 g of PLA (B: 26 g).

**Tuned for budget printers (Creality Ender 3 V3 SE class).** Every mesh has 0.40 mm of
clearance and every other gap is 0.5 mm or more, with 45° first-layer relief against elephant's
foot. A layer-by-layer check grows every wall by budget-printer error (0.15 mm per side, plus
0.25 mm on the first layer): nothing fuses at 0.2 mm or 0.16 mm layers, with or without
elephant-foot compensation. Slicer settings are in [docs/MECHANISM.md](docs/MECHANISM.md#print-settings-creality-ender-3-v3-se-creality-print-orcaslicer-or-cura).

* [`cad/coupon/test_coupon.3mf`](cad/coupon/test_coupon.3mf): **print this first.** A slice of the real ring,
  one gear, the carrier and the longest bridge: 37 min and 9.6 g to find out whether your printer
  can do print-in-place at these clearances, and which variant to print.
* [`cad/alternatives/B_hardened/spirographic_wdt_51mm.3mf`](cad/alternatives/B_hardened): **then print this**
  (revision B, recommended; [tight and loose variants](cad/README.md) in `cad/variants`). One plate, as-is, no supports.
* [`cad/spirographic_wdt_51mm.3mf`](cad/spirographic_wdt_51mm.3mf): the original layout, kept for comparison.
  `.step` and `.sc` (editable SolidCraft design) sit next to each 3MF.
* [`cad/needle_jig.3mf`](cad/needle_jig.3mf): cut-to-length jig for the needles.

**Needles:** 0.4 mm 3D-printer nozzle-cleaning needles (the common 30-pack with knurled
handles, one pack makes a full set plus spares). Snip the handle off, cut the wire to length
in the jig, and push it up into its blind hole until it stops. All 14 tips end up at the same
height. Steps are in [docs/MECHANISM.md](docs/MECHANISM.md#needles).

**What holds it together:** chevron (herringbone) teeth lock every gear vertically to the ring.
Cone-headed axles, printed inside countersunk gear bores, lock the carrier to the gears.
**Fit:** a funnel-style 3 mm spigot keys into the 51 mm basket and a 45° shoulder rests on the
rim. Details, print settings and needle sourcing are in [docs/MECHANISM.md](docs/MECHANISM.md).

## Engineering study

A full engineering study covers a CAD audit, kinematic simulation, tooth FEA, mechanical
calculations, a manufacturing assessment with a real slicer run, and three design alternatives.
It's in [docs/engineering/ENGINEERING_STUDY.md](docs/engineering/ENGINEERING_STUDY.md). It found and fixed:

* **A dead ring.** If a real needle stirs a band narrower than about 1.2 mm, a ring at r ≈ 13.6 mm
  goes unstirred. The re-optimized layout fixes it.
* **Sharp tooth roots.** The FEA shows a stress singularity. Revision B adds 0.3 mm root fillets.
* **Optimistic strength numbers.** The Lewis-formula estimates were about 3× too high. All strength
  figures now use the FEA coefficient.
* **A thin housing wall** at the shoulder, found by human review of the model: 0.8 mm up to 6 mm
  height, and thinner still across the slanted part. Revision 3 runs the bore straight up through
  the shoulder and adds a 1 mm fillet; the wall now grows from the 0.8 mm lip to 2.3 mm by 4.5 mm
  height, in every layout.

**Recommended: revision B** ([`cad/alternatives/B_hardened`](cad/alternatives/B_hardened)). It has the
same coverage with no dead ring, and much more strength margin. Its knob sits at r = 20 mm, so it
needs about 1.6 N instead of about 6 N (that's mostly the longer lever, not the gears). It costs
1.5 mm more height and about 23 min and 3 g more to print. B also comes in
[tight and loose tolerance variants](cad/README.md).

## Report

The full write-up (kinematics, metric, optimization, mechanism, limitations) is in
[docs/report/gearspresso.pdf](docs/report/gearspresso.pdf), with the LaTeX source alongside.

## Reproduce

```bash
pip install numpy scipy shapely matplotlib mcp
```

```bash
cd tools && python3 report.py ../results/gearspresso_final.json ../renders/gearspresso
```

```bash
cd tools && python3 build_cad.py ../results/gearspresso_final.json ../cad
```

* `tools/wdtsim.py`: kinematics, coverage and evenness simulator, mechanical feasibility.
* `tools/optimize.py`, `tools/refine.py`: the gear-train and needle-layout search.
* `tools/gearprofile.py`: involute herringbone profiles with print-in-place clearance.
* `tools/build_cad.py`: drives SolidCraft (`uvx solidcraft mcp`) to build, check and export.
* `tools/howto/`: the three.js how-to animation, rendered from the CAD meshes.
* `tools/make_report.py`: writes and compiles the LaTeX report from the metrics.
* `tools/tolerance_check.py`: layer-by-layer print-in-place check against a budget-printer error model.
* `tools/build_jig.py`: builds the needle cut-to-length jig in SolidCraft.

## Status

Revision 3. Simulated and CAD-verified, not yet printed. The clearances target budget printers.
My estimate (judgement, in the report) is a 60–70 % chance that a first print of B on a tuned
printer works after a break-in twist, which is why the coupon exists.

Known open issues, with numbers in the [report](docs/report/gearspresso.pdf):

* **Drops onto tile or stone** can crack ring teeth (B: safety factor 0.58 at 1 m). Hardwood is fine.
* **Coffee fines get into the gears** through the open underside. They fall back out and the
  teeth crush stray grains, but oil and fines build up, so rinse it now and then
  ([cleaning](docs/MECHANISM.md#coffee-grounds-and-cleaning)). A carrier "dust floor" is the
  candidate fix.
* **Needle retention** is a press fit that hasn't been measured; CA glue is the fallback.

If your first print binds or rattles, change `backlash` in `tools/build_cad.py` and rebuild. The
first-spin and tuning notes are in [docs/MECHANISM.md](docs/MECHANISM.md).
