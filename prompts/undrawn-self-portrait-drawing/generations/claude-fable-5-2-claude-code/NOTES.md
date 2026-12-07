# Claude Fable 5.2 (high) — Build Notes

- **Prompt:** [`undrawn-self-portrait-drawing`](../../prompt.md)
- **Model:** `claude-fable-5-2`
- **Harness:** `claude-code`
- **Reasoning Effort:** `high`
- **Date:** `2026-11-20`

## Original Build / Review Notes

# Undrawn self-portrait — review (round 3: the hands)

## What it is
One sheet, five dry tools: soft vine charcoal, a kneaded eraser, a sanguine stick, a warm ochre pastel, a dusty blue pastel.
A desk at night seen from across it and a little above. The night window is on the left, with flats and a few lit
windows far off. The lamp is low on the right and throws one cone of light down across the plan. In the middle is the
sitter: bare paper in the shape of someone leaning in on both forearms, head an egg tipped toward the empty chair, with
only rubbed-out construction lines inside. Its shadow goes up the shelves behind it. Beside it, toward the lamp, is the
other chair with a jacket hung on it by the shoulders. The hands are the only drawn part of the sitter: one lies flat on
the owner's plan and presses it down, the other holds a pencil stub in its fingertips and carries their line on from where
it stopped. A moth that got in circles the lamp and settles on the sitter's one warm edge.

## Files
- `drawing.html` — the whole thing, one canvas, one script, nothing loaded. Built with
  `bash build.sh drawing.html '{}' src/00-core.js src/10-scene.js src/20-room.js src/22-light.js src/30-sheet.js src/40-hands.js src/50-anim.js`.
- `drawing.png` — the still, frame 242 of the loop (the lamp at its brightest, the moth just settled, the second stroke of the line under way).
- `drawing.mp4` — the loop, 516 frames at 24 fps (21.5 s), 1920x1080.
- `round-2/` is the build before this round, untouched. `r3/` holds this round's working files: the patches in the order they were applied, the bone-pose test sheets (`skel.mjs`), before/after crops, and the round-2 loop frames that this round replaced (`r3/old-frames/`).
- `go.sh`, `dev.sh`, `sheet.sh`, `r3/cs2.sh` and `src/9*.js` are test helpers and stay out of the build. `WORKNOTES.md` is what was written down after each look.

## What changed this round
Zach: "Can you revise the hands a little bit they do not look natural in the animation or still."

Only `src/40-hands.js` and the hands' part of `src/50-anim.js` changed. The other five source files are byte-identical to `round-2/src/`,
and the still differs from `round-2/drawing.png` only inside x 769..2786, y 1263..2146 (the hands, their wrists and forearm ends, their shadows).

How the hands are made now: each hand is a set of bones with real proportions (knuckle positions and bone lengths in millimetres), posed
in three dimensions and then seen from where the picture is seen from. A pose is a handful of angles, so every drawing of the loop can be a
different pose of the same hand, and a shadow is the same bones thrown along the light by their height above the page.

The holding hand (picture right), in the still:
- Fingers are three short bones each with a slight bend at every joint, fingertips planted on the page and the knuckles riding above them. They lie together, each its own length, the middle longest, and they start inside the hand behind the knuckle instead of being stuck on at it.
- The thumb is short and thick, grows out of the ball of the thumb at the wrist end of the palm, and lies at an easy angle beside the first finger. It was a fifth long finger at a right angle.
- The palm is wider than the wrist, and the wrist narrows before the forearm widens again. The forearm's edge runs into the two corners of the wrist through two extra points, so it tapers instead of arriving as a slab.
- It presses: a thin hard dark under the side of each fingertip, under the thumb and along the heel of the hand, and each shadow is short where the flesh touches the page and longer where it is lifted.

The drawing hand (picture left), in the still:
- A tripod grip. The pencil is the fixed thing: its point is on the page and it lies back toward the web of the thumb. The thumb and first finger come down onto it from either side near the point, the second finger lies under it, and the last two fingers curl under until their middle joints rest on the page with the side of the hand.
- The thumb is visible, pressing the pencil from the far side, with its nail.
- The pencil is a stub: 93 mm at the hand's scale and a quarter thinner than before. Its direction comes from the grip (pinch point to web), not from being laid across the knuckles.
- The wrist turns: the hand is rolled onto its little-finger side, the back of the hand faces us in a half-tone that comes on by degrees from the wrist, and the hard sanguine patch at the wrist is gone.

In the loop:
- The drawing hand no longer slides as one shape. Each line is pulled in strokes: four for the first line, three for its twin. During a stroke the hand stays on its side and the fingers and wrist carry the point (about 60% of each stroke; the wrist drifts the other 40%). Then the point lifts a few millimetres, the hand slides up after it over two or three drawings while the fingers reach out again, and it comes down for the next stroke. The pencil's lean, the roll of the hand and the turn of the wrist are worked out afresh for every drawing, with a small random change on top, and the elbow shifts so the forearm follows.
- Between the two lines the point comes up about a centimetre, the hand hovers back to the start of the second line over six drawings, opening slightly, and comes down. At the end of the second line it lifts and rests.
- The line on the page ends exactly where the pencil's point is, in every drawing.
- The holding hand moves through the whole living part: the first finger lifts and settles (drawings 5 to 12), the weight shifts onto the heel and the fingers ease apart (22 to 29), it takes a slightly new grip on the page and keeps it (36 to 43), the last two fingers lift and settle (46 to 54), the whole hand eases while the pencil travels back (56 to 63), the thumb shifts (70 to 77), and it lets up when the drawing hand stops (84 to 92). Between these it lies still and is only redrawn.
- Drawing itself: each hand now arrives as a loose block for the palm and straight lines for the fan of the fingers with an arc through each row of joints, then the searching contours and knuckle arcs, then shadow and tone, then the pressed line and the contact darks.
- Letting go: the order is unchanged. The hands are still last, wrists first, fingertips and the pencil point at the very end. The centre of the rub moved 60 px to follow the new place of the point.

## Last round: what was looked at
Still, 1:1 crops:
- `crop-1150-1380.png` (drawing hand) and `crop-1940-1440.png` (holding hand); `crop-1000-1280.png`, `crop-1150-1480.png`, `crop-1150-1400.png` (both hands and the line)
- before and after side by side: `r3/right-before-after.jpg`, `r3/left-before-after.jpg`; looked at beside `refs/hands/hand-03-sanguine.jpg` and `hand-07-silverpoint.jpg`
- unchanged from round 2 and not looked at again: `crop-1500-330.png`, `crop-100-150.png`, `crop-640-60.png`, `crop-2350-550.png`, `crop-1500-450.png`, `crop-0-1350.png`

Loop frames (`frames/`, 1920x1080). The hands alone, in order: `sheet-hands-a.jpg` (128, 140, 146, 150, 160, 176, 190, 195, 210, 225, 231, 237, 242, 245, 266, 292) and `sheet-hands-b.jpg` (316, 340, 360, 366, 372, 378, 404, 420, 444, 456, 470, 484, 492, 500, 508, 515). Whole frames: `sheet-draws-itself.jpg`, `sheet-lives-lets-go.jpg`, and `sheet-from-mp4.jpg` cut from the encoded file.
- it draws itself: `0128` (arms bare), `0140` (block-in), `0146`, `0150` (searching lines), `0160` (shadows and tone), `0176`, `0190` (finished)
- it lives: `0195`, `0210` (first stroke), `0225`, `0231`, `0237` (end of a stroke, the slide, the next stroke), `0242` (the still), `0245` (the next drawing), `0266`, `0292` (lamp at its lowest, shadows longest), `0316`, `0340`, `0360` to `0378` (the first line ends, the hover back, the second line begins), `0404`
- it lets go: `0420`, `0432`, `0444`, `0456`, `0470` (only hands and forearms left), `0484`, `0492` (fingertips, the pencil point, the line), `0500`, `0508`
- the seam: `0515` runs into `0000`
- from the encoded mp4: `r3/mp4-strokes.jpg` (every drawing from frame 219 to 252) and `r3/mp4-change.jpg` (360 to 381)

## Rounds
Still (round 2, on top of the three in round 1):
4. New composition. The sitter leans in on both forearms with a gap of dark under each arm, one shoulder higher, head an egg tipped 30 degrees toward the empty chair; no line goes round it (the value plan's edge wanders, strokes stop at their own lengths, a few run over and are rubbed back, the lamp side is lost). Hands 1.2x and low in the picture on a plan that runs off the bottom. Forearms lie along the desk and converge on the work. The lamp throws a cone: dark wall behind it, a pool on the plan, the sitter's shape thrown on the shelves. Jacket hung by its shoulders on the chair beside the sitter. Shelves rebuilt bay by bay with sagging boards, runs of books, leaners, stacks and gaps. Owner's things in both bottom corners.
5. Marks. Finer tooth and pigment that fills more as it is pressed, so a stroke reads as a stroke and not as pepper; the blurred rubbing replaced by bands of streaks that keep their direction; eraser pulls through the darks; each hand casts one shadow to the left (no halo); arm shadows laid as strokes; the warm edge is a band of ochre scumble that fades inward.
6. From the crops: arm gaps, head made larger, ghost oval moved off the silhouette, wrist joined to forearm, hand shadow kept off the arm, handwriting given letter-forms, lamp foot and bulb, night made darker, hand-ruled lines overshoot, crayon thick and doubled, far windows are windows in buildings.

Loop:
3. Still moved to frame 242. The living part is drawn once per three frames on its own sheet: the lamplight breathes (strokes of dark laid over the rim of the pool and the lit shelves as it sinks, taken off as it swells, ochre the other way), the shadows of the hands, arms and head lengthen with it, the holding hand eases and settles, the pencil finishes one line and starts its twin, a far window comes on, dust turns, the moth. Rubbed-in stage and wiped stage are grainy streaks, not blur.
4. From the frames: hands were wiped too early by the tide's second pass (tide now ends before they are stamped, and they leave over about 1.3 s); bare arms showed on frame 0 but not on 515 (a seam pop); shards left where the cloth missed; a smudge of arm shadow outlived the hands; a vertical cut through the holding hand's fingertips while the hands were being drawn (both hands now share one patch).

Hands (round 3):
7. Both hands rebuilt on posed bones (see "What changed this round"). Passes on the still: thumb roots moved inside the wrist; fingers begin behind the knuckle; the drawing hand lowered and rolled until the pencil's end reached the web and the curled fingers reached the page; half-tone on the back of the drawing hand as one mass. Removed: a hard bar where the thumb's first bone crossed the back of the hand, a floating hook that stood for the hidden web of the holding hand's thumb, a flat-edged grey patch on the back of the drawing hand.
8. Loop: strokes, slides, the hover between lines, the holding hand's seven small events, the block-in first in the draw-on. From the frames: the first finger knotted at the end of each stroke (the fingers were asked to pull in too far; the reach now runs from rest outward only), and the stub's length changed from drawing to drawing (now fixed at 93 mm).

## Checks
```
$ node frames.mjs drawing.html --info
loop: 516 frames at 24 fps = 21.5 s, still is frame 242, set up in 19.5 s

$ node frames.mjs drawing.html --png 242 --full ; cmp drawing.png frames/frame-0242-full.png && echo "cmp: identical"
OK ...\frames\frame-0242-full.png 3840x2160
cmp: identical
7d227a4a03447041f9236a2610d741cc2f4170190d1c73c1b1846f82b344348a *drawing.png
7d227a4a03447041f9236a2610d741cc2f4170190d1c73c1b1846f82b344348a *frames/frame-0242-full.png

$ node frames.mjs drawing.html --hash 0,242,515      (run 1)
hash 0 504fb6228cbad409
hash 242 2773ad5fa3f01517
hash 515 632864b4182e5d51
$ node frames.mjs drawing.html --hash 0,242,515      (run 2)
hash 0 504fb6228cbad409
hash 242 2773ad5fa3f01517
hash 515 632864b4182e5d51

$ node frames.mjs drawing.html --mp4 drawing.mp4
OK ...\drawing.mp4 1920x1080 frames 0 to 515 in 94.4 s
$ ffprobe -v error -select_streams v:0 -show_entries stream=codec_name,width,height,r_frame_rate,nb_frames,pix_fmt,duration -of default=nw=1 drawing.mp4
codec_name=h264
width=1920
height=1080
pix_fmt=yuv420p
r_frame_rate=24/1
duration=21.500000
nb_frames=516
```
`drawing.html` is byte-identical to a fresh build of the seven source files made after the export (`cmp`). The still, the two hash runs and the mp4 were all made from that one file, in that order, with no source change between them.

Scope check (`node r3/diffbox.mjs drawing.png round-2/drawing.png 700,1240,2200,920`): 426578 pixels differ, all inside x 769..2786, y 1263..2146; none outside the hands' box. Frames 0 and 515 differ from round 2 only by specks of dust in the hands' region: the dust that comes off the hands as they are rubbed out follows the new rub.

How much each frame differs from the one before (mean absolute difference of a 480x270 grey copy, 0 to 255; `bash dev.sh 0 515`, full output in `diff-all.txt`, summary in `diff-summary.txt`):
```
ghosts, first line, guesses  frames 1-39: 0 of 39 frames change by more than 0.2; change mean 0.00 min 0.00 max 0.00; draw ms median 22 max 35
side of stick, rubbing       frames 40-83: 22 of 44 frames change by more than 0.2; change mean 3.00 min 1.53 max 5.35; draw ms median 28 max 55
darks, lamp                  frames 84-135: 24 of 52 frames change by more than 0.2; change mean 1.11 min 0.43 max 1.83; draw ms median 34 max 65
hands drawn                  frames 136-191: 1 of 56 frames change by more than 0.2; change mean 1.19 min 1.19 max 1.19; draw ms median 23 max 1067
lives (first breath)         frames 192-299: 35 of 108 frames change by more than 0.2; change mean 2.13 min 1.59 max 2.82; draw ms median 33 max 608
lives (second breath)        frames 300-407: 36 of 108 frames change by more than 0.2; change mean 2.35 min 1.69 max 3.21; draw ms median 37 max 630
lets go (room)               frames 408-473: 41 of 66 frames change by more than 0.2; change mean 2.89 min 0.21 max 7.84; draw ms median 67 max 561
lets go (hands), ghosts      frames 474-515: 8 of 42 frames change by more than 0.2; change mean 0.43 min 0.21 max 1.09; draw ms median 31 max 440
living part, every frame 240-270: 240:1.72 241:0.0 242:0.05 243:1.59 244:0.05 245:0.0 246:1.73 247:0.0 248:0.05 249:1.72 250:0.05 251:0.0 252:1.87 253:0.0 254:0.04 255:1.8 256:0.05 257:0.0 258:1.9 259:0.0 260:0.06 261:2.02 262:0.05 263:0.0 264:2.1 265:0.0 266:0.06 267:2.18 268:0.06 269:0.0 270:2.23
prof per drawing: room 47 ms, hands 309 ms of which new sprites 409 ms; per frame overlay 15 ms
```
Read: the same rhythm as round 2. In the living part two frames in three are held and every third is a new drawing. The seam, as SSIM between 1920x1080 frames: 515 to 0 is 0.994; two neighbouring drawings (242, 245) are 0.964; brightest to dimmest (242, 292) 0.914. This measure is dominated by the room; the hands' movement was judged by eye in the frames listed above.

Cost under Node on this laptop: the page sets up in about 20 s; a held frame draws in 20 to 40 ms; a frame that starts a new drawing adds about 50 ms for the room plus the hands' sheet for that drawing (about 300 ms the first time, less than in round 2; in a browser those sheets are made before playback starts, while the still is showing). Playback in Chrome was not measured (no headless browser allowed).

## Known weak spots
The hands, after this round:
- Drawing hand: from across the desk the web of the thumb is hidden behind the knuckles, so the end of the stub shows above the first knuckle and can still read as lying on the back of the hand rather than in the web.
- Drawing hand: the thumb and the first finger are close in size and both show a nail, so at phone size it is not obvious which is the thumb. The two curled fingers are rounded and a little sausage-like, and the knuckles on the back are three small crescent ticks, notation more than form.
- Drawing hand: it is small against the forearm, which kept its round-2 width (the sitter was out of scope), so the wrist pinches in sharply.
- Holding hand: the four fingers lie nearly parallel and are shaded the same way, so they still read a little as a set. The dark line along its far edge from thumb to wrist is heavy.
- Loop: the fingers carry the point about 55 px of each 90 px stroke at full size (half that in the mp4), so the finger work is there but quiet. The slide between strokes takes two or three drawings and the hover back between the lines six (0.75 s), which is quick. The holding hand's movements are a few pixels each in the mp4: visible at full size, easy to miss on a phone.
- The hands' movement was judged from still frames and contact sheets, not from watching the loop play.

Carried over from round 2 (outside this round's scope):
- The sitter is broad and heavy across the shoulders; the shadow on the shelves reads as a dark head-and-shoulder mass.
- The forearms are bare paper with one shadow each; the holding arm is close to a plain pale band.
- The bottom-left corner is worked but murky.
- In the letting go, the front of the tide shows round-ended cloth strokes.
- The breathing of the lamp is clear at full size and gentle at thumbnail size.
