# Boat Builder

One reference picture, one request, two builds. GPT-6.3 Astra in Codex first drew the picture: a realistic woman who builds wooden boats. Then two fresh Astra agents, both on xhigh, each turned it into a rigged game character in Blender. The hard parts are a realistic face, bare forearms and hands seen up close, and an apron that has to move with her legs.

One agent had no skill. The other used [Mesh Wizard](https://github.com/millZach/Mesh-Wizard), a skill that lists the faults game assets usually ship with and brings a ready-made head, hand and forearm. An earlier version of the skill was tried on [Canal Lamplighter](../canal-lamplighter/prompt.md), [Clock Repairman](../clock-repairman/prompt.md) and [Bog Monster](../bog-monster/prompt.md). Two builds of this boat builder with unfinished versions of the skill are not in this archive.

![The reference sheet](reference.png)

## The brief

Both runs got this text, apart from the folder name and one line. The run with the skill had this in place of the line about loading skills: "Use the Mesh Wizard skill in `<project>/mesh-wizard` for this: read its SKILL.md first and follow it. It is a newer draft of the installed mesh-wizard, so leave the installed copy alone. Load any other skill or guide you would normally load." Private paths and the machine name are replaced with placeholders.

> I want the woman, a boat builder, in `<project>/reference.png` as a playable character for my third-person game, made in Blender. The picture shows her from the front, left side and back plus a close-up of her head and shoulders. Match her face, hair, body, hands, clothes, gear, colours and proportions as closely as you can from every angle, and keep the realistic look. She has to run well in the game, so keep the final model light, and she has to be ready to animate, with a walk loop I can play. Her hands and forearms are bare and players will see them up close, so also add a second clip called Hands: both hands open wide, close into fists, point, then relax, holding each pose for about half a second.
>
> Put these in `<project>/final/`:
> - woman.glb: the finished game model with its textures, skeleton and both clips
> - woman.blend: the working file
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

| | No skill | With the skill |
|---|---|---|
| Triangles | 48,620 | 64,560 |
| Bones | 64 | 75 |
| GLB | 17.5 MB | 24.6 MB |
| Build time | 47 min | about 90 min |

- **The skill gave a better face.** It is closer to the picture, has no smears at the side, and can blink and open its mouth.
- **Wrists and hands hold up better with the skill.** They stay natural in the fist, the open hand, the point and the walk.
- **The apron only follows the leg in the build with the skill.** In the other one the knee goes straight through it.
- **The collar is better without the skill,** and neither build got the loose, curly hair right.
- **The skill took about twice as long** and made a heavier model.

This is one run per setup, so treat small gaps as luck. The remarks come from a separate agent that looked at both models from the same angles.

## The prompts behind the picture

Astra wrote these itself from a short description of the character.

### Generation 1

> Make one very wide landscape image at maximum native resolution, 2.4:1 aspect ratio. A production modeling reference sheet for a realistic modern third-person adventure game. Show the exact same original 35-year-old woman, a wooden boatbuilder in a small harbour yard, from four angles on one plain seamless light grey field. Photoreal AAA digital human, precise orthographic renders with tangible skin, cloth, wood and leather, uniform soft studio light, crisp focus everywhere, no hard shadows. Invent her, with no likeness to any real person or existing fictional character.
>
> One horizontal row. Left to right: (1) straight FRONT full body, (2) exact LEFT PROFILE full body, nose and boot toes pointing horizontally to the LEFT of the page, only one eye and one ear visible, (3) straight BACK full body, (4) much larger straight frontal head-and-shoulders portrait with the entire hair silhouette, ears and shoulder span in frame. Allocate more width to the two A-poses and portrait, less to the narrow side view. Leave a clear grey gap between every silhouette and comfortable grey margins on all edges. Three standing views exactly equal in scale, crowns level, boot soles on one shared baseline, completely visible head to toe. No perspective, no turn in head or torso, no overlap between views, no cropping at canvas edges. No writing, panels, lines, logos, weapons, scenery or extra objects.
>
> Natural adult anatomy, seven and a half heads tall, strong shoulders and forearms, relaxed upright stance with feet slightly apart. Front and back in the same open A-pose with straight relaxed arms angled 40 degrees OUT from vertical, hands well clear of hips. In profile her near arm projects down with a gentle forward angle so the hip pouch is readable. Both arms bare from elbow down. Give every hand meticulous anatomical detail, four individually separated slightly spread fingers of graduated lengths plus one clearly separate opposable thumb, natural knuckles and creases, short unpainted nails. Front palms angled partly forward and partly inward toward thighs. Absolutely bare hands and wrists, no accessories, gloves, rings, polish, tattoos or bandages.
>
> Medium brown skin, warm brown eyes, natural eyebrows, slightly broad nose, sparse freckles and faint laugh lines, calm friendly expression with a small closed-mouth smile, no makeup. Thick wavy dark brown hair drawn back behind exposed ears into ONE loose braid centered down her back, ending between the shoulder blades. A few loose short strands at the temples. Identical face and hair in all views.
>
> Faded brick-red work shirt, small collar buttoned all the way to the throat, thick neat sleeve rolls just ABOVE both elbows. Dark olive waxed canvas bib apron falls to the knees, single center front slit from hem to mid-thigh. Wide brown leather shoulder straps form an X on the back. Charcoal work trousers and worn brown lace-up leather ankle boots. Wide tan leather tool belt around waist on top of apron. Keep gear placement physically identical as she rotates. FRONT shows a wooden mallet head-up with handle hanging straight down through a loop on page LEFT (her right hip), and a small brown leather pouch holding two wood-handled chisels on page RIGHT (her left hip). LEFT PROFILE shows only the two-chisel pouch on the visible hip, mallet hidden on far side. BACK shows the two-chisel pouch on page LEFT and the mallet on page RIGHT. No duplicate tools. Match every garment, colour and construction detail across all four views.

### Generation 2 (edit of generation 1)

> Edit this exact four-view boatbuilder character reference sheet. Keep the same woman, face, expression, hair, braid, build, stance, intact proportions, skin colour, freckles, garments, colours, boots, belt, tool locations, exact left-facing profile, portrait, equal full-body scale, soft lighting, plain light grey background and horizontal layout. Retain the whole wide image at maximum native resolution with a little clear grey around every view. Nothing touches an edge. No text.
>
> Correct two modeling details only:
> 1. In the third full-body view, the straight BACK, close the erroneous rear slit of the olive apron. Give its back a continuous unbroken straight horizontal hem and solid canvas all the way down. Keep the single slit in the FRONT view only. Keep the mallet at picture right and two-chisel pouch at picture left in the rear view. In the front view keep mallet picture left and pouch picture right. In profile keep the two-chisel pouch on the visible hip.
> 2. Refine the bare hands with the anatomical precision of a life study. Make the thumbs clearly visible, splayed out away from the index fingers with a sliver of grey space between each thumb and index, including on the BACK view. In front and rear views show four separate long fingers per hand with natural staggered lengths PLUS one separate shorter thumb pointing diagonally OUT away from the body on the outermost side of each hand. Five distinct fingertips per hand. Front palms open a little toward the viewer while still angled inward, rear shows backs of hands with knuckles and short natural nails. Keep hands proportional, relaxed, with bare wrists and forearms, no accessories. Preserve the rest of the sheet exactly.

### Generation 3 (edit of generation 2)

> Make a precise revision of this wide orthographic boatbuilder sheet for a 3D character artist, at maximum native resolution. Keep the four separated views, full silhouettes, margins, aligned crowns and soles. Preserve this exact woman, her kind freckled face, natural detailed skin, individual hairs, braid, body, outfit and colours, crossed straps, lighting, angle of view and background. Keep the exact left-facing true side profile with only the pouch and two chisels visible. Keep the front mallet on page left and pouch on page right. Keep the back mallet on page right and pouch on page left. Keep the front slit and the continuous unbroken back hem.
>
> Refine just the A-pose in the front and back illustrations. Lift the arms a few degrees farther away from the torso, for about 40 degrees from vertical. Maintain comfortable grey gaps between the tips of the fingers and all neighbouring views and edges. Let the wrists follow the forearms in a straight, relaxed line. Rotate both front palms inward partway so they face diagonally toward the thighs and slightly forward, in a relaxed three-quarter view. Show the corresponding three-quarter backs of hands in the back view. Preserve the exceptionally clear count of FOUR slightly separated natural fingers plus ONE distinct thumb per hand, correct knuckles, relaxed short clean nails, visible thumb-index gap, and bare skin. Retain sharp photographic material detail. No lettering or added elements.

### Generation 4 (edit of generation 1)

> Retouch only the arms and hands in the two A-poses and the bottom of the BACK apron of this realistic woman boatbuilder reference. Preserve the high resolution photographic texture of skin, fabric, worn leather and wood. Leave the entire portrait and true left-facing profile unchanged, and keep the same scale and location of all four views, plain light grey margins and soft lighting. No lettering.
>
> In the third view, close up the stray slit in the BACK of the apron with matching plain dark olive waxed canvas, with a single continuous hem at the knees. Keep the center front slit on the first figure. Do not change the tool placement anywhere: front figure shows the wooden mallet picture left and two-chisel pouch picture right, profile shows pouch, back shows the pouch picture left and mallet picture right.
>
> For the front and rear views give her a relaxed symmetrical A-pose, arms about 40 degrees out from vertical and clear of the body. Leave room between views and keep every fingertip inside the frame. Straight natural wrists. Make the hands exceptionally clear for the artist modeling her. Front palms half open to the camera, angled toward her legs, with a clearly separate thumb angled outward and four gently spread fingers. In the back view show the corresponding backs of both hands with four slightly spread fingers and a distinct outward thumb. On each hand show all FIVE individual fingertips with small visible spaces between them including the gap between thumb and index. Realistic work-strong woman's hands with knuckles, natural creases, short unpainted nails, bare forearms and no accessories. Preserve all other details.
