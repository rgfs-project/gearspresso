#!/bin/bash
cd "$(dirname "$0")"
python3 refine.py ../results/sweep_16_1_29214.json 420 1 ../results/refined_16_a.json 0.25 >> ../results/refine.log &
python3 refine.py ../results/sweep_16_1_29214.json 420 2 ../results/refined_16_b.json 0.4 >> ../results/refine.log &
python3 refine.py ../results/sweep_16_2_15436.json 420 3 ../results/refined_16_c.json 0.25 >> ../results/refine.log &
python3 refine.py ../results/sweep_14_1_611.json 420 4 ../results/refined_14_a.json 0.25 >> ../results/refine.log &
wait
