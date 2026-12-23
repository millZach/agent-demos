"""Do worlds 1 to 3 build and get their keys without an error? No picture, no card: blender -b --factory-startup -t 4 --python-exit-code 3 -P worlds/buildcheck.py -- 1 2 3"""
import sys, importlib, resource
sys.path[:0] = ["/root/work/wideopen/src", "/root/work/wideopen/worlds"]
import bpy, look, way
look.RANGE = (2628, 2942)
for n in [int(x) for x in sys.argv[sys.argv.index("--") + 1:]]:
    m = importlib.import_module(f"world{n}"); H = m.build("final"); m.animate(H, int(way.ENTER[n]), int(way.ENTER[n + 1])); bad = [(a.name, l.to_socket.name) for a in bpy.data.materials if a.node_tree for l in a.node_tree.links if not l.is_valid]; print(f"world {n} builds, {len(bpy.data.objects)} objects, wrong links {bad[:4]}, memory {resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1e6:.1f} GB", flush=True)
