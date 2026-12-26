# How to draw the films

Needs Python 3.11, a graphics card with OpenGL 3.3, ffmpeg with libx264, and the font Garamond (`GARA.TTF`, `GARAIT.TTF`, comes with Microsoft Office; set `FONTS` to its folder if it is not in `C:/Windows/Fonts`). Tested on Windows only. Run everything from this folder.

    pip install -r requirements.txt
    python originals.py                       # downloads and trims the three public-domain scans into looks/
    python flow.py                            # works out how the paint runs in each picture, into flow/

The twelve repaints are not in this archive. Make your own with the prompts in `PROMPTS.md` and save them in `looks/` under the names listed in `films.py`. A missing repaint is replaced by the original, so everything runs without them.

One picture, a sheet of pictures, a film without sound:

    python engine.py starry still 17.3 still.png --width 1920
    python engine.py mona sheet sheet.jpg
    python engine.py wave video wave.mp4 --width 1920 --fps 60

`bash final.sh` draws all three films and adds the music (`sound/starry-A.wav`, `sound/mona-B.wav`, `sound/wave-B.wav`, also not in this archive). About 9 minutes on a laptop RTX 5070.

## What is where

- `films.py`: which artists, how long, and which mark each one takes over with.
- `engine.py`: the marks that lift out of the old picture and land as the new one, streaming paint, motion blur, captions.
- `flow.py`: the direction of the paint, read from the original's own strokes.
- `jumps.py`: finds sudden steps from one picture to the next in a finished film.
- `pair.py`, `strip.py`, `crop.py`: compare a repaint with its original, or look closely at one change.
