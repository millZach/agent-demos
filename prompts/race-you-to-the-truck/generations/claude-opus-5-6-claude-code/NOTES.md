# Race You to the Truck by Claude Opus 5.6

[Read the prompt and follow-ups](https://github.com/millZach/agent-demos/blob/main/prompts/race-you-to-the-truck/prompt.md) · [3D models](https://github.com/millZach/agent-demos/tree/main/prompts/race-you-to-the-truck/generations/claude-opus-5-6-claude-code/models) · [All the code](https://github.com/millZach/agent-demos/tree/main/prompts/race-you-to-the-truck/generations/claude-opus-5-6-claude-code/src)

A friend's border collie loves mountain biking. Zach asked for 45 seconds seen through his eyes that look like a real video. Claude Opus 5.6 wrote the prompt and then made the film in Claude Code.

This archive holds the prompt, the code and three 3D models. The film and the photos of the dog are not here.

## The story

A wet forest in Washington, right after rain. A woman in a rainbow jacket and a man in a yellow one race down a muddy trail, and we chase them with the eyes of their dog. We run through the big puddle right behind their wheels. Then comes the ramp. In the air the camera slides out over his forehead, circles him once in slow motion and slides back into his eyes. He lands, leaves the trail, dives through ferns and under a fallen log, and comes out right beside the man. He is first at the pickup, jumps onto the tailgate and turns around. "You little cheater!"

One take, no cuts. He never blinks.

## How it was made

The film is a mix of 3D and AI, and both do what they are good at.

1. **A rough 3D film decides everything that moves.** Trail, camera, riders, dog, puddle and pickup were built in code and drawn with Blender. It looks like a simple game, but every curve, every stride and every second is already right.
2. **An open video model makes it look real.** LTX-2.5 redrew the rough film in seventeen parts, on one rented graphics card. Each part begins with the last pictures of the one before. A mask told it where it was free (people, light, far forest) and where it had to stay close.
3. **3D goes back on top** wherever the model was wrong: ferns that looked like plastic, the trail, near trunks, single hairs of the dog, the faraway pickup, and the dog's own muzzle and paws.
4. **The final size.** RIFE made the pictures between the pictures for 60 a second, SeedVR2 made them sharp at 2560x1440. Where the ground rushes past, a real running blur stays.

## What changed on the way

- **The nose.** Zach said it stuck up like Rudolph's. A dog looks down his nose, so the camera now looks along the bridge of a furry muzzle that nods with every stride. It is a 3D model and not the video model's work, because the model turned it into a white shape.
- **The jump.** The first leap was a recording of a dog over a hurdle and looked like a floating statue. The film now holds the longest moment of a real gallop.
- **The splash.** Zach asked for real drop sizes. Every drop from 0.2 to 6 mm is simulated, and the waves come from four wheels and four paws.
- **Plastic plants.** The model turned large smooth leaves into plastic, whatever the text said. Scanned ferns and mud in muted colors cured it.
- **The tailgate.** From far away the pickup was shut, up close it was open. Zach saw it at once. The faraway pickup is now a 3D model with its tailgate down, with an old dog blanket in the bed.

## Sound

GPT-6.3 Astra from OpenAI made all sounds and voices: panting, paws on mud, ferns, planks and metal, freehubs, brakes, water. There is no music. The paw hits were cut out one by one and laid exactly on the footfalls of the film.

## Checks

- Scripts checked all 2,700 finished pictures for jumps in brightness, black pictures and seams, and compared every fifth one with the same moment of the version Zach had approved.
- The large size showed two small faults that the approved film had hidden: pale calves on both riders, and a bandana that turned yellow for three pictures. Both are repaired.
- Helper agents who knew nothing about the film were shown stills and had to say what they saw.
- Only people can judge how it feels at full speed with sound. Zach did, version by version.

## Models

- `models/dog.blend`: the border collie in mid-leap, with 358,585 single hairs.
- `models/truck.blend`: the red pickup with its tailgate down.
- `models/riders.blend`: the two simple riders that guided the video model.

## Credits

LTX-2.5 by Lightricks, dog movement from AI4Animation (CC BY-NC 4.0, no commercial use), plants and surfaces from Poly Haven (CC0), RIFE, SeedVR2, sounds by GPT-6.3 Astra. Details: [SOURCES.md](https://github.com/millZach/agent-demos/blob/main/prompts/race-you-to-the-truck/generations/claude-opus-5-6-claude-code/src/SOURCES.md).
