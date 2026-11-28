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

## Needles

* 0.3–0.4 mm stainless needles. 3D-printer nozzle-cleaning needles (0.4 mm) work well.
  So do 0.30 × 40 mm acupuncture needles with the handle cut off.
* The holes are modelled at 0.8 mm and print around 0.5–0.6 mm on a budget printer. Push each
  needle through from the top until about 18–20 mm protrudes below the gear. A drop of CA glue
  on top locks it.
* Flat-grind or blunt the tips so they don't scratch the basket.
