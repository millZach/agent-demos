# Dimensions (41.5 to 53.7 s of our own clock): the flower and worlds 1 to 7

**22 Dec, 23:42: READY, everything released.** The flower is new since 21:40 (Zach: "a closed flower raises up and we kind of just go into it and abruptly into the next scene"). Join `time` | `worlds` = own 2508 (`bloom.JOIN`) = film 2966. For the final everything is valid as the code stands; pictures of **`time` film 2810 to 2964 and `worlds` film 2966 to 3133** rendered before 23:12 have the old petals, `worlds` 3420 to 4558 rendered before 22:54 the old lamps. State before the new flower: `old/worlds_2142`, `old/time_2142`; before the lamps were linked: `old/worlds_2240`; before the petals slipped past each other: `old/worlds_2248`.
Still valid for the final from before: 2666 to 2732 (no pale veil before gate 2), 2733 to 2838 (no water in the boats), 2770 to 2942 (world 3: trunks, feet, floating lights).

## One flower that opens (own 2380 to 2627)
- `bloom.py` (plain numbers, no Blender) is the only place for times, growth, the way of our eyes, where the flower stands in `time`, focus, aperture, lamps. `time` (`tm_path.path` from 2390 on, `tm_bud.py`) and `worlds` (`scene.free`) both ask it, so at the join both show the same moment. Only the size differs: in `time` the flower is `K` = 4.5 times as large (`flower.UNIT`).
- 2390 to 2433 the bud comes to the middle and hangs still. `OPEN`: from 2433 on ring after ring opens, each ring in three layers. `sheet()`: every piece of a petal turns from its place in the shut lotus (shape of `time/lotus.py`) to its place in the open flower, foot first, tip last. `over()`: it swings a little too far and comes back. `back()`: the ring slides back to its place.
- `CLEAR`: when each petal's skin clears into its window, one after another (`FIRST` = order of the outer ring: behind the bud first). Until then it wears the skin of the lotus (`flower.lotus_skin`, object property p_rose), and the soft light of its world comes through (property shine, `tex/worlds/soft.exr`).
- Rings 0 to 5 keep the lotus skin round their windows (p_rose stays 1), younger rings wear their own colours (`RINGTINT`).
- In `time` the worlds are not loaded: its windows show panoramas (`flower.pictured`, `tex/worlds/pano.exr` + `pano.json`), looked up with the same formula as the real windows. **Make them again with `WORLDS_SMALL=1 tools/b worlds/panorama.py` (5 min, 5 GB) when `OPEN`, the way of our eyes, `SEEN` or worlds 1, 2, 3 or 5 change.**
- Two things that went wrong there: the flower stands turned in `time`, so its windows need that turn (property w_t, keyed in `tm_bud.animate`); and Blender writes `pano.exr`/`soft.exr` with the sRGB curve although they are EXR, so `flower.atlas` reads them as sRGB (read as linear they are milky).
- `scene.LIFT`: a petal whose window looks further up; `flower.FIX`: two petals that stood in their neighbours. Both came after the panoramas: `tools/b light worlds/panofix.py` turns `pano.json` accordingly (`pano0.json` = as taken).
- `scene.EVEN`: brightness of the flower at the join in `worlds`; at 1.0 now, so it does nothing (kept as the place to turn if the join ever differs).
- `bloom.AWAY`: in `time` flower and eyes move away sideways (own 2430 to 2504) until the tower tree, its flowers and its people have slid out of the picture (nothing left from own 2495 on). `worlds` has none of them, so at the join none may be left.
- `flower.BUMP` with `bloom.swing`: two petals lean out a little only while they come down, otherwise they poked through their neighbours (own 2473 to 2497). `python worlds/islands.py [first last step]` (laptop, plain numbers) finds such places as our eyes see them.

- **Petals that go through each other on their way down** (22:45): `python worlds/pierce.py [first last step]` counts it for every pair as our eyes see it, `python worlds/fit.py 0` looks for the smallest cure for ring 0 (up to 26 % narrower, a little tilt and turn), `worlds/ease.json` holds the result for rings 0 to 4, `flower.eased` with `bloom.slip` applies it only while a petal comes down (0 before, 0 again 20 frames after it lies; from film 3134 on every picture is as it was). On by default since 23:05, `PETALS=0` turns it off (petals exactly as before). Result: 73 % fewer cut points in `time`, 69 % in `worlds`; what is left lasts 1 to 3 own frames. Narrower than 26 % cures more but the flower looks thin (`out/ease_44.json`). The windows are aimed without it (`aim_of` uses `plain=True`), otherwise they show something else than the pictures in `time`. After a change of `OPEN`, `LAYER`, `TILT`, `ROLL` or the shape of the petals: fit again, even rings together, then odd rings, `fit.py join`.

## A picture may depend on its frame only (22 Dec, 22:35)
The final is made of about 80 runs, and each run loads only the worlds it needs. The balls of sky throw no shadow (`visible_shadow = False`), so the sun of every loaded world also shone into all the others, and pictures jumped at the borders between runs.
- `scene.own_light(S)`: **every lamp lights only its own world** (light linking, receiver = collection of its world; the flower's lamps too). A new lamp gets this by itself, as long as it is in the collection of its world before `own_light` runs. A lamp that already has a receiver (faces) keeps it.
- `worlds/borrowed.json`: worlds 2 and 5 looked as Zach liked them because of the second sun from next door. They keep a copy of it as their own lamp. When the sun of world 4, 6 or 7 changes: `tools/b worlds/lamps.py` (writes `look/worlds/lamps.json`, prints what would leak where), then copy the numbers.
- Tested, same frame alone and in a long run, 1280x720: film 3240 0.3, 3420 0.6 to 1.0, 4080 0.7 to 0.8, 4150 0.9 of 255 (that is noise), mean colour 0.0 to 0.1. Against the pictures from before: mean colour under 1.5 almost everywhere, 3 to 4 darker only at film 4558.
- The panoramas in the windows of `time` were taken with the old light. The join still matches (petals within 1 to 2 of 255); only if a window looks different there: `panorama.py` again.
- The flower turns its face to us while we drift with it (`DRIFT`), so the tower leaves the picture on the left by about 2490. The lower end of the stalk leaves the tower then too and comes up from below.
- Light: the suns of `time` fade out from 2436 to 2486 while ours fade in (`bloom.light`), in both parts the same. Night sky behind the flower: `tm_sky.far`, painted on the flower's own ball of sky in `worlds`.
- Drawings without a card: `python worlds/draw.py out.jpg 2390 2622 8` (1 s a picture), `python worlds/smooth_eyes.py` (speed and turning at the pace of the film), `python worlds/cuts.py 42.0` (petals that cut each other).
- Gone: the first closed petal that filled the picture (`joinuv.py`, `joinlook.py`, `cover_join.npy`, `opening.py` belong to it).

## Older state (18:10): the timetable of worlds 1 to 7, still valid
One glide at 8 to 17 m/s without a jump at any gate; turning at most 21 degrees a second in worlds 1 to 3, 39 in world 5. Gates, from a tenth of the picture to all of it: 1.5 s (world 2), 2.1 (3), 2.1 (4), 1.9 (5), 1.9 (6), 1.7 (7), 1.6 (gold), in our own seconds. Memory at 2560x1440: worlds 2 and 3 5.8 GB at most, 13 to 24 s a frame with 64 samples and blur. Two worlds with all their people do not fit in a `light` job (3.3 GB); `WORLDS_ONLY=9 WORLDS_SMALL=1` does (1.9 GB).

`worlds/` = flower, flight, worlds 1 to 3, the scene for `src/render.py`. `worlds2/` = worlds 4 to 7, built to the interface below.

## The trick (tested 15:35, works, no seam: mean difference 0.17 of 255 across the jump, 2.5 s for a plain 2560x1440 picture)
Every world is a closed ball of sky (radius 420 m) with its own sun inside it, 1000 m from the next. A **window** is any surface whose material holds a Ray Portal: a ray that hits it goes on in another world, as if the surface were a hole. The shape of the surface does not matter (curved, moving, growing: all fine). When the camera passes a window it makes the same jump.

## Interface for a world (`worlds2` please keep to this; code in `worlds/wkit.py`, times in `worlds/way.py`)
Use `sys.path` with `/root/work/wideopen/worlds`, then `import wkit, way` (called **wkit**, so that it does not clash with the `kit.py` of yours; keep your own module names unlike mine: wkit, way, flower, world1, world2, world3, folk).
`worlds2/api.py` has:
```python
def build(n, q):                  # n = 4..7, q "rough" or "final"
    return dict(col=collection,   # everything of world n, built round ITS OWN origin (0,0,0). Do NOT move it: I call wkit.put(n, col)
                path=[(0,0,0), (x,y,z), ..., (x,y,z)],   # 3 to 6 points of the way, first = way in, last = middle of the way out
                exit=(yaw, pitch, roll),                 # degrees, the direction we fly out in (as wkit.pose)
                gates=[object, ...],                     # the surface(s) that become the next world, at the last point of the path
                views=[wkit.pose(...), ...])              # 8 or more good places to look from, for the petals of the flower
def animate(h, n, f0, f1): ...    # keyframes (greeter, sails, gate opening). h = what build gave
```
- **Way in:** at (0,0,0), flying towards +y, z up. **Nothing nearer than 1.5 m to the first 4 m of the way**, and nothing big right behind the origin. We never look back.
- **Way out:** the last point. The gate stands across the way there. At that moment its hole must be at least **1.2 m in radius** and free of its own rim, better 1.6. It may be closed or small at the start and must open fully by 4 film frames before we leave.
- **Gate material:** your own, with `wkit.portal(nt)` as the shader where the next world shows: mix water rim, veins, mother-of-pearl, leaves over it as you like (`ShaderNodeMixShader`). Plain hole: `wkit.window_material(name)`. I set where it leads (`wkit.aim_window`, custom properties on the object), so do not call that yourself, except for a test. In your own tests aim it at another of your worlds.
- **Length of the way** (metres along the path, please within 5 percent) and times. **New slower timetable since 22 Dec, 17:48** (Zach wants smooth, flowing transitions): my part runs from frame 2522 to 3222 of our own clock.

| World | In at film frame | seconds | Metres | Speed at the start (m/s) |
|---|---|---|---|---|
| 1 | 2627.5 | 43.79 | 26.1 | 10.0 |
| 2 | 2732.5 | 45.54 | 16.7 | 13.5 |
| 3 | 2837.5 | 47.29 | 19.7 | 9.5 |
| 4 | 2942.5 | 49.04 | 12.2 | 11.0 |
| 5 | 3013.5 | 50.23 | 13.4 | 10.6 |
| 6 | 3083.5 | 51.39 | 15.2 | 12.3 |
| 7 | 3153.5 | 52.56 | 16.8 | 13.9 |
| gold | 3222.5 | 53.71 | | 15.0 |

  `way.py`: one smooth curve through all distances, so speed and its change run on through every gate. `python worlds/glidecheck.py` prints speed and turning (limit 45 degrees a second; my worlds stay under 21, world 5 has 39). In worlds 1 to 3 the eyes do not follow the bends of the way (`flight.along(..., calm=True)`), before that the view swung at up to 110 degrees a second.
- Worlds 4 to 7 last about 70 frames each. **One big clear idea a world, one big gate, one greeter near the gate** (2 to 6 m to the side of it or behind it, facing us), so that they stay in view to the end. Greeter: arms up, jumping, waving, moving all through those frames, size at least a fifth of the picture height. They should also show through the gate of the world before if they stand near the middle of the view.
- World 7's gate is the last great petal: it leads into plain golden light. I make that gate's far side; you make the petal (same orchid as below) at the end of the path.
- **Sky:** `wkit.sky(n, col, stops)` gives the ball and lets you mix clouds or moons in. Nothing may stick out of the ball. Far mountains etc. within 400 m.
- **Sun:** `wkit.sun(n, col, az, el, strength, color, size)`: same strengths as a Blender sun, but inside the ball, so it cannot light the others. **No Blender SUN lamps, no scene.world light.** Other lamps are fine within your world. Fill from the sky ball works by itself.
- **Size:** 300,000 to 500,000 points a world, instances for the rest, under 1 GB. No nested glass deeper than 2.
- Light: exposure 0, AgX medium high contrast (`look.setup`). A sunlit white wall should come out just under white, the average picture bright and happy. All seven worlds are seen side by side in the flower, so keep the light about equal and **the palettes clearly different**:
  1 turquoise, white, sunny blue | 2 coral pink, apricot, mother-of-pearl, jade | 3 deep violet night-blue with glass in amber, ruby, green | 4 to 7: yours, away from these (for example 4 red and gold autumn, 5 spring green and white, 6 saffron desert, 7 rose and lavender).
- **Never use the camera distance** (Camera Data node, mist) for haze: seen through a window the camera is 1000 m away in another place. Make haze from the point's own place (Position minus `wkit.PLACE[n]`).
- Test one world alone: `wkit.put(n, col)`, camera at `wkit.at(n, wkit.pose(...))` turned by +90 degrees round x (see `view()` in `worlds/test_portal.py`).

## The orchid (for `time` before me and `eye` after me)
Petal: 1 at the rim deep rose-magenta going to warm white with a gold throat, fine darker veins, thin (light shines through), soft sheen, ruffled curled edge. At **41.5 to 42.0 s one closed petal fills the whole view**, about 0.4 m from our eyes, lit from behind by gold light. At **48.95 to 49.05 s the last petal** of the same kind turns out of the view, then even golden light (linear about (1.0, .62, .22) x 1.6) to 49.5 s.

## How to run
- Film frames: `tools/b src/render.py -- worlds 2550,2616 --res 1280x720 --spp 32`. The part owns frames 2522 to 2942 (from 2490 and to 2970 for the joins).
- One world alone, along its way: `tools/b light worlds/test_world.py -- 2 way:0.1,0.5,0.8 960x540 32 tag`. Figures: `worlds/test_folk.py`. Flower only with plain worlds: `worlds/test_flower.py`. `WORLDS_ONLY=1,2` in front of a command leaves the other worlds simple.
- Veins of the petal are painted once by `py/bin/python worlds/paint.py` (tex/worlds/petal.png).

## Files
| File | What |
|---|---|
| `scene.py` | everything together: camera (flower, run-up to the petal, seven worlds, gold), which petal shows which world, glances |
| `way.py`, `flight.py` | times and speeds, smooth line through a world |
| `wkit.py` | places, portals, suns, skies, fast keys |
| `flower.py` | petals (shape by age, tissue, dew), rings, golden heart, the closed first petal. `dress(petal, "rose")` gives a petal its colours |
| `world1.py`, `world2.py`, `world3.py` | the worlds |
| `joinuv.py`, `joinlook.py`, `viewlut.py` | the join with `time` at 2522 (see The flower) |
| `buildcheck.py` | builds worlds 1 to 3 without a card and says if something breaks, 12 s |
| `speck.py` | finds which light leaves single bright points |
| `folk.py` | the dressed figure that jumps, waves, opens its arms |
| `shapes.py` | numpy meshes, materials as sums, `swarm()` |

## The flower (what to know before touching it)
- **The opening (22 Dec, 18:40, on Zach's wish for soft transitions):** the first closed petal is timed by where its edge stands in the picture (`EDGE`, `cover_time()`): it enters at 2526 and leaves at 2554, evenly, already moving at 2522. The bud unfolds ring after ring from outside to inside (`OPEN`), the last one is done at 2616. The glide to the petal of world 1 begins at 2543, while the rings still open.
- **We glide through that petal at 1.4 m/s and are in world 1 at 10 m/s, without a jump:** its window shows world 1 seven times as large as itself (`FLOW` in `scene.py`, `s` of `wkit.portal`). Before, the petal grew from a quarter of the picture to all of it in .14 s.
- `python worlds/opening.py out.jpg 2522 2627 7` draws the opening on the laptop in 2 s and prints speeds. Use it before any render.
- 14 petals a ring, 14 rings. `growth(t)` says how many rings are born; a petal's shape comes from its age. Rings 12 and 13 are older than ring 0 (`order()`), they only fill the corners.
- The flower stands still after 43.9 s (we have left): otherwise its petals grow to a kilometre and shade the other worlds.
- **Petals must not cut through each other.** Check with `python worlds/cuts.py 43.0 43.33` (plain Python, any machine, 2 s). Now 28 of 867 pairs touch, before it was 89 of 764 with 24 times the area. What keeps them apart: every ring stands `DROP` x its reach behind the next inner one, every petal lies over the next one like a windmill (`ROLL`), new petals come up above the older ones.
- Each petal is a portal (`wkit.portal`), its skin opens cell by cell from the veins (`tissue`). `wet` = where a dewdrop sits (the drop must not count as shade, that made black dots). The mirror on the window (`film`) must stay weak: more turns the petals into glass balls.
- Which world each petal shows: `RINGS`, `SKIP`, `aim_petals` in `scene.py`.
- `python worlds/sheet.py out.jpg a.jpg b.jpg ... 960` makes a contact sheet.

- **The first closed petal takes over from the bud of `time` (22 Dec, 19:30).** In 2522 it is their petal: `joinuv.py` works out which spot of `time/`'s front petal (their shape, their camera, their `assets/time/lotus.png`) lies at every point of ours and writes `tex/worlds/cover_join.npy` (sent to the farm with `--send`). Sideways the veins meet within .03 of a 1280 picture's points. The light of the first frame is measured from their picture 2520; from 2522 to 2541 (`JOIN`, property `p_join`) our own skin comes in: `cover_tissue()`, fine domed cells, folds, rose rim, light from behind. The veins stay the same ones.
  **If `time` changes its bud, its camera or lotus.png, or if `EDGE`, `cover_pose()` or our first camera change: run `python worlds/joinuv.py`** (laptop, 8 s), look with `python worlds/joinlook.py out.jpg 2521 2522 2524 2530`, send the .npy. `viewlut.py` = which light gives which picture colour.
- **White points on that petal** came from the suns of the other worlds: a ray finds one through a window by chance (value 500; measured with `speck.py`, one light off at a time). Light through a window counts as direct, so `sample_clamp_direct` is keyed in `scene.py`: 10 until 42.4 s, rising to 120 at 43.2 s, only in runs that begin before 2600. At 3 the points were gone but normal lamp light was clipped too (a faint curved edge at 2540). At 10 both are gone (looked at in the rough film, 2532 to 2548).
- Gaps between the feet of the petals: the starry sky behind the flower turns into a warm red depth from 2547 to 2577 (`nodes["warm"]`), black holes showed beside the stamens at 2594 to 2600.

## People
**They look up as we enter** (`hello.py`; `greet.py` is the one of worlds2): turned aside with a small bob in the knees until shortly after `way.ENTER`, then they turn to us and leap. In the petals (before 44.0 s) they dance towards us.
`parts.get("folk")` (folk/api.py) in worlds 1 to 3 since 16:45. `worlds/folk.py` and `worlds/bodies.py` stay only for the fawns and as a way back.

## Memory (22 Dec, 16:55, one Blender that holds the flower and all seven worlds, 2560x1440)
Built 3.5 GB, while rendering 7.5 to 7.7 GB. About 86 percent of the moving points are the 20 people (16 poses each). Runs without the flower (from frame 2628 on) hold at most four worlds and need less. `tools/b worlds/memsteps.py -- 2580` shows it step by step, `worlds/count.py` lists the meshes.

**`far.py`:** in runs that hold the flower, people of worlds that are only seen through petals become light copies (a quarter of the points, every fourth hair, thicker). World 1's (and in frames 2618 to 2713 also world 2's) people stay whole. `WORLDS_FULL=1` in front of a command switches it off.

## Gates: the last two frames
The eye passes the gate plane between two frames, but a gate's window may be bowed towards us, so the eye can be through its skin a frame early and would see what stands behind it. `last_window()` in `scene.py` hangs a plain window 15 cm behind each gate, there only in the last two frames. A window can stand anywhere: what it shows depends only on the jump, not on its place.

The shine on world 1's window (`film`, .03) dies away over the last second before 2732: it was a pale veil over world 2 that went from one picture to the next (darks 56 against 40 of 255).

## World 3, glass trees (22 Dec, 19:35)
The core of light in each trunk is a thin soft thread (`core_mat`): an evenly bright tube shows through the glass as a flat strip with hard edges. Trunks go .8 m on under the moss, else their cut foot stands in the air on slopes. Floating lights fade to their edge (`worlds3_mote`), else near ones are flat discs.

## Faces
`wkit.reflector()` = soft light on somebody's face, narrow cone, like a white cloth beside the way. World 1 (sun behind the family) and world 3 (night) have them.

## Still 3 (22 Dec, 17:15)
**Take `look/worlds/still_v2/2580.jpg`** (2560x1440, 128 samples, 36 s, 7.5 GB). Same picture as `still_new/2580.jpg`, but world 2 is sunnier in the petals, as it now is in the film. Clearly better than the older 2580, 2598 and 2600 in `look/worlds/still/` (untouched): petals no longer cut through each other, the new people are in them, no black dots, golden heart, world 7's gate is lit.

## State
- 16:58: the four check frames for the new people are fine (2590, 2640, 2700, 2760, and larger 2676, 2742, 2766, 2822 in `look/worlds/ppl/`): they stand on the ground, laugh, faces are lit, cloth and hair hold at that size.
- 17:08: whole flight at 960x540, every 11th frame (`out/rough/worlds/`, sheets `look/worlds/_f0.jpg`, `_f1.jpg`): all seven worlds follow each other through the opening gates, gold at the end. World 5 was dark red in it: the old petals went on growing after we had left and covered its sun. Fixed (the flower stands still after 43.9 s), looked at again at 2856 to 2878.
- World 2 has a blue sky and the sun behind our left shoulder since 17:02. World 1: the boy stands in front of the woman, the boat turns with us. World 3: the ground is lower where we come in (the hole of world 2's gate reached under it).
- Time at 2560x1440 with 64 samples: flower 15 to 19 s, worlds 9 to 10 s a frame, without motion blur.
