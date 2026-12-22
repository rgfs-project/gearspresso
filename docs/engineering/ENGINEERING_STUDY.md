# Gearspresso engineering study

This study has five deliverables: a CAD audit, kinematic simulation, mechanical calculations,
a manufacturing assessment and an optimization study. Everything here comes from CAD,
calculation and simulation. Nothing has been printed or physically tested yet; the table at
the end says what software can and can't establish.

Every number is produced by a script in `tools/` and saved in `results/`, so it can be
re-run. Figures are in this folder. **Revision 7 is the current design**: its
[own section](#revision-7-the-current-design) explains the redesign and re-runs every check on it
(`tools/verify_design.py`, `results/rev7/`). D1 and D2 describe revision 5, and D3 and D4 compare the original
layout with B and revision 4; they're kept because the methods and most findings carry over.

**Summary of findings**

| # | Finding | Severity | Status |
|---|---|---|---|
| 1 | Sharp tooth roots in the CAD are a stress singularity (FEA never converges) | High | Fixed in Alternative B (0.3 mm root fillet) |
| 2 | Earlier tooth safety factors (Lewis formula) were about 3× too optimistic | High | Corrected everywhere using the FEA coefficient |
| 3 | A ring at r ≈ 13.6 mm goes unstirred if a real needle stirs a band narrower than about 1.2 mm | High | Fixed in Alternatives A and B (robust re-optimization) |
| 4 | A 1 m drop onto a hard floor can crack gear teeth (worst orientation) | Medium | 40° helix since revision 4: hardwood 1.66, stone 0.66; revision 5's heavier gears 1.46 / 0.58; revision 6 1.61 / 0.64, no real gain once printed (B corrected: 1.14 / 0.46). **Still open on stone** |
| 9 | B's first build had silently lost all its gear teeth: SolidCraft's twisted sweep degenerates on small fillet arcs | High (build) | Fixed: fillets are now fit-point splines, and the builder checks every gear's volume |
| 5 | The knob is 5 mm off centre, so it needs a high finger force (about 6 N) | Medium | B moves it to r = 20 mm (about 1.6 N) |
| 6 | The slicer flags long bridges (27 mm in the original; 30.3 mm in revision 4; 33.0 mm, the longest web bridge, in revision 5) on slender columns and small post feet | Medium | **Fixed in revision 6**: the longest bridge is 16.2 mm between column centres and the slender posts are gone. The coupon's 31.6 mm bridge is now the harder test |
| 7 | The carrier has 2 unconstrained in-plane DOF, bounded only by gear tooth contact (≤ 0.61 mm) | Low | Accepted. Needles stay collision-free, and pattern error is ≤ 0.6 mm |
| 8 | Pointed tooth tips lose about 0.2 mm when printed. Gear 2 → Gear 4 transverse contact ratio is 0.98 | Low | The herringbone overlap brings the total to 1.53 in the original (30° helix) and 2.0 in revision 4 (40° helix) |
| 10 | Housing wall 0.8 mm up to z = 6 mm, about 0.57 mm across the slanted shoulder (found by human review, missed by every automated check) | High | Fixed in revision 3 in all layouts: bore straight through the shoulder, 1 mm fillet. Thinnest wall above the lip now 1.06 mm, 2.3 mm by z = 4.5. Wall thickness is now measured (`tools/wall_profile.py`) |
| 11 | Open underside: about 80 % of the bed-level area is open, so coffee fines reach every moving part | Medium | **Fixed in revision 4**: carrier dust floor, 16 % open (16.5 % in revision 5) |
| 12 | Needle retention is an unmeasured press fit | Low | Open. Pull-out test on the coupon; CA glue fallback |
| 13 | The robust layout is less even (CV 0.138 vs 0.109) | Low | **Fixed in revision 5**: CV 0.090, the most even layout so far (revision 4: 0.119). A CV of 0.104 was reached first in revision 4, but only with 14T needles in holes that broke out of the gear (finding 15) |
| 15 | The 14T gear's six needle holes were open grooves over their lowest 3–4.5 mm in every design up to revision 3 (the spigot zone trims the gear body to 5.0 mm, the holes reached 5.15 mm). Found by the new needle-hole closure check | High | **Fixed in revision 4**: the layout search checks hole walls against the trimmed body; 14T needles at 4.15–4.3 mm, post needles may sit 0.3 mm outward in their posts, 0.4 mm clearance to the spigot bore; coverage re-optimized (100 % at 3 turns). The coupon's needle hole had the same fault and now uses the 14T gear |
| 14 | The drop model used the original's part masses for every design and checked only the ring meshes | High (analysis) | Fixed: masses come from each design's own bodies, and the child gear's mesh is a second load path. B's 1 m SFs corrected to 1.14 / 0.46 (were 1.44 / 0.58) |
| 16 | Needle holes too close to the edge: in revision 4, 8 of 14 holes had under 0.8 mm (two perimeters) of wall to the outside of the part. The six 14T holes had 0.20 mm at the bed (the 45° first-layer relief cuts into it) and 0.90 mm above the spigot zone; one 20T hole 0.25 / 0.45 mm; one carrier post 0.30 mm at the bed. The layout search only asked for 0.4–0.45 mm, and the 14T gear could not do better (1.75 mm band between countersink and spigot trim for a 0.8 mm hole). Found by human review of the CAD; measured by `tools/hole_walls.py` | Medium (print) | **Fixed in revision 5**: the layout rule is now a 0.6 mm wall (0.8 mm capped coverage at 97.1 %; 0.6 mm was the chosen compromise), which needs a 15T+ needle gear: 17T needle gear, 15T idler, fifth post. Every hole keeps ≥ 0.60 mm from z = 1 mm up (0.40 mm inside the first-layer relief); `verify_design.py` now runs the check. Cost: rim coverage tops out at 99.0 % (finding 17) |
| 17 | Revision 5's needles reach only r = 23.1 mm, so with the relative stir dot the outermost 0.15 mm of the bed is never stirred (coverage 93.6 / 98.5 / 99.0 % after 1/2/3 turns, half a point below the benchmark from turn 2) | Low–Medium | **Fixed in revision 6**: the outermost carrier needle leans outwards by 1.8° from a hole mouth at r = 23.1 mm, so it runs at 23.3 mm or further once it's 6.5 mm below the mouth. Coverage 99.3 / 99.98 / 99.99 % |
| 18 | Coverage alone rewards concentric grooves: a needle circling in its own track raises nothing but the pass count. Revision 5 had crossed only 62 % of the bed from two directions after two turns, 76 % after three | Medium | **Improved in revision 6**: "cross-stirred" (two passes at least 30° apart) is now measured and is a floor in the layout search. 78 % after two turns, 88 % after three |
| 19 | Needle holes were still close to the edges of small parts: 0.6 mm of plastic is one line and a bit from a 0.4 mm nozzle. Found by human review | Medium (print, life) | **Fixed in revision 7**: 1.0 mm rule, thinnest 1.00 mm from z = 1 mm up |
| 20 | Coverage was only ever scored on a perfectly centred mechanism, but the print clearances let a needle sit up to about 1.4 mm off. Revision 6's 99 % after one turn becomes 93.4 % on average with the parts loose | Medium | **Improved in revision 7**: the search scores loose parts; 96.3 % after one turn, 98.7 % after two |
| 21 | Life of the clearances was unknown | Medium | **Estimated in revision 7** (`tools/lifespan.py`): at home about 4 years with grit and decades without before teeth could skip, too little for a café. Needs a cycled print |

---

## D1 CAD audit, revision 5 (`tools/cad_audit.py` → `results/cad_audit.json`)

![Annotated section](annotated_section.png)

*The annotated renders in this study are SolidCraft renders of revision 4; revision 5 has the same construction with a 15T and a 17T gear (layout below).*

* **Integrity.** All 6 parts are watertight and closed. Every part starts on the bed, so it's
  one print with every part touching the build plate.
* **Interference and clearance.** SolidCraft reports 0 interferences. The mesh clearance is 0.39 mm
  or more within each printed layer (`results/variants.json`, standard), which is what the slicer
  sees. Across the slanted 40° tooth faces it is about 0.40 · cos 40° ≈ 0.31 mm in 3D.
* **Overhangs.** Nothing is steeper than 60°. Between 47° and 60° there is 0.31 mm² in total
  (at most 0.11 mm² on one part): tessellation slivers on the helical tooth tips. Every other
  inclined face is about 45°. The only flat ceilings are the carrier web's bridges (647 mm²), the
  gears' 0.8 mm needle-hole roofs and the tooth-step ceilings at z = 7.5 mm (2–6 mm² per gear).
  **No supports are needed.** Web bridge spans are 5.7–33.0 mm, with 1.0 mm of air below them.
  The 33.0 mm bridge is longer than the coupon's 31.6 mm test bridge (revision 4's longest was 30.3 mm).
* **Wall thickness vs a 0.4 mm nozzle.** Material thinner than one extrusion line totals
  under 2.5 mm³ per part (Housing 2.45, Carrier 0.23, gears 0.25–0.34). It's slivers where the
  45° tooth chamfers trim the teeth, the first-layer relief chamfers and the post feet. The
  carrier's thin spot at z = 0.1 mm beside the outermost post is that post's first-layer relief;
  its needle hole keeps 0.5 mm at the bed and 1.0 mm from z = 1 mm up (finding 16).
* **Degrees of freedom.** The planar Grübler count is 3 · 5 − 2 · 4 (axles) − 1 · 4 (meshes) = **3**.
  One is intended: turning the carrier. Every gear's spin follows from its mesh, so nothing
  free-wheels. The other **2 are carrier translations that no joint removes**: the carrier is
  centred only by the three ring gears' tooth contact, so these are bounded by backlash
  (0.41 mm in x, 0.61 mm in y, from the captivity test), not eliminated. Angular backlash is 4.2° (12T),
  3.4° (15T), 3.0° (17T) and 2.5° (20T). Out of plane, every part is captive (see `results/captivity.json`).
* **Needles.** 14 needles, at least 1.2 mm from the spigot bore and 2.2 mm from the basket wall
  (the outermost post needle, r = 23.1 mm). They're **collision-free by construction**:
  in the carrier frame each needle stays inside its own gear's disc, the discs never overlap, and the
  posts sit outside every tip circle. Every hole keeps at least 0.6 mm of plastic from z = 1 mm up
  (`tools/hole_walls.py`, finding 16).

![Layout](layout_annotated.png)

## D2 Kinematic simulation, revision 5 (`tools/kinematics.py` → `results/kinematics.json`)

| Part | Spin vs carrier | Spin vs basket | rpm at 1 turn/s |
|---|---|---|---|
| Gear 1 (12T, ring) | −4.333 | −3.333 | −200 |
| Gear 2 (15T, ring) | −3.467 | −2.467 | −148 |
| Gear 3 (17T, ring) | −3.059 | −2.059 | −124 |
| Gear 4 (20T, driven by gear 2) | +2.600 | +3.600 | +216 |
| Carrier + posts | 0 | +1 | 60 |

* Mesh frequency is 52 Hz per gear at 1 turn/s. The needles sweep **1.80 m of coffee per turn**
  at 106–172 mm/s (mean speed per needle).
* **Repeat period: 255 turns.** The gear ratios (−10/3, −37/15, −35/17, +18/5) only line up again
  after 255 turns, so in practice the pattern never repeats.
* Needles on different moving parts never come closer than **7.39 mm** over the full period
  (post 4 and a 17T needle; revision 4: 6.57 mm, the original: 7.06 mm).
* Coverage: 93.6 % of the bed is stirred within the first turn, 98.5 % by turn 2 and 99.0 % by
  turn 3, where it levels off: the needles reach only 23.1 mm, so with the relative stir dot the
  outermost 0.15 mm of the bed (about 17 mm²) is never stirred. Everything inside it is stirred by
  turn 5.9. With the benchmark's physical 1.8 mm stir width, 98.0 % in one turn and 100 % by turn 3.
  Each spot gets a median of 4.1 needle passes in 3 turns (5th percentile 1.7, 95th 6.5).
* Reach: Gear 3's (17T) needles cover radii 12.53–22.47 mm, Gear 4's 0.65–11.85 mm and the post
  needles 16.79–23.10 mm. The rings between them overlap. Only a 0.5 mm spot at the very centre
  depends on the stir width: at a 0.8 mm stir band it is 28 % stirred.

![Coverage vs turns](kin_coverage_vs_turns.png)
![Dead zones and passes](kin_dead_zones.png)
![Needle paths](kin_needle_paths.png)

**Finding 3: a dead ring in the original layout.** In the original layout (revision 1), Gear 3's needles reach radii 14.25–23.75 mm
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
| Sharp (original CAD) | 16.3 → 19.9 → 26.9 → 33.4 as the mesh refines | 11.4 | **No: singular** |
| 0.2 mm radius (what a 0.4 mm nozzle leaves) | 10.4 → 11.1 | 3.8 | about 5 % creep (faceting) |
| 0.3 mm designed fillet | 8.6 → 9.5 | 3.3 | about 5 % creep (faceting) |

The Lewis formula used earlier is 2.92 MPa per N/mm. **All strength results now use the FEA
coefficient**: the as-printed 0.2 mm value for the original, the 0.3 mm fillet value for B and revision 4.

| Load case (PLA) | Original | B: Hardened | Revision 4 | **Revision 5** |
|---|---|---|---|---|
| Knob tug, break force | 7.8 kgf (ring-gear teeth) | 13.0 kgf | 18.9 kgf | **18.9 kgf** |
| 1 m drop onto hardwood, safety factor (weaker load path) | 0.85 | 1.14 | 1.66 | **1.46** |
| 1 m drop onto stone, safety factor (weaker load path) | 0.34 | 0.46 | 0.66 | **0.58** |
| 1000 turns, tooth fatigue safety factor | 13 | 22 | 22 | **22** |
| Post neck under a needle knock, safety factor | 2.3 | 7.9 | 7.9 | **7.9** |
| Hertz contact at the pitch point | 5 MPa (limit about 60 MPa) | 4.2 MPa (wider teeth) | 4.2 MPa | 4.2 MPa |
| Axle as a plain bearing, PV | 0.0018 MPa·m/s (limit about 0.05) | same | 0.0018 MPa·m/s | 0.0018 MPa·m/s |

Drop safety factors use the corrected two-path model (each design's own masses; the ring meshes and
the child gear's mesh, whichever is weaker). Revision 3 of this study listed 0.86 / 0.35 (original)
and 1.44 / 0.58 (B) from the old one-path model with the original's masses.

* **Needles.** Drag in loose grounds is the unknown. A 0.4 mm needle stays elastic up to about
  0.57 N of drag. At 0.1 N the tip deflects 0.26 mm.
* **Operating force.** By power balance, T = drag × Σ(needle speed / ω): Σ = 315 mm for the
  original, 302 mm for revision 4 and 286 mm for revision 5. At 0.1 N per needle the original knob, 5 mm off centre, needs
  **6 N** of finger force; B's knob at 20 mm needs **1.6 N**, revision 4's **1.5 N** and revision 5's **1.4 N**.
* Drops use an impact-pulse model: 1 ms half-sine on hardwood, 0.4 ms on stone. Treat these as
  ranking estimates.

## D4 Manufacturing assessment (`tools/mfg_check.py`, `tools/tolerance_check.py`)

* **Real slicer run** (PrusaSlicer 2.7 with an Ender 3 V3 SE profile, PLA, 0.2 mm, 2 walls, 15 %
  gyroid). Original: **1 h 29 min, 22.4 g, 127 layers**. B: **1 h 52 min, 25.7 g** (taller teeth). The slicer's
  stability check flags *long bridging extrusions, floating bridge anchors, low bed adhesion*
  and *loose extrusions*. These are exactly the print-in-place risk points: web bridges on slender
  columns, and small post feet. B enlarges the post feet. A brim on the housing only is
  recommended.
* **Teeth at a 0.4 mm nozzle.** The pointed tips lose about 0.2 mm when printed (12T: 0.23 mm). As
  printed, the contact ratios are 1.29–1.30 for the ring meshes and 0.98 transverse for Gear 2 →
  Gear 4. With the herringbone overlap (0.56 per helix half at 30°), that mesh totals **1.53** in the original.
  Revision 4's 40° helix and 10 mm face give 1.02 per half, so the same mesh totals **2.0** (ring meshes 1.29 / 1.30 as printed). Ring
  tooth tips are 0.35 mm wide and print slightly short. The rest of every tooth is 1.1–1.6 mm wide.
* **Clearances vs printer error.** Each part is sliced layer by layer and every wall grown by
  0.15 mm, plus 0.25 mm of elephant's foot on the first layer. Every design passes, with 0.09 mm
  or more of air on every layer. The smallest vertical gap is 2 layers (0.5–0.6 mm): parallel 45° faces,
  and B's thrust collars under the bridged web (the bridge-sag risk below). An earlier version of this
  study said 3 layers; that was wrong.
* **Hole compensation and press fit.** Needle holes are modelled at 0.8 mm, print at about
  0.5–0.6 mm, and make a push fit on 0.4 mm wire.
* **Tolerance variants of revision 5** (`tools/variants_check.py` → `results/variants.json`, files in `cad/variants/`).
  Each is checked against the printer it targets, with elephant-foot compensation on and off:

  | Variant | For | Backlash per flank / axle / body gap / spigot gap (mm) | Own printer, EF comp on | EF comp off | On a budget printer | Slicer | Contact ratio, 12T–ring as printed |
  |---|---|---|---|---|---|---|---|
  | Tight | ±0.10 mm XY, well tuned | 0.15 / 0.45 / 0.4 / 0.4 | pass (0.065 mm air) | pass (0.065 mm air) | **fail** (-0.035) | 1h 56m 40s, 28.07 g | 1.46 |
  | **Standard (main file)** | ±0.15 mm, Ender 3 V3 SE class | 0.22 / 0.60 / 0.5 / 0.4 | pass (0.091 mm air) | pass (0.091 mm air) | pass (0.091 mm air) | 2h 0m 49s, 27.88 g | 1.29 |
  | Loose | ±0.20 mm, sloppy or over-extruding | 0.27 / 0.75 / 0.6 / 0.5 | pass (0.081 mm air) | **fail** (-0.101) | pass (0.099 mm air) | 2h 2m 26s, 28.16 g | 1.19 |

  The slicer's weights put loose (28.16 g) above tight (28.07 g) and standard (27.88 g), unlike
  revision 4. The geometry is in the expected order (CAD volume: tight 33,992, standard 33,331,
  loose 32,728 mm³); the slicer lays more perimeter and infill moves into loose's wider gaps, so the
  filament figure reverses. It is a slicer artifact, 0.3 g across the three.

  Tight is for accurate printers only (it fails on a budget printer by design). Loose needs the
  elephant-foot compensation the print settings already call for.

## D5 Optimization study (`tools/compare_designs.py` → `results/design_comparison.json`)

![Alternatives](../../renders/alternatives_sheet.png)

The objective was coverage at 1 and 2 turns, an even bed, 4-turn completeness and robustness
at a narrow stir width, minimizing parts, material, print time and operating force. The
constraints were printable geometry (no supports, 45° rule), no interference, captivity, and
strength.

| | Original | A: Robust layout | B: Hardened | C: Lean (3 gears) | Rev 4 | **Rev 5 (current)** |
|---|---|---|---|---|---|---|
| Coverage at 1 / 2 / 3 turns | 95.4 / 99.3 / 99.94 % | 94.8 / 99.4 / 99.95 % | 94.8 / 99.4 / 99.95 % | 81.0 / 95.5 / 98.88 % | 94.7 / 99.9 / 100.00 % | **93.6 / 98.5 / 98.96 %** |
| Worst interior ring at a 0.8 mm stir | 0 % | 97 % | 97 % | 0 % | 99 % | **99 %** (28 % for the 0.5 mm centre spot) |
| Evenness (CV) | 0.109 | 0.138 | 0.138 | 0.200 | 0.119 | **0.090** |
| Gears / needles / printed parts | 4 / 14 / 6 | 4 / 14 / 6 | 4 / 14 / 6 | 3 / 14 / 5 | 4 / 14 / 6 | **4 / 14 / 6** |
| Torque at 0.1 N drag per needle | 31.5 N·mm | 31.4 N·mm | 31.4 N·mm | 24.4 N·mm | 30.2 N·mm | **28.6 N·mm** |
| Knob radius | 5.1 mm | 5.7 mm | 20.0 mm | 12.5 mm | 20.0 mm | **20.0 mm** |
| Finger force = torque / knob radius | 6.1 N | 5.5 N | 1.6 N | 2.0 N | 1.5 N | **1.4 N** |
| Knob tug to break | 7.8 kgf | 7.8 kgf | 13.0 kgf | 7.8 kgf | 18.9 kgf | **18.9 kgf** |
| Drop 1 m, hardwood / stone (SF, weaker path) | 0.85 / 0.34 | 0.85 / 0.34 | 1.14 / 0.46 | 0.74 / 0.3 | 1.66 / 0.66 | **1.46 / 0.58** |
| Post neck (safety factor) | 2.3 | 2.3 | 7.9 | 2.3 | 7.9 | **7.9** |
| Thinnest housing wall above the 0.8 mm lip | 1.06 mm | 1.06 mm | 1.06 mm | 1.06 mm | 1.06 mm | **1.06 mm** |
| Print time / PLA | 1 h 29 / 22.4 g | 1 h 29 / 22.4 g | 1 h 52 / 25.7 g | 1 h 28 / 22.3 g | 1 h 56 / 27.1 g | **2 h 01 / 27.9 g** |
| Height | 25.5 mm | 25.5 mm | 27.0 mm | 25.5 mm | 27.0 mm | **27.0 mm** |
| Interferences / layer check | 0 / pass | 0 / pass | 0 / pass | 0 / pass | 0 / pass | **0 / pass** |

Only revisions 4 and 5 have closed needle holes, and only revision 5 meets the 0.6 mm wall rule; the other designs' coverage assumes needles in holes that break out of the gear, so it is optimistic. The alternatives' rows are from their last full run (their exported bodies are not committed). Every design carries the revision 3 housing wall, and every drop figure uses the corrected two-path model.

* **A: Robust layout.** The same parts, with needles re-placed so no ring depends on stir width.
* **B: Hardened.** A, plus 0.3 mm root fillets, 10 mm teeth (from 7 mm), offset 3 mm post necks,
  0.5 mm thrust collars (the web rests on these, not on the spinning gear faces), and the knob
  moved to r = 20 mm.
* **C: Lean.** The forward-spinning child gear removed. It saves no print time and loses
  14 points of coverage at 1 turn. The child gear is what makes the design competitive.

Torque is the fair comparison of the gear trains: it's about the same for the original, A and B.
Finger force divides it by the knob radius, so B's 1.6 N is mostly its knob moving out to r = 20 mm,
and C's 2.0 N is its knob sitting on an axle 12.5 mm out.

**Recommendation in revision 3: adopt B.** (Revisions 4 and 5 now supersede it.) It ties A on coverage and robustness, and is better on every
strength metric. The cost is 1.5 mm of extra height, plus about 23 min and 3 g more
to print (the taller teeth). B also passes the full SolidCraft captivity test: every part is captive, with 0.41–0.86 mm
of free play (`results/captivity_B.json`).

## Revision 7: the current design

Two concerns prompted it: the needle holes still sat close to the edges of small parts, and a mechanism printed with wide gaps might not last. Revision 7 keeps
revision 6's teeth, clearances, housing, dust floor and fin carrier. The gears, the needle layout and the hole rule are new.

**Thicker walls.** The layout rule (`hole_wall` in `results/rev7_params.json`) asks for 1.0 mm of plastic around every needle hole, up from 0.6 mm. A 0.4 mm nozzle
lays about 0.45 mm lines, so 0.6 mm was one line and a bit; 1.0 mm is two. At the bed a ring gear then needs at least 17 teeth to hold needles, and a child gear 16.
Revision 5 looked at 0.8 mm and dropped it because coverage stopped at 97.1 %; a leaning rim needle and more needles have removed that limit.

**What the gaps cost, and why wear isn't the main problem** (`tools/lifespan.py`). Scoring revision 6 with every part pushed to the end of its clearance
(carrier 0.6 mm off centre, the most the captivity test measures, gears another 0.6 mm off their axles, needles 0.2 mm off) drops its one-turn coverage from 99.2 %
to 93.4 % on average. So the published 99 % was a best case. The same model shows that wear adds little to that: taking another 0.5 mm off the axles
costs about a point after two turns, because the dust floor meets the spigot bore at 0.75 mm.

**The layout search** (`tools/search7.sh`; outputs and logs in `results/rev7/search/`) therefore scored every candidate loose: twelve cases with the parts pushed in
different directions (carrier 0.4 mm, where its rim fins touch the spigot; the final figures here use the measured 0.6 mm), spread over 4, 8, 12 and 16 mm of depth, plus the old rules on cross-stirring, evenness and needle travel. An intermediate winner covered more on paper but
left thin gaps deep in the bed, because its two rim needles leaned apart, and stirred the centre 1.5× the mean; that is why depth and evenness are in the score.

| | Revision 6 | **Revision 7** |
|---|---|---|
| Needles | 18 | 20 |
| Perfectly centred, stirred after 1 / 2 / 3 turns (0.1 mm grid) | 99.2 / 99.98 / 99.98 % | 99.1 / 99.9 / 99.97 % |
| Parts loose, 1 turn, average / worst of 64 | 93.4 / 88.5 % | **96.3 / 91.7 %** |
| Parts loose, 2 turns, average / worst of 64 | 97.6 / 93.0 % | **98.7 / 94.7 %** |
| The same with 0.5 mm worn off the axles, 2 turns | 96.5 % | **97.9 %** |
| Cross-stirred after 1 / 2 / 3 turns | 48 / 78 / 88 % | 52 / 77 / 83 % |
| Stirred by a thin 0.8 mm band, 1 / 2 / 3 turns | 74 / 87 / 93 % | 77 / 89 / 93 % |
| One turn at 0 / 4 / 8 / 16 mm below the hole mouths | 98.0 / 99.0 / 99.2 / 99.2 % | 94.6 / 97.3 / 99.1 / 99.1 % |
| Needle travel per turn | 2.23 m | 2.50 m |
| Evenness CV after 3 turns | 0.117 | 0.116 |
| Largest gap between ring gears | 144° | **124°** |

![Turns and travel](../../renders/rev7_turns_travel.png)

![Revision 7 layout](rev7/layout_annotated.png)

**Lifespan estimate** (`results/rev7/lifespan.json`): Archard wear, all of it put on one side, 0.3 N of drag per needle, two turns a shot. At two shots a day the axles lose
0.06 mm in five years at 1e-3 mm³/(N·m), or 0.27 mm at 1e-2, a rate that stands for grit between the parts; the 12T gears' teeth lose at most 0.015 mm. With every part pushed the wrong way at once, the teeth
could start to skip after 0.22 mm of axle wear (1.8 mm working depth, less 0.23 mm that the nozzle can't print of a tip, less 0.75 mm of carrier travel and the 0.6 mm axle gap). At home that is
about 4 years with grit and decades without. At 200 shots a day it's about two weeks with grit and a few months without. The same margin applies to revisions 4 to 6, which share the teeth and gaps.
The tight variant has 0.72 mm, roughly six times the life; the loose variant has none (-0.23 mm), so in that worst position its teeth could skip from new. Everything here scales with the assumed drag and wear rate, and neither has been measured on a print.

**What it costs against revision 6.** Two more needles, 12 % more drag torque per turn (39.8 against 35.5 N·mm), a longest bridge of 17.1 instead of 16.2 mm, moving parts of 18.8 instead of 16.6 g (solid), which lowers the drop
safety factors from 1.61 / 0.64 to 1.42 / 0.57 on hardwood and stone, and two to three points less one-turn
coverage in the top 4 mm of the bed, because the outer hole's thicker wall moves its mouth in to r = 22.7 mm and the needle has to lean 4.8° to get back to the rim. Its tip reaches r = 24.05 mm at 16 mm
of protrusion, 1.2 mm from a straight 51 mm basket wall, and 24.4 mm at 20 mm; in a basket that tapers, cut that one needle shorter.

**Verification (all on the exported revision 7 geometry, `results/rev7/verification.json`):**

| Check | Result |
|---|---|
| Interferences (SolidCraft exact check) | 0 across 6 bodies (tight and loose variants: 0 and 0) |
| Captivity (16 escape tests) | all captive, free play 0.41–0.86 mm |
| Layer check, 0.2 mm layers, budget printer, with and without EF compensation | pass (0.091 mm air) |
| Layer check, 0.16 mm layers | pass (0.092 mm) |
| Printer error it takes before parts touch | 0.17 mm per side (fuses at 0.18) |
| Needle holes closed at every height | yes, every gear |
| Needle-hole walls, from z = 1 mm up (rule 1.0 mm) | pass, thinnest 1.00 mm (0.80 mm at the bed, in the relief) |
| Thinnest housing wall above the 0.8 mm lip | 1.06 mm |
| Overhangs past 47° / past 60° | 0.33 / 0.99 mm² (tessellation slivers / the roofs of the leaning needle holes) |
| Longest bridge, centre to centre / unsupported | 17.1 / 14.6 mm (the coupon tests 31.6 centre to centre) |
| Underside open at bed level | 16.3 % |
| Slicer (PrusaSlicer, Ender 3 V3 SE profile) | 2h 12m 25s, 29.62 g; still warns about print stability, as revisions 5 and 6 did |
| Contact ratio as printed, 12T–ring / 17T–ring / 17T–16T incl. overlap | 1.29 / 1.32 / 2.01 |
| Tolerance variants | tight passes its printer (0.064 mm), fails a budget printer by design; loose passes with EF compensation (0.081 mm), fails without it |
| Coverage, relative dot, 1/2/3 turns, perfectly centred | 99.2 / 99.9 / 99.9 % |
| Kinematics | closest needles on different parts 6.14 mm (revision 6: 5.31); 2.50 m per turn; repeat 204 turns |
| Drop 1 m, hardwood / stone, solid masses | 1.42 / 0.57 |
| Knob tug to break / fatigue SF / jam SF / post neck SF | 18.9 kgf / 15.3 / 23.0 / 7.9 |
| Torque at 0.1 N drag per needle / finger force at the knob | 39.8 N·mm / 2.0 N |

Not re-run: the tooth FEA (same tooth), the test coupon (unchanged) and the PDF report, which still describes revision 5.
Nothing has been printed: the chance that a first print works is still the 60–70 % judged for revision 3 on a tuned printer.

![Revision 7 from below](../../renders/rev7_iso_bottom.png)

![First stirred, and passes per spot](rev7/kin_dead_zones.png)

## Revision 6

Revision 6 was the main design until revision 7; its print file is kept in `cad/alternatives/rev6/`.

The brief was a design that covers more of the bed, needs fewer turns and is more efficient. Revision 6 keeps
revision 5's teeth, clearances, housing and dust floor; the gear sizes, needle layout and carrier are new.

**What was holding revision 5 back**

* *One turn left 6 % of the bed untouched, and more turns didn't finish it.* Its rim needles stop at r = 23.1 mm.
* *Much of the later stirring repeated the same grooves.* Coverage doesn't show this, so a second measure was added:
  a spot is **cross-stirred** when two passes at least 30° apart have gone through it.
* *Its carrier web stood on slender posts* with one 33 mm bridge, longer than the coupon can vouch for.

**The layout search** (`tools/search6.py`, `tools/search6.sh`; outputs and logs in `results/rev6/search/`). A numba
simulator (`tools/fastsim.py`) scores a layout in milliseconds: coverage, cross-stirring, evenness, coverage with a thinner 0.8 mm stir
band, and needle travel. It agrees with the published simulator to 0.3 points on revision 5. Simulated annealing then
searched 12 to 20 needles on trains of 3 or 4 ring gears, with and without a child gear:

| Needles | 12 | 14 | 16 | **18** | 20 |
|---|---|---|---|---|---|
| Best coverage found after 1 turn | 91.3 % | 95.4 % | 97.9 % | **99.3 %** | 99.3 % |

The child gear is worth 6 to 11 points of one-turn coverage at the same needle count, a fourth ring gear nothing. At 18 needles the winning pattern
was always the same: carrier needles about one stir width apart that sweep the outer bed in one turn, plus two gears that
cut across those circles and cover the middle. The final layout (`results/rev6_layout.json`) is 12T, 12T and 17T ring gears, a
15T child on the 17T, 6 + 4 needles on the gears and 8 on the carrier. The search is a heuristic: it shows good layouts exist, not
that this one is the optimum.

![Revision 6 layout](rev6/layout_annotated.png)

**The carrier.** A carrier needle's angle doesn't change what it covers in whole turns, only its radius does. So the angles were chosen for the
print (`tools/arrange_fins.py`): the eight needles gather into three **fins**, 3 mm walls from the bed to the web. The web became a closed ring
of short bars, at most 16.2 mm between column centres and 13.5 mm unsupported (revision 5: 33.0 and 30.3 mm), and the knob stands on a fin instead of an axle.

**The leaning needle.** A vertical hole at r = 23.3 mm would break the 0.6 mm wall rule. The outermost hole keeps its mouth at
r = 23.1 mm and leans outwards by 1.76°, so the needle passes 23.3 mm at 6.5 mm below the mouth and its tip ends at 23.6 mm with 16 mm of protrusion, 1.7 mm
from a straight 51 mm basket wall.
Above that depth coverage is slightly lower: after one turn 98.0 % at the mouth, 99.0 % at 4 mm, 99.2 % from 8 mm down.

**Turns and travel** (`tools/efficiency.py`, `results/rev6/efficiency.json`; 0.1 mm grid, so figures differ from the published simulator by up to 0.3 points):

| | Revision 4 | Revision 5 | **Revision 6** |
|---|---|---|---|
| Needles | 14 | 14 | 18 |
| Stirred after 1 / 2 / 3 turns | 94.4 / 99.8 / 100 % | 93.3 / 98.3 / 98.8 % | **99.2 / 99.98 / 99.98 %** |
| Cross-stirred after 1 / 2 / 3 turns | 38 / 68 / 82 % | 34 / 62 / 76 % | **48 / 78 / 88 %** |
| Stirred by a thin 0.8 mm band, 1 / 2 / 3 turns | 65 / 84 / 93 % | 63 / 81 / 89 % | **74 / 87 / 93 %** |
| Needle travel per turn | 1.90 m | 1.80 m | 2.23 m |
| To stir 98.5 % | 1.63 turns, 3.09 m | 2.22 turns, 4.00 m | **0.98 turns, 2.19 m** |
| To cross-stir 75 % | 2.50 turns, 4.75 m | 2.92 turns, 5.26 m | **1.89 turns, 4.22 m** |
| Evenness CV after 3 turns | 0.120 | **0.092** | 0.117 |

![Turns and travel](../../renders/rev6_turns_travel.png)

**Recommended use: two turns.** They cover more and cross-stir slightly more than three turns of revision 5, with 17 % less needle travel (4.47 against 5.40 m).
One turn is enough to cover the bed, with 59 % less travel, but cross-stirs only half of it.

**What it costs.** Four more needles, 6 minutes and 1.1 g more to print. 24 % more drag torque per turn (35.5 against 28.6 N·mm at 0.1 N per needle, 1.8 N at the
knob), though less work overall. Evenness falls back to about revision 4's: the centre gets 1.30× the mean density.

**Drops are no better.** The solid-model safety factors rise because revision 6's moving parts have less volume (16.6 against
18.3 g solid). Printed with 15 % infill it's the other way round: slicing the housing alone (13.96 g) leaves 15.1 g of moving parts in
revision 6 and 13.9 g in revision 5, because 3 mm fins print almost solid. On those masses the hardwood factors are about 1.77 and
1.92, on stone 0.70 and 0.76.

**Verification (all on the exported revision 6 geometry, `results/rev6/verification.json`):**

| Check | Result |
|---|---|
| Interferences (SolidCraft exact check) | 0 across 6 bodies (tight and loose variants: 0) |
| Captivity (16 escape tests) | all captive, free play 0.41–0.86 mm |
| Layer check, 0.2 mm layers, budget printer, with and without EF compensation | pass (0.091 mm air) |
| Layer check, 0.16 mm layers | pass (0.092 mm) |
| Printer error it takes before parts touch | 0.17 mm per side (fuses at 0.18), as revision 5 |
| Needle holes closed at every height | yes, every gear |
| Needle-hole walls, from z = 1 mm up (rule 0.6 mm) | pass, thinnest 0.60 mm (0.40 mm at the bed, in the relief) |
| Thinnest housing wall above the 0.8 mm lip | 1.06 mm |
| Overhangs past 47° / past 60° | 0.30 / 0.50 mm² (tessellation slivers / the 0.8 mm roof of the leaning needle hole, 1.8° off flat) |
| Longest bridge, centre to centre / unsupported | 16.2 / 13.5 mm (revision 5: 33.0 / 30.3; the coupon tests 31.6 centre to centre) |
| Underside open at bed level | 15.2 % |
| Slicer (PrusaSlicer, Ender 3 V3 SE profile) | 2h 6m 30s, 29.02 g; still warns about print stability, as revision 5 did |
| Contact ratio as printed, 12T–ring / 17T–ring / 17T–15T incl. overlap | 1.29 / 1.32 / 2.01 |
| Tolerance variants | tight passes its printer (0.064 mm), fails a budget printer by design; loose 0.081 mm with EF compensation, fails without it, as in revision 5 |
| Coverage, relative dot, 1/2/3 turns | 99.3 / 99.98 / 99.99 % (revision 5: 93.6 / 98.5 / 99.0) |
| Coverage, physical 1.8 mm dot, 1 / 2 turns | 99.8 / 100 % |
| Evenness CV | 0.115 (revision 5: 0.090) |
| Kinematics | closest needles on different parts 5.31 mm (revision 5: 7.39); 2.23 m per turn; repeat 255 turns |
| Needle clearance to the spigot / to a straight 51 mm basket wall at the tip | 1.2 / 1.7 mm |
| Drop 1 m, hardwood / stone, solid masses | 1.61 / 0.64 (see above: no real gain once printed) |
| Knob tug to break / fatigue SF / jam SF / post neck SF | 18.9 kgf / 17.0 / 23.0 / 7.9 (a fin is stiffer than the post this models) |
| Torque at 0.1 N drag per needle / finger force at the knob | 35.5 N·mm / 1.8 N |

Not re-run: the tooth FEA (same tooth), the test coupon (unchanged) and the PDF report, which still describes revision 5.
D1's and D2's figures are revision 5's; revision 6's kinematic figures are in `docs/engineering/rev6/`.

![Revision 6 from below](../../renders/rev6_iso_bottom.png)

![First stirred, and passes per spot](rev6/kin_dead_zones.png)

## Revision 5

Revision 5 was the main design until revision 6; its print file is kept in `cad/alternatives/rev5/`.
It answers finding 16. The layout rule now asks for 0.6 mm of plastic around every needle
hole (`HOLE_WALL` / `HOLE_WALL_MIN` in `tools/wdtsim.py`), against 0.4–0.45 mm before. Everything else
(parameters `results/rev5_params.json`, dust floor, 40° helix, tolerances) is revision 4's.

* **Why the gears change.** At the bed a ring gear's needle hole must fit between its axle
  countersink and the spigot-zone trim. A 14T gear has 1.75 mm there for a 0.8 mm hole; a 0.6 mm
  wall on each side needs a 15T or larger. A 0.8 mm wall needs 16T+ and caps coverage at 97.1 %
  (`results/walls08_*.json`); 0.6 mm was chosen as the compromise.
* **Layout search** (`tools/refine_walls06.sh`, same objective as revision 4): best is
  `results/walls06_61.json` → `results/rev5_layout.json`: ring gears 12T, 15T and 17T (6 needles on
  the 17T), the 20T child on the 15T (3 needles), and 5 posts. 14 needles as before.
* **Thinnest hole walls** (`results/needle_hole_walls_rev5.json`): 17T holes 1.03 mm or more;
  20T holes 0.40 mm inside the first-layer relief and 0.60 mm above it; outermost post 0.50 / 1.0 mm.

**Verification (all on the exported revision 5 geometry, `results/verification_rev5.json`):**

| Check | Result |
|---|---|
| Interferences (SolidCraft exact check) | 0 across 6 bodies (tight and loose variants: 0) |
| Captivity (16 escape tests) | all captive, free play 0.41–0.86 mm |
| Layer check, 0.2 mm layers, budget printer, with and without EF compensation | pass (0.091 mm air) |
| Layer check, 0.16 mm layers | pass (0.091 mm) |
| Printer error it takes before parts touch | 0.17 mm per side (fuses at 0.18) |
| Needle holes closed at every height | yes, every gear |
| Needle-hole walls, from z = 1 mm up (rule 0.6 mm) | pass, thinnest 0.60 mm (0.40 mm at the bed, in the relief) |
| Thinnest housing wall above the 0.8 mm lip | 1.06 mm |
| Overhangs past 47° / past 60° | 0.31 / 0.0 mm² (tessellation slivers on helical tooth tips) |
| Longest bridge | 33.0 mm (the coupon tests 31.6 mm) |
| Underside open at bed level | 16.5 % |
| Slicer (PrusaSlicer 2.7, Ender 3 V3 SE profile) | 2h 0m 49s, 27.88 g |
| Contact ratio as printed, 12T–ring / 17T–ring / 15T–20T incl. overlap | 1.29 / 1.32 / 2.0 |
| Tolerance variants | tight passes its printer (0.065 mm), fails a budget printer by design; loose 0.081 mm with EF compensation, fails without it, as in revision 4 |
| Tooth FEA | reproduces exactly (`results/fea_tooth.json` unchanged) |
| Coverage, relative dot, 1/2/3 turns | 93.6 / 98.5 / 99.0 % (revision 4: 94.7 / 99.9 / 100) |
| Coverage, physical 1.8 mm dot, 1 / 3 turns | 98.0 / 100 % |
| Evenness CV | 0.090 (revision 4: 0.119) |
| Kinematics | closest needles on different parts 7.39 mm; 1.80 m per turn; repeat 255 turns |
| Drop 1 m, hardwood / stone (weaker load path) | 1.46 / 0.58 (revision 4: 1.66 / 0.66; moving parts 18.3 g) |
| Knob tug to break / fatigue SF / jam SF / post neck SF | 18.9 kgf / 21.9 / 23.0 / 7.9 |
| Torque at 0.1 N drag per needle / finger force at the knob | 28.6 N·mm / 1.4 N |

Not re-run: the alternatives' rows in D5 (their exported bodies are not committed) and the test
coupon, which still carries a 14T gear: it remains the first print, but its bridge is now shorter
than the tool's longest. The alternatives sheet below includes revision 5 (a SolidCraft raster render of the decimated exported meshes); the annotated renders and the how-to GIF still show revision 4.

![Revision 5 from below](../../renders/rev5_bottom.png)

![Revision 5 layout](layout_annotated.png)

## Revision 4

Revision 4 is B with three changes, each from the findings above. It was the main design until
revision 5; its print file is kept in `cad/alternatives/rev4/`:

1. **Evenness-optimized needle layout** (`results/rev4_layout.json`): same four gears and four
   posts, needles re-placed with the CV penalty raised from 0.25 to 2.0.
2. **Dust floor**: a 0.8 mm plate on the carrier at bed level, with a 0.75 mm ring around each
   gear and inside the spigot (0.5 mm body gap plus first-layer relief), tied to the four posts.
3. **40° herringbone** (was 30°): the same tooth holds tan 40°/tan 30° = 1.45× more axial load.
   40° is the steepest helix whose tooth tips stay within the 45° overhang rule.

Hard axial stops were studied for the drop case and rejected: the child gear is held through two
clearances in series (about 0.5 mm each), which add up to more than the chevrons' own axial play,
so the teeth load first whatever stop is added. A PLA bumper can't store the drop energy elastically.

**Verification (all on the exported revision 4 geometry):**

| Check | Result |
|---|---|
| Interferences (SolidCraft exact check) | 0 across 6 bodies |
| Captivity (16 escape tests) | all captive, free play 0.41–0.86 mm |
| Layer check, 0.2 mm layers, budget printer, no EF compensation | pass (0.091 mm air) |
| Layer check, with EF compensation | pass (0.091 mm) |
| Layer check, 0.16 mm layers | pass (0.091 mm) |
| Printer error it takes before parts touch | 0.17 mm per side (fuses at 0.18) |
| Needle holes closed at every height | yes, every gear |
| Thinnest wall around a needle hole (`tools/hole_walls.py`) | 0.20 mm (14T, at the bed); 8 of 14 holes under 0.8 mm (finding 16) |
| Thinnest housing wall above the 0.8 mm lip | 1.06 mm |
| Overhangs past 47° / past 60° | 0.26 / 0.0 mm² (tessellation slivers on helical tooth tips) |
| Longest bridge | 30.3 mm (the coupon tests 31.6 mm) |
| Underside open at bed level | 15.5 % (B: 81 %) |
| Slicer (PrusaSlicer, Ender 3 V3 SE profile) | 1h 56m 35s, 27.09 g |
| Contact ratio, 12T–ring / 12T–20T incl. overlap | 1.29 / 2.0 |
| Kinematics vs the original layout | last spot stirred at turn 3.9 → 3.6; closest needles on different parts 7.06 → 6.57 mm (lower, still over 4× the 1.5 mm stir dot); median passes in 3 turns 4.5 → 4.3 |
| Drop 1 m, hardwood / stone (weaker load path) | 1.66 / 0.66 |
| Knob tug to break / fatigue SF / jam SF / post neck SF | 18.9 kgf / 21.9 / 23.0 / 7.9 |

![Revision 4 from below](../../renders/rev4_bottom.png)

## Revision 3: review findings, print risk, test coupon

**Housing wall.** Measured horizontally on the exported meshes (`results/wall_profile.json`):

| z (mm) | 0.5 | 3.0 | 3.25 | 3.5 | 4.0 | 4.5 | 5.0 | 6.0 | 7.0 |
|---|---|---|---|---|---|---|---|---|---|---|
| Revision 2 (all layouts) | 0.8 | 0.8 | 0.8 | 0.8 | 0.8 | 0.8 | 0.8 | 0.8 | 1.65 |
| Revision 3, original layout | 0.8 | 0.9 | 1.06 | 1.3 | 1.8 | 2.3 | 2.3 | 3.2 | 4.2 |
| Revision 3, B | 0.8 | 0.9 | 1.06 | 1.3 | 1.8 | 2.3 | 2.3 | 3.2 | 4.2 |

The 0.8 mm lip below z = 3 mm is unchanged (thicker would take bed radius from the needles).

**How much printer error B takes** (`tools/fuse_threshold.py`, `results/fuse_threshold_B.json`): with
compensated elephant's foot, air remains between all parts up to 0.17 mm of wall growth per side; at
0.18 mm the gear 2 → gear 4 mesh fuses first. A tuned printer is typically 0.05–0.10 mm.

**Print risk, first print of B on a tuned Ender 3 V3 SE class printer (judgement, not a calculation):**

| Mode | Chance | Notes |
|---|---|---|
| Light first-layer tack | > 50 % | Freed by the first firm twist |
| Web bridge sags onto a gear or collar | 10–20 % | The likeliest real failure. Slow bridges, full fan; `web_gap` 1.3 if the coupon sags |
| Needle post knocked loose | 5–15 % | Not repairable |
| Teeth fused solid | 5–10 % | Over-extrusion: calibrate flow first |
| First-layer fuse | low | With elephant-foot compensation on |

Overall about 60–70 % that it works after a break-in twist and 20–30 % that it's unusable; about one
in two on an uncalibrated printer (print the loose variant there).

**Test coupon** (`cad/coupon`, `tools/build_coupon.py`, `results/coupon.json`). A 120° sector of the
real ring, a 14T gear with fillet, collar, relief and needle hole, a rocking carrier with cone-headed
axles, two posts and the tool's longest bridge (31.6 mm in revision 4) straight over the gear. 0 interferences, layer
check pass (0.09 mm minimum air after budget-printer error), 41 min, 10.3 g.

![Coupon](../../renders/test_coupon.png)

**Coffee grounds.** Fines (< 0.1 mm) pass every gap; many 0.2–0.5 mm grains fit the 0.35–0.5 mm gaps
too. Grains caught in a mesh are crushed or expelled (jam safety factor 14–23), loose grounds fall back
out of the open bottom, and the long-term issue is oil and fines build-up. Cleaning steps are in
[MECHANISM.md](../MECHANISM.md#coffee-grounds-and-cleaning). A full bottom cover is impossible for
print-in-place (gears must start on the bed and needles exit downward). A carrier "dust floor" at bed
level with 0.5 mm rings around each gear is feasible: about 147 mm² open instead of
1525 mm², for about 1.6 g of moving mass.

**Evenness** (`tools/evenness_study.py`, `results/evenness_study.json`). Raising the CV penalty in
`refine.py` from 0.25 to 2.0, starting from B, with the same four gears:

| Layout | Coverage 1 / 2 / 3 turns | Worst ring, 0.8 mm stir | CV | Torque (N·mm) |
|---|---|---|---|---|
| B (CV weight 0.25) | 94.8 / 99.4 / 99.95 % | 96 % | 0.138 | 31.4 |
| CV weight 1.0 (one gear becomes 13T) | 93.8 / 99.3 / 99.95 % | 97 % | 0.110 | 30.6 |
| **CV weight 2.0 (same gears)** | 93.5 / 99.2 / 99.95 % | 97 % | 0.104 | 30.6 |

The review was right that evenness can come back, but these two layouts put the 14T needles at 4.75 mm, in holes that break out of the gear's trimmed body (finding 15). Under the corrected rule and with a 0.4 mm spigot clearance, the layout built as revision 4 (`results/rev4_layout.json`) reaches CV 0.119 with 94.7 / 99.86 / 100.0 % coverage.

## What software can and can't establish

| Question | Established here? |
|---|---|
| Do the gears mesh? | **Yes.** 0.40 mm clearance through rotation, 0 CAD interferences |
| Do the needles follow the intended paths? | **Yes.** Exact kinematics. Collision-free by construction |
| Is there geometric interference? | **Yes.** SolidCraft exact check plus layer-by-layer printer-error model |
| Are the walls thick enough? | **Now measured** (`tools/wall_profile.py`). The thin shoulder wall was missed until a person looked at the model |
| Is the design printable? | **Mostly.** Slicer run, overhang and wall audit. Bridges on slender columns still need a test print |
| Will printed gears survive prolonged use? | **Estimate.** Fatigue safety factor 13–22 with FEA-based stresses. Needs a test |
| Will the needles distribute coffee evenly? | **Not conclusively.** Geometric coverage and pass counts only |
| Will it feel good to operate? | **No.** Finger force is estimated; feel needs a print |
| Will it wear out after 10,000 cycles? | **No.** Needs validated wear data and testing |
