#!/bin/bash
cd "$(dirname "$0")"
for s in 41 42 43; do
  W4=3 WR=4 python3 refine.py ../results/lean_start.json 420 $s ../results/lean_14_$s.json 0.25 >> ../results/refine_lean.log &
done
wait
