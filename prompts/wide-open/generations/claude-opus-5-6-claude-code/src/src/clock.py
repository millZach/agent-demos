"""The film's clock. No Blender in here. t = film seconds, f = film frame at 60 frames a second (0 to 4199)."""
import math

FPS, FRAMES, BPM = 60, 4200, 137.0
BEAT = 60.0 / BPM            # .43796 s   the grid on which scenes, worlds, flowers and paths are placed. It stays.
BAR = 4 * BEAT               # 1.75182 s
# Since 17:40, 22 December the music is slower (Zach: handpan or strings, fewer beats a minute). 102.75 a minute: three of its bars fill one part of the film (7.007 s), so every part and
# both drops still begin on a bar line, and everything placed on the old grid falls on a sixteenth note. What dances, sways or pulses follows the music: beats(), pulse(), MUSIC.
MUSIC = BEAT * 4 / 3         # .58394 s   one beat of the music
MUSIC_BAR = 4 * MUSIC        # 2.33577 s  the film is 30 of these bars long, the drops are at bars 12 and 24


def T(bar):
    """Film time of the start of a bar. The film is 40 bars long."""
    return bar * BAR


# start of each of the ten parts: 0, 7.007, 14.015, 21.022, 28.029, 35.036, 42.044, 49.051, 56.058, 63.066
CUP, BLUE, BLOOM, THIRD, SPACE, TIME, WORLDS, LOOKING, HOME, SUNRISE = [T(4 * k) for k in range(10)]
END = 70.0


def beats(t):
    """Beats of the music since the start, with fraction. 7.007 s is beat 12, the first drop beat 48, the second beat 96."""
    return t / MUSIC


def smooth(a, b, t):
    """0 before a, 1 after b, eased in between."""
    if b == a:
        return float(t >= a)
    x = min(1.0, max(0.0, (t - a) / (b - a)))
    return x * x * (3 - 2 * x)


def smoother(a, b, t):
    x = min(1.0, max(0.0, (t - a) / (b - a)))
    return x * x * x * (x * (6 * x - 15) + 10)


def pulse(t, every=1.0, attack=.12, fall=.55, shift=0.0):
    """A soft swell on every beat of the music (every=1), half note (2) or bar (4): rises over `attack` of the step, then falls away. 0 to 1, no jumps."""
    x = (t / (MUSIC * every) - shift) % 1.0
    return smoother(0, attack, x) * (1 - smooth(attack, attack + fall, x)) if x > 0 else 0.0


def breath(t):
    """The breath of the room and of the trip: one full breath every two bars, 0 (out) to 1 (in)."""
    return .5 - .5 * math.cos(2 * math.pi * t / (2 * BAR))


def lerp(a, b, k):
    return a + (b - a) * k
