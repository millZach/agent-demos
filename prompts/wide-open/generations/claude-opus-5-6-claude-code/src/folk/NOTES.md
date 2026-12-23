# folk/ - the happy people of worlds 1, 2, 3, 5, 7, and ourselves at four ages for `time`

**READY 20:05 for the final (22 Dec).** Repairs since the rough film; names, sizes and calls are the same, nobody has to change anything.
| who (file `assets/folk_...blend`) | what is different | seen in frames |
|---|---|---|
| kito_jump, the dancer | no deep squat any more: knees half as far apart, the cloth hangs between the legs | world 3: 2838 to 2904, world 7: 3141 to 3188 |
| lumi in tomas_lift and yara_lift, the girl held up | nearly black chestnut hair, warm brown skin, turquoise dress with cream seeds, open dark eyes | world 5: 2976 to 3060, world 7: 3141 to 3192 |
| tomas_lift, the father | eyes open, darker iris | world 5: 2976 to 3060 |
| beni_hang, the boy under the parachute | holds the lower end of the seed: before, it covered half his face; he hangs 30 cm lower | world 7: 3141 to 3194 |
| yara_jump, yara_lift, mila_jump, mila_wave, rosa_jump, rosa_wave, kito_wave, opa_open | lids open, faces turned up to us a little, Rosa's skin less black in the shade | world 2: 2733 to 2806, worlds 5 and 7 |
| everybody, also the 12 `us...` | the line between neck and chest: no folds, no flaps (a few pixels) | wherever they are |

Changed code: `crew.py`, `heads.py`, `looks.py`, `cloths.py`, `tuck.py`, `bake.py`; new: `neck.sh`, `lacks.py`, `phases.py`, `rough.py`, `headpitch.py`, `above.py`, `collar.py`.
Seen as real pictures, 1280x720: world 5 at 3048 and 3054 (`look/folk/w5/`, `look/folk/w5b/3054.jpg` with the father's open eyes), world 7 at 3172, 3182, 3190 (`look/folk/w7/`) and the rough film's own 3140 to 3212. The dancer: world 3 at 2880, 2886, 2890, 2896 (`look/folk/w3/`, 20:35) and world 7 at 3166 to 3184. World 2 and the `us...` people only as grey previews since the change.
Worlds 1 (boat), 4 and 6: looked through, nothing to repair (4 and 6 have no people).

## For `time`: ourselves at 6, 14, 30 and 75
**All four are in since 17:25**: `time_us6`, `time_us14`, `time_us30`, `time_us75`, each with three movements. Seen in space with ribbons tied to the hands: `look/folk/silk_0.jpg`, `silk_1.jpg` (made by `folk/silk.py`, which calls them exactly as below; copy from it). Last replaced at about 19:25 (only the skin low on the neck, a few pixels; same names, sizes and calls); nothing more is planned.

```python
import parts; folk = parts.get("folk")
o = folk.person("time_us30", col, kind="jump", size=1.0)       # faces +y, 1.66 tall at size 1; you place, turn, scale and parent it
folk.person_keys(o, frames, times, phase=.3, beats=4)           # beats 2 = as danced on earth; 4 to 8 = floating in space, still smooth
H = folk.hands(o, times, phase=.3, beats=4)                     # (times, 4, 3): palm right, palm left, tip of the middle finger right, left, in the space of o
```
* Use the same phase and beats in `person_keys` and `hands`, then the silk stays in the hands. World place = `o.matrix_world @ H`. Without Blender: `folk/crew.py hands("us30", "jump")` gives the 16 phases (same numbers; needs `py/bin/python`).
* The movement is soft all round the loop (`folk/smooth.py`: the strongest change of speed is at most 2 times the usual one), so it can run as slowly as you like.
* `kind`: `"jump"` = one great leap after the other, legs open like scissors. `"open"` = from foot to foot, free knee swings up and out, a wave runs from hand to hand. `"wave"` = one arm high, the other wide, leg lifted behind, then over to the other side. Arms are open wide in all three. No floor: the feet hang free.
* `size`: 6 years .70, 14 years .96, 30 years 1.0, 75 years .98.
* Shirt colours (linear, for the silk): 6 saffron (.87, .50, .095), 14 coral (.80, .225, .135), 30 cream (.85, .78, .63), 75 teal (.085, .35, .34). Drawing in the linen: rings of water at the hem, seeds that rise from them, the same at every age.
* One figure: 120,000 to 141,000 points, 93,000 to 115,000 points of hair, 71 to 78 MB as a file. Measured with motion blur: four different ones together 1.04 GB of program memory: the first adds .28, the others .23 to .27 each (`folk/weigh.py`); on the card .1 to .25 GB each. Two movements of the same age count as two. If it is too much: `THIN=.4 bash folk/bl fasset.py -- us30_open` leaves out more hair.
* The laugh is read from the front: heads are level, so put the camera at head height or a little above, not below. From far below the corners of the mouth seem to hang.
* A still figure is fine too: key one phase.

## Worlds: switching over (works since 16:43 on 22 Dec; `worlds` and `worlds2` have done it)
`folk/api.py` has the same calls as `worlds/folk.py`: `person`, `person_keys`, `face` (and `poses`, `rot`, so that old callers do not fall over).

* `worlds/world1.py`, `world2.py`, `world3.py`: `import parts; folk = parts.get("folk")`. Keep `worlds/folk.py` in place: `worlds/fawn.py` still takes `_blob` and `rot` from it. `person_keys` and `face` of the new one also move the fawns.
* `worlds2/crowd.py` line 7: `folk = parts.get("folk")`. "lift" already holds a child, so a name that ends in `_child` gives an empty object (nothing to see, can be keyed).

* Speed: `beats` counts in `clock.BEAT` and stays that way. `worlds/hello.py` and `worlds2/crowd.py` already turn it into two beats of the music (1.17 s a round), which looks calm and wide; slower is fine for everybody except the jumps (a jump slower than about 1.4 s hangs in the air).
* We fly a little higher than their heads, so everybody looks up: the two who hold a child 13 to 17 degrees, those whom we pass from well above (`HIGH` in `crew.py`: rosa jump, mila wave) about 10, the other jumpers 0 to 7. Looking down, a laughing eye reads as shut, so the lids stay open (`eu`, `el`, `hood` in `heads.py`, `squint` in `LAUGH`; done for yara, rosa, kito, mila, tomas, lumi, opa). Seen from above without a card: `bash folk/py above.py tomas_lift+lumi_held-tomas 0 15`.

Who comes is decided in `CAST` in `folk/api.py` by the name of the call (`worlds1_p0`, `..._father`). Somebody who is not made yet is replaced by one who is.

## Who they are
| name | who | clothes | made as |
|---|---|---|---|
| ama | young woman, very dark skin, a cloud of curls | marigold dress, hem of flames | jump, open |
| yara | woman, long black hair | dress from sea green up to white | jump, lift (holds lumi) |
| rosa | round woman of 52, darkest skin, grey curls | white blouse, berry skirt | jump, wave |
| tomas | father, short beard | white shirt, dark blue trousers | lift (holds lumi) |
| opa | laughing man of 71, white hair and beard | orange shirt, sand trousers | open |
| kito | tall dancer, twisted locks | teal tunic with scales, cream trousers, orange sash | jump, wave |
| mila | girl of 9, long fair hair, freckles | lilac dress with flowers | jump, wave |
| beni | boy of 5, mop of curls | orange striped shirt, teal shorts | jump, hang |
| lumi | girl of 3 or 4, held up high; nearly black chestnut hair, warm brown skin, dark eyes (since 19:29; pale before, she looked like a white doll against the sun) | turquoise dress with cream seeds | in yara_lift and tomas_lift |
| us6, us14, us30, us75 | ourselves: warm brown skin, freckles, big dark ringlets (grey at 75) | loose linen shirt and trousers | jump, open, wave |

## How it is made (all from numbers, no pictures from outside)
1. `heads.py who ...` the laughing head from the face kit (`headkit/`), its form in `FACE`, its laugh in `LAUGH`; 3 maps in `folk/tex/`. `bash folk/py heads.py ama yara tag=x`, picture `look/folk/heads_x.jpg`.
2. `cloths.py who ...` the drawings in the cloth, picture `look/folk/cloths.jpg`.
3. `bake.py who kind` body, clothes (falling cloth, 54 frames of 8 steps, one loop = two beats), hair (520 guide strands swing, the rest follow), kept as 16 phases. Body numbers and movements in `crew.py`, clothes and hair in `looks.py`, hair styles in `fhair.py`. Picture `look/folk/b_<who>_<kind>.jpg`.
   At the end `tuck.py` keeps skin that lies under cloth under it (chest at the collar when the arms go up) and closes the line where the neck of the head meets the chest. `lip` lets the chest run on under the neck, `iron` smooths the folds the bent neck makes low down, `under` keeps the lower end of the neck under the chest. Before and after: `bash folk/py collar.py <who_kind>`, picture `look/folk/c_<who_kind>.jpg`. Only this step again for people who are there: `folk/neck.sh <who_kind> ...` on the farm (15 s each, no card; `folk/lacks.py` says who has not been through the last step); after a change to `tuck.py` itself bake first (`RE=1`), because finished ones are left alone.
4. `fasset.py` the .blend: one mesh with 16 shape keys, hair as real curves with a node group `swing`.

`bash folk/lane.sh ama_jump` does 3 and 4 for one (about 65 s with 4 threads); a lift needs `lumi_held_yara` before `yara_lift`. From the laptop: `folk/round.sh ama_jump yara_jump ...`, two of these side by side at most. A change to head or hair only: 1, then `RE=1` in front of `folk/round.sh` keeps the clothes (half the time). A change to the three painted maps only: 1, then `bash folk/bl fasset.py -- <name>`.

## Looking
`folk/shot.py` (daylight, several people), `folk/faces.py` (portraits), `folk/film.py` (one loop as a sheet, with motion blur), `folk/inworld.py` (in the real worlds), `folk/worlds_look.sh` (all five worlds from the laptop; waits in the queue, let it run in the background), `folk/again.sh` (everybody again with the clothes that are there, 6 minutes), `folk/last.sh` (everybody with new clothes), `folk/above.py` (a face seen from above, grey picture), `folk/collar.py` (neck and collar near), `folk/check.py` (does the loop close), `folk/smooth.py` (is the movement soft, straight from `crew.py`, 20 s), `folk/legs.py` (is every shin still inside its trouser leg), `folk/phases.py` (8 of the 16 phases from the front, grey, 20 s: the quickest look at a movement), `folk/rough.py` (pieces of the rough pictures of the worlds side by side), `folk/headpitch.py` (how far a head looks up), `folk/laughs.py` (tries laughs on one head), `folk/weigh.py` (memory). Use at the top of each file.

## Good to know
* `beni_hang` holds the lower end of the parachute's seed (`grip` in `crew.hang`). `worlds2/w7.py` puts that seed at 1.98 in his space, it reaches down to 1.39 and is 15 cm thick: with the hands higher up it covers his face (until 19:36). If the seed is moved, move `grip` with it; `folk/phases.py near beni_hang` draws both.
* No deep squat with the knees far apart in wide trousers: at the lowest point the cloth becomes one flat bar and the body looks cut in two (Kito, until 19:00).
* In a jump only the push off the ground and the landing are sudden, as in life; the legs fold softly and stay wide around the top (`m` in `jump`). `stand`, and all of ourselves, must stay soft: no `abs()` or `max(0, ..)` of a sine in `crew.py`, they make a jolt that shows in slow motion.
* `lumi_held` for two parents uses one file name in between: `lane.sh` locks it, so do not call `bake.py lumi held` twice at once by hand.
* Blender 5.2 moves the inputs of a node group with the path `modifiers["swing"].properties.inputs.<id>.value`. The old `modifiers["swing"]["<id>"]` is accepted and does nothing.
* Skin, hair and cloth colours belong to the person; the arguments `tone, hair, cloth, skirt, curly` are taken and not used.
* The people are shaped for 250 to 900 px of height. The faces also stand a portrait (`look/folk/k.jpg`, `k2.jpg`); nearer than that single hairs are too thick.
