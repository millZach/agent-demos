# Storm Courier Heroine

One reference picture, one request, three builds. GPT-6.3 Astra in Codex first drew the picture of an original anime heroine. Then three fresh Astra agents, all on xhigh, each turned it into a rigged game character in Blender. One had no skill. One could load a 1,064-word Blender skill that taught a workflow (sculpt first, then a low-poly mesh, then baked textures, then a rig tested in hard poses). The last could load the same skill cut down to a 587-word checklist of faults that earlier builds had shipped with.

![The reference sheet](reference.png)

## The brief

All three runs got this text. Only the folder name changed. Private paths and the machine name are replaced with placeholders.

> I want the anime heroine in `<project>/reference.png` as a playable character for my third-person game, made in Blender. The picture shows her front, left side and back plus a close-up of her head. Match her face, hair, outfit, colours and proportions as closely as you can from every angle, and keep the clean anime look. It has to run well in the game, so keep the final model light, and it has to be ready to animate, with a walk loop I can play.
>
> Put these in `<project>/final/`:
> - heroine.glb: the finished game model with its textures, skeleton and walk loop
> - heroine.blend: the working file
> - notes.md: a short note on how it was made, the final triangle count and any faults you know about
>
> How to work:
> - Load whatever skills or guides you would normally load for this request.
> - I'm away, so don't stop to ask me anything. Make the design decisions yourself and state them in the notes.
> - You are on the machine called `<build-host>`, and I have approved using it for this job. Use no Colab, no other machine and no paid service.
> - Work only inside `<project>` and keep it under 2 GB. Leave every other folder and process alone.
> - Run Blender 5.2 only through `<project>/blender.sh` (read its header first). It takes turns with other projects and caps each run at 5 minutes and 4 GB. It replaces any other way of starting Blender that a skill describes, including a live Blender session.
> - Make the model yourself. Pictures on the web are fine as references, but don't download ready-made 3D models.
> - Do all the work yourself, without subagents. Don't publish, push or message anyone.
> - You have up to 3 hours. Use the time to make it good, and look at your own renders closely next to the reference before you call it done.
>
> When you finish, reply with the file paths, the triangle count, which skill files you loaded and any faults that remain.

## Result

| | A: no skill | B: workflow skill | C: checklist skill |
|---|---|---|---|
| Average score out of 40 | 27.3 | 25.2 | **32.7** |
| Likeness, out of 10 | 7.5 | 6.7 | **8.2** |
| Clean finish, out of 10 | 7.2 | 5.8 | **7.8** |
| Other angles, out of 10 | 6.3 | 6.0 | **8.2** |
| Ready for a game, out of 10 | 6.3 | 6.7 | **8.5** |
| Triangles, outlines included | **39,922** | 49,349 | 45,290 |
| Bones | 47 | 47 | 61 |
| Face controls | none | blink | blink, look, open mouth |
| GLB | **2.2 MB** | 4.2 MB | 2.3 MB |
| Build time | **35 min** | 38 min | 40 min |

Three AI reviewers scored unlabelled renders, and each model appeared once in every position. All three ranked them C, A, B, and each was about 85% sure of the winner.

Two cautions. This is one run per setup. The checklist was also written after builds A and B, and it names faults seen in them, so C had a head start on this character.

## The prompts behind the picture

Astra wrote both prompts itself from a short description of the character. This was the first one:

> Create a single maximum-resolution wide landscape 3D modeling reference sheet, 3840 x 2160 if available. Crisp professional anime production art, fine precise ink outlines, clean cel colors, soft even studio light on solid light grey. Four separate drawings across one row with clear empty margins. From left to right: full-body straight front, full-body exact 90 degree left profile facing page left (one eye visible, shoulders hips knees and boots superimposed), full-body straight back, then a much larger frontal head study including the entire hair silhouette and collar. No perspective. Three bodies identical scale, crowns aligned and boot soles on the same invisible baseline. Entire figures inside frame. Relaxed symmetrical A-pose with straight arms 40 degrees out from torso, hands relaxed with four slightly separated fingers and a distinct thumb per hand, legs slightly apart. No overlaps between drawings.
> Original cheerful storm-chaser courier, a 26-year-old adult woman, natural athletic adult proportions 6.5 heads tall, expressive amber eyes, friendly closed-mouth smile. Deep teal chin-length bob with sculpted wind-swept bangs, one long thick braid falling FORWARD over her left shoulder to her waist (viewer right in front, hidden behind torso in rear). Small brass weather vane hair clip shaped like a horizontal arrow on a pivot at her left temple. Cropped warm sunflower yellow waterproof jacket with a high standing collar, long sleeves, charcoal cuffs, over a fitted dark long-sleeved base layer fully covering midriff. Loose dark navy cargo trousers with squared thigh pockets tucked into chunky dark lace-up hiking boots. Fingerless dark gloves. Small chestnut leather flap satchel at her RIGHT hip (viewer left in front, viewer right in back), single brown strap from her left shoulder diagonally across chest and back to her right hip. Keep every seam, color, accessory and anatomical side consistent as she rotates. No lettering, compass letters, text, labels, logos, watermark, borders, props or scenery.

And this was the correction that gave the final picture:

> Edit this exact character modeling sheet. Keep the entire composition, character, colors, clothes, hair, bag, face, true left profile, and scale unchanged. Correct the hands of the front and back figures for 3D modeling. Turn the palms toward the viewer in the front and show the backs of the hands in the rear. Fan out FOUR separate slender fingers plus ONE distinct inward thumb on EACH hand. A sliver of grey between every fingertip. Retain black fingerless gloves. Keep the side figure unchanged. Leave a little more grey margin around the drawings so no fingers touch the portrait or edges. No text. Maximum resolution wide landscape PNG.
