# Claude Fable 5.2 (xhigh) — Build Notes

- **Prompt:** [`gauntlet-lighthouse-cat-drawing`](../../prompt.md)
- **Model:** `claude-fable-5-2`
- **Harness:** `claude-code`
- **Reasoning Effort:** `xhigh`
- **Date:** `2026-11-18`

## Original Build / Review Notes

# NOTES: decisions, event 2 (lighthouse cat drawing)

## Tools chosen (5 dry media)
1. Soft pastel sticks, used on the side for the storm, the sea, the glow, the stone.
2. Colored / pastel pencil for fur, wood grain, peeling paint, rain on the glass.
3. Vine charcoal for the darks and for the first construction drawing.
4. White chalk for lightning, foam, flame, glints, whiskers.
5. A finger (smudging) and a kneaded eraser (lifting), which count as tools because they leave marks.
Paper: dark blue-grey pastel paper, strong tooth.

## How it is made
- Not canvas paths composited as vectors. I wrote a small dry-media engine in JavaScript:
  a paper height map (tooth), and strokes that deposit pigment only where
  pressure reaches the grain (peaks first, valleys only under heavy pressure).
- Each stroke is a hand path: bowed, wobbling, with a pressure envelope; width follows pressure.
- Broad strokes carry striations from an uneven stick edge and a tilt (one side denser).
- Smudges are a real smudge brush (a carried patch of pigment dragged along a path).
- Colours come from a limited box of sticks, picked per stroke, so mixing is optical.
- The picture is described as fields (light, form, direction); every visible mark is a stroke.
- All randomness comes from one seeded generator, split per stage by name.

## Composition
- We stand inside, close to the window. The window fills the sheet: three lights, one transom.
- Lamp low left, cat centre-right on the blanket, lit gold from the left.
- Lightning upper right (cold), beam enters top centre and sweeps left to the horizon.
- Wave burst between lamp and cat, behind the glass. Rain slashes diagonally on the glass.
- Mark language carries the feeling: outside fast, long, angular, hard-pressed strokes;
  inside slow, short, rounded, careful strokes.
- Someone is keeping watch: steaming mug, lit lamp, the beam overhead. No people.

## Kept out on purpose (from the two stories)
No couch, TV, afghan with orange and brown squares, straw cup, laundry, truck, keys, radio,
porch, people or hands. The blanket is cream wool with teal and crimson end stripes.

## Decisions made along the way
- render.mjs runs the script in a node vm, where every global lookup (Math, typed arrays) is
  slow: the first paper pass took 109 s. build.mjs wraps the whole script in one closure and
  hands the globals in as locals; the same pass takes 6 s. The full drawing renders in ~35 s.
- drawing.html is built from src/*.js by build.mjs (one canvas, one script, nothing fetched).
  The html is the deliverable; src/ is only how I kept it readable while working.
- No ctx.filter and no canvas path is ever shown. The 2D canvas API is used twice: to
  rasterise shapes into masks that steer strokes (never visible), and putImageData at the end.
- Strokes: per-pixel distance to the stroke's centre line, pressure from the nearest point,
  a tooth gate (pigment lands where pressure beats the grain depth), earlier pigment fills
  the tooth for later strokes, broad sticks carry a random streak profile and ragged ends.
- A final raking-light pass shades the grain itself, so the paper is physical everywhere.
- Light: the lamp is the only warm source (cat, sill, mug, left wall, near faces of the
  bars). The flash and the storm are the cold source (right wall, far bars, the cat's back).
- The cat is shaded as a soft relief (blurred part masks as height), then pushed halfway to
  two tones so it reads like a cel from across the room: the 90s OAV feel without copying one.
- Palette: violet and ultramarine sky, teal-black sea, magenta-white flash, amber and cream
  lamp light, orange cat. Saturated, flat-leaning, limited sticks per region.
- Added without being asked, to say that someone is keeping watch: steam on the mug, a box
  of matches with one struck, a brass window catch, the keeper's spyglass, a small signature.
- Clouds went through three versions (arcs, contour worms, then shells of light falling away
  from the bolt). Kept the third.
- Every region edge is displaced by one shared slow wobble and every clip is softened by 2 px,
  so nothing ends on a ruled or razor edge.
- drawing-x.jpg: ffmpeg mjpeg, q 2, 4:4:4 chroma (4.1 MB). q 1 was 6.5 MB, over the limit.
- drawing-tour.mp4: one ffmpeg command (make-tour.sh). The camera is ffmpeg's perspective
  filter evaluated per frame (sub-pixel, cubic) from expressions written by tour.mjs, then a
  Lanczos downscale. zoompan was rejected because it steps in whole pixels and judders.
  Four stops: the face, the lamp and mug, the storm, the cat's back against the sea.
  Moves use smootherstep; I measured the filter output and every hold is exactly still.
  x264 -tune grain kept 1.3 dB more of the paper grain in motion than the default.
- A metric scare: ffmpeg's tblend/ssim paired frames wrongly between files and reported
  boiling in the holds. Checked with numpy on decoded frames: holds differ by under 0.02 levels.
