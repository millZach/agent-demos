"""the way the film calls it (trunk.foil), old and new foil: seconds, triangles. blender -b --factory-startup -P src/trunk_foilfilm.py. No card."""
import sys, os, time, bpy; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import trunk, trunk_foil, trunk_foil2; trunk_foil2.FILM = os.path.abspath("out/foil_fin.npz")
for k in ("new", "old"):
    trunk_foil.KIND = k
    for y in (2021.70, 2021.705, 2021.71, 2021.72):
        t = time.time(); trunk.foil(y); O = [o for o in bpy.data.objects if o.name.startswith("trunk_foil")]; print("FILM", k, y, round(time.time() - t, 1), "s", [(o.name, round(o.get("up", -1), 2), len(o.data.polygons), o.data.materials[0].name) for o in O], flush=True)
