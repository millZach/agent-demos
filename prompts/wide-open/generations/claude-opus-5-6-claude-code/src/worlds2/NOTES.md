# worlds2: worlds 4 to 7 (feathers, terraces, opal, seeds)

**READY for the final (22 Dec, 20:30): worlds 4 to 7, the gold and the veil on the new timetable, frames 2943 to 3222.** Seen in the rough film at 1280x720, every 8th frame (sheets `look/worlds2/r1sheetA.jpg` to `C.jpg`), and the faces at full size (`r1faces.jpg`, `r1beings.jpg`). The skin of water and the jetties of world 5 are in it and work. No code changed since 18:22.
The rough film still shows two faults in the people that `folk` has repaired since (seen in `look/folk/w5`, `look/folk/w7`): the seed in front of the flying boy's face (3180 to 3186) and the pale girl held up in world 5. Frames with people in worlds 5 and 7 must therefore be rendered anew, not taken from the rough film.
Do not move `_riderseed` in `w7.py` alone: the boy's hands (`grip` in `folk/crew.py`) are made for exactly that place.
Not seen: neighbouring frames in motion at full size, 2560x1440 since the slower flight (picture and seconds a frame), the softer rim of the veil on its own.

## Calls (interface as asked in `worlds/NOTES.md`; these names stay)
```python
import parts; W2 = parts.get("worlds2")
h = W2.build(4, "final")            # -> dict(col, path, exit, gates, views, W). One world, round its own origin. "rough" = fewer things
W2.animate(h, 4, f0, f1)            # gate and greeters; may be called again for other stretches
```
No .blend: each world is built from code in 2 to 6 s. Only two files are made beforehand on the farm and must be there: `worlds2/_data/cave.npz` (world 6, `py/bin/python worlds2/cave.py .2`, 72 s) and `worlds2/_data/sea.exr` (sky of world 5, `tools/b worlds2/cloudsea.py -- 4096 40`).

## How it works
- `kit.py`: meshes from numpy, shaders written as sums (class G), `World` (root, dome, sun, haze, materials), `World.scatter` (geometry nodes: instances that sway, bob and fly by the scene's frame number, so nothing needs keys).
- Haze counts `Ray Length`, which starts again behind a Ray Portal (tested), so it is right through petals and gates. It never uses the camera distance.
- Builder's numbers have the ground at z = 0; `World.eye` lowers the root so that we enter at (0, 0, 0).
- `things.py` feathers barb by barb, wings, seeds, grass, terraces from contour lines, curved roofs. `beings.py` the chick (world 4) and the newt (world 6), eight poses of a two-beat loop as shape keys. `crowd.py` the people of `folk/` (jump, wave, lift a child, hang under a parachute; who comes is decided in `folk/api.py` by the name of the call).
- Looking: `bash worlds2/s light 4:ag 6:a --spp 32` (views in VIEWS at the end of each world), `tools/b worlds2/w2fly.py -- 2838-2942:4` = my four worlds joined, along the way we fly.

## The slower flight (22 Dec, 17:55): 1.17 s in each world instead of .43
- `greet.py` holds everything that follows from the flight's timetable (`worlds/way.py`), only numbers: `opening(n, f)` = how far the gate is open (starts 12 frames before we enter the world, wide 11 frames before we leave it), `awake`, `yaw`, `phase` = how those who greet us behave. If `way.ENTER` changes again, all of it moves along.
- **Those who greet us**: busy with each other until half a second before we come in, then they turn to us, look up, bend their knees and leap; they keep facing us while we fly past. `best=` in `crowd.add` (and the third number in `W.greet` of w4 and w6) = seconds after we enter at which that one is at the top of the leap. Chicks and axolotls have an extra shape `rest` (head down, wings or arms low). Long before we come (petals of the flower) all of them simply dance and face us.
- **Music**: every loop counts `clock.MUSIC` (.584 s): one leap = two beats = one world. `crowd.step()` finds out by itself whether `folk/api.py` counts the old or the new beat.
- What drifts (birds, down, seeds) starts later by as much as the flight does (`LATE` in kit.py), so the birds are still there.
- World 5: the people stand on two small jetties (`_jetties`, height `DECK`), before that they stood in the paddy 5 m below our eyes and left the picture after .4 s. The ring now holds a skin of water, and a hole with a wet lip opens in its middle (before: a small disc that grew).
- **Gold**: `veil(cam, first, last, seen, shift)`. The flight's 3223 is frame 2943 of `eye`, so the pattern gets 280 frames added there by itself; for later uses (`first=3516`) nothing is added, as in `eye/lastgold.py`.

## The gold behind the last gate, and the join at 2943
`api.gold()` -> the same kind of dict (collection `worlds2_8`, middle at 0, we look along +y). The paint is `kit.golden(g, d)`: liquid light with a white-hot heart straight ahead (about 9), warm yellow, amber, red-brown at the edges; lines and sparks run outward in the logarithm of the distance from the middle, so they grow as if we flew in. It follows the frame number, no keys. `worlds/scene.py` uses it as place 8.
`api.veil(cam, first=2944, last=2980)` hangs the same gold on the camera of the part that comes next (eye at 2943, the room at 3516 with `last=3564`): everything until `first`, then two lids part along the white-hot heart, a slit, an almond, a wide eye, always wider than high; the gold is pushed up and down with them, fine threads hang on the rim like lashes. The corners have left the picture after about 77 % of the time to `last`. The shape can be tried on the laptop without a card (`lidtest.py`, sheet `look/worlds2/lidtest.jpg`), the real thing in seconds with `veiltest.py`; `samegold.py` compares the gold on both clocks.
**Gold in our AgX look** (measured through its colour table): one flat tone turns beige as soon as it has blue in it or is brighter than about 1. (1, .62, .22) x 1.5 becomes screen 225, 201, 170. What reads as gold is the range inside one picture, from (.10, .02, 0) to (9, 8, 4), with no blue below 2. The same rule holds for the petals, lanterns, paper windows and low sky.

## State (22 Dec, 16:50): all four in use, rough state wanted by 18:45, finished by 21:00
| World | Palette and light | Gate (way) | Who greets us |
|---|---|---|---|
| 4 feathers | coral, flamingo, violet and turquoise, golden peacock stems, morning sun left | wreath of feathers that opens like an iris (12.2 m) | four big chicks of down, the first laughs with its beak open; eyes made to look at us (`gaze`) |
| 5 terraces | gold and fresh green, mirror water, real volume clouds as sky, low sun ahead right | ring of standing water, the film parts from the middle (13.4 m) | father lifting a child, mother, girl, boy |
| 6 opal | milk blue, honey amber, fire of every colour, light through the stone | opal lids with iris fibres, an almond that widens to a round hole (15.2 m) | four axolotls |
| 7 seeds | silver white, green and gold grass with lilac and yellow flowers, violet sky, ringed planet | golden petals in a great parachute, gold behind (16.9 m) | woman lifting a child, man, girl, a child under a parachute |

- Eye heights over the builder's ground: 4.0, 2.9, 2.8, 2.5 m. All four gates tested with `w2fly.py` at 16:15: they join without a seam.
- Wind: `scatter(..., sway=...)` moves the plants, `kit.gust(g)` gives the shader the same swing, so the light wave and the bending belong together.
- People: `crowd.py` puts them into a collection of their own (`worlds2_5_people`, `worlds2_7_people`). `crowd.light()` is a lamp that falls on that collection alone (light linking), because all of them stand against the sun: one warm from low in front, one cool from above. More or less face light = the watts in the last lines of `build` in w5.py and w7.py.
- World 7: a lamp called `heart` (150 W) behind the golden petals lights them from within; at 420 W, with redder petals than now, they turned salmon.

## Measured (22 Dec, 17:00, through `src/render.py -- worlds`, 2560x1440, 64 samples, blur, q=final, cards shared with others)
| World | s a frame | Points |
|---|---|---|
| 4 | 12.6 | 0.6 million before the down round the rim |
| 5 | 9 to 11 | 1.80 million, with four people (1.12 with the old, simple ones) |
| 6 | 13 to 16 (from `w2fly.py`) | 0.34 million |
| 7 | 15 to 17 | 1.44 million, with four people (0.81 with the old ones) |
| gold | 4 (from `w2fly.py`) | none |

Loading 11 s; 5.1 GB with all four worlds and the gold in one run. A run of two worlds holds about 3 GB, so it is a normal job, not `light`. q=rough: 20 frames without a stand-in.

## Open
- **Blur**: with the film's shutter of .5 no face can be read in the flight, with .25 they can (`look/worlds2/shutter.jpg`, made with `shutter.py`). Asked the lead at 17:03; the setting is in `src/look.py`.
- **The join at 2943** (in since 17:25): `eye/scene.py` calls `veil()`. The veil now draws the gold at the size the 80 degree camera of the flight saw it (`seen`), whatever lens the eye's camera has. Mean colour 2942: 142.7 / 83.6 / 19.7, 2943: 142.8 / 83.7 / 19.7, edges 76.6 and 76.7. If the flight's `hfov` at 2942 changes, change `seen`. Measure again: render both sides into one folder, then `python worlds2/joincheck.py <folder>`.
- **No nod at the gates** (17:28): the ways of worlds 5, 6 and 7 are one smooth glide (`glide.py`), level at both ends. Before, the camera nodded up to 2.2 degrees a frame before the gate of world 5 and then stopped dead. `python worlds2/pitch.py` gives the numbers.
- The openings are hidden from mirror rays in worlds 4, 5 and 7 (`World.out` in kit.py): the paddy showed them as a white disc. In world 6 they stay visible.

## From `worlds`, 22 Dec, 17:48: new timetable (asked for by the lead), already in `worlds/way.py`
- `ENTER` = 1: 2627.5, 2: 2732.5, 3: 2837.5, 4: **2942.5**, 5: **3013.5**, 6: **3083.5**, 7: **3153.5**, 8 (gold): **3222.5**. Your worlds last 71, 70, 70 and 69 frames, the speed is 10 to 15 m/s and runs on smoothly through every gate (`gone()` is one curve now; `SPEED` is worked out from it, `SPEED[8]` = 15).
- `LENGTH` = your ways as built (12.20, 13.44, 15.20, 16.81). If you change a way, change its number there or tell me.
- `python worlds/glidecheck.py` prints speed and turning for every world. Limit from the lead: 45 degrees a second. World 5 has 39 at frame 3073, the others hardly turn.
- Openings written from `way.ENTER` move by themselves. Please look for fixed seconds (47.3 to 49.05) in your files, also in `gold()`/`veil()` (the gold starts at 3222.5, and we come in with 15 m/s instead of 41). The next world should be seen in your gate for at least a second, growing steadily.
- `hfov` is 80 at the end as before.
