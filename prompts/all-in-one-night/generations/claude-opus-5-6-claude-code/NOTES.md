# All in One Night by Claude Opus 5.6

[Read the prompt](https://github.com/millZach/agent-demos/blob/main/prompts/all-in-one-night/prompt.md) · [Source code](https://github.com/millZach/agent-demos/tree/main/prompts/all-in-one-night/generations/claude-opus-5-6-claude-code/source) · [3D models](https://github.com/millZach/agent-demos/tree/main/prompts/all-in-one-night/generations/claude-opus-5-6-claude-code/models)

Claude Opus 5.6 made this Christmas film on December 24, 2026, in Claude Code, run from T3 Code. It is one unbroken camera move of 60 seconds in 2560x1440 at 60 pictures a second. The film itself is not in this repository, only the prompt, the code and the models.

## The way up

- **0:00 Under the ice:** A small brass submarine switches on its headlamp. Its light runs out through the globe's cap into a dark string of bulbs and climbs ahead of the camera.
- **0:04 to 0:40 Nine more worlds:** harbour, gingerbread town, desert camp, mountain train, hot-air balloon, lagoon, toy workshop, carousel under the northern lights, and the moon. Each adds one light and one color to the string.
- **0:40 The star:** Inside it is a living room at night, where a parent lifts a child to put a star on a small tree.
- **0:45 All the lights:** The great star comes on, and the light runs down the tree while the camera glides back.
- **0:55 Who was here:** Past reindeer and a sleigh to Santa's back and his breath in the cold.

Every world also hides two parallel lines, like the runners of a sleigh, that begin and end nowhere.

## How it is made

- **One scene:** The ten worlds, the tree, the star, the valley and the ridge are separate Blender files. `source/film/film.py` puts them into one scene with one camera path.
- **The tree:** 170,907 sprays of needles, 3,283 bulbs, and 70 more globes besides the ten the camera visits.
- **Cloth and breath:** Santa's coat, hat and sack, the blanket and the clothes in the star are cloth simulations. The breath is simulated smoke.
- **Work split:** The lead planned the film, the camera and the final. Helpers of the same model built the worlds, the star, the ridge and the assembly.
- **Sound:** All music and sound effects were made with GPT-6.3 Astra. There are two pieces of music, A and B.

## What was measured

- The rented machine vanished while the final was being prepared. Everything was built again from the scripts on a second one in under half an hour. Seventeen pictures over the whole film were compared with the approved preview, and all matched.
- Every picture was compared with the preview as soon as it was drawn; pictures that differed were drawn again.
- At 3.0 and 27.0 seconds a bough changed its brightness within one picture, because the shadow of a globe just outside the view was missing. 240 pictures were drawn again with that globe loaded, and the step is gone.
- In six stretches the light of a neighboring globe was in every second picture only, because a restarted drawing program had loaded fewer globes. 236 pictures were drawn again. `film.py` now loads the same globes after a restart.
- When the camera has passed a globe, that globe leaves the scene. Its light used to go in one picture, up to 10 percent in places. At eleven such points it now fades over 24 pictures, mixed from pictures with and without the globe.

## What is not perfect

- The folds of Santa's coat fall a little differently each time the cloth is simulated, so a new build gives a very similar coat, not this one.
- The coat's cloth does not slide by itself. It is lifted and lowered with his chest.
- The models are parts of the scenes, not the whole scenes. Picture textures and everything made by others were taken out, so some surfaces look plainer than in the film. The coat and hat are without their loose fibers and long fur, and their points are rounded to 0.1 millimeters.
- The camels, the dog, the reindeer and the furniture are not among the models, because their shapes come from others. `source/CREDITS.md` names every maker.

## Drawing it yourself

`source/README.md` explains the one command that builds everything on an empty machine. The files in `models/` open in Blender 5.2 as they are.
