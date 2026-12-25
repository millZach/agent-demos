"""ridge snow: x -31..31, y -175..-110. Same height and same material as valley.py (copied), lifted a hand's width so it always lies on top; sinks under the valley at its edge"""
from deer import *
sm = lambda a, b, v: (lambda u: u * u * (3 - 2 * u))(np.clip((v - a) / (b - a), 0, 1))
_L = {}
def vnoise(x, y, seed):
    L = _L.setdefault(seed, np.random.default_rng(seed).random((256, 256))); n = 256; xi = np.floor(x).astype(int); yi = np.floor(y).astype(int); f = x - xi; g = y - yi; f = f * f * f * (f * (f * 6 - 15) + 10); g = g * g * g * (g * (g * 6 - 15) + 10); a = lambda i, j: L[(xi + i) % n, (yi + j) % n]
    return (a(0, 0) * (1 - f) + a(1, 0) * f) * (1 - g) + (a(0, 1) * (1 - f) + a(1, 1) * f) * g
def fbm(x, y, oct=6, seed=0):
    v = 0; w = 1; tot = 0
    for o in range(oct): c, q = np.cos(o * 1.1), np.sin(o * 1.1); u = (x * c - y * q) * 2 ** o; t = (x * q + y * c) * 2 ** o; v = v + vnoise(u + 37 * o, t + 11 * o, seed + o) * w; tot += w; w *= .5
    return v / tot
def valley(x, y): return ground(x, y) + 1.6 * (fbm(x / 26, y / 26, 5, 80) - .5) * sm(14, 40, np.hypot(x, y)) * (1 - .8 * sm(-120, -132, y) * (np.abs(x) < 40))
DENTS = []; RUN = []; LIFT = .13
def height(x, y, detail=True):
    x = np.asarray(x, float); y = np.asarray(y, float); e = sm(31, 27, np.abs(x)) * sm(-175, -171, y) * sm(-110, -115, y); z = valley(x, y) - .06 + (LIFT + .06) * e
    if not detail: return z
    q1, q2 = fbm(x / 5, y / 5, 2, 5) - .5, fbm(x / 5, y / 5, 2, 6) - .5; b = .15 * (fbm(x / 3.1 + 1.3 * q1, y / 2.7 + 1.3 * q2, 2, 21) - .5) + .030 * (fbm(x / 1.05 + q2, y / 1.0 + q1, 2, 33) - .5) + .0025 * (fbm(x / .16, y / .16, 2, 41) - .5)      # wind-packed powder: broad low drifts in no direction, no ripples
    yc = -132.6 + 2.6 * (fbm(x / 6, 0 * x, 3, 61) - .5); b = b + np.exp(-((y - yc) / np.where(y < yc, 2.4, 1.7)) ** 2) * (1.9 * np.clip(fbm(x / 2.6, y / 7, 3, 62) - .38, 0, 1) + .50 * np.clip(fbm(x / .8, y / 2.0, 3, 63) - .46, 0, 1))      # a soft uneven crest where the ridge falls away
    near = np.zeros_like(x)
    d = 0 * b
    for hx, hy, r_, dp in DENTS:
        m = (np.abs(x - hx) < .25) & (np.abs(y - hy) < .3); q = ((x[m] - hx) ** 2 + ((y[m] - hy) * .8) ** 2) / r_ ** 2; d[m] += -dp * np.exp(-q ** 2) + dp * .40 * np.exp(-((np.sqrt(q) - 1.35) / .28) ** 2)
    for rx, y0, y1 in RUN: w_ = sm(y0 - .15, y0 + .1, y) * sm(y1 + .1, y1 - .15, y); q = np.abs(x - rx) / .055; d = d + w_ * (-.06 * np.exp(-q ** 4) + .03 * np.exp(-((q - 1.6) / .5) ** 2))
    return z + e * np.maximum(b + d, -.10)
def haze(n, col, a=5200.0):
    p = n("NewGeometry").outputs["Position"]; d = n("CameraData").outputs["View Distance"]; z = n("SeparateXYZ", None, Vector=p).outputs[2]
    f = n.math("SUBTRACT", 1.0, n.math("EXPONENT", n.math("DIVIDE", d, -a))); low = n.math("MULTIPLY", n.math("SUBTRACT", 1.0, n.math("EXPONENT", n.math("DIVIDE", d, -900.0))), n.math("EXPONENT", n.math("DIVIDE", z, -70.0)), True)
    f = n.math("MAXIMUM", f, n.math("MULTIPLY", low, .55)); e = n("Emission", None, Color=(.016, .030, .062), Strength=1.0); return n("MixShader", None, Fac=f, i1=col, i2=e)
def material():
    """valley.py m_ground without the rock, plus fine crust, grain and glitter for the near camera"""
    n = N("ridge snow"); p = n("NewGeometry").outputs["Position"]
    a = n("TexNoise", None, Vector=p, Scale=.9, Detail=3, Roughness=.5).outputs[0]; b = n("TexNoise", None, Vector=p, Scale=9.0, Detail=3).outputs[0]; c = n("TexNoise", None, Vector=p, Scale=60, Detail=5).outputs[0]
    h = n.math("ADD", n.math("ADD", n.math("MULTIPLY", a, .050), n.math("MULTIPLY", b, .012)), n.math("MULTIPLY", c, .010)); lp = n("TexVoronoi", dict(feature="SMOOTH_F1"), Vector=n("VectorMath", dict(operation="ADD"), i0=p, i1=n("VectorMath", dict(operation="SCALE"), i0=n("TexNoise", None, Vector=p, Scale=5.0, Detail=2).outputs[1], Scale=.22)), Scale=3.4, Smoothness=.6, Randomness=1.0); pick = n("SeparateXYZ", None, Vector=lp.outputs["Color"]).outputs[0]; lump = n.math("MULTIPLY", n("MapRange", dict(interpolation_type="SMOOTHSTEP"), Value=lp.outputs["Distance"], From_Min=.42, From_Max=.05).outputs[0], n("MapRange", dict(interpolation_type="SMOOTHSTEP"), Value=pick, From_Min=.55, From_Max=1.0).outputs[0]); h = n.math("ADD", h, n.math("MULTIPLY", lump, .085))      # a few soft lumps, no waves
    big = n("TexNoise", None, Vector=p, Scale=.018, Detail=4, Roughness=.55).outputs[0]
    base = (.80, .85, .92); bp = n("Bump", None, Height=h, Strength=.35, Distance=.30).outputs[0]; bp = n("Bump", None, Height=big, Strength=.55, Distance=26.0, Normal=bp).outputs[0]
    fine = n("Bump", None, Height=n("TexNoise", None, Vector=p, Scale=150, Detail=5, Roughness=.7).outputs[0], Strength=.55, Distance=.008, Normal=bp).outputs[0]
    vo = n("TexVoronoi", None, Vector=p, Scale=46); s3 = n("SeparateXYZ", None, Vector=vo.outputs["Color"]); spark = n.math("MULTIPLY", n.math("GREATER_THAN", s3.outputs[0], .9962), n("MapRange", dict(interpolation_type="SMOOTHSTEP"), Value=vo.outputs["Distance"], From_Min=.46, From_Max=.16).outputs[0]); spark = n.math("MULTIPLY", spark, n("MapRange", dict(interpolation_type="SMOOTHSTEP"), Value=n("CameraData").outputs["View Distance"], From_Min=15.0, From_Max=8.5).outputs[0])      # far away they would be smaller than a pixel and flicker; few crystals that catch the tree; fixed to the snow, so they do not flicker
    grain = n("TexNoise", None, Vector=p, Scale=75, Detail=6, Roughness=.78).outputs[0]; base = n("MixRGB", dict(blend_type="MULTIPLY"), Fac=1.0, Color1=base, Color2=n.ramp(grain, [(.36, (.62, .65, .70)), (.60, (1.05, 1.04, 1.03))]))
    sh = n("BsdfPrincipled", None, Base_Color=base, Roughness=.95, Specular_IOR_Level=.10, Subsurface_Weight=.35, Subsurface_Radius=(1.0, .92, .84), Subsurface_Scale=.022, Normal=fine)
    to = n("VectorMath", dict(operation="SUBTRACT"), i0=(0, 0, 34.0), i1=p); d = n("VectorMath", dict(operation="LENGTH"), i0=to.outputs[0]).outputs["Value"]; dr = n("VectorMath", dict(operation="NORMALIZE"), i0=to.outputs[0]).outputs[0]; dot = n("VectorMath", dict(operation="DOT_PRODUCT"), i0=dr, i1=fine).outputs["Value"]
    t = n("Value"); t.outputs[0].driver_add("default_value").driver.expression = "frame/60"; on = n("MapRange", dict(interpolation_type="SMOOTHSTEP"), Value=t.outputs[0], i1=36.2, i2=43.2, i3=0.0, i4=1.0).outputs[0]
    ao = n("Attribute", dict(attribute_name="open")).outputs["Fac"]          # painted per point: legs and runners stand in the glow, not on top of it (an ambient occlusion node would make OptiX compile for minutes)
    w = n.math("MULTIPLY", n.math("MULTIPLY", n.math("MULTIPLY", n.math("ADD", n.math("MULTIPLY", n.math("MAXIMUM", n.math("ADD", dot, .06), 0.0), .94), n.math("MULTIPLY", n.math("MULTIPLY", spark, n.math("POWER", s3.outputs[1], 2.0)), 26.0)), on), n.math("DIVIDE", 420.0, n.math("ADD", 1600.0, n.math("POWER", d, 1.55)))), ao); glow = n("Emission", None, Color=(.80, .561, .331), Strength=w)
    return n.out(haze(n, n("AddShader", None, i0=sh, i1=glow)))
def grid(x, y): X, Y = np.meshgrid(x, y, indexing="ij"); n, m = X.shape; i, j = np.meshgrid(np.arange(n - 1), np.arange(m - 1), indexing="ij"); a = (i * m + j).ravel(); return X, Y, np.stack([a, a + m, a + m + 1, a + 1], 1)
def steps(a, b, c, d, fine, coarse): return np.unique(np.r_[np.arange(a, b, coarse), np.arange(b, c, fine), np.arange(c, d, coarse), d].round(5))
def make(c, mat):
    x = steps(-31, -2.4, 3.9, 31, .034, .22); y = steps(-175, -148.6, -132.6, -110, .034, .22); X, Y, Q = grid(x, y); o = quads("ridge ground", np.stack([X, Y, height(X, Y)], -1).reshape(-1, 3), Q, c, mat); s_ = np.ones_like(X)
    for px, py, h in STAND: u = (X - px) * np.cos(h) + (Y - py) * np.sin(h); v = -(X - px) * np.sin(h) + (Y - py) * np.cos(h); s_ *= 1 - .55 * np.exp(-(u / .33) ** 2 - ((v + .25) / .85) ** 2) - .25 * np.exp(-(u / .5) ** 2 - ((v + 1.3) / 1.2) ** 2)
    s_ *= 1 - .7 * np.exp(-(np.maximum(np.abs(X - SL[0]) - .5, 0) / .25) ** 2 - (np.maximum(np.abs(Y - SL[1]) - 1.6, 0) / .5) ** 2); fattr(o, "open", s_); return o
STAND = []; SL = (0.0, -148.6)
