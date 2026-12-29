"""Lit portrait and turnaround renders of final/gecko.glb as re-imported (what the game gets). look_final.py <views> <frame> <samples>"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy; from lib_bl import *; from mathutils import Vector
a = sys.argv[sys.argv.index('--') + 1:]; O = '/path/to/gecko/renders/'; reset(); bpy.context.scene.render.fps = 30; bpy.ops.import_scene.gltf(filepath='/path/to/gecko/final/gecko.glb')
for o in list(bpy.data.objects):
    if o.type == 'MESH' and len(o.data.vertices) < 500: bpy.data.objects.remove(o)
studio((.55, .66, .62)); g = bpy.data.objects['ground']; g.data.materials[0].node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (.22, .27, .17, 1)
cam = new_cam(); print(cycles(int(a[2]), (960, 720))); bpy.context.scene.view_settings.view_transform = 'AgX'; bpy.context.scene.view_settings.exposure = .35; bpy.context.scene.frame_set(int(a[1]))
VIEWS.update({'hero': ((-1.35, -1.75, .52), (-.02, -.06, .19), 68), 'heroback': ((1.25, 1.85, .95), (0, .06, .17), 68), 'portrait': ((-.42, -1.45, .40), (-.01, -.34, .27), 88)})
for v in a[0].split(','): cam_look(cam, *VIEWS[v]); shot(f'{O}{v}.png')
