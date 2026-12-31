# Taking the Day Down: how the film is built

One unbroken shot, 28 seconds, 1,680 pictures at 60 a second, 2560x1440. Blender 5.2.1 (Cycles, OptiX) without a window, on rented Linux machines with one NVIDIA GeForce RTX 5090.

This is the code as it was used, with paths made general. It is not a one-click build: land, stills, movement and pictures were made one after another over three days, and the prepared pictures need about 70 GB of disk and a card with 12 GB or more.

Afterwards the whole of it was run once from an empty folder, with the commands below, on one RTX 5090: steps 1 and 2 without drawing the stills took 9 minutes, step 3 took 11 minutes and about 20 GB, and of step 4 a few small pictures of every part were drawn. The land never comes out exactly the same: millions of raindrops wear it down on the card, and their order is left to chance. So the silk falls a little differently each time too.

| folder | what is in it |
|---|---|
| `main/` | land, rock, forest, village, silk, the ridge, the lake and the way up the mountain; joining, sound, tests |
| `village/` | what is different or new for the seconds over the village |
| `ending/` | the strip at the summit, the tear, the scrap that becomes the moon |
| `sound/ORDER.md` | what Astra was asked for. The recordings are not here |

`bash setup.sh ~/film` lays all of it out as three projects side by side and installs the Python libraries. Then `export FILM=~/film`.

## The idea in the code

- **Light edge and hem are one line by construction.** Land, rock and trees exist twice, by day and by night. From every spot a ray goes straight up and asks: is there silk above? The sun lamp reaches only the silk and what lies under it (`filmprep.py`, `scene.py`).
- **In moving pictures the hem's blur has to be the light's blur.** The night half of the land lies a hair nearer to the camera and lets a look pass only if it has already come through the silk.
- **One sheet, one movement.** The silk is a cloth of 1,025 x 1,025 points, kilometres wide, simulated from the ridge to the horizon in one go (`journey.py`, solver in `pull.py`). Over the village a finer cloth of 40 cm squares is let into it (`village/src/drape.py`).

## Where to look

| file | what it does |
|---|---|
| `main/src/layout.py` | the map: ridge, lake, village, summit, and the camera's way over all of it (`WHOLE`) |
| `main/src/terrain.py`, `sites.py` | mountains worn down by millions of simulated raindrops |
| `main/src/rocks.py`, `crag.py`, `spire.py`, `horn.py` | cracked rock carved into the ridge and the summit, the needle and the tooth that catch the silk |
| `main/src/village.py` | houses, church, weathercock, fences and lanterns, built from boards and stones |
| `main/src/silk.py`, `silks.py` | the silk of the five stills |
| `main/src/journey.py`, `pull.py` | the silk's whole way through the film |
| `main/src/snag.py`, `taut.py`, `creases.py` | the hem really caught on the needle: a tent over the tip, then the tip comes through |
| `main/src/tear.py` | the hole the needle leaves. It tears along the threads, in three jerks, and stays in the cloth |
| `main/src/wake.py`, `tail.py` | waves behind the wet hem, the last wet corner |
| `main/src/catch.py`, `tooth.py` | the corner that stays on the summit |
| `main/src/filmcomp.py`, `sky.py` | air, darkening sky, stars and their mirror in the lake, film tones |
| `main/src/spray.py`, `ending/src/fin_gust.py` | loose snow that streams off the crests |
| `ending/src/fin_sim.py`, `fin_sail.py`, `fin_move.py` | the strip, the tear, and the scrap that curls up into the moon |
| `main/tools/join_film.py` | lets the five parts melt into each other. At the lake and the village it slides both pictures until their hems lie on each other |
| `main/tools/mix.py`, `rips.py` | every sound at its second, with its place and its distance |
| `main/tools/models.py` | makes the two Blender files in `models/` |

## The order

Everything runs in `$FILM/projects/taking-the-day-down` unless it says otherwise; `P=.venv/bin/python`.

**1. Land, rock, forest, village, moon**

    RAIN=.12,3.0,.08 $P src/terrain.py far mid near hero
    $P src/sites.py lake peak village
    $P src/village.py; $P src/paths.py; $P src/cover.py           # houses and church, where people have walked in the snow, the forest
    $P src/rocks.py cell=.5; $P src/rocks.py cell=.5 lev=peak
    $P src/thorns.py; $P src/moon.py                              # the needle as a plain shape, the moon
    $P src/spire.py cell=.22 seed=3 spurs=9 sseed=1 crag=1.3 name=_fin

**2. The five stills** (`SHOT` picks the place)

    SHOT=ridge   tools/make.sh "silk prep check" 1;             SHOT=ridge   tools/final.sh ridge 256
    SHOT=lake    tools/make.sh "silk water prep check" 1;       SHOT=lake    tools/final.sh lake 256
    SHOT=village tools/make.sh "village cover silk prep check" 1; SHOT=village tools/final.sh village 256
    SHOT=band    tools/make.sh "silk crag prep check" 1;        SHOT=band    tools/final.sh band 256
    SHOT=moon    tools/make.sh "crag prep" 1;                   SHOT=moon    tools/final.sh moon 256

`check` ends with "all clear" when the silk goes through nothing. The tooth on the summit is made by the `prep` of the band, because it stands in the tear of that cloth. After this step: `tools/link.sh`.

**3. The movement**

    tools/g4.sh move                                              # from the first second on; tries how the cloth settles until the needle has the hem
    tools/link.sh
    (cd ../tdd-village; export TDD=$PWD SHOT=village FLY=whole SPARE=.18,.07,.04          # a slower pull over the village; TDD says which project's data/ is meant
     $P src/journey.py tag=g4v each=2 resume=g4:12.60 end=22 save=15.6,18.0 \
      way=7.4:130,7.6:220,8.0:300,8.9:318,12.6:318,13.4:290,14.0:200,14.4:70,15.5:45,15.8:130,16.3:440,17:700,18:1000,19.5:1100 \
      drop=7.6:0,8.8:90,9.5:220,10.9:220,12.0:60,13.4:60,14.2:90,15.6:90,16.4:20,17.2:0)
    tools/g4w.sh; export FLY=whole
    SHOT=ridge $P src/snag.py g4 g6                               # the snag
    SHOT=lake  $P src/spread.py g4w g4s since=9.9 until=13.7 step=1
    (cd ../tdd-finale; export TDD=$PWD; unset FLY                 # the strip at the summit has its own cloth
     $P src/fin_sim.py; $P src/fin_ribbon.py ../taking-the-day-down/data/ribbon.npz)
    SHOT=race  $P src/remap.py g4w race3 keys=16.2:16.2,17.0:17.0,17.6:17.75,18.0:18.36,18.4:18.67,18.8:18.90,19.1:19.09,19.35:19.36,19.6:19.88,19.9:20.85,20.2:21.95 since=16.3 until=20.2
    SHOT=race  $P src/remap.py g4w race4 keys=16.2:16.2,17.0:17.0,17.6:17.75,18.0:18.36,18.4:18.67,18.8:18.90,19.1:19.09,19.35:19.30,19.65:19.56,19.9:19.84,20.15:20.55,20.35:21.30,20.6:22.1 since=19.1 until=20.7
    SHOT=race  $P src/catch.py race3,race4 race6 since=16.3 until=20.7; $P tools/slow.py race6 race7

The rest of the ending, also in `$FILM/projects/tdd-finale` with `TDD=$PWD`: `fin_sail.py out=sail`, `fin_tiles.py`, `fin_crag.py near=165 mid=320`, `fin_land.py`.

Quick films without Blender show every movement in seconds: `src/roll.py g6`, `village/src/v_roll.py`, `ending/src/fin_roll.py`.

**4. The film**

    for p in ridge race lake village ending; do tools/final60.sh prep $p; tools/final60.sh draw $p; done; tools/final60.sh snow race
    tools/final_join.sh parts; tools/final_join.sh join; tools/final_join.sh test; tools/final_join.sh film A

`WIN="6.9 7.3" tools/final60.sh prep ridge` (and `draw`) makes only that stretch of the film, to try something. `W=1280 SPP=32` makes it small.

## Tests

| file | what it finds |
|---|---|
| `src/filmcheck.py`, `village/src/vcheck.py`, `ending/src/fin_check.py` | silk that goes through land, rock, treetops or roofs |
| `tools/knots.py`, `ironcheck.py` | crumples the silk carries along for the whole film |
| `tools/guard.py` | while the film is drawn: black or wrong pictures, which are then drawn again |
| `tools/stutter.py`, `smooth.py` | pictures that stand still, jump or flash |
| `tools/file_check.py` | the finished file: number of pictures, loudness, black, frozen, flashing or wrong pictures |

## Things we learned

- Blender's depth comes from one single look into each pixel and jumps about at every edge and in sheer cloth. The haze uses a mean distance written out by the shader instead.
- With lamps that reach only some objects, switch the light tree off, or lamps go missing by chance.
- Finer cloth is not better cloth: 2,049 points buckled into zigzags. The points are doubled after the simulation, on a smooth curve.
- A hole in the silk has to be a real hole. Whatever is seen through the silk is day, so a transparent spot would show daylight.
- A sheet this big falls differently on every machine. `g4.sh` tries several settling times until the hem passes the needle at the right height, and otherwise takes the lowest pass; `snag.py` then draws the hem over the tip.
