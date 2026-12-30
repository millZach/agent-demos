import bpy
print(bpy.app.version)
print(list(bpy.ops.export_scene.gltf.get_rna_type().properties.keys()))
import sys
sys.dont_write_bytecode=True
sys.path.insert(0, '~/.agents/skills/blender-game-assets/hands')
import hands
print(hands.BONES,hands.POSES)
h=hands.build('L',(150,0,309),(0.51,0,0.86),(0,-1,0),90,elbow=(95,0,206))
print(h['bones'])
print(h['verts'].min(0),h['verts'].max(0))
