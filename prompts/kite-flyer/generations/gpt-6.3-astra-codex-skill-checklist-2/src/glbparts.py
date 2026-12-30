exec(open('audit.py').read())
paint=next(o for o in sc.objects if o.type=='MESH' and 'Ink' not in o.name)
part,db=pickle.load(open('kite.pkl','rb'))
rig.pose_position='REST';vl.update()
raw=verts(paint.name)
bigtri=tri(paint.name)
def restkey(v):
 return tuple(np.rint(v*300).astype(int))
lookup=defaultdict(list)
for i,v in enumerate(raw):lookup[restkey(v)].append(i)
def gather(name):
 data=np.array(part[name][0]);idx=np.full(len(raw),-1)
 inv=np.full(len(data),-1)
 for i,v in enumerate(data):
  cand=lookup[restkey(v)]
  if not cand:
   dist=np.sum((raw-v)**2,axis=1)
   cand=np.where(dist<.0005**2)[0]
   assert len(cand),(name,i,v,dist.min())
  idx[cand]=i
  inv[i]=cand[0]
 fs=idx[bigtri]
 fs=fs[(fs>=0).all(axis=1)]
 assert len(fs)==sum(len(f)-2 for f in part[name][1]),(name,fs.shape)
 return fs,inv
def overlap(xyz,fs):
 b=BVHTree.FromPolygons(xyz.tolist(),fs.tolist(),all_triangles=True)
 return [(i,j) for i,j in b.overlap(b) if i<j and not set(fs[i]).intersection(fs[j])]
H,hind=gather(hands);L,lind=gather('Cargo trousers');B,bind=gather('Trail boots')
for act,frames in [('Hands',[0,*np.arange(12,18.1,.125),*np.arange(30,36.1,.125),*np.arange(48,54.1,.125),66]),('Walk',np.arange(0,24.1,.25))]:
 hitH=[];hitL=[];gap=[];hei=[]
 for f in frames:
  select(act,f);pos=verts(paint.name)
  count=len(overlap(pos[hind],H))
  if count:hitH.append([f,count])
  if act=='Walk':
   count=len(overlap(pos[lind],L))
   if count:hitL.append([f,count])
   gap.append((752-pos[bind][:,2].max())*S*1000)
   hei.append((752-pos[:,2].min())*S)
 print(act,len(frames),'samples',len(H),'hand tris,',len(L),'pants tris. Contacts on hands',len(hitH),hitH[:6],'trousers',len(hitL),hitL[:6])
 if gap:print('Ground gap mm',np.round([min(gap),max(gap)],3),'walk height m',np.round([min(hei),max(hei)],3))

