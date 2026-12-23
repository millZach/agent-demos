# people: the healer and the circle (seats 2 to 9)

**READY 19:44 Pacific, 22 December: frames 0 to 1700 (sitting) and 3516 to 4339 (dance, sitting down, morning), seats 2 to 9. New for the final: all 16 assets `assets/people_<seat>_<sit|late>.blend`, `assets/people_move/`, `people/cast.py`, `people/api.py`.** Changed after the rough film:
- **Healer:** silver hair in layers, thinner, with waves and loose hairs, lies on the blouse and swings a moment behind the dance (3516 to 3830). Open laughing eyes, straight at us, 59.25 to 60.8 s and 61.25 to 63.7 s (3555 to 3648, 3675 to 3822).
- **All faces of the dance (3516 to 3860):** the iris is seen, a light in it, lower lids up (`see` in `cast.face`, muscle `wide`); teeth light in the shade of the lip as with the stranger (`mats.tooth`, the way of `face/build.py`). Seats 6, 7 and 8 (yellow, green, red-haired) changed most. A small warm lamp on the cheek of seats 4, 2 and 5 only (`CHEEK` in `api.py`, light linking: it reaches nothing but the head).
- **Lips:** no pale edge inside, darker and rosier, softer shine; seat 2 opens the mouth less wide.
- **Sitting down (3760 to 3900):** seat 3 begins at 62.72 s, seat 2 at 63.02, seat 4 at 63.38 (`DOWN`), each in another way; 4 and 2 look at us, 3 at 2 (`GLANCE`). Seat 2's arm no longer covers the face of seat 3. **The chests of seats 2, 3 and 4 have moved between 58 and 65 s**: who reads `chest()` live needs nothing, `butterfly/flock.py` has positions copied by hand.
- **Evening (612 to 1240):** glints of the candles and of the growing light in every eye; one after the other they see it: a breath, brows and open eyes, then the smile, from 10.70 s (seat 6) to 11.60 s (seat 9) (`SEES`, `awe`).
- Pictures: `look/people/face_c.jpg` (evening), `face_h.jpg` (17 s), `face_f.jpg`, `face_g.jpg`, `face_i.jpg` (dance and sitting down), `sit_b.jpg` (the way down, clay). They are close-ups in the river's light, not in the finished room.
- Tools: `faces.py` + `face1.sh` (close-ups, one light job; one scene per call, four people at most to stay under 2 GB; all eight in one scene are 2.4 GB there, with Blender, river and floor), `preview.py` (whole people from our eyes, no card), `sheet.py` and `crop.py` (rendered frames), `heads.sh`, `all.sh` (rebuild everything). Heads are 1.3 mm (seats 3 and 5: 1.5 mm) with maps of 1024. The state before tonight: `out/people/before/` on the farm.

**READY (22 December, 18:15): frames 0 to 478 and 3516 to 4339, seats 2 to 9, everybody alive to the last frame.** Take-off at 68.26 s is in: seats 2, 3 and 4 turn to the butterfly by 68.9 s and laugh by 69.1 s, the healer goes part of the way and is back with us by 70.3 s (seen with test sky and floor: `look/people/end_b.jpg`). The healer looks at us from 2.7 to 7.4 s, so 5.4 to 6.2 s is covered. New since that picture: seat 3's hair no longer comes out through the shirt (dark spot on the back, `look/people/hair3.jpg`, upper row before, lower row after); assets `people_3_late` and `people_9_late` of 18:13. Please look first at: the dance 58.4 to 63 s on the new beat, the smiles at 3 to 6 s, seat 3's back at 64 to 70 s. I have not seen these three rendered.

**18:30, 22 December: sitting heads that came apart (eyes, teeth, hair 13 to 40 mm beside the skin) are repaired.** The acting at 4.0 s had changed at 18:00 (and the beat at 17:35), and 4.0 s was also the pose in which the sitting assets were built. That pose is now frozen in `people/ref_sit.npz` and read through `cast.ref(seat, t)` by `api.py`, `asset.py` and `skins.py`, so acting at 4 s is free again. The late poses (60.0 and 66.0 s) are not frozen: they must stay, or clothes, skin and assets of the late scene have to be made again. **After every change of `cast.py` or `src/clock.py`: `bash people/posecheck.sh` (no card, 20 s), it must say wrong: 0 twice.** `tools/farm.py` does not send .npz files, copy `ref_sit.npz` by hand if it is ever made again.

**18:00, 22 December: everybody is alive to the last frame (4339, 72.3 s).** After 66 s they breathe, sway and laugh softly (`mirth`); when the butterfly leaves our cup seats 2, 3 and 4 turn to it over their right shoulder (we see laughing profiles), follow it out into the morning, the healer goes half the way with it and comes back to us. The flight is read live from `butterfly/perform.py` (`OFF2`, `GONE2`, `pose`), so a new timing there needs nothing here. Smiles at us now meet the slower first turn: seat 4 at 3.0 to 4.1 and 4.8 to 6.2 s, seat 3 at 3.2 to 4.3 and 4.7 to 5.7 s, seat 2 at 3.5 to 4.9 s, healer 2.7 to 7.4 s, seat 6 at 4.7 to 6.3 s. Seat 3's parting, seat 2's spike, seat 4's arms and sleeves, open eyes: done since 17:42.

## Ready to use
**figure.py** for `time` (needs numba, so run it with py/bin/python, not in Blender; save an .npz and load that):
```python
import sys; sys.path.insert(0, "/root/work/wideopen/people")
from figure import figure
V, F, part = figure(age=34, pose=.25, seed=0)      # points (n, 3), quads (m, 4), part of every point: 0 skin, 1 hair, 2 shirt, 3 trousers, 4 eyeballs
```
Metres, faces +y, right hand at +x, feet on z = 0, over x = y = 0. age 1 to 90 (below 1.15 a crawl, 1.45 wobbly steps with the arms out). pose = phase of the walk, 0 to 1 = two steps (0 right heel lands, .5 left heel). Smooth in age and pose. seed 0 = us (dark curls to the jaw, cream shirt); other seeds = other builds and faces. About .8 s and 13000 points each, `points=5000` for fewer. One stride of a grown-up is 1.0 m on the ground.
Example that makes a row: the end of figure.py; example that loads it in Blender: clay.py.

**api.py** (see its first lines): `load(q, seats)`, `animate(h, f0, f1)`, `hearts(h, f0, f1)`, `chest(seat, f)`. Set `look.RANGE` before load. `chest` needs no asset.
Who is used: only people named in `assets/people_ready.txt` (`5_sit 4_sit 5_late ...`); the others come from the stand-ins in `assets/people.blend`. `PEOPLE_ALL=1` in the environment takes everything there is (for tests).

## How a person is made (all on the processor, then one light Blender job)
| step | file | writes |
|---|---|---|
| head: face builder's kit (`headkit/`, a snapshot of `face/`), one `edit()` and one row of numbers per person in `WHO` | `kithead.py seat [cell mm] [map size]` | `people/cache/fullhead<seat>.npz`, `people/tex/face<seat>_*.png` |
| hair on that head | `hair.py`, run by `hairtest.py seat` | `people/cache/hair<seat>.npz` |
| clothes: cut round the body, hung, blankets and beads laid on; `late` = one simulated performance 57.6 to 66 s | `cloth.py`, `wardrobe.py seat sit/late` | `people/cache/cloth_<seat>_<phase>.npz` |
| bare arms, hands, feet, neckline, all weights | `skins.py seat phase` | `people/cache/body_<seat>_<phase>.npz`, `assets/people_move/` (late) |
| Blender asset | `asset.py -- seat phase` | `assets/people_<seat>_<phase>.blend` |

`bash people/make.sh sit|late seat ...` does all of it, two people at a time, two threads each; `SKIP="head hair cloth"` leaves steps out. `quick.sh 'command'` pauses the long clothes runs for something short.
`assets.sh sit|late seat ...` only the Blender assets again (materials, maps, glow), `both.sh` skin and assets of everybody in both scenes (about 3 minutes). One person's danced clothes take about 1 minute.

**What needs what again.** Head turns, gaze, faces, fingers, seated sway (`cast.py`): nothing, it is all keyed at load. (But not at exactly 60.0 and 66.0 s, the poses of the late assets: see the top.) A torso, arm or place in the late scene: that person's clothes, `SKIP="head hair" make.sh late <seat>`. `HOLD` ties pairs together (7 and 6, 4 and 2 to 3), so a change of one may mean both.
- Head turns of seats 3 and 9 in the late scene beyond the present ones: `py/bin/python people/trim.py 3 late` (20 s, no card) and `people/assets.sh late 3`. It ends every strand where it first goes under the shirt. `people/quick.py out.jpg seat phase t1 t2 ...` draws hair, head and shirt from our eyes without a card (20 s).

- Bodies, ages, bones, reach of arms: `body.py`. Who they are, where they sit, poses, looks, faces, heart, gaze: `cast.py`, all plain functions of film time. Arms round each other: `HOLD`. Expressions: `mix()` turns "smile, jaw, round lips, eyes closed by the smile" into the kit's muscles; `face(k, t)` is the acting. Mouth never wider open than jaw .6.
- Heads rest with the lips closed (the kit's "close" is baked in), so `close = -1` opens the lips again; `mix()` does that by itself.
- Skin is the kit's, with own lip, beard-shadow and age-spot numbers (`headkit/paint.py` differs from `face/paint.py` in that, in cheek lines for old people, and in ears that let no light through).

## Looking
`tools/b light people/portrait.py -- out.jpg 5,4 5.5 620 0,30 act=5.6 / smile_r=1.2 smile_l=1.1` heads large in the film's light (`act` = the film's own expression at that second).
`PEOPLE_ALL=1 SEATS=4,5,6 ZOOM=2.2 AT=0,-7 tools/b light people/placetest.py -- out.jpg 1280x720 64 5.6 7.2` people through api.py seen from our eyes. `sheet.py out.jpg columns width frame ...` puts rendered frames side by side. `joints.py t ...` tells which joints go through the mat, `motion.py t0 t1` finds jumps and frozen people (both run on the laptop, seconds). `hemtest.py` checks that every shirt is whole all round, `poke.py` which skin comes through the danced clothes, `memtest.py` where the memory goes.

## Who is in the film (`assets/people_ready.txt` is the switch)
| seat | who | seated, 0 to 20 s | standing and sitting again, 57.6 to 70 s |
|---|---|---|---|
| 5 | the healer, 75, silver hair, white blouse, skirt with petals, scales and ripples, seed strings, palm leaves | in since 16:40 | in since 17:05 |
| 4 | young man, 27, short natural curls, indigo shirt, sand trousers | in since 16:40 | in since 17:05 |
| 6 | woman, 52, hair in a knot, ochre tunic, earth-red shawl | in since 16:40 | in since 17:05 |
| 3 | young woman, 25, straight black hair, cream shirt, green trousers | in since 16:40 | in since 17:05 |
| 7 | man, 67, white beard, green shirt, striped blanket | in since 16:40 | in since 17:05 |
| 2 | woman, 38, cropped hair, earth-red sleeveless top, ochre trousers | in since 16:40 | in since 17:05 |
| 8 | young man, 21, copper hair, blue-grey shirt, brown trousers | in since 16:40 | in since 17:05 |
| 9 | woman, 61, grey bob, indigo tunic, kneeling with a blanket | in since 16:40 | in since 17:05 |

**17:42, 22 December: the late clothes of all eight are danced again on the new beat (102.75 a minute), with a looser bounce and arms that float after the beat.** If the beat changes once more: `SKIP="head hair" make.sh late 2 3 4 5 6 7 8 9` (about 5 minutes).

## Things learned (so nobody falls into them again)
- A sleeve's cut must only cut points on the arm (`onarm` in `cloth.garment`), or long shirts lose their sides and hang as bibs.
- Joined arm segments with a large blend radius bulge at every joint like sausages: radius .003 inside an arm, and the arm mesh is smoothed 26 times.
- A raised arm slides out of a loose sleeve: the outer side of the sleeve holds to the upper arm in the simulation (`cloth.sleeves`, `held`).
- Skin made in a pose where the elbow touches the side fuses there and stretches into a web later: seat 2's late skin is made in the rest pose (`atrest`).
- The glow of a heart on cloth is stored in the cloth's points, measured at 60.6 s for the late scene (the cloth moves over the chest).
- The rim of the head's neck skin sinks under the chest skin (`asset.build`), or it comes out below the collar.
- Relief maps are 8 bits with a grain; 16 bits load as floats and cost .3 GB for eight people.
- Never let a waiting script look for its own words with pgrep.
