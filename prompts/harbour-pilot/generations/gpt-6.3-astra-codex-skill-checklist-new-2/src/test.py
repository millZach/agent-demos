if 'read' in args:
 exec(open('work/checks.py').read())
 S.frame_set(25)
 face=next(o for o in meshes if o.data.shape_keys)
 for val in [0.,1.]:
  for k in face.data.shape_keys.key_blocks:
   if k.name!='Basis':k.value=val
  shot('shape%d'%val,25,3,(0,548,71),120,550,540)
else:
 exec(open('work/armcheck.py').read())
 exec(open('work/metrics.py').read())
 exec(open('work/stress.py').read())
