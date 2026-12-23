"""Dust in the light, and the jewels it turns into. Every speck has its own slow path, a pure function of film time."""
import math
import bpy
import numpy as np
from nodes import G, V, material, finish
import visor


def tree(name):
    t = bpy.data.node_groups.new(name, "GeometryNodeTree"); t.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry"); t.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    g = G(t); i = g.new("NodeGroupInput"); o = g.new("NodeGroupOutput"); return t, g, i.outputs[0], o.inputs[0]


def named(g, name, kind="FLOAT_VECTOR"):
    n = g.new("GeometryNodeInputNamedAttribute", data_type=kind); n.inputs[0].default_value = name; return V(g, n.outputs[0], "v" if kind == "FLOAT_VECTOR" else "f")


def store(g, geo, name, x, kind="FLOAT_VECTOR", domain="POINT"):
    n = g.new("GeometryNodeStoreNamedAttribute", data_type=kind, domain=domain); g.l.new(geo, n.inputs["Geometry"]); n.inputs["Name"].default_value = name; g.put([s for s in n.inputs if s.name == "Value" and s.enabled][0], x); return n.outputs[0]


def path(g, c, s, T):
    """Where a speck is at time T: c its home, s its three random numbers."""
    f = lambda k, a: g.sin((T * (.16 + .30 * a) + a * 57.0 + k) * 1.0)
    return c + g.vec(f(0.0, s.x) * .10 + f(2.0, s.y) * .05, f(4.0, s.y) * .11 + f(1.0, s.z) * .05, f(3.0, s.z) * .09 + f(5.0, s.x) * .05 + g.sin(T * .9 + s.x * 40.0) * .012)


def attr(m, name, kind, data, domain="POINT"):
    a = m.attributes.new(name, kind, domain); a.data.foreach_set("vector" if kind == "FLOAT_VECTOR" else "value", np.asarray(data, np.float32).ravel())


def homes(n, near, seed):
    """Homes of n specks: most of them all over the space ahead, `near` of them close to our eyes."""
    r = np.random.default_rng(seed); k = n - near; p = np.stack([r.uniform(-3.4, 3.4, k), r.uniform(.25, 6.2, k), r.uniform(.06, 3.0, k)], 1)
    d = .16 + 1.0 * r.random(near) ** 1.3; a, e = r.uniform(-1.2, 1.2, near), r.uniform(-.55, .75, near); q = np.stack([np.sin(a) * np.cos(e) * d, np.cos(a) * np.cos(e) * d + .05, np.sin(e) * d + .82], 1)
    return np.concatenate([p, q]), r


def dust_material():
    mat, g = material("air dust"); T = g.val("time"); S = g.vec(g.val("sun x"), g.val("sun y", 1), g.val("sun z", .1)); sun = g.vec(g.val("sun r"), g.val("sun g"), g.val("sun b")); amb = g.vec(g.val("amb r"), g.val("amb g"), g.val("amb b")); gain = g.val("gain", 40.0); low = g.vec(g.val("llow r"), g.val("llow g"), g.val("llow b"))
    c, s3, k = g.attr("centre"), g.attr("seed3"), g.attr("corner"); D = g.geo("Incoming") * -1.0; rr = g.length(g.vec(k.x, k.y, 0.0)); soft = g.step(1.0, .55, rr)
    lit = visor.lit(g, c + S * .004, S) * visor.gobo(g, c, S, T); cos = g.dot(D, S); ph = .10 + 1.5 * g.math("POWER", g.max(cos, 0.0), 12.0)
    tw = .35 + 1.65 * g.math("POWER", .5 + .5 * g.sin(T * (1.2 + 3.0 * s3.x) + s3.y * 60.0), 3.0)
    b = g.attr("bright", "Fac"); e = sun * (lit * ph * tw * gain * b * soft) + amb * (b * soft * 6.0) + low * (b * soft * tw * 26.0 * g.min(k.z, 1.0))
    lp = g.new("ShaderNodeLightPath"); cam = V(g, lp.outputs["Is Camera Ray"], "f"); finish(g, g.add(g.surface("ShaderNodeBsdfTransparent"), g.surface("ShaderNodeEmission", Color=e, Strength=cam))); mat.cycles.emission_sampling = "NONE"; return mat
