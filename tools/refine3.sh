#!/bin/bash
cd "$(dirname "$0")"
for s in 21 22 23 24; do
  W4=3 python3 refine.py ../results/spigot_start.json 330 $s ../results/spigot_14_$s.json 0.25 >> ../results/refine3.log &
done
wait
