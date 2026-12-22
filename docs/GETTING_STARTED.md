# Getting started

From an empty print bed to a stirred puck. Plan on an afternoon: about 40 minutes for the test
coupon, about 2 hours for the tool, and 15 minutes to fit the needles.

## What you need

| Item | Notes |
|---|---|
| FDM printer with a 0.4 mm nozzle | The clearances target a Creality Ender 3 V3 SE class machine. Anything that prints a calibrated 20 mm cube within ±0.1 mm will do. |
| PLA (or PETG) | About 29 g for the tool, 10 g for the test coupon, 5 g for the needle jig. One spool goes a long way. |
| 0.4 mm nozzle-cleaning needles | A 30-pack of 3D-printer nozzle-cleaning needles in **0.4 mm**. The 80 mm kind (1.5 mm handle) and the 70 mm kind (1.1 mm handle) both work: only the bare wire is used, and you need 20. **Don't buy the 0.2 mm version**: it's 16× floppier and bends permanently at about 1/8 of the load. See [MECHANISM.md](MECHANISM.md#needles). |
| Flush cutters | To snip the handles off and cut the wire to length. Side cutters for electronics work well. |
| Small pliers | To push the needles home. |
| A 51 mm portafilter basket | Measure its inside depth, rim to floor, to pick the needle length. |
| Optional | Calipers (flow calibration, basket depth), a drop of thin CA glue (a loose needle), fine sandpaper (blunting needle tips). |

No screws, bearings, springs or glue are needed for the mechanism. It prints as one piece.

## The files

| File | What it is |
|---|---|
| [`cad/coupon/test_coupon.3mf`](../cad/coupon/test_coupon.3mf) | **Print this first.** A 120° slice of the real ring, a 14T gear like revision 4's needle gear (with a needle hole for a pull-out test), the carrier and a 31.6 mm bridge. 41 min, 10.3 g. |
| [`cad/spirographic_wdt_51mm.3mf`](../cad/spirographic_wdt_51mm.3mf) | **The tool (revision 7, the current design).** About 2 h 12 min, 30 g. |
| [`cad/variants/tight`](../cad/variants/tight) / [`loose`](../cad/variants/loose) | Revision 7 with smaller or larger clearances, for very accurate or very rough printers. |
| [`cad/needle_jig.3mf`](../cad/needle_jig.3mf) | Cut-to-length jig for the needles. |
| [`cad/alternatives`](../cad/alternatives) | Earlier designs (original, A, B, C, revisions 4 to 6), kept for comparison. Print revision 7 instead. |

## Steps

### 1. Calibrate flow

Over-extrusion is what fuses print-in-place parts, so do this before anything else. Run your
slicer's flow-rate calibration (OrcaSlicer: Calibration → Flow rate) and save the result to
the filament profile. Turn on elephant-foot compensation (0.15 mm). The full print settings are
in [MECHANISM.md](MECHANISM.md#print-settings-creality-ender-3-v3-se-creality-print-orcaslicer-or-cura).
In short: 0.2 mm layers, 2 walls, 15 % gyroid, no supports, no brim, bridges at 30 mm/s with
the fan at 100 %.

### 2. Print the test coupon

Print [`test_coupon.3mf`](../cad/coupon/test_coupon.3mf) as is. When it comes off the bed,
rock the carrier with a finger. Read the result:

| What you see | What it means | Next |
|---|---|---|
| Gear rolls along the ring after a firm first push | Your printer matches the design | Print the **standard** tool |
| Gear is welded to the ring or the base and won't free up | Your printer runs fat | Lower flow 2–3 % and reprint the coupon, or print the **loose** variant |
| Gear rattles, visible gaps in the mesh | Your printer runs thin or very accurate | The standard tool is fine; **tight** is an option |
| The bridge over the gear sags onto the collar | Bridge settings | Slow bridges, fan at 100 %. If it still sags, rebuild with `web_gap` 1.3 (see [cad/README.md](../cad/README.md)) |
| Carrier post broke off the web (the coupon still has posts; the tool has stiffer fins) | Weak layer bonding or the nozzle knocked it | Raise the hotend 5–10 °C, check Z offset |

### 3. Print the tool

Print revision 7 (or the variant the coupon pointed you to) flat on the bed, as is, with no supports.
The thin plate on the bottom is the dust floor: it's part of the carrier and turns with it.
Let the bed cool before you take it off.

### 4. First spin

Hold the housing and rock the knob back and forth with firm pressure, then turn it a few full
turns. That breaks the light first-layer tack and any stringing. After that it should turn
with one finger. If it is still stiff after a dozen turns, a mesh has fused: see the table above.

### 5. Cut and fit the needles

1. Measure your basket's inside depth. Needle protrusion ≈ depth − 5 mm (16 mm for most 20–22
   mm deep double baskets).
2. Print the [needle jig](../cad/needle_jig.3mf). Snip each needle's handle off, drop the wire
   into the matching jig hole tip first, and cut it flush.
3. Push each wire, cut end first, up into its blind hole from below until it stops: 7 in the
   two 17-tooth gears, 5 in the 16-tooth gear, 8 in the carrier's fins. The two holes nearest the rim lean
   outwards by 1.7° and 4.8°, so follow them rather than forcing the wire straight. The holes print snug.
   If one is loose, put a tiny drop of CA glue at the hole mouth, away from the teeth.
4. Look along the tips: they should all end at the same height.

Step-by-step pictures and the reasoning are in [MECHANISM.md](MECHANISM.md#needles).

### 6. Use it

Grind into the basket, drop Gearspresso on so the spigot keys into the basket and the shoulder
rests on the rim, and turn the knob twice. The first turn stirs the whole bed (99 % in the simulation, about 96 % once the print's own looseness is counted), the
second crosses it from other directions; a third does no harm. Lift it straight off, tap the basket, tamp.

### 7. Keep it clean

The dust floor keeps most grounds out, but fines still get through the 0.5 mm rings around the
gears. That's expected. After each session, tap it
upside down on the knock box and give it a few turns in the air. Once a week (or when it starts
to feel gritty) brush the teeth with a dry toothbrush, blow it out, or rinse it in lukewarm
water while turning, then let it dry fully. PLA softens around 55 °C: no dishwasher, no hot
water. See [MECHANISM.md](MECHANISM.md#coffee-grounds-and-cleaning).

## When something goes wrong

* **It binds after a few weeks:** oil and fines have built up. Rinse and turn it as above.
* **A needle bends:** pull it out with pliers and cut a spare.
* **A needle walks out:** glue it with a drop of CA at the hole mouth.
* **It was dropped on tile and now clicks:** a ring tooth has probably cracked. It may still
  work; if it skips, reprint. Drops onto stone are the tool's known weak point (see the report).
