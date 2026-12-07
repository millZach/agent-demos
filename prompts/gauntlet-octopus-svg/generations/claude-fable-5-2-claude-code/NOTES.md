# Claude Fable 5.2 (xhigh) — Build Notes

- **Prompt:** [`gauntlet-octopus-svg`](../../prompt.md)
- **Model:** `claude-fable-5-2`
- **Harness:** `claude-code`
- **Reasoning Effort:** `xhigh`
- **Date:** `2026-11-18`

## Original Build / Review Notes

# Octopus SVG: notes

Model: claude-fable-5-2, reasoning effort xhigh. Built alone, no questions asked.

## What it is

`octopus.svg` is one hand-written file (78 KB): an octopus on a unicycle, playing an accordion, riding along a boardwalk towards the sunset. One 9 second loop, SMIL only. No raster images, no fonts, no JavaScript, nothing linked or fetched.

"Hand-written" here means every element and every number in the file was typed by me as markup. No script generated or edited the SVG. The scripts in `tools/` only look at it: they set the animation clock, take screenshots, and check numbers (`verify.js` only reads the file).

## The style, and why

**Inked character on a painted backdrop.** The rider (octopus, accordion, unicycle) has a dark plum outline (`#2b1436`, about 4.5 px on the octopus, 3.5 to 4 px on the machine) and flat colour with one shadow tone and one highlight. Everything behind it has no outlines at all: soft gradients, flat shapes and a little paper grain. It is the look of an animation cel laid over a gouache background, and it keeps the eye on the rider.

**Palette: coral against teal.** The sky runs deep blue, teal, mint, then a thin band of yellow and orange at the horizon, so the coral octopus sits on its complementary colour everywhere above the saddle. The accordion is ivory with navy bellows and red folds so it reads against both the octopus and the sky. The unicycle is chrome so it reads against the warm horizon and the dark sea.

**Light from a low sun on the right.** Warm rim light down the right side of the mantle, a cool bounce on the left, a gloss streak on each arm, and one long shadow thrown forward-left on the planks. The shadow is the rider itself drawn a second time, sheared flat and filled with one colour, so it pedals and waves in step.

**A real octopus, within a cartoon.** Eight arms with a pale underside and a row of suckers, a soft mantle with skin spots, a siphon under the left eye, and horizontal bar pupils. Each arm has a job: two cradle the accordion from underneath and hook over its ends, two pedal (the far one is darker and goes behind the wheel), one coils round the seat tube, two stretch out and see-saw for balance, one waves.

## How it works

- **Clock.** The wheel turns once every 3 s. The tyre radius is 159.15 px, so one turn is exactly 1000 px, and the boardwalk scrolls 1000 px every 3 s (3000 px per loop). Planks are 50 px wide and posts 250 px apart, so the ground meets itself at the seam. Every duration in the file divides 9 s.
- **Arms.** Each arm is one centre-line path. It is drawn as 24 strokes of that same path, each a little wider and stopping a little sooner (`pathLength` plus `stroke-dasharray`), which stacks up into a tapered tentacle with round tip. Because only the centre line is animated, an arm cannot tear or change thickness. The outline (two passes), the pale underside, the suckers (single dots placed along the same path) and the skin are passes of that same stack, sized and shifted with CSS variables, with a short gloss streak on top.
- **Pedalling.** The cranks rotate about the hub; each pedal counter-rotates at the same rate so it stays level. Each pedal arm has 24 keys, one every 15 degrees, whose last two control points are the pedal position on its 80 px circle plus a fixed offset, so the arm's end stays on the pedal all the way round and the tip curl travels with it.
- **Follow-through.** The balance arms and the waving arm have 12 keys each. Every control point moves on a sine, and each point further from the body runs a little later than the one before it, so a wave travels out to the tip. The two balance arms run in opposite phase (one up, one down) and a twelfth of a turn apart; the waving arm runs at twice their rate.
- **Accordion.** The bellows are ten folds scaled sideways; the two blocks, the two arms holding them, and the shoulder strap all move on the same eased 3 s clock.
- **Balance.** The frame rocks about the axle, the octopus wobbles on the saddle slightly behind it, and the mantle squashes a little on every beat (0.75 s).

## What was hardest

1. **Tapered arms that survive animation, by hand.** Hand-typing both edges of a tentacle for every key would have drifted in width. The stacked-stroke trick moved all the difficulty into a block of CSS and left me typing only centre lines.
2. **Fitting the octopus and the unicycle in 1080 px.** The first two layouts had the body sitting so low that the saddle and seat post were hidden. The fix (round 4) was to raise the saddle 50 px, shrink the octopus to nine tenths, and give the seat tube a visible post and clamp with one arm coiled round it.
3. **Arms in front of and behind the same object.** The accordion arms come from behind the instrument but their tips lie on its front. Each of those arms is drawn twice: once behind the accordion, and once more in front inside a small clip window that travels with its block.
4. **The base of the body.** For two rounds the part of the body below the accordion read as a red bucket. Rounding its bottom into the saddle and letting the two cradling arms sweep out from under the accordion solved it.

## Rounds of looking and fixing

Stills are in `shots/` (r0 to r7, then `final/`), most as contact sheets of 4 to 12 moments across the loop plus 2x crops.

- r0: first draft. Arm technique works. Body is a pill, saddle hidden, accordion arms look like pot handles, tip curls have corners.
- r1: rebuilt the rider: balloon mantle, 1000 px wheel turn, smooth spiral curls, visible saddle.
- r2: pedal arms crossed in an X; rerouted both to bulge forward. Accordion arms now cradle from below. Base reshaped.
- r3: siphon, paper grain, full 24-step taper on the short arms. Half-size test capture of the whole loop.
- r4: seat post was invisible; raised the saddle, scaled the octopus, far pedal arm rerouted so it shows beside the near one.
- r5: notes moved clear of the head, wood grain on the planks, 1:1 pixel checks at five moments.
- r6: lighter grain, first full capture and mp4.
- r7: the sun's path on the water had gone grey (pale yellow faded over blue). Repainted it as solid gold glints that change width instead of fading, added two bars of cloud across the sun, captured and encoded again.

## How the finish criteria were checked

1. **Opens, animates, loops.** Loaded in Chromium 152 with console and page errors captured: none. `tools/fps.js` lets it run on its own clock and confirms the SMIL clock advances. `tools/motioncheck.js` compares every frame with the next across the captured loop, including last to first: the seam step is the same size as every other step, and no step stands out (also run on the rider alone with the backdrop hidden).
2. **Looked at my own renders.** Eight rounds, most with far more than five moments across the loop. Eight arms counted in every sheet; nothing found detached or floating. Things that overlap do so in a fixed order (near arm over the frame, far arm behind the wheel).
3. **octopus.png** is the frame at t = 3.3 s, 1920x1080.
4. **octopus.mp4** is 540 frames captured one at a time (`pauseAnimations()`, `setCurrentTime(i/60)`, screenshot), played twice: 18 s, 1920x1080, 60 fps, H.264 yuv420p, silent AAC, faststart. `tools/encode.js` checks this with ffprobe.
5. This file.

`tools/verify.js` also checks the file against the brief's limits and checks my arithmetic: the pedal keys are within 0.05 px of the 80 px circle and the sine keys step evenly.

## Known issues

- **Tested in Chromium only.** It uses SMIL animation of path `d`, CSS variables inside `calc()` for stroke widths and transforms, nested `<use>`, `vector-effect`, and `mix-blend-mode` for the grain. All are standard, but I had no Firefox or Safari here to confirm.
- **Heavy for live playback.** About 1100 stroked `<use>` instances are redrawn every frame, plus the shadow copy and the grain filter. In headless Chromium with software drawing at full 1080p I measured roughly 9 to 25 frames a second on this (busy) machine, and 57 at a 480 px wide window, so the limit is painting, not the animation itself. A browser with a graphics card should do much better, but I could not measure that here. The mp4 is a true 60 fps either way.
- **The pedal arms stretch.** They are boneless, so I let them lengthen by about half between the top and bottom of the stroke rather than fake a knee.
- **Pedal arm keys are linear between 15 degree steps**, so the arm's end cuts the corner of the pedal circle by up to 0.7 px between keys. The tip curl hides it.
- **Arm outlines have a very slight wobble** at 2x zoom: the 24 taper steps. I kept it; it reads as a hand-inked line.
- **The roots of the pedal arms do not rock with the body** (they are fixed to the wheel's frame of reference and hidden under the body). The body slides a few pixels over them as it sways.
- **Far things do not move.** Sun, clouds, headland and pier are treated as infinitely far; only the sea (four speeds) and the boardwalk scroll.
- **The octopus has a mouth**, which a real one would not show. I kept it because the brief asks for joy.

## Decisions I made without asking

- Setting: boardwalk at sunset, riding left to right, into the sun.
- Loop 9 s, wheel 20 turns a minute. Slow enough to read the mechanics.
- Hand-written only; scripts are limited to capture and checking.
- A memory note on this machine says heavy renders take a shared lock in another project folder. The brief says to stay inside this folder, so I did not touch that lock; the capture is a single low-priority headless browser.
- Chromium's profile is kept inside `tools/` so nothing is written outside this folder; it is removed at the end along with the captured frames.

## Files

- `octopus.svg`: the piece
- `octopus.png`: still at t = 3.3 s
- `octopus.mp4`: two loops
- `shots/`: every round of stills
- `tools/`: `shot.js`, `sheet.js` (stills and contact sheets), `capture.js` (frame capture), `encode.js` (mp4 and ffprobe check), `motioncheck.js` (jump detection), `verify.js` (limits and arithmetic), `fps.js` (live playback)
