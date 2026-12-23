READY 21:54 (22 December, laptop clock), the lift: our part begins at own frame **1740** (room to 1752). Render **space 1740 to 1919** again, and **room 1735 to 1752** (gaze in room/scene.py). From 1920 on nothing has changed: eyes, butterfly and wings are the old numbers (`python space/same.py out/space_keep/before_lift 1920 2241`). Pictures: `look/space/lift/`.

Before that, still true from 1920 on: READY 20:43 (22 December, laptop clock), for the final: render **1800 to 2235** again; 1776 to 1799 and 2236 to 2241 are as they were (flight and star the same numbers, pictures equal to noise). Changed: rose cloud 1800 to 1866 | mist, lake shore 1866 to 2030 | foot of the river 1880 to 2030 | wings of the butterfly 1884 to 2100 | **calm flight over the forest 1936 to 2031** (glide at most .88, before 1.40; nowhere a jolt) | clouds that flashed past 2030 to 2100 | rose drift 2060 to 2074 | touched stars clear of the forearm 2151 to 2176 | cloud over the last star 2190 to 2234 | **last star seen as a small rose flower from about 2180, one even opening to 2236** (width .07 at 2190, .21 at 2202, .57 at 2214, .98 at 2226). Star touches, swells of light and gaze unchanged. Details: "Repairs for the final" at the end.
Earlier today (19:32), still true: 1860 to 2024 steady warm light in the forest with soft swells from 29.78, 30.95 and 32.12 s; 2070 to 2076 no sleeve in the corner; the light line round the butterfly lies only on the side the light comes from.

Before that: ready (22 December, 18:46 laptop clock): frames 1776 to 2241, `src/render.py -- space 1776-2241`. Star touches at 34.744, 35.036, 35.328, 35.620, 35.912 s; the last star opens from 36.27 s (since 20:00). 1776 to 1788 is exactly the room's sky, the bloom grows from 1789 (29.80) to 1845 (30.75), the butterfly comes in blue at 1800.

# space: film frames 1776 to 2241 (29.6 to 37.35 s), one slow flowing flight since 22 December, 17:55

`tools/b light src/render.py -- space 1758-2240:8 --res 480x270 --spp 12`

## The flight
| Film time | What | Gaze |
|---|---|---|
| to 29.0 s | up through the roof with the room's own eyes (`eyes.eye`), the room's sky | zenith |
| 29.0 to 32.3 | the butterfly passes us at 29.2, petals rise with us, the sky opens; on upwards and back over the trees in a wide swing | sinks from the zenith to 9 degrees under the horizon, one turn; the house lies below us from 31.7 to 32.5 s |
| 32.3 to 35.0 | forward past the house, in a soft arc over the forest (122 m high at 33.0 s), along the river, up with it into the stars; the small butterfly ahead (it comes up over the lower edge at 30.0 s, climbs with its blue back to us, then tips forward and leads us) | rises all the time with the river |
| 35.0 to 36.15 | fingertips in the stream of stars | nearly still |
| 35.7 to 37.35 | the last star opens, we glide into its heart (frame 2241 = old 2101) | turns slowly to the heart |

**Turning: 43 degrees a second at most, starts and stops with 63 a second per second at most** (`python space/check_turn.py`; before: 216). It is limited by the way it is built: `turned()` in sppath.py makes every big turn from `RATE` and `SOFT`. The speed along the way is one curve (`SPEED`), the way one curve through points (`WAY`), so nothing stops or jumps. `python space/check_way.py` prints place, speed, gaze and where the house is in the picture.

**For the music:** fingertips touch stars, and big ones open, at 34.744, 35.036, 35.328, 35.620, 35.912 s (28.029 + k * MUSIC / 2, k = 23 to 27); small ones in between, every .073 s. The last star opens in one even move from 36.27 s, wide at 37.4 s. Soft swells of light start out over the jungle from the house at 29.78, 30.95 and 32.12 s (every second beat, M_(6), M_(10), M_(14)); they pass 105 m after 1 s and 300 m after 2.

**The clock of `time`:** `sppath.crossing(t)` and `spsky.shared_world(..., 2102)` take times on the old clock, where the join lies at 35.036 s, and add `sppath.LATE` = 2.3333 s themselves. Times in the next two chapters are on that old clock.
`time/tm_turn.py`, `base()` asks for `sp.eye(JOIN + sp.LATE)` (changed by the lead, 18:20).

## For `time`: the star-flower we fly through
At **34.1 s** a star straight ahead starts to open, at **34.7 s** its petals fill the view, at **35.42 s** we pass through its heart.
- **What it looks like at the join (35.0 s):** a flower 27 m in radius, facing us, its heart in the middle of the picture. 13 petals to a ring, six rings. Petals of thin glowing glass and mother-of-pearl: blue, violet, sea green and rose running along them, fine bright veins from base to rim, a thin rose-gold edge. Round the heart a warm gold-white glow, about a tenth of the picture wide at 35.0 and a quarter at 35.2. The petals keep folding back and slide out over all four edges.
- The exact same flower for your scene (appended or built, no file needed):
```python
import parts, look; sp = parts.get("space", "sppath"); fl = parts.get("space", "spflower")
o = fl.star_flower(0, 5, "hero", name="last flower", soft=22.0)            # same seed and detail as mine
c = sp.crossing(t)      # c["m"]: 4x4 of the flower in the camera's own frame (x right, y up, z back), c["scale"], c["open"], c["hfov"]
# flower matrix in your world = your camera matrix @ c["m"]; scale = c["scale"]; fl.key_open(o, frames, [sp.crossing(f / 60)["open"] for f in frames])
```
  With that, both parts show the same petals in the same place from 34.6 to 35.5 s, and any frame can be the join.
- `soft=22.0` matters: without it the heart burns out to white close by. `scene.last_matrix`, `last_scale`, `last_open` stay as they are and follow any change I make to the path.
- Any other star-flower: `fl.star_flower(open, seed, detail)`, detail "far" 1,300 points, "near" 6,000, "hero" 70,000. Radius about 1 m when open, faces +z. `fl.set_open(o, x)`, `fl.key_open(o, frames, values)`: 0 bud, 1 open, 1.25 folded back.

## For `time`: our sky (since 16:32), the same clouds in the same place at frame 2102
Painted clouds of gas (violet, teal, rose, gold), dark blue between them, small spirals, and live stars. The picture is `space/tex/dome.png` on the farm (6144 x 3072, 16 bit, light = 4 * value squared), painted by `space/spdome.py`. Nothing to bake:
```python
import parts, look; sky = parts.get("space", "spsky")
sky.shared_world(MY_EYE_MATRIX_AT_FRAME_2102)      # your camera's world matrix there (4x4). Makes and sets the world, turned so that it stands as in our part at the join. gas=, stars= make each stronger or weaker
sky.dome_sharp(width_of_the_picture, 75)           # in animate(), after look.setup: keeps the stars finer than a pixel at any size
```
Only want the light in your own world shader: node group `sky.dome()`: put in a direction, get out "Gas" and "Stars" and add them. In that case turn the direction yourself (see `shared_world`).

## Files
| File | What |
|---|---|
| `sppath.py` | numbers only: the river (ground and sky), the camera, the hand, the last flower. Run it: speeds and turns. `check_hand.py`: where hand and maloca land in the picture |
| `spsky.py` | world, stars, the ribbon of water, light inside the water, gas clouds, lamps, the clock all shaders read |
| `spdome.py` | paints the sky all round (`py/bin/python space/spdome.py 6144`, 85 s on 4 threads, POWER=8) |
| `sppetals.py` | not used now: a turning swarm of petals over the open roof |
| `spwing.py`, `sphand.py` | the giant's strokes on every second beat of the old grid and its thin rim on the light's side; our fingers and the wakes they leave |
| `lite.py` | river and sky alone, for the light queue |
| `spearth.py` | land, treetops, fireflies, the maloca from above |
| `spcircle.py` | our circle seen from above, 31.7 to 32.5 s: nine small people (seats 1 to 9; seat 0 is us) waving on the beat, red cloth, small flames. `bloom()` folds the 28 real blades of `maloca` further out from 29.5 to 31.2 s (delta rotation, on top of maloca's own keys) and brings their dye back to full strength |
| `spflower.py` | the star-flower |
| `sppaint.py` | paints the gas and star dust into `tex/` on the farm (processor): `gas 0-11 1024`, `haze 0-5 1024` |
| `spwake.py` | petals, seeds and sparks that rise with us, 29.2 to 31.5 s |
| `spkit.py` | helpers |
| `job`, `sweep.sh` | small tests on the farm, one at a time |
| `check_petals.py`, `check_flash.py`, `check_clouds.py`, `check_star.py`, `glide.py`, `glides.py`, `fit_arc.py`, `step1.py` | checks for the final repairs, see there |
| `scene.py` | puts it together |
| `go`, `go2`, `sheet.py`, `shots.py` | quick looks |

## Good to know
- **No stand-ins in the film.** If the real butterfly, hand or maloca cannot be loaded the job stops with an error. Only `lite.py` goes on without them (`SPACE_STANDIN=1`). At 16:45 a preview got the flat stand-in butterfly: `butterfly.load` now gives runs outside its own seconds a light version without single wings, and `giant()` fails on it. `_whole` in scene.py goes round that.
- **The light over the jungle (since 19:25):** the forest has a steady warm light of its own (`CALM` in spearth.py) and soft swells on top (`SWELL`; `rings` in spsky.py). They are gone at 32.9 s, before we race over the land, else we would fly through them and the picture would flicker. Measure after any change: `python space/light.py DIR` (brightness frame by frame) and `python space/swell.py DIR_WITH DIR_WITHOUT` (second run with `RINGS=0`: what the swells alone add, in bands from top to bottom).
- **Our sleeve (since 19:25):** `shoulder` in scene.py hangs on our body and not on the river while our gaze still turns (until 34.8 s, from 36.1 s), else the sleeve swept past 6 cm before the lens at 2072 and 2073. `python space/check_arm.py` lists when any part of the arm is in the picture and how near: it must be one unbroken stretch (now 2098 to 2171).
- **The butterfly's rim (since 19:25):** `LIT` in spwing.py is the direction the light comes from as we see it (right and above); the rim lives only there and fades to nothing on the other side.
- **Things that are there for one to three frames only:** `py/bin/python space/blink.py DIR FROM TO STEP` on the farm lists where a picture differs from both neighbours while these agree. Its hits still have to be looked at: fast stars and mist near us show up too.
- **Rendering in pieces is safe since 18:44.** `maloca` keys its open roof only in a run that begins before 31 s (frame 1860); `animate` in scene.py therefore calls it once for 1850. Checked: 1926, 2046 and 2130, each alone in its own run, against the same frames of a long run: 0.2 to 0.45 of 255 on average, no visible difference. After any change try one frame alone from the middle.
- **Measured without a card, 4 threads (22 December, 18:43):** 1926 in final quality: loaded and keyed in 13 s, 2.9 GB at 480x270. **Not measured for the new flight:** seconds, memory and points at 2560x1440 with motion blur (the old flight had 2.8 million points and 29 s of loading and keying at 1698 to 1776). Good frames for it: 1790, 1820, 1926, 2000, 2046, 2090, 2130, 2190, 2235.
- **Lamps must be hidden from refraction too** (`visible_transmission = False`), not only from mirrors: the disc of a sun lamp stood as a pale wedge in the stream at 2040 to 2060. Found with `space/who.py` (leaves out one kind of object at a time) and `space/why.py` (turns one shader node of a material black at a time); both run without a card.
- What the water mirrors is not quite the sky we see: in the world shader, glossy rays get rose instead of gold (gold on dark water looks like dirty foam) and a long soft glint at the place of the sunset. The lamps are not mirrored.
- Where the river leaves the land (`sky` 0 to .3) the far water turns from a mirror into light (`rise` in `ribbon_material`), else there is a hard line where the mirror swings past the horizon.
- While the house is in view (30.3 to 32.4 s) the red dusk lamp is a little lower and the lamp of the sky higher (`animate` in scene.py).
- **Join with the room: IN. Frames 1776 to 1788 (29.60 to 29.80 s) are rendered by both parts and show the same sky, number for number.** `spsky.room_sky` is the sky of `river/env.py` (its own `_base`, same formulas for stars and Milky Way, numbers of `river/sky.py`): measured with the same camera at 1778 the two differ by 0.08 of 255 on average. **Whoever changes the stars or the Milky Way in `river/env.py` must change `room_sky` too.** Test without a card: `space/skytest.py` (first line tells how). The room uses `sppath.eye` (position + O) from 29.2 s, so **`sppath.eye(t)` from 29.2 to 29.9 s must not change** (`T_OFF` 29.30, `DOWN` 29.25, 99; saved numbers: `out/space_cam_ref.npy`).
- **The bloom:** `spsky.BLOOM` (29.80 to 30.75 s). Our river overhead stands exactly on the room's belt (last four points of `SKY` in sppath.py, `check_pole.py`), and everything grows out of it (`grown` in spsky.py): colours in the sky spread from the middle of the belt outwards and from overhead downwards, each cloud swells from its own middle, the ribbon widens from its middle line. The belt's own light swells, then gives way; the room's stars stay until we look down (31 to 32 s). Lower than 54 degrees, where the room never shows it, the belt bends over to where our river comes up.
- **The butterfly shows its blue side** from 1796 on: `morpho_place` holds its body upright with its back to us while it is over us or level with us (`b`), tips it into level flight between 31.25 and 32.15 s, and `space morpho light` (`MORPHO_LIGHT`, light linked, so it falls on nothing else) lights it from our side. `python space/check_blue.py` prints how far each wing's blue side faces us.
- **The open roof is in clear view** from about 1908 to 1950: trees that would stand before it, also when the swell lifts them, are low shrubs (`trees` in spearth.py; `python space/check_house.py` lists what still covers it).
- **Small pictures without a card:** `space/cpu.sh FRAMES SIZE SAMPLES FOLDER`: 4 threads, about 4 s a frame at 480x270, 3.8 GB. Frames with commas, no spaces: `"1922,2072,2130-2160:10"`.
- `sppetals.py` (a turning swarm of petals over the roof) is **not used** since 18:20: the room carries its own petals to the join.
- **32.6 to 33.8 s:** we fly 42 to 122 m over the water, at up to 1900 m a second; shreds of mist hang near the way (`mist` in spearth.py); trees that would touch us are taken out by numbers.
- Trees within 95 m of the house are smaller and closer together, so that their leaves have the right size from 130 m up; nothing grows within 21 m (bushes 15 m).
- Scene zero lies in the star flight (`sppath.O`), so that the hand is exact there. The maloca stands at `sppath.EARTH`.
- Blender 5.2 loses the material of a point cloud when points are deleted in geometry nodes: a Set Material node at the end puts it back.
- Stars never get smaller than about 1.35 pixels; what is lost in size is taken off their light, so they do not flicker.
- **Wing room (34.3 to 36.3 s):** `spwing.calm` makes the strokes smaller and `scene._giant` keeps the giant further off and higher, so that it stays whole in the picture and out of the water. `python space/check_wings.py` prints its edges in the picture (0 to 1) and its height over the river.
- **Wakes:** `sphand.wakes`: per finger a thread of light, a V of thin lines, ripples, glow, sparks; all from the age of the water behind the tip. Gold when young, then rose, then blue.
- The stream carries stars and flowers along with us at nearly our own speed (`spsky.flow`), else the wake would be gone in one frame.

## The lift, 29.0 to 32.0 s (22 December, 21:20, after Zach saw the rough film: "a weird pause" at 29.3 to 30.1)
- **Where we begin: own frame 1740.** Room and space both show 1740 to 1752. Until 28.95 s our eyes are number for number the room's (`HAND_OVER` in sppath.py); from 29.03 s (1742) our gaze sinks, so `room/scene.py` (`gaze`) takes our eyes from 28.9 s on. `python space/check_join.py [old sppath.py]`.
- **The gaze** starts .22 s earlier and turns a little slower (37 degrees a second instead of 42), so that it is the same as before from 31.7 s on; at 1920 the difference is 0.0000 m and .00004 degrees.
- **The butterfly** (`GUIDE` in scene.py, `beat` in spwing.py): wing tips over the lower edge at 29.21, nearly half the picture wide, one great calm stroke, wide open on 29.78, leans over from 30.0 to 30.6, on its old way from 31.5 s, in its old beat from 30.8 s. While we look straight up it is posed in the frame of our eyes, blue back to us (`c` in `morpho_place`). `python space/check_lead.py`.
- **What rises with us** (`spwake.py`): 5,500 petals, leaves and blossoms, 950 seeds, 14,400 golden sparks, all of them `bloom`'s own things. They come from behind us, pass us and grow small ahead. All ways are worked out before in numpy; whoever would appear inside the picture, before 29.215 s, nearer than 1.25 m or in the middle of the lens is left out. Also loads `bloom`'s rise and fall and `air`'s riders for the frames both parts show; from 1786 on these are shrunk to nothing, so that they do not lie round the house when we look down on it.
- **The sky** (`BLOOM`, `unwound` in spsky.py) opens from 29.12 to 30.12 s, from the zenith, where the golden heart stood, along three wound arms.
- **Measured** (`lead/motion.py`, 320x180, room to 1738 and space from 1740; before -> now, largest value in each half second): glide 29.0 .60 -> .76, 29.5 .20 -> .58, 30.0 .47 -> .43, 30.5 .45 -> .42, 31.0 .46 -> .41, 31.5 .45 -> .40. "new" .32 -> .90, .46 -> .79, **.47 -> .38**, .70 -> .74, 1.01 -> .93, 1.01 -> .95. The low "new" at 30.0 s stays: opening the sky until 30.7 s instead (tried, `look/space/t6`) did not change it and made 29.5 s poorer.
- **Shutter** (`lead/shutter.py -- space 1740 1935 3`): three lines, each a single copy in a single frame. Our petal (1815) and our seed (1824) pass .49 and .24 m from us behind our back (`python space/near.py 1815 1824`), so they are real, not wrong pairs. `bloom_rise_seeds` (1770, 2 of 480) are `bloom`'s own, not looked into.
- **The join** (`python space/pairs.py look/space/t2r look/space/j40 OUT 1740,1746,1752`, both 384x216, 8 samples): .85, .60 and .45 % of the picture differ by more than 60 of 255. Every petal lies on its twin; a last breath of brown smoke in the room at 1740 is not in ours. Picture: `look/space/j40/join.jpg`.
- `NOWAKE=1` leaves the petals out.

## No picture depends on its run (22 December, 23:00)
The final is made of hundreds of short runs. A run loads only what its stretch shows, and what one stretch had loaded stayed in the scene for the others:
- **Land and house** (loaded if the run begins before 2046) stood 2 km behind us in the petals of the last star, own 2203 to 2242: colour 1 to 1.7 darker. Now they hang on `Gate("land")` in scene.py: shrunk to nothing, lamps out from 2046 on.
- **Hand, star flowers, two lamps** (loaded if the run ends after 2030) were there for the lift too, 430 m away: they changed only the grain of the petals (1760, 1840), every petal stands in the same place. `Gate("flight")`: nothing until 2030. The light trails behind the fingers ride on the river, so they have their own switch (`here` in sphand.py).
- **The soft light on the butterfly** was missing in runs that begin at 2030 to 2040, where it still has a little power: `GLOW_END`.
- **`air`'s riders** were missing in runs that begin at 1765 to 1785. **The butterfly** was missing in runs that end before 1745. **`bloom_gold`** kept its power after the lift. If a run skipped from the lift to a later stretch, the petals stayed.
New things that only some runs load: put them behind a `Gate`, or load them always.
- **Pictures (`lead/alone.sh`, 640x360), mean colour before -> now:** 2240 1.70 -> .00, 2280 1.04 -> .01; 1760, 1840, 1920, 2000, 2080, 2160, 2170, 2200, 2262, 2284 all .00 to .01. Mean difference .36 to .57 everywhere (1760 was 2.59). Every frame rendered alone is as before the repair (colour within .01).
- Also clean (23:39): 1742, 1760, 1800, 1840, 1900 alone against together, and 2210 in the runs 2200 to 2210 and 2210 to 2220: colour within .01.
- **Against the preview** (`out/rough2/space`, 1280x720, 23:48): 1766, 1980, 2016, 2030, 2032, 2038, 2072, 2098, 2240 equal but for the grain (colour within .01). 2046, 2048, 2056: mean colour .02 to .04, only on the wings of the butterfly, which no longer have the dark land under them: bluer by at most 2.6, 3.0 and 6.8 of 255. Not to be seen side by side (`look/space/against_2056.jpg`, left now, right preview; `look/space/against_small.jpg` all). So there is a step of about 2.6 of 255 on the wings from 2045 to 2046. **Leave `EARTH_END` at 2046** (tested on the laptop 23 December, 03:37, final settings, 640x360): with 2046 the wings change by 0.5 of 255 in blue from 2045 to 2046, with 2072 by 2.0 from 2071 to 2072, four times as much.
- **Shutter** at the new switching points: 1780 to 1792 clean; 2026 to 2050 names up to 36 stars that we pass at about 20 m. They do not move themselves (`star_pairs.py`: 0.00 m), so they are no wrong pairs.
- `bash space/pure.sh NAME "FILM FRAMES" [final]` (processor only): every frame alone against all in one run, in numbers: all objects, copies, lamps, animated and set values, at the beginning, middle and end of the shutter. It must say ALL THE SAME. `bash space/proof.sh` does it with pictures.

**Pictures between our whole frames (film 2173 to 2284):** `hold()` in scene.py puts its steps halfway between two pictures of the run (`look.SHOTS`), each with the value at the picture's own time. Without SHOTS, and on whole frames, number for number as before. `blender -b --factory-startup -t 1 -P space/check_hold.py -- - out/space_keep/ready_lift/scene.py`: something stepped inside the open shutter in 39 of 126 pictures, now in none. `lead/shutter.py -- space 2173 2284 4 film`: before, star numbers changed in 6 of 28 pictures; now no FOUND line, also not with every film frame (112). `try_hold.py` runs that check with another `hold()` without touching scene.py.

## Repairs for the final (22 December, 19:40)
1. **Flower through the forearm (2156 to 2180):** the last two touched stars (`ASIDE` in scene.py) glide aside to the left after the touch, the big one opens more slowly. The touch itself stays at 35.912 s. `python space/check_petals.py` measures how deep any petal is inside the arm: before 5.7 cm at 2172, now none (only the two fingertips that touch stars at 2120 and 2136, 4 mm).
2. **Foot of the river (about 1880 to 2020):** over the last 600 m of water the mirror goes down and the light of the stream comes up (`lit`, `foot`, `FOOT` in `ribbon_material`); behind it the evening glow is held back, so that blue and violet show; 60,000 more small stars (`space stars foot`, own dice, all other stars stay where they are).
3. **Violet mist (1866 to 2030):** `canopy` in spearth.py writes the height of all leaves into a picture (2 m a pixel, made at load), and the mist thins out softly before it touches them (`MIST`). Before, flat sheets cut through the crowns and showed torn edges.
4. **Lake shore (1896 to 1960):** the open ground is moss and fern and has part of the forest's own warm light (`SHORE`, `open_` in `land_material`).
5. **Butterfly edge-on:** it lifts its wings to 44 degrees at most all the way to our hand (`early` in spwing.py, before 76 between 31.4 and 34.3 s). `python space/check_blue.py 1884 2100 4`: each wing always shows at least a quarter of its full width.
6. **Beige clouds:** `rosy` and `BEIGE` in spsky.py turn two places of our painted sky and one drift of the stream to rose. `dome()`, which `time` uses, is untouched, and nothing of it is left at 37.25 s.

7. **Clouds that flash past (2030 to 2100):** `PASS` in spsky.py: a cloud thins out between 10 and 3.5 frames before we would reach it (`pace` in the clock = metres we fly per frame). Before, five shone for one to four frames only (the strongest at 2057). `python space/check_flash.py 3.5 10`.
8. **Trees that pop up beside us (2010 to 2016):** `quick` in spearth.py makes trees low that would reach up to our horizon within 110 m of the fast way.
9. **Calm flight over the forest (1936 to 2031):** `_over_forest`, `ARC`, `ARC_Y`, `ARC_Z` in sppath.py. One even curve instead of two pieces: it rises softly to 122 m over the water and gains speed evenly. The old way also ran backwards for some frames where its pieces met (2000 to 2004). Measured with lead/motion.py at 320x180: glide at most .88 (before 1.40), fastest tenth 1.6 (2.16), jolt .36, nowhere over the limits. At 1944 we are 10 m from the old place, at 1996 about 200 m behind it (land hardly in view), from 2008 on within 20 m, from 2032 on exactly on it. Gaze unchanged. Tools: `glide.py` (from the numbers alone), `glides.py` (measured, frame by frame), `fit_arc.py` (the search).
10. **The last star (2150 to 2235):** a small bud from about 2150, opens in one even move from 2176 to 2236 (`last_open`, `last_scale`). Width in the picture: .07 at 2190, .21 at 2202, .57 at 2214, .98 at 2226. From 2236 on number for number as before, `crossing` too. Its rose bud tint goes over to mother-of-pearl from 2184 to 2222 for the whole flower at once (`last_rosy`, object property `rosy`; a flower without it, such as the one in `time`, has none). Before, it went by the distance of each petal, and the back petals stood white behind the front ones like a second flower. `python space/check_star.py`.

**Checked at the end (20:20 to 20:45, everything above in):** 1776 to 2241 in small pictures (`look/space/w2`, 320x180; frame by frame 1796 to 1812, 1936 to 2104 and 2150 to 2241, every second or third in between): nothing stands in the picture for a few frames only; what `step1.py` lists are blossoms, clouds and star flowers that leave over an edge. `against.py OLD NEW FROM TO` compares with older pictures. **Not measured:** anything at 2560x1440 (time, memory, blur, flicker).

**Small tests:** `bash space/job NAME "FRAMES" SIZE SAMPLES [BORDER=x0,y0,x1,y1]` (one job, processor, pictures in look/space/NAME). `bash space/sweep.sh` does the whole part in blocks.
