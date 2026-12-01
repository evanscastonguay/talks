#!/bin/bash
# Puts every deck in presentation/ into <outdir>: the PDF and PPTX as they are,
# plus a lighter <name>-web.pdf for reading in a browser.
# Usage: scripts/build-slides.sh <outdir>
set -euo pipefail
out=${1:?usage: scripts/build-slides.sh <outdir>}
mkdir -p "$out"
shopt -s nullglob
for pdf in presentation/*.pdf; do
  case "$pdf" in *-web.pdf) continue ;; esac
  name=$(basename "$pdf" .pdf)
  cp "$pdf" "$out/"
  [ -f "presentation/$name.pptx" ] && cp "presentation/$name.pptx" "$out/"
  python scripts/build-web-pdf.py "$pdf" "$out/$name-web.pdf"
done
ls -l "$out"
