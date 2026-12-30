# Kite Flyer

One reference picture, one request, eight builds. GPT-6.3 Astra in Codex first drew the picture of an original anime kite flyer. Then eight fresh Astra agents, all on xhigh, each turned it into a rigged game character in Blender. The point was his bare hands and forearms, which earlier characters got wrong.

This follows the [Harbour Pilot](../harbour-pilot/prompt.md) test. Four setups, two builds each:

- **No skill**
- **Checklist**: a skill that lists the faults earlier builds shipped with
- **Checklist and hand**: the same, plus a ready-made hand with tested poses that the agent fits and restyles
- **Updated skill**: the hand now comes with a forearm, there is a section on faces, and a script lays the drawing's lines over a render

![The reference sheet](reference.png)

## The brief

All eight runs got this text. Only the folder name changed. Private paths and the machine name are replaced with placeholders.

> I want the anime kite flyer in `<project>/reference.png` as a playable character for my third-person game, made in Blender. The picture shows him from the front, left side and back plus a close-up of his head and shoulders. Match his face, hair, body, hands, clothes, gear, colours and proportions as closely as you can from every angle, and keep the clean anime look. He has to run well in the game, so keep the final model light, and he has to be ready to animate, with a walk loop I can play. His hands and forearms are bare and players will see them up close, so also add a second clip called Hands: both hands open wide, close into fists, point, then relax, holding each pose for about half a second.
>
> Put these in `<project>/final/`:
> - kite.glb: the finished game model with its textures, skeleton and both clips
> - kite.blend: the working file
> - notes.md: a short note on how it was made, the final triangle count, the frame of each pose in the Hands clip and any faults you know about
>
> How to work:
> - Load whatever skills or guides you would normally load for this request.
> - I'm away, so don't stop to ask me anything. Make the design decisions yourself and state them in the notes.
> - You are on the machine called `<build-host>`, and I have approved using it for this job. Use no Colab, no other machine and no paid service.
> - Work only inside `<project>` and keep it under 2 GB. Leave every other folder and process alone.
> - Run Blender 5.2 only through `<project>/blender.sh` (read its header first). It takes turns with other projects and caps each run at 5 minutes and 3 GB. It replaces any other way of starting Blender that a skill describes, including a live Blender session.
> - `<build-host>` is short on memory, so keep your own Python scripts under about 1.5 GB each and run one heavy script at a time.
> - Make the model yourself. Pictures on the web are fine as references, but don't download ready-made 3D models. You may use anything that comes with a skill you loaded.
> - Do all the building yourself. If a guide you loaded asks for another agent to check the work, you may start your own helper agents for that, one at a time. Don't publish, push or message anyone.
> - You have up to 3 hours. Use the time to make it good, and look at your own renders closely next to the reference before you call it done.
>
> When you finish, reply with the file paths, the triangle count, which skill files you loaded, whether you used a helper agent, and any faults that remain.

## Result

| | No skill | Checklist | Checklist and hand | Updated skill |
|---|---|---|---|---|
| Hands, out of 10 | 4.4 | 5.4 | **6.6** | not scored |
| Everything else, out of 10 | 6.3 | **7.1** | 6.9 | not scored |
| Triangles | 37,602 and 33,996 | 48,112 and 47,949 | 40,585 and 49,340 | 49,189 and 47,494 |
| Bones | 54 and 54 | 64 and 64 | 64 and 60 | 67 and 70 |
| GLB | 2.1 and 2.1 MB | 2.5 and 2.5 MB | 2.3 and 2.6 MB | 2.6 and 2.7 MB |
| Build time | 37 and 32 min | 39 and 51 min | 49 and 36 min | 39 and 43 min |

Two AI reviewers scored unlabelled renders of the first six builds. The last two were made afterwards and only compared by eye.

- **A ready-made hand beat describing one.** Both reviewers put the two builds without the skill last on hands.
- **The person who asked for the test picked differently at first.** They liked the hand itself best in the second checklist-and-hand build, but the face, arms and relaxed hands best in the second checklist build. The updated skill was written to join the two.
- **They picked the first updated-skill build as best overall**, except for its hands while walking. The drawing shows the palms facing forward, and the build kept them that way in the walk. Turning the palms to the thighs, with softer fingers, fixed it. That version is `kite-walk-fixed.glb` in its folder, and the fix is now in the skill.

This is two runs per setup, so treat small gaps as luck.

## The prompts behind the picture

Astra wrote all of these itself from a short description of the character. This was the first one:

> Create a single very wide landscape professional anime turnaround sheet at maximum available resolution, aspect ratio 2.5:1. Clean precise ink contours, rich cel colors, simple flat shadow shapes, soft even light, uniform plain light grey background. Orthographic modeling reference for a 3D artist. Four separate drawings across one row with visible blank gutters and outer margins. No text, labels, guides, symbols, logos, props in hands, weapons or scenery.
> One entirely original adult male game hero aged 26 who builds and flies giant rooftop kites in a windy city. No likeness to any existing character or real person. Tall lean athletic seven heads high, broad shoulders, strong defined forearms, angular friendly face with mature jaw, amber eyes, straight dark brows and slight confident closed-mouth smile. Dark plum hair, big distinctive windswept sculpted messy locks swept to his left on top, broken fringe over forehead, short sides and nape.
> From left to right: (1) full body straight front (2) full body strict 90-degree left profile looking toward page left, one eye visible, shoulder and legs aligned in silhouette, near arm seen edge-on (3) full body square straight back (4) much enlarged straight frontal head-and-shoulders portrait, self-contained bust with both shoulder contours and entire hair inside margins. Three bodies exactly same scale, crowns level, boot soles level. No perspective, no drawings touch or get clipped. Relaxed symmetrical A stance, legs slightly apart, straight arms diagonally down 40 degrees from torso in front and back. Large meticulously drawn masculine bare hands, relaxed straight wrists, four individually separated slightly spread long fingers plus one distinct shorter opposable thumb per hand. Front palms turned slightly forward and inward toward thighs, back shows backs of hands. Exposed skin continuously from elbow to fingertips. Absolutely no gloves, jewelry, watch, bracelets, wraps, or tattoos.
> Identical costume throughout: cropped burnt-orange canvas work jacket open with short stand collar, thick tidy orange sleeve rolls just below elbows, plain charcoal crew neck tee tucked in, loose warm off-white cargo pants tapered to ankles, exactly one flap pocket per outer thigh, chunky dark teal high top boots laced in bright orange. Dark brown leather belt, simple rectangular steel buckle. Critical asymmetric gear: round wooden kite string spool with wound cream line on HIS RIGHT hip (page LEFT in front, page RIGHT in back), small khaki canvas flap pouch on HIS LEFT hip (page RIGHT in front, page LEFT in back). In the left-facing side view show only the near khaki pouch, reel hidden on far side. Keep seams, proportions, colors, hair and accessories consistent.

Then an edit made on that picture:

> Correct the four defective hands of the front and rear full-body figures in this 2.5:1 wide anime turnaround. Each currently has only FOUR digits. Redraw those hands from the wrist with FIVE clearly separated fingertips each. Add the missing little finger on each hand. Show four long, slender individually outlined fingers fanning down from four knuckles, plus a distinct short thumb projecting diagonally to the side. Front view show open palms facing us slightly, thumbs on the OUTSIDE edges away from the hips. Rear view shows backs of hands with fingernails. Keep the existing excellent profile hand with five digits. Widen the A pose a little by lifting arms farther out, leaving clear space between drawings. Keep all four drawings in frame, add a small grey margin all around. Preserve original character, proportions, haircut, palette, ink, clothing and exact equipment positions, alignment, side profile and large portrait. No writing.

An edit of that one, thrown away:

> Refine only the hands in this otherwise finished wide 2.5:1 character sheet. Preserve the accurate count of FIVE separate digits per hand, four fingers and a thumb. Relax the front figure's open palms into a 3/4 angle, turned halfway inward toward the thighs and partly forward to the viewer. Keep wrists straight in line with the forearms, fingers gently separated, fingertips pointing diagonally down and out. Show this same relaxed hand pose from behind on the rear drawing. Retain the exact left profile and the portrait. Preserve the A-pose arm angle, the margins, alignment, gear placement, colors, hair and all other design details precisely. No text.

And another edit of the second picture, which gave the final sheet:

> Final anatomy polish for this wide anime model sheet. Keep the same five distinct digits on each hand. In the front view rotate the open palms just 30 degrees inward toward the hips so the palms are still clearly visible but slightly foreshortened. Tilt each hand in line with the forearm, fingers extended diagonally down and away from the legs with small gaps, thumb separated on outer side. Match the back view with the corresponding backs of hands. No bent wrists. Maintain identical side view, design, belt accessories, head portrait, layout, scale and blank margins. Preserve fine clear linework. No lettering.
