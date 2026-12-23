"""assets/hand.blend: both hands at rest with skin, nails, hairs, cord and materials, each in its own collection, and an armature with the alien's bone names. For looking and for safety:
the film loads the same data from assets/hand_R.npz and hand_L.npz through hand/api.py, which also moves it.   python tools/blend.py --who hand hand/build.py"""
import pathlib, sys, time
R = pathlib.Path(__file__).resolve().parent.parent; sys.path[:0] = [str(R), str(R / "src"), str(R / "hand")]
import bpy, importlib.util as U
t = time.time(); bpy.ops.wm.read_factory_settings(use_empty=True)
q = U.spec_from_file_location("hand_api", R / "hand" / "api.py"); H = U.module_from_spec(q); sys.modules["hand_api"] = H; q.loader.exec_module(H)
hands = {n: H.load(n) for n in "RL"}; S = H.S; import json, numpy as np
B = json.loads((R / "hand" / "bones.json").read_text())["bones"]; arm = bpy.data.armatures.new("hand_bones"); rig = bpy.data.objects.new("hand_bones", arm); bpy.context.scene.collection.objects.link(rig); bpy.context.view_layer.objects.active = rig; bpy.ops.object.mode_set(mode="EDIT")
keep = [b for b in B if any(b[0].startswith(k) for k in ("clav", "arm", "fore", "hand", "f1", "f2", "t1", "t2"))]; names = {b[0] for b in keep}
for n, par, h, e in keep: x = arm.edit_bones.new(n); x.head, x.tail = [c * .01 for c in h], [c * .01 for c in e]; x.parent = arm.edit_bones[par] if par in names else None
bpy.ops.object.mode_set(mode="OBJECT")
for n, h in hands.items(): h.set(H.MO.info({})[n])                                    # hanging at rest
f = R / "assets" / "hand.blend"; bpy.ops.wm.save_as_mainfile(filepath=str(f), compress=True); print(f"hand.blend {f.stat().st_size / 1e6:.0f} MB, {len(keep)} bones, {time.time() - t:.0f} s")
