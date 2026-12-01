# Gearspresso

**A print-in-place spirographic WDT tool for 51 mm portafilters.** It comes off the printer
in one piece and already spins. Push in 14 needles, drop it on the basket, turn the knob three
times.

![How to use it](renders/gearspresso_howto.gif)

**New here? Start with [docs/GETTING_STARTED.md](docs/GETTING_STARTED.md)**: what you need
(printer, filament, one pack of needles, cutters), then calibrate flow, print the 41-minute
test coupon, print the tool, fit the needles.

## Result

Planetary gears drive the needles through the coffee bed, so each one traces a spirograph
curve (hypotrochoid). I modelled that kinematics exactly and measured the coverage of a leading commercial
spirographic tool ("the benchmark") from its maker's own published simulation images. Then I optimized the gear train and needle layout
under print-in-place constraints.

| Carrier turns | **Gearspresso** | Commercial benchmark (its published sim) |
|---|---|---|
| 1 | **94.7 %** | 90.3 % |
| 2 | **99.9 %** | 98.9 % |
| 3 | **100.0 %** | 99.9 % |
| 4 | **100.0 %** | 100 % |

These numbers use the same *relative* stir width as the benchmark's sim (3.1 % of the bed diameter),
which is the strict comparison. With the benchmark's physical 1.8 mm stir width, Gearspresso stirs
98.1 % in one turn. Every needle sits in a properly closed hole. (Revision 4's first release lost
the outermost ~0.02 mm ring and topped out at 99.8 %; a 0.4 mm clearance to the spigot bore lets the
rim needles reach the edge again.) The stirring density is fairly even: coefficient of variation 0.119,
rim 0.99× the mean (no rim starvation), centre 1.39×. No interior ring depends on the stir width:
99 % of the worst one is stirred even with a 0.8 mm stir band.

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

![Top](renders/iso_top.png) ![Underside with the dust floor](renders/iso_bottom.png)

Built in [SolidCraft](https://solidcraft.io/) over its MCP server: involute profiles as
spline/arc sketches, swept with twist and mirrored into herringbones. SolidCraft reports
**0 interferences**. Overall size is 68 × 68 × 27 mm and about 27 g of PLA.

**Tuned for budget printers (Creality Ender 3 V3 SE class).** Every mesh has 0.40 mm of
clearance and every other gap is 0.5 mm or more, with 45° first-layer relief against elephant's
foot. A layer-by-layer check grows every wall by budget-printer error (0.15 mm per side, plus
0.25 mm on the first layer): nothing fuses at 0.2 mm or 0.16 mm layers, with or without
elephant-foot compensation. Slicer settings are in [docs/MECHANISM.md](docs/MECHANISM.md#print-settings-creality-ender-3-v3-se-creality-print-orcaslicer-or-cura).

* [`cad/coupon/test_coupon.3mf`](cad/coupon/test_coupon.3mf): **print this first.** A slice of the real ring,
  the 14T needle gear, the carrier and the longest bridge: 41 min and 10.3 g to find out whether your printer
  can do print-in-place at these clearances, and which variant to print.
* [`cad/spirographic_wdt_51mm.3mf`](cad/spirographic_wdt_51mm.3mf): **then print this** (revision 4;
  [tight and loose variants](cad/README.md) in `cad/variants`). One plate, as-is, no supports.
  `.step` and `.sc` (editable SolidCraft design) sit next to it.
* [`cad/alternatives`](cad/alternatives): the earlier designs (original, A, B, C), kept for comparison.
* [`cad/needle_jig.3mf`](cad/needle_jig.3mf): cut-to-length jig for the needles.

**Needles:** 0.4 mm 3D-printer nozzle-cleaning needles. Any 30-pack in 0.4 mm works (the 80 mm
kind and the 70 mm kind with a 1.1 mm handle both have enough bare wire); don't get the 0.2 mm
version, which is 16× floppier and bends at 1/8 of the load ([why](docs/MECHANISM.md#needles)). Snip the handle off, cut the wire to length
in the jig, and push it up into its blind hole until it stops. All 14 tips end up at the same
height. Steps are in [docs/MECHANISM.md](docs/MECHANISM.md#needles).

**What holds it together:** chevron (herringbone) teeth, at a 40° helix, lock every gear vertically to the ring.
Cone-headed axles, printed inside countersunk gear bores, lock the carrier to the gears.
**Fit:** a funnel-style 3 mm spigot keys into the 51 mm basket and a 45° shoulder rests on the
rim ([where the lip is](renders/lip_detail.png)). **Underside:** a thin dust floor on the carrier closes
the bottom except for 0.75 mm rings around the gears, so most grounds stay out of the mechanism.
Details, print settings and needle sourcing are in [docs/MECHANISM.md](docs/MECHANISM.md).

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
* **Needle holes that broke out of the gear.** Found while testing revision 4: inside the spigot zone
  the 14T gear is trimmed to 5.0 mm radius, but its needle holes reached 5.15 mm, so the bottom
  3–4.5 mm of each was an open groove in every earlier design. Revision 4 moves them in and a new
  check counts closed holes in every gear slice.
* **An optimistic drop model.** It used the original's part masses for every design and missed the
  child gear's own mesh as a load path. B's 1 m safety factors were 1.14 / 0.46, not 1.44 / 0.58.

**Revision 4 is the current design** and replaces the original in `cad/`. It's B (robust layout, root
fillets, 10 mm teeth, offset post necks, thrust collars, knob at r = 20 mm) plus three fixes from the
reviews:

* a **re-optimized needle layout** with every needle in a closed hole (B's 14T needle holes broke out
  of the gear near the bottom), more even than B (CV 0.119 against 0.138), same gears;
* a **dust floor** on the carrier: 16 % of the underside open instead of 81 %;
* a **40° herringbone** (was 30°), which holds 1.45× more vertical load with the same teeth.

Every check was re-run on the exported revision 4 geometry: 0 interferences, every part captive,
layer check passing with and without elephant-foot compensation, every needle hole closed at every
height, no overhang past the 45° rule beyond tessellation slivers. The full table is in the
[engineering study](docs/engineering/ENGINEERING_STUDY.md#revision-4-the-current-design). Revision 4 also comes in [tight and loose tolerance variants](cad/README.md).

## Report

The full write-up (kinematics, metric, optimization, mechanism, limitations) is in
[docs/report/gearspresso.pdf](docs/report/gearspresso.pdf), with the LaTeX source alongside.

## Reproduce

```bash
pip install numpy scipy shapely matplotlib mcp
```

```bash
cd tools && python3 report.py ../results/rev4_layout.json ../renders/gearspresso
```

```bash
cd tools && GEAR_P="$(cat ../results/rev4_params.json)" python3 build_cad.py ../results/rev4_layout.json ../cad
```

* `tools/wdtsim.py`: kinematics, coverage and evenness simulator, mechanical feasibility.
* `tools/optimize.py`, `tools/refine.py`: the gear-train and needle-layout search.
* `tools/gearprofile.py`: involute herringbone profiles with print-in-place clearance.
* `tools/build_cad.py`: drives SolidCraft (`uvx solidcraft mcp`) to build, check and export.
* `tools/howto/`: the three.js how-to animation, rendered from the CAD meshes.
* `tools/make_report.py`: writes and compiles the LaTeX report from the metrics.
* `tools/tolerance_check.py`: layer-by-layer print-in-place check against a budget-printer error model.
* `tools/build_jig.py`: builds the needle cut-to-length jig in SolidCraft.
* `tools/verify_design.py`: runs every layer, wall, underside, overhang, slicer and strength check on a built design
  (run `tools/captivity_check.py` first).

## Status

Revision 4. Simulated and CAD-verified, not yet printed. The clearances target budget printers.
My estimate (judgement, in the report) is a 60–70 % chance that a first print on a tuned
printer works after a break-in twist, which is why the coupon exists.

Known open issues, with numbers in the [report](docs/report/gearspresso.pdf):

* **Drops onto tile or stone** can still crack gear teeth: safety factor 0.66 at 1 m (hardwood:
  1.66). Revision 4 improved this by about 1.4×, but it isn't solved.
* **Coffee fines** still get through the dust floor's narrow rings. The teeth crush stray grains and
  fines fall back out, but oil and fines build up, so rinse it now and then
  ([cleaning](docs/MECHANISM.md#coffee-grounds-and-cleaning)).
* **Needle retention** is a press fit that hasn't been measured; CA glue is the fallback.
* **Needle holes too close to the edge.** 8 of the 14 needle holes have under 0.8 mm of wall to the
  outside of the part; the 14T gear's six have only 0.20 mm at the bed. A wall that thin may split
  when the needle goes in. Not fixed yet: the 14T gear can't fit 0.8 mm walls on both sides of its
  holes with the current gear train ([study, finding 16](docs/engineering/ENGINEERING_STUDY.md)).

If your first print binds or rattles, change `backlash` in `tools/build_cad.py` and rebuild. The
first-spin and tuning notes are in [docs/MECHANISM.md](docs/MECHANISM.md).
