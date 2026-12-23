"""The cartoon is only a shell: struck by lightning it cracks open from the head backwards, and inside it is the real
pelican on the real bicycle.

    xf = build_transform(toon_root, toon_objects, real_objects, seed=9, toon_at=None)
    set_transform(x, t)                x = ride.real(t), after both pairs have been posed for that frame

toon_at(t) poses the cartoon at film time t. It is used only while building, to learn where each piece is at the instant
it comes off; without it the pieces come off from the pose the cartoon was built in. (toon_pair() gives one.)

x <= 0: only the cartoon. x >= 1: only the real pair, but pieces already in the air go on flying until GONE, so keep
calling it with the film's t until then. Everything is worked out from (x, t, the pose of the moment); no state.

How it is made. Every cartoon mesh is cut along the cells of one warped Voronoi pattern (through its triangles, not along
them) into pieces, each given a thickness, a chamfered broken edge and an inside. While x is between 0 and 1 these
pieces ARE the cartoon: they follow its pose, carry its materials and its normals, and part along their edges as the
cracks arrive. When the front reaches a piece it is let go in world space with the speed the pair had at that instant,
and the air, which is not falling, takes it: it is left behind above them. The real pair is hidden ahead of the front by
a node modifier per object, so nobody else's hide flags are touched.
"""
from assets.hide import hide as _hide
import hashlib
import heapq
import inspect
import math
import os
import pickle
import tempfile
import time

import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

import ride
from . import geo, mats
from .feathers import FeatherSet, realise
from .geo import Builder, V, norm, smoothstep

SPAN = ride.TURN1 - ride.TURN0
GONE = ride.TURN1 + 0.75                        # by now the last piece is far out of the picture
STRIKE = V(0.13, 0.0, 1.16)                     # bike space: the crown of the head
SWEEP = (0.10, 0.80)                            # x at which the first and the last piece come off
THICK = 0.0085                                  # of the shell, metres in bike space
WIND = V(0.4, 7.5, 6.0)                         # the gale comes up the cliff
EDGE_LEN = 0.0095                               # the finest the cartoon's triangles are cut to before breaking
HOT = 'xf_heat'


# ---------------------------------------------------------------- where the front is

def front_value(p):
    """Distance from the strike as the break travels: quick along the bill, slower down into the bicycle."""
    d = np.asarray(p, float) - STRIKE
    x = np.where(d[..., 0] > 0, d[..., 0] * 0.52, d[..., 0] * 1.0)
    return np.sqrt(x * x + 0.35 * d[..., 1] ** 2 + (d[..., 2] * 0.92) ** 2)


F_END = 1.36


def front_at(x):
    """Radius of the break at x: it starts with a jolt, hesitates over the breast, then runs."""
    k = np.clip((np.asarray(x, float) - SWEEP[0]) / (SWEEP[1] - SWEEP[0]), 0, 1)
    return F_END * (0.62 * k + 0.38 * k * k)


def x_of(f):
    g = np.linspace(SWEEP[0], SWEEP[1], 400)
    return np.interp(f, front_at(g), g)


# ---------------------------------------------------------------- cutting a mesh along cells

class Cut:
    """Triangles whose corners are remembered as points inside the source's triangles, so that anything the source has
    (positions in any pose, colours, normals) can be carried over by three weights."""

    def __init__(self, v, tri):
        self.src = tri
        n = len(v)
        self.vb = np.zeros(n, np.int64)                         # source triangle of each vertex ..
        self.vw = np.zeros((n, 3))                              # .. and its weights in it
        for k in range(3):
            self.vb[tri[:, k]] = np.arange(len(tri))
        for k in range(3):
            own = tri[self.vb, k] == np.arange(n)
            self.vw[own] = np.eye(3)[k]
        self.f = tri.copy()
        self.fb = np.arange(len(tri))
        self.fw = np.tile(np.eye(3)[None], (len(tri), 1, 1))    # weights of the three corners
        self.v = v

    def at(self, src_values):
        """Carry per-vertex values of the source over to the present vertices."""
        a = src_values[self.src[self.vb]]
        return np.einsum('ij...,ij->i...', a, self.vw)

    def _split(self, marked, frac=None):
        """One new vertex on every marked face edge (f, e). Returns its index per (f, e), and its weights."""
        nf = len(self.f)
        a, b = self.f, np.roll(self.f, -1, axis=1)
        lo, hi = np.minimum(a, b), np.maximum(a, b)
        s = np.full((nf, 3), 0.5) if frac is None else frac     # from corner e towards corner e + 1
        w = self.fw * (1 - s)[..., None] + np.roll(self.fw, -1, axis=1) * s[..., None]
        out = np.full((nf, 3), -1, np.int64)
        key = (lo * len(self.v) + hi)[marked]
        uniq, first, inv = np.unique(key, return_index=True, return_inverse=True)
        out[marked] = len(self.v) + inv
        fi, ei = np.nonzero(marked)
        nb, nw = self.fb[fi[first]], w[fi[first], ei[first]]
        w[marked] = w[fi, ei]
        base = self.v
        pts = np.einsum('ij,ijk->ik', nw, self._src_v[self.src[nb]])
        self.vb, self.vw, self.v = np.concatenate([self.vb, nb]), np.vstack([self.vw, nw]), np.vstack([base, pts])
        return out, w

    def _pick(self, groups, ext, extw):
        """New faces from (rows, [(i, j, k), ..]) picks out of each face's extended corner list."""
        f, fb, fw, row = [], [], [], []
        for rows, picks, roll in groups:
            for p in picks:
                sel = roll[p] if isinstance(p, int) else p
                f.append(ext[rows][:, sel] if roll is None else np.take_along_axis(ext[rows], roll[:, p], 1))
                fw.append(extw[rows][:, sel] if roll is None
                          else np.take_along_axis(extw[rows], roll[:, p][..., None], 1))
                fb.append(self.fb[rows])
                row.append(rows)
        return np.vstack(f), np.concatenate(fb), np.vstack(fw), np.concatenate(row)

    def refine(self, limit, rounds=5, extra=()):
        """Halve every edge longer than its face's `limit` until none is. `extra`: per-face arrays to carry along."""
        self._src_v = self.v.copy() if not hasattr(self, '_src_v') else self._src_v
        extra = [limit] + list(extra)
        for _ in range(rounds):
            p = self.v[self.f]
            long = np.linalg.norm(np.roll(p, -1, axis=1) - p, axis=2) > extra[0][:, None]
            if not long.any():
                break
            mid, mw = self._split(long)
            ext, extw = np.hstack([self.f, mid]), np.concatenate([self.fw, mw], axis=1)
            count = long.sum(1)
            groups = []
            r0 = np.nonzero(count == 0)[0]
            groups.append((r0, [[0, 1, 2]], None))
            turn = lambda s: np.stack([(s + k) % 3 for k in range(3)] + [3 + (s + k) % 3 for k in range(3)], axis=1)
            r1 = np.nonzero(count == 1)[0]
            groups.append((r1, [[0, 3, 2], [3, 1, 2]], turn(np.argmax(long[r1], axis=1))))
            r2 = np.nonzero(count == 2)[0]
            groups.append((r2, [[3, 1, 4], [0, 3, 4], [0, 4, 2]], turn((np.argmin(long[r2], axis=1) + 1) % 3)))
            r3 = np.nonzero(count == 3)[0]
            groups.append((r3, [[0, 3, 5], [3, 1, 4], [5, 4, 2], [3, 4, 5]], None))
            self.f, self.fb, self.fw, row = self._pick(groups, ext, extw)
            extra = [e[row] for e in extra]
        return extra[1:]

    def fracture(self, cell, margin, plate):
        """Cut along the borders between plates. cell: per vertex, plate: per cell. margin(p_index, a, b): how much
        nearer vertex p is to cell a than to b (>= 0 where it belongs to a). Returns the plate of every face."""
        k = cell[self.f]
        kn = np.roll(k, -1, axis=1)
        c, cn = plate[k], plate[kn]
        cross = c != cn
        a, b = self.f, np.roll(self.f, -1, axis=1)
        frac = np.full(c.shape, 0.5)
        ga, gb = margin(a[cross], k[cross], kn[cross]), margin(b[cross], k[cross], kn[cross])
        frac[cross] = np.clip(ga / np.maximum(ga - gb, 1e-12), 0.06, 0.94)
        # the same point from both sides
        x, xw = self._split(cross, frac)
        count = cross.sum(1)
        three = np.nonzero(count == 3)[0]
        cw = xw[three].mean(1)
        ctr = np.full(len(self.f), -1, np.int64)
        ctr[three] = len(self.v) + np.arange(len(three))
        self.vb = np.concatenate([self.vb, self.fb[three]])
        self.vw = np.vstack([self.vw, cw])
        self.v = np.vstack([self.v, np.einsum('ij,ijk->ik', cw, self._src_v[self.src[self.fb[three]]])])
        allw = np.zeros((len(self.f), 1, 3))
        allw[three, 0] = cw
        ext, extw = np.hstack([self.f, x, ctr[:, None]]), np.concatenate([self.fw, xw, allw], axis=1)
        groups, faces = [], []
        r0 = np.nonzero(count == 0)[0]
        groups.append((r0, [[0, 1, 2]], None))
        faces.append(c[r0, 0])
        r2 = np.nonzero(count == 2)[0]
        s = (np.argmin(cross[r2], axis=1) + 2) % 3                       # the corner alone: opposite the whole edge
        turn = np.stack([(s + k) % 3 for k in range(3)] + [3 + (s + k) % 3 for k in range(3)], axis=1)
        groups.append((r2, [[0, 3, 5], [3, 1, 2], [3, 2, 5]], turn))
        faces += [c[r2, s], c[r2, (s + 1) % 3], c[r2, (s + 1) % 3]]
        groups.append((three, [[0, 3, 6], [0, 6, 5], [1, 4, 6], [1, 6, 3], [2, 5, 6], [2, 6, 4]], None))
        faces += [c[three, k] for k in (0, 0, 1, 1, 2, 2)]
        self.f, self.fb, self.fw, row = self._pick(groups, ext, extw)
        return np.concatenate(faces), row


def labels(n, a, b):
    """Connected components of n things joined by pairs (a, b)."""
    lab = np.arange(n)
    while True:
        la, lb = lab[a], lab[b]
        lo, hi = np.minimum(la, lb), np.maximum(la, lb)
        if (lo == hi).all():
            return lab
        np.minimum.at(lab, hi, lo)
        while True:
            up = lab[lab]
            if (up == lab).all():
                break
            lab = up


def warped(q):
    """The cells are straight-edged in this space, a little ragged in ours."""
    push = lambda s, f: np.stack([geo.noise(q, f, s + i) - 0.5 for i in range(3)], axis=1)
    return q + 0.007 * push(50, 45.0) + 0.005 * push(60, 130.0)


def nearest(p, q, room=6e7):
    """Index of the nearest of q for every p."""
    q = np.asarray(q, np.float32)
    half = np.sum(q * q, 1) * 0.5
    out = np.empty(len(p), np.int64)
    step = max(1, int(room // max(len(q), 1)))
    for i in range(0, len(p), step):
        g = np.asarray(p[i:i + step], np.float32) @ q.T
        g -= half
        out[i:i + step] = np.argmax(g, axis=1)
    return out


def mesh_points(ob, what='co'):
    me = ob.data
    if ob.type == 'CURVES':
        a = me.attributes['position'].data
        co = np.empty(len(a) * 3, np.float32)
        a.foreach_get('vector', co)
        return co.reshape(-1, 3).astype(float)
    src = me.vertices if what == 'co' else me.vertex_normals
    co = np.empty(len(src) * 3, np.float32)
    src.foreach_get('co' if what == 'co' else 'vector', co)
    return co.reshape(-1, 3).astype(float)


def rotations(axis, angle):
    """(m, 3, 3) matrices about unit axes."""
    x, y, z = axis.T
    c, s = np.cos(angle), np.sin(angle)
    k = 1 - c
    return np.stack([np.stack([c + x * x * k, x * y * k - z * s, x * z * k + y * s], -1),
                     np.stack([y * x * k + z * s, c + y * y * k, y * z * k - x * s], -1),
                     np.stack([z * x * k - y * s, z * y * k + x * s, c + z * z * k], -1)], axis=1)


# ---------------------------------------------------------------- materials

@mats.cached
def shell_inside():
    """The broken edge and the inside of the shell: a skin of coloured glaze on coarse pale biscuit; within, dull and
    sooty, with the marks of the hand that made it. 'xf_deep' 0 at the outer face, 1 at the inner, 2 inside."""
    t = mats.Tree('shell_inside')
    pos = t.attr('rest').outputs['Vector']
    deep = t.attr('xf_deep').outputs['Fac']
    heat = t.attr(HOT).outputs['Fac']
    col = t.attr('col').outputs['Color']
    grit = t.noise(pos, 420.0, 5, 0.72)
    lay = t.noise(t.vmath('MULTIPLY', pos, (60.0, 60.0, 60.0)), 1.0, 5, 0.65)
    clay = t.vmath('MULTIPLY', (0.50, 0.43, 0.335), t.ramp(grit, 0.25, 0.75, 0.55, 1.18))
    clay = t.mix(t.ramp(lay, 0.45, 0.70), clay, (0.27, 0.215, 0.155))
    swipe = t.noise(t.vmath('MULTIPLY', pos, (22.0, 9.0, 60.0)), 1.0, 4, 0.6, 0.8)
    dull = t.vmath('MULTIPLY', (0.120, 0.102, 0.084), t.ramp(swipe, 0.3, 0.7, 0.55, 1.45))
    dull = t.mix(t.ramp(t.noise(pos, 17.0, 6, 0.7), 0.46, 0.66), dull, (0.020, 0.017, 0.014))
    base = t.mix(t.ramp(deep, 1.0, 1.35), clay, dull)
    base = t.mix(t.ramp(deep, 0.10, 0.20, 1.0, 0.0), base, col)
    h = t.math('ADD', t.math('MULTIPLY', grit, 0.7), t.math('MULTIPLY', swipe, 0.8))
    p = t.principled(Base_Color=base, Roughness=t.ramp(deep, 0.10, 0.25, 0.25, 0.86), Normal=t.bump(h, 0.0014, 0.9),
                     Specular_IOR_Level=0.35)
    # hot to cold: white, straw, orange, a dull red that is hardly there
    r = t.n('ValToRGB')
    t.set(r, 'Fac', heat)
    e = r.color_ramp.elements
    e[0].position, e[0].color = 0.0, (0, 0, 0, 1)
    e[1].position, e[1].color = 1.0, (1.0, 0.80, 0.56, 1)
    for at, c in ((0.12, (0.10, 0.008, 0.001)), (0.35, (0.55, 0.085, 0.010)), (0.60, (1.0, 0.30, 0.055)),
                  (0.82, (1.0, 0.56, 0.22))):
        q = e.new(at)
        q.color = (*c, 1)
    flick = t.ramp(t.noise(pos, 55.0, 3), 0.25, 0.75, 0.45, 1.25)
    gain = t.math('MULTIPLY', t.math('MULTIPLY', t.math('POWER', heat, 3.4), 24.0), flick)
    glow = t.n('Emission', None, Color=r.outputs[0], Strength=gain)
    add = t.n('AddShader')
    t.set(add, '0', p)
    t.set(add, '1', glow)
    t.surface(add)
    t.m.cycles.emission_sampling = 'NONE'
    return t.m


@mats.cached
def chip_mat():
    """Crumbs: glaze on some faces, biscuit on the others ('col'), a few still glowing."""
    t = mats.Tree('shell_chips')
    heat = t.attr(HOT).outputs['Fac']
    p = t.principled(Base_Color=t.attr('col').outputs['Color'], Roughness=0.42)
    e = t.n('Emission', None, Color=(1.0, 0.36, 0.08, 1), Strength=t.math('MULTIPLY', t.math('POWER', heat, 2.0), 22.0))
    add = t.n('AddShader')
    t.set(add, '0', p)
    t.set(add, '1', e)
    t.surface(add)
    t.m.cycles.emission_sampling = 'NONE'
    return t.m


@mats.cached
def steam_mat():
    """A torn puff in an object's own unit sphere; how thick it is comes from the object ('thick', 'age')."""
    t = mats.Tree('xf_steam')
    pos = t.n('TexCoord').outputs['Object']
    own = lambda q: t.n('Attribute', {'attribute_name': q, 'attribute_type': 'OBJECT'}).outputs['Fac']
    r = t.n('VectorMath', {'operation': 'LENGTH'})
    t.set(r, '0', pos)
    seed = t.n('CombineXYZ', None, X=t.math('MULTIPLY', t.n('ObjectInfo').outputs['Random'], 40.0), Y=own('age')).outputs[0]
    n = t.noise(t.vmath('ADD', t.vmath('MULTIPLY', pos, (1.0, 1.0, 0.45)), seed), 2.6, 6.0, 0.66, 1.6)
    soft = t.ramp(r.outputs['Value'], 0.05, 0.98, 1.0, 0.0)
    d = t.ramp(t.math('ADD', n, t.math('MULTIPLY', soft, 0.16)), 0.58, 0.92)
    d = t.math('MULTIPLY', t.math('MULTIPLY', d, soft), own('thick'))
    t.volume(t.n('VolumeScatter', None, Color=(0.86, 0.89, 0.93, 1), Anisotropy=0.45, Density=d))
    t.m.cycles.emission_sampling = 'NONE'
    return t.m


@mats.cached
def bolt_mat():
    t = mats.Tree('strike')
    e = t.n('Emission', None, Color=(0.74, 0.84, 1.0, 1), Strength=1.0)
    e.name = 'STRIKE'
    t.surface(e)
    t.m.cycles.emission_sampling = 'NONE'
    return t.m


# ---------------------------------------------------------------- hiding what is not there yet

def gate_group(name, domain, keep):
    """Deletes what the 'gate' attribute puts ahead of the front (keep='behind'), or everything (keep=None)."""
    g = bpy.data.node_groups.new(name, 'GeometryNodeTree')
    g.interface.new_socket(name='Geometry', in_out='INPUT', socket_type='NodeSocketGeometry')
    g.interface.new_socket(name='Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry')
    gin, gout = g.nodes.new('NodeGroupInput'), g.nodes.new('NodeGroupOutput')
    if keep is None:                                            # an empty geometry
        join = g.nodes.new('GeometryNodeJoinGeometry')
        g.links.new(join.outputs[0], gout.inputs[0])
        return g, None
    attr = g.nodes.new('GeometryNodeInputNamedAttribute')
    attr.data_type = 'FLOAT'
    attr.inputs['Name'].default_value = 'gate'
    value = g.nodes.new('ShaderNodeValue')
    cmp = g.nodes.new('FunctionNodeCompare')
    cmp.data_type, cmp.operation = 'FLOAT', 'GREATER_THAN'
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
    a = ob.data.attributes.get('gate') or ob.data.attributes.new('gate', 'FLOAT', 'POINT')
    a.data.foreach_set('value', np.asarray(values, np.float32))
    ob.data.update_tag()


# the ragged edge of the front on the real pair: a few crossed waves (cheap enough for every hair on the bird)
RAGS = (np.array([(61, 23, 38), (-34, 57, 29), (18, -47, 66), (88, -31, -52), (-73, -84, 41)], float), np.array([0.4, 2.1, 3.7, 5.0, 1.2]))


class Gates:
    """One modifier per object, switched between off, the front, and nothing at all."""

    def __init__(self, objects):
        self.none = gate_group('xf_gone', None, None)[0]
        self.cut = {'MESH': gate_group('xf_front_mesh', 'FACE', 'behind'),
                    'CURVES': gate_group('xf_front_hair', 'CURVE', 'behind')}
        self.fuzz = gate_group('xf_fuzz', 'CURVE', 'behind')
        self.mods = {}
        for ob in objects:
            m = ob.modifiers.new('xf_gate', 'NODES')
            m.node_group = self.none
            m.show_render = m.show_viewport = False
            self.mods[ob.name] = m

    def show(self, ob, how):
        """how: 'all', 'none' or 'front'."""
        m = self.mods[ob.name]
        on = how != 'all'
        if on:
            want = self.none if how == 'none' else self.fuzz[0] if how == 'fuzz' else self.cut[ob.type][0]
            if m.node_group != want:
                m.node_group = want
        if m.show_render != on:
            m.show_render = m.show_viewport = on

    def move(self, value):
        for _, node in self.cut.values():
            node.outputs[0].default_value = value
            node.id_data.update_tag()


# ---------------------------------------------------------------- flight

def pair_matrix(t):
    p = ride.pair(float(t))
    h, a, r = (math.radians(p[k]) for k in ('heading', 'pitch', 'roll'))
    m = np.eye(4)
    m[:3, :3] = geo.rot_z(h) @ geo.rot_y(a) @ geo.rot_x(r) * p['scale']
    m[:3, 3] = p['pos']
    return m


class Flight:
    """Things let go one by one: where from, how fast, how much the air has to say. All in world space."""

    def __init__(self, tau, centre, out, k, kick, spin, rng, extra=None):
        """centre, out: bike space at the moment of release. k: seconds the air needs to stop it."""
        m = len(tau)
        self.tau, self.k = tau, k
        grid = np.linspace(ride.TURN0 - 0.02, ride.TURN1 + 0.1, 160)
        at = np.clip(((tau - grid[0]) / (grid[1] - grid[0])).round().astype(int), 0, len(grid) - 1)
        mats_ = np.stack([pair_matrix(g) for g in grid])
        after = np.stack([pair_matrix(g + 1e-3) for g in grid])
        self.M = np.stack([pair_matrix(q) for q in tau]) if m < 400 else mats_[at]
        c = np.einsum('mij,mj->mi', self.M[:, :3, :3], centre) + self.M[:, :3, 3]
        d = np.einsum('mij,mj->mi', after[at][:, :3, :3], centre) + after[at][:, :3, 3] \
            - np.einsum('mij,mj->mi', mats_[at][:, :3, :3], centre) - mats_[at][:, :3, 3]
        self.c0 = c
        o = norm(np.einsum('mij,mj->mi', self.M[:, :3, :3], out))
        self.v0 = d / 1e-3 + o * kick[:, None] + rng.normal(0, 0.16, (m, 3)) * kick[:, None]
        if extra is not None:
            self.v0 = self.v0 + np.einsum('mij,mj->mi', self.M[:, :3, :3], extra)
        self.vinf = WIND * rng.uniform(0.75, 1.2, (m, 1)) + V(0, 0, -9.2) * k[:, None]
        self.axis = norm(rng.normal(0, 1, (m, 3)))
        self.spin = spin * rng.choice((-1, 1), m)

    def at(self, t):
        """(age, centre in the world, rotation) of everything at film time t."""
        age = np.maximum(t - self.tau, 0.0)
        e = 1 - np.exp(-age / self.k)
        c = self.c0 + self.vinf * age[:, None] + (self.v0 - self.vinf) * (self.k * e)[:, None]
        soft = age - 0.05 * (1 - np.exp(-age / 0.05))
        return age, c, rotations(self.axis, self.spin * soft)


# ---------------------------------------------------------------- the whole thing

class Transform:
    def __init__(self, toon_root, toon_objects, real_objects, seed=9, toon_at=None, steam=True, bolt=True, feathers=True):
        self.rng = np.random.default_rng(seed)
        self.seed = seed
        self.toon_root = toon_root
        self.toon = [ob for ob in toon_objects if ob.type == 'MESH' and len(ob.data.polygons)]
        self.toon_other = [ob for ob in toon_objects if ob not in self.toon and ob.type in ('MESH', 'CURVES')]
        self.real = [ob for ob in real_objects if ob.type in ('MESH', 'CURVES')]
        self.root = geo.empty('xf')                 # stays at the world's origin: what flies is in world space
        bpy.context.view_layer.update()
        steps = [self._gather, self._broken, lambda: self._sample(toon_at), self._time, self._mesh, self._crumbs]
        steps += [self._spray] + [self._steam] * bool(steam) + [self._loose_feathers] * bool(feathers) + [self._strike] * bool(bolt) + [self._lamps, self._real_gates]
        took = []
        for f in steps:
            t0 = time.time()
            f()
            took.append('%s %.1f' % (getattr(f, '__name__', '?').strip('_'), time.time() - t0))
        print('CHECK transform: %d pieces, %d shell vertices; seconds: %s' % (self.np, self.nv, ', '.join(took)), flush=True)

    # ------------------------------------------------------------ reading the cartoon

    def _root_inv(self):
        return np.array(self.toon_root.matrix_world.inverted())

    def _pose(self, normals=False):
        """The cartoon's vertices (and normals) as they are now, in bike space."""
        inv = self._root_inv()
        out, nor = [], []
        for ob, flip in zip(self.toon, self.flip):
            M = inv @ np.array(ob.matrix_world)
            out.append(mesh_points(ob) @ M[:3, :3].T + M[:3, 3])
            if normals:
                nor.append(mesh_points(ob, 'no') @ np.linalg.inv(M[:3, :3]))
        v = np.vstack(out).astype(np.float32)
        return (v, norm(np.vstack(nor)).astype(np.float32)) if normals else v

    def _gather(self):
        self.flip = [False] * len(self.toon)
        tri, ob_of, mat_of, self.slots, n = [], [], [], [], 0
        self.sizes = []
        for i, ob in enumerate(self.toon):
            me = ob.data
            me.calc_loop_triangles()
            f = np.empty(len(me.loop_triangles) * 3, np.int32)
            me.loop_triangles.foreach_get('vertices', f)
            m = np.empty(len(me.loop_triangles), np.int32)
            me.loop_triangles.foreach_get('material_index', m)
            here = []
            for mat in (list(me.materials) or [None]):
                if mat not in self.slots:
                    self.slots.append(mat)
                here.append(self.slots.index(mat))
            tri.append(f.reshape(-1, 3).astype(np.int64) + n)
            mat_of.append(np.array(here)[np.clip(m, 0, len(here) - 1)])
            ob_of.append(np.full(len(tri[-1]), i))
            n += len(me.vertices)
            self.sizes.append(len(me.vertices))
        self.tri, self.tri_ob, self.tri_mat = np.vstack(tri), np.concatenate(ob_of), np.concatenate(mat_of)
        self.v0, self.n0 = self._pose(True)
        # attributes by name, over all the objects; whatever one lacks is zero
        self.attrs = {}
        kinds = {'FLOAT': ('value', 1), 'FLOAT_VECTOR': ('vector', 3), 'FLOAT_COLOR': ('color', 4),
                 'BYTE_COLOR': ('color', 4), 'FLOAT2': ('vector', 2)}
        at = 0
        for ob, k in zip(self.toon, self.sizes):
            for a in ob.data.attributes:
                if a.domain != 'POINT' or a.data_type not in kinds or a.name in ('position', 'gate', 'custom_normal') \
                        or a.name.startswith('.'):
                    continue
                field, dim = kinds[a.data_type]
                d = np.empty(k * dim, np.float32)
                a.data.foreach_get(field, d)
                kind = 'FLOAT_COLOR' if dim == 4 else a.data_type
                full = self.attrs.setdefault(a.name, (kind, np.zeros((n, dim), np.float32)))
                if full[1].shape[1] == dim:
                    full[1][at:at + k] = d.reshape(k, dim)
            at += k
        if 'col' not in self.attrs:
            self.attrs['col'] = ('FLOAT_COLOR', np.full((n, 4), 0.7, np.float32))
        if 'rest' not in self.attrs:
            self.attrs['rest'] = ('FLOAT_VECTOR', self.v0.copy())
        # flat faces of the cartoon that are lit inside out are turned round
        used = np.zeros(n, bool)
        used[self.tri] = True
        self.used = used

    # ------------------------------------------------------------ breaking it

    def _broken(self):
        """_break(), or what it worked out the last time for this very mesh, seed and code (kept in the temp folder)."""
        code = ''.join(inspect.getsource(q) for q in (Cut, labels, nearest, warped, Transform._break, Transform._edges, Transform._thickness))
        key = hashlib.sha1(code.encode() + repr((self.seed, THICK, EDGE_LEN)).encode() + self.v0.tobytes() + self.tri.tobytes()).hexdigest()[:16]
        path = os.path.join(tempfile.gettempdir(), 'xf_break_%s.pkl' % key)
        had = set(self.__dict__)
        try:
            with open(path, 'rb') as f:
                self.__dict__.update(pickle.load(f))
        except (OSError, EOFError, pickle.UnpicklingError):
            self._break()
            made = {k: q for k, q in self.__dict__.items() if k not in had}
            tmp = path + '.%d' % os.getpid()
            try:
                with open(tmp, 'wb') as f:
                    pickle.dump(made, f, protocol=5)
                os.replace(tmp, path)
            except OSError:
                pass
        self.rng = np.random.default_rng(self.seed + 1)         # the same from here on, either way

    def _break(self):
        v, tri, rng = self.v0.astype(float), self.tri, self.rng
        n = len(v)
        comp = labels(n, np.concatenate([tri[:, 0], tri[:, 1]]), np.concatenate([tri[:, 1], tri[:, 2]]))
        uniq, comp = np.unique(comp, return_inverse=True)
        nc = len(uniq)
        lo, hi = np.full((nc, 3), 1e9), np.full((nc, 3), -1e9)
        np.minimum.at(lo, comp, v)
        np.maximum.at(hi, comp, v)
        extent = (hi - lo).max(1)
        # signed volume says which way a closed part faces
        a, b, c = (v[tri[:, k]] for k in range(3))
        mid_c = np.stack([np.bincount(comp, v[:, q], nc) for q in range(3)], 1) / np.bincount(comp, minlength=nc)[:, None]
        vol = np.bincount(comp[tri[:, 0]], np.einsum('ij,ij->i', a - mid_c[comp[tri[:, 0]]], np.cross(b - a, c - a)) / 6, nc)
        area = np.linalg.norm(np.cross(b - a, c - a), axis=1) / 2
        carea = np.bincount(comp[tri[:, 0]], area, nc)
        # an open sheet (a feather's lobe) has no inside: it cracks with the shell it lies on but is given no thickness
        ea = np.concatenate([tri[:, 0], tri[:, 1], tri[:, 2]])
        eb = np.concatenate([tri[:, 1], tri[:, 2], tri[:, 0]])
        have = np.sort(eb * n + ea)
        k = ea * n + eb
        lone = have[np.clip(np.searchsorted(have, k), 0, len(have) - 1)] != k
        hem = np.bincount(comp[ea[lone]], np.linalg.norm(v[ea[lone]] - v[eb[lone]], axis=1), nc)
        closed = hem <= 0
        solid = closed | ((extent > 0.09) & (hem ** 2 < 9.0 * carea))      # a bag with an open mouth is still a shell
        vol = np.where(solid, vol, 1.0)
        # which half of the pair: the bicycle's pieces are cut to a smaller measure
        names = np.array([ob.name.lower() for ob in self.toon])
        wheelish = np.array(['bike' in q or 'wheel' in q or 'tyre' in q for q in names])
        fam = np.zeros(nc, int)
        fam[comp[tri[:, 0]]] = wheelish[self.tri_ob]
        # seeds: big plates in some places, a mess of small ones in others
        self.seeds, seed_fam, plate_of = [], [], []
        for k in (0, 1):
            sel = (fam[comp[tri[:, 0]]] == k) & (extent[comp[tri[:, 0]]] > 0.03)
            if not sel.any():
                continue

            def radius(p, k=k):
                return (0.026 if k else 0.019) + 0.013 * geo.noise(p, 11.0, 40 + k)

            def plates(p, k=k):
                big = smoothstep(0.30, 0.68, geo.noise(p, 5.5, 44 + k))
                return 0.040 + 0.045 * big if k else 0.042 + 0.125 * big
            nn = self.n0.astype(float)
            p = geo.surface_sample(v, nn, tri[sel], radius, rng, 6.0)[0]
            q = geo.surface_sample(v, nn, tri[sel], plates, rng, 9.0)[0]
            # a plate is a clutch of cells, so its outline is all corners and bays; some plates go to bits
            d = np.sum(p ** 2, 1)[:, None] - 2 * p @ q.T + np.sum(q ** 2, 1)[None]
            own = np.argmin(d * (0.75 + 0.5 * rng.random((1, len(q)))), axis=1)
            bits = (rng.random(len(q)) < (0.25 if k else 0.13))[own] | (rng.random(len(p)) < 0.035)
            plate = np.where(bits, len(q) + np.arange(len(p)), own)
            plate_of.append(plate + (max(x.max() for x in plate_of) + 1 if plate_of else 0))
            self.seeds.append(p)
            seed_fam.append(np.full(len(p), k))
        self.seeds, seed_fam, plate_of = np.vstack(self.seeds), np.concatenate(seed_fam), np.concatenate(plate_of)

        clock = [time.time()]
        cut = Cut(v, tri)
        mat, = cut.refine(np.where(solid[comp[tri[:, 0]]], EDGE_LEN, 0.022), 5, (self.tri_mat,))
        p = cut.v
        clock.append(time.time())
        w = warped(p)
        vcomp = comp[tri[cut.vb, np.argmax(cut.vw, axis=1)]]
        cell = np.zeros(len(p), np.int64)
        for k in (0, 1):
            ids = np.nonzero(seed_fam == k)[0]
            rows = np.nonzero(fam[vcomp] == k)[0]
            if len(rows) and len(ids):
                cell[rows] = ids[nearest(w[rows], self.seeds[ids])]
        clock.append(time.time())
        # a small part goes whole with the piece it sits on
        small = (extent < 0.028) | (closed & (extent < 0.055))
        if small.any():
            mid = (lo + hi)[small] / 2
            home = np.zeros(nc, np.int64)
            for k in (0, 1):
                ids, cs = np.nonzero(seed_fam == k)[0], np.nonzero(small)[0]
                mine = fam[cs] == k
                if len(ids) and mine.any():
                    home[cs[mine]] = ids[nearest(mid[mine], self.seeds[ids])]
            cell = np.where(small[vcomp], home[vcomp], cell)
        S = self.seeds

        def margin(i, a, b):                                    # a, b: the cells of the edge's two ends
            return np.sum((w[i] - S[b]) ** 2, 1) - np.sum((w[i] - S[a]) ** 2, 1)
        fcell, row = cut.fracture(cell, margin, plate_of)
        clock.append(time.time())
        self.face_mat = mat[row]
        turned = vol[comp[cut.src[cut.fb, 0]]] < 0
        self.fsolid = solid[comp[cut.src[cut.fb, 0]]]
        # pieces, and their own copies of the vertices along the cracks
        uniq, piece = np.unique(fcell, return_inverse=True)
        self.np = len(uniq)
        key = piece[:, None] * len(cut.v) + cut.f
        keys, inv = np.unique(key, return_inverse=True)
        self.f = inv.reshape(-1, 3)
        self.vid, self.pid = keys % len(cut.v), keys // len(cut.v)
        self.bi = self.tri[cut.vb[self.vid]]                    # three cartoon vertices ..
        self.bw = cut.vw[self.vid].astype(np.float32)           # .. and weights, for every piece vertex
        fam_of = np.zeros(plate_of.max() + 1, int)
        fam_of[plate_of] = seed_fam
        self.family = fam_of[uniq]
        at = np.full(plate_of.max() + 1, -1)
        at[uniq] = np.arange(len(uniq))
        self.seed_piece, self.seed_fam = at[plate_of], seed_fam
        self.f[turned] = self.f[turned][:, ::-1]
        sign = np.ones(len(self.vid), np.float32)
        sign[self.f[turned]] = -1
        self.sign = sign
        self.rest = self.carry(self.v0)
        nor = self.carry(self.n0) * sign[:, None]
        self.nor0 = norm(nor)
        m = self.np
        count = np.bincount(self.pid, minlength=m).astype(float)
        self.count = count
        self.pc = np.stack([np.bincount(self.pid, self.rest[:, k], m) for k in range(3)], 1) / count[:, None]
        self.pn = norm(np.stack([np.bincount(self.pid, self.nor0[:, k], m) for k in range(3)], 1))
        fa = np.linalg.norm(np.cross(self.rest[self.f[:, 1]] - self.rest[self.f[:, 0]],
                                     self.rest[self.f[:, 2]] - self.rest[self.f[:, 0]]), axis=1) / 2
        self.pa = np.bincount(self.pid[self.f[:, 0]], fa, m)
        self.vsolid = solid[comp]
        clock.append(time.time())
        self._edges(cut)
        clock.append(time.time())
        self._thickness(comp, vol, carea, vcomp)
        clock.append(time.time())
        print('CHECK break: refine, cells, cut, pieces, edges, thickness ' + ' '.join('%.1f' % (b - a) for a, b in zip(clock, clock[1:])), flush=True)

    def carry(self, values):
        return np.einsum('ijk,ij->ik', values[self.bi], self.bw)

    def _edges(self, cut):
        """The broken outline of every piece, and how far each vertex is from it."""
        n = len(self.vid)
        fs = self.f[self.fsolid]
        a = fs.ravel()
        b = np.roll(fs, -1, axis=1).ravel()
        have = np.sort(b * n + a)
        k = a * n + b
        at = np.clip(np.searchsorted(have, k), 0, len(have) - 1)
        rim = have[at] != k
        self.ea, self.eb = a[rim], b[rim]
        self.rim, inv = np.unique(np.concatenate([self.ea, self.eb]), return_inverse=True)
        self.ra, self.rb = inv[:len(self.ea)], inv[len(self.ea):]
        self.near = np.zeros(n, np.int64)
        self.fade = np.zeros(n, np.float32)
        order = np.argsort(self.pid, kind='stable')
        starts = np.searchsorted(self.pid[order], np.arange(self.np + 1))
        rp = self.pid[self.rim]
        ro = np.argsort(rp, kind='stable')
        rs = np.searchsorted(rp[ro], np.arange(self.np + 1))
        rest32 = self.rest.astype(np.float32)
        for i in range(self.np):
            mine, edge = order[starts[i]:starts[i + 1]], ro[rs[i]:rs[i + 1]]
            if not len(edge):
                continue
            q, e = rest32[mine] - self.pc[i].astype(np.float32), rest32[self.rim[edge]] - self.pc[i].astype(np.float32)
            j = nearest(q, e)
            self.near[mine] = edge[j]
            self.fade[mine] = np.exp(-np.linalg.norm(q - e[j], axis=1) / 0.0085)
        self.cut_vid = self.vid[self.rim]                       # the same crack point from the pieces on both sides

    def _thickness(self, comp, vol, carea, vcomp):
        """The shell is never thicker than 0.38 of what it is wrapped round."""
        room = np.full(len(self.v0), 1.0)
        at = 0
        for ob, k in zip(self.toon, self.sizes):
            if not self.vsolid[at:at + k].any():
                at += k
                continue
            v = self.v0[at:at + k].astype(float)
            sgn = np.sign(vol[comp[at:at + k]])
            sgn[sgn == 0] = 1
            nn = self.n0[at:at + k] * sgn[:, None]
            sel = (self.tri[:, 0] >= at) & (self.tri[:, 0] < at + k)
            tree = BVHTree.FromPolygons(v.tolist(), (self.tri[sel] - at).tolist())
            step = max(1, k // 5000)
            idx = np.arange(0, k, step)
            idx = idx[self.used[at + idx]]
            got = np.full(len(idx), 0.06)
            org = v[idx] - nn[idx] * 0.0004
            for j, (o_, d_) in enumerate(zip(org.tolist(), (-nn[idx]).tolist())):
                h = tree.ray_cast(o_, d_, 0.06)
                if h[0] is not None:
                    got[j] = h[3]
            if len(idx):
                if step > 1:
                    kd = geo.kd(v[idx])
                    room[at:at + k] = got[geo.nearest_index(kd, v)] if k < 60000 else np.interp(np.arange(k), idx, got)
                else:
                    room[at + idx] = got
            at += k
        grain = 0.75 + 0.5 * geo.noise(self.rest, 40.0, 71)
        self.thick = np.minimum(THICK * grain, np.maximum(self.carry(room[:, None])[:, 0] * 0.38, 0.0004)).astype(np.float32)

    # ------------------------------------------------------------ when and from where

    def _sample(self, toon_at):
        """The cartoon's pose through the turn, for the moment each piece comes off."""
        self.times = np.linspace(ride.TURN0, ride.TURN0 + SPAN * (SWEEP[1] + 0.04), 9)
        if toon_at is None:
            self.poses, self.times = [self.v0], self.times[:1]
            self.wheel_v = np.zeros(self.np, int)
            return
        self.poses = []
        toon_at(float(self.times[0]) + 1 / 500)
        bpy.context.view_layer.update()
        soon = self._pose()
        for t in self.times:
            toon_at(float(t))
            bpy.context.view_layer.update()
            self.poses.append(self._pose())
        # what spins with a wheel moves too fast for that: it is turned about the axle instead
        from .bike import FRONT, REAR
        moved = np.linalg.norm(soon - self.poses[0], axis=1)
        moved = np.bincount(self.pid, self.carry(moved[:, None].astype(np.float32))[:, 0], self.np) / self.count
        pc = self._centres(self.poses[0])
        self.wheel_v = np.zeros(self.np, int)
        for k, axle in ((1, REAR), (2, FRONT)):
            r = np.hypot(pc[:, 0] - axle[0], pc[:, 2] - axle[2])
            self.wheel_v[(r < 0.31) & (np.abs(pc[:, 1]) < 0.09) & (moved > 0.0014) & (self.family == 1)] = k
        self.axles = {1: REAR, 2: FRONT}

    def _centres(self, pose):
        q = self.carry(pose)
        return np.stack([np.bincount(self.pid, q[:, k], self.np) for k in range(3)], 1) / self.count[:, None]

    def _posed_at(self, tau):
        """Every piece's vertices in bike space at its own moment tau."""
        k = np.searchsorted(self.times, tau, side='right') - 1
        k = np.clip(k, 0, max(len(self.times) - 2, 0))
        out = np.zeros((len(self.vid), 3), np.float32)
        for i in range(max(len(self.times) - 1, 1)):
            rows = np.nonzero(k[self.pid] == i)[0]
            if not len(rows):
                continue
            at = lambda j: np.einsum('ijk,ij->ik', self.poses[j][self.bi[rows]], self.bw[rows])
            a = at(i)
            if len(self.times) > 1:
                b = at(i + 1)
                before = at(i - 1) if i else 2 * a - b
                after = at(i + 2) if i + 2 < len(self.times) else 2 * b - a
                u = ((tau[self.pid[rows]] - self.times[i]) / (self.times[i + 1] - self.times[i])).clip(0, 1)[:, None]
                spin = self.wheel_v[self.pid[rows]] > 0
                lin = 0.5 * (2 * a + (b - before) * u + (2 * before - 5 * a + 4 * b - after) * u ** 2 + (3 * a - before - 3 * b + after) * u ** 3)
                if spin.any():
                    lin[spin] = self._spun(a[spin], self.pid[rows][spin], self.times[i], tau)
                a = lin
            out[rows] = a
        return out

    def _spun(self, p, pid, t0, tau):
        turn = np.array([ride.wheel(float(q)) for q in tau])[pid] - ride.wheel(float(t0))
        axle = np.stack([self.axles[k] for k in self.wheel_v[pid]])
        d = p - axle
        c, s = np.cos(turn), np.sin(turn)
        return np.stack([d[:, 0] * c + d[:, 2] * s, d[:, 1], -d[:, 0] * s + d[:, 2] * c], 1) + axle

    def _time(self):
        """When each piece goes, and when the crack reaches each point of its outline."""
        rng, m = self.rng, self.np
        f = front_value(self.pc)
        jag = 0.085 * (geo.noise(self.pc, 9.0, 81) - 0.5) + rng.normal(0, 0.012, m)
        x = x_of(np.clip(f + jag, 0, F_END))
        # a wheel goes to bits as it spins up through the front, over a turn or so
        for k in (1, 2):
            sel = self.wheel_v == k
            if sel.any():
                top = V(self.axles[k][0], 0, self.axles[k][2] + 0.24)
                x[sel] = np.clip(x_of(front_value(top)) + 0.02 + 0.20 * rng.random(sel.sum()) ** 0.8, 0, SWEEP[1])
        self.px = x
        self.tau = ride.TURN0 + SPAN * x
        self.rel = self._posed_at(self.tau)                     # bike space, as it was let go
        self.rc = np.stack([np.bincount(self.pid, self.rel[:, k], m) for k in range(3)], 1) / self.count[:, None]
        self._cracks()

    def _cracks(self):
        """Cracks run along the piece outlines from the crown, each stretch at its own speed, always ahead of the
        front: the quickest way round the net, so they branch and join as cracks do."""
        rng = self.rng
        ids, inv = np.unique(self.cut_vid, return_inverse=True)
        n = len(ids)
        p = np.zeros((n, 3))
        p[inv] = self.rest[self.rim]
        a, b = inv[self.ra], inv[self.rb]
        # the stretch between two pieces has one speed
        side = np.full(n, 0.0)
        pieces = self.pid[self.rim]
        lo, hi = np.full(n, 1 << 30), np.full(n, -1)
        np.minimum.at(lo, inv, pieces)
        np.maximum.at(hi, inv, pieces)
        rnd = np.random.default_rng(self.seed + 5)
        table = rnd.random(4096)
        luck = table[(lo * 7919 + hi * 104729) % 4096]
        slow = 0.42 + 1.75 * luck ** 2.2
        length = np.linalg.norm(p[a] - p[b], axis=1) * (slow[a] + slow[b]) / 2
        nb = [[] for _ in range(n)]
        for i, j, w in zip(a.tolist(), b.tolist(), length.tolist()):
            nb[i].append((j, w))
            nb[j].append((i, w))
        f = front_value(p)
        lab = labels(n, a, b)
        heap, best = [], np.full(n, 1e9)
        order = np.argsort(f)
        _, first = np.unique(lab[order], return_index=True)
        for i in order[first]:
            best[i] = f[i] * 0.82
            heap.append((best[i], int(i)))
        heapq.heapify(heap)
        done = np.zeros(n, bool)
        dist = best.tolist()
        while heap:
            d, i = heapq.heappop(heap)
            if done[i]:
                continue
            done[i] = True
            for j, w in nb[i]:
                q = d + w
                if q < dist[j]:
                    dist[j] = q
                    heapq.heappush(heap, (q, j))
        dist = np.minimum(np.array(dist), 9.0)
        # ahead of the front by 0.05 to 0.30 s
        x = x_of(np.clip(dist * 0.80, 0, F_END)) - 0.085
        go = np.full(n, 9.0)
        np.minimum.at(go, inv, self.px[pieces])
        x = np.clip(x, go - 0.36, go - 0.055)
        x = np.maximum(x, 0.004)
        self.tc = ride.TURN0 + SPAN * x[inv]                    # per outline point of a piece
        self.luck = luck[inv]

    # ------------------------------------------------------------ meshes

    def _mesh(self):
        n, r = len(self.vid), len(self.rim)
        self.nv, self.nr = n, r
        rows = 4
        base = n                                                # walls: rows of the outline, then the inside
        wall = []
        for k in range(rows - 1):
            a, b = base + k * r + self.ra, base + k * r + self.rb
            wall.append(np.stack([b, a, a + r, b + r], axis=1))
        wall = np.vstack(wall)
        self.inv, back = np.unique(self.f[self.fsolid], return_inverse=True)
        ni_ = len(self.inv)
        inner = back.reshape(-1, 3)[:, ::-1] + n + rows * r
        outer = self.f
        # the last wall row meets the inside at its own copies of the outline
        total = n + rows * r + ni_
        rng = self.rng
        self.rough = (rng.normal(0, 1, r) * 0.35 + 1.6 * (geo.noise(self.rest[self.rim], 160.0, 91) - 0.5)).astype(np.float32)
        me = bpy.data.meshes.new('xf_shell')
        me.vertices.add(total)
        loops = np.concatenate([wall.ravel(), outer.ravel(), inner.ravel()]).astype(np.int32)
        me.loops.add(len(loops))
        me.loops.foreach_set('vertex_index', loops)
        nw, no, ni = len(wall), len(outer), len(inner)
        me.polygons.add(nw + no + ni)
        starts = np.concatenate([np.arange(nw) * 4, nw * 4 + np.arange(no + ni) * 3]).astype(np.int32)
        me.polygons.foreach_set('loop_start', starts)
        slots = [m for m in self.slots]
        for mat in slots:
            me.materials.append(mat)
        me.materials.append(shell_inside())
        which = np.concatenate([np.full(nw, len(slots)), self.face_mat, np.full(ni, len(slots))]).astype(np.int32)
        me.polygons.foreach_set('material_index', which)
        me.vertices.foreach_set('co', np.zeros(total * 3, np.float32))
        me.update(calc_edges=True)
        me.shade_smooth()

        def spread(d):
            return np.concatenate([d] + [d[self.rim]] * rows + [d[self.inv]])
        for name, (kind, data) in self.attrs.items():
            d = spread(self.carry(data).astype(np.float32))
            a = me.attributes.new(name, kind, 'POINT')
            a.data.foreach_set({'FLOAT': 'value', 'FLOAT_COLOR': 'color'}.get(kind, 'vector'), d.ravel())
        deep = np.concatenate([np.zeros(n)] + [np.full(r, q) for q in (0.0, 0.12, 0.6, 1.0)] + [np.full(ni_, 2.0)])
        geo.set_attr(me, 'xf_deep', deep, 'FLOAT')
        geo.set_attr(me, HOT, np.zeros(total), 'FLOAT')
        self.normal = me.attributes.new('custom_normal', 'FLOAT_VECTOR', 'POINT')
        self.shell = geo.link(bpy.data.objects.new('xf_shell', me), parent=self.root)
        # how the pieces fly
        size = np.sqrt(self.pa)
        self.k = np.clip(0.11 + 2.6 * size * (0.8 + 0.4 * rng.random(self.np)), 0.12, 0.62)
        kick = rng.uniform(1.0, 3.2, self.np) * (1.25 - 0.6 * smoothstep(0.02, 0.12, size))
        spin = rng.uniform(5.0, 17.0, self.np) * np.clip(0.055 / np.maximum(size, 0.02), 0.45, 1.8)
        out = np.stack([np.bincount(self.pid, self.rel[:, k] - 0, self.np) for k in range(3)], 1) * 0 + self.pn
        # a ring of tube has no outside of its own: away from the middle of the pair then
        weak = np.linalg.norm(np.stack([np.bincount(self.pid, self.nor0[:, k], self.np) for k in range(3)], 1), axis=1) / self.count < 0.35
        away = norm(self.rc - V(-0.02, 0, 0.62) + rng.normal(0, 0.10, self.rc.shape))
        away[:, 1] += rng.choice((-1, 1), self.np) * 0.7
        out[weak] = norm(away)[weak]
        extra = np.zeros((self.np, 3))
        for kk in (1, 2):
            sel = self.wheel_v == kk
            if sel.any():
                d = self.rc[sel] - self.axles[kk]
                w = ride.LAUNCH * 0.8 / ride.WHEEL_R * 0.30     # not all of the spin: they'd be gone in a frame
                extra[sel] = np.stack([d[:, 2] * w, d[:, 1] * 0, -d[:, 0] * w], 1) + norm(d) * 1.2
        flung = rng.random(self.np) < 0.09
        out[flung] = norm(V(0.1, -1.0, 0.25) + rng.normal(0, 0.28, (flung.sum(), 3)))
        kick[flung] = rng.uniform(5.0, 13.0, flung.sum())
        self.k[flung] = np.maximum(self.k[flung], 0.35)
        self.fly = Flight(self.tau, self.rc, out, self.k, kick, spin, rng, extra)
        # one matrix per piece at release, applied to its vertices about its own middle
        self.rel_d = np.einsum('vij,vj->vi', self.fly.M[self.pid][:, :3, :3], self.rel - self.rc[self.pid]).astype(np.float32)
        # the same, sorted by piece and in 32 bits: a frame is then one small matrix product per piece
        self.order = np.argsort(self.pid, kind='stable')
        self.first = np.searchsorted(self.pid[self.order], np.arange(self.np + 1))
        turned = np.einsum('mij->mij', self.fly.M[:, :3, :3]) / np.linalg.norm(self.fly.M[:, :3, 0], axis=1)[:, None, None]
        self.rel_s = self.rel_d[self.order].astype(np.float32)
        nor = self.nor0[self.order].astype(np.float32)
        self.nor_s = np.vstack([nor[a:b] @ turned[i].T.astype(np.float32) for i, (a, b) in enumerate(zip(self.first[:-1], self.first[1:]))])
        self.nor_d = np.empty_like(self.nor_s)
        self.nor_d[self.order] = self.nor_s
        self.edgy = np.nonzero(self.fade > 0.004)[0]
        self.near_e, self.fade_e = self.near[self.edgy], self.fade[self.edgy].astype(np.float32)[:, None]
        self.poses = None

    def _tangents(self, p, nor):
        """Unit vectors in the surface, from the outline into the piece."""
        e = p[self.eb] - p[self.ea]
        side = np.cross(nor[self.ea], e)
        out = np.stack([np.bincount(self.ra, side[:, k], self.nr) + np.bincount(self.rb, side[:, k], self.nr)
                        for k in range(3)], 1)
        # at a corner folded on itself the direction means nothing (it would flicker): no pull there
        size = np.linalg.norm(side, axis=1)
        full = np.bincount(self.ra, size, self.nr) + np.bincount(self.rb, size, self.nr)
        return (out / np.maximum(np.maximum(np.linalg.norm(out, axis=1), 0.25 * full), 1e-12)[:, None]).astype(np.float32)

    def _shell_state(self, t, M):
        """Vertices, normals and heat of every piece at film time t; M carries bike space to the world now."""
        f32 = np.float32
        A = M[:3, :3].astype(f32)
        scale = float(np.linalg.norm(M[:3, 0]))
        flying = t > self.tau
        # lifting: in the last instant before it goes a piece stands off its bed
        rise = (self.pn @ M[:3, :3].T / scale * (smoothstep(-0.075, 0.0, t - self.tau) * 0.007 * scale)[:, None]).astype(f32)
        w, wn = np.empty((self.nv, 3), f32), np.empty((self.nv, 3), f32)
        # directions along the broken edge are worked out in each piece's own space: out over the sea 32 bits are too coarse
        near_, nearn = self.rel_d, self.nor_d
        spin = np.repeat((A / f32(scale))[None], self.np, axis=0)
        if flying.any():
            _, c, R = self.fly.at(t)
            c, R = (c + rise).astype(f32), R.astype(f32)
            spin[flying] = R[flying]
            ws, ns = np.empty_like(w), np.empty_like(w)
            for i in np.nonzero(flying)[0]:
                a, b = self.first[i], self.first[i + 1]
                ws[a:b] = self.rel_s[a:b] @ R[i].T + c[i]
                ns[a:b] = self.nor_s[a:b] @ R[i].T
            w[self.order], wn[self.order] = ws, ns
        if not flying.all():                                    # what still sits on the cartoon follows its pose
            rows = np.nonzero(~flying[self.pid])[0]
            pose, nor = self._pose(True)
            bi, bw = self.bi[rows], self.bw[rows].astype(f32)
            p = np.einsum('ijk,ij->ik', pose[bi], bw)
            w[rows] = p @ A.T + M[:3, 3].astype(f32) + rise[self.pid[rows]]
            q = norm(np.einsum('ijk,ij->ik', nor[bi], bw)) * self.sign[rows, None].astype(f32)
            wn[rows] = q @ A.T / f32(scale)
            near_, nearn = near_.copy(), nearn.copy()
            near_[rows], nearn[rows] = p, q
        inward = np.einsum('rij,rj->ri', spin[self.pid[self.rim]], self._tangents(near_, nearn))
        rp = self.pid[self.rim]
        since = t - self.tc
        open_ = smoothstep(0.0, 0.055, since)
        near_go = smoothstep(-0.16, 0.0, t - self.tau)[rp]
        gap = (0.0009 + 0.0011 * (1 - self.luck)) * open_ + 0.0021 * near_go * open_
        gap = np.where(flying[rp], np.maximum(gap, 0.0016), gap) * scale
        chamfer = 0.0011 * np.minimum(open_ * 1.5, 1.0) * scale
        pull = inward * (gap + chamfer)[:, None]
        out = w.copy()
        out[self.edgy] += (pull[self.near_e] * self.fade_e).astype(f32)
        th = self.thick * scale
        rim, rn = w[self.rim], wn[self.rim]
        tr = th[self.rim]
        jag = self.rough * 0.0011 * scale * open_
        row0 = out[self.rim]
        row1 = rim + inward * (gap + 0.15 * jag)[:, None] - rn * np.minimum(chamfer * 1.1, tr * 0.3)[:, None]
        row2 = rim + inward * (gap + np.abs(jag) * 1.5 + 0.0004 * scale * open_)[:, None] - rn * (tr * (0.55 + 0.1 * self.rough))[:, None]
        row3 = rim + inward * (gap + 0.0010 * scale * open_)[:, None] - rn * tr[:, None]
        iv = self.inv
        inside = out[iv] - wn[iv] * th[iv, None]
        verts = np.concatenate([out, row0, row1, row2, row3, inside])
        normals = np.concatenate([wn, norm(rn - inward * 0.5), norm(rn * 0.7 - inward), norm(-inward + rn * 0.15), norm(-inward - rn * 0.4), -wn[iv]])
        # heat: the crack's tip is white, it dies behind it; it comes back as the front arrives, and cools in the air
        tip = np.exp(-np.maximum(since, 0) / 0.032) * (since > 0)
        glow = np.clip(1.0 * tip + 0.36 * open_ * np.exp(-np.maximum(since - 0.03, 0) / 0.16) + 0.30 * near_go * open_, 0, 1)
        glow = glow * np.where(self.wheel_v[rp] > 0, 0.62, 1.0)
        cool = np.exp(-np.maximum(t - self.tau, 0) / 0.075)
        big = np.clip(np.sqrt(self.pa) / 0.060, 0.42, 1.0)      # a small bit is nearly all edge: it would read as glowing wire
        edge = np.where(flying[rp], 0.55 * cool[rp], glow) * np.where(self.wheel_v[rp] > 0, 0.75, 1.0) * np.where(since < 0.06, 1.0, big[rp])
        body = (big * np.where(flying, 0.50 * cool, 0.43 * smoothstep(-0.20, 0.0, t - self.tau)))[self.pid[iv]] * np.clip(0.45 + self.fade[iv], 0, 1)
        heat = np.concatenate([np.zeros(self.nv), edge * 0.25, edge * 0.75, edge, edge, body])
        return verts, normals, heat

    # ------------------------------------------------------------ crumbs, dust, feathers

    def _crumbs(self):
        """Chips knocked off the outlines as each piece goes, and dust with them: little broken solids."""
        rng = self.rng
        rp = self.pid[self.rim]
        for name, count, lo, hi, k0, k1, kick in (('xf_chips', 1500, 0.0018, 0.0085, 0.07, 0.22, (1.0, 5.5)),
                                                  ('xf_dust', 5200, 0.0004, 0.0016, 0.022, 0.07, (0.6, 4.5))):
            pick = rng.integers(0, self.nr, count)
            v = self.rim[pick]
            size = lo + (hi - lo) * rng.random(count) ** 2.6
            tau = self.tau[rp[pick]] + rng.exponential(0.028, count) - 0.018
            # a squashed, chipped octahedron each
            unit = np.array([(1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)], float)
            shape = unit[None] * rng.uniform(0.45, 1.25, (count, 6, 1)) + rng.normal(0, 0.16, (count, 6, 3))
            shape = shape * rng.uniform(0.35, 1.1, (count, 1, 3)) * size[:, None, None]
            faces = np.array([(0, 2, 4), (2, 1, 4), (1, 3, 4), (3, 0, 4), (2, 0, 5), (1, 2, 5), (3, 1, 5), (0, 3, 5)])
            shell = self.carry(self.attrs['col'][1])[v, :3]
            clay = V(0.42, 0.35, 0.26) * rng.uniform(0.5, 1.2, (count, 1))
            painted = rng.random((count, 6)) < (0.42 if name == 'xf_chips' else 0.12)
            col = np.where(painted[..., None], shell[:, None, :], clay[:, None, :])
            f3 = (faces[None] + (np.arange(count) * 6)[:, None, None]).reshape(-1, 3)
            ob = geo.mesh_obj(name, np.zeros((count * 6, 3)), f3=f3, color=col.reshape(-1, 3), mat=chip_mat(),
                              parent=self.root, smooth=False)
            geo.set_attr(ob.data, HOT, np.zeros(count * 6), 'FLOAT')
            ob.visible_shadow = name == 'xf_chips'
            out = norm(self.nor0[v] + rng.normal(0, 0.5, (count, 3)))
            k = rng.uniform(k0, k1, count) * (0.7 + 0.6 * size / hi)
            fly = Flight(tau, self.rel[v], out, k, rng.uniform(*kick, count), rng.uniform(15, 60, count), rng)
            hot = (rng.random(count) < 0.13) * rng.uniform(0.4, 0.95, count)
            setattr(self, name, (ob, shape * ride.BIRD, fly, hot, rng.uniform(0.25, 0.75, count)))

    def _spray(self):
        """The rain that was standing on the shell, thrown off it: drops drawn out along the way they go."""
        rng = self.rng
        rp = self.pid[self.rim]
        count = 1700
        pick = rng.integers(0, self.nr, count)
        v = self.rim[pick]
        size = 0.0007 + 0.0021 * rng.random(count) ** 3.0
        ball, quads = geo.ellipsoid((0, 0, 0), (1, 1, 1), nu=6, nv=7)
        n = len(ball)
        q = (quads[None] + (np.arange(count) * n)[:, None, None]).reshape(-1, 4)
        ob = geo.mesh_obj('xf_spray', np.zeros((count * n, 3)), q, mat=mats.droplet(), parent=self.root)
        ob.visible_shadow = False
        tau = self.tau[rp[pick]] + rng.normal(0.0, 0.030, count)
        out = norm(self.nor0[v] + rng.normal(0, 0.6, (count, 3)))
        fly = Flight(tau, self.rel[v], out, rng.uniform(0.05, 0.20, count), rng.uniform(1.0, 6.5, count), np.zeros(count), rng)
        self.spray = (ob, ball, fly, size * ride.BIRD, rng.uniform(0.15, 0.45, count))

    def _spray_state(self, t):
        ob, ball, fly, size, life = self.spray
        age, c, _ = fly.at(t)
        vel = fly.vinf + (fly.v0 - fly.vinf) * np.exp(-age / fly.k)[:, None]
        d = 1e-3
        seen = vel - (np.array(ride.centre(t + d)) - np.array(ride.centre(t))) / d      # as the camera that falls with them sees it
        long = np.linalg.norm(seen, axis=1)
        X = seen / np.maximum(long, 1e-6)[:, None]
        Y = norm(np.cross(X, V(0.31, 0.12, 0.94)))
        F = np.stack([X * (size + np.minimum(long / 420.0, 0.030))[:, None], Y * size[:, None], np.cross(X, Y) * size[:, None]], axis=2)
        live = ((t > fly.tau) & (age < life))[:, None, None]
        return c[:, None] + np.einsum('mij,kj->mki', F, ball) * live

    def _steam(self):
        rng = self.rng
        big = np.nonzero((self.family == 0) & (self.pa > np.quantile(self.pa[self.family == 0], 0.60)))[0]
        order = big[np.argsort(self.tau[big])]
        pick = order[np.linspace(0, len(order) - 1, 13).astype(int)]
        fly = Flight(self.tau[pick] - 0.02, self.rel_centre(pick), self.pn[pick], rng.uniform(0.10, 0.24, 13), rng.uniform(0.5, 2.0, 13), rng.uniform(0.5, 2.5, 13), rng)
        v, q = geo.ellipsoid((0, 0, 0), (1, 1, 1), nu=14, nv=20)
        self.steam = []
        for i in range(13):
            ob = geo.mesh_obj('xf_steam_%02d' % i, v, q, mat=steam_mat(), parent=self.root, rest=False)
            ob['thick'], ob['age'] = 0.0, 0.0
            ob.visible_shadow = False
            self.steam.append(ob)
        self.steam_fly = fly, rng.uniform(0.15, 0.27, 13), rng.uniform(0.75, 1.0, (13, 3)) * V(1.0, 1.0, 1.7), rng.uniform(0.55, 1.0, 13)

    def rel_centre(self, i):
        return self.rc[i]

    def _set_steam(self, t):
        fly, r0, shape, dens = self.steam_fly
        age, c, _ = fly.at(t)
        z = norm(WIND)
        y = norm(np.cross(z, V(1, 0, 0)))
        drift = np.stack([np.cross(y, z), y, z], axis=1)
        for i, ob in enumerate(self.steam):
            k = float(smoothstep(0.0, 0.05, age[i]) * (1 - smoothstep(0.16, 0.42, age[i])))
            _hide(ob, k < 0.02)
            if k < 0.02:
                continue
            r = r0[i] * (0.55 + 3.4 * age[i])
            m = np.eye(4)
            m[:3, :3] = drift * (shape[i] * r)[None]        # drawn out along the wind, not turning like a ball
            m[:3, 3] = c[i]
            ob.matrix_world = Matrix(m.tolist())
            ob['thick'], ob['age'] = 14.0 * dens[i] * k * (r0[i] / r) ** 0.7, float(age[i] * 1.6)
            ob.update_tag()

    def _loose_feathers(self):
        """Wet feathers forced out through the cracks, and then gone with the wind."""
        rng = self.rng
        bird = np.nonzero(self.family[self.pid[self.rim]] == 0)[0]
        # from the body and neck, not the bill or the legs: where the cartoon is pale
        col = self.carry(self.attrs['col'][1])[self.rim[bird], :3]
        pale = (col.min(1) > 0.35) & (self.rest[self.rim[bird], 2] > 0.62)
        bird = bird[pale] if pale.sum() > 50 else bird
        n = 230
        pick = rng.choice(bird, n)
        v, piece = self.rim[pick], self.pid[self.rim[pick]]
        fs = FeatherSet()
        L = 0.030 + 0.095 * rng.random(n) ** 2.0
        fs.add(np.zeros((n, 3)), V(1, 0, 0), V(0, 0, 1), L, L * rng.uniform(0.16, 0.34, n), V(0.80, 0.77, 0.70) * rng.uniform(0.62, 1.05, (n, 1)),
               curl=rng.normal(0.10, 0.14, n), bend=rng.normal(0, 0.12, n), tip=0.85)
        B = Builder()
        owner = realise(fs, 'contour', 12, rng, B, nseg=3)
        vv, cc, f4, f3 = B.arrays()
        ob = geo.mesh_obj('xf_feathers', vv, f4, f3, color=cc, mat=mats.feather(), parent=self.root,
                          attrs={'fuv': (B.fuv(), 'FLOAT_VECTOR')})
        # frames: out of the crack and swept back
        nor = self.nor0[v]
        back = norm(V(-0.75, 0, 0.65) + rng.normal(0, 0.30, (n, 3)))
        X = norm(nor * rng.uniform(0.6, 1.3, (n, 1)) + back * rng.uniform(0.2, 1.0, (n, 1)))
        Z = norm(np.cross(X, norm(rng.normal(0, 1, (n, 3)))))
        F = np.stack([X, np.cross(Z, X), Z], axis=2)
        start = np.minimum(self.tc[pick], self.tau[piece] - 0.09)
        go = self.tau[piece] + rng.exponential(0.060, n) + 0.01
        go = np.where(rng.random(n) < 0.30, go + 0.16, go)
        fly = Flight(go, self.rel[v] - nor * 0.010, nor, rng.uniform(0.035, 0.11, n), rng.uniform(0.8, 3.5, n), rng.uniform(3, 13, n), rng)
        self.feathers = (ob, vv, owner, F, start, go, fly, self.bi[v], self.bw[v], nor)

    def _feather_state(self, t, M):
        ob, rest, own, F, start, go, fly, bi, bw, nor = self.feathers
        pose = np.vstack([mesh_points(o) @ m[:3, :3].T + m[:3, 3] for o, m in self._toon_m()])
        A, scale = M[:3, :3], np.linalg.norm(M[:3, 0])
        root = np.einsum('ijk,ij->ik', pose[bi], bw) - nor * 0.010
        c = root @ A.T + M[:3, 3]
        grow = smoothstep(0.0, 0.10, t - start)
        G = np.einsum('ij,njk->nik', A / scale, F)
        shake = 0.22 * np.sin(t * 61.0 + np.arange(len(go)) * 1.7) * grow
        G = np.einsum('nij,njk->nik', rotations(G[:, :, 1], shake), G)
        age, cf, R = fly.at(t)
        loose = t > go
        c = np.where(loose[:, None], cf, c)
        G = np.where(loose[:, None, None], np.einsum('nij,njk->nik', R, np.einsum('nij,njk->nik', fly.M[:, :3, :3] / scale, F)), G)
        grow = np.where((t > start) & (age < 0.7), grow, 0.0) * scale
        return c[own] + np.einsum('vij,vj->vi', G[own], rest * grow[own][:, None])

    def _toon_m(self):
        inv = self._root_inv()
        return [(ob, inv @ np.array(ob.matrix_world)) for ob in self.toon]

    # ------------------------------------------------------------ the strike and the lamps

    def _strike(self):
        """The channel that hits the crown at TURN0: one main stroke, forks that go nowhere."""
        rng = np.random.default_rng(self.seed + 77)
        B = Builder()

        def path(a, b, levels, rough):
            p = np.array([a, b])
            for _ in range(levels):
                d = np.linalg.norm(np.diff(p, axis=0), axis=1)[:, None]
                m = (p[1:] + p[:-1]) / 2 + rng.normal(0, 1, (len(p) - 1, 3)) * d * rough * V(1, 1, 0.5)
                q = np.empty((len(p) + len(m), 3))
                q[0::2], q[1::2] = p, m
                p = q
            return p
        end = V(0, 0, 0)
        top = V(-6.0, 11.0, 46.0)                               # from the cloud behind it, relative to the crown
        main = path(top, end, 8, 0.115)
        s = np.linspace(0, 1, len(main))
        v, q, t3 = geo.tube(main, 0.0050 + 0.0080 * (1 - s), 6)
        B.add(v, q, t3)
        for i in rng.integers(len(main) // 3, len(main) - 12, 9):
            a = main[i]
            go = norm(end - top) + rng.normal(0, 0.55, 3)
            f = path(a, a + go * rng.uniform(1.2, 6.5), 5, 0.13)
            v, q, t3 = geo.tube(f, np.linspace(0.0042, 0.0010, len(f)), 5)
            B.add(v, q, t3)
        self.bolt = B.object('xf_strike', bolt_mat(), self.root)
        self.bolt_rest = B.arrays()[0]
        for flag in ('visible_diffuse', 'visible_shadow', 'visible_volume_scatter'):
            setattr(self.bolt, flag, False)

    def strike(self, t):
        """0..1: how bright the channel is."""
        u = t - ride.TURN0
        hit = lambda c, b: math.exp(-(u - c) / b) if u >= c else 0.0
        return min(1.0, hit(0.0, 0.030) + 0.55 * hit(0.150, 0.022))

    def _lamps(self):
        """What the glowing inside of the shell throws on the bird that is coming out of it."""
        self.lamps = []
        for name, at, watts, reach in (('xf_glow_a', V(0.10, 0.0, 0.98), 9.0, 0.30), ('xf_glow_b', V(-0.12, 0.0, 0.80), 12.0, 0.55),
                                       ('xf_glow_c', V(-0.10, 0.0, 0.40), 9.0, 0.95)):
            L = bpy.data.lights.new(name, 'POINT')
            L.color, L.energy, L.shadow_soft_size = (1.0, 0.42, 0.13), 0.0, 0.07
            ob = geo.link(bpy.data.objects.new(name, L), parent=self.root)
            ob.visible_camera = ob.visible_volume_scatter = False   # the steam is lit by the storm, not by these
            self.lamps.append((ob, at, watts, reach))

    # ------------------------------------------------------------ the real pair

    def _real_gates(self):
        """Front values of what hardly moves in bike space are written once; what turns or treads is done per frame."""
        self.gates = Gates(self.toon + self.toon_other + self.real)
        line = geo.kd(self.rest[self.rim[::2]]) if self.toon_other else None
        for ob in self.toon_other:
            M = self._root_inv() @ np.array(ob.matrix_world)
            p = mesh_points(ob) @ M[:3, :3].T + M[:3, 3]
            first = np.zeros(len(ob.data.curves) + 1, np.int32) if ob.type == 'CURVES' else None
            if first is None:
                continue
            ob.data.curve_offset_data.foreach_get('value', first)
            roots = p[first[:-1]]
            ids = np.nonzero((self.seed_fam == 0) & (self.seed_piece >= 0))[0]
            went = self.tau[self.seed_piece[ids[nearest(warped(roots), self.seeds[ids])]]]
            # and along a crack it is singed off as the crack opens
            who, d = np.zeros(len(roots), np.int64), np.zeros(len(roots))
            for i, q in enumerate(roots.tolist()):
                _, who[i], d[i] = line.find(q)
            went = np.where(d < 0.0042 + 0.0022 * geo.noise(roots, 90.0, 87), np.minimum(went, self.tc[who * 2] + 0.012), went)
            set_gate(ob, np.repeat(-went, np.diff(first)))
        inv = self._root_inv()
        self.still, self.moving, self.boxes = [], [], {}
        lo, hi = {}, {}
        for ob in self.real:
            M = inv @ np.array(ob.matrix_world)
            name = ob.name.lower()
            fuv = ob.type == 'MESH' and ob.data.attributes.get('fuv')
            f = self._gate_values(ob, M)
            if fuv:                                             # a feather comes whole
                d = np.empty(len(ob.data.vertices) * 3, np.float32)
                fuv.data.foreach_get('vector', d)
                _, who = np.unique(d.reshape(-1, 3)[:, 2], return_inverse=True)
                f = (np.bincount(who, f) / np.bincount(who))[who]
            set_gate(ob, f)
            turning = any(k in name for k in ('rear_', 'front_', 'crank', 'cog', 'pedal', 'chain'))
            if turning:
                q = mesh_points(ob)
                lo_, hi_ = q.min(0), q.max(0)
                self.boxes[ob.name] = np.array([[(lo_, hi_)[i][0], (lo_, hi_)[j][1], (lo_, hi_)[k][2]] for i in (0, 1) for j in (0, 1) for k in (0, 1)])
            (self.moving if turning else self.still).append((ob, float(f.min()) if len(f) else 0.0, float(f.max()) if len(f) else 0.0))

    def _gate_values(self, ob, M):
        p = mesh_points(ob)
        hair = ob.type == 'CURVES' and len(p) % 4 == 0          # a hair goes by its root
        p = (p[::4] if hair else p) @ M[:3, :3].T + M[:3, 3]
        ragged = np.sin(p @ RAGS[0].T + RAGS[1]).sum(1)
        f = front_value(p) + 0.0105 * ragged
        return np.repeat(f, 4) if hair else f

    def _show_real(self, x):
        g = self.gates
        if x <= 0 or x >= 1:
            for ob, _, _ in self.still + self.moving:
                g.show(ob, 'none' if x <= 0 else 'all')
            return
        r = float(front_at(x)) + 0.055 + 0.05 * float(smoothstep(0.05, 0.3, x))      # under the shell it is there a little sooner
        if x < SWEEP[0] * 0.8:
            r = -1.0
        if x > SWEEP[1]:
            r = 9.0
        g.move(r)
        for ob, lo, hi in self.still:
            g.show(ob, 'all' if hi <= r else 'none' if lo > r else 'front')
        inv = self._root_inv()
        for ob, _, _ in self.moving:
            M = inv @ np.array(ob.matrix_world)
            box = self.boxes[ob.name] @ M[:3, :3].T + M[:3, 3]          # not ob.bound_box: that is of what the gate left
            near, far = front_value(box).min() - 0.06, front_value(box).max() + 0.06
            if len(ob.data.vertices) < 200:                     # a link of chain
                g.show(ob, 'all' if front_value(box.mean(0)) <= r else 'none')
            elif far <= r:
                g.show(ob, 'all')
            elif near - 0.30 > r:
                g.show(ob, 'none')
            else:
                set_gate(ob, self._gate_values(ob, M))
                g.show(ob, 'front')

    # ------------------------------------------------------------ a frame

    def set(self, x, t):
        x, t = float(min(max(x, 0.0), 1.0)), float(t)
        bpy.context.view_layer.update()
        up = 0 < x and t < GONE
        for ob in self.toon:
            self.gates.show(ob, 'all' if x <= 0 else 'none')
        for ob in self.toon_other:                              # fuzz and barbs: gone with the piece they grow on
            self.gates.show(ob, 'all' if x <= 0 else 'none' if x > SWEEP[1] + 0.05 else 'fuzz')
        self.gates.fuzz[1].outputs[0].default_value = -t
        self.gates.fuzz[0].update_tag()
        self._show_real(x)
        M = np.array(self.toon_root.matrix_world)
        for ob in self.toon:                                    # what the cartoon's materials read off their object
            for key in ob.keys():
                if isinstance(ob[key], (int, float)):
                    self.shell[key] = ob[key]
        for ob in [self.shell, self.xf_chips[0], self.xf_dust[0], self.spray[0]] + ([self.feathers[0]] if hasattr(self, 'feathers') else []):
            _hide(ob, not up)
        k = self.strike(t) if 0 < x < 1 else 0.0
        if hasattr(self, 'bolt'):
            _hide(self.bolt, k < 0.02)
            if k >= 0.02:
                bolt_mat().node_tree.nodes['STRIKE'].inputs['Strength'].default_value = 160.0 * k
                # it holds on to the head it struck; higher up the channel stays where it was made
                was, now = pair_matrix(ride.TURN0), M
                tip = V(*STRIKE) + V(0, 0, 0.03)
                a, b = was[:3, :3] @ tip + was[:3, 3], now[:3, :3] @ tip + now[:3, 3]
                h = np.exp(-np.maximum(self.bolt_rest[:, 2], 0) / 2.2)[:, None]
                geo.set_verts(self.bolt, self.bolt_rest + a + (b - a) * h)
        for ob, at, watts, reach in self.lamps:
            r = float(front_at(x))
            on = float(np.exp(-((r - reach) / 0.24) ** 2)) if 0.06 < x < 0.92 else 0.0
            ob.data.energy = watts * on
            _hide(ob, on < 0.02)
            ob.location = M[:3, :3] @ at + M[:3, 3]
        if hasattr(self, 'steam'):
            self._set_steam(t if up else -1.0)
        if not up:
            bpy.context.view_layer.update()
            return
        v, n, heat = self._shell_state(t, M)
        me = self.shell.data
        me.vertices.foreach_set('co', v.astype(np.float32).ravel())
        self.shell.data.attributes['custom_normal'].data.foreach_set('vector', n.astype(np.float32).ravel())
        me.attributes[HOT].data.foreach_set('value', heat.astype(np.float32))
        me.update()
        for ob, shape, fly, hot, life in (self.xf_chips, self.xf_dust):
            age, c, R = fly.at(t)
            live = (t > fly.tau) & (age < life)
            q = c[:, None] + np.einsum('mij,mkj->mki', R, shape) * live[:, None, None]
            ob.data.vertices.foreach_set('co', q.astype(np.float32).ravel())
            h = np.repeat(hot * np.exp(-age / 0.11) * live, 6)
            ob.data.attributes[HOT].data.foreach_set('value', h.astype(np.float32))
            ob.data.update()
        geo.set_verts(self.spray[0], self._spray_state(t))
        if hasattr(self, 'feathers'):
            geo.set_verts(self.feathers[0], self._feather_state(t, M))
        bpy.context.view_layer.update()


def toon_pair(parent=None, **kw):
    """The TOON builder's cartoon in the form build_transform wants: dict(root, objects, at)."""
    from . import toon_bird
    root = toon_bird.build_toon(parent, **kw)

    def at(t):
        mood = ride.mood(t)
        wet = ride.smooth(ride.TAB + 0.15, ride.TAB + 0.9, t)
        toon_bird.set_toon(root, t, ride.crank(t), ride.wheel(t), mood, wet=wet, **toon_bird.performance(t, mood))
    at(ride.TURN0)
    return dict(root=root, objects=toon_bird.toon_objects(root), at=at)


_made = {}


def build_transform(toon_root, toon_objects, real_objects, seed=9, toon_at=None, **kw):
    """Returns the root of everything that flies (an empty at the world's origin: leave it there)."""
    x = Transform(toon_root, toon_objects, real_objects, seed, toon_at, **kw)
    _made[x.root.name] = x
    return x.root


def set_transform(x, t, root=None):
    """x = ride.real(t). root: which one, if more than one was built (the last, otherwise)."""
    (_made[root.name] if root else list(_made.values())[-1]).set(x, t)


def transform_of(root):
    return _made[root.name]
