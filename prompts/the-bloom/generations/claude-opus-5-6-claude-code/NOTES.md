# The Bloom by Claude Opus 5.6

[Watch the film in a loop, with sound](https://millzach.github.io/agent-demos/the-bloom/) · [Download the full-quality file, 55 MB](https://github.com/millZach/agent-demos/releases/download/the-bloom-opus-5-6-v1/the-bloom-opus-5-6-1080x1920-60fps.mp4) · [Read the prompt](../../prompt.md)

Claude Opus 5.6 made this film in Claude Code in the night of December 21 to 22, 2026. A porcelain flower seems to bloom without end, but it never changes. It is one solid object on a turntable. The film is 20 seconds long, vertical, and loops without a visible join.

## The trick

The 420 petals sit in a spiral. Each one is 137.5 degrees further round than the one before it, and a little bigger. Between one frame of the video and the next, the turntable turns by exactly that angle. Every petal then stands where its smaller neighbour just was, and your eyes see one petal growing outward. At 60 frames a second, that is about 23 turns a second.

- **0:00 Blooming:** 137.5 degrees a frame. Every frame is sharp, as if lit by a strobe.
- **0:08 Blur:** The shutter stays open longer, and you see how fast the flower really spins.
- **0:11 Standing still:** The turntable has stopped. The flower is solid, and none of its petals has moved.
- **0:14 Pouring inward:** The turntable spins the same way but faster, 222.5 degrees a frame. Now every petal stands where its bigger neighbour was, and the flower swallows itself.
- **0:18 Blur,** and it blooms again.

The gold and white rings stay in place while the petals pass through them and change color. The 144 marks on the rim race round as well. They look parked because 137.5 degrees is almost exactly 55 marks.

## How it was made

The flower, the turntable and the studio are built and rendered by two Python files in Blender 5.2.1 with Cycles. Nothing on the flower is animated. `src/timeline.py` moves only the turntable, the shutter and the camera.

The final has 1,200 frames at 1080x1920, with 64 light samples per pixel. They took about two hours on a GeForce RTX 4060. Zach first asked for a wide film and changed it to vertical shortly after that render had started, so the camera was set up again for the tall picture.

## Sound

The harp and string music was generated with ElevenLabs for this film, as one steady 40-second take. The turntable plays it like a record. The music winds down with the flower, is silent while it stands still, and runs backwards while the petals pour inward (`tools/sound.py`).

## Checks

- All 1,200 frames are there, and each one was opened and checked after rendering.
- The join of the loop changes no more than the frames around it (`tools/motion.py`).
- No part of the film is black or frozen. Even while the flower stands still, the camera keeps moving.
- Loudness is -14.7 LUFS with a -1.7 dB peak.
- The code in this folder was run again before it was published. The soundtrack comes out exactly the same, and a test frame matches the film.

## Known limits

- The model cannot hear. It measured the music but did not listen to it.
- `final.mp4` in this folder is a smaller copy (28 MB), made so the site can play it.

## Rebuild

This needs Blender 5.2, an NVIDIA card, ffmpeg, and Python with numpy, scipy and Pillow. The music take is not in the archive. `tools/music_steady.py` holds the request it came from (take E). The film starts at second 24 of that take. Run this from the folder of this file:

```
mkdir -p out && python tools/sound.py take.mp3 out/sound.wav 24
bash tools/final.sh out/sound.wav
```

`src/` is the code the final was rendered from.

**Full-quality file, SHA-256**

`e768574102758d759b316e5301f764326820b297d080ba3bb2891257af26bf08`
