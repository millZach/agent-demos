"""Finished piano recordings laid on the film. One cut: from s, to s in the recording; the note near second `hit` of the recording falls exactly on film second `film`; fade in, fade out, gain dB, send to the wide space dB; and, if a gap follows, how long the last note rings on."""
TAKES = dict(
    # ElevenLabs, close felt grand, D major. The first phrase is moved forward in two parts, so that its first note is on the lub
    D=dict(file="eleven/D.npy", hold=-15, ratio=1.5, ride=[(0, 0), (12, 0), (14, 0), (45, 0), (46.2, 0), (50, 0)], cuts=[
        (3.00, 8.80, 3.26, 3.00, .02, .30, 1, -22, 2.3), (8.80, 10.78, 8.88, 9.90, .02, .30, 1, -22, 2.5), (10.78, 43.0, 21.81, 24.31, .02, 1.0, 0, -22),
        (3.24, 5.95, 3.26, 46.30, .002, .4, 2.5, -14, 1.2), (30.50, 34.4, 30.56, 46.30, .002, .6, -5, -20)]),              # home: the first notes again, now with the deep one under them
    # ElevenLabs, concert grand with very soft strings, F major. No cut until the snap
    E=dict(file="eleven/E.npy", hold=-15, ratio=1.5, cuts=[
        (1.30, 45.2, 1.55, 3.00, .02, .5, 0, -30),
        (1.52, 4.80, 1.55, 46.30, .002, .4, 4, -18, .6), (32.17, 36.0, 32.20, 46.30, .002, .6, -7, -22)]),
    # Debussy, Clair de lune, played by Laurens Goedhart, 2011 (CC BY 3.0). The long cut is one unbroken stretch of the performance: its climax ends at 28.2, its lonely high answers fall into the atom
    F=dict(file="lib/clair/c1.npy", hold=-16.5, ratio=1.6, cuts=[
        (2.20, 9.75, 2.42, 3.00, .06, 1.7, 9, -16), (70.62, 96.30, 70.86, 10.66, .03, 1.2, 0, -14),
        (63.50, 64.42, 63.60, 39.00, .02, .55, -2, 3),       # one low octave, alone
        (2.38, 4.30, 2.42, 46.30, .003, .5, 13, -14), (290.18, 290.56, 290.25, 46.30, .003, .12, 11, -14, 1.9),
        (295.72, 299.2, 295.84, 48.42, .02, .6, 11, -14)]),  # the last chord of the piece
)
