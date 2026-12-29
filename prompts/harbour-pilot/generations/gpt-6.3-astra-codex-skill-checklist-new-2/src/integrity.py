import io
from PIL import Image
from pathlib import Path
import math
exec(open('work/audit.py').read())
assert len(gl['materials'])==1 and len(gl['meshes'])==2 and ntri==49670
assert len(gl['animations'])==1 and gl['animations'][0]['name']=='Walk' and worst==0
assert len(gl['skins'])==1 and len(gl['skins'][0]['joints'])==70
assert not any('uri' in i for i in gl['buffers']+gl['images'])
for im in gl['images']:
 view=gl['bufferViews'][im['bufferView']]
 idx=view['byteOffset']
 file=Image.open(io.BytesIO(buf[idx:idx+view['byteLength']]))
 origin=Image.open('work/'+im['name']+'.png')
 assert file.size==origin.size
 diff=np.abs(np.array(file.convert('RGB')).astype('i')-np.array(origin.convert('RGB')))
 print('embedded texture',im['name'],file.size,'max code value difference',diff.max())
for i in range(len(gl['accessors'])):
 d=get(i);assert np.isfinite(d).all(),i
for mesh in gl['meshes']:
 for part in mesh['primitives']:
  a={k:get(i) for k,i in part['attributes'].items()}
  assert (a['JOINTS_0']<70).all() and a['WEIGHTS_0'].min()>=0. and np.allclose(a['WEIGHTS_0'].sum(1),1.)
  assert get(part['indices']).max()<len(a['POSITION'])
print('Valid attributes, morphs, keyframes, joints, maps')

