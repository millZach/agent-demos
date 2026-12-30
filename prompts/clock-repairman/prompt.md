# Clock Repairman

One reference picture, one request, two builds. GPT-6.3 Astra in Codex first drew the picture: an original anime man who repairs clock towers. Then two fresh Astra agents, both on xhigh, each turned it into a rigged game character in Blender. The hard parts are his bare forearms and hands, and the tools that hang off his belt.

One agent had no skill. The other could load a Blender checklist skill that lists the faults game assets usually ship with and brings a ready-made hand. It was grown on the [Kite Flyer](../kite-flyer/prompt.md) test. The same test was run on three characters: [Canal Lamplighter](../canal-lamplighter/prompt.md), [Clock Repairman](../clock-repairman/prompt.md) and [Bog Monster](../bog-monster/prompt.md).

![The reference sheet](reference.png)

## The brief

Both runs got this text. Only the folder name changed. Private paths and the machine name are replaced with placeholders.

> I want the anime clock repairman in `<project>/reference.png` as a playable character for my third-person game, made in Blender. The picture shows him from the front, left side and back plus a close-up of his head and shoulders. Match his face, hair, body, hands, clothes, gear, colours and proportions as closely as you can from every angle, and keep the clean anime look. He has to run well in the game, so keep the final model light, and he has to be ready to animate, with a walk loop I can play. His hands and forearms are bare and players will see them up close, so also add a second clip called Hands: both hands open wide, close into fists, point, then relax, holding each pose for about half a second.
>
> Put these in `<project>/final/`:
> - clock.glb: the finished game model with its textures, skeleton and both clips
> - clock.blend: the working file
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
| Triangles | 39,834 | 57,660, of which 26,756 are ink outlines |
| Bones | 55 | 68 |
| GLB | 2.7 MB | 3.1 MB |
| Build time | 34 min | 56 min |

- **The skill gave more natural hands and a closer face.** The other build is still a good likeness.
- **Without the skill the tools were counted twice.** The drawing shows the same spanner from the front and from the back, and that build made two.
- **The ink outlines nearly double the triangle count.** Without them the build with the skill would be the lighter one, at 30,904 triangles.

This is one run per setup, so treat small gaps as luck. The remarks come from a separate agent that looked at both models from the same angles.

## The prompts behind the picture

Astra wrote these itself from a short description of the character.

### Generation 1 — original

> Make one finished wide landscape anime character model sheet for a 3D artist. Use the maximum native resolution, extra-wide 2.25:1 composition, 3840 pixels wide if possible. A single uniform very light neutral grey field, no typography or marks at all. Exactly FOUR separate drawings arranged horizontally, plenty of grey breathing room between all silhouettes and around every edge. From left to right:
> 1. Full body perfectly straight front, eyes forward.
> 2. Full body true 90 degree LEFT side elevation facing to the LEFT of the page. One eye, one ear, only one shoulder silhouette, hips stacked, feet aligned in profile, nose and both boot toes pointing exactly left. His left side faces the viewer. His near arm rests slightly forward of the pouches so fingers show clearly.
> 3. Full body square straight BACK view.
> 4. One substantially enlarged, straight-on head-and-shoulders portrait of the same man. A self-contained bust ending cleanly below the collar with complete shoulder contours and grey space on every side, centered vertically at the right. Keep it clear of the back-view fingertips.
> The three complete bodies are orthographic, identical height, crowns level and soles on a common baseline, filling 90 percent of sheet height. Zero perspective. Front and rear show the same relaxed symmetrical A-pose, legs a little apart, arms extended down and out 40 degrees away from the sides, hands well away from belt and legs. Big expertly drawn bare masculine hands with articulated knuckles, a separate thumb and exactly four distinct fingers of graduated lengths per hand. Fingers straight, relaxed, lightly splayed with slivers of grey between tips. Front palms face the thighs and partly forward. Completely bare skin from rolled sleeves to fingertips, clean uninterrupted forearms and wrists. No gloves, cuffs at wrists, jewelry, wraps, tattoos or markings.
> Design an original anime adventure hero, a mountain city's clock tower climber and repairman. Unique fictional face and silhouette, no resemblance to existing characters or real people. He is a man of 28, tall solid athletic physique, seven heads tall, powerful forearms, broad shoulders and mature strong jaw. Calm, wry, slightly tired steel-blue eyes under straight ash-blond brows, mouth closed with just one corner lifted. Ash-blond hair, close-clipped at sides and nape with a longer swept-back top in a few broad sculpted anime locks, two loose strands falling over the forehead. Round brass-rimmed goggles with dark lenses rest up on his hair, thin black strap around the back. Match the portrait precisely to the smaller heads.
> Cream soft open collar button-up shirt with thick tidy rolled sleeve folds just below the elbows. Fitted forest-green waistcoat fully fastened with precisely FOUR small brass buttons in a single row. Two narrow tan leather shoulder braces running vertically in front, crossing in a simple X on the green back. Dark brown straight work trousers with one darker stitched leather patch centered on each kneecap. Heavy black ankle boots, brass toe caps. Tan leather tool belt. Keep the equipment attached to the SAME anatomical hip as he turns:
> FRONT drawing: one large steel open-end spanner hanging vertically in a leather loop on image LEFT (his right), and two small closed flap pouches side by side on image RIGHT (his left). Rope behind him.
> LEFT-FACING SIDE drawing: show the two closed leather pouches on the visible hip, pale rope behind the belt at the rear of his silhouette, spanner hidden on far side.
> BACK drawing: two pouches on image LEFT, the steel spanner on image RIGHT, a tidy compact coil of thin pale rope clipped at center back of belt. Plain back knees, black heels.
> Crisp refined hand-inked contours, clean cel-shaded anime colors and simple flat shapes of shadow with soft even studio lighting. High legibility for modeling, economical detail, same palette, garment construction, hair and proportions throughout. No cast shadows, gradients, dividers, text, labels, logos, weapons, scenery, additional drawings, overlapping views or clipped edges.

### Generation 2 — pose correction

> Edit this anime model sheet for the 3D artist. Keep this man's identity, expression, drawing style, colors, hair, brass goggles, clothing construction, four buttons, knees, boots, exactly correct gear sides, left-facing exact profile and enlarged portrait. Preserve the plain grey field and separate views. Refine the modeling pose and hand anatomy:
> In the first and third drawings, swing both arms farther OUT diagonally, a clear relaxed A-pose at 40 degrees from vertical. Straight relaxed elbows and wrists, hands spreading out far from the hips on the diagonals, with fingertips level with his upper thighs. Make room by widening the canvas if necessary and keep generous grey gaps between all four drawings and every edge.
> IMPORTANT: Turn BOTH hands over in both the front and back drawings. The FIRST, front-facing drawing should show the PALMS, with thumb pads and a few palm creases visible, palms angled a little inward and forward. His thumbs are the OUTERMOST digits nearest the page margins of his own silhouette, little fingers nearest the thighs. The THIRD, rear-facing drawing should show the BACKS of hands with knuckles and fingernails, thumbs again outermost. Draw each large male hand beautifully, with precisely four slightly fanned, clearly separate, naturally tapered fingers of varying lengths plus one shorter opposable thumb. In profile retain the near hand with thumb facing left. No accessories on hands, wrists or forearms.
> Keep all three full-length drawings exactly equal in height, tops and soles aligned, adult solid athletic build. Slightly enlarge all three small heads to approach seven-and-a-half heads tall. Keep the portrait unaltered. Front has wrench on picture left and two pouches on picture right. Profile has two pouches visible and rope at rear. Back has two pouches on picture left, coil centered, wrench on picture right. No text, lines, additional objects, touching drawings, overlaps or crops. Largest available native resolution, wide panoramic layout.

### Generation 3 — final reference

> Refine this exact character sheet in place. Preserve all four drawings, the visual identity and the crisp cel animation finish. Give the three full-body views slightly larger heads, a 12 percent increase in head size relative to body, to make this solid, mature athletic man about seven heads tall. Preserve their equal heights, aligned crowns and aligned soles, the precise left-facing profile, the generous gaps, the 40 degree A-pose, and the existing big separate portrait.
> Refine the five visible bare hands for animation modeling. Keep exactly four fingers and one thumb on each hand, with natural taper and slight bends at the joints, broad sturdy palms and substantial fingers. In the side view, leave a sliver of space between all four fingertips so that each reads separately against his brown trousers. On the front view subtly rotate each open palm partway toward its own thigh so it feels relaxed instead of fully supinated, keeping the palms partly visible, thumbs outermost, all five digits distinct. Match that rotation on the back view. Keep wrists bare.
> Keep everything else intact. Same ash-blond undercut and goggles, steel blue eyes, cream shirt, forest waistcoat with four brass buttons, crossed tan braces, knee patches and toe caps. Preserve the correct equipment placement exactly as drawn, with two pouches on his anatomical left side, one steel spanner on his right, coil at the back. Uniform light grey with no marks, shadows on the ground, text or border. Wide landscape, maximum native detail, every silhouette fully inside the frame.

### Generation 4 — discarded wrist rotation

> Make a very local correction to this finished animation turnaround sheet. Keep every detail of the sheet, including the enlarged portrait and all other parts of the design, position and spacing, identical. Change only the wrist rotation and hands in the first (front) and third (rear) drawings. Imagine this man casually relaxing his hands in the same modeling A-pose. The front drawing currently has palms turned fully toward us. Rotate each forearm so its palm faces diagonally IN toward its own thigh and only partly toward the viewer, halfway between the full palm and the edge of the hand. We should still see the thumb pads and part of the palm, in a gentle three-quarter view of each hand. Give some breathing room between each thumb and index finger. Four distinct relaxed fingers of graduated lengths and one opposable thumb on each hand. Mirror the anatomical change in the rear drawing, where we see three-quarter backs of his hands. Articulate the knuckles naturally, clean well-separated digits, no abrupt bends at the wrists, bare skin all the way up to the rolled sleeves. Preserve the exact side view, head scale, angle of arms, clothing, gear sides, face, rendering style, proportions and palette. Leave all four silhouettes complete on light grey with empty margins, maximum resolution wide landscape, no text.
