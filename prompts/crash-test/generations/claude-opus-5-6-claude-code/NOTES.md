# Crash Test by Claude Opus 5.6

[Read the prompt and follow-ups](https://github.com/millZach/agent-demos/blob/main/prompts/crash-test/prompt.md) · [3D models](https://github.com/millZach/agent-demos/tree/main/prompts/crash-test/generations/claude-opus-5-6-claude-code/models) · [All the code](https://github.com/millZach/agent-demos/tree/main/prompts/crash-test/generations/claude-opus-5-6-claude-code/src)

Zach asked for ten ideas for a realistic Blender film that could go viral, picked this one, and asked for a prompt and a car. Claude Opus 5.6 suggested the 1959 Cadillac, wrote the prompt and made the film in Claude Code from December 22 to 24, 2026.

This archive holds the prompt, the code and the models, not the film itself.

The film is one unbroken take of 47 seconds. The crash takes about a third of a second in real life and is shown about 130 times slower. Just before each part of the car breaks, it turns into another material.

## The film

- **0:00 Impact:** The car is already moving at 56 km/h in the first picture. It touches the wall at 0:01.5 and time stretches.
- **0:01.5 Steel:** Bumper, grille and fenders fold up. It still looks like a normal crash.
- **0:08 Glass:** The paint clears from the hood and shows a glass V8 with its pistons. Then all of it shatters.
- **0:15.5 Wood:** The door splits along the grain. The crash test dummy becomes a jointed wooden figure. It sits still until the wreck reaches it and buries it, with the same calm face.
- **0:22.5 Ice:** Frost runs over the roof and the rear window, and they break into slabs.
- **0:28.5 Butter:** The rear fender folds up in slow waves.
- **0:34.5 Rubber:** The tail squashes and the fins fold over, slower and slower, until the car stops.
- **0:40 Bounce back:** The rubber lets go, at real speed. The car is out of the wall in 0.6 seconds with all six materials side by side, lands and skids, and the paint closes over it from the tail to the nose.
- **0:43 Good as new:** The car is whole and the dummy is yellow again. It turns its head to the camera. The tow cable snaps tight and the car goes again.

## How it was made

One lead set the clock and the camera, broke the glass, wood and ice, and put the film together. Seven sub-agents, also Opus 5.6, built the car body, the engine and chassis, the cabin and dummy, the hall and materials, the steel, the butter and rubber, and the sound. Zach watched a full preview and asked for two changes. In the next version Zach saw that pieces still passed through solid parts, and that the dummy lost its head and an arm before anything had hit it. Claude then wrote a second solver in which everything collides. Zach approved that version with one last change: the dummy, which stayed wood at the end, gets its yellow back.

- **Car:** Modeled in code at real size, 5.72 m long, from about 560 parts, including a V8 with pistons and rods, the frame, the suspension and the seat springs. Photos of real cars from 1959 were used to check the shape and are not in this archive. The car has no badges and no readable plates.
- **Clock:** `src/src/clock.py` holds every time and position: how fast time runs, how far the wall has eaten into the car, and which material comes when. Every script reads it, so pictures, simulations, camera and music stay together.
- **Steel:** A small crash solver written for this film. It bends thin metal shells in steps of two millionths of a second, with creases that stay, layers that press on each other and welds that tear. It runs on the graphics card with NVIDIA Warp.
- **Glass, wood and ice:** The real parts of the car are cut into 94,882 pieces: shards, splinters along the grain, and slabs. Each piece has a planned path, so it can return to exactly the place it came from. A solver written for this film then lets all of them collide. 3.5 million contact points under their skins feel the exact shapes of all other pieces, the steel, the butter, the rubber, the wall, the floor and the dummy, 240 times for each second of film. Another 186,000 grains, slivers and ice crystals bounce off all of that.
- **Butter and rubber:** One material point simulation with about seven million particles.
- **Dummy:** 15 wooden parts, 29 kg together, held by pegs. A lap belt keeps it in the seat until the wreck presses on it. A joint only comes apart when the force on it is more than a wooden peg can take, and the parts go where they are pushed.
- **Materials:** All of them are made by code, without scanned textures, and the change goes through the whole thickness of a part.
- **Render:** Blender 5.2.1 Cycles, 2,820 pictures at 2560x1440 with up to 96 samples. The final took about seven hours on a rented machine with eight NVIDIA RTX 5090 cards that other projects were using at the same time.

The build time in the metadata runs from the first message to the finished film. It includes waiting for the cards, waiting for approvals and one move to a new machine after the first rental ended.

## Models

All of them are modeled by the code in `src/`.

- [`crash-test.blend`](https://github.com/millZach/agent-demos/blob/main/prompts/crash-test/generations/claude-opus-5-6-claude-code/models/crash-test.blend) (37 MB): the whole set before the crash. The car with its engine, chassis and cabin, the dummy at the wheel, the hall, the lamps and the film camera, with the materials of the film. It opens in Blender 5.2 without any scripts, and a render from it matches the first picture of the film.
- [`car.glb`](https://github.com/millZach/agent-demos/blob/main/prompts/crash-test/generations/claude-opus-5-6-claude-code/models/car.glb) (6 MB): the car with the dummy inside, 619 parts with simple materials, for 3D viewers that read Draco-compressed glTF.
- [`dummy.glb`](https://github.com/millZach/agent-demos/blob/main/prompts/crash-test/generations/claude-opus-5-6-claude-code/models/dummy.glb) (0.8 MB): the dummy alone.

The 94,882 broken pieces are not included, because they are too big for this archive. `src/frac/shatter.py` cuts them from the same parts.

## Sound

The sound effects were made with Astra 6.3 from OpenAI, at Zach's wish. Claude wrote the order for each of the 38 sounds, then slowed them down, layered them and placed them. The moments of the hits come from the simulation: when a heavy plank, shard or slab really hits something, that is when it sounds. Astra listened to the effects twice and named the moments that sounded fake, and those were changed. After a third listen, this time with the music, it called the sound ready and suggested two small volume changes, which were made too.

The music is a waltz for solo cello over plucked strings. Claude wrote it to the timing of the film, and it is played from recorded notes of real instruments. There were three scores to choose from, and this is the one Zach picked.

## Credits

- Sound effects: Astra 6.3 by OpenAI.
- Solo cello: Karoryfer x bigcat cello (CC0). Strings: VSCO 2 Community Edition by Versilian Studios (CC0).
- Echo of the two halls: measurements by johnnyguitar01 and Tim_Verberne from freesound.org (CC0).
- Painted numbers in the hall: the typeface DejaVu Sans Bold.

Everything is listed in [src/SOURCES.md](https://github.com/millZach/agent-demos/blob/main/prompts/crash-test/generations/claude-opus-5-6-claude-code/src/SOURCES.md).

## Checks

- All 2,820 pictures were opened in full: none is damaged, black or missing, and no picture is suddenly brighter or darker than its neighbors.
- Every second picture was compared with the version Zach approved. The largest differences are splinters that were black and are repaired now.
- For every second of the slow part, a script measured on the exact shapes how far pieces overlap, and which of those spots the camera can see.
- The three films were decoded from start to end. The full version has a loudness of -14.0 LUFS and a true peak of -1.0 dB.
- The code in `src/` was run in an empty folder: it builds the body, engine, cabin and dummy in about a minute, and all 625 parts have exactly the same 1.1 million points as the ones in the film.
- Eight helpers looked through the finished pictures in two rounds. The first round found faults that Zach had not mentioned: a thin blinking line on the front fender, a tow cable that vanished in one step, a wrist pin that came out of the forearm, a target that sank into the arm, black or blotchy splinters, and thin black slits in the butter. A small hop in one picture at the moment of impact was found by a test of the joins. All of them were repaired and those pictures drawn again. The second round found no serious fault.
- A script compared every picture of the slow part with the ones before and after it, to find a piece that is black or missing in one picture only. The 24 strongest finds were looked at: they are glass that catches a lamp for a moment, gaps between moving slats, and edges that move.
- A script measured the volume of all 2,267 curling splinters: before the repair about 30 of them were inside out at any moment, now none is.
- Not checked by a person at 1440p60 before publishing: Zach watched the whole film in Full HD at 30 pictures a second.

## Known limits

- The prompt asks for 54 seconds and a rebound that is only about four times faster than the slow-motion crash. Zach wanted it at actual speed, so the film is 47 seconds long.
- In the prompt the dummy is still wood at the end. Zach wanted it back in its normal color.
- A few visible pieces still overlap where they touch, mostly by a few millimeters. Measured once for every second of film, the deepest visible spot is 3.7 cm, only four pixels wide, at 0:33. The next deepest is 1.1 cm.
- Deep inside the pile, where the camera can't see it, the overlaps are bigger. There about 42,000 of the 94,882 pieces are made smaller while they are completely covered, and about 3,700 of them shrink to nothing.
- Five glass splinters floated right in front of the lens, one of them over the dummy's face. They were led out of the picture on the left and removed there.
- The prompt asks for a rebound that is new animation. In the film the loose pieces fly back the way they came, at real speed. The leap, the landing and the skid of the whole car are new.

## Rebuild

The steps are in [src/README.md](https://github.com/millZach/agent-demos/blob/main/prompts/crash-test/generations/claude-opus-5-6-claude-code/src/README.md). `src/` holds all the code that made the film. The recorded notes and the effect sounds are not in the archive. A script downloads the notes. The orders for the effects are in `src/sound/astra/`.
