from studio import *
from motion import *
from PIL import Image
img=np.ascontiguousarray(np.array(Image.open("maps/Courier.png"))[:,:,:3])
g=pickle.load(open('model.bin','rb'))
def deform(m):
 d={}
 for n,obj in g.items():
  v=obj['verts'];q=np.zeros_like(v)
  for i,(p,ws)in enumerate(zip(v,obj['weights'])):
   for b,w in ws.items():
    if b: R,t=m[b];q[i]+=w*(R@p+t)
  d[n]=dict(obj,verts=q)
 return img,d
if __name__=='__main__':
 if 'poses' in sys.argv:
  sheet('poses',*[draw(deform(extra(n)),a,0,414,900,(0,0,450),.952)for n,a in [('reach',4),('turn',52),('crouch',70),('run',56)]])
 if 'walk' in sys.argv:
  frames=[deform(walk(i/32))for i in range(0,32,4)]
  for j,a in enumerate([0,90,180]):
   sheet('walk'+str(j),*[draw(f,a,0,232 if j!=1 else 275,691,(0,0,442),.768) for f in frames[:8 if j!=1 else 5]])
