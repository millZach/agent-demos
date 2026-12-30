import glcheck as gl,sys,ctypes as C,numpy as np
clear=C.CDLL('./work/clear.so').clear;clear.argtypes=[C.c_int,C.c_void_p,C.c_int,C.c_void_p];clear.restype=C.c_double
def run():
 gl.extract()
 boneid=np.array(gl.rig['joints'])[np.take_along_axis(gl.joi,np.argmax(gl.wts,axis=1)[:,None],axis=1)[:,0]]
 faces=gl.inds[:gl.g['accessors'][gl.g['meshes'][0]['primitives'][0]['indices']]['count']//3]
 hands='Index Middle Ring Little Thumb'.split()
 def sel(n):
  if n=='Palm':return boneid==gl.names['Hand.L']
  return np.isin(boneid,[gl.names[n+str(j)+'.L'] for j in range(1,4)]) if n[-1]!='3' else boneid==gl.names[n+'.L']
 tests=[(x+'3','Palm') for x in hands[:4]] + [('Thumb',x) for x in hands[:2]]+ [('Index','Middle'),('Middle','Ring'),('Ring','Little')]
 ids=[]
 for a,b in tests:
  mask=sel(a);mask2=sel(b)
  fa=faces[np.all(mask[faces],1)];fb=faces[np.all(mask2[faces],1)]
  ids.append((np.unique(fa),fb))
 print('frame',*[a[:3]+'/'+b[:3] for a,b in tests])
 for f in [14,15,16,17,17.5,18,18.5,19,31.5,32,32.5,33,33.5,34,34.5,35,35.5,36,36.5,37,49.5,50,51,52,53,54,55]:
  points,co=gl.evaluate('Hands',f)
  def test(p,t):
   a,b=[np.ascontiguousarray(points[i]) for i in [p,t]]
   return clear(len(a),a.ctypes.data,len(b),b.ctypes.data)
  print('%5.1f'%f,*['%6.2f'%test(*row) for row in ids])
if __name__=='__main__':run()
