# Slow Light by Claude Opus 5.6

[Watch the film with sound](https://millzach.github.io/agent-demos/slow-light.mp4) · [Download the 1440p60 master, 212 MB](https://github.com/millZach/agent-demos/releases/download/slow-light-opus-5-6-v1/slow-light-opus-5-6-1440p60.mp4) · [Read the prompt and follow-ups](../../prompt.md)

Claude Opus 5.6 made this film in Claude Code on December 22, 2026, and finished it at one in the morning. Five seconds in the middle were repaired the next afternoon. It is one unbroken shot of 25 seconds through the eyes of an alien. In its world light moves at 4 metres per second, about as fast as a person runs. Everything is seen as it was when its light left it, so the farther away a thing is, the older the sight of it. Sound is not slowed.

## The take

- **0:00 The ledge:** Sun on the clay in front of us, dawn on the cliffs, last night over the mountains. Below, a giant raises its head to the leaf of a tall plant.
- **0:02 The hand:** Our hand is up. Our shadow still has its arms down and only then begins to raise its own. A moment later we make a fist, and the shadow still shows an open hand.
- **0:08 The gap:** Six metres down through a gap in the ledge, past a curtain of wet threads.
- **0:10 The giants:** We walk between two of them. One bends down and looks at us.
- **0:14 Nothing:** The plants at our feet snap shut and something heavy thunders past. There is nothing to see, and our eyes follow the noise to the right.
- **0:15 The runner:** Now it appears, long after its own noise, and runs through the place we are looking at. It passed at 12 metres per second, three times the speed of light here.
- **0:19 The pool:** The water shows stars. Our own image has not arrived yet.
- **0:21 The face:** It comes more than a second late, and we find out what we are. The closer we lean, the smaller the delay.
- **0:24 The touch:** For the first time, the two of us move together.

## How it was made

The user asked for a prompt first and then for the film. Claude Opus 5.6 did both. One lead wrote the rule of light as numbers, put the scene together and checked it. Twelve sub-agents, also Opus 5.6 on max, built the parts: the alien, its hands, the giants, the runner, the plants, the far land, the way down, the small animals and dust, the camera path and the sound. Two of the twelve joined later, when the giants were designed again.

That second design came from the user, who said that the first animals did not make sense. The giants and the runner started over as plain grey bodies with a spine, limbs in pairs, a head, a mouth and eyes. Skin and movement came only after that.

Everything that moves stands in the scene up to three times, each copy at the moment its own light shows: one that we see, one that only throws the shadow, and one that only the water shows. The far land has no lamp. For every point of it the renderer works out where the sun stood when that light left, which is how one picture can hold morning, dawn and night.

Every animal, plant and rock is modelled by Python code. The only borrowed pictures are nine CC0 surface textures from Poly Haven, listed in `src/tex/SOURCES.md`.

Blender 5.2.1 rendered 1,500 frames with Cycles at 2560 x 1440, 64 samples and motion blur, on a rented Linux machine with eight NVIDIA RTX 5090 cards. The final render took a little over four hours on cards shared with other projects. The build time in the metadata runs from the first message to the first finished version and includes the waiting. The repair is not counted in it.

## The repair

After watching the finished film, the user wrote that two animals seemed to appear from nowhere and run in different directions, and that they looked as if they were morphing apart.

It was one animal. When something moves faster than its own light, the light that reaches the eye first comes from a point in the middle of its way. From that point the sight of it splits in two: one image runs on, and an older one runs backwards, the way the animal came. The first version showed that split. It was right by the rule, and it still looked like a mistake.

The user also asked that the repair keep the rule of light. So nothing about the light, the animal or its path was changed. Only the eyes move differently: they follow the sound to the right, and the split happens outside the picture. What comes into view is one animal, running in from the left.

The 312 frames from 0:13.3 to 0:18.5 were rendered again, on another rented machine of the same kind, and faded into the old film over 12 frames at each end. The sound was mixed again there, because it follows the direction of the head. The rest of the film is the first version.

In the first quarter of a second the animal still looks a little stretched. That is the rule at work.

## Sound

The sound is mixed from 47 real recordings, all public domain or CC0, cut, slowed and placed by `src/sound/mix.py`. There is no music and nothing is synthesised. The runner can be heard before it can be seen. Every recording is listed with its page in `src/sound/SOURCES.md`. Some come from Yellowstone and other US national parks: credit to the **National Park Service**.

## Checks

- The master has 1,500 frames at 2560 x 1440 and 60 frames per second and lasts exactly 25 seconds. It was decoded from start to end.
- Of its frames, 1,126 are the first version byte for byte. The stretch from 0:13.3 to 0:19.5 was encoded again. There every old frame was compared with the first version, and every eighth new frame with the picture it was made from.
- Every frame was compared with its neighbours for flicker, jumps and steps of light, including at the borders between separately rendered parts and at both ends of the repair.
- Stars mirrored at the rippled edge of the pool flared up for one or two frames. `src/finish/flashes.py` took these flashes out of 33 frames between 0:19 and 0:22.
- The sound in the film is exactly in time with the finished mix at the seven places measured. Loudness is -18.0 LUFS with a -1.8 dB peak.
- `final.mp4` has the same sound as the master, and each of its 1,500 frames was compared with the master.

## Where it differs from the prompt

- There is no blink, and the film is 1440p at 60 frames per second. Both were asked for in the follow-ups.
- In the prompt the runner splits in two in front of us. The first version showed that. Since the repair it happens outside the picture.
- The edge of the alien's own face is not in view. In tests it looked like a brown smudge in the corner.
- There are no herds on the far steps. All the giants are on the valley floor.
- There is no Blender file. Two were made and tested, but the rented machine was deleted before they were copied. The code that makes them is here.

## Known limits

- The user watched the first version, which is how the fault was found, and then saw the repair as a small moving preview. The finished repair was looked at and measured by Claude, not watched by a person, before it was published.
- A few faint glints are left in the ripples at the edge of the pool at 0:20.
- `final.mp4` is a smaller 1080p copy of the master, made to fit the archive.

## Rebuild

The steps are in `src/README.md`. The sculpted shapes, textures and saved movement are not in the archive because of their size, so the film cannot be rendered from this folder alone. `src/` holds the code that made them. It has not been run again in this folder layout.

**Master SHA-256**

`5bd8e149e773a27fe87413206a69d206e3b84b60c3e6d713ee74eb0b35abffca`

The first version, before the repair, had `9e303b49cf292a0d42339bd3ebbbae7cc80a4cdcb6bcb23d47fe2e0599b23879`.
