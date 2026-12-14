#!/bin/bash
# Final stills, most important first. Each line rebuilds the scene and renders the listed cameras.
# (Cameras render in the order listed.)
# The car close-ups (sunrise, sunset) are kept from before: the cabinet and the robot are outside that frame.
cd "$(dirname "$0")"
PY=${PY:-/tmp/claude-0/s/019626244341/scratchpad/bl/.venv/bin/python}
run() {   # run <env...>
  echo "=== $(date +%H:%M) $*"
  env "$@" $PY garage.py final 2>&1 | grep -E "SAVED|Traceback|Error:"
  for f in renders/garage_*_final.png; do
    p="${f%_final.png}_final_post.png"
    [ "$f" -nt "$p" ] && $PY postfx.py "$f" "$p"
  done
}
run LIGHTING=sunrise CAMS=lenses,cabinet,wide,forest,desk,beanbag
run LIGHTING=sunset  CAMS=wide,forest,desk,beanbag
run LIGHTING=sunrise SHUT=0.45 CAMS=forest,wide
run LIGHTING=sunrise SHUT=0.12 CAMS=forest
echo "=== $(date +%H:%M) saving the animated .blend"
$PY garage.py blend 2>&1 | grep -E "Traceback|Error:|Saved"
echo "=== $(date +%H:%M) done"
