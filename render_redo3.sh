#!/bin/bash
# After the main queue: the re-framed shelves close-up, and the forest view with the poster lowered clear of the lamp.
cd "$(dirname "$0")"
PY=${PY:-/tmp/claude-0/s/019626244341/scratchpad/bl/.venv/bin/python}
while kill -0 14874 2>/dev/null; do sleep 30; done
echo "=== $(date +%H:%M) lenses close-up, re-framed"
env LIGHTING=sunrise CAMS=lenses,forest $PY garage.py final 2>&1 | grep -E "SAVED|Traceback|Error:"
for c in lenses forest; do $PY postfx.py renders/garage_${c}_sunrise_final.png renders/garage_${c}_sunrise_final_post.png; done
echo "=== $(date +%H:%M) done"
