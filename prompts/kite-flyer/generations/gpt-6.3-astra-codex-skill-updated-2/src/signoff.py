import glcheck as gl
from PIL import Image
import numpy as np
gl.extract()
g=gl.g
assert gl.data[:4]==b'glTF'
assert len(g['meshes'])==len(g['skins'])==len(g['images'])==1
assert len(g['skins'][0]['joints'])==70
assert len(gl.inds)==47494 and gl.joi.shape[1]==4 and gl.joi.max()<70
assert np.isfinite(gl.pos).all() and np.isfinite(gl.uv).all() and gl.uv.min()>0 and gl.uv.max()<1
assert np.allclose(gl.wts.sum(1),1)
assert not any('uri' in r for k in ('buffers','images') for r in g[k])
assert all('KHR_materials_unlit' in m['extensions'] and not m['doubleSided'] for m in g['materials'])
assert set(gl.animated)=={'Walk','Hands'} and len(g['animations'])==2
for a in g['animations']:
 for data in a['samplers']:
  t=gl.acc(data['input']).ravel();v=gl.acc(data['output'])
  assert len(t)==len(v) and np.isfinite(v).all() and (np.diff(t)>0).all() and t.min()>=0
for start,end in [(1,13),(19,31),(37,49),(55,67)]:
 basis=gl.evaluate('Hands',start)[0]
 err=max(abs(gl.evaluate('Hands',f)[0]-basis).max() for f in range(start,end+1))
 print('hold',start,end,'max variation in mm',err*2.46)
 assert err<.001
assert np.array_equal(gl.evaluate('Walk',1)[0],gl.evaluate('Walk',25)[0])
for n1,n2 in [('sourceHands','b0'),('sourceWalk','glbWalk')]:
 a,b=[np.asarray(Image.open('work/'+p+'.png'),float) for p in (n1,n2)]
 print(n1,n2,abs(a-b).mean(),(abs(a-b)>35).mean())
 assert abs(a-b).mean()<.01
print('OK')
