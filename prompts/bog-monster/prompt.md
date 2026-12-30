# Bog Monster

One reference picture, one request, two builds. GPT-6.3 Astra in Codex first drew the picture: an original four-eyed swamp creature with bark plates, moss and mushrooms. Then two fresh Astra agents, both on xhigh, each turned it into a rigged game character in Blender. The hard parts are its clawed hands, the layers of bark and moss, and a roar and a swipe that have to hold up close.

One agent had no skill. The other could load a Blender checklist skill that lists the faults game assets usually ship with and brings a ready-made hand. It was grown on the [Kite Flyer](../kite-flyer/prompt.md) test. The same test was run on three characters: [Canal Lamplighter](../canal-lamplighter/prompt.md), [Clock Repairman](../clock-repairman/prompt.md) and [Bog Monster](../bog-monster/prompt.md).

![The reference sheet](reference.png)

## The brief

Both runs got this text. Only the folder name changed. Private paths and the machine name are replaced with placeholders.

> I want the bog monster in `<project>/reference.png` as an enemy for my third-person game, made in Blender. The picture shows it from the front, left side and back plus a close-up of its head and shoulders. Match its head, body, hands, feet, tail, details, colours and proportions as closely as you can from every angle, and keep the painted, semi-realistic fantasy look. It has to run well in the game, so keep the final model light, and it has to be ready to animate, with a walk loop I can play. Players will fight it up close, so also add a second clip called Attack: it rears back and spreads its claws, opens its jaws wide in a roar, swipes with one hand and closes the other into a fist, then settles back into a relaxed stance.
>
> Put these in `<project>/final/`:
> - bog.glb: the finished game model with its textures, skeleton and both clips
> - bog.blend: the working file
> - notes.md: a short note on how it was made, the final triangle count, the frame of each pose in the Attack clip and any faults you know about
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
| Triangles | 47,704 | 44,616 |
| Bones | 63 | 78 |
| GLB | 15.3 MB | 12.8 MB |
| Build time | 30 min | 78 min |

- **This one is a split.** The skill gave better open hands, teeth and mushrooms. The build without it has better colour, bark plates and fist.
- **The skill took more than twice as long here** and did not clearly win. Its ready-made hand is a human one, so a creature gets less out of it.

This is one run per setup, so treat small gaps as luck. The remarks come from a separate agent that looked at both models from the same angles.

## The prompts behind the picture

Astra wrote these itself from a short description of the character.

### Generation 1 (original)

> Make a single ultra-wide landscape 3:1 creature turnaround painting at maximum native resolution, ideally 3840 × 1280. Production model sheet for a 3D sculptor. Four separate silhouettes arranged horizontally on seamless plain light neutral gray with a safe margin all around. Fill the width. No captions, lettering, dividing lines, swatches, logos, scenery, or border. Even neutral studio light, almost no cast shadows. Fine semi-realistic fantasy game painting with excellent anatomy and specific material rendering, clean edges without ink outlines. One wholly original species, a bipedal ambush hunter that heaves itself out of peat. Invent a distinctive silhouette independent of any franchise.
>
> Render the SAME individual four times. Left to right:
> 1. Straight FRONT full figure looking directly at us. On the viewer's RIGHT shoulder only, a single tight group of exactly FIVE small burnt-orange shelf mushrooms, distinct fan-shaped caps arranged two above three. On viewer's LEFT pectoral a single long pale diagonal healed scar.
> 2. Full figure exact 90-degree LEFT PROFILE facing the left edge of the sheet. Camera sees its anatomical left flank square on, strictly side-on nose, shoulder, hip and foot. Orange shelves on the visible shoulder. Scar hidden. Show the ENTIRE heavy tapering tail extending behind to the right, tip clear of next figure. Show its dorsal fin count clearly in silhouette.
> 3. Full figure straight BACK, facing directly away. The five orange shelves are now on the viewer's LEFT shoulder only. No scar visible. Its tail descends down the midline, curving gently aside at the tip. Show all nine fins.
> 4. A large isolated three-quarter front portrait, head and both shoulders only, at roughly THREE TIMES the head scale of the bodies. Snout angled a little toward picture left, both eye pairs readable. Orange shelves on viewer's RIGHT shoulder only, scar on viewer's LEFT chest. Finish the bust with a soft painted lower edge inside the frame. Leave background around all sides of the bust, horns and shoulders intact.
>
> Orthographic cameras, no perspective. Keep three bodies rigorously aligned at the same size with level crowns and common foot baseline. Never touch or overlap adjacent views. Relaxed A pose, powerful arms angled down well clear of the trunk and thighs, hands below the knees, big fingers gently splayed with clear air between each. Each hand has exactly FOUR digits total (three thick fingers and one opposed thumb) with short blunt charcoal claws. Show pale palms in front. Each foot has THREE forward clawed toes. Legs apart.
>
> 2.6 m tall, hunched, massive shoulder girdle, deep heavy chest pinching to narrow waist, strong digitigrade legs with raised heels and backward projecting hocks. Tail as long as legs with a broad muscular root. Short thick neck carries a long low flattened wedge of a head with a shovel-like prow, broad closed jaws, a broken seam of uneven exposed ivory teeth along closed lips. Exactly FOUR small glowing butter-yellow eyes arranged as two separate close-set beads on each side beneath a single overhanging brow ridge per side. Two eyes visible in profile, four in front. Earless. Exactly two stubby swept-back horns resembling snapped driftwood, one at each temple.
>
> Deep dark olive wet pebbled hide and peat-brown ridged bark-like armor plates on shoulders, forearms and shins; light smooth khaki throat, belly and palms. Pelvis fully sealed in smooth overlapping hide plates, no exposed anatomy. One single midline row of exactly NINE separated flat bony fins like worn broad blades, tallest between shoulders, grading smaller toward the tail: one at nape, three over upper back, three along lower back to rump, two on first half of tail. Smooth tail beyond the ninth. Dark green wet moss trails in hanging strands from shoulders and elbows. Distinguish glistening hide from dry fibrous bark, pale weathered horns, satin teeth, soft moss and orange fungus. Consistent colors, silhouette and markings in every view. No extra spikes, equipment, clothes, weapons, blood or gore.

### Generation 2 (edit of 1)

> Edit this exact panoramic creature sheet in place. Keep the 3:1 layout, the whole creature design, the scale of all four views, all the light grey margins, and the precise rendering. Please correct these local details:
>
> 1. FIRST full body at the far left: horizontally mirror only this first figure's markings. Erase the orange mushrooms from the shoulder near the left picture border; paint the orange mushroom cluster on its OTHER shoulder, the one beside the profile's nose. Erase the pale diagonal scar from that side and put it across the opposite pectoral, toward the left picture border. In the front view the scar must be to the LEFT of the head centerline and the orange mushrooms to the RIGHT.
> 2. LAST large portrait: keep the head angle and eyes exactly. Move the orange fungus to the shoulder nearest the far RIGHT edge of the canvas. Remove all orange from the shoulder next to the back view and move the pale scar onto that side of its chest, toward the LEFT of the portrait. Do not mirror the head.
> 3. Keep the fungus where it is on the profile and the back views. Make the cluster in each view show FIVE individual small orange shelf caps. Arrange them like the five dots of a die, with two at the top, one central, and two at the bottom. This is a single cluster, belonging to only ONE shoulder on each figure.
> 4. The hands currently appear to have only two fingers beside the thumb. Give both hands on the front and back figures one ADDITIONAL thick outward finger each. Fan them open so we clearly count three separated downward fingertips PLUS the thumb per hand. FOUR blunt dark claw tips total per hand. The back view should show the darker backs of the hands with knuckles and the same four splayed digits. Show the three fingers and a partly visible thumb on the near hand in profile.
>
> Preserve all other details. Especially preserve the nine individual bony dorsal blades in the side view, the three front toes per foot, the four eyes in front and portrait and two eyes in strict left profile, the two short wood horns, the olive wet hide, dark bark, moss, mouth shape, overall pose, complete unobstructed tail and the separate silhouettes. Keep the entire image uncropped, no text or guides. Highest available resolution.

### Generation 3 (edit of 2)

> Precision retouch of the supplied panoramic model sheet. This is the approved design. Preserve its framing, character, colors, poses, size, details and positions. Make only the following tiny corrections, keeping the rest unchanged.
>
> The large head portrait on the far right has the correct five orange shelf mushrooms. Keep that portrait absolutely unchanged. Match its five-cap pattern on each of the three smaller full figures. Each current small cluster has an extra topmost mushroom. Remove just that single highest orange cap on each of the three full figures and restore the brown bark under it. The five remaining orange caps must read clearly as two above, one centered, two below, exactly like the portrait. Keep them on their current shoulders: screen-right in first figure, visible near shoulder in profile, screen-left in back view. Keep both pale scars exactly where they are.
>
> On the second figure only, the strict left-facing profile, show the opposable thumb peeking leftward from behind the hand near the top of its three hanging fingers. Keep all three downward fingers unchanged. Show a little of the far third toe beside the two visible claws without angling the body. On the straight rear view, give the very small final fin on the tail just below the eight obvious chevrons enough light to read as a ninth distinct small bone chevron.
>
> All other anatomy and surfaces must stay as in the source. Keep the beautiful four digits per hand and three toes per foot in the front view. Preserve four golden eyes, two horns, nine blades along the profile, all of the tail and all outer margins. Keep the natural detailed painted texture. No other changes. Output whole 3:1 sheet at largest available size, no cropping and no text.

### Generation 4 (edit of 3, selected)

> Use the attached painting as the final approved creature turnaround. Make a very small localized adjustment to the SECOND figure ONLY (the one in strict left-facing side view). Keep the first, third and fourth views exactly as provided. Do not repaint other regions.
>
> On the side view, please make three individual dark toenails readable on the single visible foot. Fan its three toes slightly with different toe lengths so the shortest claw peeks out beside the other two. Do not rotate the leg or camera. Preserve the long sole and high hock. Keep the profile's nine fins absolutely unchanged, but shorten just the smooth outermost tip of the tail very slightly, by approximately one hand width, to bring its length closer to that of the bent leg. Keep the same thick taper and elegant downward curve and the entire tip in view.
>
> Keep all four figures in their exact existing positions with separate silhouettes. Preserve the fine wet hide texture, moss, subtle bark grain, facial details, four digits per visible hand, five orange caps on each correct shoulder, scars, eyes and horns, nine back plates, colors and existing light background. Keep the fully uncropped panoramic 3:1 sheet, maximum resolution. No words, guides, or new elements.
