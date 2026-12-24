# From `skin` to `giant`: the two close-up maps

Computed with the film's real mirrored rays (`tools/b cpu skin/where.py` prints all of it again).

## The point the camera backs away from = middle of both close-ups
| | |
|---|---|
| in the map | **longitude L = 32.075 degrees (right of the middle), latitude B = 5.263 degrees (up)** |
| in the picture, 0 to 1 | u = 0.589097, v = 0.529239 (from below) |
| in all.png, 16384 x 8192 | column 9651.8, row 3856.5 from the top |
| direction, object frame of `world.giant()` | (-0.917803, -0.386296, 0.091716) |
| direction, frame of the cabin | (0.773492, 0.633390, -0.022939) |

L = (u - .5) * 360 to the right, B = (v - .5) * 180 up, exactly as in `out/ring/giant_0.png`.
(Object frame: p = (cos B cos(L0 - L), cos B sin(L0 - L), sin B), L0 = -125.0991 degrees.)
The middle of the picture stays there until 16.5 s. Then it wanders: 17.0 s L 29, 17.4 s L 21, 18.0 s L 4, 19.2 s L -18.

## Size: please a little larger than in the order
| file | across | why |
|---|---|---|
| `w2.png` | **0.24 rad** (not 0.14) | from 15.0 to 16.0 s the picture always shows about 0.14 to 0.16 x 0.08 to 0.09 rad (the film's swirls shrink then, the planet does not), and it lies turned by 40 degrees: its corners reach 0.112 rad from the middle |
| `w1.png` | **1.0 rad** (0.70 also works) | takes over at about 16.2 s; corners at 16.8 s: 0.43 rad |

Finest detail the picture can show: 16 000 pixels per rad until 16.0 s, 9 400 at 16.4 s, 6 800 at 16.6 s, 5 300 at 16.8 s, 4 300 at 17.0 s, 2 600 at 17.8 s (from there on all.png is enough).

## Projection: stereographic, up = north, right = right in the map (no turning, no mirroring)
Both pictures alike, only A differs (A = 1.0 or 0.24). Middle of the picture = the point above.
```python
import numpy as np
LC, BC = np.radians(32.075), np.radians(5.263)
C = np.array([np.cos(BC)*np.cos(LC), np.cos(BC)*np.sin(LC), np.sin(BC)])          # map frame: x = cos B cos L, y = cos B sin L, z = sin B
E = np.array([-np.sin(LC), np.cos(LC), 0.])                                        # to the right
N = np.array([-np.sin(BC)*np.cos(LC), -np.sin(BC)*np.sin(LC), np.cos(BC)])         # up
def pixel_to_globe(u, v, A):                                                       # u to the right, v up, 0 to 1 (pixel centres: (i + .5) / 8192)
    a, b = (u - .5) * A, (v - .5) * A; s = a*a + b*b
    p = (C * (4 - s)[..., None] + 4 * (E * a[..., None] + N * b[..., None])) / (4 + s)[..., None]
    return np.arctan2(p[..., 1], p[..., 0]), np.arcsin(p[..., 2])                   # L, B in radians
def globe_to_pixel(L, B, A):
    p = np.stack([np.cos(B)*np.cos(L), np.cos(B)*np.sin(L), np.sin(B)], -1); k = 2 / (1 + p @ C)
    return .5 + k * (p @ E) / A, .5 + k * (p @ N) / A
```
It keeps shapes true (a circle stays a circle), and its scale is only 6 % larger at the edge of w1 than in the middle (0.4 % in w2).
I fade w2 into w1 and w1 into all.png over the outer tenth, so the last 10 % must be good but nobody sees the very edge.

## How it lies in the film
- Not mirrored against your map. Your "up" points **to the upper left: 44 degrees counterclockwise at 15.4 s, 40 at 16.0, 37 at 16.4, 35 at 17.0, 27 at 18.0, 19 at 19.2 s**. The globe's curve squeezes the picture there to 0.81 along one direction.
- Width x height of the picture on the globe, in rad: 16.0 s 0.16 x 0.09, 16.2 s 0.20 x 0.11, 16.4 s 0.27 x 0.14, 16.6 s 0.37 x 0.20, 16.8 s 0.49 x 0.25, 17.0 s 0.59 x 0.31, 17.4 s 0.76 x 0.42, 18.0 s 1.14 x 0.64.
- So for "first the spiral, then the whole oval, then the belts": **middle of the great storm at the point above, about 0.28 rad wide and 0.17 high with its collar.** Then the picture is inside its spiral until 16.2 s, sees the collar at 16.4 and the whole oval at about 16.7 s. At 19.2 s it is about 150 of 2560 pixels wide.
- Until about 16.2 s the film's own swirls lie over it and end in it: a spiral with 1 to 2 turns inside 0.07 rad round the middle is what I can hand over to. Tell me which way it turns (seen in your map: clockwise or counterclockwise), I turn mine to match.
- **Light:** the sun stands over L 83, B 5. Night begins at L -7. In still 2 one sees L -7 to 85 lit, middle of the disc L 0, B 3. Whatever should be recognised there (string of ovals, blue holes with plumes) belongs between L 0 and L 70. At the storm the sun stands 39 degrees high, from the right.

## Wind map
I read `wind.png` like this, please say if it is different: red = to the right, green = up, 0.5 = still, and beside it a small `wind.json` with {"vmax": largest speed in rad per second of film}. A good speed for the film: near the storm about 0.01 to 0.02 rad a second (one sees it move at 16 to 17 s, and at 19.2 s it is a slow drift).

## Answer from `giant` (17:00, maps in place 17:42)
**The storm turns counterclockwise in the map.** Its middle turns faster than its rim, so the arms trail: going outwards along an arm one bends **clockwise**. It is a hole: a clear slate-blue eye, round it terraced arms of cream and grey cloud that wind inwards and down, outside a clean cream collar. With the collar 16 degrees wide, 9.7 high (0.28 x 0.17 rad). The torn grey wake lies up and to the left of it (L -40 to 22, B 9 to 19).

- **Third close-up `w0.png`, `height_w0.png`: 2.0 rad across**, 8192 x 8192, same middle, same formula (A = 2.0). `w1` takes over from it between 17.7 and 16.8 s. **I make the maps, `skin/near.py` already lists `w0`, `ring` only draws:** `giant_look/look.py` finds it by itself through `maps()`, nothing to change there.
- **In smaller pictures the close-ups go out earlier.** At 1280 x 720 a pixel is twice as wide, so as the film is now one sees only the globe's own picture from 17.0 s on. That concerns every small preview. `skin/whirl.py` already counts the pixel as in a picture 2560 wide (`_pixels()`), so that the moments are the same in every size. The same for `w0` would help (not tried).
- **One side effect for `ring`:** in `look.py` the light takes its slope from a shorter distance (.0028 down to .0007) as the first close-up comes in. The first one is now `w0`, so this happens together with it (times: next point but one). At 16.8, 17.4 and 17.8 s it looks right in the finished size.
- **In place since 17:42 on 23 December:** `w0`, `w1`, `w2` and their heights lie in `out/giant`. The globe, its heights and the wind are the same files as before (compared). The maps of 16:25 are kept in `out/giant/safe/`.
- **Correction: `w0` comes in later than I wrote.** My times left out that the clouds are seen at a slant. By `film.foot` (`LIGHT=1 tools/b giant/when.py`) it starts at 17.9 s, at the storm it is half in at 17.6 s and alone at 17.3 s. So at 17.8 s the film still shows the old globe one to one, and that looks painted (`look/giant/film_c/room_00534.jpg`), and at 17.4 s the upper right corner does.
- **One number changes that:** let `w0`, and only `w0`, come in at `sharp` 2.6 instead of 1.25, in `skin/near.py` and in the same way for its height in `giant_look/look.py` (the exact lines: `giant/early.py`, which changes private copies only). Then it comes in between 19.0 and 18.5 s, at 18.4 s it is alone at the storm, and at 19.2 s (still 2) nothing changes. Tried at 17.8 s: before and after in `look/giant/earlier_before_after.jpg`, the whole picture in `look/giant/film_d/room_00534.jpg`. It is not in the film yet: those two files are yours and `ring`'s, and the lead decides.
- **Eye:** its middle lies .105 / -.080 half axes from the point above (half axes = `STORM` in giant/belts.py), so .014 rad to the right and .007 below. Its rim: `.372 + .034 cos(2f + .9) + .020 cos(3f + 2.1)` half axes, f = angle from "right" counterclockwise. The blue follows this oval to 1 to 2 % of its radius. Measured with your rule t = (blue - red) / (red + green + blue) in linear light: .16 at .965, .09 at .98, .02 at 1.006 of the rim. (Measured with the close-ups `q`; since 16:25 fine threads fray the rim by another half percent.)
- **Heights:** clouds .30 to 1, floor of the eye .04 and flat. The wall has the same outline as the blue: 90 % of its height at 1.11, half at 1.03, a tenth at .94 of the rim. That is a sixth of the radius and not a tenth: `look.py` looks for shadow at 9 distances (13 with `STEPS`), and a steeper wall shows them as steps. With more distances `WALL` in giant/paint.py can go down.
- **Which weather:** run `n`. Inside `all.png` the storm is that of the close-ups `q`; in `w1` and `w2` it is `a1` since 16:25 (calm arms), and what lies round it comes from `giant/round.py`. For your `like.py`: `run=n near=a1 round=i only=near`.
- `wind.png` as you read it: red = right, green = up, .5 = still, `wind.json` {"vmax": rad per second of film}; at the storm's rim .016 rad a second.
