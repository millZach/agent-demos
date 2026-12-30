# Canal Lamplighter

One reference picture, one request, two builds. GPT-6.3 Astra in Codex first drew the picture: an original anime woman who lights the lamps of a canal city. Then two fresh Astra agents, both on xhigh, each turned it into a rigged game character in Blender. The hard parts are her bare hands, her ponytail and a split coat that has to move with her legs.

One agent had no skill. The other could load a Blender checklist skill that lists the faults game assets usually ship with and brings a ready-made hand. It was grown on the [Kite Flyer](../kite-flyer/prompt.md) test. The same test was run on three characters: [Canal Lamplighter](../canal-lamplighter/prompt.md), [Clock Repairman](../clock-repairman/prompt.md) and [Bog Monster](../bog-monster/prompt.md).

![The reference sheet](reference.png)

## The brief

Both runs got this text. Only the folder name changed. Private paths and the machine name are replaced with placeholders.

> I want the anime lamplighter in `<project>/reference.png` as a playable character for my third-person game, made in Blender. The picture shows her from the front, left side and back plus a close-up of her head and shoulders. Match her face, hair, body, hands, clothes, gear, colours and proportions as closely as you can from every angle, and keep the clean anime look. She has to run well in the game, so keep the final model light, and she has to be ready to animate, with a walk loop I can play. Her hands and forearms are bare and players will see them up close, so also add a second clip called Hands: both hands open wide, close into fists, point, then relax, holding each pose for about half a second.
>
> Put these in `<project>/final/`:
> - lamp.glb: the finished game model with its textures, skeleton and both clips
> - lamp.blend: the working file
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
| Triangles | 42,984 | 67,964, of which 30,512 are ink outlines |
| Bones | 64 | 74 |
| GLB | 2.4 MB | 3.1 MB |
| Build time | 32 min | 51 min |

- **The skill gave better hands.** Without it the fingers are plain tubes and the thumb hovers over the fist.
- **The coat only follows the leg in the build with the skill.** In the other one a deep bend puts the leg straight through the cloth.
- **The ink outlines nearly double the triangle count.** Without them the build with the skill would be the lighter one, at 37,452 triangles.

This is one run per setup, so treat small gaps as luck. The remarks come from a separate agent that looked at both models from the same angles.

## The prompts behind the picture

Astra wrote these itself from a short description of the character.

### Generation 1 (original)

> Create one high-resolution, very wide landscape 2.4:1 anime character production model sheet for a 3D game artist. Use the largest native canvas available. Draw an original woman aged 26 who lights the night market lamps in a canal city, unrelated to any existing character or real person. Professional Japanese animation linework, vivid restrained colors, clean two-tone cel shadows, soft even studio light on solid pale neutral grey. No texture, scenery, cast shadows, frames, labels, text, logos or weapons.
>
> Exactly four separate drawings in ONE horizontal row. Left to right: (1) full body facing directly forward, (2) full body in strict left-facing 90-degree side elevation, only one eye, nose and boots pointing exactly toward the left edge of the page, (3) full body facing directly away, (4) a much larger isolated straight-on front portrait from crown through both shoulders. Show the entire portrait including the hair and the full width of both shoulders with a clean bust termination. Generous clear gaps between all silhouettes, light grey margin around everything. Orthographic, zero perspective. Match the three full bodies precisely in height, crown line, elbow, waist and knee levels and sole baseline. Keep every fingertip and boot inside the canvas.
>
> Same lively adult woman, upright with natural seven-head-tall proportions, relaxed symmetrical A-pose with legs a little apart, arms angled out 40 degrees from vertical, straight relaxed wrists, hands clear of clothing. Beautifully drawn bare forearms and slender bare adult woman's hands, each with exactly four distinctly separated fingers of graded lengths and one opposing thumb, slight spread, natural joints. Front palms face the thighs and slightly toward the viewer, thumbs outward. Back view shows backs of hands. Profile near arm hangs slightly forward to leave the hip gear readable. Show bare skin continuously from rolled sleeves to fingertips. No gloves, rings, wrist items, tattoos, nail color or hand accessories.
>
> Warm curious expression, large leaf-green eyes, small closed smile. Copper-red hair with a full airy fringe and one long tapered lock in front of each ear. A plain dark blue ribbon ties a high ponytail of big sculptural curved anime locks falling to between the shoulder blades. Match hair construction, fringe and face in all views.
>
> Practical fully closed midnight-blue knee-length wrap coat dress with a short upright collar, diagonal overlapping front, slim pale-gold piping on every hem and around the high side slits from hip down on BOTH sides. Thick neat rolled cuffs ending just below elbows. Loose charcoal grey trousers tucked into mid-calf brown leather lace-up boots. Wide rust-red fabric waist sash tied in a compact flat knot on HER LEFT hip, short brown leather cylindrical tool roll strapped horizontally immediately behind that knot. One small round brass lantern with luminous amber glass suspended at HER RIGHT hip. Strict turnaround continuity: FRONT lantern on picture LEFT, knot and roll on picture RIGHT. LEFT-FACING PROFILE shows the knot and roll on the near hip, lantern hidden on far side. BACK lantern on picture RIGHT, leather roll and knot on picture LEFT. No duplicate gear. Preserve all seams, proportions, palette, placement and design as if rotating one model.

### Generation 2 (edit of 1)

> Correct this anime model sheet for use as a 3D modeling reference. Preserve this exact adult heroine, her features, copper fringe and ponytail, ribbon, outfit, gear, cel shading, pale grey field and the same four drawings in the same order. Keep the exact left-facing profile and the same height alignment. Maintain the lantern at viewer left in the front drawing and viewer right in the back, with the knot and tool roll opposite, and only knot and roll in profile. Keep clear space around every drawing including above the hair and beneath the feet. Use maximum resolution in wide landscape format.
>
> The important repair is anatomical. Redraw the front and back arms in a more open relaxed A-pose, roughly 40 degrees away from vertical on each side and long enough to be anatomically natural. Make room by spacing the drawings apart. Give the hands special care and enough size to read clearly at this scale. On the FIRST figure, show the palms angled partly FORWARD. The separated short thumb belongs on the OUTSIDE edge of each hand, farthest from her hips, so the viewer-left thumb points left and the viewer-right thumb points right. Draw each delicate bare hand with a proper palm, one distinct thumb PLUS FOUR individually outlined slender fingers, in order index, middle, ring, little. Give each of the four fingers its own distinct rounded tip and leave a thin sliver of visible background between each finger. Nothing fused or doubled. On the THIRD figure show the backs of those same hands with the same five clearly separated digits each. Keep a delicate five-digit hand on the profile. Keep the forearms and hands completely bare with no adornments.
>
> Also raise the top of the narrow gold-edged side slits to begin up at the hip just below the gear, exposing the loose dark trousers through each slit. Keep the hem at knee level, with slim gold edging. Preserve the clean closed wrap front. Leave the large front portrait intact, with a little more margin around it. No writing, symbols, borders or additional drawings.

### Generation 3 (edit of 2, discarded)

> Polish this exact turnaround sheet. The character, artwork, four views, size, spacing, alignment, silhouettes, face, clothing, gear locations and colors are already correct. Preserve them. Edit only the bare hands, with the precision of a senior anime anatomy artist.
>
> In the leftmost front view, ease BOTH palms inward toward the thighs halfway, keeping them slightly visible from the front in a relaxed three-quarter view. Let the delicate wrists flow naturally along the line of the forearms with no sharp bend at the wrist. Relax the thumbs, keeping them on the outer side of the palms, pointing diagonally down. Keep four long, slim, individually separated fingers plus a separate shorter thumb on each hand, all five distinct tips clearly visible, gently fanned with natural differences in finger length. Avoid a flat, stiff, open-handed presentation. In the left-facing side view, give the near hand a clearer, gently forward-pointing thumb and a tiny gap between each of the four slightly spread fingers. Preserve the exact 90-degree side projection. In the back view retain the five distinct digits and elegant hand silhouettes. Bare skin from elbows to fingertips with no jewelry, nail color, hand coverings or markings. Keep everything else exactly the same, including the empty light-grey background, with no text or added details. Render the wide landscape image at the highest available native resolution.

### Generation 4 (edit of 2, selected)

> Use this image as the exact drawing to retouch. Make a very subtle hand anatomy refinement. Keep the symmetrical open A pose in front and back, arms extending diagonally outward at 40 degrees from vertical as shown. Lock shoulders, elbows, wrists and fingertips in place. In the front view, keep both palms visible but show them at a gentle oblique angle toward her thighs, with softer palm creases, less extended thumbs and a little less tension in the fingers. Keep all five digits distinctly separated, thumb at the outer edge as shown and four graceful fingers in a shallow fan. Preserve the back view exactly. In the side view only, separate the four fingers slightly, and make the short thumb projecting toward the left of the picture more clearly readable. The near hand should have five distinct tips. Preserve the bare skin from rolled sleeves to fingers, no adornments. Make no other changes. Preserve this exact wide landscape composition with all four separate drawings, full height figures on one baseline, strict side view, gear locations, face and bust, clean cel shading, light grey margins and no text. Highest native resolution.
