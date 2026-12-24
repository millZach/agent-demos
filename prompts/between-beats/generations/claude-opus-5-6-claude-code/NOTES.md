# Between Beats by Claude Opus 5.6

[Watch the film with sound](https://millzach.github.io/agent-demos/between-beats.mp4) · [Download the 1440p60 master, 453 MB](https://github.com/millZach/agent-demos/releases/download/between-beats-opus-5-6-v1/between-beats-opus-5-6-1440p60.mp4) · [Download in 1080p60, 122 MB](https://github.com/millZach/agent-demos/releases/download/between-beats-opus-5-6-v1/between-beats-opus-5-6-1080p60.mp4) · [Read the prompt and follow-ups](https://github.com/millZach/agent-demos/blob/main/prompts/between-beats/prompt.md)

Claude Opus 5.6 made this film in Claude Code on December 22 and 23, 2026. The first five and the last four seconds were repaired the same evening. It is one unbroken zoom of 50 seconds, from a woman bent over a stone basin down to the smallest thing we can imagine, and back out. For her, about a third of a second passes. A drop of water leaves her chin on the first half of a heartbeat and lands on the second half.

## The way down

- **0:00 Her, 90 to 14 centimeters wide:** She has just splashed her face, and drops of water sit all over it. After three quiet heartbeats, at 0:03, a drop lets go of her chin and hangs almost still in the air.
- **0:04 The skin, 2 centimeters to 2 millimeters:** Creases, freckles, fine hairs and drops of water, each with the window in it. One pore opens ahead.
- **0:09 The blood, half a millimeter to 30 micrometers:** Through the pore's wall into wet tissue, past a capillary where red cells squeeze through one at a time, and into a wider vessel.
- **0:14 The white cell, 20 to 5 micrometers:** It crawls along the vessel wall. One fold of its skin rises into a cup, and the camera goes in with it.
- **0:18 Inside the cell, 3 micrometers to 300 nanometers:** Mitochondria, cables, a motor protein hauling a sac step by step, and the wall of the nucleus with its ring-shaped gates.
- **0:23 The DNA, 150 to 4 nanometers:** Through one gate to DNA wound on its spools, and along a stretch that hangs loose.
- **0:28 The atoms, 2 to 0.3 nanometers:** Rows of soft, trembling atoms. The camera picks one carbon atom.
- **0:32 Inside the atom:** Shell after shell of thin mist, then almost nothing, with one point of light that grows.
- **0:36 The nucleus:** Twelve protons and neutrons pressed together. One of them opens, and inside is a storm of thin sheets around three lights.
- **0:41 Beyond:** The storm settles into still, dark water. One ring spreads across it.
- **0:45 The snap:** Back up the same path in 1.3 seconds. Every frame of it blends up to 64 moments of the way down. The drop lands in the basin.
- **0:46 Her again:** She breathes out and looks up.

## How it was made

One lead planned the camera, the timing and the ways from one place to the next, and put the film together. Seven sub-agents, also Opus 5.6, each built one part: her; her skin from close by; the blood and the white cell; the cell; the DNA and its atoms; the atom, the nucleus and what lies below; and the sound. Zach approved the prompt, chose the piano, and said yes to the final after a rough version of all 50 seconds.

- **One camera for every scale:** From her face to the water the view gets 200,000 trillion times narrower, too much for one scene. So every place is a scene of its own in its own unit of length, and `source/src/zoom.py` gives all of them the same camera.
- **Openings instead of cuts:** Each place is rendered with a real hole where the next one begins: the pore, the cup, the gate, the parting mist. The next place is laid behind it. Only between her face and the close-up of her cheek do two renders of the same skin blend into each other, for a third of a second.
- **Her:** She is invented. The head starts from the open face model ICT-FaceKit as a random mix of its 100 shapes. Skin, freckles, eyes, hair, shirt, water and room are made by the scripts in `source/person`.
- **Molecules:** The proteins, the DNA and the gates have their true shapes, taken from the public Protein Data Bank.
- **From the atom down:** Nobody can photograph what is there. These places are formulas, and a shader follows every ray of light through them.
- **Render:** Blender 5.2.1 Cycles drew 3,574 pictures of single places at 2560x1440, with 64 samples, 128 for the skin and 144 for her. Joined, they make 3,000 frames. The drawing took five hours on eight cards that other projects were using at the same time.

The build time in the metadata runs from the first message to the first finished film. It includes waiting for answers and for cards. The repair is not counted in it.

## The repair

After watching the finished film, Zach wrote that the water drops on her face seemed to come from nowhere as the camera moved in, and decided that they should stay, but be there from the start.

The close-up of her cheek holds about 1,900 drops. In the first version that detailed cheek was only switched in when the camera was near, so its drops faded in between 0:02.8 and 0:03.3.

- **From the first frame to the last:** The detailed cheek is now there in every frame. Its edge melts into the rest of her skin, and the drops never fade.
- **All over her face:** The film opens on her whole face, and drops on one cheek alone looked like a rash. Now drops of the same kind, spaced farther apart, cover the rest.
- **She looks up at the end:** The drops move with her skin when her eyes open. None sits on an eyelid.
- **Water that does not glitter:** Water bends light, and a drop only a few pixels wide showed a different speck in every frame, so from afar her face sparkled. There each drop is now painted from its own shape. Between 80 and 21 centimeters from the camera it turns into real glass.

567 pictures were rendered again: the 534 of her, and 33 of the skin that lies behind the blend. In the 1440p60 master the frames from 295 to 2,735 are the first version bit for bit.

## Sound

The first half of the heartbeat is stretched over the whole way down, so it lasts from 0:03 until the drop lands. Every place has its own recorded sounds: water and wet skin, rushing blood, a slow bustle in the cell, thin air in the atom. During the snap the finished mix runs backwards along the camera's own path. The piano was generated with ElevenLabs Music from a written plan that follows the ten places, and Zach chose it from four versions. All other sounds are recordings, listed in [source/SOURCES.md](https://github.com/millZach/agent-demos/blob/main/prompts/between-beats/generations/claude-opus-5-6-claude-code/source/SOURCES.md).

## Checks

- The master has 3,000 frames at 2560x1440 and 60 frames per second and lasts exactly 50 seconds. It was decoded from start to end without an error. Frames 295 to 2,735 give exactly the same pictures as in the first version, where each had been compared with the finished picture it was made from. The new frames at both ends were compared in the same way, and so was the 1080p60 download. Every frame of `final.mp4` was compared with the master.
- All 3,574 rendered pictures of the first version and the 567 new ones were compared with the ones before and after them, and so were the finished frames. One test looks for flicker, one for jumps of the whole picture, one for small steps of light in a single part of it.
- Those tests and a look at every stretch in small steps found faults that are now repaired: light that jumped in a single frame where a scene switched something off or on (0:10, 0:12, 0:14, 0:28, 0:32, 0:38 and 0:41), a nucleus that appeared all at once (0:36), mist that boiled (0:31), and thin sheets that looked like twisted string (0:42).
- With the new drops her face changes from frame to frame about a tenth more than in the first version. Most of that change is film grain and hair, in both.
- Stopped during the snap back, fine lines used to show as a comb, because each frame there is the mean of up to 64 moments. The gaps between those moments are now filled in.
- The drop touches the water in frame 2,778, at 46.30 seconds, and the sound of the landing rises at the same moment. The sound is in time with the finished mix to the sample at the six places measured. Loudness is -16.3 LUFS with a -1.6 dB peak.
- The code in this folder was set up from nothing in an empty folder. One picture from each of the seven scenes came out the same as in the film, within 0.12 percent. The way the snap is blended was changed after that. The repaired scene of her was built from nothing in the same way, and two of its pictures are within 0.11 percent.

## Known limits

- Zach watched the first version, which is how the fault with the drops was found, and said that the drops look good after seeing the repair on a review page. Claude checked the finished file by measuring it and looking at single frames, not by watching it play.
- Look closely at the opening and at the end, and her hair still gives away that she is computer graphics.
- The motor protein is about four times too large beside its cable. At its true size nobody would notice it.
- Atoms and everything below them are smaller than the waves of visible light, so they have no color or shine in reality. The window light goes on down there to hold the film together.
- `final.mp4` is a small copy, 1280x720 at 60 frames per second, made to fit the archive. Fine hairs, mist and dark water look soft in it. The two downloads show the film as it is.
- The recordings and the piano take are not in the archive, so the exact sound cannot be rebuilt from this folder alone.

## Rebuild

The steps are in [source/README.md](https://github.com/millZach/agent-demos/blob/main/prompts/between-beats/generations/claude-opus-5-6-claude-code/source/README.md). `source/` holds all the code that made the pictures and the sound.

**Master SHA-256**

`81be318db5136646cc39f51e78fb173dd193b90c4268ac02ce105dd82c250c1a`

The first version, before the repair, had `6725f17913989c19f613ee1239c6765a8bf00b78dcc0f516de1321024ea7288e`.
