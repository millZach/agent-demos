
for f in ('face','hair','body','arms','hands','boots','trim'):
    if os.path.exists(f+'.py'):exec(compile(open(f+'.py').read(),f+'.py','exec'))
exec(open('relax.py').read())
print(parts,sum(parts.values()),len(patches))
# Generate a tightly packed set of charts with measured meridional and circumferential lengths
N=2048
def distances(v,k):
    D=np.linalg.norm(np.diff(v,axis=k),axis=-1)
    a=np.mean(D,axis=1-k)*.76+np.max(D,axis=1-k)*.24
    return np.concatenate(([0],a.clip(min=a.mean()*.25).cumsum()))
for p in patches:
    p['u']=distances(p['v'],1)
    p['t']=distances(p['v'],0)
def pack(scale):
    free=[[0,0,N,N]]
    for p in patches:
        w,h=[max(5,ceil(p[a][-1]*p['den']*scale)) for a in ['u','t']]
        p['size']=(w,h)
    for p in sorted(patches,key=lambda p:-max(p['size'])):
        w,h=p['size'];w+=10;h+=10
        fit=[(min(a-w,b-h),max(a-w,b-h),i) for i,(x,y,a,b) in enumerate(free) if a>=w and b>=h]
        if not fit:return False
        x,y,a,b=free.pop(min(fit)[2])
        p['xy']=x+5,y+5
        if a-w>b-h:free.extend([[x+w,y,a-w,b],[x,y+h,w,b-h]])
        else:free.extend([[x+w,y,a-w,h],[x,y+h,a,b-h]])
    return True
scale=min(1.46,sqrt(N*N/sum((p['u'][-1]*p['den']+10)*(p['t'][-1]*p['den']+10) for p in patches)))
while not pack(scale):scale*=.97
print('scale',scale,'usage',sum(np.prod(p['size']) for p in patches)/N**2)
with open('work/model.bin','wb') as f:pickle.dump((N,bones,patches),f)

