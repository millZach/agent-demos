"""A picture is cheap when no material changes from one to the next. As soon as one number inside a material changes, Blender works out the whole material anew and hands it over again; and the clock of the far light,
the place of the eye and the mist of the moment were numbers and a picture inside every far material, so every one of them was made anew for every picture, while the graphics card waited.
Here the clock travels as the number of the objects (their pass index, which nobody else uses), the eye's place is read from the camera, and the mist tables of the next few pictures are loaded together as one tall picture, in which the shader picks its own.
What is seen stays the same: proof with take/steadytest.py.
    S = Steady(table)      once, when everything is loaded and airlight.attach() has been called.  table(t) -> the mist of film time t, as src/airlight.py wants it (None: no mist)
    S.coming = [t, ...]    film times of the pictures to come (evenly spaced), so that their mist can be loaded together
    S.set(t)               for every picture"""
import bpy, numpy as np, time
import slowlight as SL
TICK = 1200; MANY = 8          # parts of a second in the objects' number: whole for 30 and 60 pictures a second. How many mist tables are loaded together (46 MB each)
def clock(k): return k.m("DIVIDE", k.new("ShaderNodeObjectInfo").outputs["Object Index"], float(TICK))
def eye(k): n = k.new("ShaderNodeVectorTransform", vector_type="POINT", convert_from="CAMERA", convert_to="WORLD"); n.inputs[0].default_value = (0, 0, 0); return n.outputs[0]
def swap(nt, old, new):
    """Everything that hung on the socket old hangs on new from now on."""
    to = [l.to_socket for l in old.links]; [nt.links.new(new, q) for q in to]; return len(to)
def inside(nt, seen=None):
    """A node tree and every group in it."""
    seen = {} if seen is None else seen
    if nt and nt.name not in seen: seen[nt.name] = nt; [inside(n.node_tree, seen) for n in nt.nodes if n.type == "GROUP"]
    return seen
def keep():
    """A shape that is changed from Python gets another place in memory inside Blender every time. The renderer then takes it for a new thing, its whole order is lost, and it builds and sends everything again: 983 of 1084 shapes for every picture, two thirds of the time of a picture.
    It knows a shape by its object instead, and keeps it, when the object has a modifier, shape keys or a material of its own. So everything that has none of these gets its materials from the object from now on instead of from the shape: the same ones."""
    n = 0; sc = bpy.context.scene
    for o in bpy.context.view_layer.objects:          # only what stands in the scene itself: plants and stones that are strewn as copies never change their shape
        d = o.data
        if d is None or o.type not in ("MESH", "CURVES", "POINTCLOUD") or d.users > 1 or not len(o.material_slots) or any(q.link == "OBJECT" for q in o.material_slots) or o.is_modified(sc, "RENDER"): continue
        for q in o.material_slots: m = q.material; q.link = "OBJECT"; q.material = m
        n += 1
    return n
class Steady:
    def __init__(s, table=None):
        s.table, s.coming, s.have, s.slot, s.last, s.count = table, [], [], None, None, 0; g = bpy.data.node_groups.get("SlowLight"); a = bpy.data.node_groups.get("Air") if table else None; s.air, s.sky = a, []; s.mats = set()
        if g:
            k = SL.Nodes(g); k.x = 6000; t, e = clock(k), eye(k); n = sum(swap(g, i.outputs[w], v) for i in g.nodes if i.type == "GROUP_INPUT" for w, v in (("Time", t), ("Eye", e))); assert n >= 2, "SlowLight has no clock"
            if a:
                a.interface.new_socket("Slot", in_out="INPUT", socket_type="NodeSocketFloat"); q = SL.Nodes(a); q.x = 6000; slot = next(i for i in a.nodes if i.type == "GROUP_INPUT").outputs["Slot"]; s.many = q.new("ShaderNodeValue"); s.many.outputs[0].default_value = 1; s.pics = [i for i in a.nodes if i.type == "TEX_IMAGE" and i.get("air")]
                for i in s.pics: c = i.inputs[0].links[0].from_node; q.put(c.inputs[1], q.m("DIVIDE", q.m("ADD", c.inputs[1].links[0].from_socket, slot), s.many.outputs[0]))
                s.first, s.gap = k.new("ShaderNodeValue"), k.new("ShaderNodeValue"); s.gap.outputs[0].default_value = 1; own = k.m("ROUND", k.m("DIVIDE", k.m("SUBTRACT", t, s.first.outputs[0]), s.gap.outputs[0]))
                for i in g.nodes:
                    if i.type == "GROUP" and i.node_tree == a: k.put(i.inputs["Slot"], own)
                s.sky = [i for w in bpy.data.worlds if w.node_tree for i in w.node_tree.nodes if i.type == "GROUP" and i.node_tree == a]
        for m in bpy.data.materials:
            if not m.node_tree: continue
            N = m.node_tree.nodes; wet = "Water Time" in N
            if wet: k = SL.Nodes(m.node_tree); k.x = 6000; swap(m.node_tree, N["Water Time"].outputs[0], clock(k)); swap(m.node_tree, N["Water Eye"].outputs[0], eye(k)); N["Water Time"].name = "Water Time, not used"; N["Water Eye"].name = "Water Eye, not used"      # so that nobody sets them any more
            if wet or (g and "SlowLight" in inside(m.node_tree)): s.mats.add(m.name)
    def scan(s):
        """Everything that wears one of these materials, or brings copies along that do."""
        s.count = len(bpy.data.objects); trees = {}
        def carries(nt):
            if nt.name not in trees: trees[nt.name] = False; trees[nt.name] = any((i.type == "GROUP" and i.node_tree and carries(i.node_tree)) or any(getattr(q, "type", "") == "MATERIAL" and q.default_value and q.default_value.name in s.mats for q in i.inputs) for i in nt.nodes)
            return trees[nt.name]
        s.objs = [o for o in bpy.data.objects if getattr(o, "data", None) and (any(m and m.name in s.mats for m in getattr(o.data, "materials", ())) or any(m and m.material and m.material.name in s.mats for m in o.material_slots) or any(m.type == "NODES" and m.node_group and carries(m.node_group) for m in o.modifiers))]; return s.objs
    def mist(s, t):
        """Loads the mist of this picture and the next ones, if it is not there yet."""
        import airlight as A
        near = lambda q: next((i for i, v in enumerate(s.have) if abs(v - q) < 1e-5), None); i = near(t)
        if i is None:
            j = next((j for j, v in enumerate(s.coming) if abs(v - t) < 1e-5), None); L = [t] if j is None else list(s.coming[j:j + MANY]); gap = L[1] - L[0] if len(L) > 1 else 1.0
            for q in range(2, len(L)):
                if abs(L[q] - L[q - 1] - gap) > 1e-5: L = L[:q]; break
            T = np.concatenate([np.asarray(s.table(q), "f2") for q in L]).astype("f4"); im = bpy.data.images.new("air tables", A.NA, len(T), alpha=True, float_buffer=True, is_data=True); im.alpha_mode = "CHANNEL_PACKED"; im.pixels.foreach_set(T.ravel()); im.update(); old = {q.image for q in s.pics if q.image}
            for q in s.pics: q.image = im
            for q in old: bpy.data.images.remove(q)
            s.many.outputs[0].default_value = len(L); s.first.outputs[0].default_value = L[0]; s.gap.outputs[0].default_value = gap; s.have, s.slot, i = L, None, 0
        if i != s.slot:
            for q in s.sky: q.inputs["Slot"].default_value = i          # the sky has no number of its own
            s.slot = i
    def set(s, t):
        if len(bpy.data.objects) != s.count: s.scan(); s.last = None
        n = int(round(t * TICK))
        if n != s.last:
            for o in s.objs: o.pass_index = n
            s.last = n
        if s.air: s.mist(t)
