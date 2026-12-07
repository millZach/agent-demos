# Final render on `<build-host>` and the laptop together

For a normal video whose plan says "render on `<build-host>` and the laptop". The two machines render different frame ranges of the same file at the same time; `<build-host>`'s builder renders its range and encodes, the manager renders the laptop's range. A comparison renders on `<build-host>` alone, so both entries get the same conditions.

Status: `render-chunks.ps1`, `split-frames.py` and the frame match were checked on single frames on 2026-11-15 (supercar video: `<build-host>` and laptop frames agreed at 37 to 41 dB). First whole video, Desktop Breach on 2026-11-15: 1200 frames at 60 fps, `<build-host>` 1-535 and laptop 536-1200, done in 56 minutes; frames matched at 46.7 dB and the seam does not show. Two snags: `<build-host>`'s earlyoom killed two of its runs (the builder re-rendered the missing frames), and one laptop Blender run exited -1 with no Windows event, so restart and it carries on. render-chunks.ps1 used to write a relative -Out under the current folder; it now resolves it next to the .blend. The laptop ran about 1.5x its single-frame test (about 6 s a frame in the bin fight against 3.8 s measured), so time a 45-frame run before splitting.

## What the builder hands over

The brief's "final render" lines (BRIEF.md) make the builder leave, before it stops at REVIEW.md:

- `final.blend` with every texture packed, and `render_final.py`, runnable as `blender -b final.blend --python render_final.py -- --start A --end B --out frames`. The script sets every final setting itself, prints `RENDER DEVICE: ...`, stops when it finds no graphics card, writes `frames/frame_0001.png` onward and skips frames that exist.
- In REVIEW.md: seconds per frame for each part of the video, and the last frame before each camera cut.

## Steps, after Zach's "go"

1. **Same Blender.** `ssh <build-host> "blender --version | head -1"` and the laptop's portable Blender (BUILD-HOST.md) must print the same version. A different version is a different picture: install the matching portable build locally before going on.
2. **Same picture.** Copy `final.blend` and `render_final.py` home. Render one busy frame on each machine into a test folder and compare:
   `ffmpeg -i host.png -i laptop.png -lavfi psnr -f null - 2>&1 | grep PSNR`
   35 dB or more is a match. Less means a setting, a missing file or the version differs: find it before splitting. Time the laptop's frame for step 3.
3. **Split.** `python split-frames.py --sections "<first>-<last>:<host s/frame>:<laptop s/frame>,..." --cuts <last frame before each cut>` with the builder's figures and the laptop's own (or `--laptop-ratio`). Take AT A CUT when it costs under ten minutes more than BALANCED; otherwise take BALANCED and tell Zach the seam's frame.
4. **Build host's half.** Resume the builder with a notes file: "go, render frames A to B with render_final.py, then stop; the manager brings the other frames and says encode."
5. **The laptop's half.** Check that no other heavy job runs on the laptop, then start, with the PowerShell tool in the background:
   `powershell -ExecutionPolicy Bypass -File <SKILLS_DIR>\x-video\scripts\render-chunks.ps1 -Blender <portable blender.exe> -Blend "<LOCAL_PROJECTS_DIR>\<folder>\final.blend" -Script "<LOCAL_PROJECTS_DIR>\<folder>\render_final.py" -Start C -End D`
   It renders 45 frames per Blender run at low priority and waits whenever less than 4.5 GB of memory is free. Progress is in `logs\laptop-render.log`; its PID is in `logs\laptop-render.pid`. Tell Zach once that the laptop will be busy and for how long.
6. **Gather.** When the log ends with `LAPTOP RENDER FINISHED`, send the frames to `<build-host>` from the video's folder:
   `tar -C frames -cf - . | ssh <build-host> "tar -C ~/x-video/<folder>/frames -xf -"`
   then count them on `<build-host>`: `ssh <build-host> "ls ~/x-video/<folder>/frames/frame_*.png | wc -l"` must equal the video's frame count.
7. **Seam.** For a seam inside a shot, look at the frames either side of it at full size. A visible step in grain or brightness means re-rendering a dozen frames around the seam on one machine.
8. **Encode.** Resume the builder with "encode": it makes `final.mp4` and `contact-sheet.png` from all the frames. Then the manager's usual check of the final video.

A render that stops on either machine restarts with the same command; finished frames are skipped.
