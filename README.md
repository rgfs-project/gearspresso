# Gearspresso

**A print-in-place spirographic WDT tool for 51 mm portafilters.** It comes off the printer
in one piece and already spins. Push in 18 needles, drop it on the basket, turn the knob twice.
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

| Carrier turns | **Gearspresso (revision 6)** | Revision 5 | Commercial benchmark (its published sim) |
|---|---|---|---|
| 1 | **99.3 %** | 93.6 % | 90.3 % |
| 2 | **99.98 %** | 98.5 % | 98.9 % |
| 3 | **99.99 %** | 99.0 % | 99.9 % |
| 4 | **99.99 %** | 98.9 % | 100 % |

These numbers use the same *relative* stir width as the benchmark's sim (3.1 % of the bed diameter),
which is the strict comparison. With the benchmark's physical 1.8 mm stir width, one turn stirs 99.8 %
and two turns 100 %.

![Coverage vs the commercial benchmark](renders/rev6_coverage.png)

### More coverage, fewer turns, less work

Coverage only says that a needle went past. A second pass along the same groove mixes nothing, so
revision 6 is also scored on **cross-stirring**: the share of the bed crossed by two passes at least 30°
apart. That stops a design from winning on concentric grooves.

| | Revision 5 | **Revision 6** |
|---|---|---|
| Turns to stir 98.5 % / 99 % of the bed | 2.2 / 3 or more (it levels off at 99 %) | **1 / 1** |
| Cross-stirred after 1 / 2 / 3 turns | 34 / 62 / 76 % | **48 / 78 / 88 %** |
| Recommended use | 3 turns | **2 turns** |
| Needle travel through the coffee for that | 5.40 m | **4.47 m** (−17 %) |
| Needle travel to reach 98.5 % stirred | 4.00 m | **2.19 m** (−45 %) |
| Longest bridge to print (between column centres) | 33.0 mm | **16.2 mm** |
| Needles | 14 | 18 |
| Print (0.2 mm layers) | 2 h 1 min, 27.9 g | 2 h 7 min, 29.0 g |

![Turns and travel](renders/rev6_turns_travel.png)

**What it costs.** Four more needles to cut and fit, about a gram more plastic, and 24 % more drag *per turn* (about 1.8 N at the knob
instead of 1.4 N, if each needle drags 0.1 N). It needs a third fewer turns, so the total work is lower. The
stirring density is a little less even than revision 5's: coefficient of variation 0.115 against 0.090, rim
0.91× the mean, centre 1.30×. One turn covers the bed but doesn't cross-stir it, which is why the
recommendation is two. All of this is geometry from the exact kinematics, not a test in coffee.

### How many gears and needles

**4 herringbone gears and 18 needles** (10 on gears, 8 on the carrier):

| Gear | Teeth | Meshes | Spin per turn | Needles |
|---|---|---|---|---|
| 1 | 12 | ring | −3.33 | 0 (centres the carrier) |
| 2 | 12 | ring | −3.33 | 0 (centres the carrier) |
| 3 | 17 | ring | −2.06 | 6 (drives gear 4) |
| 4 | 15 | gear 3 | **+4.47** | 4 |
| fins | n/a | carrier | +1 (circles) | 8, at radii 14.4 to 23.3 mm |

Gear 4 is driven *through* a ring gear, so it spins forwards at `1 + 52/15`. Commercial
spirographic tools use the same trick. The two gears cover the middle and cut across the circles; the
eight carrier needles ride about one stir width apart and sweep the outer bed clean in a single turn.
The outermost one leans outwards by 1.8°, so it reaches the rim without thinning the wall
around its hole.

A search over needle count and gear train showed where the gains are: the best 14-needle layouts stop at
about 95 % after one turn, 16 needles reach 98 %, 18 reach 99 %, and 20 add nothing. A fourth ring
gear doesn't help either.

## The model

![Top](renders/rev6_iso_top.png) ![Underside with the dust floor](renders/rev6_iso_bottom.png)

Built in [SolidCraft](https://solidcraft.io/) over its MCP server: involute profiles as
spline/arc sketches, swept with twist and mirrored into herringbones. SolidCraft reports
**0 interferences**. Overall size is 68 × 68 × 27 mm and about 29 g of PLA.

**Tuned for budget printers (Creality Ender 3 V3 SE class).** Every mesh has 0.40 mm of
clearance and every other gap is 0.5 mm or more, with 45° first-layer relief against elephant's
foot. A layer-by-layer check grows every wall by budget-printer error (0.15 mm per side, plus
0.25 mm on the first layer): nothing fuses at 0.2 mm or 0.16 mm layers, with or without
elephant-foot compensation. Slicer settings are in [docs/MECHANISM.md](docs/MECHANISM.md#print-settings-creality-ender-3-v3-se-creality-print-orcaslicer-or-cura).

* [`cad/coupon/test_coupon.3mf`](cad/coupon/test_coupon.3mf): **print this first.** A slice of the real ring,
  a 14T gear like revision 4's needle gear, the carrier and a bridge longer than any in the tool: 41 min and 10.3 g to find out whether your printer
  can do print-in-place at these clearances, and which variant to print.
* [`cad/spirographic_wdt_51mm.3mf`](cad/spirographic_wdt_51mm.3mf): **then print this** (revision 6;
  [tight and loose variants](cad/README.md) in `cad/variants`). One plate, as-is, no supports.
  `.step` and `.sc` (editable SolidCraft design) sit next to it.
* [`cad/alternatives`](cad/alternatives): the earlier designs (original, A, B, C, revisions 4 and 5), kept for comparison.
* [`cad/needle_jig.3mf`](cad/needle_jig.3mf): cut-to-length jig for the needles.

**Needles:** 0.4 mm 3D-printer nozzle-cleaning needles. Any 30-pack in 0.4 mm works (the 80 mm
kind and the 70 mm kind with a 1.1 mm handle both have enough bare wire); don't get the 0.2 mm
version, which is 16× floppier and bends at 1/8 of the load ([why](docs/MECHANISM.md#needles)). Snip the handle off, cut the wire to length
in the jig, and push it up into its blind hole until it stops. All 18 tips end up at the same
height. Steps are in [docs/MECHANISM.md](docs/MECHANISM.md#needles).

**What holds it together:** chevron (herringbone) teeth, at a 40° helix, lock every gear vertically to the ring.
Cone-headed axles, printed inside countersunk gear bores, lock the carrier to the gears.
**Fit:** a funnel-style 3 mm spigot keys into the 51 mm basket and a 45° shoulder rests on the
rim ([where the lip is](renders/lip_detail.png)). **Underside:** a thin dust floor on the carrier closes
the bottom except for 0.75 mm rings around the gears (15 % open), so most grounds stay out of the mechanism.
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

**Revision 6 is the current design** in `cad/`. It keeps revision 5's tooth form, clearances,
dust floor, housing and 0.6 mm needle-hole rule, and changes the gear sizes, the needles and the carrier:

* **18 needles in a new layout**, found with a faster simulator and a search that rewards one-turn coverage
  and cross-stirring.
* **Fins instead of posts.** The carrier needles sit in three walls, 3 mm thick, that run from the bed to the
  web. No slender column is left for the nozzle to knock over, and the longest bridge drops from 33.0 to
  16.2 mm.
* **A leaning rim needle** wins back the rim that revision 5 gave up for its thicker hole walls.
* **Drop resistance is about the same.** On solid-model masses the 1 m safety factors go from 1.46 / 0.58 to
  1.61 / 0.64 (hardwood / stone), but the thin fins print almost solid, so the printed moving parts are about 8 %
  heavier than revision 5's, which cancels it.

Every geometry, print and strength check was re-run on the exported revision 6 geometry. The full table is in the
[engineering study](docs/engineering/ENGINEERING_STUDY.md#revision-6-the-current-design). Revision 6 also comes
in [tight and loose tolerance variants](cad/README.md).

Before it, revision 4 was B plus an evenness-optimized layout, the dust floor and the 40° herringbone. Revision 5
thickened its needle-hole walls from as little as 0.2 mm to 0.6 mm, which took a 17T needle gear and cost it
the outermost 0.15 mm of the bed.

## Report

**The PDF still describes revision 5.** The full write-up (kinematics, metric, optimization, mechanism, limitations) is in
[docs/report/gearspresso.pdf](docs/report/gearspresso.pdf), with the LaTeX source alongside.

## Reproduce

```bash
pip install numpy scipy shapely matplotlib mcp trimesh numba
```

```bash
cd tools && python3 report.py ../results/rev6_layout.json ../renders/rev6
```

```bash
cd tools && GEAR_P="$(cat ../results/rev6_params.json)" python3 build_cad.py ../results/rev6_layout.json ../cad
```

* `tools/wdtsim.py`: kinematics, coverage and evenness simulator, mechanical feasibility.
* `tools/optimize.py`, `tools/refine.py`: the gear-train and needle-layout search.
* `tools/fastsim.py`, `tools/search6.py`, `tools/arrange_fins.py`: revision 6's fast simulator (with cross-stirring),
  layout search and fin placement. The real search outputs are in `results/rev6/search/`.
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

Revision 6. Simulated and CAD-verified, not yet printed. The clearances target budget printers.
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
