"""Small photo studio in Blender for the things on the signs. shoot() leaves a linear picture with alpha in cache/signs/parts/<name>.npy for kit.py."""
import math
import os
import sys

import bpy
import numpy as np
from mathutils import Matrix, Vector

from common import look
from common.card import card
from signs.nodes import G, S, mat                                               # noqa: F401
from signs.spec import PARTS

ROOT = "/root/worlds"
ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
FAST = "fast" in ARGS


def start(world=(0, 0, 0), power=1.0):
    sc = look.fresh()
    w = bpy.data.worlds.new("w")
    sc.world = w
    w.use_nodes = True
    b = w.node_tree.nodes["Background"]
    b.inputs[0].default_value, b.inputs[1].default_value = (*world, 1), power
    return sc


def cam(sc, pos, at, lens=85, up=(0, 0, 1), f=None, focus=None, sx=0.0, sy=0.0):
    o = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    sc.collection.objects.link(o)
    look.aim(o, pos, at, up)
    d = o.data
    d.lens, d.sensor_width, d.sensor_fit = lens, 36, "HORIZONTAL"
    D = (Vector(pos) - Vector(at)).length
    d.clip_start, d.clip_end = D / 100, D * 400
    d.shift_x, d.shift_y = sx, sy
    if f:
        d.dof.use_dof = True
        d.dof.aperture_fstop, d.dof.focus_distance = f, focus or D
    sc.camera = o
    return o


def area(sc, pos, at, w, h, power, col=(1, 1, 1), spread=180, cam_vis=False, shape="RECTANGLE", tex=None):
    """softbox; power in watts for sizes in Blender units"""
    l = bpy.data.lights.new("area", "AREA")
    l.shape, l.size, l.size_y, l.energy, l.color, l.spread = shape, w, h, power, col, math.radians(spread)
    o = bpy.data.objects.new("area", l)
    look.aim(o, pos, at, (0, .01, 1))
    o.visible_camera = cam_vis
    sc.collection.objects.link(o)
    return o


def card_(sc, pos, at, w, h, col=(1, 1, 1), power=1.0, cam_vis=False):
    """white or black sheet, glowing or not: something for shiny things to mirror"""
    me = bpy.data.meshes.new("card")
    me.from_pydata([(-w / 2, -h / 2, 0), (w / 2, -h / 2, 0), (w / 2, h / 2, 0), (-w / 2, h / 2, 0)], [], [(0, 1, 2, 3)])
    m, g = mat("card", True)
    g.out(g.emit(col, power), haze=False)
    me.materials.append(m)
    o = bpy.data.objects.new("card", me)
    look.aim(o, pos, at, (0, .01, 1))
    o.visible_camera = cam_vis
    sc.collection.objects.link(o)
    return o


def mesh(sc, name, V, F, m=None, smooth=True, uv=None, attrs=None):
    """V n x 3, F m x 4 or m x 3 (numpy). uv per vertex. attrs: name -> per vertex float or colour"""
    me = bpy.data.meshes.new(name)
    V, F = np.asarray(V, np.float32), np.asarray(F, np.int32)
    k = F.shape[1]
    me.vertices.add(len(V))
    me.vertices.foreach_set("co", V.ravel())
    me.loops.add(F.size)
    me.loops.foreach_set("vertex_index", F.ravel())
    me.polygons.add(len(F))
    me.polygons.foreach_set("loop_start", np.arange(0, F.size, k, dtype=np.int32))
    me.update(calc_edges=True)
    if smooth:
        me.shade_smooth()
    if uv is not None:
        u = me.uv_layers.new(name="UVMap")
        u.data.foreach_set("uv", np.asarray(uv, np.float32)[F.ravel()].ravel())
    for n, a in (attrs or {}).items():
        a = np.asarray(a, np.float32)
        if a.ndim == 1:
            me.attributes.new(n, "FLOAT", "POINT").data.foreach_set("value", a)
        else:
            c = np.concatenate([a, np.ones((len(a), 1), np.float32)], 1) if a.shape[1] == 3 else a
            me.attributes.new(n, "FLOAT_COLOR", "POINT").data.foreach_set("color", c.ravel())
    if m is not None:
        me.materials.append(m)
    me.validate()
    o = bpy.data.objects.new(name, me)
    sc.collection.objects.link(o)
    return o


def grid(nu, nv, wrap_u=False, wrap_v=False):
    """faces of a grid whose point (i, j) has the number i * nv + j"""
    a, b = nu if wrap_u else nu - 1, nv if wrap_v else nv - 1
    i, j = np.meshgrid(np.arange(a), np.arange(b), indexing="ij")
    i, j = i.ravel(), j.ravel()
    i1, j1 = (i + 1) % nu, (j + 1) % nv
    return np.stack([i * nv + j, i1 * nv + j, i1 * nv + j1, i * nv + j1], 1)


def lathe(sc, name, prof, m, n=128, smooth=True, sub=0):
    """prof: [(radius, z)] from bottom to top, turned round z; hard edges come from double points"""
    p = np.asarray(prof, float)
    a = np.linspace(0, 2 * np.pi, n, endpoint=False)
    V = np.stack([p[:, None, 0] * np.cos(a), p[:, None, 0] * np.sin(a), np.repeat(p[:, None, 1], n, 1)], -1).reshape(-1, 3)
    F = grid(len(p), n, wrap_v=True)[:, ::-1]
    uv = np.stack([np.tile(a / 2 / np.pi, len(p)), np.repeat(np.linspace(0, 1, len(p)), n)], 1)
    return mesh(sc, name, V, F, m, smooth, uv)


def tube(sc, name, P, r, m, n=16, cap=True):
    P = np.asarray(P, float)
    r = np.broadcast_to(np.asarray(r, float), (len(P),))
    T = np.gradient(P, axis=0)
    T /= np.linalg.norm(T, axis=1, keepdims=True) + 1e-12
    u = np.cross(T[0], (0, 0, 1) if abs(T[0][2]) < .9 else (1, 0, 0))
    U = []
    for t in T:                                                              # frame carried along, no twist
        u = u - t * (u @ t)
        u /= np.linalg.norm(u) + 1e-12
        U.append(u)
    U = np.array(U)
    B = np.cross(T, U)
    a = np.linspace(0, 2 * np.pi, n, endpoint=False)
    V = P[:, None] + r[:, None, None] * (U[:, None] * np.cos(a)[None, :, None] + B[:, None] * np.sin(a)[None, :, None])
    F = grid(len(P), n, wrap_v=True)
    V = V.reshape(-1, 3)
    if cap:
        V = np.concatenate([V, P[:1], P[-1:]])
        k = np.arange(n)
        c0, c1 = len(V) - 2, len(V) - 1
        e = (len(P) - 1) * n
        F = np.concatenate([F, np.stack([np.full(n, c0), (k + 1) % n, k, k], 1)[:, [0, 1, 2, 2]], np.stack([np.full(n, c1), e + k, e + (k + 1) % n, e + k], 1)[:, [0, 1, 2, 2]]])
        F3 = F[-2 * n:, :3]
        F = np.concatenate([np.concatenate([F[:-2 * n, [0, 1, 2]], F[:-2 * n, [0, 2, 3]]]), F3])
    return mesh(sc, name, V, F, m)


def box(sc, name, size, m, bevel=.01, seg=4, loc=(0, 0, 0), rot=(0, 0, 0)):
    import bmesh
    b = bmesh.new()
    bmesh.ops.create_cube(b, size=1)
    bmesh.ops.scale(b, vec=size, verts=b.verts)
    if bevel:
        bmesh.ops.bevel(b, geom=b.edges[:], offset=bevel, segments=seg, profile=.5, affect="EDGES", clamp_overlap=True)
    me = bpy.data.meshes.new(name)
    b.to_mesh(me)
    b.free()
    me.shade_smooth()
    me.materials.append(m)
    o = bpy.data.objects.new(name, me)
    o.location, o.rotation_euler = loc, rot
    sc.collection.objects.link(o)
    return o


def instances(sc, name, me, P, R=None, s=None):
    """many copies as geometry-node instances would cost memory in Python objects, so: plain linked objects"""
    from mathutils import Euler
    for i, p in enumerate(P):
        o = bpy.data.objects.new(name, me)
        o.location = p
        if R is not None:
            o.rotation_euler = Euler(tuple(R[i]))
        if s is not None:
            o.scale = (s[i],) * 3 if np.ndim(s[i]) == 0 else tuple(s[i])
        sc.collection.objects.link(o)


def shoot(sc, name, size, samples=128, alpha=True, thr=.01, crop=None, denoise=True, blur=False, passes=()):
    """draws, keeps cache/signs/parts/<name>.npy (linear, premultiplied, half floats, top row first)"""
    if FAST:
        size, samples = (size[0] // 3, size[1] // 3), max(24, samples // 4)
    r, c = sc.render, sc.cycles
    r.film_transparent = alpha
    r.resolution_x, r.resolution_y = size
    c.samples, c.adaptive_threshold, c.use_denoising = samples, thr, denoise
    r.use_motion_blur = blur
    s = r.image_settings
    if hasattr(s, "media_type"):
        s.media_type = "IMAGE"
    s.file_format, s.color_depth, s.color_mode, s.exr_codec = "OPEN_EXR", "16", "RGBA", "ZIP"
    p = f"{ROOT}/raw/signs/{name}.exr"
    r.filepath = p
    with card():
        bpy.ops.render.render(write_still=True)
    s.file_format, s.color_mode, s.quality = "JPEG", "RGB", 93                    # for looking: out/signs/p_<name>.jpg, in the film's colours
    bpy.data.images["Render Result"].save_render(f"{ROOT}/out/signs/p_{name}.jpg", scene=sc)
    im = bpy.data.images.load(p, check_existing=False)
    o = np.empty(len(im.pixels), np.float32)
    im.pixels.foreach_get(o)
    a = o.reshape(size[1], size[0], im.channels)[::-1]
    if a.shape[2] == 3:
        a = np.concatenate([a, np.ones_like(a[..., :1])], -1)
    np.save(f"{PARTS}/{name}.tmp.npy", np.clip(np.nan_to_num(a), 0, 6e4).astype(np.float16))
    os.replace(f"{PARTS}/{name}.tmp.npy", f"{PARTS}/{name}.npy")
    bpy.data.images.remove(im)
    print("PART", name, a.shape, "alpha", round(float(a[..., 3].mean()), 3), "mean", a[..., :3].mean((0, 1)).round(3), "max", round(float(a[..., :3].max()), 1), flush=True)
