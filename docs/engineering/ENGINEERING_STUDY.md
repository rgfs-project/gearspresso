# Gearspresso engineering study

This study has five deliverables: a CAD audit, kinematic simulation, mechanical calculations,
a manufacturing assessment and an optimization study. Everything here comes from CAD,
calculation and simulation. Nothing has been printed or physically tested yet; the table at
the end says what software can and can't establish.

Every number is produced by a script in `tools/` and saved in `results/`, so it can be
re-run. Figures are in this folder.

**Summary of findings**

| # | Finding | Severity | Status |
|---|---|---|---|
| 1 | Sharp tooth roots in the CAD are a stress singularity (FEA never converges) | High | Fixed in Alternative B (0.3 mm root fillet) |
| 2 | Earlier tooth safety factors (Lewis formula) were about 3× too optimistic | High | Corrected everywhere using the FEA coefficient |
| 3 | A ring at r ≈ 13.6 mm goes unstirred if a real needle stirs a band narrower than about 1.2 mm | High | Fixed in Alternatives A and B (robust re-optimization) |
| 4 | A 1 m drop onto a hard floor can crack ring-gear teeth (worst orientation) | Medium | Improved in B (hardwood 0.86 → 1.44). Stone stays below 1 for any PLA design this size. |
| 9 | B's first build had silently lost all its gear teeth: SolidCraft's twisted sweep degenerates on small fillet arcs | High (build) | Fixed: fillets are now fit-point splines, and the builder checks every gear's volume |
| 5 | The knob is 5 mm off centre, so it needs a high finger force (about 6 N) | Medium | B moves it to r = 20 mm (about 1.6 N) |
| 6 | The slicer flags long bridges (27 mm) on slender columns and small post feet | Medium | B: offset post necks give bigger feet; the bridges are within Ender range |
| 7 | The carrier has 2 unconstrained in-plane DOF, bounded only by gear tooth contact (≤ 0.61 mm) | Low | Accepted. Needles stay collision-free, and pattern error is ≤ 0.6 mm |
| 8 | Pointed tooth tips lose about 0.2 mm when printed. Gear 2 → Gear 4 transverse contact ratio is 0.98 | Low | The herringbone overlap brings the total to 1.53 |

---

## D1 CAD audit (`tools/cad_audit.py` → `results/cad_audit.json`)

![Annotated section](annotated_section.png)

* **Integrity.** All 6 parts are watertight and closed. Every part starts on the bed, so it's
  one print with every part touching the build plate.
* **Interference and clearance.** SolidCraft reports 0 interferences. Exact-face minimum is 0.35 mm,
  on the slanted herringbone flanks; within each printed layer it's 0.39 mm or more.
* **Overhangs.** No surface is steeper than 45°, apart from 0.3–0.4 mm² of tessellation noise
  where a countersink meets its bore. Every inclined face is about 45°. The only flat ceilings
  are the carrier web's bridges (704 mm²) and the 0.8 mm needle-hole roofs. **No supports are
  needed.** Web bridge spans are 5.1–27.2 mm, with 1.0 mm of air below them.
* **Wall thickness vs a 0.4 mm nozzle.** Material thinner than one extrusion line totals
  under 2.2 mm³ per part. It's slivers where the 45° tooth chamfers trim the teeth, the designed
  open needle grooves in the spigot zone, and the post feet. None of it is structural.
* **Degrees of freedom.** The planar Grübler count is 3 · 5 − 2 · 4 (axles) − 1 · 4 (meshes) = **3**.
  One is intended: turning the carrier. Every gear's spin follows from its mesh, so nothing
  free-wheels. The other **2 are carrier translations that no joint removes**: the carrier is
  centred only by the three ring gears' tooth contact, so these are bounded by backlash
  (0.41–0.61 mm, from the captivity test), not eliminated. Angular backlash is 4.2° (12T),
  3.6° (14T) and 2.5° (20T). Out of plane, every part is captive (see `results/captivity.json`).
* **Needles.** 14 needles, at least 0.55 mm from the spigot and 1.55 mm from the basket wall.
  They're **collision-free by construction**: in the carrier frame each needle stays inside
  its own gear's disc, the discs never overlap, and the posts sit outside every tip circle.

![Layout](layout_annotated.png)

## D2 Kinematic simulation (`tools/kinematics.py` → `results/kinematics.json`)

| Part | Spin vs carrier | Spin vs basket | rpm at 1 turn/s |
|---|---|---|---|
| Gear 1, Gear 2 (12T, ring) | −4.333 | −3.333 | −200 |
| Gear 3 (14T, ring) | −3.714 | −2.714 | −163 |
| Gear 4 (20T, driven by gear 2) | +2.600 | +3.600 | +216 |
| Carrier + posts | 0 | +1 | 60 |

* Mesh frequency is 52 Hz per gear at 1 turn/s. The needles sweep **1.98 m of coffee per turn**
  at 115–210 mm/s.
* **Repeat period: 105 turns.** The gear ratios (−10/3, −19/7, +18/5) only line up again
  after 105 turns, so in practice the pattern never repeats.
* Needles on different moving parts never come closer than **7.1 mm** over the full period.
* Coverage: 95 % of the bed is stirred within the first turn, and the last spot is reached at turn
  3.9. Each spot gets a median of 4.5 needle passes in 3 turns (5th percentile 1.6, 95th 7.3).

![Coverage vs turns](kin_coverage_vs_turns.png)
![Dead zones and passes](kin_dead_zones.png)
![Needle paths](kin_needle_paths.png)

**Finding 3: a dead ring in the original layout.** Gear 3's needles reach radii 14.25–23.75 mm
and Gear 4's reach 0.29–12.89 mm. The 1.36 mm ring between them is covered only by the edges
of each needle's stir band. Coverage after 6 turns, by real stir width
(`results/stir_width_sensitivity.json`):

| Stir width | 0.6 mm | 0.8 mm | 1.0 mm | 1.2 mm | 1.4 mm | 1.5 mm |
|---|---|---|---|---|---|---|
| Whole bed | 91.9 % | 96.2 % | 98.2 % | 99.2 % | 99.99 % | 100 % |
| Ring at r ≈ 13.6 mm | 0 % | 0 % | 6 % | 40 % | 99 % | 100 % |

Re-optimizing with a robustness term (6-turn coverage at a pessimistic 0.8 mm stir width)
gives a layout whose worst ring is 96 % stirred at 0.8 mm and 99 % at 1.0 mm. Headline
coverage stays at 94.8 / 99.4 / 99.95 %.

## D3 Mechanical calculations (`tools/fea_tooth.py`, `tools/strength_check.py`)

![Tooth FEA](fea_tooth.png)

**Tooth FEA.** Plane stress, scikit-fem, quadratic triangles, the real 12T profile, 1 N/mm
normal to the flank at the tip:

| Root | Peak principal stress (MPa per N/mm) | × Lewis | Converges? |
|---|---|---|---|
| Sharp (current CAD) | 16.3 → 19.9 → 26.9 → 33.4 as the mesh refines | 11.4 | **No: singular** |
| 0.2 mm radius (what a 0.4 mm nozzle leaves) | 10.4 → 11.1 | 3.8 | about 5 % creep (faceting) |
| 0.3 mm designed fillet | 8.6 → 9.5 | 3.3 | about 5 % creep (faceting) |

The Lewis formula used earlier is 2.92 MPa per N/mm. **All strength results now use the FEA
coefficient**: the as-printed 0.2 mm value for the current design, the 0.3 mm fillet value for B.

| Load case (PLA) | Original | B: Hardened |
|---|---|---|
| Knob tug, break force | 7.8 kgf (ring-gear teeth) | 13 kgf |
| 1 m drop onto hardwood, safety factor | 0.86 | 1.44 |
| 1 m drop onto stone, safety factor | 0.35 | 0.58 |
| 1000 turns, tooth fatigue safety factor | 13 | 22 |
| Post neck under a needle knock, safety factor | 2.3 | 7.9 |
| Hertz contact at the pitch point | 5 MPa (limit about 60 MPa) | same |
| Axle as a plain bearing, PV | 0.0018 MPa·m/s (limit about 0.05) | same |

* **Needles.** Drag in loose grounds is the unknown. A 0.4 mm needle stays elastic up to about
  0.57 N of drag. At 0.1 N the tip deflects 0.26 mm.
* **Operating force.** By power balance, T = drag × Σ(needle speed / ω) = drag × 315 mm. At
  0.1 N per needle the original knob, 5 mm off centre, needs **6 N** of finger force. B's knob
  at 20 mm needs **1.6 N**.
* Drops use an impact-pulse model: 1 ms half-sine on hardwood, 0.4 ms on stone. Treat these as
  ranking estimates.

## D4 Manufacturing assessment (`tools/mfg_check.py`, `tools/tolerance_check.py`)

* **Real slicer run** (PrusaSlicer 2.7 with an Ender 3 V3 SE profile, PLA, 0.2 mm, 2 walls, 15 %
  gyroid). Original: **1 h 29 min, 21.1 g, 127 layers**. B: **1 h 51 min, 24.5 g** (taller teeth). The slicer's
  stability check flags *long bridging extrusions, floating bridge anchors, low bed adhesion*
  and *loose extrusions*. These are exactly the print-in-place risk points: web bridges on slender
  columns, and small post feet. B enlarges the post feet. A brim on the housing only is
  recommended.
* **Teeth at a 0.4 mm nozzle.** The pointed tips lose about 0.2 mm when printed (12T: 0.23 mm). As
  printed, the contact ratios are 1.29–1.30 for the ring meshes and 0.98 transverse for Gear 2 →
  Gear 4. With the herringbone overlap (0.56 per helix half), that mesh totals **1.53**. Ring
  tooth tips are 0.35 mm wide and print slightly short. The rest of every tooth is 1.1–1.6 mm wide.
* **Clearances vs printer error.** Each part is sliced layer by layer and every wall grown by
  0.15 mm, plus 0.25 mm of elephant's foot on the first layer. Every design passes, with 0.09 mm
  or more of air on every layer and at least 3 empty layers vertically.
* **Hole compensation and press fit.** Needle holes are modelled at 0.8 mm, print at about
  0.5–0.6 mm, and make a push fit on 0.4 mm wire.
* **Tolerance variants of B** (`tools/variants_check.py` → `results/variants.json`, files in `cad/variants/`).
  Each is checked against the printer it targets, with elephant-foot compensation on and off:

  | Variant | For | Backlash / axle / body gap | Own printer, EF comp on | EF comp off | On a budget printer |
  |---|---|---|---|---|---|
  | Tight | ±0.10 mm XY, well tuned | 0.15 / 0.45 / 0.4 | pass (0.06 mm air) | pass | **fail**, so use Standard |
  | **Standard (B)** | ±0.15 mm, Ender 3 V3 SE class | 0.22 / 0.60 / 0.5 | pass (0.09) | pass | pass |
  | Loose | ±0.20 mm, sloppy or over-extruding | 0.27 / 0.75 / 0.6 | pass (0.08) | 0.05 mm short at the first layer | pass |

  The loose variant needs the elephant-foot compensation the print settings already call for.

## D5 Optimization study (`tools/compare_designs.py` → `results/design_comparison.json`)

![Alternatives](../../renders/alternatives_sheet.png)

The objective was coverage at 1 and 2 turns, an even bed, 4-turn completeness and robustness
at a narrow stir width, minimizing parts, material, print time and operating force. The
constraints were printable geometry (no supports, 45° rule), no interference, captivity, and
strength.

| | Original | A: Robust layout | **B: Hardened** | C: Lean (3 gears) |
|---|---|---|---|---|
| Coverage at 1 / 2 / 3 turns | 95.4 / 99.3 / 99.94 % | 94.8 / 99.4 / 99.95 % | **94.8 / 99.4 / 99.95 %** | 81.0 / 95.5 / 98.9 % |
| Worst ring at a 0.8 mm stir | 0 % | 96 % | **96 %** | 0 % |
| Evenness (CV) | 0.11 | 0.14 | 0.14 | 0.20 |
| Gears / needles / printed parts | 4 / 14 / 6 | 4 / 14 / 6 | 4 / 14 / 6 | 3 / 14 / 5 |
| Finger force (0.1 N drag) | 6.1 N | 5.5 N | **1.6 N** | 2.0 N |
| Knob tug to break | 7.8 kgf | 7.8 kgf | **13 kgf** | 7.8 kgf |
| Drop 1 m, hardwood / stone (safety factor) | 0.86 / 0.35 | 0.86 / 0.35 | **1.44 / 0.58** | 0.86 / 0.35 |
| Post neck (safety factor) | 2.3 | 2.3 | **7.9** | 2.3 |
| Print time / PLA | 1 h 29 / 21.1 g | 1 h 29 / 21.1 g | 1 h 51 / 24.5 g | 1 h 27 / 21.1 g |
| Height | 25.5 mm | 25.5 mm | 27.0 mm | 25.5 mm |
| Interferences / layer check | 0 / pass | 0 / pass | 0 / pass | 0 / pass |

* **A: Robust layout.** The same parts, with needles re-placed so no ring depends on stir width.
* **B: Hardened.** A, plus 0.3 mm root fillets, 10 mm teeth (from 7 mm), offset 3 mm post necks,
  0.5 mm thrust collars (the web rests on these, not on the spinning gear faces), and the knob
  moved to r = 20 mm.
* **C: Lean.** The forward-spinning child gear removed. It saves no print time and loses
  14 points of coverage at 1 turn. The child gear is what makes the design competitive.

**Recommendation: adopt B.** It ties A on coverage and robustness, and is better on every
strength and ergonomics metric. The cost is 1.5 mm of extra height, plus about 22 min and 3 g more
to print. B also passes the full SolidCraft captivity test: every part is captive, with 0.41–0.86 mm
of free play (`results/captivity_B.json`).

## What software can and can't establish

| Question | Established here? |
|---|---|
| Do the gears mesh? | **Yes.** 0.40 mm clearance through rotation, 0 CAD interferences |
| Do the needles follow the intended paths? | **Yes.** Exact kinematics. Collision-free by construction |
| Is there geometric interference? | **Yes.** SolidCraft exact check plus layer-by-layer printer-error model |
| Is the design printable? | **Mostly.** Slicer run, overhang and wall audit. Bridges on slender columns still need a test print |
| Will printed gears survive prolonged use? | **Estimate.** Fatigue safety factor 13–22 with FEA-based stresses. Needs a test |
| Will the needles distribute coffee evenly? | **Not conclusively.** Geometric coverage and pass counts only |
| Will it feel good to operate? | **No.** Finger force is estimated; feel needs a print |
| Will it wear out after 10,000 cycles? | **No.** Needs validated wear data and testing |
