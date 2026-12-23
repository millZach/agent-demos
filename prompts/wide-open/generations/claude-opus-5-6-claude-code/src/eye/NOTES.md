# eye: who was looking, and the first half of home (48.5 to 58.6 s, film frames 2910 to 3515)

## 23 December, 00:42: a picture no longer depends on the other frames of its run (done and proven)
- What it was: `animate()` left every place it had built in the scene. The great eye, the cup and the hall then stood in one world and the light calculation of one picture was shared between all of them. Probe `eye/_why.py`, film 5330: with the great eye AND the hall hidden the whole picture gets 1.67 1.67 1.47 (B G R) lighter, exactly the lead's number; with only their lamps or only their bodies hidden nothing changes. So it is no single lamp. (My reading, not proven: the light tree divides its samples over everything that shines, and the clamp then cuts more of the rare bright ones.)
- Repair: `scene._mine()` remembers which objects each place, veil and gold brings, `scene.show()` (from `update`) lets a picture see only what its own time needs, and gives the cup the sky of the room and the great eye and the hall the black one. `eye_shaft` "time" is now keyed in the great eye too, `eye_thread` "time" starts at 0: both had a value that came from the cup's keys.
- Alone against all in one run, mean colour: 5094 .00, 5120 .02 (was .84), 5180 .01, 5240 .01 (was 1.54), 5330 .00 (was 1.68).
- Where a layer comes or goes (4839/4840, 5331/5332, 5438/5439, 5537/5538) the step is like its neighbours: no jump.
- Against rough2: 5128 to 5316 had the cup alone and keep their look (middle of the picture within .7 at 5180 and 5240). 5096 to 5126 were made together with the great eye, 5318 to 5374 together with the hall: rough2 itself jumps there (5126/5128 +1.6 to +2.1, 5316/5318 -3.1 -2.2 -1.4 in the middle). Now they are as light as the rest: about +1.4 at 5120, about +4.4 +3.8 +3.2 at 5330.
- Pairs of touching runs: 5236-5240 against 5240-5244, picture 5240: mean colour .005; 5088-5096 (with the great eye) against 5096-5102, picture 5096: .011.
- **Second fault, found by the second list (film 5420, 5480): the falling drops of the hall.** `pour.animate()` laid each drop once per run along the way of the whole run. Now `_fly()` and `_along()` key the turn at every moment (`eye/_drops.py`: half of all steps under .26 degrees a frame). Before: `look/eye/_pour_0010.py`. Alone against all: 5420, 5480, 5560, 5577 mean colour .005 at most, no single pixel off by more than 10; touching runs 5404-5420 and 5420-5436, picture 5420: .005. 5420 against rough2: .14 at most.

**22:31 The first jump (3144.5) no longer shows. Render 3000 to 3175 again** (film 4816 to 5125). Mean difference at 1280x720: 3143/3144 6.07, 3144/3145 6.81, 3145/3146 6.75 (it was 11.4). The second jump: 3415/3416 2.07, 3416/3417 2.08, 3417/3418 2.09. Measure with `python eye/swap.py <folder> 3142 3143 ...`; side by side: `look/eye/_j2s.jpg`.
- `path.py`: `_join()` brings our look, from 51.0 s on, to exactly the way we look in the cup (the picture hopped by one degree); fastest turn 41.6 degrees a second. `_open()`: the lens is as good as shut at the jump and opens until 3170, so petals, bubbles and threads grow soft slowly.
- The window (`bake_window.py`, new `assets/eye_window.exr`): baked from the place of the jump itself, a little wider (`WIN`), hung 4.5 mm before the surface (`WZ`) so that it holds the rim too; petals, threads, specks and rays are no longer in it, they float before it anyway.
- Petals: the same material on both sides now (before, a run with the great eye in it took the dark petals of the iris, a run without it the pink ones); in the cup they lose the light of the pupil slowly (`lift`).
- `pinch.py`: the dark specks on the shirt were places in the sleeve seams where the two sides of the thin cloth touch. Smoothed, gone (`look/eye/specks_gone.jpg`).
- One place alone, final settings: 3183 20.7 s, 3252 16.9 s, both 3.6 GB.
- Versions before this: `look/eye/_path_2225.py`, `_cup_2229.py`.

**READY 22:05 (laptop clock, 22 Dec): 3145 to 3416 again, all of it** (film frames 5095 to 5374). Only `cup.py` changed. Contact sheet: `look/eye/rings.jpg`; clip of the first wave: `look/eye/d3.mp4`. The version before this: `look/eye/_cup_2140.py`.
- **The music in the drink** (`DROPS`, `wave()`, `m_drop()`, the loop in `m_surface()`): on beats 146, 148, 150 (3165.3, 3235.4, 3305.5) a golden drop touches the brew, always over the hair, and one round wave runs out at 66 mm a second. Over the face (`on_brew()` says where it stands on the surface) the wave is half as high and carries a third of the gold, so eyes and mouth stay readable. The first is strongest, the third is gone at 3340. Everything is keyed from time alone, so fractions work.
- **The tipping** (`drink()`): first sign at 3344, 15 % at 3376, half at 3400, from 3410 on as before. It never slows down before 3404. The wave of gold (`veil.py`) and the camera are unchanged.
- Seen with the real face at 640x360: 3162 to 3206 every 2nd frame, 3230 to 3272 every 3rd, 3300 to 3412 every 4th. No flicker, no black. In final quality: 3183 and 3252 (`look/eye/m2j/`), good.

**19:21 (laptop clock): 3384 to 3508, all of it** (points 1 to 4). 3509 to 3515 are unchanged.
- 1: the gold is there in every single frame from 3410 to 3420, no gap (`look/eye/_w4s.jpg`). Cause: my sheet of gold hung 2 cm before the camera, and the brew's surface came nearer than that; behind it the sheet cannot be seen. It hangs at 6 mm now.
- 2: the wave is thick honey with a clean lip and no longer a lens. Seen with the real face in the new rough frames 3394 to 3420 at 19:40: the smile goes under softly, no second mouth, no gap (`look/eye/_r2s.jpg`).
- **3424 to 3450 have to be rendered again too:** the old pictures show the old, narrower hall and would jump against 3452.
- 3: the eye of light is seen from 3462 and grows evenly in the picture, twice as big every 14 frames, everything at 3508 (`eye_size()` in pour.py keys its size from our distance). For that it is much bigger now and stands at the end of a wider hall, the two curtains before it part in .8 s. Our flight is the same. 3508 to 3515 are the same gold as before. Seen: every 4th frame 3450 to 3506, 3507, 3508 (`look/eye/v10`).
- 4: the zigzag on the heart was a jump in the texture where it closes round the back. Gone, seen at 3466, 3470, 3474.

18:20, the lead changed `scene.py`: the gold of world 7 opens over 62 frames (`veil(S["cam"], last=3006)`, called for `f0 < 3008`). Keep these two lines.

## Where it stands (newest first; the lead's full lists are in TODO.md)
**Done**
- **17:50 calm flight, after Zach's new direction (in).** `lead/speed.py eye`: nothing turns faster than 40 degrees a second (the two lines it prints at 52.41 and 56.94 s are the jumps between the places, hidden: same picture on both sides, or the wave). Into the pupil: one long curve from 50.4 to 52.4 s, at most 39 a second, speed 1.6 to .9 without a dent. The honey: one glide, 42 degrees in all, at most 37 a second, roll under 3 degrees; a curtain, a wide hall with the heart on our right (one beat of `clock.MUSIC`), two curtains, one eye of light that opens from 57.8 s. The change at 56.94 s: the gold rises from below like a wave from 56.5 s (`veil.py`), is everything at 56.92 s, clears from below until 57.45 s.
- **17:42 the new ending (`lastgold.py`): this part ends at frame 3515.** The eye of light in the honey is full of world 7's liquid gold (worlds2's own `golden`, same size, same head sway, driven by the frame number), a plane on the camera lets it open over the rim (3500 to 3512), and 3512 to 3515 are that gold and nothing else. The room goes on in it at 3516. No dissolve any more, `assets/eye_room` is no longer used. The heart now beats with the music (`clock.MUSIC`), and so do the rings in the roof.
- **17:09 STILL 4, approved by the lead: `look/eye/still4/3354.jpg`** (real `--final`, 16.4 s, 3.4 GB; copy `look/eye/still4_v3.jpg`). Since then only the threads of light on the wall are finer and fainter and the white slivers at the rim are closed.
- **The great eye, 48.7 to 52.4 s** (`great.py`, `lids.py`): comes out of the liquid gold of world 7 (`worlds2.veil`, called in scene.py), looks past us, notices us at 49.49 s, pupil springs open, lower lid smiles. Skin, lashes, moist corners, the maloca's opening mirrored in it. Pupil gold, never black; in it petals, pearls, golden threads and our face, which already smiles.
- **Honey full of light, 52.4 to 55.3 s** (`cup.py`: `honey()`, `drifting()`, `fogged()`): gold to amber with a breath of rose and green, threads of light on the wall, opal bubbles, petals. All of it lies deeper than we are at 55.3 s, so the laugh stays clear. `quiet_smile()` lets her smile from the first sight on; from 54.6 s it is the acting of `face`, untouched.

**Small check of the wave in the light slot:** `export PLAIN=1 LOOSE=1; tools/b light src/render.py -- eye 3398-3420 ...` (stand-in head and roof, 1.6 GB; `PLAIN` without `LOOSE` stops the run, so it cannot get into the film).

**Small checks without a card:** `python eye/dry.py` (laptop, a make-believe Blender: slips in the code, what the camera comes near), `eye/check_build.py` (farm, processor only), `python eye/_spd.py 50 52.9 .1` (speed and turning).

**Run again before the final**
- `tools/b eye/bake_window.py` (20 s, 3 GB) whenever face, roof, sky or surface change: the view in the pupil, `assets/eye_window.exr`.

**Open**
- Final settings, measured 22:10 in one run that held every place at once (6.1 GB; each place alone needs less, the cup alone was 3.4 to 3.7 GB before the new face): 2960 13.1 s, 3060 15.8 s, 3440 15.8 s, 3183 27.7 s, 3252 24.9 s. Before the new face and the waves the cup took 14 to 16 s (3200, 3354, 3398); not found out how much of the rest is the face, the waves or a shared card. Pictures: `look/eye/m2j/`.
- Clips to look at: `look/eye/mo_great.mp4`, `mo_cup.mp4`, `mo_pour.mp4` (before the last change of the opening), `end2.mp4`. No flicker, no black frame in any of them (`eye/motion.py`).
- 17:38 the tipping (56.5 to 56.8 s): our shirt was seen twice beside the brew; the surface now stays at the rim at our lips. To be looked at: frame 3398 and 3403.
- 17:25 **a crash found and fixed:** frame 3062 stopped the graphics card every time ("Illegal address ... shader_eval_curve_shadow_transparency"). Cause: the see-through hair strands of the veins in the white of the eye. They are opaque now and 3054 to 3142 run through. Whoever sees the same message: look for hair curves whose material has a Transparent BSDF.
- **17:28 the rush after the lead's note of 17:23 is in** (`pour.py`, `path.py`): long closed ribbons with thick round lips instead of loose sheets, smooth folds, ever faster until 58.62 s, the opening ahead with the room in it (58.0 to 58.3 s), then moving gold light (`golden_light()`), clean to 3522. 3418 to 3508 seen as a clip before the last change of the opening (earlier, wider, golden instead of cream); seen as a clip too (3474 to 3522, `look/eye/end2.mp4`): the room small and far away from 3489 on, the opening grows, all gold and bubbles at 3516. The gold was a little olive, warmed since. Way back: `look/eye/_pour_1724.py` with `_path_1724.py`.
- See the last lines of TODO.md. For looking at single frames: do not mix 53.0 to 53.3 s with others in one run. Her blink is keyed only for its own frames and then holds over all of them (no fault in the film).
- Saved states of the code: `look/eye/_*_g3.py`, `_*_1718.py`, `_cup_still4.py`.

**Earlier**
- 16:36 `src/render.py -- eye 3200,3354,3416 --res 640x360 --spp 12`: roof: maloca, face: real, hands: real. No black frame at the jump any more (`veil.py`: gold closes over the picture 56.70 to 57.12 s, hangs on the camera). Stand-ins only with `LOOSE=1`; otherwise the error stops the run.

**16:12, 22 December: works from end to end with the real face, hands, roof and light.** `src/render.py -- eye 2910-3522`. Nothing else has to be called. `animate()` loads only the stretch its frames need.

| Stretch | File | What |
|---|---|---|
| 48.5 to 52.408 | `great.py` | The great eye. Iris radius 1 unit, stands at (0, 0, -40), looks up +z. The camera comes down -z |
| 52.408 to 56.942 | `cup.py` | Inside the cup, in real room coordinates. The camera looks up +z, +y is the top of the picture |
| 56.942 to 58.7 | `pour.py` | Honey, the heart, the two openings. Stands at (0, 100, 0) |

- `path.py` is the one camera. The two jumps between the places happen between two frames (3144 / 3145 and 3416 / 3417), with keys a tenth of a frame apart, so motion blur does not smear them.
- The pupil of the great eye holds a copy of the cup's inside, 8 times bigger and turned round, placed so that both cameras see the same thing at the first jump (`WELL` in path.py).
- `lib.py`: meshes, hairs and points from numpy, and a short way to write shader nodes (class `G`).
- `thumbs.py` works out how our hands hold the cup for this view (writes `peer.json`; a few seconds on the laptop): the hands' own frame-0 grips, fingers round the outside, only the two thumb tips on the rim. (`peer.py` is the older version with fingers over the rim, not used.)
- Pictures for looking: `tools/b light eye/shots.py -- <great|cup|pour> <t,t,...> <width> <spp> final <name>`; what stands above the cup, seen from the room: `eye/outside.py`.

## Liberties taken in the cup
- The cup is 20 cm deep inside and full to the brim (we are very small).
- The roof (only the part "roof" of the maloca) is moved 1 m ahead and made 1.9 times wider, so that its opening stands round our curls. `woven()` gives it the pose of its own opening (`HOLE_T` 28.02 s) and `rings_at()` the dye rings of about 26.4 s, running outward slowly. `maloca.animate` is not called.
- `eye_halo` is the sky in the opening (stars, rosy band, gold close to the curls).
- No hands: from below we only see pads, they read as balloons. `THUMBS = True` in cup.py brings back two thumb tips (`look/eye/keep_thumbs_55.90.jpg`). A shadow of the hands in the wall is still to be made.
- The lights in the eyes (`catch()`) are laid on the corneas, because the renderer cuts off mirror light seen through the brew.
- Bubbles and specks keep out of a cone in front of the face.

## From worlds2 (22 Dec, 16:50): the join at 2943, please add one line
World 7 ends in liquid gold that fills the picture, but this part begins at 2943 with the open eye, so today it is a hard cut. There is a ready veil: the same gold, hung on your camera, everything at 2943, then its white-hot heart opens in the shape of an eye on your great eye and is gone by 2971. After the camera exists (end of `build` in scene.py):
`import parts; parts.get("worlds2").veil(S["cam"])`   (only needed when the run holds frames before 2971)
No keys, nothing else to call; its object is `worlds2_veil`, 0.25 units before the camera, and it throws no light. Tested with your scene, unchanged: `worlds2/w2join.py`, pictures `look/worlds2/joinsheet.jpg`. To open later or slower: `veil(cam, first=2944, last=2970)`.

**From worlds2, 22 Dec, 18:20:** the veil at 2943 now opens like two lids and slower (gone at about 2972). If it may take as long as the one onto the room (48 frames, gone at about 2981), change in `scene.py` line 31 `f0 < 2972` to `f0 < 2994` and call `veil(S["cam"], last=2992)`. Zach wants slow, flowing transitions; the glance at 2969 would then happen while the last gold leaves the corners.
