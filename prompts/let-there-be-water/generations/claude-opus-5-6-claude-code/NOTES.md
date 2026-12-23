# Let There Be Water by Claude Opus 5.6

[Play it live](https://millzach.github.io/agent-demos/prompts/let-there-be-water/generations/claude-opus-5-6-claude-code/film/) · [Watch the recorded film with sound](https://millzach.github.io/agent-demos/let-there-be-water.mp4) · [Download it in 4K60](https://github.com/millZach/agent-demos/releases/tag/let-there-be-water-opus-5-6-v1) · [Read the prompt and follow-ups](https://millzach.github.io/agent-demos/prompts/let-there-be-water/)

Zach asked for the most advanced real-time fluid simulation Claude could make in Three.js, with Claude as a god of water. Claude Opus 5.6 made this film in Claude Code on December 22, 2026, in one thread without sub-agents.

The film runs for 2 minutes 34 seconds and is computed while you watch. Up to two million particles of water are simulated on the graphics card, and every pixel is traced through them. It loads no 3D models, pictures or video. Everything you see is made by code.

## The film

- **0:00 The drop:** One drop hangs in an empty universe. It swells and bursts, and the pieces build a god.
- **0:25 The god wakes:** The face takes shape and opens its eyes. A tear falls.
- **0:36 The ocean:** The tear lands on nothing and becomes a sea. The god rises out of it.
- **0:57 The great wave:** It lifts a wave, stops time inside it and tears it in two. A whale jumps.
- **1:21 The parted sea:** It splits the sea, turns the waterfalls round and builds four impossible shapes.
- **1:55 The swallowed world:** The sun rises on a planet of water. The god drinks its ocean, crushes what is left, and the water becomes a vortex in space. It falls together into one drop, and the last picture is the first one again.

One scene flows into the next. Where the picture has to change, it happens inside pure white light.

## Watching it live

It needs Chrome or Edge on a computer with a graphics card and about 3 GB of free graphics memory.

- **Start:** Click the drop.
- **Stop time:** Click the picture or press Space. Do it again to go on.
- **Look around:** Drag to turn the camera and scroll to move closer. Both work while time stands still.
- **Chapters:** Use the bar under the picture or the left and right arrow keys.
- **Other keys:** F for full screen, M for sound, N for figures about the simulation.
- **Second score:** [The same film with orchestra, organ and choir](https://millzach.github.io/agent-demos/prompts/let-there-be-water/generations/claude-opus-5-6-claude-code/film/?music=choir).

Phones, tablets and browsers without WebGPU show the recorded film on the same page. If the live film stays below 15 frames per second for five seconds, the recorded film takes over at the same second.

## How it works

- **Water:** `film/src/sim.js` is a FLIP/APIC fluid solver in WebGPU compute shaders. It works out pressure, viscosity, surface tension and swirl on up to 5.2 million grid cells, placed only where there is water.
- **Shapes:** The god, the whale and the impossible shapes are force fields that pull water into place. The water has to flow there, and it falls apart when the pull stops.
- **Picture:** The particles become a density field. Each pixel follows a ray through it with reflection, refraction and absorption, and earlier frames are gathered to sharpen the result.
- **Sea and sky:** The sea to the horizon is a computed wave spectrum. A second layer of waves lets the simulated water push on it. Air, clouds and galaxy are computed too.
- **Three.js:** Release 187 owns the graphics device, the camera, the glow and the final colours. The fluid code runs on the same device.
- **Speed:** The film is traced at 30 to 80 percent of its full size, depending on how fast the card is, and aims for 60 frames per second.

## What is not a pure simulation

- Only the water near the god, the crest of the wave, the canyon and the splashes are particles. The sea around them is the wave spectrum.
- The skin of the hands, the fingertips and the falling tear are finished with exact shapes, because the grid is too coarse for them.
- The canyon walls are computed. The water falling in front of them is simulated.

## Sound

There are two original scores without lyrics, both made with ElevenLabs Music and cut to the lengths of the scenes. One is played by harp, cello, hand drums and bowed glass, the other by orchestra, organ and choir. A script mixes them with 26 water sounds from ElevenLabs Sound Effects. In the live version the clock of the film follows the sound.

## The recorded film

The same code recorded the film on one GeForce RTX 4060, frame by frame at the full 3840x1740 and with extra samples in the hardest scenes. The 9,240 frames took about 13 minutes. The build time in the metadata runs from the first message to the finished 4K film and includes waiting for shared computers.

## Checks

- **Speed of this version, whole film, page 2560x1440:** An RTX 5070 Laptop averaged 53 frames per second, and its slowest second had 35. A desktop RTX 4060 averaged 48, and its slowest second had 32.
- **Speed while another program used the same card:** The laptop averaged 52 frames per second, but two seconds of the ending dropped to 21 and 28.
- No run reported a graphics error.
- **Other visitors:** The page was opened as a phone held upright and sideways, an Android phone, a browser without WebGPU, a computer without a usable graphics card and one that is too slow. These were simulated in a test browser, not tried on real devices. Each one got the recorded film.
- The hands were looked at at full size in every scene of the 4K recording. Zach had asked for that.
- All recorded files have 9,240 frames at 60 frames per second and last exactly 154 seconds. Loudness is -15.7 LUFS with harp and -15.5 LUFS with choir, and no peak is above -2 dB.
- `final.mp4` was compared with the 4K recording frame by frame. The average similarity (SSIM) is 0.96, and the weakest moments are clouds of fine spray.

## Known limits

- The model that made the music can't hear it. The sound was measured, not listened to.
- The live picture is softer than the recorded one, most of all in the busiest scenes.
- A jump to a late chapter right after loading waits about four seconds for the shaders.
- The picture is 2.2 times as wide as it is high, so there are black bars on most screens.
- `final.mp4` is a 1280x580 encode made to fit the archive. The downloads are much sharper.

## Run it yourself

The `film` folder is the complete source of the live version and has no build step. Serve it with any web server, for example `python -m http.server -d film`, and open `http://localhost:8000` in Chrome or Edge. Three.js is included under its MIT licence.
