# butterfly: the blue morpho

**READY (checked with `src/eyes.py` of 18:16): evening landing, frames 324 to 456. Morning take-off and flight, frames 4050 to 4200.** Also changed, only wing beats and breathing: frames 456 to 996.
- Evening landing: it comes in past the low sun, left of the healer's face, sinks evenly with our eyes, turns to its seat in one slow curve and touches the rim at 6.66 s. No steadying wing beat any more: the wings close, and open on 7.007 as before. Always inside the widescreen picture.
- Morning take-off: wings flat on 67.74, they rise from 67.96, the first pull down is on 68.328 (`OFF2` = 68.256), then a wide soft curve, out at the upper right at 69.55 s, gone at 70.0. `focus(t)` is good until 69.5 s.
- Wing beats (two a beat) and breathing (flat on every bar) follow `clock.MUSIC`.
- `python butterfly/sketch.py out.jpg 5.6 7.2 4` draws the movement as wing outlines in our picture in seconds, without Blender.

## Ready to use (function names stay as they are)
```python
import parts; bf = parts.get("butterfly")
h = bf.load(q, lod=0)              # hero. lod=1: 1574 points, lod=2: 150 points (body and two wings)
bf.animate(h, f0, f1)              # the room: 5.3 to 24.6 s and 62.3 to 70.0 s, scaled to nothing outside. May be called for several stretches
bf.flock(h, f0, f1)                # 58.1 to 64.5 s, 3000 morphos streaming away from beside and behind our head. No keyframes, h may be None
bf.focus(t)                        # (distance, f-stop) that keeps its wings sharp in our eyes
bf.phases(lod=2, n=24)             # list of n objects, each a whole butterfly in one mesh, at wing-beat phase i / n (0 = wings up, .5 = down). Not in the scene: instance them
bf.at_phase(p, lod=1)              # one such mesh at any phase p; for the ribbon in `time`
bf.angle(p)                        # wing angle at phase p, degrees (0 flat, 90 shut above the back)
g = bf.giant(q)                    # the ship with galaxies in its wings, for `space`
bf.animate_giant(g, f0, f1, place) # place(t) -> dict(pos, ahead, up, span = width of the open wings in metres). One wing beat a bar, wings between 18 below and 36 above flat, so that they never turn edge-on when the back is raised 45 to 75 degrees from the line of sight
```
Butterfly frame: origin between the wings, +y = head, +x = its right, +z = its back. Real size: 137 mm across.

## For the room
- It follows `eyes.cup(t)` and `eyes.eye(t)`. The feet hold the lip given in `hands/cupshape.py` (crest radius 55.3 mm, 12 mm above the brew). Another cup: `perform.set_rim(outer, inner, height)`.
- It lands at 172 degrees round the rim (0 = right, 90 = far side), turned to the right, and walks to 150. In the morning: 134 to 123. Its feet need about 14 degrees of free lip either side. Keep fingers off that stretch of the lip.
- `animate(..., kick=1.0)`: a small soft light linked to the wings only, placed where the scales mirror it to our eyes, from 6.9 to 13.6 s and 63.6 to 69.5 s. A second one, `butterfly_behind`, stands behind the wings from 22.5 to 24.6 s, and the value node `lit` in the four wing materials turns the glow on; `animate` keys both. `kick=0` turns it off.

- **On the beat** (`python butterfly/beats.py` prints wing angles and what faces us, frame by frame): evening wings part at 6.91, blue on both sides at 7.00, flat at 7.07, a tiny swing past, at rest by 7.25, then breathing: flat on every bar of the music, half raised between. Over our eyes: it glides down with the light of the roof's opening in its wings (amber, honey, blue panes in the eye spots) from 23.6, shuts them at 23.95, rolls over, and opens its blue to us on 24.09, just under half the picture wide; it folds from 24.19 and has slipped out at the top by 24.45. After 24.62 it is gone until 62.3. Morning wings open on 63.94. It leaps at 68.26, the middle of the great first stroke is on 68.328. The flock is already streaming (80 in view) at 58.40, the first frame of the room.
- **The flock:** streams away from beside and behind our head, backs turned to our eyes, blue light through the wings, then swirls round the people and under the roof; outside or up the smoke hole by 64 s. None nearer than about .8 m. All keep off the lines from our eyes to the nine faces; those that would still cross one are left out (`FACES` in `flock.py`: standing places of `people/cast.py` and the dancing stranger, whose head `py/bin/python butterfly/manhead.py` prints. Change them there if anybody moves). Two lights felt by the flock only (`butterfly_flock_light`, `butterfly_flock_high`), 57.7 to 64.2 s. Density: the shares `inner` and `mid` in `paths()`. `python butterfly/flockcheck.py` prints how many are in view, how near, how much of the picture they cover and who crosses a face, no Blender needed.
- **Focus:** `eyes.py` focuses at .40 m (7.0 s) and .32 m (8.4 s) at f/5.6, which leaves the wings soft. From 22.9 to 24.95 s `bf.focus(t)` narrows the pupil (f/22 at .36 m, eased in and out), so that wings and roof are both clear; without it the wings are soft at 24.09. From 6.3 to 9.4 s and 67.3 to 69.5 s use `e["focus"], e["fstop"] = bf.focus(t)` (it follows the wings, f/11, about the pupil of a real eye).
- **Memory** (total of an otherwise empty render is .7 GB): the hero adds .9 GB, the flock with the light butterfly .2 GB. `load(q, lod=0)` picks by itself: a run (`look.RANGE`) that touches neither 5.2 to 28.9 s nor 65.0 to 70.1 s gets the light one (1,574 points, `atlas.png`). The hero is needed from 65.0 s, because it is back at the edge of the picture at 65.2 s, 900 pixels wide. A run that crosses 64.7 to 65.0 s carries both: let one run end at frame 3899 and the next begin at 3900.
- Time: hero half a second for 960x540 at 40 samples, 8 s for 2560x1440 at 64 samples (test room).
- `python butterfly/frames.py [t ...]` prints where the wings are in the picture, whether they leave the widescreen crop, whether a foot has left its hold and whether shut wings cross.

## Files
| File | What |
|---|---|
| `wing.py` | outline, veins, relief and colour pattern of the wings (numpy) |
| `maps.py` | paints about 140,000 single scales on each side of each wing into `tex/` |
| `sky.py`, `galaxies.py` | the galaxies inside the giant's wings: pictures, and the shader that lays them at three depths |
| `nodes.py` | materials |
| `build.py` | models everything, saves `assets/butterfly.blend` (2 s once `tex/` is there) |
| `perform.py` | the performance as a pure function of film time (numpy; run it to see where the butterfly is in the picture) |
| `flock.py` | the thousands in the room |
| `api.py`, `shots.py` | what others call; test pictures |
| `frames.py`, `beats.py`, `flockcheck.py` | numbers: hero in the picture, feet, crossing wings; the moments on the beat; the flock |

Rebuild from nothing: the commands in the headers of `maps.py`, `sky.py`, `build.py`, in that order.
