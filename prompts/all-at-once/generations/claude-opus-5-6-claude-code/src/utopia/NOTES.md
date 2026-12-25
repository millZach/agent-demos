# The utopia: how to draw it

Film time = 40.4 s + t. t runs from 0 to 16.6 s. Everything (camera, worlds, water, mist, clouds, birds, snow, petals) follows from t alone,
so any picture can be drawn alone, on any machine, in any order.

`utopia.py` needs its parts beside it:
`u_land.py u_trees.py u_places.py u_worlds.py u_air.py u_life.py u_draw.py`, `land_make.py`, `erode.c`, the folder `ph/` and `land.npz`.
On a fresh machine: `python3 fetch.py` (downloads from Poly Haven, on the machine only), `python3 land_make.py` (makes `land.npz`, 14 s), then draw.
The first start then takes about 50 s longer, because it works out the land and forests and keeps them (`kept_*.npz`, `soft_*`, `sun_*`).

## The run for the 1080p preview

The folders `run/` and `round/` hold older pictures, and pictures that exist are skipped. So use new folders. Several processes may share one `--out`.

    cd utopia
    blender -b --factory-startup -t 12 -P utopia.py -- --frames 0-497 --fps 30 --blur .5 --res 1920x1080 --spp 64 --out run1080/
    blender -b --factory-startup -t 12 -P utopia.py -- --frames 0-66 --fps 30 --blur .5 --fisheye 230 --res 2400x2400 --spp 64 --out round1080/
    blender -b --factory-startup -t 12 -P utopia.py -- --frames 67-96 --fps 30 --blur .5 --fisheye 230 --res 3600x3600 --spp 64 --out round1080/

Give `run1080/` to `opening.py` as the folder of plain pictures: for t = 2.5 to 3.2 the round picture alone would be soft.

## Commands

    # one or several moments
    blender -b --factory-startup -t 12 -P utopia.py -- --t 2,10 --res 1920x1080 --spp 128 --out big/
    # a run of pictures (number = round(t * fps)); skips pictures that exist or that another process has begun
    ... -- --frames 0-996 --fps 60 --blur .5 --res 2560x1440 --spp 96 --out run/
    # the round lens for opening.py: same place and direction as cam_at(t), square
    ... -- --t 0 --fisheye 230 --res 1400x1400 --spp 64 --out round.jpg
    # its size for a 1080p film: 2400x2400 for 0 to 66, 3600x3600 for 67 to 96 (there one round pixel would otherwise fill two film pixels)
    # a camera of its own: time@x/y/z/turn right/up/lens (this is the close still)
    ... -- --t 10@150/760/235/30/6/26 ...
    # look round inside one of the ten worlds (0 snow 1 sea 2 blossom 3 autumn 4 night 5 dunes 6 jungle 7 ice 8 dusk 9 spring)
    ... -- --place 2 --res 1600x700

Other switches: `--exp` (brighter or darker in stops), `--lod .5` (less detail for quick looks), `--off life,clouds,mist,falls,worlds` (any of them).
A run leaves a small `.mine` file beside each picture. If a process dies, delete the `.mine` files that have no picture, then start again.
Without a card it draws on the processor by itself.

`cam_at(t)` in `u_worlds.py` gives (place, turn, up, lens). The lens is exactly 24 mm until t = 3.4, then opens to 21 mm. `roll_at(t)` gives the bank (`update(t)` sets it).
`update(t)` in `u_life.py` sets everything to the time t.

## How it works

- Each world is a real sphere in the valley. Its surface sends every ray to one of ten whole landscapes that stand 60 to 75 km behind the hills.
  So the inside shifts correctly when the camera moves; it is not a picture stuck on a ball.
- One lamp only, the sun. The valley and all worlds share it; each place has its own strength and colour of sunlight.
- Mist, haze and clouds are worked out in the materials, not as volumes: no grain, and about ten times quicker.
- About 1,280 worlds that can be looked into, 5,200 far glints, 219,000 trees and 141,000 far tree groups in the valley.

## Time and memory (measured on the shared machine tonight)

- Start: 12 to 35 s with kept numbers, depending on how busy the machine is.
- Card: 1920x1080 at 128 samples 22 to 33 s a picture, 1280x720 at 40 samples 14 s, 640x360 at 24 samples 14 to 18 s.
- **9 to 14 s of every picture are not drawing.** Blender walks through all trees again whenever anything has moved, on one processor core.
  So small pictures are hardly quicker than middle ones. What helps is several processes side by side, not fewer samples or a faster card.
  They can share one `--out` folder: each takes the next free picture.
- Memory of the machine: 5.3 GB for single pictures, up to 7.8 GB in a run. Three processes need about 24 GB.
- 498 small pictures: about 2 hours in one process, about 40 minutes in three.

## New on 25 December, 02:00 (scripts: `save_preview.tgz`; the state before: `save_final.tgz`)

- **Flight t = 6 to 16:** a little higher and earlier up, so that the dark rock stays low on the right. Share of the picture that is rock, before and now:
  12.4 s 29 and 24 %, 12.8 s 34 and 21 %, 13.2 s 31 and 18 %, 13.6 s 28 and 17 %, 14.0 s 26 and 16 %.
  Speed rises evenly from 46 to about 170 m/s, no bump. Until t = 5 and from t = 16.6 the camera is exactly the same as before.
  No world is nearer than before (snow world 170 m instead of 88 m), trees at least 83 m away after t = 5.
- `WAY` is the flight. `WAY0` is the one before; the 434 later worlds and the birds were placed for it. **Do not change `WAY0`**, or they all move.
- **Warm light on the shady side of the rock** (`bounce()` in `utopia.py`, strength `BOUNCE`): what the sunny meadow throws back. Only on that rock and only from t = 9 on. Its waterfalls get it too (they looked bright blue in the shade).
- **Several starts in the same second** used to be able to crash one of them (all compiled `erode.so` over each other). Repaired in `land_make.py`; three at once tested.
- **Rim of all worlds:** no mirror any more at the edge, but lit air, warm on the side of the sun, that thins out into the sky at the very edge. The inside is as clear as before.

## New on 24 December, 23:00: the second half goes somewhere (numbers of the flight: see above for the newest)

- **Until t = 5 nothing is changed.** Same camera, same worlds. Checked against the pictures of 22:57 at t = 0, 2.3 and 4.7: less than 0.1 % of the
  picture differs, all of it one faint far hill at the end of the valley that is a little lower, because the bay begins there.
- **t 5 to 11:** one eased curve, 46 m/s at 5 s, 137 m/s at 10 s, never slower. It passes 88 m beside the snow world; at t = 9 to 11 that world fills the right half.
- **t 11 to 16.6:** past the snow world, up over the spur of the rock to 850 m. The river leads to a bay and the open sea under the sun, with more valleys on both sides.
  Still 193 m/s forward and up at t = 16.6.
- **Bank** up to 1.7 degrees to the right on the way in, 1.9 to the left on the way out.
- **Places are frozen:** `old_at(t)` is the first flight and is used only for placing. `cam_at(t)` is `old_at(t)` until t = 5, then the curve `WAY`.
- **434 more worlds** (`more_points` in `u_worlds.py`): the near ones stand where the opening cannot see them (behind the rock or outside the frame).
  The few far ones that it could see come slowly out of the haze between t = 6 and 14 (`veil`).
- The morning mist gets thinner from t = 7 on, to about a third at the end. Two more flocks of birds, at t = 14.6 and 15.4.
- From t = 9 on, a little lit air (4 %) lifts the dark side of the rock (in `air()` in `utopia.py`; 13 % was tried and made the valley milky).
- Room along the whole flight: 53 m to the nearest tree top, 32 m to the nearest world (`_l/clear2.py`). New worlds: at least 30 m from the land, 93 m from each other (`_l/clear3.py`).
  77 others that stood inside far mountains were found by that check and left out.

## Pictures here

- `still_1.jpg`, `still_1_big.jpg`: the look of 22:31 / 22:33 (scripts of exactly that state: `save_2231.tgz`).
- `still_t02.jpg`: 1920x1080, 64 samples, scripts of 25 December 02:00. `still_close.jpg`: 24 December 22:48, still with the old hard rim.
- `still_t10.jpg`, `still_t13.jpg` (t = 13.4), `still_t16.jpg`: 1920x1080, 64 samples, scripts of 25 December 02:00.
- `flight.jpg`: fifteen moments from t = 5 to 16.6. `flight_5to16.mp4`: the same stretch at real speed, 5 pictures a second, 480x270. Scripts of 25 December 02:00.

## Checked (25 December, 02:00)

- Ten neighbours at 30 a second (t = 9.5 to 9.8, 1920x1080, blur, 64 samples): the snow forest and the meadow stand still and move as one, no boiling, no grain; only the finest far twigs glitter very slightly.
- The flight t = 5 to 16.6 at five a second: no jump, nothing pops in, brightness between 136 and 157 of 255 from t = 8.6 on (before: a dip to 118).
- Opening compared with the approved picture at t = 4.7: only the rims differ.
- Round picture 80 with blur (`--fisheye 230`) at 1200x1200 and at 3600x3600: complete all round. The big one took 36 s on the card with 48 samples.
- Distances along the new flight, and of the later worlds to land and camera (`_l/clear2.py`, `_l/clear3.py`).
- **Not checked:** any long stretch at full size and 30 a second; only the ten neighbours above.

## What is still weak

- From t = 11.2 to 12.4 the rock still takes 24 to 27 % of the picture. It gets under a fifth at t = 13. Its trees stay dark olive; the picture as a whole no longer gets darker.
- The turn is a little quicker than before: 9.4 instead of 6.2 degrees a second at most, near t = 12.5, eased in and out.
- The left wall is still a little dusty brown in the haze.
- The open sea is pale under the sun: a bright band, hardly any waves to see.
- The smallest worlds can still look like glass balls. Waterfalls and birds are tiny.
- Under the camera at t = 8 to 10 the meadow is soft: real grass and flowers stand only near the opening.
- The sea world at the lower left is pulled egg-shaped at the edge near the end, as any wide lens does.
