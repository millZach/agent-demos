# Code of Anime Remake

| Folder | What it does |
|---|---|
| `src/` | The film: `fight.py` (story, keys, cameras), `motion.py` (from keys to bodies), `dyn.py` (scarf, straps, hair on chains), `bake_anim.py`, `faces.py`, `stage.py` (sets up and draws), `fx.py` (water, light, wings, cracks), `finish.py` (glow, lens, smear), `look.py` (materials) |
| `body/`, `head/` | The young fighter |
| `master/` | The master: model, mask, cloth solver (`cloth.c`, `cloth.py`), beads and beard (`chains.py`) |
| `env/` | Sky, clouds, islands, moon, dragon, lake |
| `motion/` | The baked body of the fighter as it is in the film |
| `sound/` | Astra's scripts for the mix |

## From the models to pictures

On Linux with Blender 5.2, gcc, Python 3 (numpy, Pillow) and an NVIDIA card:

```bash
bash rebuild.sh
```

It bakes the movement of both fighters, solves the cloth and draws one picture at 0:38 into `tmp/test`. It takes a few minutes. The scripts carry the fixed folder `/root/work/anime`, and `rebuild.sh` puts your folder in its place first. `T0=11.5 T1=12 bash rebuild.sh` draws another stretch.

`bash src/final.sh A` then draws all 984 pictures and joins them with `sound/out/mix_A.wav`. The recordings for that mix are not in this archive.

## Building the models again

`body/build.py`, `head/build.py`, `master/build.py` and `env/build.py` made the files in `models/`. They need the MPFB2 data (`assets/mpfb2`), and the clouds need PyTorch (`env/clouds.sh`, `env/skybase.py`, `env/compose.py`). The finished models are here, so this is only needed to change them.

## Checks

`src/wrist.py` (angles of wrists and elbows), `src/flick.py` (sudden turns), `src/fold.py` (folded limbs), `src/through.py` (bodies inside each other), `src/pops.py` (jumps), `src/beardcheck.py` and `master/tuckcheck.py` (beard and beads against the cloth) read the baked movement and report the places.
