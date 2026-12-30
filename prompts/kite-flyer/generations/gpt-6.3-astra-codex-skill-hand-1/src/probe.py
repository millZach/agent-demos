import bpy,sys,os
sys.dont_write_bytecode=True
sys.path.append('~/.agents/skills/blender-game-assets/hands')
import hands
print(bpy.app.version_string,sys.version)
print({p.identifier:str(p.default) if hasattr(p,'default') else '' for p in bpy.ops.export_scene.gltf.get_rna_type().properties})
print('poses',hands.POSES)
H=hands.build('L',[0,0,0],[0,0,-1],[0,-1,0],84,.53)
print(H['verts'][H['ring']].round(2))
print([(n,h.round(1),t.round(1)) for n,(h,t,z) in H['bones'].items()])
hands.paint("tex/hand.png", skin=(1,.774,.625),shade=(.77,.478,.353),nail=(1,.839,.714),look='flat',lines=3.)
