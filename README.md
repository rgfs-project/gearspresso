# Gearspresso

**A print-in-place spirographic WDT tool for 51 mm portafilters.** It comes off the printer
in one piece and already spins. Push in 20 needles, drop it on the basket, turn the knob twice.
One turn already stirs 99 % of the bed; the second goes over it again from another direction.

![How to use it](renders/gearspresso_howto.gif)

**New here? Start with [docs/GETTING_STARTED.md](docs/GETTING_STARTED.md)**: what you need
(printer, filament, one pack of needles, cutters), then calibrate flow, print the 41-minute
test coupon, print the tool, fit the needles.

## Result

Planetary gears drive the needles through the coffee bed, so each one traces a spirograph
curve (hypotrochoid). I modelled that kinematics exactly and measured the coverage of a leading commercial
spirographic tool ("the benchmark") from its maker's own published simulation images. Then I optimized the gear train and needle layout
under print-in-place constraints.

| Carrier turns | **Gearspresso (revision 7)** | Revision 6 | Commercial benchmark (its published sim) |
|---|---|---|---|
| 1 | **99.2 %** | 99.3 % | 90.3 % |
| 2 | **99.9 %** | 99.98 % | 98.9 % |
| 3 | **99.9 %** | 99.99 % | 99.9 % |
| 4 | **99.97 %** | 99.99 % | 100 % |

These numbers use the same *relative* stir width as the benchmark's sim (3.1 % of the bed diameter),
which is the strict comparison. With the benchmark's physical 1.8 mm stir width, one turn stirs 99.9 %.

### What it does with real, loose parts

The table above assumes a perfectly centred mechanism. A print-in-place tool isn't: it needs gaps to come off the bed
turning, so a needle can sit up to about 1.4 mm from where it should be from day one. Revision 7 was designed for that. This table pushes the
carrier sideways as far as the CAD lets it (0.6 mm), every gear to the end of its axle gap (another 0.6 mm) and every needle 0.2 mm off, in 64 random combinations
(`tools/lifespan.py`):

| Every part at the end of its slack | **Revision 7** | Revision 6 |
|---|---|---|
| 1 turn, average / worst case | **96.3 / 91.7 %** | 93.4 / 88.5 % |
| 2 turns, average / worst case | **98.7 / 94.7 %** | 97.6 / 93.0 % |
| 2 turns, after another 0.5 mm has worn off the axles | **97.9 %** | 96.5 % |

![Coverage vs the commercial benchmark](renders/rev7_coverage.png)

### Lifespan

The gaps are there from new; they aren't wear. How much they grow is an estimate until someone prints one and turns it a few thousand times:

* **At home (two shots a day), keep it clean and wear isn't the limit.** After five years the axles lose about 0.06 mm with clean plastic on plastic, or 0.27 mm
  if grit gets in and the wear rate is ten times higher. The teeth lose 0.015 mm at most. With everything pushed the wrong way at once, the teeth
  could start to skip after 0.22 mm: about 4 years with grit, decades without.
* **Wear hardly changes the coverage** (under a point after two turns), because the dust floor meets the spigot bore at 0.75 mm however worn the axles are.
* **The tight variant lasts longest.** Its smaller gaps leave 0.72 mm before teeth could skip instead of 0.22 mm, roughly six times the life, but only a well-tuned
  printer can print it. The loose variant has no such margin even when new, so treat it as a last resort.
* **It isn't a café tool.** At 200 shots a day it could reach that point in about two weeks with grit, or a few months without.
* **Heat, oil and drops will end it sooner than wear.** PLA softens around 55 °C and a tile floor can crack a tooth. PETG takes more heat but hasn't been tried at
  these clearances.

### More coverage, fewer turns, less work

Coverage only says that a needle went past. A second pass along the same groove mixes nothing, so
the design is also scored on **cross-stirring**: the share of the bed crossed by two passes at least 30°
apart. That stops a design from winning on concentric grooves.

| | Revision 5 | Revision 6 | **Revision 7** |
|---|---|---|---|
| Cross-stirred after 1 / 2 / 3 turns | 34 / 62 / 76 % | 48 / 78 / 88 % | **52 / 77 / 83 %** |
| Recommended use | 3 turns | 2 turns | **2 turns** |
| Needle travel through the coffee for that | 5.40 m | **4.47 m** | 5.00 m |
| Plastic around each needle hole (design rule) | 0.6 mm | 0.6 mm | **1.0 mm** |
| Longest bridge to print (between column centres) | 33.0 mm | **16.2 mm** | 17.1 mm |
| Needles | 14 | 18 | 20 |
| Print (0.2 mm layers) | 2 h 1 min, 27.9 g | 2 h 7 min, 29.0 g | 2 h 12 min, 29.6 g |

![Turns and travel](renders/rev7_turns_travel.png)

**What revision 7 costs against revision 6.** Two more needles to cut and fit, 12 % more drag per turn (about 2.0 N at the knob, if each
needle drags 0.1 N), heavier gears (estimated safety factor for a 1 m drop onto hardwood 1.42 instead of 1.61, onto tile 0.57 instead of 0.64, so it
would probably crack), and slightly less coverage close to the surface: the outermost needle now leans by 4.8°, so in the top 4 mm one turn
stirs 95 to 97 % instead of 98 to 99 %. All of this is geometry from the exact kinematics, not a test in coffee.

### How many gears and needles

**4 herringbone gears and 20 needles** (12 on gears, 8 on the carrier):

| Gear | Teeth | Meshes | Spin per turn | Needles |
|---|---|---|---|---|
| 1 | 12 | ring | −3.33 | 0 (centres the carrier) |
| 2 | 17 | ring | −2.06 | 4 (drives gear 4) |
| 3 | 17 | ring | −2.06 | 3 |
| 4 | 16 | gear 2 | **+4.25** | 5 |
| fins | n/a | carrier | +1 (circles) | 8, at radii 15.4 to 23.3 mm |

Gear 4 is driven *through* a ring gear, so it spins forwards at `1 + 52/16`. Commercial
spirographic tools use the same trick. The three gears cover the middle and cut across the circles; the
eight carrier needles ride about one stir width apart and sweep the outer bed clean in a single turn.
The two outermost ones lean outwards, by 1.7° and 4.8°, so they reach the rim without thinning the wall
around their holes.

Ring gears need at least 17 teeth to hold needles with 1.0 mm of plastic around them, which is why there are two of those now.
A search over needle count showed that with these walls and moderately loose parts (carrier 0.4 mm off instead of 0.6), 18 needles reach about 96 to 97 % in one turn and 20 reach 97 to 98 %.

## The model

![Top](renders/rev7_iso_top.png) ![Underside with the dust floor](renders/rev7_iso_bottom.png)

Built in [SolidCraft](https://solidcraft.io/) over its MCP server: involute profiles as
spline/arc sketches, swept with twist and mirrored into herringbones. SolidCraft reports
**0 interferences**. Overall size is 68 × 68 × 27 mm and about 30 g of PLA.

**Tuned for budget printers (Creality Ender 3 V3 SE class).** Every mesh has 0.40 mm of
clearance and every other gap is 0.5 mm or more, with 45° first-layer relief against elephant's
foot. A layer-by-layer check grows every wall by budget-printer error (0.15 mm per side, plus
0.25 mm on the first layer): nothing fuses at 0.2 mm or 0.16 mm layers, with or without
elephant-foot compensation. Slicer settings are in [docs/MECHANISM.md](docs/MECHANISM.md#print-settings-creality-ender-3-v3-se-creality-print-orcaslicer-or-cura).

* [`cad/coupon/test_coupon.3mf`](cad/coupon/test_coupon.3mf): **print this first.** A slice of the real ring,
  a 14T gear like revision 4's needle gear, the carrier and a bridge longer than any in the tool: 41 min and 10.3 g to find out whether your printer
  can do print-in-place at these clearances, and which variant to print.
* [`cad/spirographic_wdt_51mm.3mf`](cad/spirographic_wdt_51mm.3mf): **then print this** (revision 7;
  [tight and loose variants](cad/README.md) in `cad/variants`). One plate, as-is, no supports.
  `.step` and `.sc` (editable SolidCraft design) sit next to it.
* [`cad/alternatives`](cad/alternatives): the earlier designs (original, A, B, C, revisions 4 to 6), kept for comparison.
* [`cad/needle_jig.3mf`](cad/needle_jig.3mf): cut-to-length jig for the needles.

**Needles:** 0.4 mm 3D-printer nozzle-cleaning needles. Any 30-pack in 0.4 mm works (the 80 mm
kind and the 70 mm kind with a 1.1 mm handle both have enough bare wire); don't get the 0.2 mm
version, which is 16× floppier and bends at 1/8 of the load ([why](docs/MECHANISM.md#needles)). Snip the handle off, cut the wire to length
in the jig, and push it up into its blind hole until it stops. All 20 tips end up at the same
height. Steps are in [docs/MECHANISM.md](docs/MECHANISM.md#needles).

**What holds it together:** chevron (herringbone) teeth, at a 40° helix, lock every gear vertically to the ring.
Cone-headed axles, printed inside countersunk gear bores, lock the carrier to the gears.
**Fit:** a funnel-style 3 mm spigot keys into the 51 mm basket and a 45° shoulder rests on the
rim ([where the lip is](renders/lip_detail.png)). **Underside:** a thin dust floor on the carrier closes
the bottom except for 0.75 mm rings around the gears (16 % open), so most grounds stay out of the mechanism.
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

**Revision 7 is the current design** in `cad/`. It keeps revision 6's teeth, clearances, housing, dust floor and
fins, and is built to last longer and tolerate its own gaps:

* **1.0 mm of plastic around every needle hole**, up from 0.6 mm. That's room for two full lines from a 0.4 mm nozzle instead of one and a
  bit, right where the needles are pressed in and pull sideways.
* **A layout chosen with the parts loose.** The search scored every candidate with the carrier and gears pushed to the end of their gaps, at four depths,
  instead of perfectly centred.
* **Two needle gears on the ring instead of one**, so the ring gears sit more evenly around the carrier (largest gap 124° instead of 144°).

Every geometry, print and strength check was re-run on the exported revision 7 geometry, except the tooth FEA (the tooth is the same). The full table is in the
[engineering study](docs/engineering/ENGINEERING_STUDY.md#revision-7-the-current-design). Revision 7 also comes
in [tight and loose tolerance variants](cad/README.md). **Nobody has printed it yet.**

Before it, revision 6 introduced one-turn coverage, cross-stirring and the fins. Revision 4 was B plus an evenness-optimized layout, the dust floor and
the 40° herringbone, and revision 5 thickened the needle-hole walls from as little as 0.2 mm to 0.6 mm.

## Report

**The PDF still describes revision 5.** The full write-up (kinematics, metric, optimization, mechanism, limitations) is in
[docs/report/gearspresso.pdf](docs/report/gearspresso.pdf), with the LaTeX source alongside.

## Reproduce

```bash
pip install numpy scipy shapely matplotlib mcp trimesh numba
```

```bash
cd tools && GEAR_P="$(cat ../results/rev7_params.json)" python3 report.py ../results/rev7_layout.json ../renders/rev7
```

```bash
cd tools && GEAR_P="$(cat ../results/rev7_params.json)" python3 build_cad.py ../results/rev7_layout.json ../cad
```

* `tools/wdtsim.py`: kinematics, coverage and evenness simulator, mechanical feasibility.
* `tools/optimize.py`, `tools/refine.py`: the gear-train and needle-layout search.
* `tools/fastsim.py`, `tools/search6.py`, `tools/arrange_fins.py`: revision 6's fast simulator (with cross-stirring),
  layout search and fin placement. The real search outputs are in `results/rev6/search/`.
* `tools/search7.sh`: revision 7's search recipe (thicker walls, loose parts); its outputs are in `results/rev7/search/`.
* `tools/lifespan.py`: wear estimate, and how much coverage a loose or worn mechanism keeps.
* `tools/efficiency.py`: turns and needle travel to reach a given coverage, across revisions.
* `tools/gearprofile.py`: involute herringbone profiles with print-in-place clearance.
* `tools/build_cad.py`: drives SolidCraft (`uvx solidcraft mcp`) to build, check and export.
* `tools/howto/`: the three.js how-to animation and still renders, made from the CAD meshes.
* `tools/make_report.py`: writes and compiles the LaTeX report from the metrics.
* `tools/tolerance_check.py`: layer-by-layer print-in-place check against a budget-printer error model.
* `tools/build_jig.py`: builds the needle cut-to-length jig in SolidCraft.
* `tools/verify_design.py`: runs every layer, wall, needle-hole wall, underside, overhang, slicer and strength check on a built design
  (run `tools/captivity_check.py` first).
* `tools/hole_walls.py`: measures the plastic around every needle hole against the layout rule.

## Status

Revision 7. Simulated and CAD-verified, not yet printed. The clearances target budget printers.
My estimate (judgement, in the report) is a 60–70 % chance that a first print on a tuned
printer works after a break-in twist, which is why the coupon exists.

Known open issues, with numbers in the [engineering study](docs/engineering/ENGINEERING_STUDY.md):

* **Drops onto tile or stone** can still crack gear teeth: safety factor 0.64 at 1 m (hardwood: 1.61),
  on conservative solid masses.
* **Coffee fines** still get through the dust floor's narrow rings. The teeth crush stray grains and
  fines fall back out, but oil and fines build up, so rinse it now and then
  ([cleaning](docs/MECHANISM.md#coffee-grounds-and-cleaning)).
* **Needle retention** is a press fit that hasn't been measured; CA glue is the fallback.
* **The leaning needle hole** is new and untested: it leans only 1.8°, but push that needle in along the lean,
  not straight up.
* **Coverage is geometry.** Whether two turns really mix as well as revision 5's three needs a print and coffee.

If your first print binds or rattles, change `backlash` in `tools/build_cad.py` and rebuild. The
first-spin and tuning notes are in [docs/MECHANISM.md](docs/MECHANISM.md).
