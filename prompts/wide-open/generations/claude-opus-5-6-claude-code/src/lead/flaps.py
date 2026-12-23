"""When the wings of the big butterfly beat (space/spwing.py), in film seconds, for the sound: python lead/flaps.py      down = fastest moment of the downstroke, that is where the air is heard."""
import sys, types, math, numpy as np
for m in ("bpy", "mathutils", "look", "parts", "spkit", "spsky", "spearth", "spflower"): sys.modules[m] = types.ModuleType(m)
sys.path[:0] = ["src", "space"]; sys.modules["spkit"].N = None
import film, spwing
F = np.arange(29.0 * 60, 2284, .5); own = np.array([film.own("space", f) / 60 for f in F]); ph = np.array([spwing.stroke(t)["phi"] for t in own]); v = np.gradient(ph) * 120
for i in range(2, len(F) - 2):
    if v[i] < v[i - 1] and v[i] <= v[i + 1] and v[i] < -60: print(f"down {F[i] / 60:6.2f} s (beat {F[i] / film.B:5.2f})  {v[i]:5.0f} deg/s  from {ph[max(0, i - 40):i + 1].max():4.0f} to {ph[i:i + 40].min():4.0f}")
