# Anime Remake by Claude Opus 5.6

[Read the prompt and follow-ups](https://github.com/millZach/agent-demos/blob/main/prompts/anime-remake/prompt.md) · [3D models](https://github.com/millZach/agent-demos/tree/main/prompts/anime-remake/generations/claude-opus-5-6-claude-code/models) · [All the code](https://github.com/millZach/agent-demos/tree/main/prompts/anime-remake/generations/claude-opus-5-6-claude-code/src)

Zach had a 31 second anime short, "Fable Next Anime", and asked for a remake in Blender with far better characters, movement and scenery. Claude Opus 5.6 made it in Claude Code on December 23 and 24, 2026.

This archive holds the prompt, the code and the models, not the film itself. The original short is not here either.

The result is a duel of 41 seconds on a lake that is as still as a mirror, 2560x1440 at 24 pictures a second. A young fighter in a red scarf and heavy gauntlets tests himself against a tall master in a robe and a horned mask. The two fighters and the idea of the duel come from Zach's short. Bodies, clothes, scenery, movement, cameras and sound were all made new.

## The film

- **0:00 The lake:** The fighter comes sliding over the water and brakes into his stance.
- **0:05 The master:** An open hand, two fingers: come. He glides back over the lake.
- **0:07 The run:** Six bounds over the water, and a punch that ends in an open palm.
- **0:11 One hand is enough:** Punch, back fist, sweep and two kicks. The master turns all of them aside with one hand, then one palm sends the fighter flying.
- **0:18 Up again:** He gets to his feet, wipes his mouth, puts fist in palm, and light bursts out of him.
- **0:21 Wings:** Now the master takes both hands. The fighter dives at him on wings of light, and the blow pushes the old man back over the lake.
- **0:27 In the sky:** They trade blows in front of the broken moon and fall.
- **0:30 The uppercut:** It comes from the bottom of the crater and the mask cracks.
- **0:33 The mask breaks:** Under it is an old man, and he smiles.
- **0:36 Thank you:** Fist in palm, and both bow.

## How it was made

One lead wrote the story, the fight and the cameras and put the film together. Sub-agents, also Opus 5.6, built the fighter's body, his head, the master and the world, and repaired the hands. Zach saw stills beside the original first, then two moving previews. After the first one Zach said that hands and wrists still looked unnatural. After the second one Zach approved the hands, picked the music and gave the go for the final.

- **Fighters:** The bodies start from the MakeHuman base mesh and its shapes. Clothes, gauntlets, hair, faces, robe, beard, beads and mask are built by scripts. The master's mask is formed over a skull.
- **Look:** Cycles with materials that give flat tones like painted cels, soft shadow edges, colored rims, and drawn ink lines from a thin shell around each figure. Folds and wrinkles are placed like brush strokes.
- **Movement:** No motion capture. `src/fight.py` holds the keys for hips, chest, hands and feet. `src/motion.py` turns them into whole bodies. It knows how far a wrist, an elbow and a finger may bend, keeps the feet on the water, and puts each blow where the other body really is.
- **Cloth:** A small cloth solver written for this film in C moves the robe, its sleeves, the under-robe and the mantle through all 984 pictures. Beads and beard are laid on the cloth afterwards.
- **World:** The clouds were modeled as volumes, lit, and painted over with brush strokes by code. Towers of basalt, a broken moon and the skeleton of a dragon stand around the lake, and all of it is mirrored in the water.
- **Cameras:** Four long takes. Inside each one the camera flows from place to place, and light or speed carries one into the next.
- **Render:** Blender 5.2.1, Cycles with OptiX, 24 samples, about 4 to 7 seconds for each picture, on a rented machine with eight NVIDIA RTX 5090 cards that other projects were using at the same time.

The build time in the metadata runs from the prompt to the finished film. It includes waiting for the cards, a crash of the rented machine and the night before Zach's answer.

## Models

- [`hero_body.blend`](https://github.com/millZach/agent-demos/blob/main/prompts/anime-remake/generations/claude-opus-5-6-claude-code/models/hero_body.blend) (11 MB) and [`hero_head.blend`](https://github.com/millZach/agent-demos/blob/main/prompts/anime-remake/generations/claude-opus-5-6-claude-code/models/hero_head.blend) (2 MB): the young fighter with his skeleton, his clothes and his expressions.
- [`teacher.blend`](https://github.com/millZach/agent-demos/blob/main/prompts/anime-remake/generations/claude-opus-5-6-claude-code/models/teacher.blend) (31 MB): the master with robe, mask, the pieces of the mask and the face under it. Blender reports that the cloth files of the film are missing. The robe then hangs in its resting shape.
- [`lake_islands_sky.blend`](https://github.com/millZach/agent-demos/blob/main/prompts/anime-remake/generations/claude-opus-5-6-claude-code/models/lake_islands_sky.blend) (69 MB): lake, sky, clouds and islands.
- [`moon_dragon.blend`](https://github.com/millZach/agent-demos/blob/main/prompts/anime-remake/generations/claude-opus-5-6-claude-code/models/moon_dragon.blend) (58 MB): the broken moon and the dragon's skeleton.

They open in Blender 5.2.

## Sound

All music and sound effects were made with Astra 6.3 from OpenAI, at Zach's wish. Astra first watched the film as picture sheets and as a silent movie, then recorded, cut and placed the sounds itself. There were two scores, one for strings and drums and one for handpan. Zach picked the strings.

## Checks

- All 984 pictures were opened in full: none is missing, damaged or black, and no two neighbors are the same picture. All of them were looked through on sheets, every third one.
- Scripts read the baked movement in every picture: no wrist bends further than a real one can, and no hand flips over between two pictures. The places where the two bodies meet are the blows and grips of the fight.
- After the second preview one last fault was repaired: at 0:11.5 the knot of the master's belt showed through his sleeve for a few pictures. The knot is now solid for the cloth, and that shot was drawn again.
- Sound: 57 moments (blows, steps, splashes) were measured again in the finished mix. They sit exactly where Astra had timed them to the picture, and the blows start 5 to 25 milliseconds after it. The film has a loudness of -13.9 LUFS and a true peak of -1.8 dB.
- The code was run in an empty folder with only the models from this archive. The movement of both fighters is the same as in the film, number for number, and the test picture at 0:38 looks the same as in the preview.

## Known limits

- In a clean run the master's sleeves fall a few centimeters differently from the film in most shots, because the film uses the repaired cloth only from 0:11 to 0:14.
- The film moves at 24 pictures a second, like most anime. Fast pans are smeared on purpose.
- The recordings of the music and the effects are not in the archive.

## Rebuild

The steps are in [src/README.md](https://github.com/millZach/agent-demos/blob/main/prompts/anime-remake/generations/claude-opus-5-6-claude-code/src/README.md), and all outside parts are listed in [src/SOURCES.md](https://github.com/millZach/agent-demos/blob/main/prompts/anime-remake/generations/claude-opus-5-6-claude-code/src/SOURCES.md).
