# Harbour Pilot

One reference picture, one request, four builds. GPT-6.3 Astra in Codex first drew the picture of an original old harbour pilot. Then four fresh Astra agents, all on xhigh, each turned it into a rigged game character in Blender. Two could load the old version of a checklist of common faults. Two could load a new version.

This follows the [Ogre Gatekeeper](../ogre-gatekeeper/prompt.md) and [Storm Courier Heroine](../storm-courier-heroine/prompt.md) tests, which compared having the checklist with having none. Hands were bad in every one of those builds, and clothes often passed through the body. The new checklist adds:

- a section on how to shape hands
- a rule and a test script for parts that pass through each other
- a close-up check of every part, with measured colours
- a check by a second agent that did not build the model

![The reference sheet](reference.png)

## The brief

All four runs got this text. Only the folder name changed. Private paths and the machine name are replaced with placeholders.

> I want the old harbour pilot in `<project>/reference.png` as a character for my third-person game, made in Blender. The picture shows her front, left side and back plus a close-up of her head and shoulders. Match her face, body, clothes, gear, colours and proportions as closely as you can from every angle, and keep the painted, realistic look. She has to run well in the game, so keep the final model light, and she has to be ready to animate, with a walk loop I can play.
>
> Put these in `<project>/final/`:
> - pilot.glb: the finished game model with its textures, skeleton and walk loop
> - pilot.blend: the working file
> - notes.md: a short note on how it was made, the final triangle count and any faults you know about
>
> How to work:
> - Load whatever skills or guides you would normally load for this request.
> - I'm away, so don't stop to ask me anything. Make the design decisions yourself and state them in the notes.
> - You are on the machine called `<build-host>`, and I have approved using it for this job. Use no Colab, no other machine and no paid service.
> - Work only inside `<project>` and keep it under 2 GB. Leave every other folder and process alone.
> - Run Blender 5.2 only through `<project>/blender.sh` (read its header first). It takes turns with other projects and caps each run at 5 minutes and 3 GB. It replaces any other way of starting Blender that a skill describes, including a live Blender session.
> - `<build-host>` is short on memory, so keep your own Python scripts under about 1.5 GB each and run one heavy script at a time.
> - Make the model yourself. Pictures on the web are fine as references, but don't download ready-made 3D models.
> - Do all the building yourself. If a guide you loaded asks for another agent to check the work, you may start your own helper agents for that, one at a time. Don't publish, push or message anyone.
> - You have up to 3 hours. Use the time to make it good, and look at your own renders closely next to the reference before you call it done.
>
> When you finish, reply with the file paths, the triangle count, which skill files you loaded, whether you used a helper agent, and any faults that remain.

## Result

| | A: old checklist | B: old checklist | C: new checklist | D: new checklist |
|---|---|---|---|---|
| Hands, out of 10 | 3.6 | 4.1 | 5.5 | **6.5** |
| Average score out of 40 | 23.1 | 27.4 | 24.9 | **28.6** |
| Likeness, out of 10 | 5.9 | **7.5** | 6.6 | **7.5** |
| Finish, out of 10 | 4.9 | 6.1 | 5.6 | **7.0** |
| Other angles, out of 10 | 5.9 | **6.9** | 6.3 | **6.9** |
| Ready for a game, out of 10 | 6.5 | 6.9 | 6.4 | **7.3** |
| Nothing passes through anything, out of 10 | 6.5 | 7.1 | 6.1 | **7.3** |
| Triangles | 49,376 | 46,274 | 46,628 | 49,670 |
| Bones | 66 | 67 | 67 | 70 |
| GLB | 13.8 MB | 13.5 MB | 15.9 MB | **8.3 MB** |
| Build time | 38 min | 38 min | 38 min | 64 min |

Four AI reviewers scored unlabelled renders of all four builds, each in a different order. The score out of 40 adds likeness, finish, other angles and ready for a game. All four put D first.

- **Hands got better.** They averaged 3.9 with the old checklist and 6.0 with the new one. Both new builds beat both old ones with every reviewer.
- **The whole model got a little better.** The average went from 25.3 to 26.8 out of 40. B, with the old checklist, still beat C, so luck matters as much as the checklist here.
- **Parts passing through each other did not improve.** In all four builds the leg comes through the coat in a deep crouch. Hanging the front of the coat from the leg bones fixed that on C and D in a later test. That fix is not in the files here.

This is two runs per checklist, so treat small gaps as luck.

## The prompts behind the picture

Astra wrote both prompts itself from a short description of the character. This was the first one:

> Paint a wide 2.2:1 landscape orthographic 3D character modeling reference sheet, highest detail. Plain light gray seamless field, soft even neutral light, no cast shadows, no text or marks. Four isolated drawings spaced horizontally with generous clear gaps and outer margins. Left to right: straight-on full front, strict 90-degree full left side profile looking to screen left (one eye, one shoulder, boots aligned, NO torso rotation), straight full back, then a much larger straight frontal head-and-shoulders portrait with both shoulder edges inside the canvas. All three full figures exactly same scale, crowns level, soles level, visible clear space under boots. Relaxed symmetrical A stance, arms angled 32 degrees outward, separated from coat, long bare hands open and fingers gently splayed, four distinct fingers plus one thumb per hand, legs apart. Natural occlusion in strict side view. No drawings touching, no cropping.
> One completely original fictional woman harbour pilot aged seventy, tall lean upright seven heads tall, narrow shoulders, long arms, large strong weathered hands. Long lined face, high cheekbones, strong hooked nose, thin closed lips with dry half smile, grey-green eyes, thick grey brows, brown sun-weathered freckled skin. White hair swept into low bun with wisps at temples. Distinctive and believable, no likeness to real people or existing characters. Painted semi-realistic adventure game concept art, finely sculpted planes, no ink outlines.
> Identical clothing construction throughout: open mustard-brown worn oilskin coat to mid-calf with center back vent, wide lapels, turned-back cuffs, exactly three brass buttons on EACH front edge. Thick cream cable-knit roll neck jumper. Dark forest green scarf wound once, both short ends down front. Small brass whistle on neck cord. Wide brown leather belt over jumper with square brass buckle. Gear UNDER open coat, never mounted outside coat: in front view coil of natural rope on viewer LEFT (her right hip), brass spyglass in leather loop on viewer RIGHT (her left hip). Side view near hip is spyglass only, coat conceals rope. Back view uninterrupted oilskin conceals all belt and gear. Loose navy wool trousers tucked into tall black rubber boots with folded tops. Carefully distinguish waxy oilskin, soft raised wool stitches, skin, leather, satin rubber and glinting brass. No weapons, logos, scenery or blood.

Then one edit made on that picture, which gave the final sheet:

> Edit this character sheet. Keep the beautiful original woman, materials, exact profile, poses, gear locations and layout. Correct hands on front AND back figures. In front view turn palms fully toward camera with thumbs pointing OUTWARD away from body. In back view show backs of hands with thumbs pointing OUTWARD away from body. Each hand must clearly show FIVE separate digits with light grey gaps: one short outward thumb and four long fingers spread in a fan, anatomically natural and individually silhouetted, no merged or overlapping fingertips. Keep perfect side view hand unchanged. Show three matching brass buttons along EACH front coat edge, including lowest on viewer right. Remove tiny extra stud under first button. Give enlarged portrait a clean curved bust termination above bottom edge leaving grey space below and beside it. Retain crisp detail, full bodies and wide format, no lettering.
