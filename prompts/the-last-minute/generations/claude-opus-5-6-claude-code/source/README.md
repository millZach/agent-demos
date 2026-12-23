# The Last Minute: the code

60 seconds, 2560x1440, 60 frames per second, one shot. Every model, texture and movement is made by the scripts in this folder.

## Folders

| Folder | What is in it |
|---|---|
| `src/` | The camera (`cam.py`), the timing that all parts share (`timeline.py`), light and render settings (`stage.py`), the program that draws frames (`film.py`) and the film look (`post.py`) |
| `parts/` | The models: city, rooftop, machine, year drums, the Well and the wall of years, hatch shaft and first stone |
| `drum/` | One line about each year (`years.md`, written from `table.py`), the painted wear maps, and a square still of every year |
| `roof/` | The frozen champagne spray and the foam on the bottle |
| `well/` | Measures the light of whole rows of years, for the dive that is too fast to draw row by row |
| `sound/` | Music, effects and the final mix |
| `lead/` | Draws the whole film, joins it into a video and checks it |
| `city/` | Finds faults that last for a single picture |

## What you need

- Linux with Blender 5.2.1 as `blender`, Python 3 with `venv`, `ffmpeg`, `git` and `curl`
- An NVIDIA card with OptiX. Each running Blender takes about 5 GB of its memory.

## Set up

The scripts expect to live in `/root/work/lastminute`. For any other place, run this once inside this folder:

```bash
grep -rl /root/work/lastminute . | xargs sed -i "s#/root/work/lastminute#$PWD#g"
```

Then:

```bash
bash prepare.sh
```

It makes a Python environment, paints the wear maps and shapes the spray and the foam, in about two minutes. The big models are built and kept when a frame first needs them.

`assets/well/smear.npz` holds the light of the deep rows as the film used it. If you change the wall of years, delete that file and run `prepare.sh` again: it then measures the light anew, which takes about a quarter of an hour.

## Pictures

One frame, here 2026 in front of the wall of years:

```bash
tools/b src/film.py -- --at 21.3 --res 2560x1440 --spp 256 --noise .012 --out out/test --redo
```

The whole film, with seven Blenders at once:

```bash
python3 lead/final.py final 2560x1440 64 .02 7 both
```

It draws every second frame first and then the ones between. After a stop, start the same command again and it goes on where it was. The film takes about 22 to 25 hours of one RTX 5090 in all. `py/bin/python lead/progress.py --once` says how far it is.

When the last frame is there, make the sound (below) and then the two videos:

```bash
bash lead/final_end.sh
```

`lead/after_last.sh` does that by itself: it waits for the last frame, draws broken frames again, makes the videos and then the 87 square stills of the years. `bash drum/all_stills.sh 4` makes only the stills.

`OPENING=1` in front of a command gives the first version of the opening, in which the film started in the middle of the pop.

## Sound

The recordings are not in this folder. [SOURCES.md](SOURCES.md) lists them.

```bash
git clone --depth 1 https://github.com/sgossner/VSCO-2-CE sound/vsco/VSCO-2-CE-master
bash sound/get_extra.sh
bash sound/build_A.sh both
```

The first build also measures the pitch and the attack of every recorded note, so that chords are in tune and notes land on the beat. The result is `sound/out/mix_A.wav`.

The layers from ElevenLabs are not included either. Without them the orchestra plays alone, with the same tune and the same effects. `sound/ai_music.py` shows what the layers were asked for.

## Checks

- `lead/smooth.py`: is the camera smooth?
- `lead/touch.py`: does it pass through anything?
- `lead/jumps.py`, `lead/joins.py`, `lead/seams.py`: does anything jump from one frame to the next, or where two pieces of the film meet?
- `lead/readable.py`: can every year from 1940 to 2026 be read on a paused picture?
- `lead/seed.py`, `lead/boil.py`: does anything shimmer?
- `city/oneframe.py`: is something wrong for exactly one picture?
- `lead/whole.py`: is every rendered picture there and complete?
- `lead/check_file.py`, `lead/against_preview.py`: is the finished file right, and is it the same film as the approved preview?

The first line of each script says how to start it.
