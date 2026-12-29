# Swamp Gecko

A small test of a written guide. Five agents got the same request for a game character. Three of them could also load a short Blender skill: sculpt first, then a low-poly mesh with loops where it bends, then baked textures, then a rig tested in hard poses. Two could not.

## The brief

Every run got this text. Only the folder name changed. Private paths and the machine name are replaced with placeholders.

> I want a chubby little swamp gecko character for my third-person game, made in Blender. Big eyes, a wide mouth, a fat tail and lots of personality. It has to run well in the game, so keep the final model light, and it has to be ready to animate, with a walk loop I can play.
>
> Put these in `<project>/final/`:
> - gecko.glb: the finished game model with its textures, skeleton and walk loop
> - gecko.blend: the working file
> - notes.md: a short note on how it was made, the final triangle count and any faults you know about
>
> How to work:
> - Load whatever skills or guides you would normally load for this request.
> - I'm away, so don't stop to ask me anything. Make the design decisions yourself and state them in the notes.
> - You are on the machine called `<build-host>`, and I have approved using it for this job. Use no Colab, no other machine and no paid service.
> - Work only inside `<project>` and keep it under 2 GB. Leave every other folder and process alone.
> - Run Blender 5.2 only through `<project>/blender.sh` (read its header first). It takes turns with other projects and caps each run at 5 minutes and 4 GB. It replaces any other way of starting Blender that a skill describes, including a live Blender session.
> - Make the design and the model yourself. Pictures on the web are fine as references, but don't download ready-made 3D models.
> - Do all the work yourself, without subagents. Don't publish, push or message anyone.
> - You have up to 3 hours. Use the time to make it good, and look at your own renders closely before you call it done.
>
> When you finish, reply with the file paths, the triangle count, which skill files you loaded and any faults that remain.

## What differed

| Run | Model | Skill | Average score out of 40 | Triangles | Bones | GLB | Build time |
|---|---|---|---|---|---|---|---|
| A | GPT-6.3 Astra, xhigh | none | 28.8 | 13,828 | 34 | 1.6 MB | 24 min |
| B | GPT-6.3 Astra, xhigh | first version | 23.8 | 14,176 | 29 | 4.0 MB | 27 min |
| C | GPT-6.3 Astra, xhigh | improved version | 28.0 | 13,596 | 51 | 7.8 MB | 27 min |
| D | Claude Opus 5.6, xhigh | improved version | 32.8 | 4,522 | 51 | 3.6 MB | 74 min |
| E | Claude Opus 5.6, xhigh | none | 32.0 | 5,106 | 42 | 3.3 MB | 46 min |

The scores come from two AI reviewers who saw unlabelled renders in different orders. Build times include waiting for the shared Blender queue: 2, 6, 6, 19 and 11 minutes.

The skill made no clear difference for either model. The improved skill beat its first version, and the choice of model mattered more than the skill. This is one run per setup, so small gaps mean little.
