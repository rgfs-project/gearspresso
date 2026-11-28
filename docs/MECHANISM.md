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

Housing ⇄ gears (chevrons) ⇄ carrier (cone heads). Every pair of parts is separated by
**at least 0.2 mm** on the exact CAD faces, checked by SolidCraft's `inspect.clearance`.

## Why it needs no supports

| Feature | How it prints |
|---|---|
| Gears | Bodies start on the bed. Tooth bottoms are chamfered at 45°. |
| Housing | The spigot is a plain ring on the bed. The shoulder and the inside flare are both 45°. Ring tooth bottoms are chamfered at 45°. |
| Axles | Start on the bed inside the countersink, so the cone head overhangs at only 45°. |
| Carrier web | Straight bars between two axle or post columns: plain bridges, never cantilevers. Gap above the gears is 0.8 mm, for bridge sag. |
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

## Print settings (FDM)

* 0.4 mm nozzle, 0.12–0.16 mm layers, PLA or PETG.
* Turn on elephant-foot compensation (~0.15 mm). The axle feet sit 0.45 mm from the
  countersinks at the bed.
* No supports, no brim inside the housing. Bridging fan at 100 %.
* After printing, hold the housing and twist the knob firmly once to break any light
  first-layer tack. It should then spin freely.

## Needles

* 0.3–0.4 mm stainless needles. 3D-printer nozzle-cleaning needles (0.4 mm) work well.
  So do 0.30 × 40 mm acupuncture needles with the handle cut off.
* The holes are modelled at 0.7 mm and usually print around 0.4–0.5 mm. Push each needle
  through from the top until about 18–20 mm protrudes below the gear. A drop of CA glue
  on top locks it.
* Flat-grind or blunt the tips so they don't scratch the basket.
