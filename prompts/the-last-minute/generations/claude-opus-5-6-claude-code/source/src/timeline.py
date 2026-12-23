"""The Last Minute: what happens when. t is film time in seconds. Owner: the lead. Do not edit; ask for changes.
Every moving thing that two parts share is defined here, so that all parts agree."""
from common import *

DRUM_Y = 7.0            # front cap of the drum while it sits on the axle; back cap at 29
BOLT_Y = (25.5, 20.5, 15.5, 10.5)       # the four pairs of lock bolts under the drum, in the order in which they slam
BOLT_IN = (12.0, 13.0, 14.0, 15.0); BOLT_OUT = (44.0, 45.0, 46.0, 47.0)
DISC_Y = (-14.0, 36.0)  # brake discs on the front and the rear half of the axle, radius 6.5
CLAW = (3.0, 17.0)      # where the two claws hold the drum, metres behind its front cap
BEAM = (1.0, 19.0)      # the crane beam covers this part of the drum
MIDNIGHT = 56.0

def world(t):
    """time above ground. It runs, winds down between 0.5 and 1.5, stands still at 1.0 until midnight, then runs on"""
    if t <= .5: return t
    if t < 1.5: k = t - .5; return .5 + k - k ** 3 + .5 * k ** 4
    return 1.0 + max(0.0, t - MIDNIGHT)

def second_hand(t):
    """angle in radians, clockwise from straight up; it steps once a second. The clock shows 11:59:04 at t = 0"""
    s = t + 4; n = math.floor(s + 1e-6); k = clamp((s - n) / .11); return (n - 1 + (1 + .35 * math.sin(k * math.pi) * (1 - k)) * k) * math.pi / 30
def minute_hand(t): return ((59 + (t + 4) / 60) % 60) * math.pi / 30
def hour_hand(t): return ((23 + (59 + (t + 4) / 60) / 60) % 12) * math.pi / 6

def track(t, keys):
    """smooth path through keys [(time, value or tuple[, 0 = stand still here])]; no overshoot"""
    T = [k[0] for k in keys]; P = np.array([np.atleast_1d(np.asarray(k[1], float)) for k in keys]); n = len(keys)
    if t <= T[0]: r = P[0]
    elif t >= T[-1]: r = P[-1]
    else:
        i = int(np.searchsorted(T, t, 'right')) - 1; h = np.diff(T); d = np.diff(P, axis=0) / h[:, None]
        def slope(j):
            if len(keys[j]) > 2 or j in (0, n - 1): return np.zeros(P.shape[1])
            a, b, ha, hb = d[j - 1], d[j], h[j - 1], h[j]; w1, w2 = 2 * hb + ha, hb + 2 * ha; ok = a * b > 0; r = np.zeros_like(a); r[ok] = (w1 + w2) / (w1 / a[ok] + w2 / b[ok]); return r
        s = (t - T[i]) / h[i]; m0, m1 = slope(i) * h[i], slope(i + 1) * h[i]; s2, s3 = s * s, s * s * s
        r = (2 * s3 - 3 * s2 + 1) * P[i] + (s3 - 2 * s2 + s) * m0 + (3 * s2 - 2 * s3) * P[i + 1] + (s3 - s2) * m1
    return Vector(r) if len(r) > 1 else float(r[0])

def spin(t):
    """turn of the axle and of the drum on it, radians round +Y. Zero from 12.7 to 48.0, so the numbers stand upright"""
    if t < 12.0:
        w = 2 * math.pi * 1.0; a = 0.0
        if t < 10.0: a += w * (10.0 - t); t = 10.0
        u = 12.0 - t; return -(a + w * (.22 * u + .39 * u * u / 2))      # full speed until 10, slower and slower, then a dead stop from 22 %
    if t < 13.4: u = t - 12.0; return .062 * math.exp(-7 * u) * math.sin(21 * u)      # so much weight rings: it twists 2 degrees too far and is upright again half a second later
    if t > 48.0: u = t - 48.0; return 2 * math.pi * (.5 * u * u if u < 1.6 else 1.28 + 1.6 * (u - 1.6))
    return 0.0

def clamp_brake(t): return ease(t, 9.4, 9.75) - ease(t, 42.2, 42.8) + 0 * t      # 1 = pads on the disc
def heat(t): return ease(t, 9.7, 11.8) if t < 12 else math.exp(-(t - 12) / 5.5)    # glow of the brake discs
def bolt(t, i):
    """0 = drawn back, 1 = home under the drum"""
    a, b = BOLT_IN[i], BOLT_OUT[i]
    if t < b: return ease_in(t, a - .30, a, 2.4)
    return 1 - ease(t, b, b + .55)
def axle(t):
    """how far (front, rear) half of the axle has drawn back from the drum, metres"""
    if t < 40: return track(t, [(15.15, 0), (16.0, 3.6), (17.8, 14.0)]), track(t, [(15.15, 0), (16.6, 4.6)])
    return track(t, [(42.7, 14.0), (43.9, 0)]), track(t, [(42.5, 4.6), (43.25, 1.6), (43.9, 0)])

PARK = Vector((12.75, 22.0, -16.0)); LETGO = 30.0      # where the crane stops in front of the cradle; where (y of the front cap) the front claw lets go and the drum rolls on by itself
def home(t):
    """how far 2026 has gone from the crane into its cradle, 0 to 19 m: it gathers way, the buffers take it in the last .4 s, and it still arrives with 5 m/s at 24.0"""
    u = clamp(t - 21.9, 0, 2.1); return 5.05 * u * u if u < 1.7 else 14.5945 + 17.17 * (u - 1.7) - 15.36 * (u - 1.7) ** 2 if u < 2.1 else 19.0
def drum26(t):
    """centre of the front cap of 2026. Up, across above the bed (never below z 2.3 before x 14), down outside the bed, in front of its cradle, home"""
    if t >= 24.0: return cradle(2026)
    return track(t, D26) + Vector((0, home(t), 0))
D26 = [(16.90, (0, DRUM_Y, 0)), (17.50, (0, DRUM_Y, 1.1)), (18.00, (1.6, 7.3, 2.6)), (18.60, (6.4, 8.8, 3.1)), (19.20, (11.9, 11.2, 2.9)), (19.60, (14.0, 13.0, 1.8)), (20.10, (14.0, 15.7, -4.6)), (20.60, (14.0, 18.5, -10.8)), (21.00, (13.3, 20.6, -13.9)), (21.60, (12.85, 21.7, -15.2)), (22.00, (12.75, 22.0, -16.0))]      # it hangs almost still from 21.1 to 21.7: the picture of the film
def drum26_tilt(t):
    """small swing while it hangs (radians about X, Y, Z)"""
    a = ease(t, 16.95, 18.1) * (1 - ease(t, 21.3, 21.95)); return Euler((.010 * a * math.sin(2.1 * (t - 16.95)), .012 * a * math.sin(1.7 * (t - 17.1)), .030 * a * math.sin(1.25 * (t - 16.95))))
def drum27(t):
    """centre of the front cap of 2027: it comes down from the dark and settles at 43.0"""
    return Vector((0, DRUM_Y, track(t, [(37.5, 75.0), (40.0, 46.0), (41.6, 13.0), (42.55, 1.1), (43.0, 0.0)])))

def beam(t):
    """crane beam: the point on the drum axis below its front end (add BEAM). It carries 2026 out, parks before the wall while the front claw pushes the drum home, then fetches 2027"""
    if t < 16.5: return Vector((0, DRUM_Y, track(t, [(14.0, 9.0), (15.4, 6.0), (15.95, 2.0), (16.4, 0.0)])))      # at 15.4 the camera is just below the jaws
    if t < 22.0: return track(t, D26)
    if t < 30: return PARK + Vector((0, -6 * ease(t, 24.1, 25.6), 14 * ease(t, 24.2, 26.5)))
    if t < 43.05: return drum27(t)
    return drum27(43.0) + Vector((0, 0, track(t, [(43.45, 0.0), (44.6, 6.5), (45.8, 25.0), (46.8, 30.0)])))
def claws(t):
    """((front claw position along the beam, grip), (rear claw position, grip)); grip 1 = closed on the drum, 0 = wide open. Positions are metres behind beam(t)"""
    if t < 30:
        g = ease(t, 16.05, 16.55); push = home(t) if t < LET_T else LETGO - PARK.y + LET_V * .16 * (1 - math.exp(-(t - LET_T) / .16))      # the front claw runs out softly after it has let go
        return (CLAW[0] + push, g - ease(t, LET_T - .05, LET_T + .45)), (CLAW[1], g - ease(t, 21.45, 21.95))
    g = 1 - ease(t, 43.0, 43.5); return (CLAW[0], g), (CLAW[1], g)
LET_T = 21.9 + math.sqrt((LETGO - 22.0) / 5.05); LET_V = 10.1 * (LET_T - 21.9)      # the moment the front claw opens, and how fast it is then
def chain_tight(t): return ease(t, 16.5, 16.95) if t < 30 else 1 - ease(t, 43.0, 43.3)     # 0 = links hang loose, 1 = the full 2,500 tons
def beam_bend(t):
    """how far the middle of the beam bends down under the weight, metres"""
    if t < 30: return .16 * (ease(t, 16.55, 17.0) - ease(t, LET_T - .1, LET_T + .3))
    return .16 * (1 - ease(t, 42.95, 43.2))

def hatch(t):
    """angle of the two road leaves, 0 = closed, pi/2 = hanging straight down"""
    return math.pi / 2 * (ease(t, 4.35, 6.35) - ease_in(t, 49.45, 50.15, 1.7))
def _rush(t0, v0, k0, t1, k1, L):
    """distance gone after a start from rest at t0 that grows by a constant factor per second (k0) and an arrival near t1 that shrinks the same way (k1). Total L. Calm at both ends however far it goes"""
    T = np.arange(t0, t1 + 14 / k1, 1 / 480); a = v0 * (np.cosh(np.minimum(k0 * (T - t0), 30)) - 1) + 1e-9; lo, hi = 10., 1e5
    for _ in range(60):
        V = math.sqrt(lo * hi); v = 1 / (1 / a + 1 / V) / (1 + np.exp(np.minimum(k1 * (T - t1), 60))); D = np.concatenate(([0], np.cumsum((v[1:] + v[:-1]) / 2 / 480)))
        if D[-1] < L: lo = V
        else: hi = V
    return T, D * L / D[-1], v
_DIVE = _rush(31.35, 3.6, 4.6, 34.42, 5.6, 4210.0); _CLIMB = _rush(37.48, 2.6, 8.6, 39.12, 6.4, 4287.2)
def _gone(R, t):
    T, D, v = R
    if t <= T[0]: return 0.0
    if t >= T[-1]: return float(D[-1])
    i = min(int((t - T[0]) * 480), len(T) - 2); f = (t - T[i]) * 480; h = 1 / 480; return float((2 * f ** 3 - 3 * f * f + 1) * D[i] + (f ** 3 - 2 * f * f + f) * h * v[i] + (3 * f * f - 2 * f ** 3) * D[i + 1] + (f ** 3 - f * f) * h * v[i + 1])
def counterweight(t):
    """height of its base above the rock floor: it stands still until 37.48 and hangs 4,287 m higher from 40.4 on, just under the bed of the machine"""
    return _gone(_CLIMB, t)
def lift(t): return _gone(_CLIMB, t) - _gone(_DIVE, t)      # the long dive and the long climb of the camera, without the small moves on top
JOLTS = [(.5, .5), (12.0, 1.0), (13.0, .6), (14.0, .6), (15.0, .6), (16.95, .35), (24.0, .8), (35.5, .3), (37.5, .5), (43.0, .5), (44.0, .3), (45.0, .3), (46.0, .3), (47.0, .3), (48.0, .8), (50.15, .4), (56.0, .3)]   # (time, strength): dust jumps, lamps swing, water shivers
SEGMENTS = dict(roof=(0, 4.7), fall=(4.5, 7.9), well=(7.4, 16.2), swap=(15.6, 24.2), years=(24.0, 32.0), dive=(31.8, 35.6), stone=(35.3, 37.9), rise=(37.6, 40.2), new=(40.0, 48.6), up=(48.3, 52.0), tick=(51.6, 56.0), midnight=(56.0, 60.0))

# ------------------------------------------------------------------ the opening after Zach's note of 2026-12-22, 22:00: "the initial pop of champagne is too abrupt"
# The film no longer starts in the middle of the pop. For one second the cork works its way out; it pops at 1.0, the clutch lets go at 1.5, everything hangs still at 2.5. From 3.85 on nothing has changed.
# It is on by itself since 22:28 on 2026-12-22. OPENING=1 in front of a command gives the opening of the rough version back.
OPENING = os.environ.get('OPENING', '2') == '2'; POP_T = 1.0
if OPENING:
    JOLTS[0] = (1.5, .5)
    def world(t):
        """time above ground: 0 is the pop at 1.0 s. It winds down between 1.5 and 2.5, stands still at 1.0 until midnight, then runs on"""
        if t <= 1.5: return t - POP_T
        if t < 2.5: k = t - 1.5; return .5 + k - k ** 3 + .5 * k ** 4
        return 1.0 + max(0.0, t - MIDNIGHT)
CREEP = [(.16, 1.4), (.40, 1.9), (.60, 2.3), (.77, 2.8), (.90, 3.4)]      # when the cork gives a little, and by how many millimetres
def creep(t):
    """how far the waist of the cork stands above the lip before the pop, metres"""
    return .0022 + .0018 * clamp(t, 0, POP_T) + .001 * sum(h * ease(t, a - .055, a + .075) for a, h in CREEP)
