# Claude Sonnet 5.6 (next) — Build Notes

- **Prompt:** [`gauntlet-lighthouse-cat-drawing`](../../prompt.md)
- **Model:** `claude-sonnet-5-6`
- **Harness:** `claude-code`
- **Reasoning Effort:** `xhigh`
- **Date:** `2026-12-02`

## Original Build / Review Notes

# NOTES (decisions, in order)

## Study of refs (what makes their marks look human)
- Pressure lives inside ONE line: a stroke starts light, swells, thins out, flicks off. Width and darkness change together. Lines are never one weight.
- Pigment sits on the paper's tooth only: light pressure = a dotted/broken stroke, speckled edges; heavy pressure fills the valleys. Edges of a stroke are ragged, never clean.
- Hatching is built in layers: a first pass at one angle, then a second and third at slightly different angles, each in a different color (violet/red/blue in the shadows, warm yellow in lights). The layers never line up exactly; gaps show paper.
- Soft pastel (hand-06, portrait-08): broad side-of-the-stick swaths with parallel streak lines along the stroke, hard-edged planes of color (cel-like) with lost edges next to found edges. Shadows are colored (violet/teal), not grey.
- Dark paper (hand-06, portrait-05/08, hand-10): the paper IS the darkest middle tone; lights are built up on top, darks are left thin. The unworked paper shows through everywhere.
- Smudges: soft rubbed halos beside forms (finger drag follows the form), pastel dust specks near heavy strokes.
- Unfinished edges: loose construction lines left around the form (hand-06 wrist, hand-10 base), contours doubled and restated, strokes that simply stop in mid-air, fur strokes trailing off at the silhouette.
- White chalk on top: highlights are few, placed last, thick at their core and broken at the edges (hand-10, hand-04).
- Coloured pencil (portrait-04): a mesh of curling scribble lines in 3-4 hues over each other, never a flat fill; individual hairs overshoot.

## Decisions
- Tools chosen (5): soft pastel (storm, glow, big masses), colored pencil (fur, rain, hatching, fine detail), vine charcoal (darks, contact shadows), white chalk (lightning, spray, lamp/glass highlights), finger smudge + kneaded eraser (blending and lifted lights). Paper: dark blue-grey pastel paper with strong tooth. All five are real mark-makers in code: every pixel comes from stroke()/smudge()/erase() acting on a toothed sheet.
- Composition: window wall seen straight on; eye level = horizon at y=820 so the sea horizon, the vanishing point of the stone reveals and the beam all agree. Cat on the sill lower centre-left, lamp right (warm), mug left, lightning upper left (cold), lighthouse beam sweeping from the upper right to the far horizon.
- 90s OAV treatment: saturated teal/violet/magenta storm with amber lamp, cel-like hard light/shadow tiers on the cat, coloured (not black) shadows, film-halation glow around the lamp, lightning drawn in slightly misregistered cyan/magenta/white plates, wind-driven rain streaks as speed lines.
- Nothing from the two stories is drawn (no blanket squares, no phone cord, no TV, no truck, no porch light, no keys).
- Engine: a pigment model, not Canvas strokes. Paper tooth is a height field; pressure decides how far into the tooth a stick reaches; layering packs pigment into the valleys (fill buffer). Streaks along the stroke come from the stick crumbling. Final pass lights the tooth with a raking light.
- Random: mulberry32, one stream per stage seeded from the stage name, so editing one stage never reshuffles another.

## Rounds (render, whole view, 1:1 crops, refs side by side, fix)
- Round 1 (engine + blocking, first full renders): tooth catch, smudge, erase worked; the picture read well as a thumbnail but at 1:1 the glow was a beige smog with horizontal finger streaks, the lightning vanished into a near-white sky, the beam was a heavy cream ribbon, and the paw over the nose was missing (wrong form id).
- Round 2: halation rebuilt as warm tiered rings in normal mode with spoke strokes (no screen mode, no drags); lightning rebuilt as a real fork (alternating acute kinks, 4 branches, magenta/cyan misregistered plates under a white core); beam toned down; paw measured from the silhouette actually drawn (the forms are warped, so nominal ellipses missed it) and given a dark upper edge and toe grooves; hand traces added (perspective rays from the frame corners, eye-level dashes, loose ovals that escape the fur, erasure scuffs, crumbs of pastel, a thumb smudge); the blanket's end stripes widened; lit areas get a mild pepper-softening in the final pass and a few valley-filling finger rubs on the sill.
- Round 3: paper tooth made finer (cells 1.5/3.2/7/22 px instead of 1.9/4.2/9.5/26): the blotchy noise became grain that reads as pastel on toothed paper next to the refs; the bolt moved into the dark left pane (it was lost against the beam), made thicker, FLASH_C moved with it.
- Decision: swatch and catdebug dev stages deleted before the final build; final render about 55-60 s, identical on a second run.
