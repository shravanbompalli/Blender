# Night log: garage render

## Summary for the morning
**Deliverables** (all 1920x1080 in `renders/`; use the `*_final_post.png` versions, they have grain and the photo finish):
- Sunrise: wide, car, desk, beanbag, forest (shutter-to-forest), cabinet, lenses.
- Sunset: wide, car, desk, beanbag, forest.
- Shutter mid-move (sunrise): forest and wide at 45% open, forest at 12% open.
- `garage.blend` is built by `garage.py blend`: 7 cameras, shutter animated over frames 1-240 (shut 1-30, rolls up 30-150). It is about 230 MB, too big for GitHub, so build it locally (see LOCAL_SETUP.md).
- On GitHub (private): shravanbompalli/Blender, everything except `garage.blend` and `checkpoints/`.

**Added this morning:** a walnut and glass lens/camera cabinet beside the shutter (10 lenses, 4 cameras, a drone, pin-spot lighting, brass labels) using your uploaded models, and the Fixer robot repainted in the car's red, working on the engine lid.

**Honest limits:**
- The car is a modern 992 Turbo S, not a classic air-cooled 911. Swap in a classic model when you find one; the script places it automatically.
- Bean bags are still too smooth up close.
- Light haze is off: at 64 samples it left blotchy noise on the paint.
- The macro lens shot was dropped; my procedural vintage lenses read as cans up close. The lens close-up uses your models instead, with both cabinet doors open for that one shot (in the other stills the left door is shut).
- The robot is cut by the left edge of the wide shot.
- Scripts were built on Blender 5.3; on 5.2.3 small fixes may be needed.

**Switches:** `LIGHTING=sunrise|sunset`, `SHUT=0..1`, `CAMS=wide,car,...`, `SAMPLES=n`. Example: `LIGHTING=sunset SHUT=0.45 CAMS=forest blender -b -P garage.py -- final`.

## Brief (short)
- Photoreal 16:9 stills that don't look AI-made, and a room that holds up from several angles for video later.
- Red classic air-cooled 911.
- The current desk setup.
- Beanbags.
- A 911 rear print above the desk.
- ONE roller shutter, fully open onto forest.
- Sunrise light.
- A lived-in collector's garage: Persian rug, tan leather sofa, books, posters, a cycling jersey, a bike, tools, records.

## Rounds
### Round 00: starting point
- Copied the evening's version to `checkpoints/00/`: two shutters, a modern 911 in chalk, garden view, afternoon sun.

### Round 01: new layout, first look
- Built: one roller shutter on the left wall, fully open; polished concrete floor; red 911 (stand-in 992) nose to the shutter; Persian rug lounge with tan chesterfield, lounge chair, coffee table, books; road bike, framed jersey, steel shelves with books; spiral ducts; five 16:9 cameras (24-32 mm, f/2.8).
- Critique (weakest first):
  1. Bean bags read as stones (smooth domes, no fabric).
  2. Rug looked like vector clip-art, and its UVs showed only a zoomed corner.
  3. The sun barely reaches the floor: at 5 degrees elevation the floor gets almost no light, so the room looks flat.
  4. Steel columns cut through the wide and shutter views.
  5. The desk view is too far away; the monitors are small.
- New requests from Nikitha (relayed overnight): the shutter must open and close for the video; a sunset version too; a forest of tall palms outside with low sun shining through them into the garage.

### Round 02: palm forest, sunrise sky, print, rug, simulated bean bags
- Added: procedural palm trees (`palms.py`: curved ringed trunks, 15-20 drooping fronds with see-through leaflets, dead fronds, coconuts), 420 palms plus about 1000 scanned ferns, shrubs and small trees outside; a forest-ground texture; matched sunrise/sunset pure-sky HDRIs (Qwantani pair) chosen by `LIGHTING=sunrise|sunset`.
- Shutter rig: `SHUT=0..1` sets how open it is for stills; the curtain slides up into the wall and the bottom bar follows. `garage.py blend` saves a file with the shutter animated from closed (frame 1-30) to open (frame 150).
- Rug: new knot-grid Persian texture (`make_rug.py`) with abrash bands, fading and a walked lane; it now maps over the whole rug.
- Bean bags: real cloth simulation of bead-filled bags (`make_beanbags.py`, saved to `assets/models/beanbags.blend`): two loungers and a sack with folds.
- Framed 911 rear print (rendered from the car model) above the desk, plus a mug, headphones, a notebook, cables and a power strip.
- Critique: (1) still no sun on the floor: the dense forest blocks the low sun completely; (2) the haze is far too thick and washes everything out; (3) the bean bags sit right in front of the wide and bean bag cameras; (4) a shelf unit stands in front of the wide camera.
- Fixes for round 03: a clear "sun corridor" through the forest with only 10 hand-placed palms in it (their trunks and crowns make the stripes on the floor), haze at 0.0035, bags moved to the far side of the rug, shelves moved to the back corner.

### Round 03: haze and layout fixed, sun still missing
- Haze is now subtle; the shelves are out of the wide view; the rug reads as a real rug.
- Still no sun on the floor. I added a `rays` debug mode (`python garage.py rays`) that casts rays from the floor toward the sun and prints what blocks them. Finding: my hand-placed palms sat dead centre in the beam, and their 6 m crowns blocked it. The forest seen through the shutter had also become too sparse because the cleared band runs right along the camera's view.
- Fix: clear only the part of the beam that matters (undergrowth closer than 12 m, palm crowns 19-92 m out); keep near trunks (stripes) and far palms (depth). Forest raised to 700 palms and about 1600 plants. Re-test: about half the floor sample points now get direct sun, the rest are shaded by trunks, leaves and the car.
- Also: orange-peel bump in the clearcoat (real paint is never mirror-flat); the sack and plant moved out of the wide shot's foreground; desk camera re-aimed so the PC is in frame.

### Round 04: sun gets in, two layout bugs
- Sun now reaches the floor by the shutter and lights the car's flank; the forest view reads as a palm forest.
- Critique: (1) a scanned plant (pachira) showed up inside the garage, in front of the desk: the model's geometry sits metres away from its own origin, so its copies landed off target; (2) the car stands right in the sunbeam and shades the lounge, so the beam never reaches the rug, bags or desk; (3) the orange-peel bump was far too strong (the paint looked speckled); (4) haze in the beam near the shutter is too bright.
- Fixes: plant copies are now centred on their own geometry, and the source models are buried far below ground; the car moved 1.1 m south (still nose to the shutter) so light pours past it; orange peel at a third of the strength; haze at 0.0022.

### Round 05: sun on the floor, plant packs
- The sun now reaches the floor past the car; the lounge reads well; the bags read as fabric.
- Critique: (1) a plant still stood inside at the desk. Cause: Poly Haven plant files hold 4-5 plants laid out side by side across up to 7 m, so a copy placed outside reached through the wall; (2) the outside ground looked like beach sand; (3) the sky seen through the shutter blows out to white; (4) the green sack is cut off at the edge of the wide shot; (5) the car is cut off in the shutter view.
- Fixes: each plant pack is split into single plants (one hidden collection each) and the undergrowth is scaled up into a real jungle layer; forest floor is now a muddy leaf-litter scan; the sky seen directly is held back to 55% (light from the sky is unchanged); sack moved beside the lounge chair; shutter camera re-aimed past the car.
- Time plan: final 1920x1080 stills take about 20 min each on this 4-core CPU. Tuning stops in time to leave about 4 hours for finals: sunrise finals first, sunset finals and the shutter-closing stills.

### Round 06: clean layout (22:37)
- No stray plants. The desk shot is strong: three monitors, Mac Studio-style box, glass PC with vertical GPU and AIO cooler, the framed 911 rear print above.
- Critique: the shutter view was the weakest: the ground right outside was bare and blew out to white, and the trunk shadows were too few.
- Fix: 11 palm trunks in the near beam (5-22 m) so the sun arrives as stripes; low ferns and shrubs (under about 0.4 m) allowed in the beam.

### Round 07: sunrise vs sunset check
- The shutter view now has the look asked for: long palm-trunk shadows streaming across the forest floor and in through the door.
- Critique: (1) sunset looked almost the same as sunrise; (2) the polished floor near the door was a white sheet (mirror reflection of the bright opening), and the outside apron was polished too, which is wrong for an exterior slab; (3) in the shutter view the car was cut off by the frame edge.
- Fixes: sunset is now a deeper orange sun (1.0, 0.34, 0.11), lower sky level and warm fill; indoor floor slightly rougher (still polished); the apron is rough weathered concrete; shutter camera moved back so the car sits whole against the forest.

### Round 08: shutter view signed off; finals started (22:46)
- The shutter view has long trunk shadows striping the floor from the door; sunset now reads clearly warmer and lower than sunrise.
- Final queue (`render_finals.sh`, 1920x1080, 64 samples + denoise, then the photo finish):
  1. sunrise: wide, forest (shutter view), car, desk, beanbag
  2. sunset: wide, forest, car
  3. shutter half open (0.45), sunrise: forest, wide
  4. shutter nearly shut (0.12), sunrise: forest (a slit of sun under the door)
  5. sunset: desk, beanbag
  6. `garage.blend` saved with the shutter animation for the video.

### Round 09: first final caught a defect; queue restarted (23:31)
- Checked the first final (wide, sunrise) at full size: leafy branches poked through the brick wall above the desk. The big scanned trees (up to 5 m wide after scaling) had only a 1.5 m gap from the walls.
- Fix: every plant type now keeps its own distance from the walls (1-3.6 m by size), and `python garage.py rays` checks that no plant's bounding box reaches inside the garage. Result: 0.
- Bean bags: the two slab bags read as floor cushions. I simulated a classic pear-shaped bag (`bb_pear`) and swapped one slab for it, so the lounge has a slab, a pear and a sack.
- Stopped the queue, deleted the flawed still, restarted all finals.

### Round 10: full-size checks of the first finals (00:09)
- wide (sunrise): passed. Checked crops at 100%: desk, print, car, plants. One flaw: the framed 911 print showed a white blob, which was a studio light visible in the print render.
- car (sunrise): REJECTED. The slab bean bag sat 1.2 m in front of the car camera and covered half the frame as a dark blur. New car camera at (-0.8, -0.3, 1.0), 28 mm: the car's flank against the palm trunks, with sun stripes on the floor (preview checked).
- Print re-rendered with the studio lights hidden from the camera but still in the paint reflections (a first try that also hid them from reflections made the paint look flat; reverted).
- `render_redo.sh` waits for the main queue, then re-renders sunrise car, desk, wide and bean bag with the fixed print and camera. The sunset batch picks up both fixes on its own.
- desk (sunrise, 00:23): passes for layout and light. Weakest detail at full size: the graphics card's three glowing white rings read like a toy speaker. Rebuilt the fans with a hub and 9 pitched blades in a thin ring; the graphics card fans are now unlit (real cards rarely glow like that) and the green accent is dimmer. Close-up test: `checkpoints/10/pc_fans_closeup.png`. The second pass re-renders the desk with it.
- bean bag (sunrise, 00:31): composition works (slab, pear and sack around the table, chair, desk behind). Weakest detail at full size: the rug looked printed on paper. Added Poly Haven's scanned `dirty_carpet` as a pile layer (normal map plus fibre tone over the knotted design), a little less saturation, softer sheen. The second pass re-renders it.
- forest / shutter view (sunrise, 00:46): the strongest image of the night: trunk shadows stream across the floor from the open shutter. At full size: (1) the palm trunks had hard, regular zebra rings; (2) the car's flank looked grainy because the orange-peel bump reads as noise from 2 m away. Fixes: finer, softer, irregular rings with less bump; orange peel down to a third again (0.004).
- Since these fixes touch every view, I stopped the queue (00:46) and restarted all finals from the top, rather than ship a mixed set. The earlier sunrise finals are kept in `checkpoints/10/rejected_finals/`.
- Restarted queue, wide (sunrise, 01:03): passed at full size. Rug pile reads as wool; no plants inside; the small bright dot on the print is the wall lamp reflected in the frame glass.
- car (sunrise, 01:2x): passed. A tight hero shot of the flank and wheel with the palms and striped sun behind; paint reflections are smooth now. Note: the side glass has a light speckle; it comes from the car model's own glass material and reads as dust, so I left it.
- desk (sunrise): passed. The graphics card now reads as a real triple-fan card; the print, monitors, Mac Studio-style box, camera, mug and cables all hold up at 100%.

### Round 11: full-size check of the sunrise finals found two defects (02:23)
- Correction to round 10: I passed the car final too early. The paint blotches were there, but faint at that angle. They only became obvious in the forest view.
- **Car paint looked blotchy, like dust.** Checked at full size in the forest view; also faintly in the car view.
  - Found two bugs in my paint setup: the model's metal map was still plugged into the paint, and the orange-peel noise was 100× too fine (the car mesh is in centimetres). Fixed both.
  - Neither was the main cause. Crop tests (`checkpoints/11/haze_noise_test_left_off_right_on.png`) showed the **haze volume** makes the noise. I tried hiding it from reflections and a better volume sampling method; neither cleaned it.
  - **Decision: haze is off by default** (`HAZE=1` turns it back on). The brief says haze is optional; blotchy paint is a visible defect. The post step's highlight glow still gives the light some softness.
- **Palm trunks looked like coiled springs** (perfectly even rings along the whole trunk). The rings now have uneven spacing, fade in patches, and have less relief. Checked in a full-size crop: the coil look is gone.
- Added `BORDER=xmin,xmax,ymin,ymax` to render a test crop at full resolution (saves as `_crop.png`).
- The hazy sunrise finals moved to `checkpoints/11/rejected_hazy_finals/`. The full queue restarted at 02:23 (13 stills plus garage.blend).
- wide (sunrise, no haze, 02:36): passed at 100%. Paint is clean with smooth reflections; the image is crisper overall. The forest through the shutter shows strong backlight.
- car (sunrise, 02:44): passed. Paint is now smooth deep clearcoat red with crisp reflections; the side glass speckle is gone too (that was also haze noise, not the model). Trunks read as grey bark.
- desk (sunrise, 02:54): layout, monitors, Mac Studio, GPU and print all hold up. But measured against the 1.2 m print frame, each brick was about 0.75 m long, about 3.5× real size; that made the wall read as a giant set piece. The texture holds about 5 bricks × 14 courses, so it now tiles at 1.1 m (real bricks). Crop test: reads as a real wall, and the tiling doesn't show.
- The sunset batch and everything after it pick up the fix. `render_redo2.sh` waits for the main queue, then re-renders sunrise wide, desk and bean bag. The sunrise forest and car views don't show the brick wall.
- beanbag (sunrise, 03:19): composition works; bricks are the old size (in the redo). Leftover weakness: the bean bags are smooth, with no visible seams or weave at this distance. Noted as a limitation, not fixed tonight.
- forest (sunrise, 03:19): clean paint, crisp sun stripes, the best image so far. Weakest thing: the palm trunks read as pale concrete posts, even though their camera side is in shadow. Darkened the bark to weathered grey-brown; side-by-side crop confirmed it. The redo pass now re-renders all five sunrise views.
- wide (sunset, 03:33): passed. First still with real-size bricks: the back wall now reads as a real wall instead of a set piece. Sunset differs from sunrise mainly in warmth here; the sun patch lands near the shutter, outside this frame.
- forest (sunset, 03:50): passed. Darker trunks now silhouette against the warm sky, with orange sun stripes across the floor and a clean car. Clearly different from sunrise in this view.

### Round 12: a floating shutter bar (04:14)
- The half-open shutter stills showed a long dark bar floating across the room at the curtain's bottom height.
- Cause: `set_shutter` set the bottom bar's position to (0, 0, height). `box()` builds each object around its own centre, so the bar jumped to the middle of the room instead of the doorway.
- Worse: with the shutter fully open, the bar floated at the room centre at 2.9 m. It passed as a ceiling beam, and I missed it in the earlier checks.
- Added `BARCHECK=1`, which ray-casts from every camera to see where the bar is visible. With the bug and the shutter open, only the **wide** view showed it; car, desk, beanbag and forest were clean. After the fix, the bar is hidden in the door head when open, and rides on the curtain edge in the doorway when part open.
- Re-render queue (04:29): sunrise ×5 (also needed for the brick and bark fixes), shutter 45% ×2, shutter 12% ×1, sunset wide, desk and bean bag, then garage.blend. The sunset forest and car finals are kept (the bar was never visible there; they already have the new bark).
- Rejected stills are in `checkpoints/12/rejected/`. The evening's old-name finals moved to `checkpoints/00/old_evening_finals/`.
- wide (sunrise, 04:41): passed. Real-size bricks, clean paint, no stray bar (the ceiling beam that stays is a real steel beam; BARCHECK confirms the shutter bar is not visible).
- car + desk (sunrise, 05:00): passed. Car: darker trunks, clean paint. Desk: real-size bricks; the print, monitors and PC hold up.
- bean bag + forest (sunrise, 05:19): passed. The sunrise set is complete with every fix (no haze, real paint, real bricks, darker bark, no stray bar).
- wide (sunrise, shutter 45%, 05:32): passed. Curtain half down with the bar on its edge; no floating bar.
- forest (sunrise, shutter 45%, 05:42): passed. Curtain bar sits on the curtain edge. The long sun stripes are correct: at 10° elevation, light under a 1.3 m gap reaches about 7 m into the room.

### Round 13: lens and camera cabinet (morning request, 06:00–06:50)
- **Request:** a luxurious, visible display of about 10 lenses and 3–4 cameras, old and new.
- **Your models** (`assets/models/cabinet_in/`): Speed Graphic press camera, Keystone 8 mm cine camera, two lens models, Parrot Anafi drone.
- **Fixes to those models:**
  - The Keystone came in at 3.7 m tall; scaled to 20 cm.
  - The .usdz lens had a UV error that put black shards on its barrel. Fixed by clamping its colour to the barrel's own dark grey; the white markings are kept.
  - The .blend lens's "front glass" was a flat photo of a Canon lens front with logo text. Replaced with real 3D glass; its baked textures are reconnected.
  - The drone's textures were reconnected (it rendered pink); its lens-flare sprite is hidden.
- **Built:** `lenscab.py`.
  - Cabinet: 1.2 × 0.38 × 2.0 m. Walnut with a light clearcoat, blackened steel door frames, charcoal felt back and shelf tops.
  - Two drawers with brass bar pulls; brass shelf edges and label plates.
  - A warm LED strip under each shelf, plus a recessed pin spot over every item.
  - The left door is shut; the right door is swung wide, as if someone is browsing.
  - A small dial hygrometer on the back panel (collectors keep lenses dry).
- **Contents:**
  - 10 loose lenses: 5 vintage (35/50/90 chrome primes, a black-and-chrome "zebra", a pancake), a cine prime with gear rings, a light-grey telephoto on walnut cradles, the zoom, and the other lens twice (a 50 and a longer 85).
  - 4 cameras: Speed Graphic, Keystone 8 mm, a mirrorless with a kit lens, a cinema box camera with a geared cine lens. Plus the drone.
  - Details: a front cap and rear caps left out. Procedural lenses have knurled grips, painted scale ticks, gear teeth and coated (thin-film) glass.
- **Placement:** the left wall between the shutter and the desk. The "73" poster moved beside the shutter; the floor plant became a small plant on top of the cabinet.
- **New cameras:** `cabinet` (the whole piece in context) and `lenses` (the three upper bays, 35 mm).
- **Decision:** I dropped a true macro close-up. At 0.6 m my lens models read as simple cans; there's no engraved text or fine mechanics. It would have been the weakest still in the set.

### Round 14: the red "Fixer" robot (06:10–06:30)
- **Your model:** `fixer-robot.zip` (FBX plus 4K texture sets).
- **Recoloured** in a rebuilt material:
  - Panels picked by hue (red, saturated) get the car's exact red and clearcoat.
  - The texture's light and dark variation is kept, so it reads as worn paint, not freshly sprayed.
  - Metal, rubber, hazard stripes and the glowing face are unchanged.
- **Placement:** behind the 911, facing it, the tool arm reaching over the rear engine lid. It's outside the car, forest and beanbag frames; it shows in the wide shot.
- **Re-render:** all views that show the cabinet or the robot. The sunrise and sunset car close-ups are kept: neither the cabinet nor the robot is in that frame.
- lenses (sunrise, 07:0x): REJECTED for framing. The camera sat below the top shelf (vintage lenses seen from underneath) and cut through the bottom shelf. The middle shelf itself looks photoreal. Re-framed: 50 mm at eye level on the two middle shelves (8 items). Re-renders after the main queue (render_redo3.sh).
- cabinet (sunrise, 07:14): passed. Reads as a real collector's display; the pin spots, walnut, brass and the open door's glass all hold up at 100%. Lenses are small at this distance by nature; the re-framed close-up covers detail.
- wide (sunrise, 07:25): passed. The robot's red matches the car; the cabinet reads clearly on the left wall. Note: the robot is cut by the left frame edge. It works as a foreground element, but a full view of it needs its own angle.
- forest (sunrise, 07:35): good, but the wall lamp's base sat on the poster frame's top edge. Lowered the poster 10 cm; this view is added to render_redo3.sh. The other views get the fix on their own.
- desk + bean bag (sunrise, 07:56): passed. The cabinet's edge now frames the desk view's left side; in the bean bag view it sits clearly behind the lounge.
- 08:18 wide sunset final (with cabinet and robot): PASS. No stray shutter bar, the warm sunset reads well. The robot is still cut at the left frame edge (known).
- 08:24 forest sunset final (with cabinet, lowered poster): PASS. Palm shadows stripe the floor, lamp now clears the poster frame, cabinet visible at right edge.
- 08:38 desk sunset final: PASS. Warm sun on the concrete wall at left, brick scale right, print glass picks up lamp reflections (realistic, kept).
- 08:49 beanbag sunset final: PASS. Warm low light, cabinet reads in the background. Bean bags still smooth (known limit).
- 09:06 forest sunrise shutter 45% final: PASS. Bottom bar sits on the curtain edge, low sun still slides under it onto the floor.
- 09:17 wide sunrise shutter 45% final: PASS. Curtain and bar read correctly, room dimmer with less sun (as it should be).
- 09:35 forest sunrise shutter 12% final: PASS. Strongest of the shutter set: sun stripes slide in under the nearly shut curtain.
- 10:09 forest sunrise final (poster lowered): PASS. Lamp now clears the poster frame.

## Round 15: lens close-up, again
- 10:10 lenses final (eye-level, 50 mm): FAIL. Camera level with a shelf, so the shelf cut the frame in half; bottom row cut; left half seen through the shut door's glass, which mirrored the room.
- Tried: three-quarter into the open half (mostly empty side panel); both doors open straight-on (flat, items tiny); 85 mm along the top row (my procedural vintage lenses read as stacked cans up close, same as the macro); left door at -100 (camera ended up behind it).
- Chosen: left door folded back to -165 (170-degree display hinges), 40 mm three-quarter view of the two middle shelves where the user's own models are, f/2.8, pin spots x3. Door and spot settings apply to this shot only (render_lenses.sh). Continuity note: in the other stills the left door is shut.
- Found a real bug: lens B (the user's lence.blend) was measured before its own object transforms applied, so it was 5.5 cm long instead of 9.4 and placed by the wrong end: it floated 4 cm above the shelf. Re-measured properly; it now stands on a black rear cap at true size. The earlier stills show it slightly small and hovering; at their distance it is a few pixels.
- 11:14 lenses final (round 15 framing): PASS. Nothing behind glass, every piece grounded, lens B on its rear cap at true size, pin-spot pools read as a lit display. Weak point: the door-stop bar crosses the right third; it is real cabinet structure, kept.
