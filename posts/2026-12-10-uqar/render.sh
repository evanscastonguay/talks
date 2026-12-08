#!/bin/sh
# Render editable vector source using librsvg; create a true 360 px phone preview.
set -eu
cd "$(dirname "$0")"
command -v rsvg-convert >/dev/null
rsvg-convert --width 1080 --height 1350 context.svg --output context.png
rsvg-convert --width 360 --height 450 context.svg --output phone-preview.png
