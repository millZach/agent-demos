"""The lit air as one tiny pane right in front of the eyes. For every camera ray it looks how far the ray goes (Raycast node), takes a few points
along it and asks for each one: how much haze and smoke is here, and does the sun reach it (a second ray). So the shafts are cut by the real posts, people
and roof, have soft edges, and meet every object softly. No volume in the scene, no light sampling, no bounces."""
import math
import bpy
from nodes import G, V, group, material, finish

STEPS = 7
SKIP = .03
HEAL = (.64, 4.30, .25)          # where the smoke rises: a small bowl beside the healer


def smoke_density(g, p, T, amount):
    """Wisps: thin folded veils of noise that rise, drift towards us and curl."""
    q = p - g.vec(T * .035, T * -.16, T * .11)
    w = g.noise(q * (1.0, .8, .8), 1.15, 1, .5, color=True) - (.5, .5, .5)
    w2 = g.noise(q * 1.0 + w * 1.7, 2.6, 2.0, .55, dist=0.0)
    veil = 1.0 - g.abs(w2 * 2.0 - 1.0) * 2.6
    veil = g.max(veil, 0.0); veil = veil * veil * veil
    broad = g.step(.40, .68, g.noise(q * (1, .7, 1.3) + w * .8, .75, 1))
    d = p - HEAL; along = g.step(.6, -3.6, d.y); reach = .30 + .16 * g.max(d.y * -1.0, 0.0)
    r2 = (d.x * d.x + (d.z - .55 + d.y * .10) * (d.z - .55 + d.y * .10) * 1.3) / (reach * reach); body = g.exp(r2 * -1.0) * (1.0 - .8 * along) * g.step(1.4, .2, d.y)
    return (veil * (.35 + broad) * .75 + broad * .03) * (body * 1.0 + .012) * amount      # .012: almost none away from the pot, more lies over the picture as a beige veil


def gobo(g, p, S, T):
    """The far trees break the sun into long rays: a soft pattern that only changes across the light, never along it."""
    a = g.unit(g.cross(S, (0, 0, 1))); b = g.cross(a, S); q = g.vec(g.dot(p, a) * 1.0, g.dot(p, b) * .75, T * .035)
    n = g.noise(q, 1.9, 1.5, .55); return .03 + .97 * g.step(.44, .63, n)


def lit(g, p, S):
    """Does the sun reach p? Our own thin things (all one object, so the ray calls them Self) do not count."""
    n = g.ray(p, S, 30.0)[2]; return 1.0 - V(g, n.outputs["Is Hit"], "f") * (1.0 - V(g, n.outputs["Self Hit"], "f"))


def far_hit(g, P, D, times=4):
    """Distance to the first thing that is not one of our own thin sheets, specks or threads."""
    tot, pos, still = None, P, None
    for i in range(times):
        hit, d, n = g.ray(pos + D * .0006, D, 40.0); d = g.mix(40.0, d + .0006, hit); own = V(g, n.outputs["Self Hit"], "f") * hit
        if tot is None:
            tot, still = d, own
        else:
            tot = tot + d * still; still = still * own
        pos = P + D * tot
    return tot


def build():
    m, g = material("air visor"); P = g.geo("Position"); D = g.geo("Incoming") * -1.0
    T = g.val("time"); S = g.vec(g.val("sun x"), g.val("sun y", 1), g.val("sun z", .1)); sun = g.vec(g.val("sun r"), g.val("sun g"), g.val("sun b")); amb = g.vec(g.val("amb r"), g.val("amb g"), g.val("amb b")); haze = g.val("haze", .02); smoke = g.val("smoke", .3); far = g.val("far", 13.0)
    L = g.min(far_hit(g, P + D * SKIP, D) + SKIP, far)      # SKIP: our own head (hands_head_face, for the mirror in the brew) stands 5 to 8 mm in front of the lens
    r1 = g.white(D * 7919.0 + P * 9137.0); r2 = g.white(D * 6101.0 + P * 7331.0 + (3.1, 7.7, 1.3), color=True) - (.5, .5, .5)
    S1 = g.unit(S + r2 * .016)
    c = g.dot(D, S); hg = lambda k: (1 - k * k) / 12.566 / g.math("POWER", 1 + k * k - 2 * k * c, 1.5)
    phase = hg(.76) * .35 + hg(.35) * .65
    tot, tau = None, None; near = .12; dt = g.max(L - near, 0.0) / STEPS
    for i in range(STEPS):
        u = g.fract(r1 + i * .61803) + float(i); p = P + D * (near + dt * u)
        lit_ = lit(g, p, S1) * gobo(g, p, S, T)
        low = g.noise(p * (1, .6, 1.2) - g.vec(T * .02, T * -.05, T * .03), .9, 1); fade = g.step(.15, .9, near + dt * u)
        den = (haze * (.45 + 1.1 * low) + smoke_density(g, p, T, smoke)) * fade * dt
        one = sun * (1.0, .80, .52) * (lit_ * phase * den * 1.35) + amb * (den * .30); tot = one if tot is None else tot + one; tau = den if tau is None else tau + den
    gone = g.exp(tau * -.35); lp = g.new("ShaderNodeLightPath"); cam = V(g, lp.outputs["Is Camera Ray"], "f")
    out = g.add(g.surface("ShaderNodeBsdfTransparent", Color=g.mix((1, 1, 1), g.vec(gone, gone, gone), cam)), g.surface("ShaderNodeEmission", Color=tot, Strength=cam * 1.0)); finish(g, out)
    m.cycles.emission_sampling = "NONE"
    return m
