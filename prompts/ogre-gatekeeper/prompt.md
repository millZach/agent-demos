# Ogre Gatekeeper

One reference picture, one request, two builds. GPT-6.3 Astra in Codex first drew the picture of an original ogre gatekeeper. Then two fresh Astra agents, both on xhigh, each turned it into a rigged game character in Blender. One had no skill. The other could load a 587-word checklist of faults that earlier builds had shipped with.

This repeats the [Storm Courier Heroine](../storm-courier-heroine/prompt.md) test with a very different character. The checklist was finished before this ogre existed.

![The reference sheet](reference.png)

## The brief

Both runs got this text. Only the folder name changed. Private paths and the machine name are replaced with placeholders.

> I want the ogre gatekeeper in `<project>/reference.png` as a character for my third-person game, made in Blender. The picture shows his front, left side and back plus a close-up of his head and shoulders. Match his face, body, gear, colours and proportions as closely as you can from every angle, and keep the painted, realistic fantasy look. He has to run well in the game, so keep the final model light, and he has to be ready to animate, with a walk loop I can play.
>
> Put these in `<project>/final/`:
> - ogre.glb: the finished game model with its textures, skeleton and walk loop
> - ogre.blend: the working file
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

| | A: no skill | B: checklist skill |
|---|---|---|
| Average score out of 40 | 24.6 | **26.6** |
| Likeness, out of 10 | **7.0** | 6.4 |
| Finish, out of 10 | 5.9 | **6.1** |
| Other angles, out of 10 | 6.3 | **6.5** |
| Ready for a game, out of 10 | 5.5 | **7.6** |
| Triangles | 49,808 | 49,934 |
| Bones | 52 | 87 |
| Face controls | eyes | eyes, eyelids, brows, jaw |
| GLB | 17.8 MB | **13.7 MB** |
| Build time | **31 min** | 37 min |

Four AI reviewers scored unlabelled renders, two in each order. Three picked B (60%, 70% and 75% sure) and one picked A (58% sure). Nearly all of B's lead is in "ready for a game". A looks slightly more like the picture.

This is one run per setup, so a small gap like this could be luck.

## The prompts behind the picture

Astra wrote all four prompts itself from a short description of the character. This was the first one:

> Paint one 3:1 ultra-wide landscape orthographic character modeling sheet, high resolution, plain light grey background. Four distinct separated silhouettes with generous clear gutters and margins all around. Left to right: straight FRONT full body, strict LEFT SIDE full body facing page left (one eye, one ear, one arm and one foot visible, exact 90 degree lateral projection), straight BACK full body, then an enlarged straight frontal head-and-shoulders portrait as a freestanding sculptural bust with a finished bottom edge inside the margins. Same ogre rotated in place, identical head heights and sole baselines for all three bodies. No perspective. Relaxed A pose, long arms angled out away from torso with clear gaps, hands relaxed fingers splayed, legs apart. No cropping or touching between drawings.
> Original fantasy adventure gatekeeper, distinct from any existing IP. Huge hunched four-head-tall ogre, bald dome low between high shoulders, barrel belly, extraordinarily thick arms reaching knees, short bowed legs. Each huge hand has FOUR separated fingers PLUS a thumb. Each bare foot has exactly FOUR broad distinct toes with four nails. Mottled grey-green skin with pale belly, clusters of warts and a few old scars. Grumpy yet kindly, deep-set tiny pale blue eyes under weighty brow, small torn ears, broad flat nose, heavy projecting lower jaw, lips sealed with two blunt upward tusks, one chipped. Short grey beard braided into a single stub tied with cord.
> Strict asymmetry map: in FRONT and portrait the only dented dark iron pauldron is on viewer RIGHT (his left), broad brown leather baldric crosses bare chest down to viewer LEFT hip. Wide leather belt, round iron buckle. Three big separate keys on one ring at viewer RIGHT hip. Small unlit iron lantern at viewer LEFT hip and single iron kneecap on viewer LEFT knee. Ragged dark oxblood red cloth skirt to knees, leather wraps on both forearms. In PROFILE the near shoulder wears the pauldron and near hip carries keys, near knee bare, lantern and knee armor hidden on far side. In BACK the pauldron and keys both appear viewer LEFT, strap runs upper left to lower right, lantern viewer RIGHT, only straps behind right knee. Rich semi-realistic painterly game production art, even neutral diffuse light, tactile skin, cold burnished iron edges, worn leather and frayed matte cloth. No outlines, lettering, labels, logos, weapons, scenery or blood.

Then three edits, each made on the picture before it. The last one gave the final sheet.

> Surgical correction to the FIRST full-body figure ONLY in this wide painted modeling sheet. Swap the two hanging belt accessories on the FIRST figure: place the lantern on image LEFT below the low end of the diagonal leather strap, and place the ring with three keys on image RIGHT below the armored shoulder. Move the single metal knee plate to the image LEFT knee directly under that lantern, leaving the image RIGHT knee bare. Keep his shoulder plate on image RIGHT. Do not mirror the whole figure. Show four distinct fingers plus a thumb on each hand and keep four toes per foot. Preserve all three other drawings exactly, especially their gear placement and correct strict side view. Preserve original 3:1 canvas, margins, neutral light gray background, anatomy, face, colors and rendering. No text.

> Edit only the hands of the front and back full-body ogres in this 3:1 turnaround. The little fingers are hiding behind the ring fingers. Open both hands into flat relaxed fans so FOUR distinct long fingers point down with daylight gaps between all four fingertips, PLUS a separate short thumb pointing inward toward the hip. Five visible digits on every hand, the same as the middle profile hand. Keep wrists, arm angles and hand scale. Preserve the complete sheet with all four drawings separated, margins intact. Absolutely preserve the correct placement of armor, lantern, three keys, knee guard and straps, four toes per foot, the exact lateral profile, portrait, faces, lighting, textures and all other details. No text.

> Final color and surface polish for this exact modeling sheet. Make the ogre's skin distinctly muted sage grey-green, retaining the pale warm belly and tan warts. Replace swirly brush marks with natural subtle pore texture and realistic mottling. Keep soft neutral lighting. Make the chipped tip of the viewer-right tusk obvious in both frontal faces. Keep the exact drawings and every silhouette, all five separated digits on each hand, four toes on each foot, strict profile, identical poses and all gear placement pixel-aligned to the reference. Keep unlit lantern and knee plate on viewer left in front, keys and pauldron on viewer right in front, reversed in back. Preserve the 3:1 sheet and light grey background with clear space around the entire drawings. No text.
