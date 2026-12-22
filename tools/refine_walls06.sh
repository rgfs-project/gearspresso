#!/bin/bash
# (Ran on wdtsim.py before revision 6 widened its carrier-needle rules: check out commit 9c98dd1 to repeat it.)
# Revision 5 layout search: 0.6 mm walls around every needle hole (wdtsim HOLE_WALL / HOLE_WALL_MIN = 1.0).
# Starts: the best 0.8 mm-wall layouts (refine_walls08.sh) and a 15T rim gear.
cd "$(dirname "$0")"
run() { W4=3 WR=4 python3 refine.py ../results/$1.json 420 $2 ../results/walls06_$2.json 0.25 >> ../results/refine_walls06.log; }
run walls08_18_54 61 & run walls08_18_54 62 & run walls08_16_52 63 & run walls06_start_15 64 &
wait
