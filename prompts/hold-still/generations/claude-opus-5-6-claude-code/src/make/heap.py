"""Hold Still: branches and slabs of bark that have gathered at the foot of the tree before the great fire of 699. They catch, char, glow and fall to ash; the wound opens behind them.   heap.put(t)"""
import bpy, math, numpy as np
import film, ground, litter
from mathutils import Matrix, Vector
_o = {}; sm = lambda a, b, v: (lambda q: q * q * (3 - 2 * q))(min(max((v - a) / (b - a), 0.), 1.))
FROM, GONE = 11.0, 15.75


def _wood(m):
    """the wood of the model, which can turn to glowing char: values 'burn' and 'glow'"""
    m = m.copy(); m.name = "hs_heap_wood"; nt = m.node_tree; N = nt.nodes; o = next(n for n in N if n.type == "OUTPUT_MATERIAL" and n.is_active_output); old = o.inputs[0].links[0].from_socket; L = nt.links
    new = lambda k, **v: (lambda n: ([setattr(n, a, b) for a, b in v.items()], n)[1])(N.new("ShaderNode" + k))
    b, g = new("Value", name="burn"), new("Value", name="glow"); tc = new("TexCoord"); z = new("TexNoise"); z.inputs["Scale"].default_value = 3.; z.inputs["Detail"].default_value = 5.; L.new(tc.outputs["Object"], z.inputs["Vector"]); wz = new("TexNoise"); wz.inputs["Scale"].default_value = 14.; wz.inputs["Detail"].default_value = 4.; L.new(tc.outputs["Object"], wz.inputs["Vector"]); wo = new("VectorMath", operation="MULTIPLY_ADD"); L.new(wz.outputs[1], wo.inputs[0]); wo.inputs[1].default_value = (.05,) * 3; L.new(tc.outputs["Object"], wo.inputs[2]); mp = new("Mapping"); mp.inputs["Scale"].default_value = (.55, 1., 1.); L.new(wo.outputs[0], mp.inputs["Vector"])
    v, vc = new("TexNoise"), new("TexNoise"); tn = new("TexNoise"); tn.inputs["Scale"].default_value = 160.; tn.inputs["Detail"].default_value = 4.; L.new(mp.outputs[0], tn.inputs["Vector"]); v.inputs["Detail"].default_value = vc.inputs["Detail"].default_value = 4.
    for q, k_ in ((v, 26.), (vc, 55.)): q.inputs["Scale"].default_value = k_; L.new(mp.outputs[0], q.inputs["Vector"])
    def ma(op, x, y, c=False):
        n = new("Math", operation=op, use_clamp=c)
        for i, q in enumerate((x, y)):
            if isinstance(q, bpy.types.NodeSocket): L.new(q, n.inputs[i])
            else: n.inputs[i].default_value = q
        return n.outputs[0]
    f = ma("ADD", ma("MULTIPLY", b.outputs[0], 3.), ma("MULTIPLY", z.outputs[0], -2.), True); ch = new("BsdfPrincipled"); ch.inputs["Base Color"].default_value = (.012, .010, .009, 1); ch.inputs["Roughness"].default_value = .75
    ti = ma("ADD", ma("MULTIPLY", tn.outputs[0], 2.6), -.7, True); line = ma("ADD", ma("MULTIPLY", ma("MULTIPLY", ma("POWER", ma("ADD", ma("MULTIPLY", ma("ABSOLUTE", ma("ADD", v.outputs[0], -.5), 0.), -12.), 1., True), 1.6), ti), .7), ma("MULTIPLY", ma("MULTIPLY", ma("ADD", ma("MULTIPLY", vc.outputs[0], 4.2), -1.75, True), ti), .6)); spots = ma("ADD", ma("MULTIPLY", z.outputs[0], 5.), -2.1, True); e = new("Emission"); e.inputs[0].default_value = (1., .17, .018, 1); L.new(ma("MULTIPLY", ma("MULTIPLY", ma("ADD", line, .04), spots), g.outputs[0]), e.inputs[1]); a = new("AddShader"); L.new(ch.outputs[0], a.inputs[0]); L.new(e.outputs[0], a.inputs[1]); x = new("MixShader"); L.new(f, x.inputs[0]); L.new(old, x.inputs[1]); L.new(a.outputs[0], x.inputs[2]); L.new(x.outputs[0], o.inputs[0]); return m


def _build():
    n = "dead_tree_trunk_02_LOD1"
    with bpy.data.libraries.load(litter.PH + "dead_tree_trunk_02/dead_tree_trunk_02.blend", link=False) as (a, b): b.objects = [o for o in a.objects if o == n]
    s = b.objects[0]; m = s.data.copy(); V = np.empty(len(m.vertices) * 3, np.float32); m.vertices.foreach_get("co", V); V = V.reshape(-1, 3); V -= (V.max(0) + V.min(0)) / 2; k = int(np.argmax(np.ptp(V, 0))); V = V[:, [k, (k + 1) % 3, (k + 2) % 3]]; L = float(np.ptp(V[:, 0])); V /= L; m.vertices.foreach_set("co", np.ascontiguousarray(V, np.float32).ravel()); m.update(); print("heap: branch model, length", round(L, 2), "thickness", round(float(np.ptp(V[:, 2])), 3), flush=True)
    for i, w in enumerate(list(m.materials)): m.materials[i] = _wood(w)
    g = np.random.default_rng(12); y = film.year(12.); R = float(film.radius(.3, film.age(y))); out = []
    for i in range(17):                                                       # one end on the ground, the other leaning on the tree or on its neighbours, most of them in front of the later wound
        lean = i < 9; az = math.radians(film.HOLLOW_AZ + g.normal(0, 13 if lean else 20)); ln = g.uniform(1.5, 2.9) if lean else g.uniform(.8, 2.2); r0 = R + (g.uniform(.75, 1.35) if lean else g.uniform(.35, 1.5)); a = np.array([math.sin(az) * r0, math.cos(az) * r0]); za = float(ground.height(np.array([a[0]]), np.array([a[1]]))[0])
        if lean: az2 = az + math.radians(g.normal(0, 9)); hgt = min(ln * g.uniform(.35, .72), 1.7); r1 = float(film.radius(hgt, film.age(y))) + .10; B = np.array([math.sin(az2) * r1, math.cos(az2) * r1, za + hgt])
        else: q = g.uniform(0, 6.28); b_ = a + np.array([math.cos(q), math.sin(q) * .5]) * ln * .8; B = np.array([*b_, float(ground.height(np.array([b_[0]]), np.array([b_[1]]))[0]) + g.uniform(.05, .35)])
        if np.hypot(*B[:2]) < R + .05: B[:2] *= (R + .12) / np.hypot(*B[:2])
        A = np.array([*a, za + .04]); d = Vector(B - A); ln = d.length; o = bpy.data.objects.new(f"hs_heap{i}", m); bpy.context.scene.collection.objects.link(o); th = g.uniform(.9, 1.9); o.rotation_mode = "QUATERNION"; rot = d.to_track_quat("X", "Z"); out.append((o, Vector(A), Vector(B), rot, g.uniform(0, 6.28), th, g.uniform(-.25, .25)))
    return out


def put(t):
    if not FROM < t < GONE:
        for q in _o.get("l", []): q[0].hide_render = True
        return
    if "l" not in _o: _o["l"] = _build(); _o["m"] = _o["l"][0][0].data.materials
    b = sm(13.1, 14.1, t); g = (sm(13.5, 14.3, t) * (1 - .8 * sm(15.0, 15.7, t))) * 1.3
    for m in _o["m"]: m.node_tree.nodes["burn"].outputs[0].default_value = b * 1.02; m.node_tree.nodes["glow"].outputs[0].default_value = g
    from mathutils import Quaternion
    for o, A, B, rot, roll, th, late in _o["l"]:                                    # the fire eats them: they get thinner, break down and end as a low rib of ash
        k = sm(13.9 + late, 15.45 + late, t); e = B.copy(); e.z = B.z + (A.z + .02 - B.z) * k ** 1.5 * .9; d = e - A; f = 1 - .80 * k; o.rotation_quaternion = d.to_track_quat("X", "Z") @ Quaternion((1, 0, 0), roll); o.scale = (d.length, d.length * th * f, d.length * th * f); o.location = (A + e) / 2 - Vector((0, 0, .10 * k)); o.hide_render = k > .995
