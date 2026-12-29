from scipy.spatial import cKDTree
from scipy.ndimage import gaussian_filter
import ctypes as ct
V,F,G=model['V'],model['F'],model['groups']
TAGS=np.array(model['tags'])
def vertids(group):
    return np.unique([i for k in group['faces'] for i in F[k][0]])
def allids(names):
    return np.unique(np.concatenate([vertids(gg) for gg in G if gg['mat'] in names]))
def tri(names):
    return np.array([(i[0],i[k],i[k+1]) for i,_,m in F if G[m]['mat'] in names for k in range(1,len(i)-1)],np.int32)
# jaw projects slightly farther forward
headvid=allids(['face','lid','brow','mouth','nose','tusk','nostril','ear','eye','hair','lock','cord'])
v=V[headvid]
V[headvid,1]-=9.5+3.5*smooth((v[:,2]-58)/38)
for gg in G:
    if gg['mat']=='skin' and gg['cat']=='face':
        for i in range(1,4):V[gg['idx'][i,:-1],1]-=(4-i)*2.4
# shrink the cranial cap into the neck
vp=allids(['skin'])
x,y,z=V[vp].T
ramp=gauss((z-154)/38)*gauss((np.abs(x)-57)/32)*smooth((-y-20)/35)
V[vp,1]-=ramp*6.2
# skin surface nearest projection for secondary raised forms
skin_tri=tri(['skin'])
tr=V[skin_tri]
tree=cKDTree(tr.mean(1))
def closest(pt):
    tri0=tr[tree.query(pt,k=25)[1]];a,b,c=tri0.transpose(1,0,2)
    sub=[]
    for u,v in [(a,b),(b,c),(c,a)]:
        e=v-u;t=sat(((pt-u)*e).sum(1)/np.maximum(.0001,(e*e).sum(1)))
        sub.extend(u+t[:,None]*e)
    n=unit(np.cross(b-a,c-a));q=pt-n*((pt-a)*n).sum(1)[:,None]
    ok=np.min(np.stack([(np.cross(v-u,q-u)*n).sum(1) for u,v in [(a,b),(b,c),(c,a)]]),axis=0)>=0
    sub.extend(q[ok]);sub=A(sub)
    return sub[np.argmin(np.linalg.norm(sub-pt,axis=1))]
for gg in G:
    if gg['mat'] in ('wart','spot','chest'):
        ii=vertids(gg);p=V[ii].mean(0)
        if gg['mat']=='chest':p=V[gg['idx'][0,0]]
        q=closest(p)
        V[ii]+=q-p
        if gg['mat']=='wart' and p[2]<59:V[ii]+=A([0,-1.7,1])
# fit both halves of the shoulder sling against skin
rast=ct.CDLL('./art/z.so').raster
rast.argtypes=[ct.c_int]*3+[ct.c_void_p]*5
for gg in G:
    if gg['mat']!='sash':continue
    side0=-1 if gg['meta']['front'] else 1
    D=np.empty((1440,1440),np.float32)
    P=np.ascontiguousarray(V[:,[0,2,1]]*[2,2,side0]+[720,0,0],np.float32)
    Q=tri(['skin'])
    rast(1440,1440,len(Q),P.ctypes.data,Q.ctypes.data,D.ctypes.data,None,None)
    D=gaussian_filter(np.maximum(D,-5),5)
    idx=gg['idx'][:-1]
    for j in range(idx.shape[1]):
        x,y,z=V[idx[:,j]].T
        skin=D[np.rint(z*2).astype(int),np.rint(x*2+720).astype(int)]
        offset=np.array([-.5,3.5,6.5,6.68,6.3,6.4,6.3,6.68,6.5,3.5,-.5,-.6])
        if j<6:offset-=smooth((6-j)/5)*7
        if j>=32:offset-=smooth((j-31)/3)*9
        if j==0 or j==34:offset[:]=-8
        V[idx[:,j],1]=(skin+offset)*side0
    if side0<0:
        # conform buckle to chest
        bidx=np.where(TAGS=='sash')[0]
        bidx=[i for i in bidx if i not in allids(['sash'])]
        center=V[idx[5,15]]
        V[bidx,1]+=center[1]-5-np.mean(V[bidx,1])
        # frame follows the slope over the pectoral
        yx=V[bidx]
        V[bidx,1]+=np.clip((yx[:,2]-188)*.32-(yx[:,0]-32)*.16,-4,11)+1.35
# Temper the break along the top edge of the nape. 
q=allids(['skin'])
q=q[(np.abs(V[q,0])<95)&(V[q,2]<98)]
V[q,1]-=7.3*smooth((82-V[q,2])/40)*smooth((-V[q,1]+15)/30)
# broaden massive hands, soften their splay near the wrist
q=np.where(np.char.startswith(TAGS,'digit') | np.char.startswith(TAGS,'hand'))[0]
V[q,0]-=np.sign(V[q,0])*5.5*smooth((V[q,2]-366)/80)
# Nail plates sit flush in arched beds
def postcheck():
    active=set(i for p,*_ in F for i in p)
    print('unused',len(V)-len(active))
postcheck()
# fair the back of the neck across the head opening
V=model['V']
ids=allids(['skin','face'])
p=V[ids]
lap=ids[(p[:,2]<95)&(p[:,1]>-41)&(np.abs(p[:,0])<61)]
nb=defaultdict(set)
for f,*_ in F:
    for a,b in zip(f,f[1:]+f[:1]):nb[a].add(b);nb[b].add(a)
lap=[i for i in lap if nb[i]]
for _ in range(5):V[lap]=mix(V[lap],np.array([np.mean(V[list(nb[i])],axis=0) for i in lap]),.35)
# slight round over the heels and leg muscles; ankle fold
ids=allids(['skin'])
p=V[ids];X,Y,Z=p.T
V[ids,1]-=1.45*np.sin((Z-610)*.61)*gauss((Z-621)/17)
# small rolls at back of upper arm
# restore the raised look of the scar on the left pec
ids=allids(['skin'])
p=V[ids];X,Y,Z=p.T
V[ids,1]+=1.6*gauss((X+62+(Z-152)*.91)/3)*gauss((Z-152)/13)*smooth((-Y-40)/24)

# tuck base of hips under ragged panels
ids=allids(['skin'])
p=V[ids];X,Y,Z=p.T
V[ids,1]-=smooth((Y-70)/31)*gauss((Z-359)/35)*13
V[ids,1]+=smooth((-Y-65)/26)*gauss((Z-380)/35)*6

# conform each horn nail surface to the local toe/finger pad
tr=V[skin_tri]
tree=cKDTree(tr.mean(1))
for k,gg in enumerate(G):
    if gg['mat']!='nail' or gg['idx'].shape!=(5,5) or G[k-1]['mat']=='nail':continue
    for i,row in enumerate(gg['idx']):
        for j,vi in enumerate(row):
            inner=G[k+1]['idx'][i,j]
            normal=unit(V[vi]-V[inner])
            p=closest(V[vi]);center=V[vi]-normal*(normal@(V[vi]-p))
            ridge=(1-.115*((i-2)**2+(j-2)**2))
            V[vi]=center+normal*(.97+.59*ridge)
            V[inner]=center-normal*1.1
# smoother transition near collar, bring the far ear clear of the flange
for gg in G:
    if gg['mat']=='ear':
        ids=vertids(gg);V[ids,1]-=3.15*smooth((np.abs(V[ids,0]-4)-38)/9)
# widen the outer two gores over the knees, where stance is widest
ids=allids(['cloth'])
x,y,z=V[ids].T
V[ids,0]+=np.sign(x)*smooth((np.abs(x)-100)/37)*smooth((z-353)/115)*7.4
# settle the top of the skirts inside the belt
ids=allids(['skin']);x,y,z=V[ids].T
V[ids,1]-=smooth((y-89)/16)*gauss((z-348)/26)*6.3

