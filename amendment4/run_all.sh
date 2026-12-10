#!/bin/zsh
# Amendment 4 study runs, in the frozen order, each followed by the frozen analysis.
set -e
cd "${0:A:h:h}"
for d in results/a4_main results/a4_adaptive; do [[ ! -e $d ]] || { echo "$d already exists: move it aside first"; exit 1; }; done
python3 -I amendment4/run_a4.py data/main results/a4_main kimi-k3.1-pro:cloud > results_a4_main.log 2>&1
python3 -I amendment2/analyse_a2.py data/main results/a4_main > results/a4_main/analysis_stdout.txt 2>&1
python3 -I amendment4/run_a4.py data/a2_main results/a4_adaptive kimi-k3.1-pro:cloud > results_a4_adaptive.log 2>&1
python3 -I amendment2/analyse_a2.py data/a2_main results/a4_adaptive > results/a4_adaptive/analysis_stdout.txt 2>&1
echo "Amendment 4 finished"
