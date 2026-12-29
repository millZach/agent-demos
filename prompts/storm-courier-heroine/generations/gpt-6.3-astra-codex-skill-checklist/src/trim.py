from studio import *
import time
def cut(objects):
 from motion import walk,extra,bones
 T=time.time()
 p=[];faces=[];indices=[];ids=[];outline=[];weight=[];ranges={}
 for n,o in objects.items():
  i0=len(faces);offset=len(p)
  p.extend(o['verts']);weight.extend(o['weights'])
  for i,f in enumerate(o['faces']):
   e=np.array(f)+offset
   if i in o['ink']:outline.append(len(faces))
   for j in range(1,len(f)-1):
    indices.append([e[0],e[j],e[j+1]]);ids.append(len(faces))
   faces.append(e)
  ranges[n]=[i0,len(faces)]
 base=A(p);indices=np.ascontiguousarray(indices,np.int32);ids=np.ascontiguousarray(ids,np.int32)
 vis=ctypes.CDLL('./visibility.so').visibility
 ptr=lambda a:ctypes.c_void_p(a.ctypes.data)
 hits=np.zeros(len(faces),np.int32)
 def test(P,contrasts,size):
  for yaw,pitch in contrasts:
   a,b=np.deg2rad([yaw,pitch])
   R=A([[cos(a),sin(a),0],[-sin(a)*sin(b),cos(a)*sin(b),cos(b)],[-sin(a)*cos(b),cos(a)*cos(b),-sin(b)]])
   v=np.ascontiguousarray(P@R.T*size,np.float32)
   v[:,:2]+=2.254-v[:,:2].min(0)
   w,h=np.int32(v[:,:2].max(0)+3)
   vis(ptr(v),ptr(indices),ptr(ids),len(ids),ptr(hits),int(w),int(h))
 test(base,[(a,b)for a in range(0,360,15)for b in [-70,-43,-20,0,20,43,70]]+[(0,-90),(0,90)],1.45)
 lookup={n:(np.array([i for i,w in enumerate(weight)if n in w]),A([w[n]for w in weight if n in w])[:,None])for n in bones}
 for j,p in enumerate([walk(i/32)for i in range(0,32,4)]+[extra(n)for n in ['reach','turn','turnback','crouch','run']]):
  q=np.zeros_like(base)
  for n,(R,t)in p.items():
   idx,W=lookup[n]
   if idx.size:q[idx]+=(base[idx]@R.T+t)*W
  test(q,[(a+j*7,b)for a in range(0,360,34)for b in [-28,5,35]],.94)
 print('Visibility',time.time()-T)
 used=set();possible=[]
 for i in outline:
  if hits[i]>0:used.update(faces[i])
  else:possible.append(i)
 discard={i for i in possible if not set(faces[i]).intersection(used)}
 print('Shell candidates',len(outline),len(possible),len(discard))
 for n,m in objects.items():
  a,b=ranges[n]
  drop={i-a for i in discard if a<=i<b}
  print(n,'covered',sum(len(m['faces'][i])-2 for i in drop),'triangles')
  faces2=[f for j,f in enumerate(m['faces'])if j not in drop]
  keep=sorted(set(i for f in faces2 for i in f));remap={v:i for i,v in enumerate(keep)}
  m['ink']=set()
  m['uv']=[f for j,f in enumerate(m['uv'])if j not in drop]
  m['weights']=[m['weights'][i]for i in keep]
  m['verts']=m['verts'][keep]
  m['keys']={k:{remap[i]:v for i,v in s.items() if i in remap}for k,s in m['keys'].items()}
  m['faces']=[[remap[i]for i in f]for f in faces2]
 return objects
