"""Blender helpers for the folk_ parts and a simple test stage"""
import bpy, numpy as np, math, os, mathutils
TEX = "/root/work/holdstill/tex"


def mesh(name, v, F, mats=None, mi=None, uv=None, attr=None, smooth=True, col=None):
    """v (n,3), F array or list of faces, uv = (loop uvs) or None, attr {name: per-vertex values (n) or (n,3)}"""
    me = bpy.data.meshes.new(name); v = np.asarray(v, np.float32); me.vertices.add(len(v)); me.vertices.foreach_set("co", v.ravel()); n = np.array([len(f) for f in F], np.int32); l = np.concatenate([np.asarray(f, np.int32) for f in F]) if len(F) else np.zeros(0, np.int32); me.loops.add(len(l)); me.loops.foreach_set("vertex_index", l); me.polygons.add(len(n)); me.polygons.foreach_set("loop_start", np.concatenate([[0], np.cumsum(n)[:-1]]).astype(np.int32))
    if mats:
        for m in mats: me.materials.append(m)
        if mi is not None: me.polygons.foreach_set("material_index", np.asarray(mi, np.int32))
    if uv is not None: u = me.uv_layers.new(name="uv"); u.data.foreach_set("uv", np.asarray(uv, np.float32).ravel())
    me.update(calc_edges=True); me.validate(); me.polygons.foreach_set("use_smooth", np.full(len(me.polygons), smooth))
    for k, a in (attr or {}).items():
        a = np.asarray(a, np.float32)
        if a.ndim == 1: q = me.attributes.new(k, "FLOAT", "POINT"); q.data.foreach_set("value", a)
        else: q = me.attributes.new(k, "FLOAT_COLOR", "POINT"); q.data.foreach_set("color", np.c_[a, np.ones(len(a), np.float32)].ravel())
    o = bpy.data.objects.new(name, me); (col or bpy.context.scene.collection).objects.link(o); return o


def curves(name, P, rad, mat, col=None, attr=None):
    """P (n strands, k points, 3), rad (n, k) or (k)"""
    n, k = P.shape[:2]; h = bpy.data.hair_curves.new(name); h.add_curves([k] * n); h.position_data.foreach_set("vector", P.astype(np.float32).ravel()); r = h.attributes.get("radius") or h.attributes.new("radius", "FLOAT", "POINT"); r.data.foreach_set("value", np.broadcast_to(rad, (n, k)).astype(np.float32).ravel())
    for q, a in (attr or {}).items(): x = h.attributes.new(q, "FLOAT", "CURVE"); x.data.foreach_set("value", np.asarray(a, np.float32))
    h.materials.append(mat); o = bpy.data.objects.new(name, h); (col or bpy.context.scene.collection).objects.link(o); return o


class M:
    """small material writer"""
    def __init__(s, name):
        old = bpy.data.materials.get(name)
        if old: bpy.data.materials.remove(old)
        s.m = bpy.data.materials.new(name); s.m.use_nodes = True; s.t = s.m.node_tree; s.b = s.t.nodes["Principled BSDF"]
    def n(s, ty, props=None, **inp):
        x = s.t.nodes.new(ty)
        for k, v in (props or {}).items(): setattr(x, k, v)
        for k, v in inp.items(): s.put(x.inputs[int(k[1:]) if k[0] == "i" and k[1:].isdigit() else k.replace("_", " ")], v)
        return x
    def put(s, sock, v):
        if hasattr(v, "links") or hasattr(v, "is_linked"): s.t.links.new(v, sock)
        elif isinstance(v, (tuple, list)) and len(v) == 3 and sock.type == "RGBA": sock.default_value = (*v, 1)
        else: sock.default_value = v
    def set(s, **kw):
        for k, v in kw.items(): s.put(s.b.inputs[k.replace("_", " ")], v)
        return s
    def attr(s, name, out="Color"): return s.n("ShaderNodeAttribute", dict(attribute_name=name)).outputs[out]
    def noise(s, scale, detail=4, rough=.5, dist=0, co=None, out="Fac"):
        x = s.n("ShaderNodeTexNoise", Scale=scale, Detail=detail, Roughness=rough, Distortion=dist); s.put(x.inputs["Vector"], co if co is not None else s.obj()); return x.outputs[0 if out == "Fac" else 1]
    def obj(s): return s.n("ShaderNodeTexCoord").outputs["Object"]
    def uv(s): return s.n("ShaderNodeTexCoord").outputs["UV"]
    def map(s, v, a, b, c=0., d=1.): return s.n("ShaderNodeMapRange", i0=v, i1=a, i2=b, i3=c, i4=d).outputs[0]
    def mix(s, f, a, b, mode="MIX"):
        x = s.n("ShaderNodeMix", dict(data_type="RGBA", blend_type=mode)); s.put(x.inputs[0], f); s.put(x.inputs[6], a if hasattr(a, "links") or hasattr(a, "is_linked") else tuple(a)[:3]); s.put(x.inputs[7], b if hasattr(b, "links") or hasattr(b, "is_linked") else tuple(b)[:3]); return x.outputs[2]
    def math(s, op, a, b=0.): return s.n("ShaderNodeMath", dict(operation=op), i0=a, i1=b).outputs[0]
    def scale(s, v, k): return s.n("ShaderNodeVectorMath", dict(operation="MULTIPLY"), i0=v, i1=k).outputs[0]
    def bump(s, h, dist, strength=1., nrm=None):
        x = s.n("ShaderNodeBump", Strength=strength, Distance=dist, Height=h)
        if nrm: s.put(x.inputs["Normal"], nrm)
        return x.outputs[0]
    def img(s, path, vec=None, raw=False):
        i = bpy.data.images.load(path, check_existing=True); i.colorspace_settings.name = "Non-Color" if raw else "sRGB"; x = s.n("ShaderNodeTexImage", dict(image=i))
        if vec is not None: s.put(x.inputs["Vector"], vec)
        return x


def srgb(h): c = np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)]) / 255; return tuple(float(x) for x in np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4))


def new(): bpy.ops.wm.read_factory_settings(use_empty=True); return bpy.context.scene


def stage(res=(1280, 720), samples=48, hdr="trunk_monks_forest_2k.hdr", rot=0., strength=1., exposure=0., sun=None, floor=True, trunk=False):
    S = bpy.context.scene; S.render.engine = "CYCLES"; S.cycles.samples = samples; S.cycles.use_denoising = True; S.cycles.denoiser = "OPENIMAGEDENOISE"; S.cycles.denoising_use_gpu = True; S.cycles.max_bounces = 6; S.render.resolution_x, S.render.resolution_y = res
    p = bpy.context.preferences.addons["cycles"].preferences; p.compute_device_type = "OPTIX"; p.get_devices()
    for d in p.devices: d.use = d.type == "OPTIX"
    S.cycles.device = "GPU"; S.view_settings.view_transform = "AgX"; S.view_settings.exposure = exposure; w = bpy.data.worlds.new("test"); S.world = w; w.use_nodes = True; t = w.node_tree; bg = t.nodes["Background"]; bg.inputs[1].default_value = strength; e = t.nodes.new("ShaderNodeTexEnvironment"); e.image = bpy.data.images.load(TEX + "/" + hdr); m = t.nodes.new("ShaderNodeMapping"); m.inputs["Rotation"].default_value = (0, 0, math.radians(rot)); c = t.nodes.new("ShaderNodeTexCoord"); t.links.new(c.outputs["Generated"], m.inputs[0]); t.links.new(m.outputs[0], e.inputs[0]); t.links.new(e.outputs[0], bg.inputs[0])
    if sun: l = bpy.data.objects.new("test_sun", bpy.data.lights.new("test_sun", "SUN")); l.data.energy = sun[0]; l.data.angle = math.radians(sun[3] if len(sun) > 3 else 1.); l.data.color = (1, .82, .6); a, z = math.radians(sun[1]), math.radians(sun[2]); d = mathutils.Vector((math.sin(a) * math.cos(z), math.cos(a) * math.cos(z), math.sin(z))); l.rotation_euler = d.to_track_quat("Z", "Y").to_euler(); S.collection.objects.link(l)
    if floor:
        g = M("test_floor"); nz = g.noise(3, 8); g.set(Base_Color=g.mix(nz, (.10, .06, .04), (.22, .15, .10)), Roughness=.95); g.set(Normal=g.bump(g.noise(40, 6), .01)); mesh("test_floor", [(-40, -40, 0), (40, -40, 0), (40, 40, 0), (-40, 40, 0)], [[0, 1, 2, 3]], [g.m])
    return S


def camera(at, to, lens, S=None):
    S = S or bpy.context.scene; c = bpy.data.objects.new("test_cam", bpy.data.cameras.new("test_cam")); c.data.lens = lens; c.location = at; c.rotation_euler = (mathutils.Vector(to) - mathutils.Vector(at)).to_track_quat("-Z", "Y").to_euler(); S.collection.objects.link(c); S.camera = c; return c


def shoot(path, S=None):
    S = S or bpy.context.scene; S.render.image_settings.file_format = "JPEG" if path.endswith("jpg") else "PNG"; S.render.image_settings.quality = 93; S.render.filepath = os.path.abspath(path); os.makedirs(os.path.dirname(S.render.filepath), exist_ok=True); bpy.ops.render.render(write_still=True)


def pictures(folder="/root/work/holdstill/tex/"):
    """every picture used gets one copy in tex/ (folk_<skin folder>_<name>) and an absolute path, so that a file can be moved"""
    import shutil
    for i in list(bpy.data.images):
        q = i.filepath.replace("\\", "/")
        if i.source != "FILE" or i.packed_file or not q: continue
        if not i.users: bpy.data.images.remove(i); continue
        src = "/root/work/holdstill/folk/" + q[q.index("mh/"):] if "mh/" in q else os.path.abspath(bpy.path.abspath(q, library=i.library)); dst = src
        if "/mh/" in src: dst = folder + "folk_" + "_".join(src.split("/")[-2:])
        if dst != src and not os.path.exists(dst): shutil.copyfile(src, dst + ".part"); os.replace(dst + ".part", dst)
        if not os.path.exists(dst): print("MISSING picture", q, dst); continue
        i.filepath = dst


def save(out):
    """write a .blend whose pictures have absolute paths"""
    pictures(); bpy.context.preferences.filepaths.save_version = 0; bpy.ops.wm.save_as_mainfile(filepath=out, compress=True, relative_remap=False); bad = [i.filepath for i in bpy.data.images if i.source == "FILE" and not i.packed_file and (i.filepath.startswith("//") or not os.path.exists(i.filepath))]; print("saved", out, os.path.getsize(out) // 1000, "kB", "BAD PICTURE PATHS %s" % bad if bad else "")
