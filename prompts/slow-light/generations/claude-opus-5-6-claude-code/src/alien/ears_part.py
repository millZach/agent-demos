# ---- ears by their own time (seconds of the film): (time, how far open). Between two rows one even swing of the rays themselves, slow in, slow out, never past its end (the director, 22 December: every movement fluid, nothing that jerks).
# Seen of it: in our shadow up to own 5.5 s and from 12 to 14.7 s, in the water from own 20 s on; the rest nobody sees. The right ear lies back while the hand beside it is up, so that the shadow of the hand stands alone.
EARS = dict(L=[(-.6, .92), (1.4, 1.0), (5.9, 1.0), (8.1, .25), (11.0, .22), (12.65, 1.0), (13.62, 1.0), (14.85, .62), (19.8, .62), (22.05, 1.02)],
            R=[(-.45, .92), (2.25, .28), (6.0, .28), (8.0, .25), (12.0, .22), (13.62, 1.0), (13.70, 1.0), (14.8, .66), (18.0, .60), (20.1, .60), (22.4, 1.02)])
def ears(t):
    out = {}
    for n, K in EARS.items():
        i = next((i for i in range(len(K) - 1, -1, -1) if t >= K[i][0]), 0)
        if t <= K[0][0] or i == len(K) - 1: out[n] = K[0][1] if t <= K[0][0] else K[-1][1]; continue
        (a, p), (b, q) = K[i], K[i + 1]; e = _slow(a, b, t); s = lambda o: min(max(1 - o, 0.), 1.); S = lerp(*(x * x * (3 - 2 * x) for x in (s(p), s(q))), e); out[n] = 1 - (.5 - math.sin(math.asin(min(max(1 - 2 * S, -1.), 1.)) / 3)) + lerp(max(p - 1, 0), max(q - 1, 0), e)      # pose() bends the rays by 3x^2 - 2x^3 of what is shut: taken back here, so that the rays, not the number, swing evenly
    wander = .03 * math.sin(t * .9); return dict(halo=0.0, halo_R=out["R"], halo_L=out["L"] + wander)
