# Fit the curved segments of the digits where the difference from the control hull would be visible.
def refineHand(A):
 F=A['faces'];uvs=A['uv'];P=A['verts'];n=len(P);W=np.stack(list(A['weights'].values()),1)
 H,G,U,E=hands._finer(np.c_[P,W],F,uvs)
 B=H[:n,:3]
 J=np.array(list(E.keys()));m=np.array(list(E.values()))
 d=np.linalg.norm((H[m,:3]-B[J].mean(1))/S,axis=1)
 j=np.linalg.norm(W[J[:,0]]-W[J[:,1]],axis=1)
 fingers=np.array([k[-1].isdigit() for k in A['weights']])
 w=W[:,fingers].sum(1)[J].max(1)
 # Choose visible arcing edges first. Split the adjacent faces using the same edge vertex.
 score=(d+.22*j)*np.minimum(1,w*3.5)
 rank=np.argsort(-score)
 use=set(m[rank[:359]])
 H[m,:3]+=((P-B)[J]).mean(1)*.93
 H[n+len(E):,:3]+=((P-B)[F]).mean(1)*.77
 H[:n,:3]=P
 H[:n,3:]=W
 Q=[];V=[];G=G.reshape(-1,4,4);U=U.reshape(-1,4,4,2)
 for k,f in enumerate(F):
  mid=G[k,:,1]
  h=[i for i,j in enumerate(mid) if j in use];l=len(h)
  if l==0:Q.append(f);V.append(uvs[k]);continue
  if l==4:Q.extend(G[k]);V.extend(U[k]);continue
  a=G[k][:,[0,1]].ravel();b=U[k][:,[0,1]].reshape(8,2)
  def add(first,*ii):
   subs=[(first*2+i)%8 for i in ii];Q.append(a[subs]);V.append(b[subs])
  i=h[0]
  if l==1:
   add(i,1,2,4);add(i,1,4,6,0)
  elif l==2 and (i+2)%4 in h:
   add(i,1,2,4,5);add(i,5,6,0,1)
  elif l==2:
   if (i+1)%4 not in h:i=h[1]
   add(i,1,2,3);add(i,1,3,4,6);add(i,1,6,0)
  else:
   i=next(i for i in range(4) if i not in h)
   add(i,0,2,3,7);add(i,3,4,5);add(i,3,5,7);add(i,5,6,7)
 used=np.unique(np.concatenate(Q));mapping=np.zeros(len(H),int);mapping[used]=np.arange(len(used))
 A['verts']=H[used,:3];A['faces']=[mapping[q] for q in Q];A['uv']=V
 A['weights']={k:H[used,i+3] for i,k in enumerate(A['weights'])}
