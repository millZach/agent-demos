"""fc30_make.py WHO...: the chosen faces -> lib/fc30_<who>.npz"""
import numpy as np, sys, os; sys.path.insert(0,"/root/collie/work"); import fc30_fit as FT; from fc30_fit import *
MT=K["mt"]; MATS=[str(m) for m in K["mats"]]; VT,LU=K["vt"],K["lu"]; sm=lambda x:np.clip(x,0,1)**2*(3-2*np.clip(x,0,1))
def polydist(p,poly):
    """signed distance to a closed line, inside positive"""
    a=np.asarray(poly); b=np.roll(a,-1,0); d=np.full(len(p),1e9); ins=np.zeros(len(p),bool)
    for q,r in zip(a,b):
        e=r-q; t=np.clip(((p-q)@e)/(e@e+1e-15),0,1); d=np.minimum(d,np.linalg.norm(p-q-t[:,None]*e,axis=1)); c=((q[1]>p[:,1])!=(r[1]>p[:,1])); x=(r[0]-q[0])*(p[:,1]-q[1])/(r[1]-q[1]+1e-15)+q[0]; ins^=c&(p[:,0]<x)
    return np.where(ins,d,-d)
TEETH=[(17039,17229),(17230,17415),(17416,17606),(17607,17729),(17730,17894),(17895,17990),(17991,18066),(18067,18142),(18143,18218),(18219,18294),(18295,18390),(18391,18555),(18556,18678),(18679,18869),(18870,19055),(19056,19246),(19247,19425),(19426,19601),(19602,19813),(19814,19951),(19952,20078),(20079,20168),(20169,20262),(20263,20348),(20349,20434),(20435,20528),(20529,20618),(20619,20745),(20746,20883),(20884,21095),(21096,21271),(21272,21450)]
def close_teeth(v,who):
    """the kit's teeth stand apart and end round: here neighbours touch along their crowns, edges are nearly flat, with the small faults of a natural row.  Only the crown (8 mm) is measured, not the root"""
    r=np.random.default_rng(21 if who=="woman" else 22); G=[]; hs=np.linspace(.0002,.0092,16)
    crown=lambda i:(lambda x,sg:x[(x[:,2]*sg-(x[:,2]*sg).min())<.0075])(v[TEETH[i][0]:TEETH[i][1]+1],1 if i<16 else -1); C=np.array([mid(crown(i)) for i in range(32)])
    for row in (list(range(0,16)),list(range(16,32))):
        T=[]; Wd=[]
        for n,i in enumerate(row): a,b=C[row[max(n-1,0)]],C[row[min(n+1,15)]]; tg=(b-a)*[1,1,0]; tg/=np.linalg.norm(tg); T.append(tg); u=(crown(i)-C[i])@tg; Wd.append((u.max(),-u.min()))
        for n,i in enumerate(row):
            if not 2<=n<=13: continue
            p,q=TEETH[i]; x=v[p:q+1]; tg=T[n]; nb=np.cross(tg,[0,0,1.]); sg=1 if i<16 else -1; z=x[:,2]*sg; h=z-z.min(); u=(x-C[i])@tg; w0=(Wd[n][0]+Wd[n][1])/2
            sh=[]          # the share of the space to each neighbour
            for m,sd in ((n+1,0),(n-1,1)): d=np.linalg.norm((C[row[m]]-C[i])[:2]); wm=(Wd[m][0]+Wd[m][1])/2; sh.append(d*w0/(w0+wm))
            if 5<=n<=10:          # nearly flat edge
                t=u/w0; bn=np.linspace(-.9,.9,11); e=np.array([h[np.abs(t-c)<.14].min() if (np.abs(t-c)<.14).any() else np.nan for c in bn]); g=np.isfinite(e); e=np.interp(t,bn[g],e[g]); fl=.80 if n in (6,7,8,9) else .30; dz=fl*e*np.clip(1-h/.0065,0,1); x[:,2]-=sg*dz; h=h-dz
            for side,s_ in ((0,1),(1,-1)):          # each side is moved out until it meets the neighbour, from just above the edge to the gum
                m=u*s_>0; pf=np.array([(u*s_)[m&(np.abs(h-c)<.0011)].max() if (m&(np.abs(h-c)<.0011)).any() else np.nan for c in hs]); g=np.isfinite(pf); pf=np.interp(hs,hs[g],pf[g]); want=sh[side]*np.interp(hs,[0,.0009,.0022,.0060,.0092],[.93,.995,1.015,1.01,.93])*(1+(r.normal(0,.008) if who=='man' else 0)); f=np.clip(want/np.maximum(pf,1e-4),.9,1.55); f=np.convolve(np.pad(f,1,mode="edge"),[.25,.5,.25],"valid"); k=1+(np.interp(h,hs,f)-1)*np.clip((.0130-h)/.0035,0,1); x[m]+=((k-1)*u)[m][:,None]*tg; G.append(round(float(f[4]),2))
            an=np.radians(r.normal(0,1.6 if 4<=n<=11 else 0)); du=(x-C[i])@tg; dn=(x-C[i])@nb; x+=(du*(np.cos(an)-1)-dn*np.sin(an))[:,None]*tg+(du*np.sin(an)+dn*(np.cos(an)-1))[:,None]*nb; x+=np.array([0,r.normal(0,.00018),r.normal(0,.00015)]); x[:,2]+=(0 if i>=16 else {4:.0003,5:-.0002,6:.0008,7:.0000,8:.0002,9:.0006,10:-.0001,11:.0005}.get(i,0)*(1 if who=="woman" else 1.15)+(r.normal(0,.00008) if who=="man" else 0)); v[p:q+1]=x
    print(who,"sides of teeth moved out by",min(G),"to",max(G)); return v
def tongue(o,f):
    """one more shape, x_tongue: the tongue comes up and forward behind the lower teeth (the kit keeps it on the floor)"""
    c=np.zeros(len(QA),bool); c[14034:17006]=True; fk=np.flatnonzero(c); L_=np.concatenate([lv[st[i]:st[i]+lt[i]] for i in fk]); U_=np.concatenate([LU[st[i]:st[i]+lt[i]] for i in fk]); u=VT[U_]; top=(u[:,0]>2.475)&(u[:,0]<2.96)&(u[:,1]<.745)&(V0[L_][:,2]>-.052)&(V0[L_][:,1]>.032); i=np.unique(L_[top&(V0[L_][:,0]>-.0205)&(V0[L_][:,0]<.0205)]); un=(u[:,0]<2.265)&(u[:,1]>.095)&(u[:,1]<.415); j=np.unique(L_[un]); d=np.zeros_like(o["v"]); y=V0[:,1]; g=np.clip((y-.034)/.045,0,1)**.8*np.sqrt(np.clip(1-(V0[:,0]/.0245)**2,0,1)); d[i]=np.stack([0*g,.0045*g,.0105*g],1)[i]; h=np.clip((V0[:,2]+.052)/.012,0,1); d[j]=np.maximum(d[j],np.stack([0*g,.0045*g,.0105*g*h],1)[j]); o["e"]=np.concatenate([o["e"],d[None].astype(np.float32)*f["s"]]).astype(np.float32); o["en"]=np.append(o["en"],"x_tongue"); a=np.zeros(len(V0)); a[i]=1; o["a_tongue"]=a.astype(np.float32); print("tongue points",len(i),len(j)); return o
def pack(who,f):
    v=f["v"]; g=lambda n:FIT[who+"_"+n].astype(float); B=np.load(L+"hd30_%s_base.npz"%who); N0=B["neck"]; o={"v":v.astype(np.float32),"e":f["e"].astype(np.float32),"en":np.array(EN),"R":f["R"],"s":f["s"]}
    d,i=cKDTree(B["skin_v"]).query(v[:11248],k=6); w=1/(d+1e-4)**2; t=np.ones(len(v)); t[:11248]=(B["skin_t"][i]*w).sum(1)/w.sum(1)
    for _ in range(12): t[:NS]=t[:NS]+.5*(LAP@t[:NS])
    o["t"]=np.clip(t,0,1).astype(np.float32); rn=np.hypot(v[:,0],v[:,1]-N0[1]); low=v[:,2]<N0[2]-.030;          # nothing may poke through the jacket
    print(who,"neck radius",np.round(rn[(np.abs(v[:,2]-N0[2]-.03)<.006)&(np.arange(len(v))<11248)].max(),3)); fi=np.arange(len(QA)); keep=~((QA>=0)&low[QA]).any(1)
    # faces: skin (face, back, mouth sack, eye sockets), mouth (gums, tongue, teeth), eyes, lashes
    sets=dict(skin=(0,14034),mouth=(14034,21496),eyes=(21496,25018),lash=(25304,26384)); idx=dict(M_Face=0,M_BackHead=1,M_GumsTongue=2,M_Teeth=1,M_ScleraLeft=0,M_ScleraRight=0,M_IrisLeft=1,M_IrisRight=1,M_LacrimalFluid=2,M_EyeLashes=0)
    for p,(a,b) in sets.items():
        fk=fi[a:b][keep[a:b]]; q=QA[fk]; ids=np.unique(q[q>=0]); m=-np.ones(len(v),int); m[ids]=np.arange(len(ids)); lt_=(q>=0).sum(1); lo=np.repeat(st[fk],lt_)+np.concatenate([np.arange(n) for n in lt_]); mi=np.array([idx.get(MATS[x],0) for x in MT[fk]])
        if p=="mouth": mi=np.where(MT[fk]==MATS.index("M_Teeth"),1,0)
        o.update({p+"_ix":ids,p+"_lt":lt_,p+"_q":m[lv[lo]],p+"_uv":VT[LU[lo]].astype(np.float32),p+"_mi":mi})
    if who=="woman": c=v[P68[30]]+[0,-.008,.006]; g_=np.exp(-(((v-c)/[.020,.022,.022])**2).sum(1))*(np.arange(len(v))<14062); v[:,0]-=.11*g_*(v[:,0]-c[0]); o["v"]=v.astype(np.float32)          # a slightly finer nose
    # places on the face, painted on the points
    x=v; A=lambda n,a:o.__setitem__("a_"+n,np.asarray(a,np.float32)); ln=lambda i:v[P68[i]]; er,el=mid(v[eyeR]),mid(v[eyeL]); nose=v[P68[30]]
    gs=lambda c,r,w=1.:w*np.exp(-(((x-np.asarray(c))/np.asarray(r))**2).sum(1)); n=np.arange(len(v)); isf=n<9409
    lip=polydist(UVV,UVV[[P68[i] for i in range(48,60)]]); lip[~isf]=-.1; lip[11248:13294]=.02; mc=(ln(48)+ln(54))/2; hx=np.abs(x[:,0]-mc[0])/(np.abs(ln(48)[0]-ln(54)[0])/2); upl=(x[:,2]>(ln(62)[2]+ln(66)[2])/2)&isf          # the lip line: a bow in the middle, thinning out towards the corners
    lip=np.where((lip>-.05)&(lip<.019),lip+np.where(upl,-.0026*np.exp(-(hx/.10)**2)+.0012*np.exp(-((hx-.24)/.13)**2)-.0052*np.clip((hx-.45)/.55,0,1)**1.3,-.0040*np.clip((hx-.55)/.45,0,1)**1.4),lip); A("lip",lip)
    ck=lambda e,s:np.array([e[0]*1.10+s*.004,e[1]-.010,e[2]*.45+v[P68[48 if s>0 else 54]][2]*.55]); er_=mid(x[EARR]); el_=mid(x[EARL]); chin=ln(8)
    A("cheek",np.clip(gs(ck(er,1),(.026,.036,.024))+gs(ck(el,-1),(.028,.036,.024)),0,1)); A("nose",gs(nose+[0,-.004,.004],(.015,.020,.015))); A("ear",np.clip(gs(er_,(.016,.028,.036),1.3)+gs(el_,(.016,.028,.036),1.3),0,1)*(np.abs(x[:,0])>.055)); A("chin",gs(chin+[.002,0,.013],(.016,.03,.013))); A("brow",sm((x[:,2]-er[2]-.012)/.03))
    A("under",np.clip(gs(er+[.001,.004,-.017],(.016,.03,.006))+gs(el+[-.001,.004,-.017],(.016,.03,.006)),0,1)); no=[ln(i) for i in (31,32,33,34,35)]; lp=(ln(51)+ln(57))/2; dl=np.sqrt((((x-lp)/[.036,.05,.024])**2).sum(1)); A("pale",sm((1.45-dl)/.95)*isf*sm((-lip+.002)/.006)*sm((x[:,1]-(lp[1]-.045))/.02)); sul=ln(57)*.55+ln(8)*.45; al_=[ln(31)+[.0035,-.004,.001],ln(35)+[-.0035,-.004,.001]]
    A("shade",np.clip(gs(sul+[0,0,.004],(.016,.012,.0042),.9)+gs(al_[0],(.0032,.009,.0085))+gs(al_[1],(.0032,.009,.0085))+gs(ln(48)+[.0035,0,-.001],(.0045,.012,.0055),.9)+gs(ln(54)+[-.0035,0,-.001],(.0045,.012,.0055),.9),0,1)); A("nostril",np.clip(gs((no[1]*.7+no[0]*.3)+[0,-.003,.003],(.0045,.007,.0040))+gs((no[3]*.7+no[4]*.3)+[0,-.003,.003],(.0045,.007,.0040)),0,1))
    dh=cKDTree(g("hair_roots")).query(v[:11248],k=5)[0][:,4]; hy=np.zeros(len(v)); hy[:11248]=sm((.0065-dh)/.0035); A("hairy",hy*(1-np.clip(o["a_ear"]*1.6,0,1)))
    A("neck",sm((chin[2]-.004-x[:,2])/.02)*sm((chin[1]-.004-x[:,1])/.02)); A("oily",np.clip(gs(nose+[0,-.004,.014],(.012,.03,.024))+gs([0,nose[1]-.02,er[2]+.035],(.05,.04,.018))+gs(ck(er,1)+[0,.004,.008],(.018,.03,.012),.8)+gs(ck(el,-1)+[0,.004,.008],(.018,.03,.012),.8)+gs(chin+[0,0,.012],(.013,.03,.009),.6),0,1))
    yy,zz=x[:,1],x[:,2]; mr=ln(48); top=np.interp(yy,[er_[1]+.012,mr[1]-.030,mr[1]-.004,mr[1]+.02],[er_[2]+.010,mr[2]+.010,mr[2]+.016,nose[2]-.011]); A("beard",sm((top-zz)/.012)*sm((yy-er_[1]-.016)/.012)*sm((zz-(chin[2]-.040))/.03)*isf*sm((.0015-lip)/.006)); o["lm"]=v[P68]; o=tongue(o,f); v=o["v"]=close_teeth(v.copy(),who).astype(np.float32)
    # darker towards the back of the mouth and towards the corners; every tooth its own tone; gum line
    r=np.random.default_rng(7 if who=="woman" else 8); tn=np.zeros(len(v)); nk=np.zeros(len(v)); lw=np.zeros(len(v)); gp=np.zeros(len(v))
    for i,(p,q) in enumerate(TEETH):
        tn[p:q+1]=1+r.normal(0,.022)-np.interp(abs(i%16-7.5),[1.5,2.5,3.5,5.5,7.5],[0,.14,.28,.50,.64]); z=v[p:q+1,2]; z=(z-z.min())/(np.ptp(z)+1e-9); nk[p:q+1]=z if i<16 else 1-z
        if i>=16: lw[p:q+1]=1
        row=i%16; nb=[mid(v[TEETH[j][0]:TEETH[j][1]+1]) for j in (i-1 if row>0 else i,i+1 if row<15 else i)]; tg=(nb[1]-nb[0])*[1,1,0]; tg/=np.linalg.norm(tg); u=(v[p:q+1]-mid(v[p:q+1]))@tg; cr=z<.62 if i<16 else (1-z)>.38; hw=np.abs(u[cr]).max(); gp[p:q+1]=sm((np.abs(u)/hw-.62)/.34)
    A("tone",tn); A("low",lw); A("gap",gp); A("gumline",nk); front=v[P68[62]][1]; A("deep",sm((front-.004-x[:,1])/.034)); o["rest"]=v.astype(np.float32); o["uvleft"]=UVV[P68[54]][0]>.5; return o
def grown(v,who):
    """a grown face of 25 to 30: longer below the nose (most of it in the chin), narrower jaw, less round cheeks over visible cheekbones, stronger and less turned-up nose, thinner lips"""
    from scipy.interpolate import PchipInterpolator as PI
    w=who=="woman"; ln=lambda i:v[P68[i]].copy(); su,up,lo,ch=[mid(v[[P68[i]]])[2] for i in (33,51,57,8)]; k=1. if w else .45; y=v[:,1]; cy=ln(8)[1]; zs=[ch-.05,ch-.012,ch,(ch+lo)/2,lo,(up+lo)/2,up,su,su+.03,su+.2]; dz=np.array([-9.0,-9.0,-8.8,-4.2,-.6,-1.6,-2.3,-.3,0,0])*.001*k; F=PI(zs,dz); g=sm((y-(cy-.075))/.055); z=np.clip(v[:,2],zs[0],zs[-1]); mv=F(z)*g; under=sm((ch-.006-v[:,2])/.030)*sm((cy-.012-y)/.03); o=v.copy(); o[:,2]+=mv*(1-under)
    s=np.sign(v[:,0]); gs=lambda c,r:np.exp(-(((v-np.asarray(c))/np.asarray(r))**2).sum(1)); n=np.arange(len(v)); sk=(n<14034)|(n>=0)
    wz=sm((lo+.012-v[:,2])/.035)*g*(1-under); o[:,0]*=1-(.115 if w else -.02)*wz
    for S,M,E in ((1,ln(48),ln(36)),(-1,ln(54),ln(45))):
        q=n<9409; c=gs((M[0]+S*.021,M[1]-.012,M[2]+.002),(.015,.030,.019))*q; o+=c[:,None]*np.array([-S*.0030,-.0024,0.])*(1. if w else .5)          # hollow under the cheekbone
        c=gs((E[0]+S*.010,E[1]-.012,E[2]-.031),(.016,.03,.011))*q; o+=c[:,None]*np.array([S*.0020,.0012,.0006])*(1. if w else .6)          # cheekbone
    if w:
        tip=ln(30); br=ln(28); q=n<14062; c=gs(tip+[0,-.004,-.002],(.012,.016,.011))*q; o+=c[:,None]*np.array([0,.0006,-.0021]); c=gs(br,(.008,.02,.016))*q; o+=c[:,None]*np.array([0,.0016,0.]); c=gs(tip+[0,-.012,-.006],(.020,.022,.016))*q; o[:,0]-=.10*c*(o[:,0]-tip[0])
        for i,a in ((51,.0014),(57,.0016)): c=gs(ln(i),(.022,.012,.0075))*(n<14034); o[:,1]-=a*c          # flatter lips
    print(who,"nose base to chin before %.1f now %.1f mm"%((su-ch)*1e3,(o[P68[33]][2]-o[P68[8]][2])*1e3)); return o
def more(o):
    """two more shapes: x_flare widens the nostrils, x_apple lifts the cheeks against the glasses"""
    v=o["v"]; ln=lambda i:v[P68[i]]; n=np.arange(len(v)); a=np.zeros((2,)+v.shape,np.float32); gs=lambda c,r:np.exp(-(((v-np.asarray(c))/np.asarray(r))**2).sum(1))*(n<14034)
    for S,A,M,E in ((1,ln(31),ln(48),ln(36)),(-1,ln(35),ln(54),ln(45))):
        a[0]+=gs(A+[S*.0035,-.003,.003],(.0060,.011,.0085))[:,None]*np.array([S*.0024,.0003,.0008]); c=np.array([(M[0]+E[0])/2+S*.005,(M[1]+E[1])/2+.004,M[2]*.42+E[2]*.58-.006]); a[1]+=gs(c,(.019,.030,.0135))[:,None]*np.array([S*.0010,.0036,.0034])
    o["e"]=np.concatenate([o["e"],a]); o["en"]=np.append(o["en"],["x_flare","x_apple"]); return o
# real faces are uneven: a little of these measured shapes stays in the face at rest
BIAS=dict(woman=dict(mouthLeft=.09,jawLeft=.10,browOuterUp_L=.22,mouthDimple_L=.18,noseSneer_R=.09,eyeSquint_R=.25,mouthFrown_R=.12,cheekPuff_L=.05),man=dict(jawForward=.26,mouthRight=.10,jawRight=.13,browDown_L=.30,browOuterUp_R=.15,mouthDimple_R=.20,noseSneer_L=.10,eyeSquint_L=.25,cheekPuff_R=.06,mouthPress_L=.12))
if __name__=="__main__":
    import json
    ID=json.load(open("/root/collie/work/fc30_id.json"))
    for w in sys.argv[1:] or ("woman","man"): f=fit(w,ID[w]["w"],verbose=True); f["v"]=f["v"]+np.tensordot(np.array(list(BIAS[w].values()),np.float32),f["e"][[EN.index(n) for n in BIAS[w]]],1); f["v"]=grown(f["v"],w); np.savez(L+"fc30_%s.tmp.npz"%w,**more(pack(w,f))); os.replace(L+"fc30_%s.tmp.npz"%w,L+"fc30_%s.npz"%w); print(w,os.path.getsize(L+"fc30_%s.npz"%w)/1e6,"MB")
