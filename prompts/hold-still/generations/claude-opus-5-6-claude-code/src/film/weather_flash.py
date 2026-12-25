"""one stroke of lightning at 11.50 s with two weaker ones after it, as real strokes do"""
import math
STROKES = ((11.50, 1., .030), (11.575, .55, .028), (11.66, .75, .055))
import film
def flash(t):
    """three strokes; each one comes up over three pictures (at 60 a second) and dies away, no single white picture"""
    t = film.real(t) if film.HOLD else t; return sum(a * (math.exp(-(t - s) / d) if t >= s else max(0., 1 - (s - t) / .055) ** 1.5 if film.HOLD else (1. if t >= s - 1e-6 else 0.)) for s, a, d in STROKES)
