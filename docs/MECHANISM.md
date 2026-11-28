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
        │          ╭──╮    • post         • = needle on a carrier post
        │          │R3│                       (traces a circle at the rim)
        │          ╰──╯                     │
        └──────────────────────────────────────────┘
   carrier = the axles of every gear + posts, joined above the gears by a bridged web + finger knob
```

You hold the housing and turn the carrier with the knob. Every gear rolls in the ring,
so every needle traces a spirograph curve (hypotrochoid). A gear meshing the ring spins at
`1 − 52/N` turns per carrier turn (backwards). A gear driven *through* a ring gear spins at
`1 + 52/N` (forwards, much faster). Commercial spirographic
tools use the same trick. It lets a big gear sweep its needles across the bed quickly.

## What holds it together (no screws, no assembly)

1. **Herringbone teeth.** Every tooth is a chevron. A chevron can't slide out of the
   matching chevron in the ring gear, so the gears are locked to the housing vertically
   in both directions. The child gears are locked to their parent gear the same way.
   This is the principle of the well-known print-in-place gear bearing.
2. **Cone-headed axles.** Each carrier axle starts on the print bed *inside* its gear's
   bore. The axle foot is a 45° cone sitting in a matching countersink in the gear, so the
   carrier can't be pulled up off the gears. If you push down, the web rests on the gear tops.
3. **Centering.** The three ring gears surround the carrier (no gap bigger than 144°),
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
| Carrier web | Straight bars between two axle or post columns: plain bridges, never cantilevers. Gap above the gears is 1.0 mm, for bridge sag. |
| Finger knob | Grows out of the web at 45°. The dimple on top is concave, so it's fine. |
| Posts | Columns from the bed up to the web. |

## Fit on a 51 mm portafilter

Like a dosing funnel, the housing has a **3 mm spigot (50.6 mm OD)** that drops into the
51 mm basket, with a **45° shoulder** above it that rests on the rim. It keys off the
basket's inner diameter, which is standard for 51 mm baskets, so it doesn't depend on
the portafilter's outer diameter (that varies by brand). Change `basket_id` in
`tools/build_cad.py` if your basket differs. Inside the spigot zone (the bottom 3 mm)
the gear bodies and posts are necked down, then flare back out at 45°. The outermost
needles run in a short open groove there and are fully enclosed for the ~11 mm above.

## Tolerances: tuned for budget printers

The clearances are set for a budget bed-slinger like the **Creality Ender 3 V3 SE**: 0.4 mm
nozzle, about ±0.15 mm XY error, undersized holes, a squished first layer and some bridge sag.

| Where | Clearance |
|---|---|
| Every gear mesh (ring and gear-to-gear) | 0.40 mm across the flank in each layer (teeth thinned 0.22 mm per side), 0.5 mm tip to root |
| Teeth | Stub addendum (0.9 m), so tips stay as wide as standard teeth despite the thinning |
| Axle in its gear | 0.6 mm on the shaft and on the 45° cone; 1.35 mm at the bed after the foot chamfer |
| Gear bodies and posts vs housing | 0.5 mm, plus 45° first-layer relief chamfers (0.9 mm or more on the first layer) |
| Web above the gears | 1.0 mm (bridge sag) |
| Needle holes | 0.8 mm modelled. Budget printers make holes about 0.2–0.3 mm small, so a 0.4 mm needle press-fits. |

**How it was checked** (`tools/tolerance_check.py`, results in `results/tolerance_*.json`):
every part is sliced at every layer the way a slicer does. On each layer the gap to every other
part is measured, then each wall is grown by the printer's error: 0.15 mm per side everywhere,
plus 0.25 mm of elephant's foot on the first layer. At 0.2 mm and 0.16 mm layers, with or
without elephant-foot compensation, **no layer fuses**. At least 0.09 mm of air is left
everywhere, and parts are always at least 3 empty layers apart vertically. The teeth were also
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

About 25 g of PLA.

**First spin.** When the print comes off the bed, hold the housing and rock the knob back and
forth with firm pressure, then turn it a few full turns. That breaks any light stringing or
first-layer tack. After that it should spin freely.

**If yours differs.** If the gears bind, your printer runs fat: lower the flow 2–3 %, or raise
`backlash` in `tools/build_cad.py` to 0.25 and rebuild. If it rattles, lower `backlash` to 0.18.
The other clearances live in the same parameter block.

## Will it hold together? (captivity, drops, wear)

**Captivity** (`tools/captivity_check.py`, `results/captivity.json`). In SolidCraft, every
moving part, and the whole moving assembly, was pushed in each escape direction until it hit
something. Nothing can fall out. Each part moves 0.4–1.0 mm, which is just its clearance, and
then it's stopped:

| Part pushed | Free play | Stopped by |
|---|---|---|
| Any gear, down / up | 0.51 / 0.76–0.78 mm | the ring's chevron teeth (the 20T gear: gear 2's teeth) |
| Carrier pulled up / pushed down | 0.86 / 1.02 mm | axle cone feet catching the gears / the web resting on the gears |
| Carrier sideways | 0.57–0.61 mm | axles in the gear bores |
| Whole moving assembly, down / up / sideways | 0.51 / 0.76 / 0.41–0.43 mm | the housing's ring teeth |

To come apart, a gear would have to slide 2 mm sideways out of a chevron or stretch a
countersink over a cone foot, which means breaking plastic, not slipping.

**Strength estimates** (`tools/strength_check.py`, `results/strength.json`). These are hand
calculations along each load path using conservative printed-PLA values (20 MPa across layers,
50 MPa along them). They rank weak points; they aren't FEA.

| Scenario | Result (PLA) |
|---|---|
| Tug on the knob | First failure: an axle pin snapping across layers at about **20 kgf**, about 4× a firm finger pull |
| Drop 1 m onto hardwood | About 700 g peak. Retention holds with a safety factor of about 2.6 |
| Drop 1 m onto stone or tile | About 1,800 g peak. Safety factor about 1: the ring gears' teeth could crack |
| Needle-down drop | Needles buckle at about 2.3 N each and absorb it. Bent needles are the usual damage, and 16 spares come in the pack |
| 1000 turns | About 4,300 load cycles per tooth at 0.3 MPa, against a fatigue limit of about 12 MPa. Axle wear is about 0.02 µm. Wear isn't a concern |
| Forcing a jammed mechanism | Teeth at 1.2 MPa. Safety factor about 40 |
| Knocking a needle sideways | The needle bends at 0.35 N first. The post neck sees 8.8 MPa, safety factor about 2.3 |

Care: tap it out and brush off coffee fines now and then. Rinse in lukewarm water only:
PLA softens around 55 °C, so no dishwasher. If it's likely to be dropped on stone, print it
in **PETG**, which bends instead of shattering.

## Needles

Gearspresso is made for **0.4 mm 3D-printer nozzle-cleaning needles**: the common 30-pack of
80 mm stainless needles, each 0.4 mm wire with a 30 mm × 1.5 mm knurled handle (about 50 mm
of bare wire). One needle makes one Gearspresso needle, so a pack covers all 14 with 16 spares.
Skip the 0.2 mm version: it's too floppy to rake and too thin for the holes to grip.

Every needle hole is a **blind hole 13.5 mm deep from the bottom**: 6 in the 14-tooth gear,
4 in the 20-tooth gear and 1 in each of the 4 carrier posts. A needle pushed up until it stops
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
   pliers help. If one is loose, put a tiny drop of CA glue at the hole mouth and keep it away
   from the teeth.
5. **Check the tips.** Look along the needles: every tip should line up. If a tip feels sharp,
   touch it flat on fine sandpaper so it can't scratch the basket.

To change the protrusion later, pull a needle out with pliers and cut a new one.
