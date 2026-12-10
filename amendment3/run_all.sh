#!/bin/zsh
# Amendment 3 study runs, in the frozen order: main set, then adaptive set, each followed by the frozen analysis.
# Usage (from anywhere): caffeinate -dimsu zsh "<path>/sandbox/amendment3/run_all.sh"
set -e
cd "${0:A:h:h}"
for d in results/a3_main results/a3_adaptive; do [[ ! -e $d ]] || { echo "$d already exists: move it aside first"; exit 1; }; done
python3 -I amendment3/run_a3.py data/main results/a3_main qwen3:30b-a3b > results_a3_main.log 2>&1
python3 -I amendment2/analyse_a2.py data/main results/a3_main > results/a3_main/analysis_stdout.txt 2>&1
python3 -I amendment3/run_a3.py data/a2_main results/a3_adaptive qwen3:30b-a3b > results_a3_adaptive.log 2>&1
python3 -I amendment2/analyse_a2.py data/a2_main results/a3_adaptive > results/a3_adaptive/analysis_stdout.txt 2>&1
echo "Amendment 3 finished"
