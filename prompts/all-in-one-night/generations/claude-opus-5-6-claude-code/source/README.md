# Source of All in One Night

One command builds everything on an empty Linux machine with NVIDIA cards and at least 200 GB of memory, then draws the film:

```bash
mkdir -p /root/work && cp -r source /root/work/christmas
cd /root/work/christmas && ONLY=build bash build_tools/start_here.sh
```

`ONLY=build` stops before the 3,600 final pictures. The scripts use the fixed folder `/root/work/christmas` and Blender 5.2.1. On eight RTX 5090 cards the parts were built in about half an hour, and the final took about 90 minutes.

| Folder | What it makes |
|---|---|
| `common/` | the film's clock, camera path, globe positions, and helpers for materials and shapes |
| `tree/`, `valley/` | the fir with its strings of bulbs, the mountains, the forest and the falling snow |
| `w_ice/` to `w_moon/` | the ten worlds, one folder each; `w_workshop_parts/` holds the elves and toys |
| `star/` | the glass star and the living room inside, with cloth runs for blanket and clothes |
| `ridge/` | Santa's back, sleigh and reindeer, with cloth and simulated breath |
| `film/` | `film.py` puts everything together and draws; `run.py` spreads the pictures over the cards and throws bad ones away; `night.sh` joins the film |
| `sound/` | `mix.py` lays the sounds under the film |

Not included: the sound files, the approved preview film that `run.py` and `compare.py` check against, and the outside models listed in `CREDITS.md`. Without the preview, the comparison and the final run stop with an error.
