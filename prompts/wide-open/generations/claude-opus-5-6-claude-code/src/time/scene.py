"""Time, 34.5 to 41.8 s (own frame 2507; from 2390 on see worlds/bloom.py). See NOTES.md."""
import os, sys
sys.path[:0] = [p for p in ("/root/work/wideopen/src", "/root/work/wideopen/time") if p not in sys.path]
import importlib
import bpy
import look, tm_path


WHEN = dict(flower=(0, 2177), ribbon=(0, 2331), tree=(2100, 2441), us=(2215, 2560), vine=(2272, 2560), bud=(2355, 2560))        # own frames that show each piece. Before and after these it must be invisible, dark and shade nothing, because a run that touches them loads it for ALL its frames (check: lead/alone.sh)


def build(q="final", parts=None):
    import tm_sky; tm_sky.world(); tm_sky.stars(); S = {"q": q, "sky": tm_sky.lights()}
    r = look.RANGE or (2060, 2560)
    parts = parts or (os.environ["TIME_ONLY"].split(",") if os.environ.get("TIME_ONLY") else None)      # for quick tests: TIME_ONLY=bud
    for p, (a, b) in WHEN.items():
        if (parts and p not in parts) or (not parts and (r[1] < a or r[0] > b)): continue
        S[p] = importlib.import_module("tm_" + p).build(q)
    for m in bpy.data.materials: m.cycles.emission_sampling = "NONE"      # what glows is seen, but never counted as a lamp: silk and thousands of instances made of tiny lamps cost gigabytes and most of the seconds
    # Motion blur from our own flight only. Blur of every single instance (26 000 bodies, leaves and blossoms) made a frame ten times slower, and beside our flight it cannot be seen. The star-flower flies with us and the row comes towards us: those keep theirs.
    for o in bpy.data.objects:
        if not o.name.startswith(("time_last_flower", "time_us", "time_birth", "worlds_", "time_bud", "time_sepal", "time_calyx", "time_foot")) or o.name.startswith("worlds0_sky"): o.cycles.use_motion_blur = False
    return S


def animate(S, f0, f1, cam=True):
    for p, h in S.items():
        m = sys.modules.get("tm_" + p)
        if m and hasattr(m, "animate"): m.animate(h, f0, f1)
    c = bpy.context.scene.cycles; c.max_bounces = 5; c.diffuse_bounces = 2; c.glossy_bounces = 2; c.transmission_bounces = 4
    if cam: look.key_camera(bpy.context.scene.camera or look.camera(), tm_path.path, f0, f1)      # ONE camera for all groups of frames of a run: with a new one per group all pictures were taken with the last
    # (a run with gaps, for instance one that is started again, calls this once per group)
    update(S, f0)


def update(S, f):
    """Through how many clear layers we see: by the time, not by the run. Many petals lie behind one another in the star-flower; 32 as in `worlds`."""
    c = bpy.context.scene.cycles; n = 96 if f < 2177 else 32
    if c.transparent_max_bounces != n: c.transparent_max_bounces = n
