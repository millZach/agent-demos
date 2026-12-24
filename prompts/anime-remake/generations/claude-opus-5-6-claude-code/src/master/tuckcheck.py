"""tuckcheck.py : where do the tucked beads and the red tassel come out of the robe? All pictures, after chains.py. 5 s: cd master && python3 tuckcheck.py"""
import sys, numpy as np, multiprocessing
sys.path.insert(0,'/root/work/anime/master'); sys.argv=['chains.py']
import chains as C
K=C.K; Z,bi=C.Z,C.bi; A=dict(np.load(C.R+'share/anim_master.npz')); dn=[str(x) for x in A['dnames']]; D=A['D'].astype('f8')
B=C.LINK['dyn_beads_00'][:12]+sorted((b for b in bi if b.startswith('dyn_beadtassel_00_')),key=lambda b:int(b.rsplit('_',1)[1]))
def pts(f):
    par=C.W[f,C.n_[str(Z['dp'][bi[B[0]]])]]; pb=None; at=K.skin(C.J,C.JG,f)[0]; P={}
    for b in B:
        Rb=Z['dm'][bi[b]].astype('f8'); M=par@Rb@C.qm(D[f:f+1,dn.index(b)])[0]@Rb.T
        if pb: at=at+par@(Z['dh'][bi[b]]-Z['dh'][bi[pb]])
        P[b]=(at.copy(), at+M@(Z['dt'][bi[b]]-Z['dh'][bi[b]])); par=M; pb=b
    return np.array([P[B[i]][1] for i in (8,9,10,11,12,13,14,15)])
def g(f):
    x=pts(f); q,n,row=C.sheet(C.cache['robe'][f][:26*118],26,118,False)
    d=((x[:,None]-q[None])**2).sum(-1); i=d.argmin(1); return ((x-q[i])*n[i]).sum(1)*(np.sqrt(d.min(1))<.35)
if __name__=='__main__':
    with multiprocessing.get_context('fork').Pool(32) as p: E=np.array(p.map(g,range(985),chunksize=8))
    w=np.where(E[:,3:].max(1)>.015)[0]; print('tassel or lowest bead outside the robe:'); a=None; R=[]
    for i in w:
        if R and i<=R[-1][1]+2: R[-1][1]=i
        else: R.append([i,i])
    print(', '.join(f'{a}-{b} ({E[a:b+1,3:].max():.2f})' for a,b in R) or 'never')
