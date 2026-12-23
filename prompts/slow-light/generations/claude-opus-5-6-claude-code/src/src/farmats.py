"""What the far land is made of: rock faces, open ground, mountains. Inside Blender. All of it is lit by the SlowLight group, near ones blend into ordinary light."""
import bpy, math
import world, slowlight as SL, ground
TEX = ground.TEX
def _box(k, path, space, v):
    im = bpy.data.images.get(path.rsplit("/", 1)[1]) or bpy.data.images.load(str(SL.ROOT / path)); im.colorspace_settings.name = space; n = k.new("ShaderNodeTexImage", image=im, projection="BOX", projection_blend=.35, extension="REPEAT"); k.put(n.inputs[0], v); return n.outputs[0]
def _lum(k, c): n = k.new("ShaderNodeRGBToBW"); k.put(n.inputs[0], c); return n.outputs[0]
def _photo(k, P, kind, size, seed, own):
    """One photo laid on from three sides, warped a little and blended with a second, turned copy so that no tile repeats. Colour relative to its average, height in metres."""
    f, sz, amp, mean, avg = TEX[kind]; S = sz * size; w = k.new("ShaderNodeTexNoise"); k.put(w.inputs["Vector"], P); k.put(w.inputs["Scale"], .35 / S); k.put(w.inputs["Detail"], 2.0); v = k.v("ADD", k.v("SCALE", P, scale=1 / S), k.v("SCALE", w.outputs["Color"], scale=.35)); r = k.new("ShaderNodeVectorRotate", rotation_type="AXIS_ANGLE"); k.put(r.inputs["Vector"], k.v("ADD", v, (seed * 3.7, seed * 1.9, seed * 5.3))); k.put(r.inputs["Axis"], (.3, .2, 1)); k.put(r.inputs["Angle"], 1.9 + seed)
    a, b = v, k.v("SCALE", r.outputs[0], scale=.83); t = k.step(k.noise(k.v("ADD", P, (seed * 31., 0, 0)), .9 / S, 3), .44, .56); c = k.mix(t, _box(k, f"tex/ph/{f}_Diffuse.jpg", "sRGB", a), _box(k, f"tex/ph/{f}_Diffuse.jpg", "sRGB", b)); h = k.mix(t, _box(k, f"tex/ph/{f}_Displacement.png", "Non-Color", a), _box(k, f"tex/ph/{f}_Displacement.png", "Non-Color", b)); c = k.v("DIVIDE", c, avg); return k.mix(own, _lum(k, c), c), k.m("MULTIPLY", k.m("SUBTRACT", k.sep(h)[0], mean), amp * size)
def _finish(k, out, col, bump, night, rough=.9, frost=True, blend=True):
    """Ordinary light close by, slow light far away."""
    far = SL.use(k, col, bump, night=night, shade=1.0 if frost else 0.0)[0]
    if not blend: k.put(out.inputs[0], far); return
    b = k.new("ShaderNodeBsdfPrincipled"); k.put(b.inputs["Base Color"], col); k.put(b.inputs["Roughness"], rough); b.inputs["Specular IOR Level"].default_value = .3; k.put(b.inputs["Normal"], bump); mx = k.new("ShaderNodeMixShader"); k.put(mx.inputs[0], k.step(k.v("DISTANCE", k.new("ShaderNodeNewGeometry").outputs["Position"], tuple(world.EYE)), 84, 116)); k.put(mx.inputs[1], b.outputs[0]); k.put(mx.inputs[2], far); k.put(out.inputs[0], mx.outputs[0])
def _bump(k, h, strength=1.0): bp = k.new("ShaderNodeBump"); k.put(bp.inputs["Height"], h); bp.inputs["Distance"].default_value = 1.0; bp.inputs["Strength"].default_value = strength; return bp.outputs[0]
def cliff(name, size, night):
    """Rock face. size: metres one coarse photo covers, about a third of the height of the wall."""
    m, k, out = SL.material(name); P = k.new("ShaderNodeNewGeometry").outputs["Position"]; a, b, c = _photo(k, P, "face", size / 2.7, 1, .35), _photo(k, P, "dark", size * 1.7 / 2.42, 2, .0), _photo(k, P, "face", size * .28 / 2.7, 3, .35)
    col = k.v("MULTIPLY", k.attr("col"), k.mix(.75, (1, 1, 1, 1), a[0])); col = k.v("MULTIPLY", col, k.mix(.45, (1, 1, 1, 1), c[0])); col = k.v("MINIMUM", col, (.80, .80, .80)); col = k.mix(k.attr("frost", "Fac"), col, (.74, .80, .88, 1))
    h = k.m("ADD", k.m("ADD", k.m("MULTIPLY", a[1], .9), k.m("MULTIPLY", b[1], .75)), k.m("MULTIPLY", c[1], .9)); _finish(k, out, col, _bump(k, h, .9), night); return m
def land(night):
    """Open ground, rubble and benches beyond the floor."""
    m, k, out = SL.material("land far"); P = k.new("ShaderNodeNewGeometry").outputs["Position"]; d = k.v("DISTANCE", P, tuple(world.EYE)); a, b, c = _photo(k, P, "gravel", 3.0, 1, .4), _photo(k, P, "gravel", 11.0, 2, .4), _photo(k, P, "dark", 9.0, 3, 0.0); w = k.step(d, 260, 700); bits = k.attr("bits", "Fac")
    col = k.v("MULTIPLY", k.attr("col"), k.mix(k.m("SUBTRACT", .8, k.m("MULTIPLY", w, .6)), (1, 1, 1, 1), a[0])); col = k.v("MULTIPLY", col, k.mix(.6, (1, 1, 1, 1), b[0])); col = k.v("MINIMUM", col, (.80, .80, .80)); col = k.mix(k.attr("frost", "Fac"), col, (.76, .82, .90, 1))
    h = k.m("ADD", k.m("ADD", k.m("MULTIPLY", a[1], k.m("SUBTRACT", .8, k.m("MULTIPLY", w, .5))), k.m("MULTIPLY", b[1], .55)), k.m("MULTIPLY", k.m("MULTIPLY", c[1], bits), .9)); _finish(k, out, col, _bump(k, h, .8), night, blend=False); return m
def mountains(night):
    m, k, out = SL.material("mountains"); P = k.new("ShaderNodeNewGeometry").outputs["Position"]; c = k.attr("col"); a = _photo(k, P, "dark", 90.0, 4, 0.0); b = _photo(k, P, "face", 26.0, 5, .2); col = k.v("MULTIPLY", c, k.mix(.6, (1, 1, 1, 1), b[0])); n = _bump(k, k.m("ADD", k.m("MULTIPLY", a[1], 1.1), k.m("MULTIPLY", b[1], 1.0)), 1.0); lie = k.step(k.m("ADD", k.sep(n)[2], k.m("MULTIPLY", k.m("SUBTRACT", k.noise(P, .03, 5, .65), .5), .5)), .34, .60); fr = k.m("MULTIPLY", k.attr("frost", "Fac"), k.m("MULTIPLY_ADD", lie, .75, .25)); col = k.mix(fr, col, (.80, .85, .92, 1)); k.put(out.inputs[0], SL.use(k, col, n, night=night * 1.7, shade=0.0)[0]); return m
