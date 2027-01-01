"""hd30_people.py: builds both riders with MPFB2 (naked body, skin, rig "default") -> lib/hd30_person_{woman,man}.blend"""
import bpy, sys, os, json
W = "/root/collie/"; WHO = sys.argv[sys.argv.index("--") + 1]
import importlib
bpy.ops.wm.read_factory_settings(use_empty=True)
import addon_utils; addon_utils.enable("bl_ext.user_default.mpfb", default_set=False)
P = "bl_ext.user_default.mpfb.services."
HS = importlib.import_module(P + "humanservice").HumanService; TS = importlib.import_module(P + "targetservice").TargetService; AS = importlib.import_module(P + "assetservice").AssetService; LS = importlib.import_module(P + "locationservice").LocationService
AS.update_all_asset_lists()
SET = dict(woman=dict(gender=0., age=.5, muscle=.58, weight=.45, proportions=.65, height=.5, cupsize=.42, firmness=.6), man=dict(gender=1., age=.5, muscle=.62, weight=.5, proportions=.6, height=.5, cupsize=.5, firmness=.5))[WHO]; GOAL = dict(woman=1.68, man=1.80)[WHO]
def body(h):
    for o in list(bpy.data.objects): bpy.data.objects.remove(o)
    d = dict(SET, height=h, race=dict(asian=0., caucasian=1., african=0.)); b = HS.create_human(macro_detail_dict=d, scale=.1); bpy.context.view_layer.update(); return b, tall(b)
def tall(b):
    dg = bpy.context.evaluated_depsgraph_get(); m = b.evaluated_get(dg).to_mesh(); z = [v.co.z for v in m.vertices]; r = max(z) - min(z); b.evaluated_get(dg).to_mesh_clear(); return r
lo, hi = 0., 1.
for i in range(9):
    m = (lo + hi) / 2; b, t = body(m); print("height", m, t, flush=True)
    if abs(t - GOAL) < .002: break
    if t < GOAL: lo = m
    else: hi = m
b.name = "hd30_%s_body" % WHO; rig = HS.add_builtin_rig(b, "default", import_weights=True); print("rig", rig, [q.name for q in rig.data.bones][:200])
SK = dict(woman=("toigo_light_skin_with_natural_makeup", "young_lightskinned_female_diffuse4"), man=("", ""))[WHO]
rig.name = "hd30_%s_rig" % WHO
json.dump(dict(SET, height=m, tall=t), open(W + "lib/hd30_%s_macro.json" % WHO, "w"))
import glob
skins = LS.get_user_data("skins"); print(skins, sorted(os.listdir(skins)) if os.path.isdir(skins) else None)
SKIN = sys.argv[sys.argv.index("--") + 2] if len(sys.argv) > sys.argv.index("--") + 2 else dict(woman="young_caucasian_female", man="young_caucasian_male")[WHO]
f = glob.glob(os.path.join(skins, SKIN, "*.mhmat"))
if f: HS.set_character_skin(f[0], b, skin_type="ENHANCED_SSS", material_instances=False); print("skin", f[0], [q.name for q in b.data.materials])
bpy.context.view_layer.update(); print("verts", len(b.data.vertices), "dim", b.dimensions[:], "mods", [(q.name, q.type) for q in b.modifiers], "keys", [(q.name, round(q.value, 3)) for q in b.data.shape_keys.key_blocks])
bpy.ops.file.pack_all(); bpy.ops.wm.save_as_mainfile(filepath=W + "lib/hd30_person_%s.blend" % WHO, compress=True); print("SAVED", os.path.getsize(W + "lib/hd30_person_%s.blend" % WHO) / 1e6)
