"""The flat drawing turns real: a front of light crosses the cut-out; ahead of it is the drawing, behind
it are the real pelican and bicycle, and the drawn side peels off in shards that are left above as the
pair falls.

    root = build_transform(bird, bike_root)          bird: a built Pelican (only .root is used)
    set_transform(root, x, frame=HOLD, gain=1.0)     x 0 the drawing .. 1 all real; about 1.1 s of film

Everything lives in bike space under `root` (viewer on -Y, forward = +X = screen right), so move, spin
and scale `root` to fall with it. Call set_transform after posing the bird or the bike, because the
reveal is measured on the vertices as they are. Needs transform_art/ (transform_art/capture.mjs).
"""
import json
import math
import os
import tempfile

import bpy
import numpy as np
from mathutils import Vector

from . import geo, mats
from .bike import S, px
from .geo import Builder, V, norm, smoothstep

ART = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'transform_art')
HOLD = 24                                  # loop frame whose cranks match bike.THETA0
SWEEP = (0.07, 0.72)                       # x range in which the front crosses
LIFE = 0.28                                # x a shard stays in the air
SHARD = 0.074                              # shard size, metres
D = norm(V(-1.0, 0.0, -0.62))              # the front travels from head and handlebars down to the tail
E = V(-D[2], 0.0, D[0])
HOT = (0.60, 0.78, 1.0)


def jag(s):
    """The zigzag of the front, as a function of distance along it."""
    def tri(x):
        return 2 * np.abs(2 * (x - np.floor(x + 0.5))) - 1
    wob = geo.noise(np.stack([s * 23.0, s * 0, s * 0], axis=-1), 1.0, 77) - 0.5
    return 0.050 * tri(s / 0.19) + 0.020 * tri(s / 0.067 + 0.3) + 0.030 * wob


def front_value(p):
    return p @ D + jag(p @ E)


# ---------------------------------------------------------------- pictures

def _pixels(image):
    w, h = image.size
    a = np.empty(w * h * 4, np.float32)
    image.pixels.foreach_get(a)
    return a.reshape(h, w, 4)


def true_colour(path, cache):
    """A scene-linear EXR that the AgX view shows as the original drawing. Renders nothing."""
    out = os.path.join(cache, os.path.splitext(os.path.basename(path))[0] + '.exr')
    src = bpy.data.images.load(path)
    a = _pixels(src)
    bpy.data.images.remove(src)
    if not os.path.exists(out):
        q = np.round(a[..., :3] * 63).astype(np.int64)
        key = (q[..., 0] * 64 + q[..., 1]) * 64 + q[..., 2]
        uniq, inv = np.unique(key, return_inverse=True)
        want = np.stack([uniq // 4096, uniq // 64 % 64, uniq % 64], axis=1) / 63.0
        want = np.where(want <= 0.04045, want / 12.92, ((want + 0.055) / 1.055) ** 2.4)
        n = len(uniq)
        w = 256
        h = (n + w - 1) // w
        goal = np.zeros((w * h, 3), np.float32)
        goal[:n] = want
        x = goal.copy()
        sc = bpy.context.scene
        vs, st = sc.view_settings, sc.render.image_settings
        before = (vs.view_transform, vs.look, vs.exposure, st.file_format, st.color_mode, st.color_depth)
        vs.view_transform, vs.look, vs.exposure = 'AgX', 'AgX - Medium High Contrast', 0.0
        st.file_format, st.color_mode, st.color_depth = 'PNG', 'RGB', '16'
        probe = bpy.data.images.new('_probe', w, h, float_buffer=True)
        tmp = os.path.join(cache, '_probe.png')
        rgba = np.ones((w * h, 4), np.float32)
        first = goal.copy()
        for step in range(36):
            rgba[:, :3] = x
            probe.pixels.foreach_set(rgba.ravel())
            probe.save_render(tmp, scene=sc)
            got = bpy.data.images.load(tmp)
            got.colorspace_settings.name = 'Non-Color'
            g = _pixels(got)[..., :3].reshape(-1, 3)
            bpy.data.images.remove(got)
            g = np.where(g <= 0.04045, g / 12.92, ((g + 0.055) / 1.055) ** 2.4)
            if step > 8 and step % 3 == 0:
                # AgX cannot show a bright saturated orange: give up brightness there, keep the hue
                over = (g - goal).max(axis=1) > 0.075
                goal[over] = np.maximum(goal[over] * 0.92, first[over] * 0.70)
            x = np.clip(x * np.clip((goal + 0.004) / (g + 0.004), 0.55, 1.8) ** 0.9, 0.0, 9.0).astype(np.float32)
        bpy.data.images.remove(probe)
        os.remove(tmp)
        vs.view_transform, vs.look, vs.exposure, st.file_format, st.color_mode, st.color_depth = before
        lin = np.ones(a.shape, np.float32)
        lin[..., :3] = x[:n][inv.reshape(a.shape[:2])]
        img = bpy.data.images.new('_lin', a.shape[1], a.shape[0], alpha=True, float_buffer=True)
        img.pixels.foreach_set(lin.ravel())
        img.filepath_raw, img.file_format = out, 'OPEN_EXR'
        img.save()
        bpy.data.images.remove(img)
    return out, a[..., 3]


def card_material(name, colour_path, alpha_path):
    t = mats.Tree(name)
    col = t.n('TexImage', {'extension': 'CLIP'})
    col.image = bpy.data.images.load(colour_path)
    alpha = t.n('TexImage', {'extension': 'CLIP'})
    alpha.image = bpy.data.images.load(alpha_path)
    alpha.image.colorspace_settings.name = 'sRGB'
    hot = t.attr('hot').outputs['Fac']
    glow = t.n('Emission', None, Color=col.outputs['Color'])
    gain = t.n('Value')
    gain.outputs[0].default_value = 1.0
    t.set(glow, 'Strength', gain.outputs[0])
    white = t.n('Emission', None, Color=(*HOT, 1.0), Strength=3.2)
    a = t.n('MixShader')
    t.set(a, '0', t.math('MINIMUM', hot, 1.0))
    t.set(a, '1', glow)
    t.set(a, '2', white)
    clear = t.n('BsdfTransparent')
    m = t.n('MixShader')
    t.set(m, '0', alpha.outputs['Alpha'])
    t.set(m, '1', clear)
    t.set(m, '2', a)
    t.surface(m)
    return t.m, col, alpha, gain


# ---------------------------------------------------------------- the reveal

def gate_group(name, keep_behind, domain):
    """Delete what is on the wrong side of the front, from the 'gate' attribute."""
    g = bpy.data.node_groups.new(name, 'GeometryNodeTree')
    g.interface.new_socket(name='Geometry', in_out='INPUT', socket_type='NodeSocketGeometry')
    g.interface.new_socket(name='Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry')
    gin, gout = g.nodes.new('NodeGroupInput'), g.nodes.new('NodeGroupOutput')
    attr = g.nodes.new('GeometryNodeInputNamedAttribute')
    attr.data_type = 'FLOAT'
    attr.inputs['Name'].default_value = 'gate'
    value = g.nodes.new('ShaderNodeValue')
    cmp = g.nodes.new('FunctionNodeCompare')
    cmp.data_type = 'FLOAT'
    cmp.operation = 'GREATER_THAN' if keep_behind else 'LESS_EQUAL'
    a, b = [s for s in cmp.inputs if s.enabled and s.type == 'VALUE'][:2]
    g.links.new(attr.outputs['Attribute'], a)
    g.links.new(value.outputs[0], b)
    rm = g.nodes.new('GeometryNodeDeleteGeometry')
    rm.domain = domain
    g.links.new(gin.outputs[0], rm.inputs['Geometry'])
    g.links.new(cmp.outputs[0], rm.inputs['Selection'])
    g.links.new(rm.outputs[0], gout.inputs[0])
    return g, value


def set_gate(ob, values):
    attrs = ob.data.attributes
    a = attrs.get('gate') or attrs.new('gate', 'FLOAT', 'POINT')
    a.data.foreach_set('value', np.asarray(values, np.float32))
    ob.data.update_tag()


def points_of(ob):
    if ob.type == 'CURVES':
        a = ob.data.attributes['position']
        co = np.empty(len(a.data) * 3, np.float32)
        a.data.foreach_get('vector', co)
    else:
        co = np.empty(len(ob.data.vertices) * 3, np.float32)
        ob.data.vertices.foreach_get('co', co)
    return co.reshape(-1, 3).astype(float)


def voronoi_cells(lo, hi, size, rng):
    """Convex cells covering the XZ rectangle lo..hi."""
    xs = np.arange(lo[0] - size / 2, hi[0] + size, size)
    zs = np.arange(lo[1] - size / 2, hi[1] + size, size)
    seeds = np.array([(x, z) for x in xs for z in zs]) + rng.uniform(-0.42, 0.42, (len(xs) * len(zs), 2)) * size
    nz = len(zs)
    cells = []
    for i, c in enumerate(seeds):
        ix, iz = divmod(i, nz)
        poly = [c + np.array(d) * size * 1.6 for d in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        for jx in range(max(ix - 2, 0), min(ix + 3, len(xs))):
            for jz in range(max(iz - 2, 0), min(iz + 3, nz)):
                o = seeds[jx * nz + jz]
                if jx == ix and jz == iz or not poly:
                    continue
                n, m = o - c, (o + c) / 2
                out = []
                for k, p in enumerate(poly):
                    q = poly[(k + 1) % len(poly)]
                    dp, dq = np.dot(p - m, n), np.dot(q - m, n)
                    if dp <= 0:
                        out.append(p)
                    if dp * dq < 0:
                        out.append(p + (q - p) * (dp / (dp - dq)))
                poly = out
        if len(poly) > 2:
            cells.append(np.array(poly))
    return cells


class Transform:
    def __init__(self, bird, bike_root, art=ART, parent=None, seed=9, light=True, name='xf'):
        meta = json.loads(open(os.path.join(art, 'meta.json')).read())
        self.name, self.art = name, art
        self.cache = os.path.join(tempfile.gettempdir(), 'pelican_xf_%d' % os.getpid())
        os.makedirs(self.cache, exist_ok=True)
        self.root = geo.empty(name, parent)
        for r in (bird.root, bike_root):
            r.parent = self.root
        self.real_roots = (bird.root, bike_root)
        rng = np.random.default_rng(seed)

        x0, y0, x1, y1 = meta['box']                 # screen px of the 1920x1080 drawing

        def to_bike(sx, sy):
            return px(1008 + (sx - 970) / 0.9, 994 + (sy - 956) / 0.9)

        a, b = to_bike(x0, y1), to_bike(x1, y0)
        self.lo, self.hi = np.array((a[0], a[2])), np.array((b[0], b[2]))
        self.size = self.hi - self.lo
        self.frames = meta['frames']
        hold = os.path.join(art, 'hold.png')
        colour, alpha = true_colour(hold, self.cache)
        self.alpha = alpha                           # bottom row first
        self.mat, self.col_node, self.alpha_node, self.gain = card_material(name + '_card', colour, hold)
        self.hold_images = (self.col_node.image, self.alpha_node.image)
        self.loaded = None                           # (index, colour, alpha) of the one loop frame in memory

        # the card: a fine grid, eaten by the front
        nx, nz = int(self.size[0] / 0.008) + 1, int(self.size[1] / 0.008) + 1
        gx, gz = np.meshgrid(np.linspace(self.lo[0], self.hi[0], nx), np.linspace(self.lo[1], self.hi[1], nz),
                             indexing='ij')
        v = np.stack([gx, 0 * gx, gz], axis=-1).reshape(-1, 3)
        self.card = geo.mesh_obj(name + '_card', v, geo.grid_faces(nx, nz), mat=self.mat, parent=self.root,
                                 smooth=False)
        self._uv(self.card, v)
        set_gate(self.card, front_value(v))

        values = front_value(v)[self.opaque(v) > 0.05]
        self.f0, self.f1 = float(values.min()) - 0.03, float(values.max()) + 0.03

        # shards: only where there is drawing
        verts, tris, owner, centre = [], [], [], []
        n = 0
        for cell in voronoi_cells(self.lo, self.hi, SHARD, rng):
            cell = np.clip(cell, self.lo, self.hi)
            c = cell.mean(0)
            probe = np.vstack([cell, (cell + c) / 2, c])
            if self.opaque(np.stack([probe[:, 0], 0 * probe[:, 0], probe[:, 1]], axis=1)).max() < 0.5:
                continue
            pts = np.stack([cell[:, 0], np.full(len(cell), -0.002), cell[:, 1]], axis=1)
            verts.append(pts)
            tris += [(n, n + k, n + k + 1) for k in range(1, len(pts) - 1)]
            owner += [len(centre)] * len(pts)
            centre.append((c[0], -0.002, c[1]))
            n += len(pts)
        self.rest = np.vstack(verts)
        self.owner = np.array(owner)
        self.centre = np.array(centre)
        m = len(centre)
        self.shards = geo.mesh_obj(name + '_shards', self.rest, f3=np.array(tris), mat=self.mat, parent=self.root,
                                   smooth=False)
        self._uv(self.shards, self.rest)
        geo.set_attr(self.shards.data, 'hot', np.zeros(n), 'FLOAT')
        self.tau = self._release(front_value(self.centre))
        self.axis = norm(rng.normal(0, 1, (m, 3)))
        self.turn = rng.uniform(2.0, 6.5, m) * rng.choice((-1, 1), m)
        away = np.stack([rng.normal(0.0, 0.22, m), -rng.uniform(0.05, 0.55, m), rng.uniform(0.35, 1.05, m)], axis=1)
        self.away = away + D * -0.16            # kicked back toward the side still drawn flat

        # the front itself: a hair-thin bolt that lies on the drawing
        self.s = np.linspace(-1.3, 1.3, 900)
        self.bolt_mat = mats.emission(name + '_bolt', *HOT, 22.0)
        self.bolt = geo.mesh_obj(name + '_bolt', self._bolt_verts(0.0, False), geo.grid_faces(len(self.s), 6, True),
                                 mat=self.bolt_mat, parent=self.root)
        for ob in (self.card, self.shards, self.bolt):
            ob.visible_diffuse = ob.visible_glossy = ob.visible_shadow = False
            ob.visible_volume_scatter = False

        # gates
        self.card_gate, self.card_value = gate_group(name + '_gate_card', False, 'FACE')
        self.card.modifiers.new('gate', 'NODES').node_group = self.card_gate
        groups = {k: gate_group('%s_gate_%s' % (name, k), True, d) for k, d in (('MESH', 'FACE'), ('CURVES', 'CURVE'))}
        self.real_values = [g[1] for g in groups.values()]
        self.real = []
        bpy.context.view_layer.update()
        for r in self.real_roots:
            for ob in r.children_recursive:
                if ob.type in groups:
                    ob.modifiers.new('gate', 'NODES').node_group = groups[ob.type][0]
                    self.real.append(ob)

        self.light = None
        if light:
            L = bpy.data.lights.new(name + '_flash', 'AREA')
            L.color, L.size, L.energy = (0.62, 0.76, 1.0), 0.35, 0.0
            self.light = geo.link(bpy.data.objects.new(name + '_flash', L), parent=self.root)
            self.light.location = (1.15, -1.1, 1.9)
            self.light.rotation_euler = Vector((-1.05, 1.1, -1.2)).to_track_quat('-Z', 'Y').to_euler()

    # ------------------------------------------------------------ helpers

    def opaque(self, p):
        """Alpha of the held frame under points of the card plane."""
        h, w = self.alpha.shape
        u = ((p[:, 0] - self.lo[0]) / self.size[0] * (w - 1)).clip(0, w - 1).astype(int)
        v = ((p[:, 2] - self.lo[1]) / self.size[1] * (h - 1)).clip(0, h - 1).astype(int)
        return self.alpha[v, u]

    def _uv(self, ob, v):
        me = ob.data
        uv = me.uv_layers.new(name='UVMap')
        loops = np.empty(len(me.loops), np.int32)
        me.loops.foreach_get('vertex_index', loops)
        data = (v[loops][:, (0, 2)] - self.lo) / self.size
        uv.uv.foreach_set('vector', data.astype(np.float32).ravel())

    def radius(self, x):
        k = np.clip((np.asarray(x, float) - SWEEP[0]) / (SWEEP[1] - SWEEP[0]), 0, 1)
        k = 0.55 * k + 0.45 * k * k * (3 - 2 * k)
        return self.f0 + (self.f1 - self.f0) * k

    def _release(self, f):
        xs = np.linspace(SWEEP[0], SWEEP[1], 400)
        return np.interp(f, self.radius(xs), xs)

    def _bolt_verts(self, r, on):
        p = D[None, :] * (r - jag(self.s))[:, None] + E[None, :] * self.s[:, None]
        p[:, 1] = -0.006
        near = np.zeros(len(p))
        for off in ((0, 0), (0.022, 0), (-0.022, 0), (0, 0.022), (0, -0.022)):
            near = np.maximum(near, self.opaque(p + V(off[0], 0, off[1])))
        w = np.where((near > 0.3) & on, 1.0, 0.0)
        rad = 0.0034 * w * (0.45 + 1.1 * geo.noise(p, 31.0, 78))
        th = np.arange(6) / 6 * geo.TAU
        ring = D[None, :] * np.cos(th)[:, None] + V(0, 1, 0)[None, :] * np.sin(th)[:, None]
        return (p[:, None, :] + ring[None, :, :] * rad[:, None, None]).reshape(-1, 3)

    def _frame(self, frame):
        if frame is None or frame % self.frames == HOLD:
            self.col_node.image, self.alpha_node.image = self.hold_images
            return
        i = frame % self.frames
        if self.loaded is None or self.loaded[0] != i:
            path = os.path.join(self.art, 'loop_%03d.png' % i)
            colour, _ = true_colour(path, self.cache)
            old = self.loaded
            self.loaded = (i, bpy.data.images.load(colour), bpy.data.images.load(path))
            self.col_node.image, self.alpha_node.image = self.loaded[1:]
            if old:
                for image in old[1:]:
                    bpy.data.images.remove(image)
        self.col_node.image, self.alpha_node.image = self.loaded[1:]

    # ------------------------------------------------------------ state

    def flash(self, x):
        """Lightning strength 0..1: the strike, a restrike, then a falling glow while the front runs."""
        def hit(c, w):
            return math.exp(-((x - c) / w) ** 2)
        run = float(smoothstep(0.05, 0.12, x) * (1 - smoothstep(0.62, 0.98, x)))
        return min(1.0, hit(0.055, 0.035) + 0.6 * hit(0.17, 0.03) + run * (0.22 + 0.10 * math.sin(x * 70) ** 2))

    def set(self, x, frame=HOLD, gain=1.0):
        """x 0 drawing .. 1 real. frame: which still of the drawing (only while x is 0). gain scales the
        drawing's light, 2 ** -exposure if the shot is not developed at exposure 0."""
        x = float(np.clip(x, 0, 1))
        self._frame(frame if x <= 0 else HOLD)
        self.gain.outputs[0].default_value = gain
        bpy.context.view_layer.update()
        r = float(self.radius(x))
        if x <= 0:
            r = -1e4
        if x >= 1:
            r = 1e4
        self.card_value.outputs[0].default_value = r
        self.card_gate.update_tag()
        for value in self.real_values:
            value.outputs[0].default_value = r
            value.id_data.update_tag()
        inv = np.array(self.root.matrix_world.inverted())
        for ob in self.real:
            M = inv @ np.array(ob.matrix_world)
            set_gate(ob, front_value(points_of(ob) @ M[:3, :3].T + M[:3, 3]))
        self.card.hide_render = self.card.hide_viewport = x >= 1

        # shards
        age = (x - self.tau) / LIFE
        live = (age > 0) & (age < 1) & (x < 1)
        k = np.clip(age, 0, 1)
        i = self.owner
        c = self.centre[i]
        d = self.rest - c
        ax = self.axis[i]
        ang = (self.turn * k)[i][:, None]
        rot = (d * np.cos(ang) + np.cross(ax, d) * np.sin(ang) + ax * np.sum(ax * d, axis=1)[:, None] * (1 - np.cos(ang)))
        size = (1 - k ** 3)[i][:, None]
        travel = (0.28 * k + 0.72 * k ** 2)[i][:, None]
        v = c + rot * size + self.away[i] * travel * 0.62
        v[~live[i]] = c[~live[i]]
        geo.set_verts(self.shards, v)
        hot = np.where(live, np.clip(1 - k * 3.4, 0, 1) * 0.85 + np.clip(k - 0.72, 0, 1) * 0.9, 0)
        geo.set_attr(self.shards.data, 'hot', hot[i], 'FLOAT')
        self.shards.hide_render = self.shards.hide_viewport = not live.any()

        on = SWEEP[0] - 0.02 < x < SWEEP[1] + 0.02
        geo.set_verts(self.bolt, self._bolt_verts(r if on else 0.0, on))
        self.bolt.hide_render = self.bolt.hide_viewport = not on
        if self.light:
            self.light.data.energy = 95.0 * self.flash(x) if 0 < x < 1 else 0.0
        bpy.context.view_layer.update()


_transforms = {}


def build_transform(bird, bike_root, parent=None, **kw):
    t = Transform(bird, bike_root, parent=parent, **kw)
    _transforms[t.root.name] = t
    return t.root


def set_transform(root, x, frame=HOLD, gain=1.0):
    _transforms[root.name].set(x, frame, gain)


def transform_of(root):
    return _transforms[root.name]
