arm.data.pose_position='POSE'
S.cycles.samples=2
S.cycles.use_denoising=False
for a in [0,90]:
 for f in [0,3,6,9,12,15,18,21,24,27]:
  S.frame_set(f)
  shot("pass_%02d_%02d"%(a,f),a,0,(0,568,419),855,237,426)
for f in (1,7,13,17,22,26):
 S.frame_set(f)
 shot('passRear%d'%f,169,13,(0,573,420),864,256,432)
S.frame_set(14)
face=next(o for o in meshes if o.data.shape_keys)
for a in [0,.98]:
 for k in face.data.shape_keys.key_blocks:
  if k.name!='Basis':k.value=a
 shot('exp%d'%int(10*a),24,0,(0,547,83),128,577,612)

