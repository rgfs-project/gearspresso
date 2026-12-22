#!/bin/bash
# Revision 7 layout search: 1.0 mm of plastic around every needle hole, and coverage scored with the parts loose.
# 1_screen: whole carrier 0.6 mm off centre in 6 directions, needles 0.2 mm off (what the search's first form did: PLAY=0.6).
# 2_polish: carrier 0.4 mm off (where its rim fins touch the spigot bore), every gear another 0.6 mm off its axle, needles 0.2 mm off, 12 cases.
# 3_repolish: the 2_polish winner left thin gaps deep in the bed (its rim needles lean) and stirred the centre 1.5x the mean, so the
#           best 20-needle layouts were polished again with the 12 cases spread over four depths and a penalty on uneven stirring.
# 4_fins:   turn the carrier needles so they stand in fins, trading bridge length against that same loose coverage.
# The runs behind revision 7 are in results/rev7/search/. Runs are timed, so a re-run lands on similar layouts, not on the same one.
cd "$(dirname "$0")"; O=${1:-../results/rev7/search_rerun}; mkdir -p $O
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 GEAR_P="$(cat ../results/rev7_params.json)"
printf '%s\n' "16 3 1 200 71 $O/n16.json" "18 3 1 200 72 $O/n18a.json" "18 3 1 200 73 $O/n18b.json" "20 3 1 200 74 $O/n20a.json" \
  "18 4 1 200 75 $O/n18c.json" "20 3 1 200 76 $O/n20b.json" "18 3 1 200 77 $O/n18d.json" "20 4 1 200 78 $O/n20c.json" |
  PLAY=0.6 TILED=1 X1MIN=0.42 X2MIN=0.70 PX=0.2 xargs -P 4 -L 1 python3 search6.py
export PLAY=0.4 GEAR_PLAY=0.6 NDIR=12 X1MIN=0.45 X2MIN=0.75 PX=0.18
printf '%s\n' "18 3 1 280 81 $O/p18a.json $O/n18b.json" "18 3 1 280 82 $O/p18b.json $O/n18b.json" \
  "20 3 1 280 83 $O/p20a.json $O/n20b.json" "20 4 1 280 84 $O/p20b.json $O/n20c.json" | xargs -P 4 -L 1 python3 search6.py
export DEPTHS=4,8,12,16 X1MIN=0.47 X2MIN=0.76 PX=0.2
for r in "1.5 91 q1 p20a" "3 92 q2 p20a" "2 93 q3 n20b" "2 94 q4 n20a"; do set -- $r
  WCV=$1 python3 search6.py 20 3 1 270 $2 $O/$3.json $O/$4.json & done; wait
export WCV=1.5
for r in "q1 1" "q1 2" "q1 3" "q3 1"; do set -- $r; python3 arrange_fins.py $O/$1.json $O/g_$1_$2.json 70 $2 & done; wait
