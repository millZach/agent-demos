# Bind pose in sheet coordinates, metric transform is applied in studio.py
bone('Root',(0,0,698),(0,-72,698))
bone('Hips',(0,10,408),(0,10,338),'Root')
bone('Spine',(0,10,338),(0,12,244),'Hips')
bone('Chest',(0,12,244),(0,15,123),'Spine')
bone('Neck',(0,15,123),(4,-39,84),'Chest')
bone('Head',(4,-39,84),(4,-55,21),'Neck')
bone('Jaw',(4,-57,72),(4,-108,108),'Head')
bone('Goatee',(4,-111,110),(4,-113,144),'Jaw')
bone('Tassel',(4,-113,144),(4,-114,179),'Goatee')
for s in [-1,1]:
    sd=side(s)
    for name in ['Eye','Lid_Upper','Lid_Lower']:
        p=eyes[sd]-[0,9.5,0]
        bone(name+sd,p,p+[0,-10,{'Eye':0,'Lid_Upper':-3.3,'Lid_Lower':3.3}[name]],'Head')
    bone('Brow'+sd,xyz(s,16,-91,49)+[4,0,0],xyz(s,16,-94,42)+[4,0,0],'Head')
    bone('Clavicle'+sd,xyz(s,34,16,108),xyz(s,139,22,132),'Chest')
    bone('UpperArm'+sd,xyz(s,139,22,132),xyz(s,204,43,235),'Clavicle'+sd)
    bone('Forearm'+sd,xyz(s,204,43,235),xyz(s,249,-6,365),'UpperArm'+sd)
    bone('Hand'+sd,xyz(s,249,-6,365),xyz(s,247,-27,432),'Forearm'+sd)
    for j,n in enumerate(['Index','Middle','Ring','Little','Thumb']):
        t='digit'+str(j)+sd
        a,b=fingerPoints[t];pts=[]
        for k in [0,.405,.702,1]:
            p=mix(a,b,k)+xyz(s,.456,-.89,0)*sin(pi*k)*(1 if j==4 else 5)
            p[0]-=s*5.5*smooth((p[2]-366)/80);pts.append(p)
        for i in range(3):bone(n+str(i+1)+sd,pts[i],pts[i+1],'Hand'+sd if i==0 else n+str(i)+sd)
    bone('Thigh'+sd,xyz(s,82,10,408),xyz(s,110,-6,523),'Hips')
    bone('Shin'+sd,xyz(s,110,-6,523),xyz(s,121,14,639),'Thigh'+sd)
    bone('Foot'+sd,xyz(s,121,14,639),xyz(s,125,-76,674),'Shin'+sd)
    bone('Ball'+sd,xyz(s,125,-76,674),xyz(s,128,-113,684),'Foot'+sd)
    for j in range(4):
        a,b=toePoints['toe'+str(j)+sd]
        bone('Toe'+str(j+1)+sd,a,b,'Ball'+sd)
bone('Mantle',xyz(1,112,21,86),xyz(1,171,21,147),'Clavicle.L')
bone('Guard',xyz(-1,110,-6,523),xyz(-1,114,-65,555),'Shin.R')
# Pivots start at the leather loops. The bow of the keys swivels with the large ring.
for label,p in [('Keys',anchor),('Lantern',hook)]:
    base=p+[0,0,-18 if label=='Keys' else -14]
    bone(label,base,p+[0,0,73],'Hips')
for i,a in enumerate(tau*seq(12)[:-1]):
    p=girth(a,10,-8)
    bone('Hem.%02d'%i,p,kiltpoint(a,491,.2),'Hips')
def on(name):return {name:1}
def blend(a,b,k):
    r=defaultdict(float)
    if isinstance(a,str):a=on(a)
    if isinstance(b,str):b=on(b)
    for name,w in a.items():r[name]+=w*(1-k)
    for name,w in b.items():r[name]+=w*k
    return dict(r)
def fade(a,b,t):return smooth((t-a)/(b-a))
def core(x,y,z):
    return blend(blend('Hips','Spine',fade(352,270,z)),'Chest',fade(276,190,z))
def leg(s,x,y,z):
    sd=side(s);q=abs(x)
    d=z-.022*y-.11*(q-110)
    front=fade(10,-54,y)
    bend=fade(498-12*front,551+14*front,d)
    sock=fade(605,657,z-.24*(y-3))
    return blend(blend(blend('Hips','Thigh'+sd,fade(377,447,z+9*fade(36,122,q))),'Shin'+sd,bend),'Foot'+sd,sock)
def setting(t,p):
    x,y,z=p;a=abs(x);s=1 if x>0 else -1;sd=side(s)
    if t in ('Lantern','Guard','Mantle','Keys'):return on(t)
    if t=='jaw':return on('Jaw')
    if t=='mouth':
        return blend('Head','Jaw',fade(81.8,85.4,z-10*(abs(x-4)/33)**2))
    if t=='head':
        j=fade(81,92,z-9*min(1,(abs(x-4)/33)**2))*fade(-36,-80,y)
        n=.23*fade(-54,-26,y)*fade(43,95,z)
        return blend(blend('Head','Neck',n),'Jaw',j)
    if t=='neck':
        return blend(blend('Chest','Neck',fade(112,48,z)*.87),'Head',.42*fade(-6,-56,y)*fade(142,79,z))
    if t.startswith('ear'):return on('Head')
    if t.startswith('brow'):return on('Brow'+sd)
    if t.startswith('eye'):return on('Eye'+sd)
    if t.startswith('lid'):
        f=z-57.75+.095*(abs(x-4)-18.5)
        r=math.hypot(f,(abs(x-4)-18.5)*.5)
        return blend('Head',('Lid_Upper' if f<0 else 'Lid_Lower')+sd,fade(5.05,2.5,r))
    if t=='beard':
        return blend(blend('Jaw','Goatee',fade(108,131,z)),'Tassel',fade(144,159,z))
    if t=='trunk':
        w=core(x,y,z)
        if z>368:return leg(s,x,y,z)
        w=blend(w,'Neck',fade(100,47,z)*fade(90,25,a)*fade(72,-24,y)*.35)
        return blend(w,'Clavicle'+sd,fade(52,120,a)*fade(240,130,z)*.67)
    if t=='sash':
        return blend(core(x,y,z),'Clavicle.L',fade(185,85,z)*.48)
    if t=='belt':return on('Hips')
    if t=='cloth':
        a=atan2(x/143,-(y-4)/122)%tau
        j=a*12/tau;k=int(j);f=j-k
        b=blend('Hem.%02d'%k,'Hem.%02d'%((k+1)%12),f)
        return blend('Hips',b,fade(girth(a)[2]+6,girth(a)[2]+66,z))
    if t.startswith('leg') or t.startswith('foot'):
        return blend(leg(s,x,y,z),'Ball'+sd,fade(-57,-91,y))
    if t.startswith('toe'):
        return blend('Ball'+sd,'Toe'+str(int(t[3])+1)+sd,fade(-84,-96,y-max(0,abs(x)-110)*.096))
    if t.startswith('arm'):
        d=z+.395*(a-204)+.019*(y-43)
        q=z+.26*(a-246)-.28*y
        lower=blend('Forearm'+sd,'Hand'+sd,fade(348,390,q))
        top=blend('Clavicle'+sd,'UpperArm'+sd,fade(85,153,a*.52+z*.48-20.6))
        return blend(top,lower,fade(205,265,d))
    if t.startswith('hand'):return blend('Forearm'+sd,'Hand'+sd,fade(348,390,z+.26*(a-246)-.28*y))
    if t.startswith('digit'):
        i=int(t[5]);n=['Index','Middle','Ring','Little','Thumb'][i]
        a,b=fingerPoints[t];a=a.copy();b=b.copy();a[0]-=5*s;b[0]-=5*s
        f=np.dot(p-a,b-a)/np.dot(b-a,b-a)
        return blend(blend(blend('Hand'+sd,n+'1'+sd,fade(-.09,.15,f)),n+'2'+sd,fade(.275,.53,f)),n+'3'+sd,fade(.59,.79,f))
    raise ValueError(t)
def weights(model):
    W=[setting(t,p) for t,p in zip(model['tags'],V)]
    # smooth just across the junctions, preserving hard attachments
    def fair(ids,n,fac):
        for _ in range(n):
            repl={}
            for i in ids:
                if not nb[i]:continue
                d=defaultdict(float)
                for j in nb[i]:
                    for k,w in W[j].items():d[k]+=w/len(nb[i])
                repl[i]=blend(W[i],d,fac)
            for i,w in repl.items():W[i]=w
    ids=allids(['skin'])
    fair(ids,3,.53)
    # lock mouth rims to their respective jaw
    face=next(g['idx'] for g in G if g['mat']=='face')
    for r,row in enumerate(face):
        for j in range(-15,16):
            i=row[j%52]
            if 16<=r<=26:
                a=fade(15,10,abs(j))
                W[i]=blend(W[i],('Head' if r<=20 else 'Jaw'),a)
    for g in G:
        ids=vertids(g);mat=g['mat']
        if mat=='mouth' and model['tags'][ids[len(ids)//2]]=='mouth':
            for j,row in enumerate(g['idx'][1:-1]):
                for i in row[1:-1]:W[i]=blend('Head','Jaw',(j+1)/6)
        if mat=='lid':
            for j,row in enumerate(g['idx'][1:]):
                for k,i in enumerate(row[:-1]):
                    sd=side(g['meta']['sd'])
                    lid=('Lid_Upper' if cos(k*pi/12)>0 else 'Lid_Lower')+sd
                    W[i]=blend('Head',lid,[.42,.86,1,1,.87][j]*fade(.03,.52,abs(cos(k*pi/12))))
        if mat=='leather' and np.mean(V[ids,2])>420:
            # Bind knee straps by local skin interpolation
            center=tr.mean(1);kt=cKDTree(center)
            for i in ids:
                q=skin_tri[kt.query(V[i],k=3)[1]].ravel()
                dd=np.linalg.norm(V[q]-V[i],axis=1)
                ww=(dd+1)**-2;ww/=ww.sum()
                result=defaultdict(float)
                for a,w in zip(q,ww):
                    for name,val in W[a].items():result[name]+=val*w
                W[i]=result
        if mat=='nail':
            a=ids[len(ids)//2];t=model['tags'][a];sd=t[-2:]
            if t.startswith('digit'):name=['Index','Middle','Ring','Little','Thumb'][int(t[5])]+'3'+sd
            else:name='Toe'+str(int(t[3])+1)+sd
            for i in ids:W[i]=on(name)
        if mat in ['wart','spot','chest']:
            p=V[ids].mean(0);j=np.argmin(np.linalg.norm(tr.mean(1)-p,axis=1))
            indexes=skin_tri[j]
            w=blend(blend(W[indexes[0]],W[indexes[1]],.5),W[indexes[2]],1/3)
            for i in ids:W[i]=w
    result=[]
    for w in W:
        out=sorted(((k,float(v)) for k,v in w.items() if v>.0001),key=lambda p:-p[1])[:4];s=sum(q[1] for q in out)
        assert s>.001
        result.append({k:v/s for k,v in out})
    return result
