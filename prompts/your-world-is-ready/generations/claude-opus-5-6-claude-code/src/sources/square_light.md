# square_light (light, speed and the frozen copy of the square: 0 to 3.75 s, 37.23 to 40.48 s, and the wide pictures 3.25 to 8.25 s for the woman's laptop): what did not come from our own code

- Pictures, models, textures, lamps, measurements, data: nothing. No downloads, no AI pictures.
- Code of this part (`cache/wallc/light`, `src/people/finer.py`, `src/people/joined.py`): nothing. Written for this film. The ways it uses are generally known (one point per small cube to thin out a body, many small nets put into one large net, data kept on the card between two pictures). Code and notes name no book, paper, program or page for them.
- Made by the same helper, listed in `city_code.txt` and `clothes_code.txt`: the jackets, the child on the shoulders, wheelchair and stroller, the driver of the front cab. Patterns and forms: nothing from outside. Their bodies use the ANSUR II averages (see `clothes.md`), their movement is four recordings of the CMU database, 13_04, 40_12, 77_02 and 104_19 (address, license and the text they ask for: see `city.md`).
- Programs that computed:
  - Blender 5.2.6, Blender Foundation, https://www.blender.org, GPL 3 or later. With its renderer Cycles (Apache 2.0): draws all pictures of the square.
  - OpenImageDenoise 2.5.0, Intel, https://www.openimagedenoise.org, Apache 2.0, comes with Blender: takes the noise out of every picture. It is a trained network, but it only smooths what Cycles has drawn.
  - OptiX, NVIDIA, part of the driver of the graphics card (580.196.07), license of NVIDIA, not open: finds what a ray of light hits.
  - numpy 2.3.4, comes with Blender, https://numpy.org, BSD-3-Clause and others: all sums while drawing. For the jackets and the special people, outside of Blender: numpy, scipy and numba as in `clothes.md`.

What this part does

- Lamps: it adds none. The light of the square is the advertising, the windows, the sky, street lamps and head lamps, and they stand in `src/city`, `src/signs` and `src/people`.
- Light: Cycles' light tree (it picks lamps by chance, by how much they seem to matter) is switched off for the square, because it loses single lamps by chance (seen on the wall behind the sign INK). Without it the whole picture is .27 to .32 % darker (0.0, 2.0 and 39.0 s, 256 samples), one piece of wall 5 % at 2.0 s, and that steadily.
- Light: the big sign with the Earth begins evenly dark at 37.27 s and shows its cabinets and seams softly until 37.9 s, so that it fits the picture before (`src/signs/surface.py`).
- Movement: all keys between two pictures are straight. Blender without a window does not listen to that wish in its settings; the blur of the camera was 47 % too long (`_straight` in `src/common/move.py`).
- Speed: people are built as fine as the picture can show and no finer (`finer.py`), and stand together in a few large nets (`joined.py`). Cars of a kind share one net and one lacquer. The numbers of the 23 moving signs are worked out beforehand. What does not change stays on the card (word `keep`); so that nothing keeps an old blur, everything that ever moves is shifted by a hundredth of a millimeter in every picture (`nudge`).

The frozen copy, and why it is right

- The final draws the square from `cache/wallc/light/quick_final`, not from `src`, so that no late change can reach into half finished pictures. It is `src` plus ten places in five files (`city/hang.py`, `city/cab.py`, `people/cars.py`, `common/move.py`, `film/run.py`), all written down in `patches.py`.
- Made again from today's `src` (30 December 2026, 20:30 UTC, in memory): 223 of 226 files are the same, byte for byte. The other three are two files of notes and `common/post.py`, which was changed later and is not loaded when the square is drawn. `common/card.py`, the rules for sharing the card, is a link on purpose.
- Pictures from the live folder and from the copy, 1.0 and 39.0 s: .2 of 255 apart on average, 1.7 in the worst field. Kept data against pictures drawn afresh, 20, 40 and 60 pictures later: .35 on average, 1.7 in the worst field.
- `freeze.py check` compares all 1174 files that the square reads with the list made when it was frozen. The final asks it before every job of the square.
