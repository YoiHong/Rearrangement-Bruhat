#!/bin/bash
set -euo pipefail

cd -- "$(dirname -- "$0")"
mkdir -p tmp/pdfs output/pdf output/png
python3 verify_math.py
xelatex -interaction=nonstopmode -halt-on-error -output-directory=tmp/pdfs main.tex
cp tmp/pdfs/main.pdf output/pdf/Bruhat_visual_samples.pdf
pdftoppm -scale-to 1800 -png output/pdf/Bruhat_visual_samples.pdf output/png/V
printf '\nRendered seven review pages in output/pdf and output/png.\n'
