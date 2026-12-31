# reef (cuttlefish): what did not come from our own code

- Noise (`noise1` with `_g` in `src/reef/lib.py`, for the relief of skin, rocks and sand): the same twelve directions and the same soft curve as "Improved Noise" by Ken Perlin, 2002, https://mrl.cs.nyu.edu/~perlin/noise/ (the page names no license: unknown). Ours is written in Python and mixes numbers where his has a table. Our code does not name him.
- Melting two forms together (`smin` in the same file): the same formula as the quadratic one of Inigo Quilez, https://iquilezles.org/articles/smin/ (MIT license for the code on his pages). Our code does not name him.
- Three constants that mix numbers (374761393, 668265263, 2654435761, same file): from xxHash, Yann Collet, https://github.com/Cyan4973/xxHash, BSD 2-Clause.
- Everything else: nothing. Cuttlefish, shell laptop, shrimp, fish, rocks, sponges, kelp, sea star, dolls, jars, sand, water, waves and light are computed by our own Python (src/reef). No downloaded models, scans, photographs, textures, HDRIs, motion capture or fonts, no AI pictures.
- Shapes, sizes, colors and movement of the animals were typed in by hand, no species is named. The same goes for how fast the water swallows each color (src/reef/water.py, EXT) and for the refractive indices: neither code nor notes name a table, picture or paper as a source.
- The letters on the screen are our own signs, drawn as strokes by src/common/post.py, not a font.
- The picture on the screen in the film is our own shot of the moth (see moth). It is not in the model file, a few computed lamps stand in its place.
- Programs that computed, nothing of them is in the model: Blender 5.2 (with its openvdb module, for the cloud of sand), Python with numpy, numba, scipy, scikit-image (marching cubes) and Pillow.
