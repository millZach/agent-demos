# Sources, family `hands`

Nothing was downloaded into the film file: no models, no textures, no HDRIs. The one picture used by the skin
(`tex/HND_skin/HND_height_*.png`) is computed by `height.py`.

Base form: the arrays of our own earlier hand model (the adult hand of the project "Realistic Human Hand Anatomy", also built in code, by GPT-6.2 Astra), reshaped in code into a child's hand
(`geom.py`: smoothing, bone lengths, width and depth of every finger, back of the hand, thumb root, nails). Rig, weights near the thumb,
clips and materials are made here.

Photographs used only for looking and comparing (kept on the laptop in `ref/hands`, never on the farm, never in the film):

- "Playing with hands.JPG", Wikimedia Commons, CC BY-SA 4.0, https://commons.wikimedia.org/wiki/File:Playing_with_hands.JPG (back of an open child's hand, main comparison)
- "How children clap.jpg", Wikimedia Commons, CC BY-SA 4.0, https://commons.wikimedia.org/wiki/File:How_children_clap.jpg
- `ref0`-`ref4`, `k00`-`k12`: smaller pictures of children's hands from Wikimedia Commons / Openverse, for looking only
