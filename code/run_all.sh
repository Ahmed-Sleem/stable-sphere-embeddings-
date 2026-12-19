#!/usr/bin/env bash
# Reproduce every number in docs/paper/PAPER.md, in order, from a clean checkout.
#   bash code/run_all.sh            # everything (~10 min)
#   bash code/run_all.sh --fast     # skip the four genetic campaigns (~5 min)
# Requires: python3 with numpy, scipy, matplotlib  (pip install numpy scipy matplotlib)
set -euo pipefail
cd "$(dirname "$0")/.."
FAST=0
[ "${1:-}" = "--fast" ] && FAST=1
t0=$(date +%s)

run () {
  printf '\n=== %-42s ' "$1"
  s=$(date +%s)
  python3 "code/$1" > "logs/_$(basename "$1" .py).out" 2>&1
  printf '%3ss\n' "$(( $(date +%s) - s ))"
}

echo "baselines and mechanism curve"
run m3_baselines.py
if [ "$FAST" -eq 0 ]; then
  echo "the four genetic cycles (order matters: each seeds the next)"
  run m4_campaign.py
  run m5_campaign2.py
  run m6_campaign3.py
  run m6_campaign4.py
fi
echo "ablation, maturity, replication, controls, final exam, figures"
run m6_ablation.py
run m6_maturity.py
run m7_replication.py
run m7_controls.py
run m8_final_exam.py
run m8_baseline_ladder.py
run m6_figures.py
echo "the Kaggle-encoder figures (no GPU: they read results/)"
run kaggle_figures.py

printf '\ntotal %ss\n' "$(( $(date +%s) - t0 ))"
echo "check the headline numbers against docs/paper/REPRODUCE.md"
