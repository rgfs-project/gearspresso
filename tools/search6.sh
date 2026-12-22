#!/bin/bash
# Revision 6 layout search. Stage 1 screens architectures, stage 2 starts from carrier needles that already tile
# the outer bed, stage 3 polishes the best 18-needle layouts, then the carrier needles are gathered into fins.
# Tidied from the runs behind revision 6: their real outputs and logs are in results/rev6/search/1_screen .. 5_final (the first
# two stages used an earlier form of the objective, so a re-run lands on similar layouts, not on the same one).
cd "$(dirname "$0")"; O=${1:-../results/rev6/search_rerun}; mkdir -p $O; export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
for n in 14 16 18 12; do for rc in "3 0" "3 1" "4 0" "4 1"; do echo "$n $rc 200 1$n $O/screen_n${n}_${rc/ /}.json"; done; done | xargs -P 4 -L 1 python3 search6.py
for k in 21 22 23 24 41 42 43 44; do echo "$((k == 24 ? 20 : k == 23 ? 14 : k % 2 * 2 + 16)) 3 1 400 $k $O/tiled_$k.json"; done | TILED=1 xargs -P 4 -L 1 python3 search6.py
for f in $O/tiled_4[13].json $O/tiled_22.json; do k=$((k+1)); echo "18 3 1 300 $k $O/polish_$k.json $f"; done | W2=3 X2MIN=0.77 PX=0.16 xargs -P 4 -L 1 python3 search6.py
b=$(grep -l . $O/polish_*.json | xargs -n1 python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["score"]["obj"], sys.argv[1])' | sort -n | tail -1 | cut -d' ' -f2)
for k in 61 62 63 64; do echo "18 3 1 240 $k $O/final_$k.json $b"; done | W1=10 W2=3 WCV=1.5 X2MIN=0.77 PX=0.16 xargs -P 4 -L 1 python3 search6.py
GEAR_P="$(cat ../results/rev6_params.json)" python3 arrange_fins.py $O/final_63.json $O/fins.json 45 2
