# Claude Sonnet 5.6 (next) — Build Notes

- **Prompt:** [`gauntlet-octopus-svg`](../../prompt.md)
- **Model:** `claude-sonnet-5-6`
- **Harness:** `claude-code`
- **Reasoning Effort:** `xhigh`
- **Date:** `2026-12-02`

## Original Build / Review Notes

# Octopus on a unicycle playing an accordion: notes

Files: `octopus.svg` (the entry, 230 KB, 1920x1080 viewBox), `octopus.png` (still of t = 6.5 s), `octopus.mp4` (two loops, 16 s, 1920x1080, 60 fps, H.264 yuv420p, silent AAC track, faststart).
Everything else (`src/`, `tools/`, `frames/`) is the workshop: the build script, the capture tools and my review renders.

## Style, and why

**Golden-hour storybook inking.** The character is drawn like a children's-book illustration: a warm coral octopus with a thick plum-black ink line (5 px for silhouettes, 3.6 px for inner forms, 2.4 px for fine detail), flat colour with exactly two cel-shaded tones, and everything else unlined.

* **Light.** One low sun on the right, half sunk in the sea. Every inked object gets the same two-step treatment from one shared SVG filter: a warm gold rim on the sun side (right/top) and a plum core shadow on the far side (left/bottom). The same sun throws a long, flattened cast shadow of the whole rig (a skewed clone of the rig, flattened to translucent plum by a colour-matrix filter) toward the lower left across the planks, so the shadow wheel spins and the shadow octopus plays along.
* **Palette.** A magenta-to-gold sunset sky and plum shadows as the key; coral for the hero so it separates from the sky; teal as the one complementary accent (accordion, bunting, a gondola or two); brass and cream on the unicycle so it glows in the golden light. The background has no outlines at all, so the inked hero reads first (atmospheric depth by line weight and haze, not by detail).
* **Setting.** A boardwalk at sunset: scrolling planks, a railing with lamp posts and festoon lights, a hazy amusement pier far off (Ferris wheel that turns, carousel, roller coaster, lighthouse), sea with a sun glitter path, gulls, streaky clouds, stars coming out at the top.
* **Character choices that sell the story.** Real octopus cues: horizontal-bar pupils in gold irises, tapered arms with rows of suckers that shrink toward the tips, a soft hooded mantle with chromatophore spots, a skirt web where the arms join. Joy cues: big open laughing mouth that opens and closes on the beat, raised brows, a blink (one single, one double) and an eye gaze that wanders to the keys and up to the notes.

## The eight arms (every one has a job)

| arm | job |
|---|---|
| A | left hand on the button box strap, follows the box as the bellows move |
| B | right hand on the keyboard, walks the keys and taps twice a second |
| C | near pedal, wraps the pedal and follows it round (drawn in front of the wheel) |
| D | far pedal, same, but behind the wheel, so you see it through the spokes |
| E | coils around the seat post |
| F | waves high on the left |
| G | long balance arm streaming behind, drags and whips with the sway |
| H | balance arm held out front with a flourish at the tip |

## How it moves (one 8 s loop)

Every animation duration divides 8 s (0.8, 1, 2, 4, 8), so the loop is exact: a pixel diff of t = 0 against t = 8 is 1/255 at most.

* Wheel: 1 revolution per 2 s (4 per loop). Cranks turn at the same rate, 180 degrees apart; each pedal sits in a counter-rotating group so it stays level. The deck planks scroll one tyre circumference (2 pi r) per revolution, so the tyre rolls without slipping. The rail and lamps scroll at about 0.84 of that, the pier at 0.43, the clouds at 0.21 of it (simple parallax).
* Accordion: bellows breathe every 2 s. The folds are a group scaled along x, so fold depth stays constant while the spacing changes. Both boxes slide with it, and it tilts and bobs.
* Balance: the upper body rotates 4.5 degrees about the saddle on a 4 s cycle, the mantle breathes, the free arms are bent by travelling curvature waves with their own periods and phases (F 2 s, G and H 4 s) so they are out of step.
* Notes: five notes on staggered 4 s cycles float out from the accordion ends.

How the arms are drawn: the artwork is hand-written SVG markup in `src/parts/`. The one thing I could not reasonably type by hand is the arm outlines at every key time, so `src/build.mjs` (+ `src/arms.mjs`) computes tapered outline paths from a spine for each arm at 20-28 key times (the pedal arms by solving for a spine of fixed length that reaches the pedal, with a spiral curl round it; the free arms by integrating a curvature wave) and writes them as SMIL `d` animations with an identical command structure at each key, plus the sucker rows (dotted strokes along an offset spine). The output is plain SVG: shapes, paths, gradients, filters, SMIL. No raster images, fonts, scripts or links.

## Review rounds (what I looked at and what I changed)

Ten rounds of render, look, fix. Renders were made by setting the SMIL clock and screenshotting in headless Chromium; moments viewed include t = 0, 0.3, 0.4, 0.5, 0.7, 0.8, 1, 1.1, 1.2, 1.45, 1.65, 2, 2.2, 2.5, 2.9, 3, 3.1, 3.4, 3.9, 4, 4.3, 4.5, 4.6, 4.7, 5, 5.2, 5.6, 6.2, 6.3, 6.5, 6.9, 7, 7.4 s.

1. First full render: scene, unicycle, accordion and all eight arms worked. Found: head an egg with sleepy half-lidded eyes and a mouth hidden behind the accordion; sun washed out by haze; file 283 KB.
2. Joyful face (bigger eyes, raised brows, open grin), body and face raised, sun lifted, sucker data slimmed to polylines, fewer keys (file 228 KB).
3. Skirt lip drawn over the arm roots (they hid ugly cut edges, with gold rim lines); eyelid fix (lower lids covered half the eye). Checked cranks, pedals and arm tips at four times round a revolution: pedals stay level, arms stay on the pedals.
4. Mantle reshaped to lean back like a hood; shadow strengthened; gull flap period fixed from 0.9 s to 0.8 s (0.9 does not divide 8 s, which would have popped at the loop point).
5. Eight-moment contact sheet: found the right arm clipped by a horizontal cut where my "grip in front of accordion" copy crossed the skirt. Replaced with two clip regions, one at each box end.
6. Seat post too short to show the arm gripping it: raised the whole upper body 18 px and lengthened the post; made the E arm thinner with matched small suckers.
7. Rig scaled to 0.96 about the ground contact point so the head clears the top edge; ground scroll recomputed to the scaled tyre (1115.894 px per revolution).
8. Waving arm re-aimed so it clears the head and does not hide behind it.
9. Picked the still: t = 6.5 s (bellows open, all eight arms separate, sun clear, notes in the air).
10. Verified the loop (t = 0 vs t = 8) and the video: 960 frames at 60 fps, captured one frame at a time by setting the SMIL clock to i/60 and screenshotting (about 0.5 s per frame, 8 minutes). Checked with ffprobe (H.264 High, yuv420p, 1920x1080, 60 fps, 960 frames, AAC track, moov atom before mdat for faststart). Frame 0 (the thumbnail) is a bright, well-lit frame; the step from frame 959 back to frame 0 is the same size as any other frame-to-frame step (mean difference 7.2 against 6.7 mid-loop), and frame 480 (start of loop two) matches frame 0 to within encoder noise (1.6).

## Hardest part

Making soft arms that obey a rigid machine. The pedal arms have to reach a pedal that moves on a circle and not stretch like rubber, yet still look like boneless arms. Fixed arc length and a quadratic reach curve with the sag found by bisection (so the arm buckles into a bulge when the pedal comes close and straightens when it is far) gave the right feel; the curl round the pedal is a spiral walked with decreasing radius. Second hardest: layering. An arm must be in front of the accordion end where it grips, behind the skirt where it is rooted, behind the wheel (arm D) or in front of it (arm C); the fix was drawing roots first, a skirt lip over them, then clipped copies of the grip ends after the accordion.

## Known issues (honest list)

* Tested only in Chromium 152 (headless, software rendering). SMIL path morphing, `<use>` of animated paths and filters should work in Firefox and Safari but I did not see them there.
* Performance: roughly 14 SVG filter regions plus a second instance of the whole rig for the cast shadow. Fine on a normal machine, but on weak hardware or software rendering it may not hold 60 fps (it captured at about 0.5 s per frame in software headless mode).
* The unicycle is a strict side view while the octopus's face is turned three-quarters and the accordion is drawn flat to the viewer: a deliberate cartoon cheat so everything reads.
* Arms F and G sometimes overlap on the left for a moment (around t = 2.9 s and 6.9 s) and read as one thick arm until they separate again.
* Arm D is behind the wheel so it is seen partly through the spokes; arm E is small. Both are countable but not prominent.
* The shoulder straps mostly disappear behind the head, so the strap that reads best is the leather hand strap on the button box.
* The deck planks all scroll at one speed (an oblique view); only the layers behind scroll more slowly.
* During a blink the closed lids show the eye-socket circle as a plain outline.
* The head's cast shadow runs off the bottom of the frame.
