"""Living gold in the grain of the maloca's own rafters: extra nodes in the material maloca_rafter, so it bends and turns with the wood. mk.x = metres down the slope from the smoke hole."""
import os
import bpy
import numpy as np
import look
from nodes import N, S
from clock import BEAT, smooth

MATS = {"maloca_rafter": 1.0}
NEW = os.environ.get("AMBER") != "0"                    # AMBER=0: as it was drawn from 00:14 to 08:50, the amber only with the gold (20.6 to 21.4 s)


def wire(name, amount=1.0):
    m = bpy.data.materials.get(name)
    if not m or m.node_tree.nodes.get("bloom_front"): return m
    t = m.node_tree; out = next(x for x in t.nodes if x.type == "OUTPUT_MATERIAL" and x.is_active_output); b = out.inputs[0].links[0].from_node
    if b.type != "BSDF_PRINCIPLED": b = next(x for x in t.nodes if x.type == "BSDF_PRINCIPLED")
    n = N(t); vals = {}
    for k, v in (("bloom_front", 12.0), ("bloom_glow", 0.0), ("bloom_run", 0.0), ("bloom_amber", 0.0)): x = n.node("ShaderNodeValue"); x.name = k; x.outputs[0].default_value = v; vals[k] = S(n, x.outputs[0], "f")
    ax, al, i = n.attr("st", "v").xyz; sl = n.attr("mk", "v").xyz[0]; a = ax * 6.28318; c, s = a.cos(), a.sin(); front, run = vals["bloom_front"], vals["bloom_run"]

    def threads(k, long, wide, seed):          # thin lines that follow the grain: where a stretched noise crosses its middle
        f = n.noise(n.vec(c * k + i * 37 + seed, s * k, al * long), 2.2, 2, .5); return 1 - n.ramp((f - .5).abs(), 0, wide)
    ragged = sl + (n.noise(n.vec(c * 4 + i * 9, s * 4, al * .5), 2.0, 2) - .5) * 1.7; on = n.ramp(ragged - front, 0, .9); tip = on * (1 - n.ramp(ragged - front, .3, 2.0))
    spoke = 1 - n.ramp((al - sl - .09).abs() - sl.max(0) * .035, .06, .14)                                                                                   # wood that runs down the slope (its own length = its place on the slope); the cross poles stay nearly dark
    flow = ((sl * .80 + run + i * .35 + n.noise(n.vec(c * 2, s * 2, al * .4), 2) * .35) * 6.28318).sin() * .5 + .5                                             # light that runs inwards along the threads
    thin, wide = threads(3.4, .55, .026, 0).max(threads(6.0, .8, .022, 11) * .6), threads(1.1, .35, .16, 40); k = (thin ** 2 * (.25 + 2.4 * flow ** 2) + wide * .10 * (.3 + flow) + tip * (thin * 2.2 + .10)) * on * (.45 + .85 * n.ramp(sl, 5.5, .2)) * (.10 + .90 * spoke)
    col = n.mix(n.mix((1.0, .15, .006), (1.0, .34, .030), thin), (1.0, .56, .13), (thin * thin * flow + tip * thin * .5).clamp())
    old_c, old_s = b.inputs["Emission Color"], b.inputs["Emission Strength"]; power = k * vals["bloom_glow"] * amount
    if old_s.is_linked or old_s.default_value > 0:                                                                                                           # keep what somebody else lets it shine with
        oc = S(n, old_c.links[0].from_socket, "v") if old_c.is_linked else n.wrap(tuple(old_c.default_value)[:3]); os_ = S(n, old_s.links[0].from_socket, "f") if old_s.is_linked else n.wrap(float(old_s.default_value)); col = oc * os_ + col * power; power = 1.0
    base = b.inputs["Base Color"]; dark = 1 - on * n.ramp(vals["bloom_glow"], 0, 1.2) * (.40 + .38 * spoke)                                                       # the wood goes deep amber so that the threads stand out
    if base.is_linked: n.link(S(n, base.links[0].from_socket, "v") * dark * n.mix((1, 1, 1), (1.0, .62, .34), on * (vals["bloom_amber"] if NEW else n.ramp(vals["bloom_glow"], 0, 1.2))), base)          # the lower rafters are amber when our eyes go up to the roof, as in the approved film. It comes from 19.5 to 20.1 s, before the rafters are in the picture (in the rough film it jumped in at a run border near 19.8 s)
    n.link(col, old_c); n.link(power, old_s); m.cycles.emission_sampling = "NONE"; return m


def front(t): x = max(0.0, (t - 20.2) / 5.5); return 5.6 - 6.8 * min(1.35, x) ** .92 + .10 * np.sin(2 * np.pi * t / BEAT)
def glow(t): return 0.0 if t > 45 else 1.5 * smooth(20.6, 21.8, t) * (1 + .8 * smooth(24.5, 27.9, t)) * (1 + .16 * np.sin(2 * np.pi * t / BEAT))


def amber(t): return 0.0 if t > 45 else smooth(19.5, 20.1, t)


def animate(f0, f1):
    t = np.arange(f0 - 1, f1 + 2) / 60
    if t[-1] < (19.45 if NEW else 20.4) or t[0] > 30.2: return
    for name, a in MATS.items():
        m = wire(name, a)
        if m:
            for k, f in (("bloom_front", front), ("bloom_glow", glow), ("bloom_run", lambda x: x / BEAT), ("bloom_amber", amber)): look.keys(m.node_tree, f'nodes["{k}"].outputs[0].default_value', f0 - 1, [f(x) for x in t])
