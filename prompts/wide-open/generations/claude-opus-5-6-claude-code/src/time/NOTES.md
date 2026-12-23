**23:35 on 22 Dec, before the final: no jump of light when the star-flower goes, and no picture depends on its run.**
- **The jump (film 2420/2422, own 2162):** the petals all round us kept our suns off the wings. Light linking (`tm_flower.alone`): the three suns of `tm_sky` neither see the flower nor are stopped by it, and the flower has the same three suns once more, only for itself. From own 2146 to 2160 (`LEAVE`) it also softly stops shading, mirroring and warming the rest; our eyes see it as before.
- **What belongs to a time, not to a run** (`scene.WHEN`): a run that touches a piece loads it for ALL its frames, so before and after its time it must be invisible and dark. `time/edges.py -- <pieces> <own frames>` lists sizes and lamps without a card. Found and mended: lamps of the row (`tm_us.lamps`) shone at full power as soon as the row was loaded, now they come with it (own 2217 to 2271); its stream of blossoms begins at own 2220, the piece was loaded from 2236; the stalk of the bud was already 7 m tall when its piece began (2370, now 2355); the lamp in the bud shone before there was a bud; the ribbon (own 2258 to 2329) and the tree (2362 to 2438) shrink away softly behind us instead of vanishing; `transparent_max_bounces` hung on the first frame of the run, now `scene.update` sets it by the time (96 while the star-flower is there, then 32 as in `worlds`).
- **Runs with gaps** (frames more than 40 apart, or a run that is started again): `scene.animate` made a new camera for every group of frames, so all but the last group were seen through the wrong eyes. Now one camera. And `folk/api.py: keys` throws away the keys of earlier groups, so `tm_us.animate` gives it all frames of the run each time.
- **The ball of warm air** round the flower of `worlds` (`worlds0_sky`) has the colour of our sky light until the flower opens, but things inside it come out 1 to 3 steps of 255 darker (rays lose that light at their last bounce; it is not a shadow). So frames before the bud were darker in runs that reached the bud. Now its faces come one after the other from own 2356 to 2400 (`tm_bud.BALL`, `closing`), chosen by where they lie: Blender numbers the faces of a new sphere differently in every run. Whole at the join, as in `worlds`. `state.sh` cannot see this kind of thing, only pictures can.
- **Tests:** `bash time/state.sh <film frames>` (no card, about a minute) compares everything that shapes the picture between "alone" and "in one run"; `bash time/alone2.sh <film frames>` compares pictures, two jobs in all; `bash lead/alone.sh time ...` one job per frame.

**READY 21:59 on 22 Dec: own 2102 to 2239 are new** (from 2224 on the numbers are the same as before; 2240 to 2379 unchanged). For the slow film clock: the heart of the star opens like a pupil on the beat at 2114 and the tree grows evenly.
- **Heart** (`tm_flower.py`): `HOLE` (size of the hole), `light()` = one sheet of light right before our eyes that carries the soft uneven edge, the white-hot ring and the halo, `window()` cuts the petals behind it, `iris()` = the shape both share, `PAST` = how much faster the petals stream past us from 2110 on (before: they drifted along with us and seemed to stand). Approved picture: `look/time/_ir6.jpg`. A calmer version with even waves, never seen as a picture, is only on the laptop in `%TEMP%/wo/tm_flower_waves.py`.
- **Ribbon** opens with the hole: one small butterfly in the middle at first (`tm_ribbon.OPENS`, 2106 to 2141). From 2141 on as before.
- **Tree** (`tm_tree.GROWN`, `when`): its own clock starts earlier, so that its size in the picture grows by an even .02 every two frames from 2150 to 2216; seed 2.0 (before 1.5) and first shoots up to twice as big (`YOUNG`), both out of view by 2217. The tree is loaded from 2100 on (`scene.WHEN`), because its seed is seen through the hole.
- **Sky** (`tm_sky.animate`): our folds come in from 2102.4 to 2110 instead of 2104 to 2120, so that the small hole already shows the violet sky.

**Since 22 Dec, 21:40 the builder of `worlds` owns the picture from own frame 2380 on.** The bud is now the flower of worlds itself and opens before our eyes; this part ends at own 2507. See `worlds/NOTES.md`, "One flower that opens". What is written below about the bud, the handover at 2522 and the last keys of `tm_path` is the old state (`old/time_2142`). The tower itself did not change: `tm_vine.WAY` and `LOOKERS` still use the old way (`path(t, old=True)`).

**READY 2202 to 2300, third time: 19:15 on 22 Dec (calm end of the ribbon).** `tools/b src/render.py -- time 2202-2300:2 --res 1280x720 --spp 32`. The run 2102 to 2200 that started at 19:13 already has this code, so 2200 and 2202 fit together only after 2202 to 2300 is rendered again. At 2300 nothing shows: from 2280 on only the giant is in view and it did not move.
- The ribbon leaves its loops after 45 m, swings wide round the tree, dives under it and tapers off: never nearer than 21 m after 2190, at most .8 picture widths a second, out of view at 2229 (`tm_ribbon.CUT`, `AWAY`, `swing`).
- The young end of the tree's row stood 4 m from our way; seed and saplings left the picture at 3 to 6 widths a second (2200 to 2206). Now 11 m: at most 2.0 at the very edge, 1.6 in the middle (`tm_tree.LINE`). Seed 1.5 times bigger.
- The small dark speck in the sky, 2202 to 2250, was the silk of the row pressed together before the row unfolds. Now it grows with the people (`tm_us.animate`).
Seen: `look/time/_rib2.jpg` (2150 to 2246), `_riba.jpg` (every 2nd frame 2164 to 2250), large `big3_2190.jpg`, `big3_2206.jpg`, `big3_2214.jpg`. `lead/motion.py`: glide at most .88, rush 1.41, jolt .30 picture widths a second. Rough frames 2240 to 2400: jolt .38 at most.
Light lane: `flower,ribbon,tree` takes 1.1 GB, with `us` 3.6 GB, so `us` needs a normal slot.

**READY 2102 to 2200, second time: 18:51 on 22 Dec.** One round opening with a soft gold rim, 2104 to about 2152, the flower drifts ahead with us, the sky comes out of the light. Seen in small pictures: `look/time/_h1n.jpg` (2102 to 2158), `_h3n.jpg` (2103 to 2122, 2180 to 2200). Changed after them: only the brightness of the veil of light in the opening, 2104 to 2121 (it was a little grey); small check runs now. 2202 to 2521 take the newest code by themselves if they start after 18:51.

**READY 18:18 on 22 Dec: the calm flight is in, 2102 to 2521 can be rendered for the rough film.** `tools/b src/render.py -- time 2102-2521:2 --res 1280x720 --spp 32` as for the other parts; needs a normal slot (4.2 GB seen at 320x180 with everything in it).

# Time, film 34.4 to 42.6 s (film frames 2064 to 2556)

One flight through four real things that show their whole life at once. Everything is a pure function of film time.

## State (keep this list true)
Seen and good, 17:30 on 22 Dec:
- (18:30, new) the heart of the star-flower opens as one round window with a soft gold rim, 2104 to about 2154: cut along our line of sight through all layers at once (`tm_flower.window`), size over time in `tm_flower.HOLE`; the flower drifts ahead with us so that it grows 3.6 to 5 percent a frame (`tm_flower.approach`), exactly as `space` hands it over at 2102. The ribbon now begins behind the flower (`tm_ribbon.U0`), its line is unchanged
- 2280 to 2370: the row flies out of the blossoms; all ten are ourselves from `folk/` (`tm_us.FOLK`: age, movement, size; without the files our own old figures stand in), silk in the colours of their shirts
- vine: clothed people of `folk/` leap out of it (`bake_folk.py`, 1 s each; `tm_vine.life`), golden tendrils instead of jaguars, no whales
- closed lotus bud (`lotus.py`; skin `paint_lotus.py`), pale at 42.0 like the first picture of `worlds` (prop `dawn` in `tm_bud.py`)
- join 2102 with `space`: same petals, same brightness (mean 159 to 162), no butterfly of ours before 35.11 s
**Smooth flight (asked for by Zach):** one long curve, fastest turning 25 degrees a second (before: 134), hardest start 41 degrees a second per second, roll under 4 degrees (`lead/speed.py time`). Each thing leads to the next: the ribbon of wings turns off to the tree and winds round its crown (`tm_ribbon.flight`), the row of ourselves is drawn out of the blossoms (`tm_us.stretch`), a shoot of the vine meets the last of us (`tm_vine.family`), the bud grows out of the vine (`tm_bud.BORN`). Camera keys: `tm_path.PLACE` and `LOOK`; the row lies beside the flight (`tm_path.row`), so moving the flight moves the row with it. Everything on the vine unfolds in .55 to .75 s (`tm_vine.scatter`), nothing pops.
Seen at 320x180, every 4th frame: 2104 to 2232 and 2424 to 2520 (`look/time/_s_a.jpg`, `_s_c.jpg`, both before the wings, the tree of 30 ages, the slower blossoms and the paler petal), 2236 to 2420 as it is now (`_s_b.jpg`, `_s_bb.jpg`): no jumps, nothing empty.
Not yet seen as a real picture with the last changes: wings 2202 to 2235 in motion, 2424 to 2521 with slower blossoms, the petal's sharpness and colour at 2512 to 2521. People on the vine: since 18:20 bigger, upright and lifted out of the leaves (so far only seen in the plain drawing).
`bash time/check.sh vine,bud 2330,2360` draws where everything stands without a graphics card (30 to 100 s): `look/time/check.jpg`. Silk is drawn solid there although it is see-through.

**Join 2522 with `worlds`** (rough pictures of both compared, `look/time/_join22.jpg`): same colour (241 208 201 against 244 208 196), but the veins change from many fine ones to a woven skin with a few strong ones. Simplest cure, not tried yet: let both overlap in `src/film.py` (`time` to 2527, `worlds` from 2516), twelve frames of passing into each other.

**Render again** (what changed after a rough or final run, film frames; empty = nothing):
- **2202 to 2300, code of 19:12:** see the top.
- **2102 to 2200:** the heart (see State) and the youngest ages of the tree, which stand apart now, each a little tree (`tm_tree._ages`, 18 ages). 2202 to 2400 had not started at 18:41, they take the new code by themselves.
- **2400 to 2521, code of 18:33:** the bud came at us in a rush at the end (from 16 to 97 percent of the picture in .47 s, faster and faster). Now it hangs 4 m nearer and we slow down in front of it: .73 s, evenly. `tm_path.PLACE` from 41.2 s, `LOOK` from 40.4 s, `BUD`, less opening before the cut (`tm_bud.opening`).

## Seconds and memory (2560x1440, 64 samples, motion blur, one card shared with others)
| Frame | seconds, first / next | most memory |
|---|---|---|
| 2440 | 8.9 / 2.2 | 3.9 GB |
| 2130 | 8.4 / 6.5 | 2.3 GB |
| 2250 | 7.4 / 3.7 | 4.0 GB |
| 2310 | 5.8 / 4.0 | 4.2 GB |
| 2380 | 14.3 / 7.9 | 3.8 GB |
| 2500 | 12.4 / 6.9 | 3.7 GB |
Measured 16:50 to 16:52. Before: 2440 175 s, 2441 206 s, 11.7 GB.

What it was:
1. **Seconds (206 to 2):** motion blur of every single instance. 26 000 bodies, leaves and blossoms each got a movement of their own, and the card walks through all of them for every ray. Now `scene.build` turns it off for everything but the star-flower and the row of people (`o.cycles.use_motion_blur = False`); the blur of our own flight stays, and that is what one sees. Any part with many instances and a fast camera will gain the same.
2. **Memory (11.7 to 3.9 GB):** Subdivision Surface modifiers on 20 garments (9 GB: Blender keeps evaluation tables for each, twice). Now `tm_us.fine_cloth` does the step in numpy while loading.
3. Things that glow were counted as lamps (silk, thousands of little people): 2.7 to 1.2 s and 0.7 GB. `emission_sampling = "NONE"` for all materials.
4. The sky was eleven layers of noise for every ray. Now painted pictures, and only our eyes see them; other rays get one plain colour.
Measure again: `bash time/finals.sh 2440 2310` (real final frames), `bash time/mem.sh "vine 2440 blur" "us 2440"` (one piece in a fresh Blender).

| Film s | What | File |
|---|---|---|
| to 35.55 | the last star-flower of `space`, attached to our camera exactly as in their part, so the cut at frame 2102 cannot be seen; its heart opens into a window | `tm_flower.py` |
| 35.1 to 37.0 | the morpho fans out into a ribbon of 620 of itself (geometry nodes) | `tm_ribbon.py` |
| 36.2 to 38.6 | 18 ages of one tree on one sweeping line | `tm_tree.py` |
| 38.0 to 41 | ourselves ten times, small child to laughing old age (`folk/`), silk between them | `bake_us_plan.py`, `us_pose.py`, `bake_heads.py`, `bake_people.py`, `bake_veil.py`, `tm_us.py` |
| 38.6 to 42.6 | the great vine: twelve strands of dancing people (folk/), macaws, golden tendrils, branches, leaves, blossoms | `tm_vine.py`, `tm_beasts.py`, `bake_bodies.py`, `bake_folk.py` |
| 40.5 to 42.6 | the lotus bud: own shape, own skin, lit from inside | `tm_bud.py`, `lotus.py`, `paint_lotus.py` |

`tm_path.py` = the camera and where things stand. `tm_sky.py`, `tm_turn.py` = sky and suns: in front the clouds, spirals and stars of `space` (`spsky.dome()`), standing exactly as in their last picture; behind them our own folds of violet, teal, rose, gold (`bake_sky.py`), which fade in from 35.4 s. `tm_nodes.py` = short way to write node graphs. `scene.py` = what `src/render.py` calls; `WHEN` there says which frames need which piece.

## Joins
**Clock of `space`:** since 17:52 it runs `sp.LATE` = 2.333 s later than ours. `sppath.crossing(t)` takes OUR clock (flower in `tm_flower.py`); `sp.eye()` takes THEIRS, so `tm_turn.base()` adds `sp.LATE`. Checked 18:25 with numbers: the sky stands exactly as theirs at the join, nothing else of ours asks `space` for a time.
**`space`, frame 2102:** same flower, same lamps, same place in the picture (their `sppath.crossing`). Our own three suns start dark and come up from 35.05 to 35.32 s.
**`worlds`, frame 2522 (42.03 s):** we come up to the bud from below and in front. Its front petal fills the view from 2521 on, seen from the outside: pale rose (mean of the picture 232 to 240, 200, 192; theirs in 2523 is 244, 207, 195), fine rose veins running up the picture.

## For `worlds`: the bud, its light, our eyes from 2380 on (yours since 22 Dec, 21:30)
- **Bud:** rebuilt by `worlds` at 21:45: `tm_bud.py`, and `worlds/bloom.py` says when and where everything happens (`COME` = 2390 to 2442: our way passes into theirs; `JOIN` = 2508). The old closed bud is kept only in `%TEMP%/wo/before_iris/tm_bud.py` on the laptop. The shoot below the bud still belongs to `tm_vine.py`; `tm_path.BUD` = (13.37, 27.49, 38.73) m is where the old one hung, `tm_bud.BORN` = 39.68 s when it began to swell.
- **Light from outside:** `tm_sky.lights()` = three suns (`time_key` 6.2 warm, over our right shoulder, 33 degrees high; `time_fill` 1.7; `time_low` 1.5), turned and faded by `tm_sky.animate` (factor `bloom.light(t)["suns"]`, 1 until after 2420).
- **Our eyes:** `tm_path.path(t)` (t = own frame / 60) gives matrix `m`, `hfov`, `focus`. Keys: `PLACE` (metres) and `LOOK` (degrees), both softened over .11 s. We stand almost still at the end: frame, place, direction, distance to the bud: 2400 (13.1, 3.0, 23.2) (-.25, .92, .31) 29.0 m; 2440 (13.9, 11.8, 29.3) (-.10, .90, .43) 18.4 m; 2480 (14.1, 20.2, 35.7) (-.07, .94, .33) 8.0 m; 2500 (13.9, 23.1, 37.7) (-.06, .97, .24) 4.6 m; 2521 (13.7, 24.2, 38.5) (-.05, .98, .20) 3.4 m. Width of the view 73.8 to 70 degrees. The path goes on to 42.8 s. These are the numbers before `bloom.eyes_in_time` takes over from 2390 on. `PLACE` before 40.5 s and `LOOK` before 40.1 s must stay: people and vine stand beside the flight.
- **The sky alone:** `S = scene.build("final", ["none"]); scene.animate(S, first, last, cam=False)` loads only sky, stars and the three suns (under 1.1 GB) and turns them with the time. In numbers: `tm_turn.matrix("near" or "deep", t)`; pictures `spsky.dome()` of `space` (clouds, stars) and `assets/time/sky.exr` (our folds, strength `tm_sky.FOLDS`). Test: `bash time/t.sh "none|2440|640x360|12|sky"`.
- **What else is in view after 2380:** the vine with its people (`vine` in `scene.WHEN`), the last of our row at the left edge until about 2388.

## Run again from nothing
```
python tools/farm.py --who time -- py/bin/python time/bake_bodies.py                 animals and little people for the vine, 21 s
python tools/farm.py --who time -- "py/bin/python time/bake_heads.py 0 1; py/bin/python time/bake_people.py 0 1; py/bin/python time/bake_veil.py"      the ten people and their silk, 4 minutes
python tools/farm.py --who time -- py/bin/python time/paint_lotus.py                 skin of the lotus, 8 s
tools/b light time/bake_folk.py                                                     small people for the vine, needs assets/folk_*.blend, 10 s
tools/b time/bake_sky.py -- 4096                                                     our folds of the sky
bash time/t.sh "vine,bud|2400|960x540|24|name"      test pictures in a light slot (only without `us`: with people it is 2.8 GB); look/time/_name.jpg
bash time/n.sh "all|2300|960x540|24|name"           the same in a normal slot, for everything
```
