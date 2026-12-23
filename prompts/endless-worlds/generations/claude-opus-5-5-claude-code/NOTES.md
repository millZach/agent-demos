# Endless Worlds by Claude Opus 5.5

[Watch the film with sound](https://millzach.github.io/agent-demos/endless-worlds.mp4) · [Download the 1440p60 master, 395 MB](https://github.com/millZach/agent-demos/releases/download/endless-worlds-opus-5-5-v1/endless-worlds-opus-5-5-1440p60.mp4) · [Read the prompt and follow-ups](../../prompt.md)

Claude Opus 5.5 built this film in Claude Code from December 19, 2026, and Claude Opus 5.6 finished it on December 22. It is one steady zoom of 60 seconds. Each world sits inside a real object of the world before it, and the last one contains the first, so the film loops.

## The worlds

Each world lasts about 7.5 seconds.

- **0:00 Canyon city:** A spiral city in a red canyon with a river running round it. The way on is the clock on its tallest tower.
- **0:07 Brass clockwork:** A town living among the gears of the clock. The way on is a drop of oil.
- **0:15 Coral kingdom:** Reef towns under water, with a giant clam in the middle. The way on is its pearl.
- **0:22 Snowflake monasteries:** Terraces of ice and temples below high peaks. The way on is the flame in a lantern.
- **0:30 Desert mandala:** Pyramids made of pyramids around a tiled plaza. The way on is the green globe at its centre.
- **0:37 Treetop cities:** Villages on branches and terraces in a misty forest. The way on is a pink flower.
- **0:45 Hive empire:** A city of wax. The way on is the eye of the queen bee.
- **0:52 Galaxy:** Planets, rings and ships. The way on is a globe that holds the canyon city.

## Who did what

| Part | Model | Effort |
|---|---|---|
| Plan, rough cut, camera, music, shared light and the steady zoom | Claude Opus 5.5 | xhigh |
| The eight worlds, one sub-agent each | Claude Opus 5.5 | xhigh |
| Wide picture, 60 fps, the lantern pass and two fixes in the galaxy | Claude Opus 5.6 | xhigh |
| The 1440p60 render and its checks | Claude Opus 5.6 | high |

The models, the effort levels and the prompt were read from the saved Claude Code sessions.

## How it was made

Every world is built around its own centre, and the next world stands at that centre at 1/256 of the size. Things get smaller towards the middle, so there is always more to see on the way in. The camera zooms in about 2.1 times every second and never changes speed.

The first version hid each next world behind a cover and lurched at every pass. After the note about smooth transitions, every next world was made visible from the start and the zoom became steady.

All shapes and materials are made in code. Two sky pictures come from Poly Haven and are free to use (CC0): `kloppenheim_01_puresky` and `industrial_sunset_02_puresky`.

Blender 5.2.1 rendered 3,600 frames with Cycles at 2560x1440 and up to 96 samples, on a rented Linux machine with eight NVIDIA RTX 5090 cards that other projects were using at the same time.

## Sound

The music was generated with ElevenLabs Music (`music_v2_5`), with one section for each world. The request is in `src/music/A.plan.json`. It was one of ten takes, and Zach picked it from four finalists. Code then lined up its beat with the picture and repaired the ending so that it loops.

## Checks

- All 3,600 frames were present, and none was damaged or black. The brightness check between neighbouring frames found nothing to look at.
- The finished master was decoded from start to end. It has 3,600 frames at 2560x1440 and 60 frames per second, and lasts exactly 60 seconds. No frame is repeated.
- The step from the last frame back to the first was measured, and it is as smooth as the steps around it.
- Loudness is -14.3 LUFS with a -1.1 dB peak.
- `final.mp4` was compared with the master, and its weakest moments were looked at side by side.

## Known limits

- The model cannot hear. It checked the sound by measurement only.
- The reef and the desert end in the distance, so for a moment each one looks like an island.
- The edges of the picture move fast, and in single frames they look blurred.
- `final.mp4` is a smaller 1080p encode of the 1440p master, made to fit the archive. It is softer in dark leaves and in the dust of the galaxy.

## Rebuild

The steps are in `src/README.md`. The two sky pictures and the music file are not in the archive.

**Master SHA-256**

`11eadbc76f00f067145be5261795cf2a2bc55d72f29fc100d9a28392d50d0ecc`
