# Source of "Bubbles All the Way Up"

Linux, Blender 5.2.1 and an NVIDIA card (the film was made with 32 GB of card memory; planet, cloud and galaxy need CUDA). Everything runs from this folder.

```bash
export PLANCK=$PWD PATH=$PWD/tools:$PATH; chmod +x tools/* cloud/g galaxy/g
python3 -m venv py && py/bin/pip install numpy scipy pillow opencv-python-headless
py/bin/pip install --target lib numba "cupy-cuda13x[ctk]"
```

`ffmpeg`, `gcc` and `awk` must be there. `blender` must be in the PATH.

## Order of building

Each script says in its first lines what it makes and what it needs. All results go to `out/` and `assets/`.

```bash
bash lead/all.sh                                          # weather of the soap film, three foams, water in the seams, web of galaxies
bash hull/all.sh; bash ship/all.sh; bash girl/all.sh; bash cabin/all.sh        # the models -> assets/
bash skin/all.sh; bash ring/all.sh; bash giant/all.sh; bash field/all.sh; bash star/all.sh; bash cloud/all.sh
bash foam/all.sh; bash nest/all.sh; bash web/all.sh; bash galaxy/all.sh; bash core/all.sh
```

## Drawing one picture yourself

The star is the easiest place to begin with. It needs only the first block above (without cupy) and its own small build:

```bash
bash star/all.sh
tools/b src/render.py -- star 38 38.01 fps=30 size=1280x720 spp=64 view=jpg          # star at 38.0 seconds -> look/star/
```

The first word is a place (`foam nest core field room ring star web/soap sky`), then from and to in film seconds. Without `view=jpg` it writes the see-through layer as EXR, which the film is joined from. `cloud`, `galaxy` and `web` have programs of their own: `tools/final/`.

A whole stretch: `tools/draw.sh <place> <from> <to> <pieces> fps=30 size=1920x1080 out=out/my/<place>`, then `bash tools/film.sh my 30`. `tools/need.py` lists which place is needed when, `tools/gaps.py out/my` what is still missing.

## Folders

| Folder | What |
|---|---|
| `src` | clock and camera (`path.py`), the shared room (`world.py`), the renderer (`render.py`) |
| `lead` | soap film, foam, water, the first five stills |
| `foam nest` | the first and last foam, and the larger bubbles behind it |
| `core field` | proton, nucleus and atom; the planet that is a reflection |
| `skin giant giant_look` | the soap skin with its flowing colours; weather, maps and light of the giant planet |
| `room cabin girl hull ship ring` | the cabin, the girl, the window, the ship, the real planet with its ring |
| `star cloud galaxy web sky` | from the sun to all galaxies |
| `sound` | score, players, effects, mix; `CREDITS.md` |
| `tools` | joining, checking. `b`, `gpu` and `room` are tiny stand-ins for the queue of the machine the film was made on |
| `sketch` | simple versions from the moving sketch |

`girl/handkit` comes from [Wide Open](https://github.com/millZach/agent-demos/tree/main/prompts/wide-open), an earlier film by the same model.

The recordings and the sound effects are not included, so `sound` shows how the mix was made but does not run by itself. `sound/CREDITS.md` names and links every recording.
