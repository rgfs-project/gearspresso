# Gearspresso

**A print-in-place spirographic WDT tool for 51 mm portafilters.** It comes off the printer
in one piece and already spins. Push in 14 needles, drop it on the basket, turn the knob three
times.

![How to use it](renders/gearspresso_howto.gif)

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
**0 interferences**. Overall size is 68 × 68 × 25.3 mm, about 25 g of PLA.

**Tuned for budget printers (Creality Ender 3 V3 SE class).** Every mesh has 0.40 mm of
clearance and every other gap is 0.5 mm or more, with 45° first-layer relief against elephant's
foot. A layer-by-layer check grows every wall by budget-printer error (0.15 mm per side, plus
0.25 mm on the first layer): nothing fuses at 0.2 mm or 0.16 mm layers, with or without
elephant-foot compensation. Slicer settings are in [docs/MECHANISM.md](docs/MECHANISM.md#print-settings-creality-ender-3-v3-se-creality-print-orcaslicer-or-cura).

* [`cad/spirographic_wdt_51mm.3mf`](cad/spirographic_wdt_51mm.3mf): **print this.** One plate, as-is, no supports.
* [`cad/spirographic_wdt_51mm.step`](cad/spirographic_wdt_51mm.step): for other CAD tools.
* [`cad/spirographic_wdt_51mm.sc`](cad/spirographic_wdt_51mm.sc): the editable SolidCraft design.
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

**Recommended: revision B** ([`cad/alternatives/B_hardened`](cad/alternatives/B_hardened)). It has the
same coverage with no dead ring, and much more strength margin. The knob needs about 1.6 N instead of
about 6 N. It costs 1.5 mm more height and about 22 min more to print. B also comes in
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

Simulated and CAD-verified, not yet printed. The clearances target budget printers. If your
first print binds or rattles, change `backlash` in `tools/build_cad.py` and rebuild. The
first-spin and tuning notes are in [docs/MECHANISM.md](docs/MECHANISM.md).
