"""The cartoon pair for worldlook.py: assets/toon_bird.py put where ride.py says (test only)."""
import ride
from assets import toon_bird


def build(root):
    return toon_bird.build_toon(root)


def pose(kit, t):
    late = t > 20
    mood = ride.mood2(t) if late else ride.mood(t)
    crank, wheel = (ride.crank2(t), ride.wheel2(t)) if late else (ride.crank(t), ride.wheel(t))
    wet = 0.0 if ride.day(t) else 1.0
    toon_bird.set_toon(kit, t, crank, wheel, mood, wet=wet, **toon_bird.performance(t, mood))
