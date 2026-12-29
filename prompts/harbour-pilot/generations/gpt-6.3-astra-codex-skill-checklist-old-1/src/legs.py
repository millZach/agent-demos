cat='Oilskins'
def trousers(u,v):
    x=281+(u-.5)*39+16*v
    t=410+227*v
    p=sample(x,t)
    p=grade(p,[39,39,48],1.17)
    fold=sin(81*v+3.4*sin(10*u+4*v)+2.2*cos(23*u+14*v))*G((v-.80)/.14)
    return p+ch(6.8*fold+4.4*fold**3+1.3*noise(u,35,64)+grain(u,1.9)+1.7*sin(183*u+311*v)+1.47*sin(412*u-284*v)+.34*seam(u*264-7,v*327))
tile('denim',(328,490),trousers,.85,0,.67)
def bootpaint(u,v):
    x=557+46*u+6*v
    p=sample(x,657+142*v)
    p=grade(p,[52,47,43],.78)
    return p+ch(6*grain(u)+noise(u,26,20)*2.1+noise(u,45,72)*1.1+np.maximum(noise(u,126,64)-1.76,0)*59)
tile('boot',(324,254),bootpaint,.57,0,.5)
def cuffboot(u,v):
    return bootpaint(u,v)+ch(.9*seam(v*40-4,182*u)+.9*seam(v*40-36,182*u))
tile('topline',(258,92),cuffboot,.52,0,.41)
flat('rubber',[39,34,30],.8);flat('soledge',[79,67,53],.59)
flat('bootpiping',[86,73,61],.59)
flat('bootstitch',[141,117,84],.71)
# Trouser body, cut from a single waist ring into the fork
inseamStart=len(meshes[cat]['pts'])
lower=a([(334,0,-1,63,38),(351,0,-1,65,41),(365,0,-1,69,43),(381,0,-1,72,43),(397,0,-1,74,40)])
pants=loft(lower,24,pi/2,.91)
patch(pants,'denim',leg,True,caps=[0],uv=linearuv(25,[.02,.05,.10,.15,.19]))
for s in (-1,1):
    lr=control(s)
    # Shared crotch seam and front fly, ease through thigh and knee.
    rows=[
    (335,32,1,32,39),(352,33,0,33,43),(366,34,-1,34,44),(385,35,-2,35,45),(401,36,-2,36,46),
    (417,37,-2,37,46),(440,40,-3,38,45),(470,44,-3,38,43),(500,48,-5,37,41),
    (522,50,-6,37,40),(537,52,-7,37,40),(550,52,-7,36,40),(562,54,-8,35,40),
    (574,54,-6,36,42),(582,55,-6,39,43),(591,57,-5,37,42),(598,59,-4,36,42),
    (608,60,-3,34,40),(617,61,-1,37,42),(626,63,0,37,42),(635,64,0,35,39),
    (641,65,1,32,36),(648,66,2,30,35),(655,67,3,26,30),(664,68,4,24,28),(676,68,5,22,25)]
    n=18
    P=loft(rows,n,pi/2)
    angle=2*pi*np.arange(n)/n+pi/2
    for i,(t,x,y,w,d) in enumerate(rows):
        if i<6:
            X=P[i,:,0];Y=P[i,:,1]
            # lift the inseam inside the top block
            f=1-smooth((t-366)/55)
            P[i,:,0]=mix(X,np.maximum(0,X-11),f)
            P[i,:,1]=mix(Y,y-np.sign(cos(angle))*d*(1-sat((X-6)/71)**2)**.42*np.minimum(1,abs(cos(angle))*1.82),f)
        f=smooth((t-500)/80)*smooth((674-t)/26)
        phase=(t*.245+cos(angle+1.32)*2.72+.95*sin(3*angle-.054*t)+.9*s)
        b=(2.45*sin(phase)+.91*sin(t*.39+3*angle+s))*f+.92*sin(5*angle+t*.042+s)
        P[i,:,0]+=b*sin(angle)
        P[i,:,1]-=b*cos(angle)
        P[i,:,2]+=f*(6.25*cos(angle-.79)*sin(t*.044+s)+1.89*sin(3*angle-t*.067))+.76*sin(3*angle+s)
    P[:,:,0]*=s
    ring=pants[-1]
    if s<0:
        ring=ring[(12-np.arange(24))%24]
    fork=np.concatenate([ring[:7],np.stack([np.zeros(5),np.linspace(39,-41,7)[1:-1],397+21*sin(pi*seq(7)[1:-1])],-1),ring[18:]],axis=0)
    P[4]=fork
    P[5]=(P[5]*.6+P[4]*.4)
    P[5,7:12,2]=P[4,7:12,2]+9
    P[5,9,0]=s*1.8
    patch(P[4:],'denim',leg,True,caps=[-1],flip=s<0,uv=linearuv(n+1,(a(rows)[4:,0]-335)/341))
    foot='Foot'+lr;shin='Shin'+lr;toe='Toe'+lr
    def bootW(p,i,j):return blend(chain(p[2],shin,(727,776,foot)),toe,smooth((-p[1]-29)/28)*smooth((p[2]-763)/30))
    def heelpt(x,y,t):
        return np.stack(np.broadcast_arrays(s*(70+x-.088*(y-6)),y,t),-1)
    theta=2*pi*np.arange(20)/20+pi/2
    def footring(z,w,fore,aft,b=.92):
        x=w*np.sign(sin(theta))*abs(sin(theta))**b
        y=(aft+fore)/2-(aft-fore)*.5*np.sign(cos(theta))*abs(cos(theta))**b
        x*=1-.043*smooth((y+16)/34)
        return heelpt(x,y,z)
    rows=[(659,26,-24,37),(675,29,-26,41),(690,28.7,-25,40),(713,26,-21,37),(734,22,-17,34),
          (748,21,-16,33),(757,20,-19,34),(765,20.8,-22,35),(770,20,-27,36),
          (776,21,-33,36),(781,22,-40,37),(786,23.1,-50,38),(790,24.5,-63,38),
          (793,25.6,-73,38),(798,26,-76,39),(805,26,-77,39),(809,26,-77,39)]
    Q=[]
    for i,(z,w,fore,aft) in enumerate(rows):
        R=footring(z,w,fore,aft,.96-.22*smooth((z-774)/25))
        c=G((z-769)/21)
        R[:,2]+=c*2*sin(2*theta+z*.14)
        R[:,0]+=c*cos(4*theta+z*.48)*1.11
        R[:,1]+=c*cos(3*theta+z*.47)*1.09
        Q.append(R)
    Q=a(Q)
    patch(Q,'boot',bootW,True,flip=s<0,caps=[0],uv=linearuv(21,(a(rows)[:,0]-659)/150))
    # Warm leather facing, double piping, counter and toe cap
    C=a([footring(z,w,fore,aft) for z,w,fore,aft in [
        (665,25,-21,35),(655,28,-27,40),(654,31,-30,43),(657,32,-31,44),
        (663,32,-31,44),(684,32,-30,43),(689,31.5,-30,43),(691,30,-28,42),(690,27,-26,40)]])
    patch(C,'topline',shin,True,flip=s<0)
    for k in [2,6]:tube(C[k],.84,'bootpiping',shin,4,True,vec=[0,0,1])
    tube(Q[1:,0],.74,'bootpiping',bootW,4)
    tube(Q[3:,10],.66,'bootpiping',bootW,4)
    for outer in (-1,1):
        tab=[]
        for k,j in [(5,15),(5,16),(6,17),(7,17),(8,17),(9,17),(10,17),(11,18),(12,19),(13,0),(14,1),(16,2)]:
            p=Q[k,j].copy()
            if outer<0:p=Q[k,(10-j)%20].copy()
            p+=unit(p-[s*70,4,p[2]])*.49
            tab.append(p)
        tube(spline(tab,17),.83,'bootpiping',bootW,5)
    # Cap stitching follows last's curvature.
    toepts=[]
    for j in range(10,21):
        k=int(round(12+4*abs((j-15)/5)**1.66))
        toepts.append(Q[k,j%20])
    tube(spline(toepts,18),.9,'bootpiping',bootW,5)
    # Welt and shallow arch. Sculpted rubber heel and tread bars.
    sole=[]
    for z,w,fore,aft in [(805,25.5,-76,38),(806,27.4,-78,40),(809,27.5,-78.5,40),(811,27.6,-78.5,40),(817.6,27,-78,40),(819,26.5,-77.6,39.7)]:
        R=footring(z,w,fore,aft,.74)
        R[:,2]-=(3.9*G((R[:,1]+8)/20)+2.4*G((R[:,1]+80)/19))*smooth((z-805)/9)
        sole.append(R)
    patch(sole,lambda i,j:'soledge' if i<=1 else 'rubber',bootW,True,flip=s<0,caps=[-1],capmat='rubber')
    tube(sole[2],.61,'bootpiping',bootW,4,True,vec=[0,0,1])
    for zz,yy,w,ll in [(821.84,15.7,17.7,15.32),(821.9,-26.5,21,5.7),(822,-40,21.5,5.2),(822,-53,19.25,5.2),(821.7,-65,12.4,4.8)]:
        a1=rectpath(np.array([0,yy,zz-7.54]),[1,0,0],[0,1,0],w,ll,3)[::2]
        Q0=heelpt(*a1.T);Q1=Q0+[0,0,7.54]
        patch([Q0,Q1],'rubber',bootW,True,flip=s<0,caps=True)
weld(inseamStart)
tube([[7,-44.7,362],[7,-44,374],[6,-43,382],[4,-42.8,389],[-1,-42,391]],.97,'rubber',leg,5)
