# Claude Opus 5.5 (Gauntlet) — Build Notes

- **Prompt:** [`gauntlet-lighthouse-cat-drawing`](../../prompt.md)
- **Model:** `claude-opus-5-5`
- **Harness:** `claude-code`
- **Reasoning Effort:** `default`
- **Date:** `2026-11-18`

## Original Build / Review Notes

# Decisions (event 2, lighthouse cat)
- Tools (4): soft pastel (storm, sea, glow, walls), coloured pencil (fur, wood, fine detail), vine charcoal (darks), white chalk (lightning, foam, rain, lamp highlights). Paper: dark blue-grey pastel paper with a strong honeycomb tooth (Mi-Teintes-like), simulated as a height map.
- Kept Zach's suggested combination: it covers every surface in the scene and the paper tone does the midtone work.
- Composition: frontal one-point view into the deep stone window recess (VP 1920,600). Cat curled on the sill left of centre, head toward the lamp; lamp right of centre; mug front right. Lightning over the cat (upper left-centre), lighthouse beam sweeping out to the right horizon, waves exploding on rocks at lower right and left of the glass.
- 90s OAV feel: cel-like two/three-tone shading ramps on the cat, saturated cyan/violet/magenta storm, gold lamp bloom, cyan rim light from the lightning, little four-point glints.
- The two stories are used only for feeling (warm watchfulness, a calm protector, a light left on); nothing from them is drawn. Avoided: afghan squares, couch, TV, phone, truck, porch light, radio. Blanket is indigo wool with cream stripes.
- Mug has a faint thread of steam: a sign someone is up and keeping watch, without drawing the keeper.
- Blanket changed from indigo to cream wool with an indigo and red edge stripe: the indigo version vanished into the shadow under the cat.
- Dropped the hanging blanket flap: at every size it read as a box or curtain, not cloth.
- Every scene section reseeds its own RNG stream, so later fixes do not reshuffle earlier marks; the whole drawing is still deterministic.
- Tour made from drawing.png with ffmpeg only: a per-frame perspective warp (subpixel, so no zoompan jitter) then a lanczos downscale to 1920x1080. Stops: cat face, lamp, lightning. Silent AAC track.
- Kept the colour tests on the bottom-right margin and a rubbed-out first ear as deliberate traces of the hand.
