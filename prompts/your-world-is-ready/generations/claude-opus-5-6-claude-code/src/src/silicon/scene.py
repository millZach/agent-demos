"""`silicon` at any second: the first chip (die) before 26.45 s, the bigger chip (big) after."""
SWITCH = 26.45
LOADED = [None]                       # the part that is built. The two have different units, so the camera belongs to the part, not to the second


def part(t):
    return "die" if t < SWITCH - 1e-6 else "big"


def CAMERA(t):
    """also for the pictures before and after (the blur of the last picture of `die` ends after the switch, that of the first picture of `big` begins before it)"""
    return LOADED[0] or part(t)


def load(sc, t, q="draft"):
    LOADED[0] = part(t)
    if LOADED[0] == "die":
        from silicon import die as place
    else:
        from silicon import big as place
    return place.load(sc, t, q)
