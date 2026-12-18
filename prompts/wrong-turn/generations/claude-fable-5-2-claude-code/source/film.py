"""Shared by every world: command line, camera, and the render loop.
still:  blender ... -P world.py -- out.png samples scale [time]
shot:   blender ... -P world.py -- shot outdir from to fps samples scale"""
import sys, os, math, time as _time
import bpy, numpy as np
from mathutils import Vector, Euler, Matrix
from act import kf, seg, decay, blink, ring, io, EASE
from kit import vnoise, link
ARGS = sys.argv[sys.argv.index('--') + 1:]; SHOT = ARGS[0] == 'shot'
SAMPLES = int(ARGS[5]) if SHOT else int(ARGS[1]) if len(ARGS) > 1 else 64
SCALE = float(ARGS[6]) if SHOT else float(ARGS[2]) if len(ARGS) > 2 else .5

def camera(lens, fstop):
    cam = bpy.data.cameras.new('cam'); co = link(bpy.data.objects.new('cam', cam)); bpy.context.scene.camera = co; cam.lens = lens; cam.dof.use_dof = True; cam.dof.aperture_fstop = fstop; cam.clip_start = .004; cam.clip_end = 400
    def aim(at, to, foc=None, roll=0., lens=None, fstop=None):
        at, to = Vector(at), Vector(to); d = (to - at).normalized(); co.location = at; co.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler(); co.rotation_euler.rotate_axis('Z', roll) if roll else None; cam.dof.focus_distance = max(.02, (Vector(foc) - at) @ d if foc is not None else (to - at).length)
        if lens: cam.lens = lens
        if fstop: cam.dof.aperture_fstop = fstop
    return aim
def shake(t, s=0., f=11.): return float(vnoise(np.array([t * f, s * 7.3 + .37, .3]), 4))
def show(objs, i):  # replacement animation: one of several sculpts is on set at a time
    for j, o in enumerate(objs): o.hide_render = j != i
def vlerp(a, b, k): return tuple(x + (y - x) * k for x, y in zip(a, b))

def run(pose, still=0.):
    s = bpy.context.scene; R = lambda: bpy.ops.render.render(write_still=True)
    if not SHOT: pose(float(ARGS[3]) if len(ARGS) > 3 else still); s.render.filepath = os.path.abspath(ARGS[0]); R(); print('DONE', ARGS[0]); return
    d, t0, t1, fps = os.path.abspath(ARGS[1]), float(ARGS[2]), float(ARGS[3]), float(ARGS[4]); os.makedirs(d, exist_ok=True); z = _time.time(); c = 0
    for i in range(round((t1 - t0) * fps)):
        f = os.path.join(d, f'{i:04d}.png')
        if os.path.exists(f): continue
        pose(t0 + i / fps); s.cycles.seed = i; s.render.filepath = f; R(); c += 1
    print('SHOT', c, 'frames', round((_time.time() - z) / max(1, c), 2), 's each', flush=True)
