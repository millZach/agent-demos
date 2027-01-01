"""fc30_maps.py WHO...: folds that deepen with the laugh, painted by code in the kit's picture coordinates -> lib/fc30_<who>_fold.exr (B: brow, G: eyes, R: nose to mouth), in millimetres; and sampling data for hairs -> lib/fc30_<who>_hair.npz"""
import os; os.environ["OPENCV_IO_ENABLE_OPENEXR"]="1"
import sys,cv2,OpenEXR,numpy as np,scipy.sparse as sp; from scipy.spatial import cKDTree; L="/root/collie/lib/"
sm=lambda x:np.clip(x,0,1)**2*(3-2*np.clip(x,0,1))
def raster(q,uvq,val,N):
    """values of the points spread over the picture; q quads (points), uvq their picture places"""
    out=np.zeros((N,N,val.shape[1]),np.float32); hit=np.zeros((N,N),bool); T=np.concatenate([q[:,[0,1,2]],q[:,[0,2,3]]]); U=np.concatenate([uvq[:,[0,1,2]],uvq[:,[0,2,3]]])*N
    for t,u in zip(T,U):
        x0,y0=np.floor(u.min(0)-.5).astype(int).clip(0,N-1); x1,y1=np.ceil(u.max(0)+.5).astype(int).clip(0,N-1); X,Y=np.meshgrid(np.arange(x0,x1+1)+.5,np.arange(y0,y1+1)+.5); a,b,c=u; d=(b[0]-a[0])*(c[1]-a[1])-(c[0]-a[0])*(b[1]-a[1])
        if abs(d)<1e-9: continue
        w1=((X-a[0])*(c[1]-a[1])-(c[0]-a[0])*(Y-a[1]))/d; w2=((b[0]-a[0])*(Y-a[1])-(X-a[0])*(b[1]-a[1]))/d; m=(w1>-.02)&(w2>-.02)&(w1+w2<1.02); o=out[y0:y1+1,x0:x1+1]; o[m]=(val[t[0]]*(1-w1-w2)[...,None]+val[t[1]]*w1[...,None]+val[t[2]]*w2[...,None])[m]; hit[y0:y1+1,x0:x1+1]|=m
    return out,hit
def curve(P,n=60):
    P=np.array(P,float); t=np.linspace(0,len(P)-1,n); i=np.clip(t.astype(int),0,len(P)-2); f=(t-i)[:,None]; Q=np.concatenate([[2*P[0]-P[1]],P,[2*P[-1]-P[-2]]]); a,p,q,d=Q[i],Q[i+1],Q[i+2],Q[i+3]; return .5*(2*p+(q-a)*f+(2*a-5*p+4*q-d)*f**2+(3*p-a-3*q+d)*f**3)
WIPE={"woman":[((.040,-.046),(.92,.30),.026,.0075,.34)],"man":[((-.022,-.050),(-.92,.42),.040,.0095,.62)]}          # start (x,z), direction, length, half width, strength
# where mud was thrown: place (x,z), direction, wide spots in mm, how many of 1 to 3 mm, how many finer, dried 0 .. wet 1 from-to, streaks (direction, length mm)
THROW={"woman":[((.047,-.012),(.50,.86),(6.4,5.0,4.2),19,36,(.65,1.),[((.92,-.12),15.),((.75,.60),9.)]),((-.004,-.003),(-.45,.89),(4.6,3.4),8,16,(.55,1.),[((-.30,.95),8.)]),((-.047,-.054),(-.62,.78),(6.8,5.2,4.2),20,34,(.35,.95),[((-.35,.94),14.)])],
 "man":[((-.040,-.020),(-.42,.90),(7.0,5.6,4.4),24,44,(.65,1.),[((-.85,.35),19.),((-.55,.83),11.)]),((-.030,-.064),(-.80,.60),(6.4,4.8,4.0),17,30,(.30,.85),[((-.93,.36),17.)]),((.030,-.060),(.72,.69),(5.6,4.4),12,22,(.1,.6),[]),((.009,.003),(.35,.94),(5.0,4.0),11,20,(.5,1.),[]),((-.027,.079),(-.5,.86),(4.0,),3,6,(0.,.3),[])]}
FRZ=.092          # height at which his strands come out from under the helmet (they start hidden)
STRAY={"woman":26,"man":52}
def clean(who,x,lm):
    """her skin round the mouth, on the upper lip and the chin is wiped clean: 0 there, 1 elsewhere"""
    if who!="woman": return np.ones(len(x))
    mx=(lm[48][0]+lm[54][0])/2; mz=(lm[51][2]+lm[57][2])/2; d=np.hypot((x[:,0]-mx)/.040,(x[:,2]-(mz-.012))/np.where(x[:,2]>mz-.012,.031,.042)); return sm((d-1.)/.16)
def vnormal(D):
    v=D["v"]; ix=D["skin_ix"]; st=np.concatenate([[0],np.cumsum(D["skin_lt"])[:-1]]); f=D["skin_lt"]==4; q=ix[D["skin_q"][st[f][:,None]+np.arange(4)]]; n=np.cross(v[q[:,2]]-v[q[:,0]],v[q[:,3]]-v[q[:,1]]); o=np.zeros_like(v)
    for k in range(4): np.add.at(o,q[:,k],n)
    o/=np.linalg.norm(o,axis=1)[:,None]+1e-12; return o*np.sign((o[P_nose]*[0,1,0]).sum())
P_nose=None
def place(who,x,lip,n,lm):
    """how much mud lands here: thrown up from below in front, more on what faces it; nothing behind the lens, little on the lips; in clouds, more on one side"""
    r=np.random.default_rng(41 if who=="woman" else 67); sd=1 if who=="woman" else -1; d=np.array([.22*sd,.80,-.50]); d/=np.linalg.norm(d); l=np.clip(n@d,0,1)**1.2; ez=(lm[36][2]+lm[45][2])/2; z=x[:,2]; ch,mo,no_=lm[8][2],lm[57][2],lm[33][2]; h=np.interp(z,[ch-.035,ch-.008,ch+.004,mo,no_,no_+.022,ez-.020,ez+.028,ez+.034,ez+.07],[.05,.35,1.,.85,.85,1.,.8,.0,.75,.55]); G=np.load(L+"hd30_%s_partsf.npz"%who)["lens_v"].reshape(2,160,30,3)[1].reshape(-1,3); dd=cKDTree(G[:,[0,2]]).query(x[:,[0,2]])[0]; h=np.where((dd<.0022)&(x[:,1]>.03)&(np.abs(x[:,0])>.009),0,h); c=x[r.choice(len(x),14,p=(l*h+1e-6)/(l*h+1e-6).sum())]; g=.30+sum(r.uniform(.4,1.5)*np.exp(-((x-q)**2).sum(1)/r.uniform(.008,.016)**2) for q in c); return l*h*g*np.where(lip>.0035,0,np.where(lip>-.001,.30,1.))*(x[:,1]>.0)
def paint(who,N=2048):
    D=np.load(L+"fc30_%s.npz"%who); v=D["v"]; lm=D["lm"]; global P_nose; P_nose=int(np.argmin(np.linalg.norm(v[:9409]-lm[30],axis=1))); ix=D["skin_ix"]; st=np.concatenate([[0],np.cumsum(D["skin_lt"])[:-1]]); f=(D["skin_mi"]==0)&(D["skin_lt"]==4); q=ix[D["skin_q"][st[f][:,None]+np.arange(4)]]; u=D["skin_uv"][st[f][:,None]+np.arange(4)]; pos,hit=raster(q,u,v,N); P=pos[hit]; Vf=v[:9409]; T=cKDTree(Vf[:,[0,2]][Vf[:,1]>.03]); Vs=Vf[Vf[:,1]>.03]; r=np.random.default_rng(5 if who=="woman" else 9); R=np.zeros((len(P),3),np.float32)
    def line(ch,pts,depth,w,bulge=.55,side=None,off=2.6,ends=(.18,.3),brk=0.):
        """a fold along points (x, z) on the skin; side: direction in which the skin bulges"""
        c=curve(pts,90); c=c+np.stack([np.interp(np.linspace(0,1,90),np.linspace(0,1,9),r.normal(0,.0004,9)) for _ in (0,1)],1); y=Vs[T.query(c)[1],1]; C=np.stack([c[:,0],y,c[:,1]],1); near=np.flatnonzero((np.abs(P-C.mean(0))<np.ptp(C,0)/2+.02).all(1)); d,i=cKDTree(C).query(P[near]); g=np.gradient(c,axis=0); n=np.stack([-g[:,1],g[:,0]],1); n/=np.linalg.norm(n,axis=1)[:,None]+1e-9; m=side if side is not None else np.array([0,1.]); n*=np.sign((n*m).sum(1)+1e-9)[:,None]; sg=((P[near][:,[0,2]]-c[i])*n[i]).sum(1); t=i/89.; a=sm(t/ends[0])*sm((1-t)/ends[1])*(d<.03)*(1-brk*np.interp(t,np.linspace(0,1,11),r.random(11))); R[near,ch]+=a*depth*(-np.exp(-(d/w)**2)+bulge*np.exp(-((sg-off*w)/(1.7*w))**2)*(np.abs(d-np.abs(sg))<w*2))
    nose=lm[30]
    for s,(W,M,E,Ei) in {1:(lm[31],lm[48],lm[36],lm[39]),-1:(lm[35],lm[54],lm[45],lm[42])}.items():
        X=lambda *p:[(a*1.,b*1.) for a,b in p]; o=np.array([s,0.]); jit=lambda:r.normal(0,.0008); k=(1.2 if s==1 else .75) if who=='man' else (.8 if s==1 else 1.15)
        line(0,X((W[0]+s*.0045,W[2]+.010),(W[0]+s*.011,W[2]+.001),(M[0]+s*.0065,M[2]+.0165),(M[0]+s*.0108,M[2]+.005),(M[0]+s*.0112,M[2]-.003)),(1.0 if who=='man' else 1.10)*k,.0012 if who=='man' else .0017,.50,o,ends=(.22,.5),brk=.45 if who=='man' else .15)
        line(0,X((M[0]+s*.0035,M[2]+.006),(M[0]+s*.0068,M[2]-.001),(M[0]+s*.0062,M[2]-.011)),.75*k,.0010,.5,o); line(0,X((M[0]+s*.0105,M[2]-.014),(M[0]+s*.0125,M[2]-.024),(M[0]+s*.0095,M[2]-.035)),(.55 if who=="man" else .25)*k,.0017,.5,o)
        line(0,X((M[0]+s*.019,M[2]+.015),(M[0]+s*.0225,M[2]+.002),(M[0]+s*.0205,M[2]-.012)),.26*k,.0019,.6,o); line(0,X((M[0]+s*.0275,M[2]+.010),(M[0]+s*.0295,M[2]-.002),(M[0]+s*.0275,M[2]-.012)),.12*k,.0020,.6,o)
        for a,l,dp in ((.55,.013,.30),(.12,.017,.42),(-.30,.018,.40),(-.70,.015,.28)): e0=np.array([E[0]+s*.0045,E[2]-.001]); dr=np.array([s*np.cos(a),np.sin(a)]); line(1,[e0+dr*.001,e0+dr*l*.5+[0,.0006*np.sign(a)],e0+dr*l+[0,-.0012]],dp*k,.0007,.45,np.array([0,1.]),2.4)
        c=(E+Ei)/2
        for dz,dp,w in ((-.0125,.30,.0008),(-.0175,.26,.0010),(-.024,.16,.0012)): line(1,X((Ei[0]+s*.002,Ei[2]+dz*.75),(c[0],c[2]+dz*1.15),(E[0]+s*.001,E[2]+dz*.85)),dp,w,.5,np.array([0,-1.]))
    ez=(lm[36][2]+lm[45][2])/2
    for h,wd,dp in ((.036,.030,.30),(.046,.037,.36),(.057,.034,.28)): line(2,[(x*wd,ez+h+.0025*np.cos(x*3)+r.normal(0,.0008)) for x in np.linspace(-1,1,7)],dp,.0010,.4,np.array([0,1.]))
    cz=lm[8]; line(0,[(x*.013,(lm[57][2]*.62+cz[2]*.38)-.003*(1-x*x)+.001) for x in np.linspace(-1,1,5)],.35,.0016,.3,np.array([0,-1.]))
    o=np.zeros((N,N,3),np.float32); o[hit]=R; miss=~hit; k=np.ones((3,3));
    o=cv2.GaussianBlur(o,(0,0),1.0)[::-1]; OpenEXR.File({"compression":OpenEXR.ZIP_COMPRESSION,"type":OpenEXR.scanlineimage},{"RGB":np.ascontiguousarray(o.astype(np.float16))}).write(L+"fc30_%s_fold.tmp.exr"%who); os.replace(L+"fc30_%s_fold.tmp.exr"%who,L+"fc30_%s_fold.exr"%who); cv2.imwrite("/root/collie/raw/fc30_fold_%s.png"%who,(128+100*o[...,::-1]).clip(0,255).astype(np.uint8)); print(who,"folds mm",o.min((0,1)),o.max((0,1)))
    if who=="man":          # two short creases next to the corners of the mouth, not alike on both sides
        for s,M,q in ((1,lm[48],1.),(-1,lm[54],.7)): line(0,[(M[0]+s*.0150,M[2]+.0085),(M[0]+s*.0172,M[2]+.0015),(M[0]+s*.0168,M[2]-.0050)],.60*q,.0008,.5,np.array([s,0.])); line(0,[(M[0]+s*.0195,M[2]+.0045),(M[0]+s*.0212,M[2]-.0020),(M[0]+s*.0203,M[2]-.0080)],.42*q,.0008,.5,np.array([s,0.]))
    # mud in the skin map: R a mist of fine dots, G what a wet glove wiped over the face and a thin film low down.  The raised lumps are made in mud()
    lip=D["a_lip"]; w=place(who,Vf,D["a_lip"][:9409],vnormal(D)[:9409],lm); w/=w.sum(); mud=np.zeros(len(P),np.float32); T3=cKDTree(P); nz=lambda g:(lambda q:(q/q.std())[hit])(cv2.GaussianBlur(r.normal(0,1,(N,N)).astype(np.float32),(0,0),g)); no,no2,no3=nz(3.),nz(9.),nz(45.); Q_=[]
    for (x,z),(qx,qz),big,nm,nf,wt,sk in THROW[who]: q=np.array([qx,qz])/np.hypot(qx,qz); m=int(nf*2.6); al=r.exponential(.0095,m)-.003; ac=r.normal(0,1,m)*(.0022+.28*np.abs(al)); Q_.append(np.stack([x+q[0]*al-q[1]*ac,z+q[1]*al+q[0]*ac],1))
    Q_=np.concatenate(Q_); d_,k_=T.query(Q_); pts=np.stack([Q_[:,0],Vs[k_,1],Q_[:,1]],1); w1=place(who,pts,0*pts[:,0]-.01,np.tile([0,.8,-.5],(len(pts),1)),lm)*clean(who,pts,lm); pts=pts[(w1>.02)&(d_<.004)]; rad=np.exp(r.normal(np.log(.00026),.42,len(pts))).clip(.00014,.0007); ii=T3.query(pts)[1]
    for c0,ra in zip(P[ii],rad): i=T3.query_ball_point(c0,ra*2+.0002); d=np.linalg.norm(P[i]-c0,axis=1); mud[i]=np.maximum(mud[i],sm((ra*(1+.25*no[i])-d)/(ra*.5)+.3)*r.uniform(.5,1.))
    lo_=np.clip((lm[33][2]+.012-P[:,2])/.05,0,1); film=(0. if who=="woman" else 1.)*(.02+.07*lo_)*np.clip(.5+.55*no3+.2*no2,0,1)*(P[:,1]>lm[4][1]-.03)
    for (x,z),(qx,qz),l,wd,k in WIPE[who]:
        c0=Vs[T.query([x,z])[1]]; q=np.array([qx,qz])/np.hypot(qx,qz); i=np.flatnonzero((np.linalg.norm(P-c0,axis=1)<l*1.25)&(P[:,1]>lm[4][1]-.03)); e=P[i]-c0; al=(e[:,0]*q[0]+e[:,2]*q[1])/l; ac=(-e[:,0]*q[1]+e[:,2]*q[0])/wd+.22*al**2; pr=np.convolve(r.random(90)**1.3,[.15,.35,.35,.15],"valid")*1.35; bk=np.interp(al*22+3*ac,np.arange(-8,40),r.random(48)); st_=np.interp(ac+.015*no2[i],np.linspace(-1.2,1.2,len(pr)),pr); film[i]=np.maximum(film[i],sm((al-.13*ac**2+.07*no3[i]+.03*no2[i])/.34+.10)*np.clip(1.05-al,0,1)**.8*sm((1.04-np.abs(ac)+.10*no3[i]+.06*no2[i])/.75)*np.clip(st_*(1.15+1.0*bk)+.14*no[i]+.10,0,1)*k)
    m2=np.zeros((N,N,3),np.float32); m2[hit]=np.stack([0*mud,film,mud],1); cv2.imwrite(L+"fc30_%s_dirt.tmp.png"%who,(255*cv2.GaussianBlur(m2,(0,0),.7)[::-1]).clip(0,255).astype(np.uint8)); os.replace(L+"fc30_%s_dirt.tmp.png"%who,L+"fc30_%s_dirt.png"%who)
# ---------------------------------------------------------------- where hairs stand: places on the smooth surface as mixes of the kit's points
def cc(nv,faces):
    """one step of Catmull-Clark: sparse matrix and the new quads"""
    lt=np.array([len(f) for f in faces]); nf=len(faces); lv=np.concatenate(faces); fi=np.repeat(np.arange(nf),lt); Fp=sp.csr_matrix((1/lt[fi],(fi,lv)),(nf,nv)); nx=np.concatenate([np.roll(f,-1) for f in faces]); a,b=np.minimum(lv,nx),np.maximum(lv,nx); key=a.astype(np.int64)*nv+b; uq,inv=np.unique(key,return_inverse=True); ne=len(uq); ea,eb=uq//nv,uq%nv; cnt=np.bincount(inv,minlength=ne); I=np.arange(ne); Mid=sp.csr_matrix((np.full(2*ne,.5),(np.r_[I,I],np.r_[ea,eb])),(ne,nv)); EF=sp.csr_matrix((np.ones(len(inv)),(inv,fi)),(ne,nf)); inn=(cnt==2).astype(float); Ep=sp.diags(inn)@(.5*Mid+.25*(EF@Fp))+sp.diags(1-inn)@Mid
    bd=cnt!=2; bv=np.zeros(nv,bool); bv[ea[bd]]=bv[eb[bd]]=True; val=np.bincount(np.r_[ea,eb],minlength=nv).astype(float); val[val==0]=1; VF=sp.csr_matrix((np.ones(len(lv)),(lv,fi)),(nv,nf)); nfv=np.bincount(lv,minlength=nv).astype(float); nfv[nfv==0]=1; VE=sp.csr_matrix((np.ones(2*ne),(np.r_[ea,eb],np.r_[I,I])),(nv,ne)); Id=sp.identity(nv,format="csr"); Vi=sp.diags(1/val)@(sp.diags(1/nfv)@VF@Fp+2*sp.diags(1/val)@VE@Mid)+sp.diags((val-3)/val)@Id
    Bm=sp.csr_matrix((np.ones(2*bd.sum()),(np.r_[ea[bd],eb[bd]],np.r_[I[bd],I[bd]])),(nv,ne)); nb=np.asarray(Bm.sum(1)).ravel(); nb[nb==0]=1; Vb=.75*Id+.25*(sp.diags(1/nb)@Bm@(2*Mid)-Id); Vb=.5*Id+.5*(sp.diags(1/nb)@Bm@Mid); Vp=sp.diags((~bv).astype(float))@Vi+sp.diags(bv.astype(float))@Vb; S=sp.vstack([Vp,Fp,Ep]).tocsr()
    pv=np.concatenate([np.roll(np.arange(s,s+n),1) for s,n in zip(np.r_[0,np.cumsum(lt)[:-1]],lt)]); Q=np.stack([lv,nv+nf+inv,nv+fi,nv+nf+inv[pv]],1); return S,Q
def dome(rr,ra,el,h,al,fl,lift,K=12):
    """outline, elongation and height of every lump in its own tangent plane: middle point and three rings"""
    n=len(ra); th=np.arange(K)/K*2*np.pi; k=np.arange(1,5); ir=1+.17*(rr.normal(0,1,(n,4))[:,:,None]*np.cos(k[None,:,None]*th[None,None]+rr.uniform(0,6.28,(n,4))[:,:,None])/np.sqrt(k)[None,:,None]).sum(1); l=np.zeros((n,1+3*K,3)); H=np.minimum(h*ra,.0011)
    l[:,0,2]=lift+H*rr.uniform(.8,1.1,n)
    for a,(f,g) in enumerate(((.45,.92),(.82,.55),(1.05,-.35))):
        rh=ra[:,None]*f*(1+(ir-1)*min(1,f+.15)); u,w=rh*np.cos(th)*np.sqrt(el)[:,None],rh*np.sin(th)/np.sqrt(el)[:,None]; s=slice(1+a*K,1+(a+1)*K); l[:,s,0]=al[:,:1]*u-al[:,1:]*w; l[:,s,1]=al[:,1:]*u+al[:,:1]*w; l[:,s,2]=(lift+H[:,None]*g*rr.uniform(.75,1.2,(n,K))) if g>0 else -.00016
    l[...,2]*=fl[:,None]; return l
def hairs(who):
    D=np.load(L+"fc30_%s.npz"%who); v=D["v"]; ix=D["skin_ix"]; st=np.concatenate([[0],np.cumsum(D["skin_lt"])]); lt=D["skin_lt"]; q=D["skin_q"]; fs=[q[st[i]:st[i+1]] for i in np.flatnonzero(D["skin_mi"]<2)]; S1,Q1=cc(len(ix),fs); S2,Q2=cc(S1.shape[0],list(Q1)); S=(S2@S1).tocsr(); X=S@v[ix]; r=np.random.default_rng(3 if who=="woman" else 4); g=lambda n:S@D["a_"+n][ix]; lm=D["lm"]; O=dict(ix=ix); c=X[Q2].mean(1); d1,d2=X[Q2[:,2]]-X[Q2[:,0]],X[Q2[:,3]]-X[Q2[:,1]]; nn=np.cross(d1,d2); ar=np.linalg.norm(nn,axis=1)/2; nn/=2*ar[:,None]+1e-15; ok=np.ones(len(Q2),bool); lip=g("lip"); out=g("hairy")
    def put(name,dens,n,dirf,length,lay,rad,seg=4,wave=0.):
        w=dens[Q2].mean(1).clip(0)*ar; w/=w.sum(); i=r.choice(len(Q2),n,p=w); a,b=r.random((2,n)); M=0; W=[(1-a)*(1-b),a*(1-b),a*b,(1-a)*b]; I=np.arange(n)
        for c_ in range(4): M=M+sp.csr_matrix((W[c_],(I,Q2[i,c_])),(n,S.shape[0]))
        M=(M@S).tocsr(); j=Q2[i]; e1=sp.csr_matrix((np.r_[np.ones(n),-np.ones(n)],(np.r_[I,I],np.r_[j[:,1],j[:,0]])),(n,S.shape[0]))@S; e2=sp.csr_matrix((np.r_[np.ones(n),-np.ones(n)],(np.r_[I,I],np.r_[j[:,3],j[:,0]])),(n,S.shape[0]))@S; p=M@v[ix]; A=e1@v[ix]; B=e2@v[ix]; N=np.cross(A,B); N/=np.linalg.norm(N,axis=1)[:,None]; t1=A/np.linalg.norm(A,axis=1)[:,None]; t2=np.cross(N,t1); d=dirf(p); d=d-(d*N).sum(1)[:,None]*N; d/=np.linalg.norm(d,axis=1)[:,None]+1e-9; d=d+r.normal(0,.28,(n,3)); d-=(d*N).sum(1)[:,None]*N; d/=np.linalg.norm(d,axis=1)[:,None]; l=length(p,n); u=np.linspace(0,1,seg); ly=lay*(1+r.normal(0,.35,n)).clip(.3,2); lo=np.zeros((n,seg,3)); al=np.stack([(d*t1).sum(1),(d*t2).sum(1)],1)
        up=(np.sin(ly)[:,None]*u-.30*u**2*np.sin(ly)[:,None])*l[:,None]; fw=np.cos(ly)[:,None]*u*l[:,None]; cr=wave*l[:,None]*(u**2)*r.normal(0,1,n)[:,None]; lo[...,0]=al[:,:1]*fw-al[:,1:]*cr; lo[...,1]=al[:,1:]*fw+al[:,:1]*cr; lo[...,2]=up-.00015*(u==0)
        F=sp.vstack([M,e1,e2]).tocsr(); F.sum_duplicates(); O.update({name+"_d":F.data.astype(np.float32),name+"_i":F.indices.astype(np.int32),name+"_p":F.indptr.astype(np.int64),name+"_l":lo.astype(np.float32),name+"_r":(rad*r.uniform(.75,1.2,n)).astype(np.float32)}); print(who,name,n,"places per root %.0f"%(F.nnz/n/3))
    down=lambda p:np.stack([p[:,0]*1.2,-.25-0*p[:,0],-1.+0*p[:,0]],1)
    # brows
    bw=np.zeros(len(X)); bl=[]
    for s,k in ((1,range(17,22)),(-1,range(22,27))):
        c=curve(lm[list(k)],60); d,i=cKDTree(c).query(X); t=i/59.; t=t if s==1 else 1-t; th=np.interp(t,[0,.3,.75,1],[.0014,.0030,.0044,.0046]); th=th*(1. if who=="man" else .72); bw+=np.exp(-(d/th)**4)*np.interp(t,[0,.15,.8,1],[.35,.9,1,.7]); bl.append(c)
    def bdir(p): s=np.sign(p[:,0]); inner=np.clip((np.abs(p[:,0])-.010)/.018,0,1); return np.stack([s*(.35+.65*inner),-.2*inner,.95-1.05*inner],1)
    put("brow",bw,900 if who=="man" else 620,bdir,lambda p,n:r.uniform(.006,.010,n)*(1. if who=="man" else .85),.30,.000032 if who=="man" else .000024,6,.12)
    if who=="man": be=g("beard"); z=X[:,2]; ck=np.clip((z-lm[48][2])/.03,0,1); put("beard",be**1.5*(1-.80*ck),19000,down,lambda p,n:r.uniform(.0004,.0013,n),.62,.000030,3,.1)
    if who=="man": mo=np.exp(-((X[:,0]/.024)**2+((z-lm[51][2]-.006)/.006)**2))+.9*np.exp(-((X[:,0]/.019)**2+((z-lm[8][2]-.012)/.014)**2)); put("beard2",be*np.clip(mo,0,1)*(X[:,1]>.05),1300,down,lambda p,n:r.uniform(.0008,.0019,n),.60,.000042,4,.12)
    vel=np.clip(1-out*2,0,1)*(lip<-.004)*(X[:,1]>-.005)*(np.clip(1-g("beard")*.7,0,1) if who=="man" else 1)*np.clip((np.abs(X[:,0])-.02)/.03,.15,1)*(1-g("neck")*.6); put("vellus",vel,14000,down,lambda p,n:r.uniform(.0010,.0028,n),.45,.0000075,4,.2)
    if who=="woman": te=np.exp(-((np.abs(X[:,0])-.066)/.008)**2-((X[:,1]-.030)/.014)**2-((X[:,2]-lm[36][2]-.004)/.02)**2)*(1-g("ear")); put("temple",te,240,lambda p:np.stack([0*p[:,0],-1+0*p[:,0],-.6+0*p[:,0]],1),lambda p,n:r.uniform(.008,.022,n),.25,.000018,8,.35)
    if who=="man":
        rf=np.random.default_rng(77); c=X[Q2].mean(1); fq=np.flatnonzero((c[:,1]>.03)&(c[:,2]>lm[36][2]+.01)); T2=cKDTree(c[fq][:,[0,2]]); P_=[]; R_=[]
        LK_=[(-.053,.030,70,.50,.0026),(-.046,.021,45,.75,.0016),(-.036,.034,150,.62,.0040),(-.029,.018,30,.30,.0012),(-.021,.031,95,.80,.0030),(-.006,.037,170,.55,.0046),(.000,.020,35,.95,.0014),(.013,.024,60,.70,.0022),(.021,.036,130,.42,.0036),(.027,.017,25,-.35,.0012),(.036,.029,110,.60,.0034),(.047,.033,90,.35,.0030)]
        LK_+=[(x_,rf.uniform(.014,.036),1,rf.uniform(-.3,1.1),.0004) for x_ in rf.uniform(-.055,.052,90)]          # single hairs between the locks
        for lx,ln_,nh,sw,wd_ in LK_:
            bend_=rf.uniform(-.6,.6); tips=rf.normal(0,1,3)*wd_*.75; tl=rf.uniform(.72,1.05,3)          # every lock ends in two or three points of different length
            for h in range(nh):
                u=np.linspace(0,1,9); w_=rf.integers(3); l=ln_*tl[w_]*rf.uniform(.86,1.04); x0=wd_*rf.normal()*1.1; x=lx+x0+(tips[w_]+.12*x0+.0003*rf.normal()-x0)*np.minimum(1,u*1.05)**.8+sw*ln_*u**1.7+.0024*bend_*np.sin(u*4.2)+rf.normal(0,.0007)*u; z=FRZ-l*u*(1-.10*abs(sw)*u); d,k=T2.query(np.stack([x,z],1),k=6); wg=1/(d+4e-4)**2; y=(c[fq][k][...,1]*wg).sum(1)/wg.sum(1); nn_=(nn[fq][k]*wg[...,None]).sum(1); nn_/=np.linalg.norm(nn_,axis=1)[:,None]; nn_*=np.sign(nn_[:,1:2]); P_.append(np.stack([x,y,z],1)+nn_*(.00045+rf.uniform(0,.0011)+.0012*(1-u)[:,None]**2)); R_.append(rf.uniform(.000032,.000050))
        P_=np.array(P_).reshape(-1,1,3); n=len(P_); j=Q2[fq[T2.query(P_[:,0][:,[0,2]])[1]]]; I=np.arange(n); M=sum(sp.csr_matrix((np.full(n,.25),(I,j[:,k])),(n,S.shape[0])) for k in range(4)); one=np.r_[np.ones(n),-np.ones(n)]; F=(sp.vstack([M,sp.csr_matrix((one,(np.r_[I,I],np.r_[j[:,1],j[:,0]])),(n,S.shape[0])),sp.csr_matrix((one,(np.r_[I,I],np.r_[j[:,3],j[:,0]])),(n,S.shape[0]))]).tocsr()@S).tocsr(); F.sum_duplicates(); q=F@v[ix]; A,B=q[n:2*n],q[2*n:]; Nn=np.cross(A,B); Nn/=np.linalg.norm(Nn,axis=1)[:,None]; t1=A/np.linalg.norm(A,axis=1)[:,None]; t2=np.cross(Nn,t1); e=P_-q[:n][:,None]; O.update(fringe_d=F.data.astype(np.float32),fringe_i=F.indices.astype(np.int32),fringe_p=F.indptr.astype(np.int64),fringe_l=np.stack([(e*t[:,None]).sum(2) for t in (t1,t2,Nn)],2).astype(np.float32),fringe_r=np.array(R_,np.float32)); O["fringe_s"]=9; print("fringe strands",n//9)
    # ---- thrown mud as raised lumps: single spots, bursts with fine drops around them, drawn-out splashes
    c=X[Q2].mean(1); w=who=="woman"; rr=np.random.default_rng(31 if w else 58); global P_nose; P_nose=int(np.argmin(np.linalg.norm(v[:9409]-lm[30],axis=1))); N_=nn*np.sign((nn[np.argmin(np.linalg.norm(c-lm[30],axis=1))]*[0,1,0]).sum()); de=place(who,c,lip[Q2].mean(1),N_,lm)*np.clip(1-2*out[Q2].mean(1),0,1); pw=de*ar; pw/=pw.sum(); Tq=cKDTree(c); PT=[]; C0=np.array([0,lm[8][1],lm[8][2]-.05])
    def away(p): q=p-C0; q[1]=0; q=q/np.linalg.norm(q)+rr.normal(0,.35,3)*[1,0,1]; return q/np.linalg.norm(q)
    def add(p,ra,el,q,wet,h): PT.append((*p,ra,el,*q,wet,h))
    fr=np.flatnonzero(c[:,1]>0); T2=cKDTree(c[fr][:,[0,2]]); at=lambda x,z: c[fr[T2.query([x,z])[1]]]; cz=clean(who,c,lm); pw=pw*(cz>.5); pw=pw*(np.abs(c[:,0])>.026 if w else 1); pw/=pw.sum()
    for (x,z),(qx,qz),big,nm,nf,wt,sk in THROW[who]:
        q=np.array([qx,0,qz])/np.hypot(qx,qz); pe=np.array([-q[2],0,q[0]]); W=lambda: rr.uniform(*wt)
        for m,dd in enumerate(big):          # a wide splat: two or three lumps that ran together
            e=q*(0 if m==0 else m*rr.uniform(.007,.011))+pe*(0 if m==0 else rr.normal(0,.003)); ra=dd*.0005; h=W(); add(at(x+e[0],z+e[2]),ra*.86,rr.uniform(1.05,1.35),q,h,.24)
            for _ in range(rr.integers(2,4)): f=rr.normal(0,1,2); f/=np.linalg.norm(f); add(at(x+e[0]+f[0]*ra*.75,z+e[2]+f[1]*ra*.75),ra*rr.uniform(.35,.6),rr.uniform(1,1.5),q,h,.3)
        for n_,lo2,hi2,l2 in ((nm,.0006,.0017,.0125),(nf,.00022,.0006,.0170)):
            for _ in range(n_): al=rr.exponential(l2)+.0015-(.004 if rr.random()<.25 else 0); e=q*al+pe*rr.normal(0,1)*(.0026+.40*abs(al)); g=at(x+e[0],z+e[2]); add(g,np.exp(rr.uniform(np.log(lo2),np.log(hi2))),1.15+min(abs(al)/.012,1)*rr.uniform(.2,1.1),q+pe*rr.normal(0,.15),W(),rr.uniform(.25,.42))
        for (sx,sz),ln_ in sk:          # a streak: starts thick, thins out, breaks into drops
            q2=np.array([sx,0,sz])/np.hypot(sx,sz); m=int(ln_/1.15); p0=np.array([x,0,z])+q2*.0035; h=W(); al=0
            for k in range(m): u=k/m; ra=.00095*(1-.70*u)*rr.uniform(.75,1.2); g=p0+q2*al+np.array([-q2[2],0,q2[0]])*.0016*np.sin(2.2*u+x*90); add(at(g[0],g[2]),ra,1.9,q2,h,.32); al+=ra*rr.uniform(1.5,2.0)*(1 if u<.6 else rr.uniform(1.2,2.2))
    for i in rr.choice(len(c),STRAY[who],p=pw): add(c[i],float(np.exp(rr.normal(np.log(.00055),.50)).clip(.00022,.0016)),rr.uniform(1,1.5),away(c[i]),rr.random()**1.5,rr.uniform(.25,.45))
    PT=np.array(PT); i=Tq.query(PT[:,:3])[1]; good=(np.linalg.norm(PT[:,:3]-c[i],axis=1)<.004)&(de[i]>0)&(cz[i]>.5); PT,i=PT[good],i[good]; n=len(PT); a,b=rr.random((2,n)); W=[(1-a)*(1-b),a*(1-b),a*b,(1-a)*b]; I=np.arange(n); M=sum(sp.csr_matrix((W[k],(I,Q2[i,k])),(n,S.shape[0])) for k in range(4)); j=Q2[i]; one=np.r_[np.ones(n),-np.ones(n)]; e1=sp.csr_matrix((one,(np.r_[I,I],np.r_[j[:,1],j[:,0]])),(n,S.shape[0])); e2=sp.csr_matrix((one,(np.r_[I,I],np.r_[j[:,3],j[:,0]])),(n,S.shape[0])); F=(sp.vstack([M,e1,e2]).tocsr()@S).tocsr(); F.sum_duplicates(); q=F@v[ix]; A,B=q[n:2*n],q[2*n:]; Nn=np.cross(A,B); Nn/=np.linalg.norm(Nn,axis=1)[:,None]; t1=A/np.linalg.norm(A,axis=1)[:,None]; t2=np.cross(Nn,t1); d=PT[:,5:8]; fl=np.sign((Nn*N_[i]).sum(1)); al=np.stack([(d*t1).sum(1),(d*t2).sum(1)],1); al/=np.linalg.norm(al,axis=1)[:,None]+1e-9
    O.update(mud_d=F.data.astype(np.float32),mud_i=F.indices.astype(np.int32),mud_p=F.indptr.astype(np.int64),mud_l=dome(rr,PT[:,3],PT[:,4],PT[:,9],al,fl,.00010).astype(np.float32),mud_w=PT[:,8].astype(np.float32)); ra=PT[:,3]*2e3; print(who,"lumps of mud",n,"wider than 2 mm:",int((ra>2).sum()),"than 4 mm:",int((ra>4).sum()),"normal sign",fl.mean())
    # ---- on the glasses
    G=np.load(L+"hd30_%s_partsf.npz"%who)["lens_v"].reshape(2,160,30,3).astype(float); m=44; gc=rr.integers(0,3,m); ga,gb=(np.array([118,40,75]),np.array([8,14,20])) if w else (np.array([36,110,140]),np.array([9,16,7])); a=np.clip(ga[gc]+rr.normal(0,1,m)*rr.choice([4,13],m),3,156).astype(int); b=np.clip(gb[gc]+rr.normal(0,1,m)*rr.choice([2.5,6],m),1,28).astype(int); g0=G[0,a,b]; gn=G[0]-G[1]; gn=gn[a,b]/np.linalg.norm(gn[a,b],axis=1)[:,None]; t1=np.cross([0,0,1.],gn); t1/=np.linalg.norm(t1,axis=1)[:,None]; t2=np.cross(gn,t1); ra=np.exp(rr.normal(np.log(.00050),.55,m)).clip(.0002,.0024); th=rr.uniform(.3,2.8,m); l=dome(rr,ra,rr.uniform(1,1.8,m),rr.uniform(.2,.4,m),np.stack([np.cos(th),np.sin(th)],1),np.ones(m),0.); O.update(gmud_v=(g0[:,None]+l[...,:1]*t1[:,None]+l[...,1:2]*t2[:,None]+l[...,2:]*gn[:,None]).astype(np.float32),gmud_w=(rr.random(m)**.8).astype(np.float32))
    np.savez(L+"fc30_%s_hair.tmp.npz"%who,**O); os.replace(L+"fc30_%s_hair.tmp.npz"%who,L+"fc30_%s_hair.npz"%who)
if __name__=="__main__":
    for w in sys.argv[1:] or ("woman","man"): paint(w); hairs(w)
