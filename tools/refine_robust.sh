#!/bin/bash
cd "$(dirname "$0")"
for s in 31 32 33 34; do
  W4=3 WR=4 python3 refine.py ../results/gearspresso_final.json 420 $s ../results/robust_14_$s.json 0.25 >> ../results/refine_robust.log &
done
wait
