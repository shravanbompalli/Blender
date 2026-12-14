# Running the garage scene on your own computer

## What you need
- Blender 4.2 or newer (built and tested on Blender 5.3).
- Keep the folder layout as it is: `garage.blend`, the `.py` scripts and the `assets/` folder side by side.
  All textures and models load from `./assets` with relative paths.

## First time: build garage.blend
`garage.blend` is not stored in the repo (it is about 230 MB, over GitHub's file limit).
Build it once from the scripts, in the repo folder:

```bash
blender -b -P garage.py -- blend
```
This takes a few minutes and writes `garage.blend` next to the scripts, in your own Blender version.

## Look at it
1. Open `garage.blend` in Blender.
2. Cameras: `cam_wide`, `cam_car`, `cam_desk`, `cam_beanbag`, `cam_forest`, `cam_cabinet`, `cam_lenses`.
   Select one in the Outliner, then View > Cameras > Set Active Object as Camera (Ctrl+Numpad 0).
3. The roller shutter is animated: frames 1-30 closed, 30-150 opening, open after that (240 frames total).
4. Render engine is Cycles. On a Mac: Edit > Preferences > System > Cycles Render Devices > Metal, then
   set Render Properties > Device to GPU. It is much faster than the CPU this scene was built on.

## Rebuild or re-render from the scripts
The scene is built from scratch by `garage.py` (it also runs `lenscab.py`, `robot.py`, `palms.py`).

```bash
# preview: 768x432, quick check
blender -b -P garage.py -- preview
# final stills: 1920x1080, saved in renders/
blender -b -P garage.py -- final
# rebuild and save garage.blend (with the shutter animation)
blender -b -P garage.py -- blend
```

Settings are environment variables put in front of the command:

| Variable   | Values                                   | Default  |
|------------|------------------------------------------|----------|
| `LIGHTING` | `sunrise` or `sunset`                    | sunrise  |
| `SHUT`     | 0 (closed) to 1 (fully open)             | 1        |
| `CAMS`     | comma list, e.g. `wide,car,lenses`       | all      |
| `SAMPLES`  | Cycles samples for final                 | 64       |
| `HAZE`     | 1 turns the light haze on (noisier)      | 0        |

Example: `LIGHTING=sunset SHUT=0.45 CAMS=forest blender -b -P garage.py -- final`

`render_finals.sh` is the batch script from the build machine (it runs Blender as a Python module).
On your computer, use the single `blender -b -P` commands above instead.

## Grain and finish pass (optional)
`postfx.py` adds film grain, a soft vignette and slight lens softness to a render:
```bash
pip install numpy pillow
python postfx.py renders/garage_wide_sunrise_final.png renders/garage_wide_sunrise_final_post.png
```

## Using the Blender MCP connector with Claude (local only)
1. Install the BlenderMCP add-on in Blender (Edit > Preferences > Add-ons > Install from disk).
2. In the 3D viewport press N, open the BlenderMCP tab, click Connect.
3. In the Claude desktop app, start a local session (not a cloud one) and turn on the Blender connector.

## Files
- `garage.py` main scene · `lenscab.py` lens and camera cabinet · `robot.py` red robot · `palms.py` forest
- `make_beanbags.py`, `make_rug.py`, `make_print.py` helper builders
- `renders/` final stills (`*_final_post.png` are the finished versions)
- `NIGHT_LOG.md` every round of changes and decisions · `NOTES.md` asset credits
