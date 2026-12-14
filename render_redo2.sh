#!/bin/bash
# Second pass after the main queue: re-render the sunrise stills made before the brick-size and darker-bark fixes.
cd "$(dirname "$0")"
PY=${PY:-/tmp/claude-0/s/019626244341/scratchpad/bl/.venv/bin/python}
while kill -0 11602 2>/dev/null; do sleep 30; done
echo "=== $(date +%H:%M) redo sunrise: all five views (real brick size, darker palm bark)"
env LIGHTING=sunrise CAMS=wide,car,desk,beanbag,forest $PY garage.py final 2>&1 | grep -E "SAVED|Traceback|Error:"
for f in renders/garage_*_final.png; do
  p="${f%_final.png}_final_post.png"
  [ "$f" -nt "$p" ] && $PY postfx.py "$f" "$p"
done
echo "=== $(date +%H:%M) redo done"
