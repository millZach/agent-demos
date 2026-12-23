# maloca: the round house

**Works since 15:43, 22 December.** Names and calls stay as they are here.

**1674 IS READY (22 December, 16:47).** Rose, violet and teal through 28.0 s, round pupil. Picture at final settings: `look/maloca/final/1674.jpg`. Nothing that touches 1674 will be changed here without telling the lead.

Seconds a frame in the whole room at 2560x1440, 64 samples, motion blur (`--q final`): 1300 17.8 s (first frame, with setting up), 1560 13.6 s, 1674 11.7 s. Memory 4.7 GB at most. The dye costs about .7 s a frame of that, measured with the roof alone. Loading and keying: 15 s.

```python
import parts; maloca = parts.get("maloca")
h = maloca.load("final", parts=("roof", "frame", "mats", "things", "growth"))     # any of them
maloca.animate(h, f0, f1)                                                          # any stretch, may be called again
```
Collections `maloca_roof`, `maloca_frame`, `maloca_mats`, `maloca_things`, `maloca_growth`. Every material ends in a Principled BSDF and is called `maloca_...`.

## Places other builders need (metres, all in `places.json` too)
- **Inner posts** `maloca_post_in_0..7`, radius 4.4, trunk .10 to .11 thick, foot of the object at the floor (z = 0), top z = 5.25. **Front right = `maloca_post_in_1` (1.684, 4.065). Front left = `maloca_post_in_2` (-1.684, 4.065).** 0 (4.065, 1.684), 3 (-4.065, 1.684), 4 to 7 are behind us.
- **Outer posts** `maloca_post_out_00..13`, radius 6.8, .085 thick, top z = 3.25. In front: 00 (-1.327, 6.669), 13 (1.49, 6.635), 01 (-4.286, 5.279), 12 (4.203, 5.346), 11 (6.157, 2.886), 02 (-6.09, 3.025). They have a gap where the evening sun stands (-14 degrees).
- **Ring beams** `maloca_ring_in` (radius 4.4, middle z = 5.22), `maloca_ring_out` (radius 6.8, z = 3.22).
- **Mats** `maloca_mat_0..9` = seat number, own objects, origin in the middle, their +y looks at the middle of the circle. Ours, `maloca_mat_0`: 1.02 wide, 1.16 long, middle (0, .16). The others about .85 x .9 on the seats of DESIGN.md. Top of the weave about z = .008.
- **Floor** `maloca_floor` (boards along y, top z = 0, radius 7.4), `maloca_nails`, `maloca_underfloor`.
- **Things** `maloca_cloth` (.02, 2.86), `maloca_jug`, `maloca_candle_0/1` with `maloca_flame_0/1` and lamps `maloca_candle_light_0/1`, `maloca_petal_bowl` (.17, 2.79), `maloca_clay_pot` (.64, 4.30), `maloca_basket_0..3`, `maloca_drum`, `maloca_blanket_0..2`, `maloca_bottle_0..4`, `maloca_sandals_0..6`, `maloca_hammock` (left, between outer posts 1 and 2), `maloca_bundle_0..8` (dried leaves hanging from the beams).
- **Growth** `maloca_vine` (front right post and along the ring beam), `maloca_orchid_0..3` with their flowers on the left post, `_4..7` on the right, `maloca_flower_00..`, `maloca_moss_0` left, `_1` right.
- **Roof** `maloca_wheel` (empty, turns) > `maloca_blade_00..27` (main rafter + upper thatch, origin = hinge at radius 6.8) > `maloca_slice_..` (lower thatch).

## Light and mirror
- Looking straight up in river's light alone the roof wants about +0.9 stops at 21 to 25 s and +0.2 at 27.9 s.
- Our own head covers nearly the whole mirror of a flat brew (its share of the picture is about .96 whatever the distance). A head for mirrors must be a small stand-in, or the mirror must bend as in `hands`.

## Attributes for shaders
`st` = (across, metres along, id of the piece), `mk` = marks (roof: **x = metres of slope from the smoke hole; `air/blue.py` and `bloom/glow.py` read it, keep it**, then kind, tone). See `paint.py`.

## How the roof moves (`api.py`)
- `wheel(t)`: angle of the whole roof. Out of our sight (18.5 s) it steps on by six blades. It turns from 20.6 s: 25 degrees a second at 21.3 s, 57 at 23.5, about 100 at 25, 155 at 27.5, a little more than one full turn between 24 and 27.5 s, with a small push on every beat. From 27.6 s on it stands exactly as in the first version.
- `climb(k, t)`: **the living iris, 20.7 to 27.84 s**, added to every blade; `_climb(t)` works it out for all 28 at once. **The pupil stays a circle:** the fold of each blade is solved so that its end lands on one circle, which widens 8 % on each beat and springs back. Ends are off the circle by .3 % at most, after 26.28 s by about 2 %. The waves that run round the wheel are a bowing of the rafters outside the rim; twice their strength breaks the rings into steps and opens slits. After 26.28 s single ends tilt and tremble, a jolt more on each beat (`_late`, `shake`), and leaf scraps are shaken out on beats 60, 61 and 62. All of it is zero at 27.9 s.
- `rings.py`: **the dye**. One node group `maloca_rings` laid over the base colour of thatch, rafters, cord, posts and vine, after `air` has been there. `count(t)`: one ring a beat from 20.58 s, two a beat from 25.4 s, 95 cm apart and later 62 cm; four patterns in turn (petals emerald, diamonds rose, combs gold, drops blue). `rose` and `violet`: how far in from the edge those colours have come, in metres of slope (steps at 24.53 and 26.28 s). `TONE`: each blade its own strength of dye, so that the eye sees the turning. No light of its own. Every stretch of a run is keyed (`_seen`), so that a run over early and late frames keeps its early posts brown. The running pattern fades between 27.48 and 27.88 s (`KEEP` = how much of it stays); the opened roof is dark gold at the rim, then teal, rose and violet, until 28.0 s.
- `_want(t)`: half the angle of open sky seen from our eyes, as a table that gives a free hole of half the picture's height at 27.90, three quarters at 28.03, and is out of view by 28.32. **Change the timing of the opening there**; `_table()` works out how far the blades must swing for it, with our eyes already rising.
- `blade(k, t)`: swing round (every blade the same way, its rafter on the edge that faces the hole), fold outward, roll. `flex(v, t)`: bend, lag and twist by shape keys, seven kinds.
- `GLOW` and `GLOW_W`: a lamp `maloca_roof_light` that shines from below on the collection `maloca_roof` only (light linking), made by `load` when "roof" is asked for. It is on from 0 to 1.92 s and from 68.32 s on, when the roof is seen only in the brew, and off (0 W) whenever we look at the roof itself (it enters our view at 1.95 s and leaves it at 68.28 s: if `src/eyes.py` changes there, check these times). **`GLOW_W` stays at 2600: the lead chose frame 0 with it, and `hands` has tuned the mirror of the brew to it.** Change neither alone.
- 170 leaf scraps `maloca_bit_000..` fall from 20.4 s on, most of them when the roof opens. They are pure functions of time too. Before 20.4 s and after 45 s they are keyed to no size at all, also in a run that covers early and late frames together.
- Runs that do not touch 18.4 to 31 s get no keyframes on the roof, so nothing is sent to the card again.

## Pictures for looking
Write `todo.txt` (see `shots.py`), then `python tools/farm.py --who maloca --get look/maloca -- bash maloca/run.sh`. A line `build` makes the asset again first (6 s).

## Files
`geo.py` numpy grids and tubes with the two attributes. `nodes.py` short language for shaders. `paint.py` all materials. `roof.py`, `frame.py` (floor, posts, beams), `weave.py` (mats), `things.py`, `growth.py`. `build.py` puts them together and writes `places.json`.
