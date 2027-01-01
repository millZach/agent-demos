# Race You to the Truck by Claude Opus 5.6

[Read the prompt and follow-ups](https://github.com/millZach/agent-demos/blob/main/prompts/race-you-to-the-truck/prompt.md) · [3D models](https://github.com/millZach/agent-demos/tree/main/prompts/race-you-to-the-truck/generations/claude-opus-5-6-claude-code/models) · [All the code](https://github.com/millZach/agent-demos/tree/main/prompts/race-you-to-the-truck/generations/claude-opus-5-6-claude-code/src)

A friend's border collie loves mountain biking. Zach asked for 45 seconds seen through his eyes that look like a real video. Claude Opus 5.6 wrote the prompt and then made the film in Claude Code.

**Every picture is built and drawn in Blender. There is no video model, no image model, no AI enlarging and not even an AI noise filter in it.**

This archive holds the prompt, the code and the 3D models. The film and the photos of the dog are not here.

## The story

A wet forest in Washington, right after rain. A woman in a rainbow jacket and a man in a yellow one race down a muddy trail, and we chase them with the eyes of their dog. We run through the big puddle right behind their wheels. Then comes the ramp. In the air the camera slides out over his forehead, circles him once in slow motion and slides back into his eyes. He lands, leaves the trail, dives through ferns and under a fallen log, and comes out right beside the man. He is first at the pickup, leaps into its bed, turns around and watches the two come up the road. "You little cheater!"

One take, no cuts. He never blinks.

## How it was made

1. **The race is a list of numbers first.** Trail, clock, bikes, dog and camera follow one plan in code. Nothing had to be guessed later.
2. **The forest is real, only the arrangement is mine.** Ferns, moss, bark, mud and leaves are free 3D scans and photo textures of real ones. Code plants them by the ten thousand along the trail.
3. **The light is the sun right after the rain.** It stands 32 degrees high and shines across the trail through real gaps between the trees. A bright sky fills the shade. There are no lamps and no fog, and every branch throws its own shadow.
4. **The dog** wears hundreds of thousands of single hairs. His gallop and his leap come from recordings of a real dog. What he sees of himself, muzzle, whiskers and wet forelegs, is a second model built for that view.
5. **The riders** have bodies from the free kit MakeHuman, faces from a scan based face model, and jackets that were simulated as cloth. They ride like real mountain bikers: hips back, back up, elbows low.
6. **The water is calculated.** Tyres and paws throw thin sheets that stretch, tear and break into round drops.
7. **Then a small camera.** Blender keeps far more light and dark than a screen can show. A short program develops every picture like a phone or action camera would, with metering, a little sharpening and fine noise.

## The first version was thrown away

The first finished film was a rough 3D film that an open video model had redrawn, enlarged by a second model. Zach saw it and said the light was not natural and everything had a wavy haze. Then Zach learned that the pictures came from a video model: "Hell no nothing should be from a video model everything should be made in blender by you." The story, the camera, the timing and the sound stayed. Every picture was built again.

## What changed on the way

- **The nose.** It stuck up like Rudolph's. A dog looks down his nose, so the camera looks along the bridge of a furry muzzle that nods with every stride.
- **The muzzle.** A viewer who knew nothing took it for a furry rock, a skunk or a badger, and later for felt. Three things settled it. The front half of the real dog's muzzle is white all round, and black only starts further back. The short fur now hangs together in damp strands, with darker strokes running back from the nose, so it still reads as fur at the edge of focus. And his nose was only a rounded block: now he sees the same sculpted nose that others see on him, with two lobes, pebbled leather and a wet shine.
- **The arms.** The riders lay so flat over their bars that their upper arms stood out sideways. Photos of real riders from behind gave the right numbers: back up by 45 degrees, upper arms hanging down by 50.
- **The light.** It still felt a little fake, and there was a reason: to save time, two thirds of the branches threw no shadow, and the trees stood so close that the ground was lit the same everywhere. Now every branch throws one, more than half of the trees are gone, and sun falls through the gaps. Sunlit leaves glow yellow-green because light shines through them. Zach chose this light over an overcast sky.
- **The wet ground.** Where the full sun lay on it, seen towards the sun, wet gravel turned into white foam, wet mud into pale beach sand and half of the big puddle into milk: their shine ran together into one even surface. Real wet stones and small waves shine in many small points with dark ground in between. Now the ground does that too: darker, with a tighter shine and deeper relief. I first changed only the two sunniest stretches. Side by side the wet version was better along the whole trail and the whole road.
- **The faces.** The first ones looked like dolls. The second ones, built on a scan based face model, were still rough from half a meter away. Zach's answer was better than a third try: don't show them. Now the dog leaps into the truck bed and looks back down the road at the two coming up.
- **The ears.** They stood up like little horns until they were measured against photos of the real dog: short, broad triangles.
- **The tire prints.** They were straight ribs, as even as a ladder. Now they are staggered blocks like the knobs of a real tire, and in many places half smeared.
- **The clay look.** Blender's noise filter is a trained network, and it smoothed single hairs into clay and mud into paint. It is switched off now. Blender draws two to four times as many light samples, and a short program of plain arithmetic averages only what belongs to the same surface. A part of the untouched picture stays in, so fur and dirt look filmed. Measured against pictures with 4,096 samples it comes as close to the truth as the network did.
- **The black coat.** In direct sun his back looked evenly gray, because every black hair shone a little. In the friend's photo from a sunny road the coat is black with bright streaks. Now most strands hardly shine, and about one in six shines brightly.
- **The splash.** Every drop of muddy water tinted the light a little, and with many drops behind each other the spray turned orange. Now it is as gray-brown as the puddle it comes from.
- **The tailgate.** From far away the pickup was shut, up close it was open. Zach saw it at once. Now it is down from the first look, with an old dog blanket in the bed.

## Sound

GPT-6.3 Astra from OpenAI made all sounds and voices: panting, paws on mud, ferns, planks and metal, freehubs, brakes, water. There is no music. The paw hits were cut out one by one and laid exactly on the footfalls of the film.

## Checks

- The finished film has 2,700 pictures, exactly 60 a second, and 45.000 seconds of sound. None is black, frozen or missing. Loudness is -17 LUFS with peaks under -1 dB, and there is no gap in the sound.
- Three machines drew it. The same picture drawn on two of them was equal to the last digit, and no step in light or movement shows where one machine's part ends and the next begins.
- Every stretch was looked at as a row of pictures, and every jump in the numbers up close. They were ferns brushing past his eyes, sun after shade, and the camera passing between his ears.
- One check was wrong itself. It took the moment under the fallen log for a broken, too dark picture and drew it again and again. Now a picture that comes out equally dark twice is kept.
- Helper agents who knew nothing about the film were shown stills and had to say what they saw and what looked fake.
- Only people can judge how it feels at full speed with sound. Zach did, version by version.

## Credits

Plants and surfaces from Poly Haven and ambientCG (CC0), bodies from MakeHuman's MPFB (CC0), faces from the ICT Face Model Light (MIT), dog movement from AI4Animation (CC BY-NC 4.0, no commercial use), sounds by GPT-6.3 Astra. Details: [SOURCES.md](https://github.com/millZach/agent-demos/blob/main/prompts/race-you-to-the-truck/generations/claude-opus-5-6-claude-code/src/SOURCES.md).
