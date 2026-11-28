#!/bin/bash
cd "$(dirname "$0")"
for s in 11 12 13 14; do
  W4=3 python3 refine.py ../results/refined_14_a.json 300 $s ../results/final_14_$s.json 0.25 >> ../results/refine2.log &
done
wait
