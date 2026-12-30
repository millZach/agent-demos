# Normalize the glTF quaternion hemisphere per channel. Some runtimes nlerp keys directly.
import os,struct,json,numpy as np
def align_signs(filename):
 blob=bytearray(open(filename,'rb').read())
 h=struct.unpack_from('<I',blob,12)[0]
 doc=json.loads(blob[20:20+h]);start=28+h
 def vector(i):
  a=doc['accessors'][i];v=doc['bufferViews'][a['bufferView']]
  assert a['componentType']==5126 and a['type']=='VEC4' and v.get('byteStride',16)==16
  return np.frombuffer(blob,offset=start+v.get('byteOffset',0)+a.get('byteOffset',0),dtype='<f4',count=a['count']*4).reshape(-1,4)
 n=0
 for A in doc['animations']:
  for C in A['channels']:
   if C['target']['path']!='rotation':continue
   R=A['samplers'][C['sampler']];assert R.get('interpolation','LINEAR') in ('STEP','LINEAR')
   Q=vector(R['output']);old=Q.copy()
   for j in range(1,len(Q)):
    if Q[j]@Q[j-1]<0:Q[j]*=-1;n+=1
   assert np.all(np.abs((Q*old).sum(1))>.99999)
   assert np.all((Q[1:]*Q[:-1]).sum(1)>.90)
   if A['name']=='Walk':assert np.max(abs(Q[-1]-Q[0]))<1.e-5
 if n:
  with open(filename+'.new','wb') as wr:wr.write(blob)
  os.replace(filename+'.new',filename)
 print('Aligned',n,'quaternions.')
if __name__=='__main__':align_signs('final/clock.glb')
