exec(open("clearance.py").read().split('def run():')[0])
from scipy.spatial.transform import Rotation as R
def setup():
 global hands,ids,ps,joints,an,base,refs,jmap,test
 exec(open('clearance.py').read().split('def run():')[1].split(" print('frame")[0].replace('\n ','\n'),globals())
 an={n:(t,v) for n,k,t,v in gl.animated['Hands'] if k=='rotation'}
 base={n:R.from_quat(v) for n,(t,v) in an.items()}
 jmap=gl.names
def test(p,t,points):
 a,b=[np.ascontiguousarray(points[i]) for i in [p,t]]
 return clear(len(a),a.ctypes.data,len(b),b.ctypes.data)
def evaluate(f,deltas):
 for b,rot in deltas.items():
  n=gl.names[b+'.L'];t,v=an[n];key=np.argmin(abs(t-(f-1)/24))
  assert abs(t[key]-(f-1)/24)<1e-6
  v[key]=(base[n][key]*R.from_rotvec(rot,degrees=True)).as_quat()
 p,co=gl.evaluate('Hands',f)
 return [test(*row,p) for row in ids]
if __name__=='__main__':
 setup()
 print('frame',*[a[:3]+'/'+b[:3] for a,b in tests])
 for f in [19,37]:
  for d in [0,-2,-4,-6,-8,-10,-12,-14,-16,-18,-20]:
   deltas={dig+str(k):[d,0,0] for dig in hands[:4] if (dig!='Index' or f==19) for k in [1,2]}
   print('%2d %2d'%(f,d),*['%6.2f'%c for c in evaluate(f,deltas)])
