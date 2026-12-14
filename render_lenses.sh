#!/bin/bash
# The lens close-up: both cabinet doors open and brighter pin spots, for this shot only.
cd "$(dirname "$0")"
PY=${PY:-/tmp/claude-0/s/019626244341/scratchpad/bl/.venv/bin/python}
LEFT_DOOR=-165 SPOT_GAIN=3 LIGHTING=sunrise CAMS=lenses $PY garage.py final 2>&1 | grep -E "SAVED|Traceback|Error:"
$PY postfx.py renders/garage_lenses_sunrise_final.png renders/garage_lenses_sunrise_final_post.png
