# Hold Still: how the film is built

One take, 48.2 seconds, 2,892 pictures at 60 a second, 2560x1440. Blender 5.2.1 (Cycles, OptiX) without a window, on a Linux machine with NVIDIA cards.

This is the code as it was used. It expects its folder at `/root/work/holdstill` and is not a one-click build: the scripts in `make/` were run one after another over two days, and some need downloads (laser scan, MakeHuman packs, the models in [SOURCES.md](SOURCES.md)).

| folder | what is in it |
|---|---|
| `film/` | everything the film loads for a picture. `film.py` is the clock: which second shows which year, how high and thick the tree is, where the camera stands. `roll.py` draws any second |
| `make/` | scripts that made the libraries: ground and forest from the laser scan, crown, trunk, animals, cloth, fire |
| `farm/` | drawing the whole film with several cards at once, finishing the pictures, looking for flashes, joining picture and sound |

## Where to look

| file | what it does |
|---|---|
| `film/film.py` | the clock and the sizes. Growth follows published measurements |
| `film/trunk_field.py` | the trunk as a function of year, direction and height: ridges, fire scar, healing edges |
| `film/topfall.py` | lightning, the break of the top and its fall |
| `film/hero_sim.py` | gas simulation of the great fire at the foot of the tree, on the graphics card with NVIDIA Warp |
| `film/green.py` | the forest: who grows, who falls, in which year |
| `film/green_lobes.py` | the crown of today, laid out after a photograph and filled with points of the laser scan |
| `film/folk*.py` | people: bodies, cloth, tack, steps |
| `film/stage.py` | turns every historic scene round the tree until it happens in front of the camera |
| `film/roll_finish.py` | exposure, haze, grain and the year in the corner |

## Tests at the end

| file | what it finds |
|---|---|
| `farm/flash.py` | single pictures that are lighter, darker or damaged |
| `farm/shimmer.py` | fine flicker between even and odd pictures, when several programs share the work |
| `farm/swap.py` | things that appear, vanish or change from one picture to the next, with all movement taken out |
| `farm/arrivals.py` | which tree of the forest arrives in which picture, and where on the screen |
| `farm/seams.py` | steps where newly drawn pictures stand next to older ones |

## Settings that are easy to miss

- Set `HS_VIEW=B` for everything that asks for the camera. Without it `film.py` answers with the moving camera of the first version.
- `farm/fn.env` says which film is drawn. Without `HS_TOP=1` it is an older version of 45 seconds, without the break of the top.
- The crown of today is built with `green_lobes.py open_today .34,.90,.86,1.7,.75`, then `green_low.py` and `green_dense.py`.
