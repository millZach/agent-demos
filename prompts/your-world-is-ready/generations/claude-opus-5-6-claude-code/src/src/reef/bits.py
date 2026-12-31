"""Small things in the water: floating specks, bubbles and sand from the clap of the shell, the puff of ink. bits.put(sc, t, q)"""
import math
import os

import bpy
import numpy as np

from common import film, move
from reef import place as pl
from reef import water
from reef.bl import CACHE, material, mesh
from reef.things import balls


def specks():
    """a few fine particles, lit by the sun, carried by the swell. None that comes close to the lens on its way"""
    rng = np.random.default_rng(5)
    n = 2600
    P0 = np.stack([rng.uniform(-3.5, 3.5, n), rng.uniform(-3.4, 6.5, n), rng.uniform(-1.0, 1.9, n)], 1)
    go = lambda P, t: P + .06*np.stack([np.sin(2*np.pi*t/5.2 + P[:, 1]), .4*np.cos(2*np.pi*t/5.2 + P[:, 0]), .2*np.sin(2*np.pi*t/4 + P[:, 0]*3)], 1)
    near = np.min([np.linalg.norm(go(P0, t) - film.cam("reef", t)[0], axis=1) for t in np.arange(14.9, 19.2, .05)], 0)
    P0 = P0[near > .30]
    r = np.exp(rng.normal(np.log(.00045), .42, len(P0))).clip(.0002, .0014)
    V, F, A = balls(0*P0, r, rng, (.35, 1), 5, 7)
    k = len(V)//len(P0)
    m, n_ = material("SPECKS")
    a = n_.sep(n_.node("ShaderNodeAttribute", attribute_name="tone").outputs["Vector"])
    b = n_.principled(Base_Color=n_.mix((.52, .48, .38), (.80, .80, .74), a[0]), Roughness=.6, IOR=1.15)
    n_.put(b.inputs["Subsurface Weight"], .5); n_.put(b.inputs["Subsurface Scale"], .002)
    water.finish(n_, b)
    move.pts(mesh("SPECKS", V, F, m, {"tone": A}), lambda t: V + np.repeat(go(P0, t), k, 0))


def bubbles():
    """air that was caught in the hinge and under the lid: it comes out under the edge when the shell claps, each a moment later, and rises, wobbling. Before that they wait 100 m down"""
    rng = np.random.default_rng(15)
    n = 34
    x = rng.choice([-1, 1], n)*rng.uniform(.05, .30, n)
    m_ = .43 - .9*(np.abs(x) - .05)**2*3 + rng.normal(0, .02, n)
    r = np.exp(rng.normal(np.log(.0032), .5, n)).clip(.0012, .0095)
    P0 = pl.shell(x, m_, .012)
    late = rng.uniform(0, .22, n)
    late = (np.floor((17.25 + late)*60) + .5)/60 - 17.25               # between two pictures: they are there or not, nothing smears
    push = rng.uniform(.3, 1, n)
    v = .22 + .10*np.sqrt(r/.003)
    V, F, A = balls(0*P0, r, rng, (.96, 1), 14, 20)
    k = len(V)//n

    def where(t):
        a = np.maximum(t - 17.25 - late, 0)
        P = P0.copy()
        P[:, 2] += v*a
        P += .014*np.stack([np.sin(a*17 + x*50), np.cos(a*15 + x*40), 0*a], 1)*np.minimum(a*3, 1)[:, None] + pl.NH*(.3*(1 - np.exp(-a/.3)))[:, None]*.20*push[:, None]
        P[:, 2] -= np.where(t - 17.25 > late, 0, 100)
        return V + np.repeat(P, k, 0)

    m, n_ = material("BUBBLE")
    g = n_.node("ShaderNodeBsdfGlass", {"Color": (1, 1, 1), "Roughness": 0.0, "IOR": 1/1.33})
    water.finish(n_, g)
    move.pts(mesh("BUBBLES", V, F, m), where)


def cloud(name, path, loc, col, density, aniso=.3, frames=None):
    """a small cloud from computed grids (openvdb), as a volume. frames (first, last): one file for every sixtieth of a second, the number in the name is the scene's own"""
    v = bpy.data.volumes.new(name); v.filepath = path
    if frames:
        v.is_sequence, v.frame_start, v.frame_duration, v.frame_offset, v.sequence_mode = True, frames[0], frames[1] - frames[0] + 1, frames[0] - 1, "CLIP"
    ob = bpy.data.objects.new(name, v)
    bpy.context.scene.collection.objects.link(ob)
    m, n = material(name)
    a = n.node("ShaderNodeAttribute", attribute_name="density").outputs["Fac"]
    # the water between it and the camera: dims its colour and lies over it as a glow (emission in step with the density adds up to exactly that)
    def through(t):
        return np.exp(-np.array(water.EXT)*float(np.linalg.norm(np.asarray(loc) - water.begins(np.asarray(loc), t))))
    glow = lambda t: np.array(water.SIDE)*(1 - through(t))
    three = lambda f: n.comb(*[n.at(lambda t, k=k: float(f(t)[k])) for k in range(3)])
    vol = n.node("ShaderNodeVolumePrincipled", {"Color": three(lambda t: np.array(col)*through(t)), "Anisotropy": aniso, "Emission Color": three(lambda t: glow(t)/glow(t).max())})
    n.put(vol.inputs["Emission Strength"], n.math("MULTIPLY", a, n.at(lambda t: density*float(glow(t).max()))))
    n.put(vol.inputs["Density"], n.math("MULTIPLY", a, density))
    vol.inputs["Density Attribute"].default_value = ""
    n.out(None, volume=vol)
    v.materials.append(m)
    v.render.space = "WORLD" if hasattr(v.render, "space") else v.render.space
    return ob


def put(sc, t, q="draft"):
    if q != "move":
        specks()
    bubbles()
    # the sand from under the lid (puff_film.py). The ink of the stretch was built too (ink_build.py) and left out: seen through the cloud the lit sand smears sideways (see NOTES)
    p = f"{CACHE}/film/puff.npz"
    if os.path.exists(p):
        d = np.load(p)
        a, b = int(d["first"]), int(d["last"])
        if move.FILM[0]:
            cloud("SAND_PUFF", f"{CACHE}/film/puff_{a:05d}.vdb", d["loc"], (.62, .55, .43), .9, .4, (a, b))
        elif a <= round(t*60) <= b:
            cloud("SAND_PUFF", f"{CACHE}/film/puff_{round(t*60):05d}.vdb", d["loc"], (.62, .55, .43), .9, .4)
