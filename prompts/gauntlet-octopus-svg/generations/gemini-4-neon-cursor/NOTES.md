# Gemini 4 Neon (xhigh) — Build Notes

- **Prompt:** [`gauntlet-octopus-svg`](../../prompt.md)
- **Model:** `gemini-4-neon`
- **Harness:** `cursor`
- **Reasoning Effort:** `xhigh`
- **Date:** `2026-11-19`

## Original Build / Review Notes

# NOTES — Octopus Riding a Unicycle While Playing an Accordion

## Style Chosen & Why

I went for a **golden-hour storybook / *bande dessinée* editorial illustration** set on a **sunset coastal boardwalk pier**:

- **Palette & Figure-Ground Separation**: A deep twilight-indigo to apricot-gold sunset sky (`#1A2444` → `#DC715B` → `#FDE5A8`) transitions into a cool Prussian-teal ocean band (`#2D5775` → `#122638`) right behind the hero. Placing a warm Pacific coral-vermilion octopus (`#FFA26B` → `#E25041` → `#8B213A`) and a teal-enamel/brushed-brass unicycle against that cool sea and warm horizon makes every silhouette read instantaneously, even at thumbnail scale.
- **Linework & Lighting**: Warm espresso-plum ink contours (`#241526`, never harsh `#000000`) with weighted hierarchy (`3.6–4.2 px` hero outlines, `2.0–2.8 px` mechanical details, `1.2–1.6 px` distant textures), paired with directional sunset rim highlights (`#FFD993`) along the sun-facing left edges and warm ambient halos from the Victorian pier lamps and overhead café string lights.
- **Setting**: A coastal pier feels joyful, theatrical, and natural for an accordion-playing octopus: setting sun with rippling water reflection cone, silhouetted harbor headland and pulsing lighthouse, gliding gulls, slow-parallax bay sailboats and timber pilings, exact-speed wooden pier railing with hemp rope swags, Victorian iron lamps with drifting lantern motes, festive overhead string lights, and perspective cedar boardwalk planks with nailheads and under-pier cross-bracing.

## Key Design & Engineering Decisions

- **Pure SMIL Timeline (Zero JS, Zero Fonts, Zero Rasters, Zero Links)**: Every motion—wheel rotation, counter-rotating level pedals, scrolling boardwalk and parallax harbor, fan-hinged pleated accordion bellows, torso sway, mantle lag wobble, blinking eyes, smiling mouth swell, 8 morphing tentacles with ~63 tangent-aligned 3D suckers, and 6 floating musical notes—runs on one unified SVG SMIL clock over an exact **8.0-second seamless loop** (all sub-periods strictly divide 8.0 s: `1.0s`, `1.6s`, `2.0s`, `4.0s`, `8.0s`).
- **Zero-Skate Rolling Physics**: Outer tire radius is set to `R_tire = 137.50987 px` so one full clockwise revolution (`2.0 s`, 4 revolutions per loop) covers `2 * pi * R_tire = 864.000 px`. The repeating 16-plank boardwalk tile and pier railing/lamp tile are exactly `864 px` wide and scroll `-864 px` every `2.0 s`, locking the tire tread to the wooden planks with `0.000 px/s` slip.
- **Mechanically Real Unicycle**: Split across 3D depth planes (far crank/pedal & far fork behind the wheel; wheel with 36 tread blocks, cream whitewall, brass rim, 16 crossed tangent-laced spokes, brass nipples, and brass valve stem in center; near fork blade, bearing housing, fork crown, brass collar, chrome seatpost, and stitched leather saddle; near forged crank and pedal in front of the fork). Both pedals use exact nested opposite-sign `<animateTransform type="rotate">` (`+360°` parent crank, `-360°` child pedal) so they remain strictly horizontal at every instant.
- **Eight Countable Arms, Each With a Clear Job**:
  1. **Arm 1 (Far Pedal)**: Behind the wheel, pressing firmly onto the far horizontal pedal.
  2. **Arm 2 (Near Pedal)**: In front of the wheel and near crank, pressing firmly onto the near horizontal pedal.
  3. **Arm 3 (Seat-Post Anchor)**: Helically wrapped behind and in front of the gleaming chrome seat post below the saddle, ending in a curled tip above the fork crown.
  4. **Arm 4 (Accordion Bass Side)**: Sweeps up from the lower torso, threads physically underneath the cognac leather bass hand-strap, and works the 18 pearl bass buttons.
  5. **Arm 5 (Accordion Treble Keyboard)**: Reaches behind the right side of the accordion and wraps around the outer rim onto the 10 ivory and 7 ebony piano keys.
  6. **Arm 6 (High-Left Balance)**: Sweeps far left-up into the sunset sky with phase-lagged wave follow-through and a curled spiral tip.
  7. **Arm 7 (Low-Left Flourish)**: Sweeps low-left over the ocean, phase-offset `+1.35 s` from Arm 6 for organic counterpoint.
  8. **Arm 8 (High-Right Waving / Conductor)**: Arches triumphantly up-right above the accordion, waving alongside the floating musical notes.
- **File-Size Architecture (< 300 KB)**: Reusable `<defs>` + `<use>` instancing for scrolling boardwalk/railing/bay tiles and 3-tier shaded sucker cups, compound bellows paths (all 7 lit pleats in one `<path>`, all 7 shaded pleats in one `<path>`), C1-smooth midpoint-quadratic Bezier arm contours (`Q`) with compact integer keyframes, and whitespace trimming brought the final `octopus.svg` down from an initial 831 KB draft to **298,492 bytes (291.5 KiB)**.

## What Was Hardest

1. **Keeping 8 Organically Morphing Tentacles + Suckers + Moving Pleated Bellows Under 300 KB**: Initial cubic-Bezier prototypes with inline tiled backgrounds hit 811 KiB. Switching scrolling tiles to `<use>` symbols, folding 14 bellows facet elements into 2 compound animated paths, adopting C1 midpoint-quadratic splines with inset bellies, and compacting integer keyframe strings cut over 530 KB without sacrificing visual richness.
2. **Preventing Clippings, Detached Caps, and Face Occlusion Across the Full Cycle**:
   - **Round 1 → Round 2**: Initial accordion shoulder straps crossed directly below the eyes; rerouted the right shoulder strap behind the torso and curved the left chest strap (with brass buckle) cleanly below the smiling mouth. Initial piecewise spiral tips on Arms 6–8 had kinks at the transition; replaced them with an arc-length-integrated curvature solver (`build_curled_arm_spine`) for smooth zero-kink living spirals. Opened up the eyes, lifted the brows, and added a joyful singing grin. Fixed non-divisor gull durations (`1.3333s` → `1.6s`/`2.0s`) to achieve bit-for-bit pixel-identical `t=0.00s` vs `t=8.00s` loop closure.
   - **Round 2 → Round 3**: Magnified close-up crops revealed the rigid 2-bone IK pedal knees swinging far forward into the bottom-left corner of the accordion bass box at top dead center, and the lower waist strap poking across Arm 2's hip. Replaced rigid 2-bone IK with an elastic muscular tentacle bow that preserves wide clear air beneath the accordion at every crank angle, moved the waist strap behind the torso, and enlarged the suckers slightly for crisp readability.
   - **Round 3 → Round 4**: Magnified accordion crops caught a subtle 2 px dark edge seam where Arm 5 wrapped from behind the treble box onto the piano keys; tangent-matched the behind-the-box reach to an open-base front wrap for a seamless 3D curl onto the keys.

## Known Issues

- **Discrete Keyframe Chord Approximation on Pedal Arms**: Arms 1 and 2 morph via linear SMIL interpolation across 28 keyframes per 4.0 s cycle (14 per wheel revolution). Between keyframes, a point tracing the `r = 74 px` crank circle deviates theoretically by up to ~1.8 px from the exact circular arc—imperceptible in 60 fps playback, with both tips staying visually planted on the rubber pedal treads throughout.
- **Size Margin**: At `298,492 bytes` (`291.5 KiB`), `octopus.svg` satisfies both the decimal 300,000-byte and binary 307,200-byte interpretations of 300 KB, though with modest headroom (~1.5 KB below 300,000 bytes).
- **SMIL Support Requirement**: Because the brief forbids JavaScript and uses pure SVG animation, animation playback requires a standard SVG SMIL-capable browser (verified in Chromium 152 with zero errors; supported in Chrome, Firefox, Edge, and Safari).
