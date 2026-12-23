"""World 5 helper: the plan of the plaza. One 'group' of rings (great stars, calm brick, small stars, water) is drawn once; every other group is the same group
GQ times larger, so the plaza is a true self-similar mandala. Plain numpy."""
from functools import lru_cache
from w5_girih import *
RI, RO, NG = .30, 4.30, 5                    # inner edge, outer edge, number of groups
GU = math.log(RO / RI) / NG; GQ = math.exp(GU)   # width of a group in log radius, and its growth (1.70)
NS = 24; SA = TAU / NS                       # sectors per turn
# log-radius positions inside a group
G1 = .013                                    # guard bands
ND = 3                                       # small stars per sector
U_A = (G1, G1 + SA); U_C = (U_A[1] + G1, U_A[1] + G1 + .108); U_D = (U_C[1] + G1, U_C[1] + G1 + SA / ND); U_W = (U_D[1], GU)
PAL = dict(lapis='162f5e', lapis2='224478', navy='14213c', turq='237a7e', turq2='4d9c97', teal='1a4e55', celadon='93ad95', bone='c8b890', bone2='bda97f', cream='e2d6b8', ochre='b87c28', amber='a25f20', terra='94402a', brick='74301f', black='2a2421',
           strap='bfad83', sand='b8935f', clay='b5894f', clay2='a37641', clay3='c49b62', stone='cdbb98', gold='b98a3e', grout='a98a66')
def scheme(which):
    """Colours of the great ring: which field of the big star, then which small tile in it."""
    S = {0: dict(c=('turq2', 'lapis', 'bone'), t=('black',) * 3, k=('bone', 'terra', 'ochre'), f=('lapis2', 'turq', 'bone'), q=('bone', 'ochre', 'terra')),
         1: dict(c=('bone', 'teal', 'ochre'), t=('black',) * 3, k=('ochre', 'bone', 'terra'), f=('turq2', 'lapis', 'bone'), q=('bone', 'terra', 'ochre')),
         2: dict(c=('bone', 'turq', 'ochre'), t=('black',) * 3, k=('bone', 'turq', 'lapis'), f=('ochre', 'lapis', 'bone'), q=('bone', 'turq', 'ochre')),      # gold stars on deep blue, next to the mount
         3: dict(c=('turq2', 'teal', 'bone'), t=('black',) * 3, k=('navy', 'bone2', 'ochre'), f=('bone', 'terra', 'ochre'), q=('bone', 'teal', 'turq2')),    # red earth
         4: dict(c=('ochre', 'lapis', 'bone'), t=('black',) * 3, k=('bone', 'ochre', 'terra'), f=('bone', 'teal', 'turq2'), q=('bone', 'lapis2', 'ochre'))}[which]      # sea green
    def colour(big, small):
        f = S['c' if big[0] < .1 else 't' if big[0] < .27 else 'k' if big[0] < .42 else 'f' if big[0] < .65 else 'q']; return f[0 if small[0] < .12 else 2 if small[0] > .66 else 1]
    return colour
STRAP = {1: 'ochre', 3: 'navy'}            # lapis is bound in gold, red earth in deep blue, the others in bone
RINGS = (2, 0, 3, 1, 4)                      # which cut of the drawing each group of rings wears, from the mount outwards
def scheme_d(which):
    S = {0: dict(c=('lapis', 'bone', 'ochre'), f=('bone', 'terra', 'black'), q=('turq', 'turq2', 'turq')), 1: dict(c=('terra', 'bone', 'turq'), f=('bone', 'teal', 'black'), q=('ochre', 'amber', 'ochre')),
         2: dict(c=('ochre', 'bone', 'turq'), f=('bone', 'turq', 'black'), q=('lapis', 'lapis2', 'lapis')), 3: dict(c=('turq2', 'bone', 'ochre'), f=('bone', 'lapis2', 'black'), q=('terra', 'terra', 'terra')), 4: dict(c=('lapis', 'bone', 'terra'), f=('bone', 'ochre', 'black'), q=('teal', 'turq', 'teal'))}[which]
    def colour(big, small): f = S['c' if big[0] < .1 else 'f' if big[0] < .65 else 'q']; return f[0 if small[0] < .12 else 2 if small[0] > .66 else 1]
    return colour
def guard(T, u, n, a, b, h=.4):
    """A thin border: bone fillet, slanted two-colour course, bone fillet."""
    w = G1; T.rows(u, u + w * .22, n // 2, 'strap', 0, SA, h); T.rows(u + w * .26, u + w * .74, n, lambda j: a if j % 2 else b, 0, SA, 0, lean=w * .45); T.rows(u + w * .78, u + w, n // 2, 'strap', 0, SA, h); return T
@lru_cache(None)
def _great(): return two_level(SA, 7, math.radians(67.5), .0052, .0006, lambda b, s: (b, s), u0=U_A[0], full=(8,))
@lru_cache(None)
def _small(): return two_level(SA / ND, 3, math.radians(67.5), .0030, .0005, lambda b, s: (b, s), u0=U_D[0], full=())
def painted(R, colour, dv=0.0, strap='strap'): T = Tiles(); T.P = [p + [0, dv] for p in R.P]; T.k = [strap if k == 'strap' else colour(*k) for k in R.k]; T.h = list(R.h); return T
def great(which=0): return painted(_great(), scheme(which), strap=STRAP.get(which, 'strap'))
def small_ring(which=0):
    T = Tiles(); [T.add_all(painted(_small(), scheme_d(which), j * SA / ND)) for j in range(ND)]; return T
def brick_ring():
    """The quiet ring: courses of pale brick with a glazed square let in here and there on a regular plan."""
    T = Tiles(); n = 6; h = (U_C[1] - U_C[0]) / n; c = 12; w = SA / c
    for i in range(n):
        u0, u1 = U_C[0] + i * h, U_C[0] + (i + 1) * h; o = (i % 2) * .5 * w
        for j in range(c):
            v0 = j * w + o; star = (i == 2 and j % 6 == 2) or (i == 3 and j % 6 == 5); T.add([[u0, v0], [u1, v0], [u1, v0 + w], [u0, v0 + w]], ('turq' if i == 2 else 'lapis2') if star else ('clay', 'clay2', 'clay3')[(i * 7 + j * 5) % 3], .2 * star)
    return T
def group(which=0):
    """All tiles of one sector of one group except the water, u measured from the group's inner edge."""
    T = Tiles(); guard(T, 0, 32, 'lapis', 'ochre'); A = great(which); T.add_all(A); guard(T, U_A[1], 32, 'terra', 'turq'); T.add_all(brick_ring()); guard(T, U_C[1], 32, 'lapis', 'turq'); T.add_all(small_ring(which)); bad = [k for p, k in zip(T.P, T.k) if area(p) <= 0]; assert not bad, f'folded tiles: {bad}'; return T
