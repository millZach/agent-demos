"""tw30.py: truck, wooden jump, logs and stumps for the film's scene.
import tw30
tw30.Truck(T, col)            the red pickup; T = 4x4 matrix of its own frame (x right, y towards the cab, z up, origin on the ground below the rear edge of the open tailgate)
tw30.Jump(col)                the wooden ramp, already in world place (course10)
tw30.wood()                   dictionary name -> mesh of the logs, stumps and branches (each about its own origin, ground z = 0, length along y); make objects with them
All three: wrap=f, f(material) is called once per material, for example to put the scene's haze on it. Nothing moves: no pose needed (pose exists and does nothing)."""
import bpy
from mathutils import Matrix
LIB = "/root/collie/lib/"
def _load(f, wrap=None):
    with bpy.data.libraries.load(LIB + f, link=False) as (s, d): d.objects = [n for n in s.objects if n.startswith("tw30_")]
    obs = [o for o in d.objects if o is not None]; ms = {m.name: m for o in obs for m in o.data.materials if m}
    if wrap: [wrap(m) for m in ms.values()]
    return obs
class _Static:
    def pose(self, *a, **k): pass
class Truck(_Static):
    def __init__(self, T, col, wrap=None):
        self.obs = _load("tw30_truck.blend", wrap); T = T if isinstance(T, Matrix) else Matrix([list(map(float, r)) for r in T])
        for o in self.obs: col.objects.link(o); o.matrix_world = T
class Jump(_Static):
    def __init__(self, col, wrap=None):
        self.obs = _load("tw30_jump.blend", wrap)
        mud = bpy.data.materials.get("mud30")          # the mud at the feet of the frame takes the material of the trail itself
        for o in self.obs:
            if mud and o.name.startswith("tw30_jump_mud"): o.data.materials[0] = mud
            col.objects.link(o)
def wood(wrap=None):
    obs = _load("tw30_wood.blend", wrap); d = {o.name[5:].split(".")[0]: o.data for o in obs}; [bpy.data.objects.remove(o) for o in obs]; return d
class Fall(_Static):
    """the windthrown tree over his shortcut, already in world place: root plate on the ground at the right, top on the left bank; he runs under it"""
    def __init__(self, col, wrap=None):
        with bpy.data.libraries.load(LIB + "tw30_wood.blend", link=False) as (s, d): d.objects = ["tw30_fall"]
        self.obs = [o for o in d.objects if o is not None]; ms = {m.name: m for o in self.obs for m in o.data.materials if m}
        if wrap: [wrap(m) for m in ms.values()]
        for o in self.obs: col.objects.link(o)
