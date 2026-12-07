# Claude Opus 5.5 — Build Notes

- **Prompt:** [`gauntlet-octopus-svg`](../../prompt.md)
- **Model:** `claude-opus-5-5`
- **Harness:** `claude-code`
- **Reasoning Effort:** `default`
- **Date:** `2026-11-18`

## Original Build / Review Notes

# Octopus on a unicycle, playing the accordion

Files: `octopus.svg` (207 KB, 1920x1080 viewBox, SMIL only), `octopus.png` (t = 0 s), `octopus.mp4` (two 8 s loops, 1920x1080, 60 fps, H.264 yuv420p, silent AAC, faststart).

## Style, and why

- **Setting: a boardwalk at sunset.** A violet-to-gold sky, a low sun sinking into a violet sea, a pier with a turning Ferris wheel in silhouette, string lights and lamp posts on the railing. The sunset sets the palette: warm light from the right and behind, cool violet shadows.
- **Look: modern editorial cartoon.** A warm plum ink line (#3a1230, not black) at 4 to 5 px on the main forms and thinner on the details, flat colour fields, and soft shading on top. The octopus and its arms get their roundness from an SVG lighting filter (diffuse and specular light on the blurred silhouette, with the light at the upper right where the sun is), so every arm reads as a soft tube without hand-painted shading on each keyframe.
- **Colour: complementaries on purpose.** A coral octopus on a violet sky, a teal pearl accordion with gold trim and cream bellows against the coral, and a sunny yellow unicycle frame against the violet sea, so every prop separates from the character.
- **Character.** Gold eyes with horizontal bar pupils (true to a real octopus), a happy squint, brows that bounce on the beat, an open grin and blushing cheeks. It blinks twice in the loop, once a double blink, and its pupils look around.

## How it is built

- The drawing is hand-written markup in `src/octopus.template.svg`. A small helper (`tools/build.py`) computes the numbers that are too tedious to type: the tentacle outlines for each keyframe and the sucker lines. It writes them into the template to make `octopus.svg`. There is no JavaScript, no raster, no font and no external reference in the SVG.
- **Loop: 8 s.** The wheel turns twice per loop. Ground speed is locked to the tyre: 2 x 2 x pi x 150 px = 1884.96 px per loop, and the plank pattern tile (376.99 px) divides that exactly. The railing moves at 0.7x for parallax, in a tile that also divides its distance. Every other animation has a period that divides 8 s (8, 4, 2.666667, 2, 1, 0.8 s).
- **Unicycle.** The cranks are fixed to the hub at 180 degrees apart, as on a real unicycle. Each pedal counter-rotates inside its crank, so it stays level. The tyre touches the boards at y = 955. The near crank and pedal sit in front of the fork, and the far ones behind the wheel.
- **Pedal arms.** Inverse kinematics: a cubic curve from the arm root to the pedal, with a forward knee bend. Its length is the straight distance plus constant slack, like a muscular arm shortening, sampled at 24 crank angles per turn and morphed with SMIL. The tip lies along the pedal and is fixed to the pedal's frame, so it never rotates with the crank.
- **Accordion.** The bellows scale about their centre with non-scaling fold lines, and both boxes slide out and in. The two playing arms morph between an open pose and a closed pose with the same spline timing as the boxes, so the grip never slips.
- **Free arms.** Forward-kinematic chains with a travelling sine wave, where each segment lags the one before it. That gives follow-through, with the tip trailing the base. Each arm has its own period and phase (2 s wave, 2.67 s balance, 4 s trailing).
- **Arm count.** Two on the accordion (keyboard end, and through the bass strap), two on the pedals, one wrapped round the seat post, one waving high, one balancing out front and one trailing behind.
- **Suckers.** A dashed round-cap stroke along a line offset to one side of each arm, with three bands that shrink toward the tip. They follow the arm's shape automatically.
- **Shadow.** A sheared, flattened copy of the whole animated rider, flood-filled, so the cast shadow moves with the pedalling.

## Checks run

- Rendered stills at 0, 0.5, 1, 1.5, ... 7 s, and at blink times, over three rounds of fixes (`renders/r1`, `r2`, `r2b`, `r3`). The fixes:
  1. The pedal arms looped into huge S-bends at the top of the stroke. Rebuilt them with constant-slack IK and a forward knee.
  2. Rebuilt the seat-post grip as a real wrap, with the front crossing clipped over the post and the back crossing behind it. Gave the waving arm a bigger wave.
  3. Notes were floating across the face, so they now start at the bass box and rise away. Added a happy squint and a bigger grin, and gave the rider a stronger balance lean.
- Loop seam: the t = 0 and t = 8 s frames differ only by sub-pixel anti-aliasing (max channel difference 27 on 64 pixels, at the notes).
- No skating: the boards move 24 px between t = 0 and t = 0.1 s, measured by cross-correlation. The tyre's rim speed predicts 23.56 px.
- Chromium loads the SVG with no console errors.

## What was hardest

Making the pedal arms look like legs. The first version kept a fixed arm length, so the arm had to fold into a big S whenever the pedal came up. Letting the arm shorten, with a fixed forward knee direction and an end tangent fixed to the pedal, made it read as pedalling. A close second was keeping both accordion arms locked to the moving boxes. The fix was to give the arm morph and the box translation identical keyTimes and keySplines.

## Known issues

- The wrap round the seat post is small at this scale (the post is 20 px wide). It reads as a grip, but it is busy where the two pedal-arm roots pass in front of it.
- The cast shadow is an affine projection of the rider, so it is only approximately right in perspective.
- The arm morphs interpolate linearly between keyframes (24 per crank turn). The pedal-arm tip can drift up to about 0.6 px off the true pedal circle between keys, which is not visible.
- The accordion is drawn with a cartoonist's licence: both the piano keys and the bass buttons face the viewer, so you can see both sides at once.
- The tools need `tools/node_modules` (puppeteer-core, installed into the folder) and the system Chromium.
