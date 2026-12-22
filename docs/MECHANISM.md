# Gearspresso: how the mechanism works and why it prints in one piece

## Layout (seen from below, needles pointing down into the basket)

```
          fluted housing (holds still on the portafilter)
        ┌──────────────────────────────────────────┐
        │  internal herringbone ring gear, 52 T     │
        │      ╭──╮            ╭──╮                 │
        │      │R1│   ╭────╮   │R2│   R = gears that mesh the ring
        │      ╰──╯   │ C  │   ╰──╯   C = "child" gear meshing a ring gear:
        │             ╰────╯              spins forward, fast
        │          ╭──╮   •──• fin        • = needle in a carrier fin
        │          │R3│                       (traces a circle)
        │          ╰──╯                     │
        └──────────────────────────────────────────┘
   carrier = the axles of every gear + fins, joined above the gears by a bridged web + finger knob
```

You hold the housing and turn the carrier with the knob. Every gear rolls in the ring,
so every needle traces a spirograph curve (hypotrochoid). A gear meshing the ring spins at
`1 − 52/N` turns per carrier turn (backwards). A gear driven *through* a ring gear spins at
`1 + 52/N` (forwards, much faster). Commercial spirographic
tools use the same trick. In revision 7 the child gear has 16 teeth and spins at +4.25, sweeping its five
needles through the middle of the bed. The eight needles in the carrier's fins ride circles about one stir
width apart, so together they rake the outer bed clean in one turn, and the two 17-tooth ring gears' seven needles
cut across those circles.

## What holds it together (no screws, no assembly)

1. **Herringbone teeth.** Every tooth is a chevron. A chevron can't slide out of the
   matching chevron in the ring gear, so the gears are locked to the housing vertically
   in both directions. The child gears are locked to their parent gear the same way.
   This is the principle of the well-known print-in-place gear bearing.
2. **Cone-headed axles.** Each carrier axle starts on the print bed *inside* its gear's
   bore. The axle foot is a 45° cone sitting in a matching countersink in the gear, so the
   carrier can't be pulled up off the gears. If you push down, the web rests on the gear tops.
3. **Centering.** The three ring gears surround the carrier (no gap bigger than 124°),
   so the carrier is centered by the ring without a bearing.

Housing ⇄ gears (chevrons) ⇄ carrier (cone heads). Every pair of parts is separated by at
least 0.39 mm within each printed layer and 0.35 mm on the exact (slanted) CAD faces, checked by
SolidCraft's `inspect.clearance` and the layer-by-layer check below.

## Why it needs no supports

| Feature | How it prints |
|---|---|
| Gears | Bodies start on the bed. Tooth bottoms are chamfered at 45°. |
| Housing | The spigot is a plain ring on the bed. The shoulder and the inside flare are both 45°. Ring tooth bottoms are chamfered at 45°. |
| Axles | Start on the bed inside the countersink, so the cone head overhangs at only 45°. |
| Carrier web | Straight bars between two axle columns or fins: plain bridges, never cantilevers, 17.1 mm between column centres at the longest (33 mm in revision 5). Gap above the gears is 1.0 mm, for bridge sag. |
| Finger knob | Grows out of the web at 45°. The dimple on top is concave, so it's fine. |
| Fins | 3 mm thick walls from the bed up to the web, each holding two or three needles. No slender posts (since revision 6). |
| Leaning needle holes | The two outermost needle holes lean 1.7° and 4.8° from vertical, far inside the 45° rule. |

## Fit on a 51 mm portafilter

Like a dosing funnel, the housing has a **3 mm spigot (50.6 mm OD)** that drops into the
51 mm basket, with a **45° shoulder** above it that rests on the rim. It keys off the
basket's inner diameter, which is standard for 51 mm baskets, so it doesn't depend on
the portafilter's outer diameter (that varies by brand). Change `basket_id` in
`tools/build_cad.py` if your basket differs. Inside the spigot zone (the bottom 3 mm)
the gear bodies and fins are necked down, then flare back out at 45°. Every needle
stays in a closed hole with at least 1.00 mm of plastic around it from 1 mm up (0.80 mm inside the first-layer relief at the bed).

## Tolerances: tuned for budget printers

The clearances are set for a budget bed-slinger like the **Creality Ender 3 V3 SE**: 0.4 mm
nozzle, about ±0.15 mm XY error, undersized holes, a squished first layer and some bridge sag.

| Where | Clearance |
|---|---|
| Every gear mesh (ring and gear-to-gear) | 0.40 mm across the flank in each layer (teeth thinned 0.22 mm per side), 0.5 mm tip to root |
| Teeth | Stub addendum (0.9 m), so tips stay as wide as standard teeth despite the thinning |
| Axle in its gear | 0.6 mm on the shaft and on the 45° cone; 1.35 mm at the bed after the foot chamfer |
| Gear bodies and fins vs housing | 0.5 mm, plus 45° first-layer relief chamfers (0.9 mm or more on the first layer) |
| Web above the gears | 1.0 mm (bridge sag) |
| Needle holes | 0.8 mm modelled. Budget printers make holes about 0.2–0.3 mm small, so a 0.4 mm needle press-fits. |

**How it was checked** (`tools/tolerance_check.py`, results in `results/tolerance_*.json`):
every part is sliced at every layer the way a slicer does. On each layer the gap to every other
part is measured, then each wall is grown by the printer's error: 0.15 mm per side everywhere,
plus 0.25 mm of elephant's foot on the first layer. At 0.2 mm and 0.16 mm layers, with or
without elephant-foot compensation, **no layer fuses**. At least 0.09 mm of air is left
everywhere. Vertically, the closest parts are 2 layers (0.5–0.6 mm) apart: parallel 45° faces of a
gear and the housing, and the thrust collars under the bridged web (revisions B and 4). The teeth were also
checked turning through the mesh with both gears grown 0.15 mm per side: 0.1 mm of air stays
between them. SolidCraft's exact-face check gives a minimum of 0.35 mm, on the slanted
herringbone flanks.

## Print settings: Creality Ender 3 V3 SE (Creality Print, OrcaSlicer or Cura)

| Setting | Value |
|---|---|
| Material | PLA, 200–210 °C, bed 60 °C. PETG works at 0.20 mm layers. |
| Layer height | 0.20 mm (standard) or 0.16 mm (smoother teeth). Both are verified. |
| First layer | 0.20 mm, ≤ 50 mm/s |
| Elephant-foot compensation | 0.15 mm (Orca/Creality Print "Elephant foot compensation"; Cura "Initial Layer Horizontal Expansion" −0.15) |
| Walls | 2, Arachne wall generator, "detect thin walls" on |
| Top/bottom | 4 layers. Infill 15–20 % gyroid. |
| Speed | Outer wall ≤ 100 mm/s (accuracy matters more than speed here), inner walls/infill default |
| Bridges | 30 mm/s, fan 100 % |
| Cooling | 100 % from layer 3 |
| Supports / brim | **Off** (no brim inside the housing) |
| Flow | Calibrate it once. Over-extrusion is what fuses print-in-place parts. |

About 30 g of PLA, 2 h 12 min.

**First spin.** When the print comes off the bed, hold the housing and rock the knob back and
forth with firm pressure, then turn it a few full turns. That breaks any light stringing or
first-layer tack. After that it should spin freely.

**If yours differs.** If the gears bind, your printer runs fat: lower the flow 2–3 %, or raise
`backlash` in `tools/build_cad.py` to 0.25 and rebuild. If it rattles, lower `backlash` to 0.18.
The other clearances live in the same parameter block.

## Will it hold together? (captivity, drops, wear)

**Captivity** (`tools/captivity_check.py`, `results/rev7/captivity.json`). In SolidCraft, every
moving part, and the whole moving assembly, was pushed in each escape direction until it hit
something. Nothing can fall out. Each part moves 0.4–0.9 mm, which is just its clearance, and
then it's stopped:

| Part pushed | Free play | Stopped by |
|---|---|---|
| Any gear, down / up | 0.41–0.55 / 0.51 mm | the ring's chevron teeth and the web (the 16T gear: gear 2's teeth) |
| Carrier pulled up / pushed down | 0.86 / 0.51 mm | axle cone feet catching the gears / the web's collars resting on the gears |
| Carrier sideways | 0.45–0.61 mm | the housing / axles in the gear bores |
| Whole moving assembly, down / up / sideways | 0.41 / 0.53 / 0.41–0.47 mm | the housing's ring teeth |

To come apart, a gear would have to slide 2 mm sideways out of a chevron or stretch a
countersink over a cone foot, which means breaking plastic, not slipping.

**Strength estimates** (`tools/strength_check.py`, `results/strength.json`). These are hand
calculations along each load path using conservative printed-PLA values (20 MPa across layers,
50 MPa along them), with tooth root stresses taken from a 2D FEA of the real tooth profile
(`tools/fea_tooth.py`). They rank weak points; they don't predict exact failure loads.

| Scenario | Original layout | Revision B | Revision 4 | Revision 5 | Revision 6 | **Revision 7** (current) |
|---|---|---|---|---|---|---|
| Tug on the knob | Ring-gear chevrons give way at about 7.8 kgf | About 13 kgf | About 19 kgf (40° helix) | About 19 kgf | About 19 kgf | **About 19 kgf** |
| Drop 1 m onto hardwood (about 700 g peak) | SF 0.85 | SF 1.14 | SF 1.66 | SF 1.46 (heavier gears) | SF 1.61 | **SF 1.42** |
| Drop 1 m onto stone or tile (about 1,800 g peak) | SF 0.34 | SF 0.46 | SF 0.66 | SF 0.58 | SF 0.64 | **SF 0.57: still the weak point** |
| Needle-down drop | Needles buckle at about 2.3 N each and absorb it | same | same | same | same | same |
| 1000 turns | Fatigue SF 13, axle wear about 0.02 µm | Fatigue SF 22 | Fatigue SF 22 | Fatigue SF 22 | Fatigue SF 17 (18 needles drag more) | Fatigue SF 15.3, axle wear about 3 µm (see below) |
| Forcing a jammed mechanism | SF about 14 | SF about 23 | SF about 23 | SF about 23 | SF about 23 | SF about 23 |
| Knocking a needle sideways | Needle bends at 0.35 N; post neck SF 2.3 | Post neck SF 7.9 | Post neck SF 7.9 | Post neck SF 7.9 | Fins: at least SF 7.9 (calculated as a post) | Same fins, thicker walls: at least SF 7.9 |

Drop safety factors are the weaker of two load paths: the three ring-gear meshes holding all the
moving parts, and the child gear's single mesh with its parent gear (the weaker
one in the earlier designs). These use solid-model masses. As printed, revision 6's moving
parts are about 8 % heavier than revision 5's (fins print almost solid), so its drop resistance is no better in practice
([study](engineering/ENGINEERING_STUDY.md#revision-6)). Revision 3 published 1.44 / 0.58 for B; that used the original's part masses
and only the first path.

**Drops onto stone are the open problem.** A hard floor stops the tool in well under a
millisecond, and the safety factor scales with how long the impact lasts. Revision 4's 40° helix
makes the same teeth hold 1.45× more axial load, which is enough for hardwood but not for tile.
Hard stops don't help here: the child gear is held through two clearances in series, which add up
to more than the chevrons' own play, so the teeth always load first. PETG doesn't help on strength
(weaker layer bonds), though it cracks less readily than PLA. A TPU bumper is the remaining option;
until then, don't drop it on tile.

**How long the clearances last** (`tools/lifespan.py`, `results/rev7/lifespan.json`). Archard wear with all of it put on one side, at 0.3 N of drag per
needle and two turns per shot. The wear rate is the big unknown, so three are shown: the first two stand for clean plastic on plastic, the third for grit
between the parts.

| Wear after 5 years at two shots a day | 1e-4 mm³/N·m | 1e-3 | 1e-2 (gritty) |
|---|---|---|---|
| Axles | 0.01 mm | 0.06 mm | 0.27 mm |
| 12T gear teeth | under 0.001 mm | 0.002 mm | 0.015 mm |

With every part pushed the wrong way at once, the teeth could start to skip once 0.22 mm has worn off the axles. At home that's about 4 years with grit
and decades without, so rinsing it is what buys lifespan. A café doing 200 shots a day could get there in two weeks with grit, or a few months without. Coverage barely depends on wear,
because the dust floor meets the spigot bore 0.75 mm off centre whatever the axles do. The margin depends on the variant: 0.72 mm for tight, 0.22 mm for standard, and none for loose, whose teeth could
skip from new in that worst position. These are calculations with assumed loads and wear rates; nobody has cycled a printed one.
The 0.02 µm that the original layout's column gives for 1000 turns was too kind: it spreads the wear evenly around the bore at a lighter load. With the wear on one
side, the same clean rate gives about 3 µm.

## Coffee grounds and cleaning

**Some grounds will still get in.** Up to revision 3 the underside was open: about 80 % of the
area inside the spigot was air between the gears and the carrier. Revision 4's **dust floor**, a
0.8 mm plate on the carrier at bed level, closes it down to 0.75 mm rings around the gears and the
spigot: 16 % open (15 % in revision 6). Espresso grounds are mostly
0.2–0.5 mm with a tail of fines under 0.1 mm. The mesh gaps are 0.35–0.40 mm, the axle gaps
0.6 mm, the body gaps 0.5 mm and the gap under the web 1.0 mm. So the fines pass through
everything, and many of the larger grains fit the gaps too.

**What happens when they do:**

* **A grain caught in a mesh** gets crushed or pushed out. Roasted coffee is brittle, and the
  teeth have a safety factor of about 14 (original) to 23 (B) against a forced jam, so you
  feel a gritty click, not a broken tooth.
* **Loose grounds fall back out.** The open bottom is also the drain. A sealed underside would
  trap whatever got past the seal.
* **Over weeks, oil and fines build up** in the meshes and axle bores, and the tool gets
  stiffer. That's the real long-term issue, and it's a cleaning job, not a failure.

**Cleaning a part you can't take apart.** It's print-in-place, so clean it whole:

1. After each session, tap it upside down on the knock box and give it a few turns in the air.
2. When it feels gritty, brush the teeth from below with a dry toothbrush while turning, or
   blow it out.
3. Now and then, rinse it under lukewarm running water while turning the knob, shake it out
   and let it dry fully before use. No soap residue, no dishwasher, no water over about 45 °C
   (PLA softens around 55 °C).

Needles don't need cleaning beyond that; if one bends, replace it.

**The dust floor (revision 4).** A full bottom cover is impossible for print-in-place: every gear
must start on the bed, and the needles leave through the bottom. The floor is the next best thing:
a plate that turns with the carrier, tied to its fins (needle posts before revision 6), with a 0.75 mm ring around each
gear (0.5 mm clearance plus first-layer relief). Fines still get through the rings, and fall back
out through them.

## Needles

**Use 0.4 mm needles.** Gearspresso is made for 0.4 mm 3D-printer nozzle-cleaning needles. Two
common 30-packs both work, because only the bare wire is used:

| Pack | Length | Handle | Bare wire | Works? |
|---|---|---|---|---|
| 80 mm needles (the original pick) | 80 mm | 1.5 × 30 mm knurled | about 50 mm | Yes |
| 70 mm needles with a 1.1 mm handle, **0.4 mm option** | 70 mm | 1.1 × 30 mm knurled | about 40 mm | Yes: 40 mm covers 13.5 mm in the hole plus up to 26 mm of protrusion |
| Either pack in **0.2 mm** | | | | **No** |

Why not 0.2 mm, even though some hand WDT tools use it: a needle's bending stiffness goes with
the fourth power of its diameter and its strength with the cube. A 0.2 mm wire is 16× floppier
and bends permanently at about 1/8 of the drag of a 0.4 mm one: about 0.07 N instead of
0.57 N (`results/strength.json`). Gearspresso drives 20 needles through the bed with gears
rather than a light hand, so it needs the stiffer wire. The 0.8 mm holes are also sized to grip
0.4 mm wire. WDT guides put the ideal at about 0.25–0.35 mm and treat 0.4 mm as the robust
choice. A 0.3 mm acupuncture-style needle would be a reasonable experiment, but it would need
smaller holes.

Every needle hole is a **blind hole 13.5 mm deep from the bottom**: 7 in the two 17-tooth gears,
5 in the 16-tooth gear and 8 in the carrier's three fins (revision 7). A needle pushed up until it stops
always ends up at the same height, so no measuring is needed.

1. **Choose the protrusion.** Measure your basket's inside depth, rim to floor. The tool sits
   about 3 mm into the basket, so use **protrusion ≈ depth − 5 mm**, which leaves about 2 mm
   above the floor. Most 51 mm double baskets are 20–22 mm deep → **16 mm**.
2. **Print the jig** ([`cad/needle_jig.3mf`](../cad/needle_jig.3mf), upright, no supports). It
   has four holes engraved 14 / 16 / 18 / 20, each 13.5 mm + that protrusion deep
   (27.5 / 29.5 / 31.5 / 33.5 mm).
3. **Cut.** Snip the knurled handle off. Drop the wire into your jig hole, factory tip first,
   until it bottoms out, then snip it flush with the top. The factory tip becomes the needle tip
   and the cut end goes into the gear.
4. **Insert.** Push each wire, cut end first, up into a hole from below until it stops. The
   holes are modelled at 0.8 mm and print around 0.5–0.6 mm, so it's a snug push fit. Small
   pliers help. The two holes nearest the rim lean outwards by 1.7° and 4.8°: let the wire follow them. If one is loose, put a tiny drop of CA glue at the hole mouth and keep it away
   from the teeth.
5. **Check the tips.** Look along the needles: every tip should line up. The two rim needles' tips sit
   0.5 and 1.4 mm further out than their holes; that's the lean, not a bend. If a tip feels sharp,
   touch it flat on fine sandpaper so it can't scratch the basket.

To change the protrusion later, pull a needle out with pliers and cut a new one.
