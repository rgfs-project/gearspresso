#!/bin/bash
# needle-budget sweep: 4 parallel workers
cd "$(dirname "$0")"
jobs=()
for b in 10 12 14 16 18; do for c in 1 2; do jobs+=("$b $c"); done; done; jobs+=("12 1" "14 1" "16 1")
printf '%s\n' "${jobs[@]}" | xargs -P 4 -L 1 bash -c 's=$RANDOM; python3 optimize.py $0 $1 300 $s ../results/sweep_$0_$1_$s.json >> ../results/sweep.log'
