# Sources and credits

Everything seen in the film is made by the scripts in this folder, from the two public sources below. There are no downloaded textures, photographs or scans of real people, and no AI-generated pictures or video.

## Shapes

- **Her head:** [ICT-FaceKit](https://github.com/ICT-VGL/ICT-FaceKit) by the USC Institute for Creative Technologies, MIT licence. She is an invented mix of its 100 identity shapes, picked by a random number, and nobody real. Skin, eyes, hair, shirt, water and room are our own.
- **Molecules:** [RCSB Protein Data Bank](https://www.rcsb.org/), public domain (CC0). The surfaces are computed from the positions of the atoms.
  - DNA place: 1BNA (DNA), 1AOI (DNA on its spool), 2HHB, 1TUB, 1ATN and 3KIN (small proteins).
  - Cell place: 3J2U (cable with motor head), 1ATN (thread), 7R5K (gate in the wall of the nucleus), 4UG0 (ribosome), 1XI4 (cage), and the crowd 1AON, 1RYP, 1F52, 1U8F, 1T5A, 1I10, 2CG9, 1ALD, 2AKZ, 1A4O.
- **Red blood cell:** the measured profile published by Evans and Fung in 1972, used as a formula.

## Sound

- **Piano:** generated with ElevenLabs Music from a written plan (`sound/eleven/piano.py`, take E).
- **Everything else:** recordings from [freesound.org](https://freesound.org), all CC0. They are named one by one, with what each is used for, in [sound/CREDITS.md](sound/CREDITS.md). That file also covers the versions A to D and F, which are not in the film.

## Programs

Blender 5.2.1 (Cycles), Python with NumPy, SciPy, Numba, scikit-image, OpenCV, gemmi, OpenEXR and OpenColorIO, and FFmpeg.
