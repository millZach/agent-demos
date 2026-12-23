"""The map of the film (60 pictures a second). No Blender, no numpy.
Since 21:40, 22 December the film is 46 bars long (107.4 s): Zach found the other worlds much too fast and some passages abrupt. Nothing was built again for that: every part keeps its own clock, but the film
walks more slowly through it where something opens or where we fly through a world. So a film frame shows a part at an OWN time that need not be a whole frame.
  own(part, F)   own frame (a number with a fraction) that film frame F shows; own / 60 = the part's seconds, on which everything in it was built
  rate(F)        how fast the part's clock runs there (1 = as built, .5 = half as fast)
  old(F), new(G) film frame of the first, 79.3 s long version <-> film frame now; old_s, new_s the same in seconds
Raw pictures are stored under their FILM frame: out/<name>/<part>/<F>.exr (src/render.py <part> <frames> --film). Without --film render.py takes and writes own frames, for looking at a part by itself.
Where two parts overlap both are rendered, and one passes into the other (night sky into night sky)."""
B = 3600 / 102.75                                    # frames in one beat of the music (35.04); a bar has four
# own frame + SHIFT = frame of the old film
SHIFT = dict(space=0, time=140, worlds=140, eye=420)
# Our eyes jump to another place, unseen, at these frames of the old film: into worlds 1 to 7 and the gold (worlds/way.py ENTER + 140), into the cup and into the body (eye/path.py JUMP1, JUMP2 + 420)
JUMPS = [2767.5, 2872.5, 2977.5, 3082.5, 3153.5, 3223.5, 3293.5, 3362.5, 3564.5, 3836.5]
# But a new world begins for the viewer when the last of the ring leaves the edge of the picture, some frames earlier: this is what falls on the beat, with its chord (advice of Astra, 21:55; read off the pictures)
SEEN = [2761, 2862, 2961, 3070, 3136, 3210, 3284, 3351]
MORE = 1682                                          # frames more than before, at the end
# (film frame now, frame of the old film[, speed there]). Between them a smooth monotone curve; before the first and after the last the clock runs as built.
KNOTS = [(62 * B, 62 * B, 1.0),                      # the river of stars, the butterfly has gone ahead
         (66 * B, 2254), (68 * B, 2281),             # the heart of the last star opens on beat 66, we are through on 68: six beats instead of three
         (78 * B, 72.5 * B),                         # wings, tree, our own trail, the tower; the bud begins to rise
         (88 * B, 77 * B),                           # the bud has opened into the flower of worlds
         *zip([k * B for k in (92, 98, 104, 110, 116, 122, 128, 133)], SEEN),      # six beats (3.5 s) for every world, five for the last
         (136 * B, 3399),                            # the great eye is wide open where the melody is left alone
         (101.5 * B + 1530, 101.5 * B, 1.0),         # we have gone through its iris. Then our face, as built
         (108.3 * B + 1530, 108.3 * B, 1.0),         # drop 2 (beat 152): the cup tips, the light is over our eyes on beat 153
         (160 * B, 3951), (4014 + MORE, 4014, 1.0)]  # on beat 160 the last eye opens on the room; from 94.9 s on as built
FRAMES = 4760 + MORE
LAST = FRAMES - 1
SECONDS = FRAMES / 60


def _slopes(knots):
    x = [k[0] for k in knots]; y = [k[1] for k in knots]; n = len(x); h = [x[i + 1] - x[i] for i in range(n - 1)]; d = [(y[i + 1] - y[i]) / h[i] for i in range(n - 1)]; m = [0.0] * n
    for i in range(n):
        if len(knots[i]) > 2: m[i] = knots[i][2]
        else: a, b = 2 * h[i] + h[i - 1], h[i] + 2 * h[i - 1]; m[i] = (a + b) / (a / d[i - 1] + b / d[i])          # between the speeds of both neighbours, never past them
    return x, y, m


def old(F):
    if F <= _x[0]: return float(F)
    if F >= _x[-1]: return float(F - MORE)
    i = max(k for k in range(len(_x) - 1) if _x[k] <= F); h = _x[i + 1] - _x[i]; u = (F - _x[i]) / h
    return _y[i] * (1 + 2 * u) * (1 - u) ** 2 + _m[i] * h * u * (1 - u) ** 2 + _y[i + 1] * u * u * (3 - 2 * u) + _m[i + 1] * h * u * u * (u - 1)


def rate(F): return (old(F + .5) - old(F - .5))


def new(G):
    if G <= _y[0]: return float(G)
    if G >= _y[-1]: return float(G + MORE)
    a, b = _x[0], _x[-1]
    for _ in range(60):
        c = (a + b) / 2
        if old(c) < G: a = c
        else: b = c
    return (a + b) / 2


def old_s(t): return old(t * 60) / 60
def new_s(t): return new(t * 60) / 60


# every jump has to fall exactly half way between two film frames, where the shutter is shut: the curve is moved there by less than half a frame
_x, _y, _m = _slopes(KNOTS)
_x, _y, _m = _slopes(sorted(KNOTS + [(int(new(g)) + .5, g, rate(new(g))) for g in JUMPS]))


ROOM_END, SPACE_BEGIN = 1752, 1740                   # they overlap: both show the sky over the open roof, petals and the golden heart of light (since 21:55; before: 1788, 1776)
_f = lambda own, part: new(own + SHIFT[part])
_a = lambda G: int(-(-new(G) // 1))                  # first film frame at or after a frame of the old film
#         part    first film frame        last
PARTS = [("room", 0, ROOM_END),
         ("space", SPACE_BEGIN, _a(2242) - 1),
         ("time", _a(2242), _a(2647.5) - 1),               # own 2508: the lotus is half open, both parts show the same flower (since 22:09; before: 2522)
         ("worlds", _a(2647.5), _a(3362.5) - 1),
         ("eye", _a(3362.5), _a(3935.5) - 1),
         ("room", _a(3935.5), LAST)]
JOINS = [p[1] for p in PARTS[1:]]


def own(part, F):
    if part == "room": x = old(F) - (420 if F > 3000 else 0)
    else: x = old(F) - SHIFT[part]
    r = round(x); return float(r) if abs(x - r) < 1e-6 else x


def at(f):
    """[(part, number of the picture)] that show film frame f, the outgoing one first. Two only where parts overlap."""
    return [(n, f) for n, a, b in PARTS if a <= f <= b]


def mix(f):
    """How far the incoming part has taken over at film frame f, 0 to 1 (only where two overlap)."""
    k = [i for i, (n, a, b) in enumerate(PARTS) if a <= f <= b]
    if len(k) < 2: return 0.0
    lo, hi = PARTS[k[1]][1], PARTS[k[0]][2]; x = (f - lo + 1) / (hi - lo + 2); return x * x * x * (x * (6 * x - 15) + 10)


if __name__ == "__main__":
    for n, a, b in PARTS: print(f"{n:7s} film {a:4d} to {b:4d} ({a / 60:6.2f} to {(b + 1) / 60:6.2f} s)   own {own(n, a):8.2f} to {own(n, b):8.2f}")
    assert all(1 <= len(at(f)) <= 2 for f in range(FRAMES)), "a hole in the film"; q = [old(f) for f in range(FRAMES)]; assert all(b > a for a, b in zip(q, q[1:]))
    print(FRAMES, "frames", round(SECONDS, 3), "s; pictures to render:", sum(b - a + 1 for _, a, b in PARTS), "joins at", JOINS)
    print("beat  second   old film s  speed"); [print(f"{b:5.1f} {b * B / 60:7.2f}  {old(b * B) / 60:7.2f}   {rate(b * B):.2f}") for b in [60, 62, 63, 64, 65, 66, 67, 68, 70, 72, 74, 76, 78, 80, 82, 84, 85, 86, 88, 90, 92, 95, 98, 101, 104, 107, 110, 113, 116, 119, 122, 125, 128, 132, 136, 137, 138, 140, 142, 144, 146, 150, 152, 153, 154, 156, 158, 160, 161, 162, 184]]
