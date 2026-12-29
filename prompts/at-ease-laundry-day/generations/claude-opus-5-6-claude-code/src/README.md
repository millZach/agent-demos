# Laundry Day: how the film is built

One take, 63.8 seconds, 3,828 pictures at 60 a second, 2560x1440. Blender 5.2.1 (Cycles, OptiX) without a window, on a rented Linux machine with one NVIDIA GeForce RTX 5090.

This is the code as it was used. It expects its folder at `/work/atease` and is not a one-click build: models, simulations and pictures were made one after another over three days, and some parts need downloads (MakeHuman bodies, CMU recordings, surfaces from Poly Haven). Large results of simulations are left out; the scripts that make them are here.

## Where to look

| file | what it does |
|---|---|
| `SPEC.md` | places and sizes of the world: two machines, village, laundry lines, camera |
| `whole.py` | draws any picture of the film from any start |
| `clock.py` | one clock for everything. The day stops at 14.2 seconds, night falls for 3.8 seconds, then the story goes on |
| `heron.py`, `ox.py` | the two machines, built in code, with `heron_*.py` and `ox_*.py` for steel, plants and movement |
| `heron_tear_sim.py` | own solver: forty years of moss tear as the hand rises |
| `sock.py` | the red sock, knitted stitch by stitch |
| `sock_bake.py`, `sock_solver.c`, `sock_drape.py`, `sock_insert.py` | the sock in wind, on the finger, over the rope and under the pin, with an own wool solver |
| `laundry_move.py`, `line_move.py` | every sheet and shirt, simulated on the moving rope |
| `village*.py`, `land*.py` | houses, valley, trees, and mountains carved by simulated rivers |
| `people*.py` | the woman and the child: free base bodies, sewn clothes, movement from recordings of real people |
| `night.py`, `land_sky.py` | skies, storm light, windows that light up one by one |
| `flow/` | the camera: planned in numbers together with the story, see `flow/FLOW.md` |
| `sound/` | Astra's cue list, score and mixing scripts. The recordings themselves are not here |

## Tests

| file | what it finds |
|---|---|
| `heron_move_clash.py`, `ox_clash.py`, `sock_self.py` | parts that go through each other |
| `check_jump.py` | single pictures that are unlike their neighbours |
| `boil.py` | patches that flicker, with camera movement taken out |
| `hop.py` | jumps that stay, one picture to the next, over the whole film |
| `fixcmp.py` | redrawn pictures against the old ones |
| `slit.py` | gaps in the knitting |
| `track.py` | whether the sock can be seen all the way |

## Drawing

`batch.sh` runs as many Blender programs as the memory allows, in turns, so that two films can share one card. `twin.py` and `stay.py` keep Blender from loading the whole scene again for every picture. `glint.py` gives the sun in the last glass a soft glow.
