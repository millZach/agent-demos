# Down the Rabbit Hole by Claude Opus 5.6

[Watch the film with sound](https://millzach.github.io/agent-demos/down-the-rabbit-hole.mp4) · [Download the 1440p60 master, 289 MB](https://github.com/millZach/agent-demos/releases/download/down-the-rabbit-hole-opus-5-6-v1/down-the-rabbit-hole-opus-5-6-1440p60.mp4) · [Read the brief and follow-ups](../../prompt.md)

Claude Opus 5.6 made this film in Claude Code on December 22, 2026, and finished it shortly after midnight. It is one unbroken first-person shot of 40 seconds: Alice falls down the well from chapter 1 of *Alice's Adventures in Wonderland* and looks at her own hands and dress on the way.

## The fall

- **0:00 Earth:** Her hands reach back at the round piece of sky. Turf, roots and flints go by as the light turns from day to lamp.
- **0:05 Pantry:** Brick, plaster and shelves. She takes down a jar labelled ORANGE MARMALADE, finds it empty and puts it back in a cupboard, as in the book.
- **0:12 The dress:** The fall gets faster and she looks down. A blue dress and a white apron fill with air above the drop.
- **0:17 Library:** Storeys of bookcases, walkways and lamps go past faster and faster. One lamp has come loose and falls with her.
- **0:22 Clocks:** She slows down past walls of clocks, 250 of them. Their pendulums swing wider and slower until they stop.
- **0:29 No weight:** Everything stops. A pocket watch and her sleeves float, and the light turns to moonlight.
- **0:33 The drop:** The weight comes back. She lands on sticks and dry leaves. The lamp drops in beside her and burns low.
- **0:37 The passage:** The White Rabbit runs off with a lantern and turns a corner, and the passage goes dark behind it.

## How it was made

One lead planned the camera, the light and the timing. Eleven sub-agents, also Opus 5.6, each built one part: earth, brick and joinery, books, clocks, lamps, small props, dress, sleeves, hands, the rabbit, and sound. A twelfth only judged the hands. Every object is modelled in code. The hands start from the adult hand of [an earlier project in this archive](https://github.com/millZach/agent-demos/tree/main/prompts/realistic-human-hand), built by GPT-6.2 Astra, and were reshaped into a child's hands. Everything else was made new for this film. Surface textures and one sky picture are CC0 files from Poly Haven and ambientCG, and the lettering uses open fonts. The lists are in the `SOURCES.md` file of each folder in `src/`.

The dress, the sleeves and the rabbit's coat were simulated as moving cloth at 60 frames per second. The camera path is a list of numbers with no hard corners in it, so there is nothing to cut between. Haze, dust, glow and colour are added to each finished frame by `src/film/grade.py`.

Blender 5.2.1 rendered 2,400 frames with Cycles at 2560x1440 and up to 192 samples, on a rented Linux machine with eight NVIDIA RTX 5090 cards that several other projects were using at the same time. The build time in the metadata runs from the first message to the finished film and includes waiting for those cards.

## Sound

The music is a small original piece written in `src/sound/music.py`. Wind, cloth, glass, wood and clocks are synthesised or cut from CC0 recordings listed in `src/sound/SOURCES.md`. Each clock tick sounds when that clock's own pendulum passes the middle of its swing.

## Checks

- All 2,400 rendered pictures were read in full. None is missing or damaged, and none stands out from its neighbours.
- The brightness of every picture was compared with the next one. Five small steps of light turned up, at 2.5, 11.7, 22.8, 33.0 and 35.5 seconds. Three came from the renderer's choice among many lamps, one from the lamps coming back and one from the landing. The grade spreads all five out.
- Every finished picture was compared with the render it was made from. Two still showed an older version of the bookcases and were replaced.
- Several runs of consecutive frames were checked for flicker, along with every border between separately rendered parts. Frames from the whole film were looked at, many at full size, with extra care for the hands and the dress.
- The path of the falling lamps was tested in the scene itself. They touch neither her hands nor the walls on the way down.
- The finished master has 2,400 frames at 2560x1440 and 60 frames per second and lasts exactly 40 seconds. It was decoded from start to end, and every frame in it was compared with its source picture. Sound and picture start on the same sample. Loudness is -18.4 LUFS with a -2.1 dB peak.

## Corrections, December 24

After the first version was handed over, two faults were reported and corrected. The code here makes the corrected film. The film and master linked above are still the first version.

- **Hand and watch:** The pocket watch hung inside her hand for part of the weightless moment. It now floats just beyond her fingertips. Two drops of tea and a loose wheel made room for it. `src/tools/hands.py` and `src/tools/watchhit.py` test the real surfaces against everything that floats: neither hand touches the watch, and the watch touches nothing.
- **Glare and wobble on edges:** Tiny sharp reflections on polished metal, old glass and varnished wood were noise that the noise remover turned into lumps, different in every picture. Metal is now a little softer, the glass nearly flat, and varnish no longer shines when a board is seen edge on. In tests at final quality the unsteadiness fell by about 40 percent on a clock rim, on bookcase glass and in the view down the library, and by about 5 percent on a brass lamp.

Both corrections are in `src/film/repair.py`. Frames 744 to 2070 were rendered again. The rest of the picture and all of the sound are unchanged.

## Known limits

- At 35.5 seconds a floating leaf passes through her left sleeve for nine frames.
- The final sound mix was measured. No person had listened to it when the film was handed over.
- For about ten dark frames at 35.6 seconds the edge of the apron looks torn where it sinks into the leaves.
- The White Rabbit is seen only from behind and from far away.
- `final.mp4` is a smaller 1080p encode of the 1440p master, made to fit the archive.

## Rebuild

The steps are in `src/README.md`. The moving cloth and the textures are not in the archive because of their size, so the film cannot be rebuilt from this folder alone. `src/` holds the code that made them.

**Master SHA-256**

`f2fb19fbf05673bd74a17079de72dfb90c4752c61c02175614a1cfc272c0229f`
