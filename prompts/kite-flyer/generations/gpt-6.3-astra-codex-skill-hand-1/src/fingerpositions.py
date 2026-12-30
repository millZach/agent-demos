import bpy,os,numpy as np
bpy.ops.wm.open_mainfile(filepath=os.path.abspath('test/candidate.blend'))
rig=bpy.data.objects['Kite']
for name in ('Index','Middle','Ring','Little','Thumb'):
 h=rig.data.bones[name+'1.L']
 t=rig.data.bones[name+'3.L']
 for p in (h.head_local,t.tail_local):
  print(name,'local=',(np.array(p)*400*[1,1,-1]+[0,0,752]).round(2))
 print('axis',np.array(h.matrix_local.to_3x3()).round(3))
