# Claude Sonnet 5.5 (xhigh) — Build Notes

- **Prompt:** [`gauntlet-octopus-svg`](../../prompt.md)
- **Model:** `claude-sonnet-5-5`
- **Harness:** `claude-code`
- **Reasoning Effort:** `xhigh`
- **Date:** `2026-12-02`

## Original Build / Review Notes

# Octopus SVG: notes

## Files
- `octopus.svg`: the entry. 1920x1080 viewBox, 8 s seamless loop, SMIL only, about 285 KB.
- `octopus.png`: still taken at t = 4.2 s (wink and hat tip).
- `octopus.mp4`: two loops, 1920x1080, 60 fps, H.264 yuv420p, silent AAC track.
- `tools/build.mjs`: the source that writes the SVG. `tools/capture.mjs`: headless Chrome capture.
  `tools/audit.py` and `tools/seamdiff.py`: the loop-seam checks described below.

## How it was made (said plainly)
I did not type 285 KB of numbers. I wrote every shape, colour and motion curve by hand in
`tools/build.mjs`, and that script writes the markup: it does the arithmetic for the tentacle
outlines, the pedal reach, and the keyframe sampling. No libraries, no assets, no image or
audio models, nothing downloaded into the artwork. The SVG has no script, text, images or links.

## Style, and why
A seaside storybook poster at sunset.
- The performer is inked: a plum-black line, flat cel colour with one shadow tone, and a warm
  rim light on the sun side. The background has no ink lines, so the octopus reads first.
- Palette: coral octopus against an indigo-to-gold sky, with teal for everything it carries
  (accordion, saddle, parasol, hat band). Teal against coral keeps the props from melting into
  the animal.
- A boardwalk because an octopus busking by the sea makes sense, and because cross planks make
  the ground speed visible, so a skating wheel would show.

## The eight arms and their jobs
1. Tips the boater hat (once per loop, with a wink)
2. Holds a parasol for balance
3. Waves
4. Plays the keyboard
5. Works the bass end under the hand strap, and rides the bellows in and out
6. Near pedal
7. Far pedal (behind the wheel)
8. Wraps the seat post: behind it, round, and across the front

## Motion
- Crank: one turn every 2 s, so four wheel turns per loop. Pedals counter-rotate to stay level.
- Ground: moves 4 x 2 x pi x 150 px per loop, which is the tyre's rolling distance. Planks, nails,
  rail posts, post shadows, water rows, crab and starfish move at a speed set by their depth.
- The frame, seat and rider rock about the axle; the wheel stays on the ground.
- Bellows open and close every 4 s. The bass casing, its arm and the folds share one curve.
- Singing mouth, glancing pupils, two blinks, one wink, notes every half second, ferris wheel,
  lighthouse beam, gulls, twinkling stars and bulbs.
- Every animation length divides 8 s. The build stops with an error if a sampled motion does
  not close on itself.

## Decisions I made alone
- Side view for the unicycle (so cranks and wheel read mechanically), three-quarter face.
- Piano accordion: keys on the viewer's left, 40 bass buttons on the right.
- 8 s loop at four crank turns: a jaunty pace that stays readable at 60 fps.
- No filters at all: gradients do the glows, so it plays smoothly live.
- A parasol and a hat tip for the two spare arms, because they give clear silhouettes.
- Small extras (crab, starfish, gulls) to reward a second watch.
- Two life rings on the rail, hung on the posts that keep them clear of the wheel in the first
  frame and in the still.
- The still is at 4.2 s: wink, hat tip, and both pedal arms apart enough to count.

## What was hardest
- The size limit. Eight morphing arms with suckers came to 383 KB at first. The fixes: suckers
  drawn as zero-length round-capped strokes, relative coordinates, half-pixel integers, shading
  by re-using each outline with `<use>`, and shorter repeat periods where the motion allowed.
- Keeping eight arms countable around an accordion that covers the whole lower body.
- The seat-post wrap, the hat grip and the bass-end elbow. Each looked wrong up close several
  times (hard clip edges, piled-up suckers, a stray stub of post) and was redrawn.

## Checks run
- Looked at renders at many times across the loop over more than ten rounds, including close
  crops of the head, hat, accordion ends, seat post and wheel, and eight crank angles from the
  final video.
- The video: H.264 High, yuv420p, bt709, 1920x1080, 60 fps, 960 frames, silent AAC, moov first.
- Chrome: no console errors, no parse errors, no broken references, no network requests.
- Live playback of the final file in headless Chrome over two loops: 59.8 fps, median frame
  16.7 ms, 95th percentile 16.8 ms. On this laptop only; not tried on a phone or a slower PC.
- Loop seam: my first check compared the frames at 0 s and 8 s. That was worthless, because the
  browser treats them as the same instant, and it hid a real bug: the starfish vanished from the
  middle of the screen at the loop point. Fixed (it now starts and ends off screen, and the build
  stops if a passer-by would not). The replacement check renders 0.1 ms before and after each of
  the 42 instants where any animation restarts or steps. It flags the old starfish when I put the
  bug back. On the final file it shows only the edge flicker that control instants also show, plus
  the keyboard keys lighting up, which are meant to snap.

## Known issues
- Anatomy is bent for readability: the hat, wave and bass arms come out from behind the sides
  of the head, not from under the mouth.
- The two pedal arms cross in an X at some crank angles. The depth order is correct, but it is
  the busiest part of the picture.
- The saddle is partly covered by the sitter and its arms.
- Tentacles are sampled keyframes (about 6 to 12 a second) with straight interpolation.
- The seat-post arm barely moves. Its job is to hold on.
- Clouds sway gently back and forth rather than drifting one way.
- Only Chrome was tested. I have not opened it in Firefox or Safari.
