# Sources and credits

The square, the people and their clothes, the kitchen, the cat, the moth, the reef, the fifteen rooms of the wall, the chips, the galaxies and the Earth on the billboard were made by the code in this folder. There are no downloaded models, scans, photographs, textures or skies, and no AI pictures. From other people come only these things:

| What | From | License |
|---|---|---|
| How the people in the square walk and stand, and the timing of the woman's stretch | [CMU Graphics Lab Motion Capture Database](http://mocap.cs.cmu.edu), BVH version by Bruce Hahne from [cmu-mocap](https://github.com/una-dinosauria/cmu-mocap) | free for research and commercial projects |
| How large people are: averages only, no single person's data | [ANSUR II](https://www.openlab.psu.edu/ansur2/), 2012 Anthropometric Survey of U.S. Army Personnel, OPEN Design Lab, Penn State | public data files, the page names no license |
| Typefaces on signs, shops, labels and screens | [Google Fonts](https://github.com/google/fonts), list below | SIL Open Font License 1.1 |
| Colors of thin layers on bare silicon: 28 numbers | Wyman, Sloan and Shirley, [Simple Analytic Approximations to the CIE XYZ Color Matching Functions](https://jcgt.org/published/0002/02/01/), 2013 | paper under CC BY-ND 3.0 |
| Hue of the repeated rooms: two small tables | [OKLab](https://bottosson.github.io/posts/oklab/) by Björn Ottosson | public domain or MIT |
| Noise in rocks, skin, sand and ice | same form as [Improved Noise](https://mrl.cs.nyu.edu/~perlin/noise/) by Ken Perlin, 2002, written anew in Python | the page names no license |
| Soft joins between two forms | same formula as the [smooth minimum](https://iquilezles.org/articles/smin/) of Inigo Quilez | MIT |
| Repeatable chance: steps and constants | [splitmix64](https://prng.di.unimi.it/splitmix64.c) by Sebastiano Vigna, [xxHash](https://github.com/Cyan4973/xxHash) by Yann Collet | public domain, BSD 2-Clause |

The motion capture asks for this sentence: "The data used in this project was obtained from mocap.cs.cmu.edu. The database was created with funding from NSF EIA-0196217."

**Typefaces:** Abril Fatface, Anton, Archivo Black, Barlow Condensed, Bebas Neue, Cormorant Garamond, IBM Plex Mono, Inter, Jost, Libre Baskerville, Limelight, Pacifico, Playfair Display, Poppins, Rye, Yeseva One. The font files are not in this archive. To build the film again, put them from Google Fonts into `src/common/fonts`.

**Recordings:** The movement files are not in this archive either. `sources/walkers.md` names the 58 the square uses, `sources/woman.md` those of the woman.

**Origin not known:** Some numbers were typed in by hand from general knowledge, for example refractive indices, colors of metals and usual sizes of a face.

**Names on the signs** are invented. The street signs carry real New York names.

**Sound and music:** GPT-6.3 Astra from OpenAI made the waltz and every sound. Nothing came from a sound library. The recordings are not in this archive, the briefs and the mixing code are in `sources/sound`.

**Programs:** Blender 5.2.6 with Cycles, OptiX and OpenImageDenoise, Python with NumPy, SciPy, Numba, PyTorch, scikit-image and Pillow, FFmpeg.

More about every part, and the order in which its code runs, is in the folder `sources`.
