import ctypes
from mesh import *
def trim(group,views=90,res=560,border=True):
    # Mesh data are grouped by attachment, so head turns cannot expose the removed faces.
    verts=[];ids=[];tris=[[],[]];faces=[]
    for name in group:
        v,w,f,uv=objs[name];k=len(verts)
        verts.extend(v)
        for j,face in enumerate(f):
            q=[l+k for l in face];idx=len(ids)
            faces.append(q);ids.append((name,j))
            for u in range(2):
                if u:q=q[1:]+q[:1]
                for l in range(1,len(q)-1):tris[u].append((q[0],q[l],q[l+1],idx))
    vv=np.array(verts,float);vv[:,2]*=-1;vv-=(vv.max(0)+vv.min(0))/2
    sc=res*.49/np.linalg.norm(vv,axis=1).max()
    hits=np.zeros(len(ids),np.int32)
    method=ctypes.CDLL('./work/visible.so').scan;method.restype=None
    for tri in tris:
        tt=A(tri,np.int32)
        method(len(vv),ctypes.c_void_p(vv.ctypes.data),len(tt),ctypes.c_void_p(tt.ctypes.data),ctypes.c_void_p(hits.ctypes.data),res,views,ctypes.c_double(sc))
    edges=set()
    for j,q in enumerate(faces):
        if hits[j]:
            for e in zip(q,q[1:]+q[:1]):edges.add(e)
    keep=set()
    for j,q in enumerate(faces):
        if hits[j] or (border and any((b,a) in edges for a,b in zip(q,q[1:]+q[:1]))):keep.add(ids[j])
    for name in group:
        v,w,f,uv=objs[name]
        used={l for j,q in enumerate(f) if (name,j) in keep for l in q}
        tr={l:j for j,l in enumerate(sorted(used))}
        out=([v[j] for j in tr],[w[j] for j in tr],[[tr[l] for l in q] for j,q in enumerate(f) if (name,j) in keep],[u for j,u in enumerate(uv) if (name,j) in keep])
        print('Hidden',name,len(f),len(out[2]))
        if not out[2]:del objs[name]
        else:objs[name]=out
trim([n for n in objs if n.split('  /')[0][-2:] in {'01','02','03','04','06'}],184,680,False)
for ids in [{'10','11'},{'20','22'},{'16'},{'05'}]:
    trim([n for n in objs if n.split('  /')[0][-2:] in ids],90,540,ids=={'05'})
