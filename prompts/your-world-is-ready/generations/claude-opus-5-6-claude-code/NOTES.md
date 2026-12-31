# Your World Is Ready by Claude Opus 5.6

[Read the prompt and follow-ups](https://github.com/millZach/agent-demos/blob/main/prompts/your-world-is-ready/prompt.md) · [3D models](https://github.com/millZach/agent-demos/tree/main/prompts/your-world-is-ready/generations/claude-opus-5-6-claude-code/models) · [All the code](https://github.com/millZach/agent-demos/tree/main/prompts/your-world-is-ready/generations/claude-opus-5-6-claude-code/src)

The idea is Zach's. Claude Opus 5.6 wrote the prompt and then made the film in Claude Code.

This archive holds the prompt, the code and the 3D models, not the film itself.

## The story

A busy Times Square at dusk turns out to be a clip on a laptop. A woman captions it "look at the world I just simulated", clicks Post, shuts the lid and stretches. Then her apartment turns out to be a clip on a moth's laptop, and the moth is a clip on a cuttlefish's. The cuttlefish sits in one room of a wall full of animals and plants, all doing the same thing at the same moment.

The wall goes dark room by room and becomes the surface of a chip. The chip sits in a city of chips, the city on a wafer of galaxies, and the whole universe is one blue block: a pixel of the billboard that hung over Times Square in the first picture. "Your world is ready."

The film is one move backwards of 40.5 seconds, without cuts, and it starts again without a seam.

## What changed on the way

- **The people.** Zach looked at the first still of the square and said people did not look real enough up close. The whole crowd was built again: own faces, hands, hair, sewn clothes. (507 people, 449 of them in motion.)
- **The wall of rooms.** A viewer who knew nothing about the film understood the joke but wanted more time with the animals. The camera now slows down there, so the first animals stay in the picture twice as long. Zach chose this version.
- **The loop.** The Earth on the billboard is the same picture at the end and at the beginning, down to the clouds.

## How it was made

- **Places:** Every form and surface is made in code. There are no downloaded models, photos, textures or skies.
- **Movement of people:** Recordings of real people (CMU motion capture), fitted to each body.
- **Clips inside clips:** Every maker's screen shows the real pictures of the world before, a little wider than the film's own camera.
- **One line for the camera:** All places share one clock and one scale, so each world shrinks to a clip exactly where the next one begins.
- **Drawing:** Blender Cycles on one rented NVIDIA GeForce RTX 5090, shared with other films and games.
- **Checks:** Scripts looked for damaged pictures, flashes, steps of light and jumps at the joints. Fresh viewers who knew nothing about the film looked at every version first. Before the final the whole film was drawn once at small size.

## Numbers

- 40.5 seconds at 2560×1440 with 60 pictures a second: 2,430 pictures in the film.
- 3,411 pictures were drawn, because the clips on the laptop screens are pictures of their own.
- Drawing them took 9.6 hours on the one graphics card, with up to three Blender programs side by side.
- It took about 35 hours from the prompt to the finished film.

## Sound

GPT-6.3 Astra from OpenAI made all sounds and the slow waltz at Zach's wish. Every click falls on a beat.
