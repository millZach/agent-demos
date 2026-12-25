"""small test pictures on the processors, outside the queue of the card: blender -b --factory-startup -t 8 -P cpu.py -- branch <s,s,..> <w> <h> <samples> <folder>"""
import sys; R = '/root/work/insideyou'; sys.path[:0] = [f'{R}/film', f'{R}/lead']; import bpy, look; old = look.settings
def settings(*a, **k): r = old(*a, **k); bpy.context.scene.cycles.device = 'CPU'; bpy.context.scene.cycles.denoiser = 'OPENIMAGEDENOISE'; return r
look.settings = settings; exec(compile(open(R + '/film/branch/shots.py').read(), 'shots.py', 'exec'))
