"""The turning swarm of petals over the open roof: it takes over from the one the room ends with (melt at about 29.2 s), we rise through it, and it is gone by 31.2 s.
  build(c) -> object      animate(o, f0, f1)      where(t) -> places in the house's own metres (numpy, to check distances to our eyes)
One mesh; every petal carries its own numbers and a node group sets it in place from the time."""
import bpy
import numpy as np
import look
import spkit as kit
import sppath as P
from clock import smooth

T0, N_, END = 28.2, 3200, 31.2
COL = np.array([(.98, .34, .50), (1.0, .62, .68), (.95, .80, .78), (.72, .42, .95), (1.0, .60, .30), (.30, .62, .16)]); SHARE = [.32, .26, .14, .14, .07, .07]


def numbers():
    """Petals that would come closer to our eyes than 80 cm are left out."""
    q = _all(); near = np.full(len(q["z0"]), 99.0)
    for f in range(1688, 1880): near = np.minimum(near, np.linalg.norm(_at(q, f / 60) + P.EARTH - P.eye(f / 60)["pos"], axis=1))
    return {k: v[near > .80] for k, v in q.items()}


def _all():
    g = np.random.default_rng(77); z = 4.5 + 34 * g.random(N_) ** .80; arm = g.integers(0, 3, N_); r = np.minimum(g.exponential(.13, N_) * z + .42 + .012 * z, .55 * z + 1.0); a = arm * 2.0944 + 1.5 * np.log(r) + g.normal(0, .42, N_)
    return dict(z0=z, r0=r, a0=a, up=g.uniform(2.0, 5.0, N_), turn=.55 + 2.4 / (.8 + r), ph=g.uniform(0, 6.283, N_), spin=g.normal(0, 3.2, N_), size=g.uniform(.6, 1.25, N_) * (.62 + z / 44), axis=(lambda v: v / np.linalg.norm(v, axis=1, keepdims=True))(g.normal(size=(N_, 3))), col=COL[g.choice(6, N_, p=SHARE)] * g.uniform(.8, 1.1, (N_, 1)))


def where(t): return _at(numbers(), t)


def _at(q, t):
    s = t - T0; a = q["a0"] + q["turn"] * s; r = q["r0"] * (1 + .10 * s); return np.stack([r * np.cos(a), r * np.sin(a), q["z0"] + q["up"] * s], 1)


def build(c):
    q = numbers(); N_ = len(q["z0"]); nu, nv = 5, 5; u, v = np.meshgrid(np.linspace(0, 1, nu), np.linspace(-1, 1, nv), indexing="ij"); wide = .52 * np.sin(np.pi * np.clip(u * .90 + .06, 0, 1)) ** .75
    leaf = np.stack([v * wide * .5, u - .5, .16 * (u - .5) ** 2 * 2 + .13 * v * v * u - .03 * np.cos(v * 5) * u], -1).reshape(-1, 3) * .052; k = len(leaf); V = np.tile(leaf, (N_, 1)); F = (kit.grid(nu, nv)[None] + np.arange(N_)[:, None, None] * k).reshape(-1, 4); rep = lambda x: np.repeat(x, k, 0)

    def fn(n):
        col = n.attr("col", "Color"); w = n.attr("pu"); f = n.noise(n.join(n.mul(w, 2.0), n.mul(n.attr("pv"), 9.0), n.mul(n.attr("ph"), 5.0)), 1.0, 3, .6); col = n.mix(n.mul(n.inv(n.ramp(w, .0, .42)), .55), col, (1.0, .80, .62)); col = n.vscale(n.vec("MULTIPLY", col, col), n.add(.50, n.mul(f, .42)))
        body = n.shmix(.55, n("ShaderNodeBsdfDiffuse", n.vscale(col, .8)), n("ShaderNodeBsdfTranslucent", col)); return n.shadd(n.shmix(.05, body, n("ShaderNodeBsdfGlossy", (1, 1, 1), .35)), n.emit(col, .16))
    m = kit.material("space swarm petal", fn); o = kit.mesh("space swarm", V, F, m, c=c, pu=np.tile(u.ravel(), N_), pv=np.tile(v.ravel(), N_), **{k_: rep(q[k_]) for k_ in ("z0", "r0", "a0", "up", "turn", "ph", "spin", "size", "axis")}, col=np.c_[rep(q["col"]), np.ones(N_ * k)]); o.location = P.EARTH

    def nodes(n, gi):
        t = n.t.nodes.new("ShaderNodeValue"); t.name = "time"; big = n.t.nodes.new("ShaderNodeValue"); big.name = "big"; A = lambda k_: kit.named(n, k_); s = n.sub(t.outputs[0], T0); a = n.add(A("a0"), n.mul(A("turn"), s)); r = n.mul(A("r0"), n.add(1.0, n.mul(s, .10)))
        at = n.join(n.mul(r, n.math("COSINE", a)), n.mul(r, n.math("SINE", a)), n.add(A("z0"), n.mul(A("up"), s))); x = n.t.nodes.new("ShaderNodeVectorRotate"); x.rotation_type = "AXIS_ANGLE"; n.set(x.inputs["Vector"], n.vscale(n.t.nodes.new("GeometryNodeInputPosition").outputs[0], n.mul(A("size"), big.outputs[0]))); n.set(x.inputs["Axis"], kit.named(n, "axis", "FLOAT_VECTOR")); n.set(x.inputs["Angle"], n.add(A("ph"), n.mul(A("spin"), s)))
        p = n.t.nodes.new("GeometryNodeSetPosition"); n.t.links.new(gi.outputs[0], p.inputs["Geometry"]); n.set(p.inputs["Position"], n.vec("ADD", at, x.outputs[0])); return p.outputs[0]
    kit.geo(o, "swarm", nodes); return o


def animate(o, f0, f1):
    g = o.modifiers[0].node_group; F = np.arange(f0 - 1, f1 + 2); look.keys(g, 'nodes["time"].outputs[0].default_value', f0 - 1, [f / 60 for f in F]); look.keys(g, 'nodes["big"].outputs[0].default_value', f0 - 1, [1 - smooth(30.3, END, f / 60) for f in F])


if __name__ == "__main__":
    pass
