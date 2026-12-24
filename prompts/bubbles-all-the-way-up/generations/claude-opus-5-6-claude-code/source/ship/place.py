"""My own test place. Without a word it is exactly the lead's room/place.py, only with KEEP (the machine keeps what stands still between two frames, which saves most of the time).
plain=1: giant, window, hull and ship only, a warm card instead of the cabin. win=.08: draws only the middle of the picture (her window), quick on the processor.
  tools/b light src/render.py -- ship 30 30 fps=30 size=960x540 spp=24 view=jpg plain=1 [hull=0] [ship=0]"""
from world import *
import path, stage, importlib.util, sys
sys.path.insert(0, f"{ROOT}/ship"); _s = importlib.util.spec_from_file_location("room_place", f"{ROOT}/room/place.py"); room = importlib.util.module_from_spec(_s); _s.loader.exec_module(room); import watch
PLACE, EXPOSURE, SPP, BOUNCES, KEEP = "room", room.EXPOSURE, 96, 12, True; S = stage.smooth
def swap(st, f):
    """tries other glass on her window without touching the asset everybody loads: pane=out/window_try.blend"""
    with bpy.data.libraries.load(f"{ROOT}/{f}", link=False) as (a, b): b.objects = ["win_glass_out", "win_glass_in"]
    for n, o in zip(("win_glass_out", "win_glass_in"), b.objects): bpy.data.objects[n].data.materials[0] = o.data.materials[0]
    import ship; ship.glass(st); print("glass from", f)
def build(st, **kw):
    if kw.get("win"): k = float(kw["win"]) / 2; r = st.scene.render; r.use_border = True; r.use_crop_to_border = False; r.border_min_x, r.border_max_x, r.border_min_y, r.border_max_y = .5 - k, .5 + k, .5 - k, .5 + k                   # only the middle of the picture, for looks at her window: win=.08
    if not kw.get("plain"):
        o = room.build(st, **kw)
        if kw.get("pane"): swap(st, kw["pane"])
        return o
    giant(); load("window"); kw.get("hull", "1") != "0" and load("hull"); st.scene.cycles.glossy_bounces = 4
    for o in list(bpy.data.objects):
        if o.name.startswith("star"): bpy.data.objects.remove(o)
    if st.t0 < 30.6: m, g = material("warm"); e = g.add("ShaderNodeEmission"); e.inputs[0].default_value = (1., .60, .30, 1); e.inputs[1].default_value = .3; g.out(e.outputs[0]); m.cycles.emission_sampling = "NONE"; bpy.ops.mesh.primitive_plane_add(size=3, location=(0, .6, 0), rotation=(math.pi / 2, 0, 0)); o = bpy.context.object; o.name = "cabin_standin"; o.data.materials.append(m); o.visible_diffuse = False
    if kw.get("ship", "1") != "0": import ship; ship.ship(st)
def update(st, f): room.update(st, f)
