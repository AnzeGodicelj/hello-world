#!/bin/bash
# Build one notebook from its source, execute it in a CLEAN kernel, and report the runtime.
# Usage: tools/run_notebook.sh 01_Foundations
set -e
cd "$(dirname "$0")/.."
python3 tools/py2nb.py src_py/$1.py notebooks/$1.ipynb
start=$(date +%s)
PREVAIL_STATIC=1 MPLBACKEND=Agg jupyter nbconvert --to notebook --execute --inplace --ExecutePreprocessor.timeout=1800 --ExecutePreprocessor.kernel_name=python3 notebooks/$1.ipynb 2>&1 | tail -2
echo "$1 executed in $(( $(date +%s) - start )) s"
