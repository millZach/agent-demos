# Wrong Turn

[Download the film](https://github.com/millZach/agent-demos/releases/download/wrong-turn-claude-fable-5-2-v1/wrong-turn.mp4) · [Browse the source](https://github.com/millZach/agent-demos/tree/main/prompts/wrong-turn/generations/claude-fable-5-2-claude-code/source) · [Read the prompts](https://github.com/millZach/agent-demos/blob/main/prompts/wrong-turn/prompt.md)

A pilot and his robot co-pilot, Dot, argue over left or right. Dot slams the lever at four seconds, a drop of coffee floats out of the mug and the camera falls into it. They come out as one porcelain body that runs from baby to old man, then with their bodies swapped, then as a planet wound from a single thread, then as a clay city of themselves, then as one thread and one bead on blank paper. The drop lands and they are home. The pilot's mug hand is still yarn until it unravels, and Dot finally points left.

## How it was directed

The brief was one sentence. Claude Fable 5.2 first pitched a film made of shadows. Zach asked for a trip through dimensions, like a wormhole scene he remembered from Rick and Morty, and the model built that idea with its own characters and worlds. The [prompt file](https://github.com/millZach/agent-demos/blob/main/prompts/wrong-turn/prompt.md) has every directing message in order.

Three things changed the film along the way.

**The look.** The first test was flat 2D animation and Zach rejected it. The film was rebuilt as lit miniatures in Blender. The pilot's bare hands then took four rounds of notes.

**The length.** The plan was 35 seconds. Zach asked for 45 to 60, so two worlds were added (Swapped and Crowd) and the others kept their pace.

**The second pass.** After the first rough cut, the yarn robot got a proper eye, the two clay figures were moved apart, the change into thread and bead became a 2.5-second wind-up, and the yarn hand now unravels to show the real one.

Claude Fable 5.2 built the film in Claude Code at xhigh reasoning effort. Completed 2026-12-17.

## Building the worlds

Python builds everything in Blender 5.2.0 LTS running in background mode. The scripts load no models, textures, images or fonts.

**Figures.** `kit.py` sculpts from distance fields and meshes them with OpenVDB. `cast.py` builds the two cockpit puppets, `hands.py` and `skinhands.py` build the gloves, grippers and bare hands, and `figs.py` builds the painted one-piece figures for the porcelain and clay worlds.

**Thread.** `yarn.py` makes plied strands that follow any path, with a colour per point and loose fuzz. The planet is one thread that starts at the tip of the nose.

**Animation.** Every shot is a function of time: `pose(t)` sets the whole scene for one instant. Any frame can be rendered alone, and a stopped render resumes at the next missing frame.

```text
Scene           Starts    Frames  Look                                 Script
Cockpit          0.00 s   156     Puppets in a cockpit set             cockpit.py, act.py
Time             6.38 s   192     Stacked porcelain                    w_time.py
Swapped         14.25 s   168     The puppets with bodies exchanged    swap.py
Planet          21.08 s   216     Wound thread                         w_planet.py
Crowd           29.92 s   168     Clay miniatures                      w_crowd.py
Almost nothing  36.58 s   228     A thread and a bead on paper         w_nothing.py
Home            45.96 s   168     Puppets                              home.py
```

`cut.py` joins the scenes with blends of three to eight frames. The finished film is 1,281 frames.

Cycles rendered at 72 samples per pixel with OptiX and OpenImageDenoise on a GeForce RTX 5070 Laptop GPU with 8 GB of memory. Frames took between 7 and 18 seconds each. The 138-frame opening shot was rendered first as the look test. The other 1,158 frames took about three and a half hours.

## Sound

The sound effects and music were generated with ElevenLabs and placed by `sound.py`. It holds the prompt for each of the 43 effects, the 70 cues with the scene time each one lands on, and eight music sections. The opening and the ending share one short jazz-trio piece. The music dips under the effects.

The first music take was one unchanging loop, so the sections were rewritten with different instruments for each world. Five effects were generated a second time because the first takes measured too quiet or unclear.

The model cannot hear. It checked the sound by measurement: click stems to prove every cue lands on its frame, spectrograms to confirm each world's music differs, and film frames set against the waveform for the main hits. How it sounds was left to Zach's ear.

## Rebuilding the film

Put Blender 5.2, FFmpeg, NumPy and Pillow on the path and run from the `source` folder. `draft.sh` expects Blender at its default Windows location. Change the path on its third line for another system.

```bash
mkdir -p out
PYTHONHASHSEED=0 blender -b --factory-startup -P cockpit.py -- shot r/shot 0 5.75 24 72 1.0
SAMPLES=72 SCALE=1.0 OUT=f24 bash draft.sh
python cut.py f24 out/wrong-turn-silent.mp4 1080
python sound.py make
python sound.py mix out/wrong-turn-silent.mp4 out/wrong-turn.mp4
```

`sound.py make` needs an ElevenLabs key in `ELEVENLABS_API_KEY` and spends credits. It generates new takes, so the soundtrack will differ from the film's. The first render of each scene sculpts its figures and caches them in `cache/`.

The checking tools are in `r/` and `tools/`. `tools/pops.py` prints its times for 30 fps, so multiply them by 1.25 for this film.

## Delivery checks

The film is H.264 with 4:2:0 colour at 1080 × 1350 and 24 fps, with a stereo AAC soundtrack at 48 kHz. All 1,281 frames decode and it runs 53.375 seconds. Every frame of the final render was checked for size and readability and compared with the draft Zach had reviewed.

A scan for sudden jumps flags two moments, and both are intended. The cabin light flickers after the lever slam, with its largest step at 5.4 seconds, and the film cuts to black at the end.

The mix measures -15.8 LUFS integrated with a true peak of -1.9 dBTP. Two cues measure quieter than the music under them: Dot's chuckle at 12.1 seconds and the dive at 13.2 seconds.

The model checked frames and frame strips. It did not watch the film at playing speed or hear it.

Film SHA-256 `42e3e44ff0cf223348bbdd9c362fedd38999b95ed05a960a2edf31374aa7cef2`.
