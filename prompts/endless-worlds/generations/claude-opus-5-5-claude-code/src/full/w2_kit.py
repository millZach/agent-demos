"""World 2 helpers: numpy part builder (G), shared instancers (Kit) and the watch metals (make_mats)."""
from base import *
from mathutils.geometry import tessellate_polygon
from mathutils import Vector, Matrix
PI = math.pi

def rz(a): c, s = math.cos(a), math.sin(a); return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1.0]])
def rx(a): c, s = math.cos(a), math.sin(a); return np.array([[1.0, 0, 0], [0, c, -s], [0, s, c]])
def ry(a): c, s = math.cos(a), math.sin(a); return np.array([[c, 0, s], [0, 1.0, 0], [-s, 0, c]])
def facing(d, up=(0, 0, 1)):
    """Rotation taking +z to d, with +y as close to 'up' as it can be."""
    z = np.asarray(d, float); z = z / np.linalg.norm(z); x = np.cross(up, z)
    x = np.array([1.0, 0, 0]) if np.linalg.norm(x) < 1e-6 else x / np.linalg.norm(x)
    return np.c_[x, np.cross(z, x), z]
def circ(r, n, ph=0.0): a = np.arange(n) * TAU / n + ph; return np.c_[r * np.cos(a), r * np.sin(a)]
def offset(P, d):
    """Closed outline P (n,2), counter-clockwise, moved inwards by d."""
    a, b = P - np.roll(P, 1, 0), np.roll(P, -1, 0) - P
    na, nb = np.c_[-a[:, 1], a[:, 0]], np.c_[-b[:, 1], b[:, 0]]
    na /= np.linalg.norm(na, axis=1)[:, None] + 1e-12; nb /= np.linalg.norm(nb, axis=1)[:, None] + 1e-12
    m = na + nb; m /= np.maximum((m * na).sum(1), .35)[:, None]; return P + m * d / 1.0 if np.ndim(d) else P + m * d
def arm(path, hw):
    """Outline of a band along path (n,2) with half widths hw."""
    path = np.asarray(path, float); t = np.gradient(path, axis=0); t /= np.linalg.norm(t, axis=1)[:, None]; n = np.c_[-t[:, 1], t[:, 0]]; hw = np.broadcast_to(hw, len(path))[:, None]
    return np.r_[path - n * hw, (path + n * hw)[::-1]]

class G:
    """A part under construction: vertices, and face blocks with a material name, smooth flag, per-face random and colour."""
    def __init__(s): s.V, s.P, s.n = [], [], 0
    def add(s, V, F, mat, smooth=False, wr=0.0, col=None):
        V = np.asarray(V, float).reshape(-1, 3); F = F if isinstance(F, list) else [F]
        for f in F:
            f = np.atleast_2d(np.asarray(f, int)); s.P.append((f + s.n, mat, smooth, np.broadcast_to(np.asarray(wr, float), len(f)), col))
        s.V.append(V); s.n += len(V); return s
    def verts(s): return np.concatenate(s.V)
    def put(s, g, loc=(0, 0, 0), rot=None, scale=1.0, mats=None, col=None):
        V = g.verts() * scale; V = V if rot is None else V @ np.asarray(rot).T; o = s.n; s.V.append(V + np.asarray(loc, float)); s.n += len(V)
        s.P += [(f + o, (mats or {}).get(m, m), sm, wr, c if col is None else col) for f, m, sm, wr, c in g.P]; return s
    def obj(s, W, name, proto=False, smooth_all=None):
        names = []; [names.append(p[1]) for p in s.P if p[1] not in names]
        V = s.verts().astype('f4'); ln = np.concatenate([np.full(len(p[0]), p[0].shape[1]) for p in s.P]); fl = np.concatenate([p[0].ravel() for p in s.P]).astype('i4')
        mi = np.concatenate([np.full(len(p[0]), names.index(p[1])) for p in s.P]).astype('i4'); sh = np.concatenate([np.full(len(p[0]), not p[2]) for p in s.P])
        wr = np.concatenate([p[3] for p in s.P]).astype('f4'); col = np.concatenate([np.broadcast_to((.5, .5, .5, 1) if p[4] is None else p[4], (len(p[0]), 4)) for p in s.P]).astype('f4')
        me = bpy.data.meshes.new(f'W2_{name}'); me.vertices.add(len(V)); me.vertices.foreach_set('co', V.ravel()); me.loops.add(len(fl)); me.loops.foreach_set('vertex_index', fl)
        me.polygons.add(len(ln)); me.polygons.foreach_set('loop_start', np.r_[0, np.cumsum(ln)[:-1]].astype('i4')); me.polygons.foreach_set('material_index', mi)
        me.attributes.new('wr', 'FLOAT', 'FACE').data.foreach_set('value', wr); me.attributes.new('col', 'FLOAT_COLOR', 'FACE').data.foreach_set('color', np.ascontiguousarray(col).ravel())
        me.update(calc_edges=True); me.shade_smooth(); a = me.attributes.get('sharp_face') or me.attributes.new('sharp_face', 'BOOLEAN', 'FACE'); a.data.foreach_set('value', sh)
        for k in names: me.materials.append(W.M[k])
        me.update(); ob = bpy.data.objects.new(me.name, me)
        if proto: W.lib.objects.link(ob); return ob
        return W.link(ob)
    # ---- shapes
    def box(s, c, d, mat, rot=None, col=None, wr=0.0, bev=0.0, top=None, base=True):
        """Box centred on c in x and y with its base at c[2] (base=True) or centred on it. bev adds a chamfer; top scales the upper face."""
        dx, dy, dz = np.asarray(d, float) / 2; z0, z1 = (0, 2 * dz) if base else (-dz, dz); t = (1, 1) if top is None else (top, top) if np.isscalar(top) else top
        q = np.array([[-1, -1], [1, -1], [1, 1], [-1, 1]], float)
        if bev:
            b = bev; L = [(q * [dx - b, dy - b], z0), (q * [dx, dy], z0 + b), (q * [dx, dy], z1 - b), (q * [dx - b, dy - b], z1)]
            V = np.concatenate([np.c_[p, np.full(4, z)] for p, z in L]); F = [[12, 13, 14, 15], [3, 2, 1, 0]] + [[4 * l + i, 4 * l + (i + 1) % 4, 4 * l + 4 + (i + 1) % 4, 4 * l + 4 + i] for l in range(3) for i in range(4)]
        else:
            V = np.r_[np.c_[q * [dx, dy], np.full(4, z0)], np.c_[q * [dx * t[0], dy * t[1]], np.full(4, z1)]]; F = [[4, 5, 6, 7], [3, 2, 1, 0]] + [[i, (i + 1) % 4, 4 + (i + 1) % 4, 4 + i] for i in range(4)]
        if rot is not None: V = V @ np.asarray(rot if np.ndim(rot) else rz(rot)).T
        return s.add(V + np.asarray(c, float), np.array(F), mat, False, wr, col)
    def lathe(s, runs, mat, seg=32, loc=(0, 0, 0), rot=None, col=None, arc=None, smooth=True, scale=1.0):
        """runs: list of profiles [(r, z), ...] going up the outside then in over the top; each run is smooth, with a crease between runs.
        A run may be (material, profile)."""
        a = np.arange(seg) * TAU / seg if arc is None else np.linspace(*arc, seg); cl = arc is None
        for run in runs:
            m, p = run if isinstance(run[0], str) else (mat, run); p = np.asarray(p, float) * scale; k = len(p)
            V = np.stack([p[:, :1] * np.cos(a), p[:, :1] * np.sin(a), np.repeat(p[:, 1:], seg, 1)], -1).reshape(-1, 3); V = V if rot is None else V @ np.asarray(rot).T
            j = np.arange(seg if cl else seg - 1); j2 = (j + 1) % seg; F3, F4 = [], []
            for i in range(k - 1):
                lo, hi = i * seg, (i + 1) * seg
                if p[i, 0] < 1e-7: F3.append(np.c_[lo + j, hi + j2, hi + j])
                elif p[i + 1, 0] < 1e-7: F3.append(np.c_[lo + j, lo + j2, hi + j])
                else: F4.append(np.c_[lo + j, lo + j2, hi + j2, hi + j])
            s.add(V + np.asarray(loc, float), [np.concatenate(f) for f in (F3, F4) if f], m, smooth, 0.0, col)
        return s
    def cyl(s, c, r, h, mat, seg=16, bev=0.0, rot=None, r2=None, col=None, smooth=True):
        r2 = r if r2 is None else r2
        runs = [[(r, 0), (r2, h - bev)], [(r2, h - bev), (r2 - bev, h)], [(r2 - bev, h), (0, h)]] if bev else [[(r, 0), (r2, h)], [(r2, h), (0, h)]]
        return s.lathe(runs, mat, seg, c, rot, col, smooth=smooth)
    def plate(s, P, z0, z1, mat, bev=0.0, edge=None, side=None, holes=(), loc=(0, 0, 0), rot=None, col=None, bottom=False):
        """Extruded outline (counter-clockwise) with a chamfered, separately finished edge, and optional holes."""
        P = np.asarray(P, float); edge = edge or mat; side = side or edge; loc = np.asarray(loc, float); tops = []
        T = lambda V: (V if rot is None else V @ np.asarray(rot).T) + loc
        for j, Q in enumerate([P] + [np.asarray(h, float) for h in holes]):
            n = len(Q); I = offset(Q, bev if j == 0 else -bev) if bev else Q; L = [(Q, z0), (Q, z1 - bev)] + ([(I, z1)] if bev else []); i = np.arange(n); i2 = (i + 1) % n
            for l in range(len(L) - 1):
                V = np.r_[np.c_[L[l][0], np.full(n, L[l][1])], np.c_[L[l + 1][0], np.full(n, L[l + 1][1])]]; f = np.c_[i, i2, n + i2, n + i]
                s.add(T(V), f if j == 0 else f[:, ::-1], edge if l else side, False, 0.0, col)
            tops.append(I)
        A = np.concatenate(tops)
        if not holes: F = np.arange(len(P))[None]
        else:
            F = np.array(tessellate_polygon([[Vector((x, y, 0)) for x, y in t] for t in tops])); u, v = A[F[:, 1]] - A[F[:, 0]], A[F[:, 2]] - A[F[:, 0]]; fl = u[:, 0] * v[:, 1] - u[:, 1] * v[:, 0] < 0; F[fl] = F[fl][:, ::-1]
        s.add(T(np.c_[A, np.full(len(A), z1)]), F, mat, False, 0.0, col)
        if bottom: s.add(T(np.c_[A, np.full(len(A), z0)]), F[:, ::-1], mat, False, 0.0, col)
        return s
    def tube(s, path, r, mat, seg=6, closed=False, col=None, caps=False):
        P = np.asarray(path, float); n = len(P); r = np.broadcast_to(r, n)
        t = (np.roll(P, -1, 0) - np.roll(P, 1, 0)) if closed else np.gradient(P, axis=0); t /= np.linalg.norm(t, axis=1)[:, None] + 1e-12
        up = np.array([0, 0, 1.0]) if np.abs(t[:, 2]).max() < .95 else np.array([.31, .95, .05]); x = np.cross(up, t); x /= np.linalg.norm(x, axis=1)[:, None] + 1e-9; y = np.cross(t, x); a = np.arange(seg) * TAU / seg
        V = (P[:, None] + r[:, None, None] * (np.cos(a)[None, :, None] * x[:, None] + np.sin(a)[None, :, None] * y[:, None])).reshape(-1, 3)
        i, j = np.meshgrid(np.arange(n if closed else n - 1), np.arange(seg), indexing='ij'); i, j = i.ravel(), j.ravel(); i2, j2 = (i + 1) % n, (j + 1) % seg
        s.add(V, np.c_[i * seg + j, i * seg + j2, i2 * seg + j2, i2 * seg + j], mat, True, 0.0, col)
        if caps: s.add(V[:seg], np.arange(seg)[None, ::-1], mat, False, 0.0, col); s.add(V[-seg:], np.arange(seg)[None], mat, False, 0.0, col)
        return s
    def ball(s, c, r, mat, seg=12, squash=1.0, col=None, lo=-PI / 2):
        a = np.linspace(lo, PI / 2, max(4, seg // 2 + 1)); p = np.c_[r * np.cos(a), r * squash * np.sin(a)]; p[-1, 0] = 0
        if lo <= -PI / 2 + 1e-6: p[0, 0] = 0
        return s.lathe([p], mat, seg, c, None, col)
    def quad(s, V, mat, wr=0.0, col=None): return s.add(V, np.arange(4)[None], mat, False, wr, col)
    def text(s, body, size, mat, loc=(0, 0, 0), rot=None, arc=None, depth=0.0, spacing=1.0):
        """Lettering laid on a surface (z = 0 plane). arc=(radius, centre angle) bends it round the origin, reading from outside."""
        cu = bpy.data.curves.new('t', 'FONT'); cu.body = body; cu.size = size; cu.align_x = 'CENTER'; cu.align_y = 'CENTER'; cu.resolution_u = 2; cu.space_character = spacing
        ob = bpy.data.objects.new('t', cu); bpy.context.scene.collection.objects.link(ob); bpy.context.view_layer.update(); me = bpy.data.meshes.new_from_object(ob.evaluated_get(bpy.context.evaluated_depsgraph_get()))
        V = np.empty(len(me.vertices) * 3, 'f4'); me.vertices.foreach_get('co', V); V = V.reshape(-1, 3).astype(float); F = {}
        for p in me.polygons: F.setdefault(len(p.vertices), []).append(list(p.vertices))
        bpy.data.objects.remove(ob); bpy.data.curves.remove(cu); bpy.data.meshes.remove(me)
        if not F: return s
        if arc: R0, a0 = arc; a = a0 - V[:, 0] / R0; r = R0 + V[:, 1]; V = np.c_[r * np.cos(a), r * np.sin(a), V[:, 2] + depth]
        else: V[:, 2] += depth
        V = V if rot is None else V @ np.asarray(rot).T
        return s.add(V + np.asarray(loc, float), [np.array(f) for f in F.values()], mat)

class Kit:
    """A library of prototypes shared by many instancer objects (one node group, so each extra instancer is nearly free)."""
    def __init__(s, W, name, protos):
        s.W, s.name, s.names = W, name, {k: j for j, k in enumerate(protos)}; col = bpy.data.collections.new(f'W2_{name}_protos')
        for j, p in enumerate(protos.values()):
            q = p.copy(); q.name = f'W2_{name}_{j:03d}'; q.parent = None; col.objects.link(q)
        g = s.g = bpy.data.node_groups.new(f'W2_{name}', 'GeometryNodeTree'); g.interface.new_socket('Geometry', in_out='INPUT', socket_type='NodeSocketGeometry'); g.interface.new_socket('Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry')
        n = NT(g); gi, go = n('NodeGroupInput'), n('NodeGroupOutput'); on = lambda nd: next(o for o in nd.outputs if o.enabled)
        at = lambda a, t: on(n('GeometryNodeInputNamedAttribute', {'Name': a}, data_type=t)); ci = n('GeometryNodeCollectionInfo', {'Collection': col, 'Separate Children': True, 'Reset Children': True})
        io = n('GeometryNodeInstanceOnPoints', {'Points': gi.outputs[0], 'Instance': ci.outputs[0], 'Pick Instance': True, 'Rotation': n('FunctionNodeEulerToRotation', {0: at('i_rot', 'FLOAT_VECTOR')}).outputs[0], 'Instance Index': at('i_pick', 'INT'), 'Scale': at('i_scale', 'FLOAT_VECTOR')})
        g.links.new(io.outputs[0], go.inputs[0])
    def put(s, name, pos, scale=1.0, rot=None, pick=None, tint=None, parent='root'):
        pos = np.atleast_2d(np.asarray(pos, 'f4')); n = len(pos); sc = np.asarray(scale, 'f4'); sc = np.full((n, 3), sc) if sc.ndim == 0 else np.repeat(sc[:, None], 3, 1) if sc.ndim == 1 else np.broadcast_to(sc, (n, 3))
        ro = np.zeros((n, 3), 'f4') if rot is None else np.asarray(rot, 'f4'); ro = np.c_[np.zeros((n, 2), 'f4'), ro] if ro.ndim == 1 else ro
        pk = np.zeros(n, 'i4') if pick is None else np.array([s.names[p] if isinstance(p, str) else p for p in pick], 'i4'); ti = np.ones(n, 'f4') if tint is None else np.broadcast_to(np.asarray(tint, 'f4'), n); size = sc.mean(1) * (1.0 if parent == 'root' else parent.scale[0])
        me = bpy.data.meshes.new(f'W2_{name}_pts'); me.vertices.add(n); me.vertices.foreach_set('co', pos.ravel())
        for an, kind, v in (('i_scale', 'FLOAT_VECTOR', sc), ('i_rot', 'FLOAT_VECTOR', ro), ('i_pick', 'INT', pk), ('tint', 'FLOAT', ti), ('size', 'FLOAT', size)): me.attributes.new(an, kind, 'POINT').data.foreach_set('vector' if kind == 'FLOAT_VECTOR' else 'value', np.ascontiguousarray(v).ravel())
        ob = bpy.data.objects.new(me.name, me); ob.modifiers.new('inst', 'NODES').node_group = s.g; s.W.link(ob)
        if parent != 'root': ob.parent = parent
        return ob

class Bag:
    """Collects instances (name, position, size, turn) and places them in one go."""
    def __init__(s): s.r = []
    def __call__(s, name, pos, scale=1.0, rot=0.0, tint=1.0): s.r.append((name, tuple(pos), (scale,) * 3 if np.isscalar(scale) else tuple(scale), (0, 0, rot) if np.isscalar(rot) else tuple(rot), tint))
    def place(s, kit, name, parent='root'):
        if not s.r: return None
        a, p, c, r, t = zip(*s.r); return kit.put(name, np.array(p), np.array(c), np.array(r), a, np.array(t), parent)

# ------------------------------------------------------------------ materials
METAL = {'brass': ((.70, .555, .315), (.125, .09, .052), .27), 'rose': ((.66, .45, .335), (.17, .095, .07), .26), 'steel': ((.55, .55, .54), (.13, .12, .11), .24), 'bronze': ((.36, .235, .125), (.09, .075, .05), .36),
         'gun': ((.115, .12, .125), (.05, .048, .045), .34), 'blue': ((.016, .028, .080), (.02, .025, .045), .15), 'gold': ((.86, .64, .30), (.30, .18, .08), .16), 'nickel': ((.60, .57, .50), (.18, .16, .12), .28)}

def make_mats(W):
    M = W.M = {}
    def math_(n, op, a, b=0.0, c=0.0, clamp=False): return n('ShaderNodeMath', {0: a, 1: b, 2: c}, operation=op, use_clamp=clamp).outputs[0]
    def vm(n, op, a, b=(0, 0, 0), scale=None):
        nd = n('ShaderNodeVectorMath', {0: a, 1: b}, operation=op)
        if scale is not None: (n.t.links.new(scale, nd.inputs['Scale']) if isinstance(scale, bpy.types.NodeSocket) else setattr(nd.inputs['Scale'], 'default_value', scale))
        return nd.outputs['Value'] if op in ('LENGTH', 'DOT_PRODUCT', 'DISTANCE') else nd.outputs['Vector']
    def mixc(n, f, a, b, blend='MIX'): return n('ShaderNodeMix', {0: f, 6: a, 7: b}, data_type='RGBA', blend_type=blend).outputs[2]
    def mapr(n, v, a, b, c=0.0, d=1.0): return n('ShaderNodeMapRange', {0: v, 1: a, 2: b, 3: c, 4: d}, interpolation_type='SMOOTHSTEP').outputs[0]
    def noise(n, v, sc, det=4.0, rough=.55): return n('ShaderNodeTexNoise', {'Vector': v, 'Scale': sc, 'Detail': det, 'Roughness': rough}).outputs[0]
    def obj(n): return n('ShaderNodeTexCoord').outputs['Object']
    def rnd(n): return n('ShaderNodeObjectInfo').outputs['Random']
    def sep(n, v): return n('ShaderNodeSeparateXYZ', {0: v}).outputs
    def comb(n, x, y, z=0.0): return n('ShaderNodeCombineXYZ', {0: x, 1: y, 2: z}).outputs[0]
    def world_vec(n, v): return vm(n, 'NORMALIZE', n('ShaderNodeVectorTransform', {0: v}, vector_type='VECTOR', convert_from='OBJECT', convert_to='WORLD').outputs[0])
    def frac(n, x): return math_(n, 'FRACT', x)
    def spots(n, x, y, R_=.74):
        """Perlage: rows of overlapping brushed spots. Returns the vector from the centre of the spot on top at (x, y)."""
        fx, fy = frac(n, x), frac(n, y); cur = comb(n, math_(n, 'SUBTRACT', fx, .5), math_(n, 'SUBTRACT', fy, .5))
        for di, dj in ((0, 1), (1, 0), (1, 1)):
            v = comb(n, math_(n, 'SUBTRACT', fx, .5 + di), math_(n, 'SUBTRACT', fy, .5 + dj)); on = math_(n, 'LESS_THAN', vm(n, 'LENGTH', v), R_)
            cur = n('ShaderNodeMix', {0: on, 4: cur, 5: v}, data_type='VECTOR').outputs[1]
        return cur
    def metal(kind, finish, rough=None, tone=1.0, aniso=.75, patina=.5, dust=.18, scale=1.0):
        col, dark, r0 = METAL[kind]; r0 = r0 if rough is None else rough
        def build(n):
            P = obj(n); rd = rnd(n); x, y, z = (sep(n, P)[i] for i in range(3)); kw = {}; nrm = None
            P2 = vm(n, 'ADD', P, vm(n, 'SCALE', (7.1, 3.3, 5.7), scale=rd)); big = noise(n, P2, 2.6 * scale, 7, .62); fine = noise(n, P2, 26 * scale, 3)
            val = math_(n, 'ADD', .84 * tone, math_(n, 'MULTIPLY', rd, .28 * tone)); c = vm(n, 'SCALE', col, scale=val)
            pat = math_(n, 'MULTIPLY', mapr(n, big, .50, .76), patina); c = mixc(n, pat, c, dark + (1,)); ro = math_(n, 'ADD', math_(n, 'ADD', r0 - .05, math_(n, 'MULTIPLY', fine, .10)), math_(n, 'MULTIPLY', pat, .30)); g = None
            if finish == 'c':          # circular graining
                rr = vm(n, 'LENGTH', comb(n, x, y)); kw['Tangent'] = world_vec(n, comb(n, math_(n, 'MULTIPLY', y, -1), x)); g = noise(n, comb(n, math_(n, 'MULTIPLY', rr, 95 * scale), 0, rd), 1.0, 4, .75)
            elif finish == 's':        # straight graining
                kw['Tangent'] = world_vec(n, (1.0, 0, 0)); g = noise(n, comb(n, math_(n, 'MULTIPLY', x, 1.5), math_(n, 'MULTIPLY', y, 90 * scale), math_(n, 'MULTIPLY', z, 90 * scale)), 1.0, 3, .7)
            elif finish == 'g':        # Geneva stripes, across x
                s_ = math_(n, 'ADD', math_(n, 'MULTIPLY', x, 13 * scale), math_(n, 'MULTIPLY', y, 5.0 * scale)); f = frac(n, s_); an = math_(n, 'MULTIPLY', math_(n, 'SUBTRACT', f, .5), 2.4)
                kw['Tangent'] = world_vec(n, comb(n, math_(n, 'COSINE', an), math_(n, 'SINE', an))); g = 0.5; c = vm(n, 'SCALE', c, scale=mapr(n, f, 0, .96, .55, 1.10))
            elif finish == 'r':        # perlage
                v = spots(n, math_(n, 'MULTIPLY', x, 15 * scale), math_(n, 'MULTIPLY', y, 15 * scale)); vx, vy, _ = (sep(n, v)[i] for i in range(3)); kw['Tangent'] = world_vec(n, comb(n, math_(n, 'MULTIPLY', vy, -1), vx)); g = math_(n, 'FRACT', math_(n, 'MULTIPLY', vm(n, 'LENGTH', v), 7.0))
                c = vm(n, 'SCALE', c, scale=mapr(n, vm(n, 'LENGTH', v), .45, .74, 1.0, .74))
            if finish == 'g': kw['Anisotropic'] = .85
            elif g is not None and finish != 'p':
                ro = math_(n, 'ADD', ro, math_(n, 'MULTIPLY', math_(n, 'SUBTRACT', g, .5), .22)); kw['Anisotropic'] = aniso; nrm = n('ShaderNodeBump', {'Strength': .10, 'Distance': .004 / scale, 'Height': g}).outputs[0]
                c = vm(n, 'SCALE', c, scale=mapr(n, g, .2, .8, .86, 1.10)) if finish in 'cs' else c
            else: nrm = n('ShaderNodeBump', {'Strength': .04, 'Distance': .02 / scale, 'Height': fine}).outputs[0]
            # every part is sized by its distance from the centre, so distance from the centre over distance to the eye says how many pixels it gets: the tiniest metal turns dull instead of glittering
            tiny = mapr(n, math_(n, 'DIVIDE', vm(n, 'LENGTH', n('ShaderNodeNewGeometry').outputs['Position']), n('ShaderNodeCameraData').outputs['View Distance']), .02, .17, .26, 0.0); ro = math_(n, 'ADD', ro, tiny)
            if dust:                   # dust settles on what faces up
                up = mapr(n, sep(n, n('ShaderNodeNewGeometry').outputs['Normal'])[2], .55, 1.0); d = math_(n, 'MULTIPLY', math_(n, 'MULTIPLY', up, mapr(n, big, .34, .62)), dust)
            else: d = 0.0
            p = n('ShaderNodeBsdfPrincipled', {'Base Color': c, 'Metallic': 1.0, 'Roughness': ro, **({'Normal': nrm} if nrm is not None else {}), **kw})
            if not dust: return p
            return n('ShaderNodeMixShader', {0: d, 1: p, 2: n('ShaderNodeBsdfDiffuse', {'Color': (.33, .28, .215, 1)})})
        return build
    for k in METAL:
        M[k + '_c'] = W.mat(k + '_c', metal(k, 'c')); M[k + '_s'] = W.mat(k + '_s', metal(k, 's', aniso=.6)); M[k + '_p'] = W.mat(k + '_p', metal(k, 'p', rough=.14, patina=.25, dust=.06, tone=1.06))
    for k in ('brass', 'nickel', 'rose', 'steel', 'gun'): M[k + '_g'] = W.mat(k + '_g', metal(k, 'g', rough=.22, patina=.2, dust=.06)); M[k + '_r'] = W.mat(k + '_r', metal(k, 'r', rough=.25, patina=.3, dust=.1))
    M['deck'] = W.mat('deck', metal('gun', 'r', rough=.30, patina=.3, dust=.15, scale=7.0))
    M['iron'] = W.mat('iron', metal('gun', 'p', rough=.46, patina=.9, dust=.3))
    # ---- the main plate: log-polar perlage, so the spots shrink with everything else
    def floor(n):
        P = obj(n); x, y, _ = (sep(n, P)[i] for i in range(3)); r = vm(n, 'LENGTH', comb(n, x, y)); L = math_(n, 'LOGARITHM', r, math.e); th = math_(n, 'ARCTAN2', y, x); K = 150 / TAU
        v = spots(n, math_(n, 'MULTIPLY', L, K), math_(n, 'MULTIPLY', th, K)); vx, vy = sep(n, v)[0], sep(n, v)[1]; ln_ = vm(n, 'LENGTH', v)
        er = vm(n, 'NORMALIZE', comb(n, x, y)); et = comb(n, math_(n, 'MULTIPLY', sep(n, er)[1], -1), sep(n, er)[0]); T = vm(n, 'ADD', vm(n, 'SCALE', er, scale=math_(n, 'MULTIPLY', vy, -1)), vm(n, 'SCALE', et, scale=vx))
        S3 = vm(n, 'SCALE', comb(n, math_(n, 'MULTIPLY', L, 1.0), math_(n, 'COSINE', th), math_(n, 'SINE', th)), scale=1.0); big = noise(n, S3, 3.2, 8, .62); mid = noise(n, S3, 22, 6, .6); g = math_(n, 'FRACT', math_(n, 'MULTIPLY', ln_, 6.0))
        zone = math_(n, 'FLOORED_MODULO', math_(n, 'FLOOR', math_(n, 'DIVIDE', L, math.log(1.45))), 2.0); c = mixc(n, zone, (.33, .31, .28, 1), (.235, .225, .21, 1)); c = vm(n, 'SCALE', c, scale=mapr(n, ln_, .42, .74, 1.05, .70))
        stain = mapr(n, big, .50, .70); c = mixc(n, math_(n, 'MULTIPLY', stain, .75), c, (.075, .058, .04, 1)); oil = mapr(n, mid, .60, .68); c = mixc(n, math_(n, 'MULTIPLY', oil, .7), c, (.03, .024, .018, 1))
        ro = math_(n, 'ADD', math_(n, 'ADD', .27, math_(n, 'MULTIPLY', stain, .26)), math_(n, 'MULTIPLY', oil, -.12)); d = math_(n, 'MULTIPLY', mapr(n, mid, .30, .60), .22)
        p = n('ShaderNodeBsdfPrincipled', {'Base Color': c, 'Metallic': 1.0, 'Roughness': ro, 'Anisotropic': .8, 'Tangent': world_vec(n, T), 'Normal': n('ShaderNodeBump', {'Strength': .08, 'Distance': .003, 'Height': g}).outputs[0]})
        return n('ShaderNodeMixShader', {0: d, 1: p, 2: n('ShaderNodeBsdfDiffuse', {'Color': (.27, .225, .17, 1)})})
    M['floor'] = W.mat('floor', floor)
    # ---- the town. tint (per house) = place in the roof palette; a town shares two roofs and a run of wall colours
    W.v_sc = []
    inst = lambda n, a: n('ShaderNodeAttribute', attribute_type='INSTANCER', attribute_name=a).outputs['Fac']
    def wall(n):
        rd = rnd(n); P = vm(n, 'ADD', obj(n), vm(n, 'SCALE', (9, 4, 6), scale=rd)); big = noise(n, P, 5, 7, .65); z = sep(n, obj(n))[2]
        ramp = n('ShaderNodeValToRGB', {0: frac(n, math_(n, 'ADD', math_(n, 'MULTIPLY', inst(n, 'tint'), 7.31), math_(n, 'MULTIPLY', rd, .24)))}); e = ramp.color_ramp; e.interpolation = 'CONSTANT'
        pal = [(0, (.62, .55, .44)), (.15, (.46, .43, .38)), (.28, (.70, .63, .50)), (.42, (.24, .285, .265)), (.51, (.36, .17, .12)), (.60, (.56, .51, .43)), (.72, (.46, .35, .20)), (.80, (.17, .19, .225)), (.88, (.50, .39, .25))]
        e.elements[0].position, e.elements[0].color = pal[0][0], pal[0][1] + (1,); e.elements[1].position, e.elements[1].color = pal[1][0], pal[1][1] + (1,)
        for p_, c_ in pal[2:]: e.elements.new(p_).color = c_ + (1,)
        streak = noise(n, n('ShaderNodeMapping', {'Vector': P, 'Scale': (38, 38, 2.4)}), 1.0, 4, .6); grime = math_(n, 'MAXIMUM', mapr(n, big, .46, .74), math_(n, 'MULTIPLY', mapr(n, streak, .50, .72), .8))
        c = mixc(n, math_(n, 'MULTIPLY', grime, .62), ramp.outputs[0], (.085, .062, .043, 1)); met = math_(n, 'MULTIPLY', math_(n, 'GREATER_THAN', rd, .72), math_(n, 'MULTIPLY', math_(n, 'LESS_THAN', rd, .80), .8))
        return n('ShaderNodeBsdfPrincipled', {'Base Color': c, 'Metallic': met, 'Roughness': math_(n, 'ADD', .38, math_(n, 'MULTIPLY', grime, .35)), 'Normal': n('ShaderNodeBump', {'Strength': .12, 'Distance': .004, 'Height': noise(n, P, 60, 3)}).outputs[0]})
    M['wall'] = W.mat('wall', wall)
    def roof(n):
        rd = rnd(n); P = vm(n, 'ADD', obj(n), vm(n, 'SCALE', (5, 8, 3), scale=rd)); big = noise(n, P, 6, 8, .7); streak = noise(n, n('ShaderNodeMapping', {'Vector': P, 'Scale': (30, 30, 3)}), 1.0, 4, .6)
        ver = mapr(n, math_(n, 'ADD', math_(n, 'MULTIPLY', big, .7), math_(n, 'MULTIPLY', streak, .5)), .44, .70); kind = inst(n, 'tint')
        ramp = n('ShaderNodeValToRGB', {0: kind}); e = ramp.color_ramp; e.interpolation = 'CONSTANT'; e.elements[0].color = (.105, .115, .13, 1); e.elements[1].position, e.elements[1].color = .30, (.21, .30, .255, 1)
        for p_, c_ in ((.62, (.22, .13, .085, 1)), (.80, (.27, .115, .075, 1)), (.92, (.30, .27, .22, 1))): e.elements.new(p_).color = c_          # slate, verdigris, brown copper, tile, lead
        c = mixc(n, math_(n, 'MULTIPLY', ver, .75), vm(n, 'SCALE', ramp.outputs[0], scale=mapr(n, rd, 0, 1, .80, 1.20)), mixc(n, math_(n, 'MULTIPLY', math_(n, 'GREATER_THAN', kind, .30), math_(n, 'LESS_THAN', kind, .80)), (.06, .05, .042, 1), (.15, .105, .07, 1)))
        return n('ShaderNodeBsdfPrincipled', {'Base Color': c, 'Metallic': math_(n, 'MULTIPLY', math_(n, 'GREATER_THAN', kind, .62), math_(n, 'MULTIPLY', math_(n, 'LESS_THAN', kind, .80), .6)), 'Roughness': mapr(n, ver, 0, 1, .48, .75), 'Normal': n('ShaderNodeBump', {'Strength': .2, 'Distance': .004, 'Height': streak}).outputs[0]})
    M['roof'] = W.mat('roof', roof)
    def trim(n):               # painted joinery: dark green, black-brown or cream, one per building
        rd = rnd(n); k = frac(n, math_(n, 'MULTIPLY', rd, 5.7)); c = mixc(n, math_(n, 'GREATER_THAN', k, .62), mixc(n, math_(n, 'GREATER_THAN', k, .30), (.055, .042, .032, 1), (.05, .075, .065, 1)), (.36, .32, .255, 1))
        return n('ShaderNodeBsdfPrincipled', {'Base Color': c, 'Roughness': .55})
    M['trim'] = W.mat('trim', trim)
    M['cap'] = W.mat('cap', lambda n: n('ShaderNodeBsdfPrincipled', {'Base Color': mixc(n, rnd(n), (.20, .155, .105, 1), (.145, .135, .12, 1)), 'Metallic': .75, 'Roughness': .52}))      # dull cornices and ridges: they do not glitter when a house is a few pixels wide
    def brick(n):
        P = obj(n); x, y, z = (sep(n, P)[i] for i in range(3)); v = comb(n, math_(n, 'MULTIPLY', math_(n, 'ARCTAN2', y, x), 3.2), math_(n, 'MULTIPLY', z, 34)); rd = rnd(n); big = mapr(n, noise(n, vm(n, 'ADD', P, vm(n, 'SCALE', (3, 4, 5), scale=rd)), 4, 7, .65), .42, .70)
        t = n('ShaderNodeTexBrick', {'Vector': v, 'Color1': (.235, .105, .070, 1), 'Color2': (.150, .075, .055, 1), 'Mortar': (.30, .26, .21, 1), 'Scale': 1.0, 'Mortar Size': .05, 'Brick Width': .8, 'Row Height': .5}); soot = mapr(n, z, .45, 1.0, 0, .75)
        return n('ShaderNodeBsdfPrincipled', {'Base Color': mixc(n, math_(n, 'MAXIMUM', soot, math_(n, 'MULTIPLY', big, .6)), t.outputs[0], (.045, .036, .030, 1)), 'Roughness': .8})
    M['brick'] = W.mat('brick', brick)
    W.v_glow = []
    def win(n):
        """About one window in five is lit, unevenly: some houses dark, a few busy. When a house is only a few pixels wide its windows melt into one faint even glow, so they cannot flicker."""
        w = n('ShaderNodeAttribute', attribute_name='wr').outputs['Fac']; rd = rnd(n); f = frac(n, math_(n, 'ADD', math_(n, 'MULTIPLY', w, 17.31), math_(n, 'MULTIPLY', rd, 91.7))); f2 = frac(n, math_(n, 'MULTIPLY', f, 13.7))
        size = inst(n, 'size'); own = math_(n, 'LESS_THAN', size, 1e-6); sc = n('ShaderNodeValue'); sc.outputs[0].default_value = 1.0; W.v_sc.append(sc); o = frac(n, math_(n, 'MULTIPLY', rd, 37.7))
        p = mapr(n, own, 0, 1, math_(n, 'ADD', .03, math_(n, 'MULTIPLY', math_(n, 'MULTIPLY', o, o), .50)), .34); on = math_(n, 'GREATER_THAN', f, math_(n, 'SUBTRACT', 1.0, p))
        near = math_(n, 'DIVIDE', math_(n, 'MULTIPLY', size, sc.outputs[0]), n('ShaderNodeCameraData').outputs['View Distance']); lod = math_(n, 'MAXIMUM', own, mapr(n, near, .018, .060)); lit = math_(n, 'MULTIPLY', on, mapr(n, f2, 0, 1, .38, 1.15))
        st = math_(n, 'ADD', math_(n, 'MULTIPLY', lod, lit), math_(n, 'MULTIPLY', math_(n, 'SUBTRACT', 1.0, lod), math_(n, 'MULTIPLY', p, .60)))
        glow = n('ShaderNodeValue'); glow.outputs[0].default_value = 1.0; W.v_glow.append(glow); c = mixc(n, f2, (1.0, .42, .12, 1), (1.0, .58, .24, 1))
        return n('ShaderNodeBsdfPrincipled', {'Base Color': (.02, .022, .025, 1), 'Roughness': mapr(n, lod, 0, 1, .45, .08), 'Emission Color': c, 'Emission Strength': math_(n, 'MULTIPLY', st, glow.outputs[0])})
    M['win'] = W.mat('win', win); M['pane'] = W.mat('pane', lambda n: n('ShaderNodeEmission', {0: (1.0, .50, .19, 1), 1: .62}))      # a window that is always lit
    def lamp(n):
        glow = n('ShaderNodeValue'); glow.outputs[0].default_value = 1.0; W.v_glow.append(glow)
        return n('ShaderNodeEmission', {0: (1.0, .58, .25, 1), 1: math_(n, 'MULTIPLY', glow.outputs[0], .70)})
    M['lamp'] = W.mat('lamp', lamp)
    def paint(rough, metal_=0.0, coat=0.0, vary=.5):
        def b(n):
            c = n('ShaderNodeAttribute', attribute_name='col').outputs['Color']; rd = rnd(n); P = obj(n); dirt = mapr(n, noise(n, vm(n, 'ADD', P, vm(n, 'SCALE', (3, 5, 7), scale=rd)), 9, 6, .65), .48, .75)
            c = n('ShaderNodeHueSaturation', {'Hue': mapr(n, rd, 0, 1, .5 - .10 * vary, .5 + .10 * vary), 'Saturation': .9, 'Value': mapr(n, frac(n, math_(n, 'MULTIPLY', rd, 7.3)), 0, 1, 1 - .4 * vary, 1 + .3 * vary), 'Color': c}).outputs[0]
            return n('ShaderNodeBsdfPrincipled', {'Base Color': mixc(n, math_(n, 'MULTIPLY', dirt, .45), c, (.07, .05, .035, 1)), 'Roughness': rough, 'Metallic': metal_, 'Coat Weight': coat})
        return b
    M['paint'] = W.mat('paint', paint(.7)); M['gloss'] = W.mat('gloss', paint(.32, coat=.4, vary=.2))
    def cloth(n):
        c = n('ShaderNodeAttribute', attribute_name='col').outputs['Color']; rd = rnd(n); c = n('ShaderNodeHueSaturation', {'Hue': mapr(n, rd, 0, 1, .40, .60), 'Saturation': .8, 'Value': 1.0, 'Color': c}).outputs[0]
        return n('ShaderNodeMixShader', {0: .35, 1: n('ShaderNodeBsdfDiffuse', {0: c}), 2: n('ShaderNodeBsdfTranslucent', {0: c})})
    M['cloth'] = W.mat('cloth', cloth)
    M['ruby'] = W.mat('ruby', lambda n: n('ShaderNodeBsdfPrincipled', {'Base Color': (.36, .006, .028, 1), 'Roughness': .03, 'IOR': 1.76, 'Transmission Weight': .80, 'Coat Weight': .5, 'Coat Roughness': .02}))
    def oil(n):
        P = obj(n); return n('ShaderNodeBsdfPrincipled', {'Base Color': (.012, .007, .003, 1), 'Roughness': .03, 'IOR': 1.48, 'Coat Weight': 1.0, 'Coat Roughness': .01, 'Specular IOR Level': .8})
    M['oil'] = W.mat('oil', oil)
    M['bead'] = W.mat('bead', lambda n: n('ShaderNodeMixShader', {0: n('ShaderNodeFresnel', {'IOR': 1.47}).outputs[0], 1: n('ShaderNodeBsdfTransparent', {0: (.88, .60, .27, 1)}), 2: n('ShaderNodeBsdfGlossy', {'Color': (1, 1, 1, 1), 'Roughness': .03})}))      # a thin run of oil: the steel shows through it, amber
    M['glass'] = W.mat('glass', lambda n: n('ShaderNodeMixShader', {0: n('ShaderNodeMath', {0: n('ShaderNodeFresnel', {'IOR': 1.45}).outputs[0], 1: .9}, operation='MULTIPLY').outputs[0], 1: n('ShaderNodeBsdfTransparent', {0: (.93, .95, .93, 1)}), 2: n('ShaderNodeBsdfGlossy', {'Roughness': .02})}))
    def enamel(n):
        P = obj(n); big = noise(n, P, 7, 8, .65); cr = n('ShaderNodeTexVoronoi', {'Vector': vm(n, 'ADD', P, vm(n, 'SCALE', n('ShaderNodeTexNoise', {'Vector': P, 'Scale': 6}).outputs[1], scale=.12)), 'Scale': 9}, feature='DISTANCE_TO_EDGE').outputs[0]
        c = mixc(n, math_(n, 'MULTIPLY', mapr(n, big, .48, .72), .45), (.72, .68, .58, 1), (.40, .31, .20, 1)); c = mixc(n, math_(n, 'MULTIPLY', mapr(n, cr, .0, .012, 1, 0), .55), c, (.16, .11, .07, 1))
        return n('ShaderNodeBsdfPrincipled', {'Base Color': c, 'Roughness': .22, 'Coat Weight': .6, 'Coat Roughness': .08})
    M['enamel'] = W.mat('enamel', enamel)
    M['ink'] = W.mat('ink', lambda n: n('ShaderNodeBsdfPrincipled', {'Base Color': (.018, .016, .015, 1), 'Roughness': .45}))
    # ---- air: smoke and light shafts on cards. col = (u, v, random)
    W.v_time = []
    def smoke(dens, tint, rise):
        def b(n):
            a = n('ShaderNodeAttribute', attribute_name='uvw').outputs['Vector']; u, v = sep(n, a)[0], sep(n, a)[1]; rd = rnd(n); t = n('ShaderNodeValue'); W.v_time.append(t); ph = math_(n, 'ADD', math_(n, 'MULTIPLY', t.outputs[0], rise), math_(n, 'MULTIPLY', rd, 60))
            q = comb(n, math_(n, 'MULTIPLY', u, 1.1), math_(n, 'SUBTRACT', math_(n, 'MULTIPLY', v, 2.2), ph), math_(n, 'ADD', math_(n, 'MULTIPLY', t.outputs[0], rise * .35), math_(n, 'MULTIPLY', rd, 31))); ns = noise(n, q, 2.3, 7, .58); e = math_(n, 'ABSOLUTE', u)
            edge = mapr(n, math_(n, 'ADD', e, math_(n, 'MULTIPLY', math_(n, 'SUBTRACT', ns, .5), 1.3)), .25, .95, 1, 0); life = math_(n, 'MULTIPLY', mapr(n, v, 0, .06), mapr(n, v, .25, 1.0, 1, 0)); al = math_(n, 'MULTIPLY', math_(n, 'MULTIPLY', math_(n, 'MULTIPLY', edge, life), mapr(n, ns, .30, .70)), dens, clamp=True)
            al = math_(n, 'MULTIPLY', al, mapr(n, e, .75, 1.0, 1, 0)); nr = n('ShaderNodeBump', {'Strength': .9, 'Distance': .25, 'Height': ns}).outputs[0]
            sh = n('ShaderNodeMixShader', {0: .45, 1: n('ShaderNodeBsdfDiffuse', {0: tint, 'Normal': nr}), 2: n('ShaderNodeBsdfTranslucent', {0: tint, 'Normal': nr})})
            return n('ShaderNodeMixShader', {0: al, 1: n('ShaderNodeBsdfTransparent'), 2: sh})
        return b
    M['smoke'] = W.mat('smoke', smoke(1.15, (.60, .56, .51, 1), .16)); M['steam'] = W.mat('steam', smoke(1.05, (.90, .88, .84, 1), .30))
    def shaft(n):
        a = n('ShaderNodeAttribute', attribute_name='uvw').outputs['Vector']; u, v, w = (sep(n, a)[i] for i in range(3)); t = n('ShaderNodeValue'); W.v_time.append(t)
        ns = noise(n, comb(n, math_(n, 'MULTIPLY', u, 3), math_(n, 'MULTIPLY', t.outputs[0], .05), math_(n, 'MULTIPLY', w, 9)), 1.6, 4, .6); k = math_(n, 'MULTIPLY', mapr(n, math_(n, 'ABSOLUTE', u), .35, 1.0, 1, 0), math_(n, 'MULTIPLY', mapr(n, v, 0, .35), mapr(n, v, .55, 1.0, 1, 0)))
        s_ = math_(n, 'MULTIPLY', math_(n, 'MULTIPLY', k, mapr(n, ns, .30, .70, .35, 1.0)), .11)
        return n('ShaderNodeAddShader', {0: n('ShaderNodeBsdfTransparent'), 1: n('ShaderNodeEmission', {0: (1.0, .80, .55, 1), 1: s_})})
    M['shaft'] = W.mat('shaft', shaft)
    W.v_beam = n_beam = []
    def beam(n):               # the one shaft that falls on the platform; fades out as we come near
        a = n('ShaderNodeAttribute', attribute_name='uvw').outputs['Vector']; u, v = sep(n, a)[0], sep(n, a)[1]; k = n('ShaderNodeValue'); n_beam.append(k)
        e = math_(n, 'MULTIPLY', mapr(n, math_(n, 'ABSOLUTE', u), .10, 1.0, 1, 0), math_(n, 'MULTIPLY', mapr(n, v, 0, .45), mapr(n, v, .93, 1.0, 1, 0))); t = n('ShaderNodeValue'); W.v_time.append(t)
        e = math_(n, 'MULTIPLY', e, mapr(n, noise(n, comb(n, math_(n, 'MULTIPLY', u, 2.2), math_(n, 'MULTIPLY', t.outputs[0], .05), 3.0), 1.5, 3), .30, .70, .6, 1.0))
        return n('ShaderNodeAddShader', {0: n('ShaderNodeBsdfTransparent'), 1: n('ShaderNodeEmission', {0: (1.0, .82, .58, 1), 1: math_(n, 'MULTIPLY', e, math_(n, 'MULTIPLY', k.outputs[0], .17))})})
    M['beam'] = W.mat('beam', beam)
    def dial(n):
        P = obj(n); r = vm(n, 'LENGTH', P); return n('ShaderNodeEmission', {0: mixc(n, mapr(n, noise(n, P, 1.2, 5), .35, .7), (.95, .80, .60, 1), (.90, .86, .78, 1)), 1: mapr(n, r, 0, 1.0, .40, .20)})
    M['dial'] = W.mat('dial', dial)
    return M

def card(W, name, mat, quads, proto=False):
    """Cards with a 'uvw' attribute: quads is a list of (4x3 corners, 4x3 uvw)."""
    V = np.concatenate([np.asarray(q[0], float) for q in quads]); A = np.concatenate([np.asarray(q[1], 'f4') for q in quads]); F = np.arange(len(V)).reshape(-1, 4)
    ob = W.mesh(name, V, F, [W.M[mat]], proto=proto, attrs={'uvw': ('FLOAT_VECTOR', 'POINT', A)}); ob.visible_shadow = False; ob.visible_diffuse = False; ob.visible_glossy = False; return ob
