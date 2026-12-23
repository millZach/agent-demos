# river: the light of the room and everything outside

## Ready to use (22 December)
- **15:40 `light()`**, **15:45 `load()` and `animate()`**: whole view in place at real size (river, jungle, near plants, canoe, birds). Function names stay as they are. Quality keeps rising in the same file.
```python
import parts; river = parts.get("river")
river.light(None, f0, f1)      # sun lamp, sky, stars, fill lamps. No asset needed. May be called for several stretches
h = river.load("final")        # "rough" = fewer trees. Honours look.RANGE (leaves out birds that are not on)
river.animate(h, f0, f1)       # water, fish rings, mist, plants, birds. May be called for several stretches
```
  Exposure stays at 0 in `look.setup()`. `light()` brings one world (`river_sky`) and these lamps; no camera or mirror sees any but the sun:

| lamp | what it stands for | table in `sky.py` |
|---|---|---|
| `river_sun` | the sun, .75 degrees wide | SUN |
| `river_water` | sun thrown up from the water, low in front, warm | LAMP water |
| `river_ripple` | the moving net of light under the roof | follows the sun |
| `river_up` | glow under the roof | LAMP up, WARM wup |
| `river_down` | soft cool light down on the circle | LAMP down, WARM wdown |
| `river_back` | the blue sky behind us, on the shadow side of people and posts | BACK |
| `river_sky_far` | the same sky on the far bank (the roof keeps it out of the room) | BACK |
| `river_heart` | warm lamp in the middle of the circle, as if flowers and hearts gave light | BAND heart |
| `river_top` | cool light in through the smoke hole | NIGHT top |

  **Colour (the lead's notes of 16:20 to 16:30):** the AgX look turns bright colours white, so colour comes from lower, purer numbers, never from brighter ones. From our eyes only 6 degrees below to 9.5 above the horizon show under the eave, so the bands of the sky are squeezed into that: AIR band and BAND high say how fast gold gives way to rose, and rose to blue; BAND narrow says how wide the gold is round the sun. 0 to 7 s are approved: do not change the rows for 0 to 6 s.
  Morning: `river_water` and `river_back` stand somewhere else than in the evening (`env.place()`), because the sun comes up 55 degrees right. TINT says how far gold and coral climb into the sky above the low sun.
  All light numbers are in `sky.py` in plain tables. Good test times: 3.35 (golden), 12.1 (sun touches the trees), 16 (rose), 19.5 (violet), 24 and 27.6 (dusk, straight up), 61 (dawn), 66 (morning sun).

## The sky overhead, 21 to 28.5 s (for `room` and `space`)
Comes from `light()` alone. Roof light (`up` in `sky.py`) climbs from 1.15 at 21.5 s to 2.45 at 28 s, warm. A cool lamp over the smoke hole (`river_top`, z = 10.4) rims the inner ends of the rafters from 22 s on.
- **Stars** use the same three layers as `space/spsky.py`: Voronoi on the direction at scales 26, 62 and 150, same thresholds (.62, .55, .45), same colours. So each star is in the same place after the join. Mine are 15 / 3.6 / 1.15 strong, .0008 wide, with a fourth faint layer at 290; the brightest come out first (25 s), thousands by 27.9 s.
- **Milky way:** a belt round the great circle with pole (.986, .131, .105): from ahead (+y), over us about 6 degrees to the left (-x), down behind us. Your star river passes 11 degrees left; the lead wants the belt right over us, so mine is a little nearer the middle. Warm in the middle, blue and rose at the edges, dark lanes.
- **Straight up at 28.3 s:** background about (.011, .011, .056) before stars and belt. Yours is (.0075, .0155, .050): a little more violet on your side would close the last of the gap.
- River level is z = -1.75 here (the floor hides the water nearer than about 23 m).

## State, 22 December 16:50
- **Done:** light of all four stretches, river, jungle, near plants, birds. 1,604,185 points stored, 3173 objects (instances), asset 97 MB.
- **Checked:** `check.py` with this asset. Flicker with a still camera at 5, 18, 27.4 and 64.3 s: render noise only. Movement on tile sheets: dusk flock (8 s), egrets (65 s), bats (15.5 s), leaves and vines (64 s). Fish rings at 3.8, 4.6 and 6.2 s (they were invisible before 16:47: the ripples inside a ring now die down). Tables: no steps, no kinks.
- **Join to `space` (frame 1697 to 1698), pictures side by side in `look/river/_join.jpg`:** they do not match. Space opens with bright rose and violet clouds and a white stream; mine is deep blue with a golden belt (middle brightness 15, 23, 59 against 40, 42, 74 of 255). The swell of light in `src/finish.py` peaks at 28.29 s and should hide it; the finished picture was not looked at. My stars were matched to the `spsky.py` of 15:40, not to the present one.
- **Not looked at:** the moving camera together with all parts at full size; the seven other fish rings.
- **Weak:** straight towards the morning sun the water is more rose than blue (away from the sun it is blue). Far crowns are made of loose leaf pads: fine from the platform, not for a close-up. The far trees hardly move.

## Files
- `sky.py` light tables, no Blender. `env.py` sky shader, lamps, the node group `river_env` that holds every number that changes with time. `nodes.py` shader maths helper.
- `geom.py` plants as numpy. `mats.py` surfaces, haze and mist (`river_air`: painted onto what is far away, no volumes) and the water. `build.py` places everything and writes `assets/river.blend` (2 to 10 s).
- `api.py` the calls above. `stage.py` stand-in room for tests. `shots.py` pictures, `sheet.py` several pictures on one, `rows.py` room frames without their black bars on one sheet, `motion.py` flicker test (its header explains `bare` and `tiles`), `check.py` proves that light() and load() fit together (run it after changing `env.py`).

## For the lead: seen in the room, not mine
- **The lit haze of `air` lays a beige veil over 330 and 660** since `air/visor.py` of 16:24: darkest 2 percent of the picture 15 instead of 2, whole picture 31 levels brighter in red (0 to 255). Pictures: `look/river/_c3.jpg`. The run without `air` also lacked bloom, hands, face and butterfly. My guess at a better `haze`: about .002 instead of .007; not tested.
- **Leaf scraps hang in the air before the roof turns.** In a run that covers both 3 s and 28 s (`ONLY=maloca,river ... room 201,330,726,870,1674`), the maloca's loose scraps (`bits()` in `maloca/roof.py`) float motionless in front of us from 3 to 14.5 s: a dark crescent 26.7 degrees left and .9 below the horizon, and a blurred leaf at the bottom of frame 201. They are absent from an earlier run with only the maloca (frame 200) and from all my own views. They need scale 0 until they fall.
