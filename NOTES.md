# Garage lounge: Blender build

One room that holds a classic-car bay, a workshop wall, a creator desk and a lounge.
The whole scene is built by `garage.py`. Change a number there, re-run it, and you get a new render.

## Run it
- Needs Blender 5.x. Either:
  - the Python package `bpy` (what I use here), or
  - the Blender app: `blender -b -P garage.py -- preview`
- Commands:
  - `python garage.py preview` makes quick 768x432 (16:9) shots in `renders/`: `wide`, `car`, `desk`, `beanbag`, `forest` (about 9 min on 4 CPU cores; most of it is building the forest).
  - `python garage.py final` makes the same shots at 1920x1080, 64 samples with denoising (about 15-20 min per shot on CPU; seconds on a good GPU). `SAMPLES=128` for cleaner shots.
  - `python garage.py blend` saves `garage.blend` with the shutter animated: closed (frames 1-30), rolling up, fully open at frame 150. Use it to script the video.
  - `python garage.py rays` is a debug check: it casts rays from the floor toward the sun and lists what blocks them.
  - `./render_finals.sh` runs the whole overnight queue of finals and the photo finish.
  - `python postfx.py in.png out.png` adds the photo finish: glow, warm grade, vignette, lens fringing and grain.
- Switches (environment variables), e.g. `LIGHTING=sunset SHUT=0.45 CAMS=forest,wide python garage.py final`:
  - `LIGHTING` = `sunrise` (default) or `sunset`.
  - `SHUT` = how open the shutter is: 1 fully open (default), 0.45 half, 0 closed.
  - `CAMS` = which cameras to render (comma list, rendered in that order). Default: all seven (`wide`, `car`, `desk`, `beanbag`, `forest`, `cabinet`, `lenses`).
  - `HAZE` = 1 adds faint dust in the air so the sun shows as shafts. Off by default: at 64 samples it leaves blotchy noise on the paint.
  - `LEFT_DOOR` = angle of the cabinet's left glass door (0 shut; `-165` folded back, used for the lens close-up). `SPOT_GAIN` = multiplier for the cabinet pin spots (3 for the lens close-up). `render_lenses.sh` sets both.
  - `LENS_CAM` = lens close-up camera `x,y,z,tx,ty,tz,mm` (x relative to the left wall); `LENS_F` = its f-stop.
  - `BORDER=xmin,xmax,ymin,ymax` renders only part of the frame (saved as `_crop.png`), for quick full-size checks.
- Output names: `renders/garage_<camera>_<lighting>[_shutNN]_<mode>.png`, plus `_post.png` after the photo finish.

## Main settings (top of garage.py)
- **Room size:** `X0, X1, Y0, Y1, H`. About 10.2 x 8.4 m, with a 3.6 m ceiling.
- **Shutter:** `DOOR` sets the one roller shutter on the left wall. The curtain slides up inside the wall; `set_shutter(fraction)` moves it.
- **Sun:** `SUN_EL, SUN_AZ` (10 degrees high, from beyond the shutter). The `SKY` table sets sun colour, strength and sky level for sunrise and sunset.
- **Forest:** `palms.py` builds 6 palm variants; garage.py scatters 700 of them plus about 1500 scanned plants, and keeps a "sun corridor" clear so the low sun reaches the room as trunk-striped light.
- **Cameras:** `CAMS`, each with a position, a point it looks at, and a lens in mm (24-32 mm), f/2.8 with focus at 3/4 of the distance.

## Helper scripts
- `palms.py`: procedural palm trees (curved ringed trunk, fronds with see-through leaflets, dead fronds, coconuts).
- `make_rug.py`: makes `assets/rug_persian.png`, an original Persian design built knot by knot, with fading and wear.
- `make_beanbags.py`: cloth simulation of bead-filled bean bags; saves `assets/models/beanbags.blend`.
- `make_print.py`: renders the 911 rear print that hangs above the desk (`assets/print_911_rear.png`).

## The car
- `assets/models/porsche911.usdz` is the model you uploaded ("Porsche 911 with interior", from Sketchfab).
  - It is the **modern 992 Turbo S**, not the classic shape.
  - It's kept at its true size (4.53 m) with one door open.
- **Licence:** check the Sketchfab page. If it's CC-BY, add the author's credit wherever the renders are shown.
- To use a different car, put it at `assets/models/porsche911.glb` (or `.usdz`, `.gltf`, `.fbx`, `.obj`) and delete the old file.
  - The script finds the car's long side, keeps true size if it's already in metres, and parks it in the bay.
  - Heading is the last number in the `place_car(...)` line. 174 means nose toward the camera.
- If no car file is present, Poly Haven's covered car is used.
- For the classic look: a 1964–1989 911, in glTF/GLB or USDZ, licence CC-BY or CC0.

## Desk models
- **Monitors:** "Basic PC Monitors" by Sousinho, from Sketchfab, licensed CC-BY 4.0.
  - Credit line required: *This work is based on "Basic PC Monitors" (https://sketchfab.com/3d-models/basic-pc-monitors-58a2dba70e4f4752962ee98a9d6827be) by Sousinho, licensed under CC-BY-4.0.*
  - The script finds each screen panel and puts our own images on it: `screen_wide.png`, `screen_left.png` and `screen_right.png` in `assets/`.
- **Gaming PC upload:** not used. It's a low-detail model with missing textures and no licence file. The glass-sided tower (vertical graphics card plus liquid CPU cooler) is built in code.

## Lens and camera cabinet (`lenscab.py`)
- Walnut and glass display cabinet, 1.2 x 0.38 x 2.0 m, against the left wall beside the shutter. Felt-lined shelves, brass edges, LED strips, a pin spot over each piece, brass label plates, a hygrometer, two drawers.
- Contents: 10 lenses, 4 cameras, 1 drone.
  - Your uploads: Camera_Lens.usdz (two zooms), camera-lens.zip (`lence.blend`, the upright zoom; its photo of a lens front is replaced by real glass), Speed_Graphic_Camera.usdz, Old_8mm_Camera.usdz (Keystone), anafi-parrot.zip (drone).
  - Built in code: 5 vintage primes, a cine prime, a telephoto on cradles, a mirrorless camera with kit lens, a cinema camera, lens caps.
- Licences for the uploaded models: check each model's source page and credit the authors if required.

## Robot (`robot.py`)
- Your upload `fixer-robot.zip` (Fixer.fbx). Its red parts are repainted in the car's red clearcoat; the rest keeps its own textures. It stands behind the car with its tool arm over the engine lid.
- Licence: check the model's source page.

## Materials and credits
- All photo-scanned textures, the garden sky, and the scanned props come from **Poly Haven** (CC0, no credit required):
  - Textures: brick_wall_001, concrete_wall_008, concrete_floor_worn_001, corrugated_iron_02, weathered_brown_planks, painted_metal_shutter, rough_linen, brown_leather, fabric_leather_02, smooth_concrete_floor, brown_mud_leaves_01, forest_ground_04, white_oak_veneer, plywood.
  - Skies: qwantani_sunrise_puresky, qwantani_sunset_puresky.
  - Plants: fern_02, calathea_orbifolia_01, shrub_03, pachira_aquatica_01, island_tree_02.
  - More props: sofa_02, book_encyclopedia_set_01, steel_frame_shelves_02, metal_jerrycan, korean_fire_extinguisher_01, wall_clock, oil_tin, lubricant_spray, leather_cleaner_can, metal_trash_can, Camera_01, oil_drum.
  - Props: ceiling_fan, caged_hanging_light, industrial_wall_lamp, metal_tool_chest, tool_cart, metal_toolbox, old_tyre, tire_pump, desk_lamp_arm_01, portable_cassette_player, wrenches, hammers, industrial_coffee_table, mid_century_lounge_chair, potted_plant_02, covered_car.
- Made in code:
  - room structure, shutter rig, steel columns and beams, spiral ducts, workbench, shelves, records, desk, glass-sided PC, Mac Studio-style box, office chair, road bike, framed jersey, oil stains;
  - palm trees (`palms.py`), the Persian rug design (`make_rug.py`), cloth-simulated bean bags (`make_beanbags.py`);
  - poster art, jersey and screen images (all original, no brand logos). The 911 print is a render of the car model in the scene.
- Blender's own procedural noise is used for grime, wear and beanbag folds.

## Earlier versions
- `/tmp/.../garage_v1.py` and `garage_v2_plywood.py` were scratch copies and may be gone.
- The current file is the rugged version.
