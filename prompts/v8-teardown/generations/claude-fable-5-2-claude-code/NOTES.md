# Claude Fable 5.2 (high) — Build Notes

- **Prompt:** [`v8-teardown`](../../prompt.md)
- **Model:** `claude-fable-5-2`
- **Harness:** `claude-code`
- **Reasoning Effort:** `high`
- **Date:** `2026-11-13`

## Original Build / Review Notes

# Working notes (builder's own)

## Pipeline
- `scripts/bl.sh <log> <blender args>`: CPU-only Blender wrapper (card hidden, nice 19, memory and soap checks, logs to `logs/checks.log`).
- Build model: `scripts/bl.sh logs/b.log --python scripts/build.py -- --parts all --out blend/model.blend` (about 26 s, 439 objects).
- Compose scene (root, stand, room, lights, camera, animation, sound cues): `scripts/bl.sh logs/c.log blend/model.blend --python scripts/compose.py -- --out blend/scene.blend` (1 s).
- Pass-through check: `scripts/overlap.py -- --start 91 --end 601 --step 1 --tag X` then `python3 scripts/ovsum.py X`; locate a pair with `scripts/where.py -- --pairs "a|b@frame"`.
- Frames: `scripts/frames.py -- --times 0,21,28.5 --out renders/x_ --scale 50 --samples 24 [--device GPU]`; chunked and resumable: `scripts/render_frames.sh`.
- Light preview copy: `scripts/lite.py` -> `blend/scene_lite.blend` (use `BLEND=blend/scene_lite.blend` with render_frames.sh).
- Sound: `python3 scripts/mksound.py` (reads `sound/events.json` written by compose, and `sound/run.json` engine timing).
- Watermark: `scripts/wm_mask.py` (in Blender, no render) then `python3 scripts/wm_plan.py` -> `logs/wm_filter.txt`, used by `scripts/encode.sh`.

## Files
- `spec.py` dimensions; `fasten.py` bolt patterns; `parts_*.py` geometry; `stage.py` stand/room/lights/shimmer/render settings; `anim.py` schedule, engine run model, camera keys.

## Timeline (tau = t - 3 during the teardown)
air cleaner 0-1.8, wires and cap 1-2.8, carb 1.7-4.3, distributor 3-3.9, fan/spacer/pulley 2.8-5.1, belt 4.6-5.5,
plugs 4.2, headers 4.45-5.8, intake 5.2-7, alternator 5.15-7.5, pump 6.3-7.9, lower front (pulley, balancer, cover, chain) 6.9-10.8,
valve covers 6.9-8.5, rockers 8-9.3, heads 9-11.7, pushrods/lifters 11-12.1, filter/pan/oil pump 11-13, cam 12.3-13.25,
pistons A 12.9-14.4, crank quarter turn 14.45-14.95, pistons B 14.9-16.2, main caps and crank 15.75-17.

## State (13 Nov, 23:45): stopped at REVIEW.md, waiting for "go" or notes
Done: card renders (`scripts/blg.sh`, OptiX), target picture, rounds r1-r3, low-quality pass (`frames/lq`, `preview.mp4`), watermark path
(0 of 900 frames touching), sweeps clean (tags `j` teardown, `run2` running), mix current.

## On "go"
1. `free -m` (need 4500 MB), then `BLEND=blend/scene.blend scripts/render_frames.sh frames/final/f_ 100 128 GPU 1 900 1 45 1 170` repeated
   until 900 frames exist (resumable; about 10 s a frame; one Blender at a time; no wait over 4 minutes).
2. `python3 scripts/encode.py --frames 'frames/final/f_%04d.png' --first 1 --last 900 --out final.mp4` (watermark from `logs/wm_path.json`, sound `sound/mix.wav`); `python3 scripts/sheet.py contact-sheet.png 4 <12 frames>`.
3. Check final.mp4 (ffprobe, loudness, first frame, a few frames by eye), then "done" as the last line of PROGRESS.md.

## On notes
- Model or path change: rebuild, compose, sweeps (`overlap.py` tags as above, then `ovsum.py`), `mksound.py`.
- Camera change: compose, `wm_mask.py`, `wm_plan.py`, check "touching 0", re-render the affected test frames.
- Stop at REVIEW.md again.

## Round 4 (14 Nov): pan-and-focus teardown camera (Zach's note)
- Camera: `anim.py` SHOTS (8 holds, slow push-in each, f/3.2) between T_IN=2.4 and T_OUT=20.9; eased Hermite pans between holds; outside that window the round-3 CAM_KEYS curve is used unchanged (frames/final f_0001-0060 still valid).
- Test stills without composing: `scripts/blg.sh logs/camtest.log blend/scene.blend --python scripts/camtest.py -- --times 3.2,4.5 --out renders/r4/x_` (`--poses` for fixed trial poses). Camera clearance: `scripts/camclear.py` (min 0.23 m).
- Watermark: `wm_mask.py` now marks parts with blur circle >= 10 px or screen speed >= 24 px/frame as soft inside the window; `scripts/wm_stations.py` (replaces wm_plan.py for round 4) holds one spot per hold and cross-fades between spots mid-pan; outside the window it uses the round-3 glide from backup_r3/wm_path.json. `encode.py` draws the per-frame `copies` list.
- Preview for Zach: <PRIVATE_PREVIEW_URL> serving checkpoints/4-pan-focus/ (`~/.claude/skills/checkpoint/scripts/preview.sh up v8-teardown $PWD/checkpoints/4-pan-focus`; down when he is done).
- Round-3 files kept in backup_r3/ (anim.py, wm scripts, encode.py, scene blends, masks, path, lq frames 70-630), preview_r3.mp4.
- On "go": final render as before (`scripts/final_drive.sh`, resumes from frames/final), then `python3 scripts/encode.py --frames frames/final/f_%04d.png --first 1 --last 900 --out final.mp4` (wm_path.json is already the round-4 plan).
- Round 4b (14 Nov, after Zach's notes): pistons hold ends 18.8 s, then one slow pull-back (shot 8 is a moving waypoint at 19.5-19.8 s, seen from the left at 28 deg up, through the gap over the left header and under the hovering head) so the crank dropping out is in the same shot, on into the exploded view. Sound: `python3 scripts/mksound4.py` (replaces mksound.py; reads sound/events_vis.json from `scripts/sndvis.py`, which must be rerun after any camera change). 32 teardown cues (round 3: 273): one power-tool burst per on-screen bolt group, attack 15 ms after the bolts start turning; engine block unchanged and levelled to round 3 (25-30 s at -14.90 LUFS); whole mix -17.8 LUFS.
- Round 4c sound (14 Nov, Zach: "sounds horrible", cue points at the wrong moments, gaps and jumps; asked for ElevenLabs). Brief rule changed by Zach: teardown sounds may be ElevenLabs-generated; engine start stays the real Barracuda take. Pipeline: `scripts/sndcues.py` (Blender, lite scene) measures every part's on-screen motion per frame -> sound/cues_seen.json; `scripts/elgen.py` generates sound/el/<kind>_<n>.mp3 (key only via ssh stdin into ELEVENLABS_API_KEY for the run, never stored; key file on the laptop <USER_HOME>\.msi\elevenlabs_api_key.txt); `scripts/mksound5.py` shapes each sound by its part's on-screen speed, bolt runs from the spins, room-tone bed, engine levelled to round 3. `--src real` = test with the Pixabay clips.
- Zach (14 Nov): cut the first 0.73 s. Encode with --first 23 (encode.py now starts the sound at (first-1)/30 to stay in sync); the video is 878 frames, 29.27 s; the final render only needs frames 23-900. Sound audition page: <PRIVATE_PREVIEW_URL> (checkpoints/5-sound-audition, preview.sh up v8-sound).

## LOCKED for the final (14 Nov, Zach: "A: tension build", "settled")
- Picture: round 4 camera (anim.py SHOTS incl. the pistons-to-crank pull-back), blend/scene.blend as composed 12:00; watermark logs/wm_path.json (wm_stations.py).
- Sound: sound/mix.wav = sound/mix_tension.wav, built by `python3 scripts/mksound7.py --music sound/music/tension2_1.mp3 --music-start 0.733 --music-lufs -30 --out sound/mix_tension.wav`.
- Video starts at frame 23 (first 0.73 s cut): 878 frames, 29.27 s.
- Final render: ONLY after the manager sends GO GPU (the gun video has the card first). Then `setsid nohup scripts/final_drive.sh` (renders the missing frames of frames/final, f_0001-0060 already there and still valid), then
  `python3 scripts/encode.py --frames "frames/final/f_%04d.png" --first 23 --last 900 --out final.mp4` and a 12-frame contact sheet from frames 23-900.

## Final render on the LAPTOP (14 Nov, Zach: "start V8 render on laptop"; <build-host>'s GPU stays with the gun video)
- Home copied from <build-host> with FORGE.md's tar line (no frames) to <LOCAL_PROJECTS_DIR>/v8-teardown; blend/scene.blend and sound/mix.wav byte-identical to <build-host> (md5 b7b15de6..., 6bbd36ff...).
- Driver: `python scripts\render_win.py --first 23 --last 900` (detached, below-normal priority, 45-frame chunks, resumes from disk; guard: start >= 4500 MB available, stop < 1500 MB or Blender > 6000 MB). Log logs\render_win.log, Blender output logs\render_win_blender.log.
- Device check: RENDER DEVICE: GPU ... ('NVIDIA GeForce RTX 5070 Laptop GPU', 'OPTIX', True). Blender 5.2.0 here vs 5.2.1 on <build-host>: frames 30 and 60 differ from <build-host>'s by 0.5/255 mean (denoiser noise), same look.
- About 10 s a frame. After "FINAL RENDER DONE": `python scripts\encode.py --frames "frames/final/f_%04d.png" --first 23 --last 900 --out final.mp4`, contact sheet, checks, copy to <USER_HOME>\Desktop\Finished videos\v8-teardown.mp4.
