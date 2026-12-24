"""the wind that blows through the field from 14.2 s on is the great storm of the planet (skin/whirl.py): three arms wind into its eye. Its pattern is nailed to the field with one matrix, taken at 15.5 s, when we look straight down.
  K (2 x 2)      (a, b) on the globe = K @ (x, y) in the field. From then on it shrinks and turns with the stalks by itself
  place(g, p)    a, b in a shader or in geometry nodes, p = a point of the field
  push(g, p, t)  how far the wind bends a stalk that stands at p (vector in the field)
  colour(g, st, p)   colour of the tips there and how much of it is there yet: honey and brown at first, cream and slate blue from 15.15 s on"""
from world import *
import importlib.util, numpy as np, path, stage
S = stage.smooth
def _load(): s = importlib.util.spec_from_file_location("skin_whirl_field", f"{ROOT}/skin/whirl.py"); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m
whirl = _load(); _K = {}
def seen_at(t, turned):
    """2 x 2: a point (x, y) of the field -> its place in the picture (widths of the picture, right and up)"""
    M = np.array(stage.camera_matrix("field", t).to_3x3()); Q = np.array(turned(t).to_matrix()); return (M[:, :2].T @ Q[:, :2]) / path.width("field", t)
def matrix(turned):
    if "K" not in _K: _K["K"] = whirl.picture(15.5) @ seen_at(15.5, turned)
    return _K["K"]
SHIFT = [0., 0.]                                                              # tests only: how far (a, b) the planet of the room is turned beside its place
def place(g, p, K): x, y, _ = g.sep(p); return tuple(g.m("ADD", g.m("MULTIPLY_ADD", x, float(K[i, 0]), g.m("MULTIPLY", y, float(K[i, 1]))), float(SHIFT[i])) for i in (0, 1))
def step(g, v, a, b, lo=0., hi=1.):
    x = g.add("ShaderNodeMapRange", interpolation_type="SMOOTHSTEP")
    for i, q in enumerate((v, a, b, lo, hi)): g.put(x.inputs[i], q)
    return x.outputs[0]
BLOW = (14.05, 14.75)                                                         # the storm gets up
def push(g, p, t, K):
    """the stalks lean along the wind, strongly under the bright arms, hardly between them. Gusts run along the arms until the stalks are too fine to be seen"""
    m = g.m; a, b = place(g, p, K); arm, _ = whirl.nodes(g, a, b, detail=0); f = m("ARCTAN2", m("DIVIDE", b, whirl.AXES[1]), m("DIVIDE", a, whirl.AXES[0])); w = m("ADD", f, math.pi / 2 + .18); u, v = m("MULTIPLY", m("COSINE", w), whirl.AXES[0]), m("MULTIPLY", m("SINE", w), whirl.AXES[1])
    I = np.linalg.inv(K); I = I / np.abs(I).max(); d = g.v("NORMALIZE", g.xyz(m("MULTIPLY_ADD", u, float(I[0, 0]), m("MULTIPLY", v, float(I[0, 1]))), m("MULTIPLY_ADD", u, float(I[1, 0]), m("MULTIPLY", v, float(I[1, 1]))), 0.)); r = g.v("LENGTH", g.v("MULTIPLY", p, (1, 1, 0))); l = m("LOGARITHM", m("MAXIMUM", r, 1.), math.e)
    q = m("MULTIPLY_ADD", t, -1.5, f); n = g.add("ShaderNodeTexNoise", noise_dimensions="3D"); g.put(n.inputs["Vector"], g.xyz(m("MULTIPLY", m("COSINE", q), 1.7), m("MULTIPLY", m("SINE", q), 1.7), m("MULTIPLY", l, 2.3))); n.inputs["Scale"].default_value = 1.; n.inputs["Detail"].default_value = 2.; gust = m("MULTIPLY", m("SUBTRACT", n.outputs[0], .5), step(g, t, 14.95, 15.3, 2.6, 0.))
    much = m("MULTIPLY", m("ADD", m("MULTIPLY_ADD", arm, 11., 1.5), m("MULTIPLY", gust, m("MULTIPLY_ADD", arm, 6., 3.))), m("MULTIPLY", step(g, t, *BLOW), step(g, r, 5., 55.))); return g.v("SCALE", d, scale=m("MAXIMUM", much, 0.))
HONEY, BROWN = (.90, .80, .60), (.47, .33, .19)
def colour(g, st, p, K):
    """-> colour, share. The planet's own colours at the end, exactly the function the planet uses. The blue creeps into the dark lanes first"""
    a, b = place(g, p, K); c, final = whirl.nodes(g, a, b, detail=1.); k = g.m("ADD", g.m("MULTIPLY", c, st.value(g.t, lambda t: S(t, 14.5, 15.15))), g.m("MULTIPLY", g.m("SUBTRACT", 1., c), st.value(g.t, lambda t: S(t, 14.38, 14.98)))); first = g.mix(c, BROWN, HONEY); r = g.v("LENGTH", g.v("MULTIPLY", p, (1, 1, 0))); return g.mix(k, first, final), g.m("MULTIPLY", st.value(g.t, lambda t: S(t, *BLOW)), g.m("MAXIMUM", step(g, r, 5., 55.), st.value(g.t, lambda t: S(t, 14.8, 15.2))))
