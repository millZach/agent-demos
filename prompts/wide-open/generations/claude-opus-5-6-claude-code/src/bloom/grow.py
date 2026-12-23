"""The three ways things move here, as geometry node groups. T = the clock of growth (runs backwards when the trees draw back), t = film time (for the sway).
All points know when they are born; nothing is simulated.

grow2   bark, roots, branches, stalks: from p0 (hidden: inside the post, or on the middle line of the branch) to the mesh's own position
grow4   flowers: p0 the place on the stalk, p1 bud, p2 half open, position = open. `birth` is the beat it bursts on, `lead` how long the bud swells before
frond   leaves and ferns: a blade that starts rolled up and unrolls from its foot. Attributes: foot, along, up (normal), s (metres from the foot), side, off, size (length), arch (curvature), birth, dur
All: a1 b1 a2 b2 carry a thing along with the young branch it sits on (bent while young, springs up and settles); flex = how much it sways."""
from nodes import geometry, S


def spring(n, x, damp=4.5, ring=5.0):
    """0 before 0, starts softly, goes a little past 1 and settles."""
    x = x.max(0.0); return 1 - (x * -damp).exp() * ((x * ring).cos() + (x * ring).sin() * (damp / ring))


def carry(n, T, t, p):
    def young(b):
        a = (T - b).max(0.0); return (a * -2.3).exp() * ((a * 5.2).cos() * .9 + .1)
    d = n.attr("a1", "v") * young(n.attr("b1")) + n.attr("a2", "v") * young(n.attr("b2"))
    x, y, z = p.xyz; f = n.attr("flex")
    s = n.vec((t * 1.79 + x * 1.7 + z * .9).sin() * .010 + (t * 4.1 + y * 5 + x * 3).sin() * .0022, (t * 1.43 + y * 1.9 + x).sin() * .010 + (t * 3.7 + z * 6 + y * 2).sin() * .0022, (t * 1.793 + x * 1.1 - y * .8).sin() * .012 + (t * 4.6 + x * 7 + z * 3).sin() * .0020)
    return d + s * f


def _end(n, geo, pos, out):
    x = n.node("GeometryNodeSetPosition"); n.link(geo, x.inputs["Geometry"]); n.link(pos, x.inputs["Position"]); out(S(n, x.outputs[0], "o"))


def _pos(n):
    return S(n, n.node("GeometryNodeInputPosition").outputs[0], "v")


def grow2():
    g, n, i, geo, out = geometry("bloom grow2", ("T", "t", "late", "sap")); T, t = i["T"], i["t"]; p, c = _pos(n), n.attr("p0", "v"); age = T - n.attr("birth")
    o = spring(n, age / n.attr("dur")) * (1 - i["late"] * (1 - n.ramp(age, 0, 1.7)))
    sap = ((age * 14.35).sin() * .5 + .5) ** 3 * (age.max(0) * -.8).exp() * i["sap"]                                   # swellings that run up the young wood, one a beat
    q = n.mix(c, p, o * (1 + sap)); st = n.node("GeometryNodeStoreNamedAttribute", data_type="FLOAT", domain="POINT"); n.link(geo, st.inputs["Geometry"]); st.inputs["Name"].default_value = "age"; n.link(age, st.inputs["Value"])
    _end(n, S(n, st.outputs[0], "o"), q + carry(n, T, t, c), out); return g                                            # sway by the middle line, so that wood not yet born stays a line without width; age goes to the shader: moss spreads later than the bark


def grow4():
    g, n, i, geo, out = geometry("bloom grow4", ("T", "t")); T, t = i["T"], i["t"]; p3, p0, p1, p2 = _pos(n), n.attr("p0", "v"), n.attr("p1", "v"), n.attr("p2", "v")
    b, lead = n.attr("birth"), n.attr("lead"); k = spring(n, (T - b + lead) / (lead * .8), 5.5, 4.0); o = spring(n, (T - b + .07) / n.attr("dur"), 3.6, 6.2)
    o = o + ((t * 14.346).sin() * .012 + (t * 1.793 + p0.xyz[0] * 3).sin() * .02) * o                                    # it breathes
    q = p1 * ((1 - o) * (1 - o * 2)) + p2 * (o * (1 - o) * 4) + p3 * (o * (o * 2 - 1)); _end(n, geo, n.mix(p0, q, k) + carry(n, T, t, p0), out); return g


def frond():
    g, n, i, geo, out = geometry("bloom frond", ("T", "t")); T, t = i["T"], i["t"]; foot, X, Z = n.attr("foot", "v"), n.attr("along", "v"), n.attr("up", "v"); Y = Z.cross(X)
    s, side, off, L, arch = n.attr("s"), n.attr("side"), n.attr("off"), n.attr("size"), n.attr("arch"); age = (T - n.attr("birth")) / n.attr("dur")
    big = spring(n, age * 1.5, 4.5, 4.0); o = spring(n, age - .12, 3.0, 3.6); L1 = L * big; s1 = s * big
    uc = (L1 * (o * 1.06 - .03)).clamp(0.0, 10.0)                                                                        # up to here it is unrolled
    flat = s1.min(uc); a = arch + ((t * 2.1 + foot.dot((3.1, 2.3, 1.7))).sin() * .10 + (1 - o) * 1.2) / L                 # a young one stands up, then leans over
    a = n.math("SIGN", a) * a.abs().max(.01); th = flat * a; back = off
    px, pz = th.sin() / a, (1 - th.cos()) / a; tx, tz = th.cos(), th.sin()
    r0 = L1 * .085 + .0008; f = (s1 - uc).max(0.0) / r0; r = r0 * (f * -.085).exp(); f2 = f * 1.35                        # the rest is a roll that turns inwards
    cx, cz = f2.sin() * r, r0 - f2.cos() * r; px = px + tx * cx - tz * cz; pz = pz + tz * cx + tx * cz
    nx, nz = -(tz * f2.cos() + tx * f2.sin()), tx * f2.cos() - tz * f2.sin()
    wide = big * (1 - .62 * n.ramp(s1 - uc, -.05 * L, .22 * L)) * n.ramp(age, .0, .9, .35, 1.0); fold = n.ramp(age, .1, 1.5, 1.15, .0); w = side * wide
    h = back * big + w.abs() * fold.sin() + w * (t * 1.9 + foot.dot((5.0, 2.0, 9.0))).sin() * .10; w = w * fold.cos()
    q = foot + X * (px + nx * h) + Z * (pz + nz * h) + Y * w; _end(n, geo, q + carry(n, T, t, foot), out); return g


def groups():
    return dict(grow2=grow2(), grow4=grow4(), frond=frond())
