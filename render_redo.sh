#!/bin/bash
# Second pass: waits for render_finals.sh, then re-renders the sunrise stills made before the print/car-camera fixes.
cd "$(dirname "$0")"
PY=${PY:-/tmp/claude-0/s/019626244341/scratchpad/bl/.venv/bin/python}
while pgrep -f render_finals.sh >/dev/null; do sleep 30; done
echo "=== $(date +%H:%M) redo sunrise car,desk,wide,beanbag"
LIGHTING=sunrise CAMS=car,desk,wide,beanbag $PY garage.py final 2>&1 | grep --line-buffered -E "SAVED|Traceback|Error:"
for f in renders/garage_*_final.png; do p="${f%_final.png}_final_post.png"; [ "$f" -nt "$p" ] && $PY postfx.py "$f" "$p"; done
echo "=== $(date +%H:%M) redo done"
