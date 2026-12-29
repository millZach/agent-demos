# Nightbrew production prompts

The source was a screenshot of an illustrated fantasy wizard in a square viewer. The first two built-in ImageGen calls produced the painting used for the ellipse fit. The other three supplied paint for the animation rig. The short hand correction in the original brief refers to the animated wrist, which was subsequently rebuilt in code.

## Built-in ImageGen

### Square study from the supplied screenshot

```text
Use case: style-transfer. Make one full-bleed SQUARE 1:1 high-resolution illustrated artwork, ideally 2048 x 2048.
Image 1 is the edit target. It is a screenshot of a much smaller square artwork. Use only the artwork in its middle. Completely discard the black side bars, top and bottom margins, mouse arrow, loading cursor and all of the viewer controls. Let the four edges of the original square artwork become the four edges of the output.

Lovingly rebuild this very same picture as a much sharper, richly detailed nocturnal fantasy illustration. Preserve the distinctive character design, proportions, camera, pose, shapes, bright pools of color and the mystery of the original. It should feel like discovering the original master painting for this retro game scene. Beautifully controlled gouache and ink on a dark ground with chiseled, confident contours, tiny hand-painted highlights, convincing sculptural depth, delicate layered textures. Keep large quiet areas of midnight blue-black shadow. Retain radiant soft neon halation around the intensely lit cores while allowing crisp silhouettes and exquisite small material detail. No low resolution artifacts, no defocus over the subject.

Match the reference's spatial layout very closely. Head-on at workbench height, slightly looking into the brew. A small, charming, startled old wizard at the CENTER behind a big blackened round iron cauldron. A very broad floppy dark indigo pointed wizard hat melting into the dark rafters with the wide luminous textured aqua underside of its brim arcing across the upper third. Oversized perfectly round aqua-rimmed spectacles over two huge dark expressive oval eyes, tiny glints of reflected pink and cyan potion light in the lenses, a small nose and a tiny open surprised mouth, chunky scalloped silver-white moustache and tapered bushy beard with distinct curling tufts lit turquoise from below. Keep his face sweet and peculiar, not a realistic human. Deep ultramarine blue robe and luminous blue hands. At picture left one hand grips a thin crooked dark staff leaning up to a brilliant white floating orb in an ornate claw-like head at the upper left. At picture right his other hand is raised, palm up in a loose questioning gesture, clean distinct curled fingers. The central dark rounded ladle handle rises from the glowing potion in front of the beard as in the source.
The large iron cauldron anchors the lower center, bright elliptical lip, rippling electric CYAN potion, a few tiny suspended cyan droplets and delicate curls of steam, reflected highlights on dark metal, a small vertical golden lozenge motif on its front. Frame the scene with the same crowded shadowy alchemist's shop: warm yellow hanging lanterns and a tiny pair of owl eyes high in the gloom, softly receding shelves of rainbow glass elixirs; glowing aqua, green, cobalt blue and hot pink glass flasks on the lower left, a brilliant fuchsia bottle at the right, a single slim lit candle, a rolled scroll, and the open illustrated bestiary with a little two-eyed creature sketch on the lower right. Reserve the sharpest edges and brightest glints for the glasses, beard and potion. Strong cyan uplight, deep blue-violet shadows, selective magenta rim light, small warm golden pools above. Keep the bold graphic readability of the source at thumbnail size. No text, words, title, frame, letters, logos or interface. No collage.
```

### Hand detail in the square study

```text
Use case: precise-object-edit. Image 1 is the edit target. Keep the complete square painting, camera, colors, cropping, vivid cyan and pink lighting, fine brushwork, creature, owl, glasses, beard, potion ripples, and every object exactly as they are. Make only ONE local anatomy repair:

Redraw ONLY the little cyan hand raised on the right side of the picture (the empty hand above the blue cuff at 74% across, 42% down). Give it the same charming blue proportions and painted contours as the hand on the staff. The wizard's left hand should be palm upward, partly facing us, as though asking 'what happened?', with a clear rounded opposing thumb at the inner left edge near his face, plus FOUR gently and separately curled soft rounded fingers of varying lengths, a shorter pinky on the outer right. Natural palm and knuckle folds, with lovely blue shadow between the fingers and a rim of fine pink light. Five digits total on this hand, articulated and very legible against the dark wood. Keep the wrist, cuff, gesture, hand scale, and everything outside the raised hand in place. Do not change his staff hand. No new object in his palm, no new effects, no letters or borders. Output the full uncropped 1:1 illustration at high fidelity.
```

### Empty shop

```text
Use case: precise-object-edit. Input 1 is the exact square edit target, a richly painted fantasy illustration. I need the empty background plate behind the wizard for animation. Remove only the ENTIRE wizard including all his clothes, head, hat, beard, hands, and the entire staff with its bright orb. Also remove the dark stirring spoon shaft from the liquid, leaving a smooth quiet surface of cyan potion. Paint in the revealed areas with deep midnight shadow, dark wood shelves and a few dim, unlit glass bottles matching the shadowy alchemy shop. Keep the area above and behind the pot dark and subdued for the character to stand in front later. No new foreground objects. Leave the round black iron cauldron, its enamel rim, the glowing cyan liquid, small gold lozenge on the front, tabletop, owl in its niche, glowing bottles, edge lights, little candle, scroll, book, and every other element outside the removed silhouette in EXACTLY the same positions with the same shapes and same color and lighting. Absolutely preserve the composition, camera, original brush texture, scale of everything and crop. Full square painting, no border or text.
```

### Beard and closed eyelids

```text
Use case: precise-object-edit. Image 1 is the square illustration to edit. Create a matching animation reference plate showing what is UNDER the dark spoon and what the eyelids look like shut. Use the EXACT same drawing and make ONLY these precise small edits. (1) Erase the black vertical stirring spoon in the center between the beard and the cauldron, and the thin green strap end dipping into the liquid. Fully reveal the pointed white-cyan locks of the wizard's beard down to just above the back rim of the cauldron, the glinting unbroken back rim and uninterrupted swirl of glowing cyan liquid. (2) Close the wizard's eyes behind his two round glass lenses, as in a contented blink. Preserve the brilliant round rims and reflected lights in identical positions. His mouth now makes a tiny pleased closed smile in the moustache. EVERYTHING else remains exactly the same, especially the shape, color, position and proportions of his head, hat, glasses, hands, staff, robe, cauldron, other objects and background. Precisely match existing light and brushwork. No new letters or objects. Same square uncropped full image.
```

### Garment

```text
Use case: precise-object-edit. The attached square painted fantasy illustration is the edit target. Make a painted garment texture for animation. Show ONLY the wizard's midnight blue and ultramarine tunic, matching sleeves with their embroidered cuffs, crossed green leather apron straps and small brass buckles, floating in exactly their same position, shape and scale against a plain deep navy background. No person or figure wearing the clothes, like a costume on an invisible mannequin with empty neck opening and open cuffs. Reveal the fabric normally covered by the beard and cauldron. The image MUST match the reference position: frame stays square and same crop. From the original camera angle, shoulders span x=34% to 66% and start at y=40%, the wide empty cuff on picture left is at x=29%, y=51%, and the empty cuff on picture right is x=71%, y=48%, making the arm on viewer's right lifted. The two gold strap buckles lie at x=42% and 60%, y=52%. Shoulders slope naturally to a dark open round neck at x=51%, y=40%. Center of robe is an ornate blue chest with subtle stitched stars and leafy scrolls in darker indigo. Fabric continues to the bottom. Rich ultramarine folds and seam details, thin reflected cyan light on the lower-facing edges, fine gold and teal-green details, restrained fuchsia rim on the right. Retain the exact blue sleeves' embroidery, colors and painted look. Leave plenty of empty nearly black navy space at the top and sides as specified. No hat, head, face, beard, hands, skin, cauldron, scenery, staff, hangers, letters or frames. Square image.
```

## Sound

GPT-6.3 Astra used the Sound plugin in Codex. Syrup is the selected take. Orbit was auditioned with the same preview. Durations are in seconds.

### Syrup

```json
{
  "seconds": 20,
  "caption": {
    "description": "Original instrumental late-night psychedelic dub funk. 96 BPM, steady 4/4, eight bars long, seamless loop. A small wizard is cooking up a very weird potion. The lead character here is a fat elastic slapped analog bass riff that bends down, answers itself, and keeps the head nodding. Smoky minor-key groove with authentic live-feeling loose boom bap kit, crisp rimshots, little ghost notes, and an off-beat wah-wah electric clavinet, queasy woozy stereo space echoes. Strong distinct bass and drums from the first instant. In the middle it swirls into a goosebump-inducing technicolor climax with creamy psychedelic electric guitar harmonics bending into a waterfall of pitched electronic droplets then comes back to the same riff. Lush, strange, exceptionally groovy and playful, hi-fi, no voices or singing. No count-in, no fades, no final cadence, play right across the loop point.",
    "genres": [
      "psychedelic funk",
      "dub",
      "trip hop"
    ],
    "instruments": [
      "electric bass",
      "wah clavinet",
      "electric guitar",
      "tape echo",
      "live drums"
    ]
  },
  "sections": [
    {
      "start": 0,
      "end": 7.5,
      "description": "The warm funky bassline and skanking keys riff firmly in the pocket. Swirling trippy delays and a few little sci-fi chirps."
    },
    {
      "start": 7.5,
      "end": 12.5,
      "description": "The same bass riff continues. Glassy pitches spin higher and faster into a spiraling reverse swell rising to a tiny gap."
    },
    {
      "start": 12.5,
      "end": 15,
      "description": "Huge psychedelic bloom with an expressive bent guitar note, a deep bass slam, sparkling falling electronic droplets. Keep the beat."
    },
    {
      "start": 15,
      "end": 20,
      "description": "Slide back to the original warm bass and drums groove from the first bar. End mid-performance, seamless back to that same looping phrase."
    }
  ]
}
```

### Orbit

```json
{
  "seconds": 18.8,
  "caption": {
    "description": "Original instrumental psychedelic bass music with a hypnotic burbling half-time groove. 128 BPM, 4/4, exactly ten bars in a continuous DJ loop. This is for a tiny mad alchemist brewing a luminous, impossible potion. A warm, muscular deep rounded rubbery analogue bassline plays a syncopated, instantly recognizable original short riff with octave leaps, slips and filter wobbles. Tight dry punchy kick, crisp shuffling hats and a cracking backbeat. A liquid acid sequencer bubbles in the gaps, glistening stereo dub echoes float out and curl back, playful twinkly high synth motifs with tape bends. Colorful wonky space funk, seductive and a little mischievous, a big clean modern mix, lots of low-mid presence, no voices or vocals. Same beat and bass pulse throughout. No fade, no cold intro, no final chord, continuous groove at both ends so two middle sections can loop cleanly.",
    "genres": [
      "psychedelic electronic",
      "space funk",
      "bass music"
    ],
    "instruments": [
      "analog bass",
      "drum machine",
      "acid synth",
      "phaser",
      "tape delay"
    ]
  },
  "sections": [
    {
      "start": 0,
      "end": 5.625,
      "description": "Already deep in the pocket on beat one. A distinctive wet elastic funky synth bass riff and crisp drums interlock hypnotically. Playful hollow synth pops."
    },
    {
      "start": 5.625,
      "end": 11.25,
      "description": "Same tempo and groove, escalating rippling high arpeggios spin and climb, a swirling liquid filter slowly opens then a quick suction sound leads to the release."
    },
    {
      "start": 11.25,
      "end": 15,
      "description": "Brilliant psychedelic eruption on the downbeat, huge deep grooving bass drop under an ecstatic iridescent pitch-bending lead that sprays sparkling dub echoes left and right, drums still locked."
    },
    {
      "start": 15,
      "end": 18.8,
      "description": "Return to the identical bass hook and drums from the opening bars and keep playing right through the cut, perfectly loopable."
    }
  ]
}
```

### Foley and effects

#### boil.wav

```json
{
  "seconds": 7.5,
  "caption": {
    "description": "Intimate stereo foley recording, small cauldron of syrupy bubbling potion. Quiet constant liquid swirling under irregular individually distinct hollow deep glups, round wet blops rising from the depths and a few tiny high fizzy surface pops. Warm, playful, soft low middle register, real liquid, varied small and large bubble sizes, no machinery, no voice, no music, almost no room reverb. Ongoing loop with similar density at both ends."
  }
}
```

#### pour.wav

```json
{
  "seconds": 3.6,
  "caption": {
    "description": "A short very close, clear studio recording of a little glass flask tipping into a larger bowl of water. At 0.25 seconds a thin stream begins, it pours with two distinct hollow glugs, a thin shimmering liquid trickle, tiny splashes, slows at second 2.5 then a few separate final wet plinks and quiet. Air and fluid in glass, no glass hit, just this pour. No music, no voice."
  }
}
```

#### pop.wav

```json
{
  "seconds": 1.2,
  "caption": {
    "description": "One satisfying cheeky cork pop from the narrow neck of a small glass potion flask, close studio foley. Tiny friction squeak followed immediately at 0.3 seconds by a single beautifully round resonant soft hollow pwock, a wisp of escaping air, then silence. No crash, no clink, no music, no speech."
  }
}
```

#### rush.wav

```json
{
  "seconds": 4.2,
  "caption": {
    "description": "One fantasy liquid magic eruption, a polished stereo cinematic sound effect. A whirlpool rushing inward in reverse with a deep suction swell that lasts for 1.15 seconds, then a very clear single weighty wet bursting impact, a geyser of fizzy splash and silky sparkling droplets rushing outwards left and right and decaying into tiny crystal flecks by 4 seconds. Punchy, playful, wide, underwater and airy textures together. No sustained tones, no music, no voices, no percussion."
  }
}
```
