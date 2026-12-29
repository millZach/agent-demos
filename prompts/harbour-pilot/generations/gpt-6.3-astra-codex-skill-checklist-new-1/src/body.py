group='03 • Oilskin'
# the coat hangs from the shoulders, opens at front and has a vent at the back
#       h, opening, breast depth, breadth, widest point, back
coatdata=[
(122,27,539,32,566,594),(132,31,532,49,570,603),(141,33,527,67,572,608),
(151,34,522,74,574,612),(165,35,517,76,575,615),(183,36,512,77,576,617),
(205,38,510,75,574,616),(229,40,512,72,574,612),(252,42,516,73,575,611),
(278,46,518,77,574,614),(299,50,518,81,574,619),(317,53,517,86,575,622),
(343,57,515,93,575,627),(366,62,513,99,575,631),(400,68,511,105,574,635),
(448,74,510,113,573,641),(464,76,510,116,573,642),(505,81,509,122,574,646),
(551,86,508,130,574,651),(583,90,507,136,575,654),(603,92,506,139,575,657),(610,93,506,140,575,658)]
def coatpt(h,t,s):
    a,b,c,d,e=row(h,coatdata)
    # from throat to central welt
    vent=9*ip(h,457,608)
    if t<.5:
        ang=pi*t
        x=a+(c-a)*sin(ang)
        y=b+(d-b)*(1-cos(ang))**.75
        x+=.8*ga(t,.093)*sin(.06*h+s)
    else:
        ang=pi*(t-.5);x=vent+(c-vent)*cos(ang);y=d+(e+4*sm(h,140,180)*sm(h,391,318)-d)*sin(ang)**.79
        y+=1.1*ga(t-.994,.005)-.83*ga(t-1,.003)
    fold=(1.5+ip(h,319,512)*1.64)*(sin(27*t+h*.015+s*.71)+.64*cos(45*t-h*.017+s*.4)+.32*sin(61*t+h*.03))
    fold*=sm(t,0,.105)*sm(t,1,.9)*sm(h,120,185)
    if h<328:fold+=1.84*sin(.085*h+18*t+s)*ga(h-263,53)
    x+=fold*sin(t*pi);y-=fold*cos(t*pi)
    h+=sm(h,516,610)*(-10*sin(pi*t)**1.25+6*t+1.1*sin(9*t+s))
    return V([x,y,h])
def coatweights(x,y,h):
    t=LR(1 if x>0 else -1)
    if h<307:
        return mix(torso(x,y,h),'Clavicle'+t,sm(abs(x),33,72)*sm(h,217,148)*.77)
    back=mix('TailBack.L','TailBack.R',sm(x,30,-30)*sm(h,610,459)) if x>0 else mix('TailBack.R','TailBack.L',sm(-x,30,-30)*sm(h,610,459))
    return mix('Pelvis',mix('TailFront'+t,back,sm(y,530,610)),sm(h,307,421))
ts=[0,.012,.031,.064,.105,.15,.205,.27,.34,.42,.5,.564,.627,.685,.74,.792,.839,.885,.93,.967,.987,.997,1.]
hs=[r[0] for r in coatdata[:-1]]+[607,610]
for s in (1,-1):
    side=LR(s)
    def coatline(h,t):
        return coatpt(h,t,s)
    aa=V([[coatline(h,t) for t in ts] for h in hs])
    grid('Duster',reflect(aa,s),'coat',coatweights,flip=s<0,den=1.22,meta=s)
    # hem and turned edge, leather facing on the inside
    A=aa.copy()
    A[:,:,0]-=np.sin(pi*V(ts))*2.6
    A[:,:,1]+=np.cos(pi*V(ts))*2.6
    A[-1,:,2]-=.5
    edge=aa[:,0,:]
    grid('Front turn',reflect(np.stack([A[:,0,:],edge+[-1.05,1.84,0],edge+[-1,.65,0],edge],1),s),'edging',coatweights,flip=s<0,den=1.65)
    grid('Skirt return',reflect([aa[-1],aa[-1]+[0,0,1.2],A[-1]+[0,0,1.2],A[-1]],s),'edging',coatweights,flip=s<0,den=1.15)
    grid('Storm vent',reflect(np.stack([aa[16:,-1],A[16:,-1]],1),s),'edging',coatweights,flip=s<0,den=1.25)
    grid('Inside',reflect(A,s),'lining',coatweights,flip=s>0,den=.55,meta=s)
    # folded lapel, outer notch and collar
    lapel=V([[(31,521,146),(36,520,149),(42,520,152),(48,522,155),(54,524,158)],
        [(33,516,151),(40,515,155),(50,516,160),(59,518,165),(68,521,170)],
        [(35,511,164),(42,510,167),(50,511,171),(59,514,174),(67,518,177)],
        [(37,506,183),(43,505,185),(49,506,187),(55,509,190),(61,513,192)],
        [(38,505,204),(42,504,205),(46,505,206),(49,507,207),(52,509,208)],
        [(40,508,223),(42,508,223),(43,509,224),(45,509,224),(46,510,225)],
        [(41.5,514,239),(41.7,514,239),(42,514,239),(42.3,514,239),(42.55,514,239)]])
    collar=V([[(0,599,124),(15,594,124),(26,583,122),(31,568,122),(31,551,123),(32,538,130),(33,527,135),(33,520,145)],
        [(0,604,126),(18,599,124),(29,587,122),(34,570,123),(35,554,125),(37,539,130),(38,525,137),(38,516,144)],
        [(0,607,129),(22,605,127),(36,593,125),(41,574,124),(43,556,124),(46,540,131),(48,527,140),(49,517,148)],
        [(0,608,131),(26,607,131),(42,598,130),(48,579,127),(51,560,130),(55,545,137),(59,534,146),(61,525,154)],
        [(0,606,135),(28,605,135),(46,598,134),(53,583,131),(57,564,133),(62,547,141),(66,535,151),(70,528,160)]],float)
    for name,r,inv,tex,fac in [('Revers',lapel,False,'lapel',[1,4,0]),('Storm collar',collar,True,'collar',[-1.4,1.1,3])]:
        grid(name,reflect(r,s),tex,coatweights,flip=inv^(s<0),den=2.65)
        low=r+fac
        if tex=='collar':low[:,0,0]=0
        grid(name,reflect(low,s),'collarBack',coatweights,flip=inv^(s>0))
        for z,edge in enumerate([r[:,0],r[-1],r[:,-1],r[0]]):
            grid(name,reflect([edge,edge+fac],s),'edging',coatweights,flip=inv^(s<0)^(z>1),den=1.5)
        path=np.vstack((r[1],r[2:,-1])) if tex=='lapel' else np.vstack((r[-1,:],r[-2::-1,-1]))
        tube(name+' piping',path,.79,5,'edging',coatweights,orient=(0,1,0),s=s,den=1.4)
    # three domed, die-stamped brass buttons
    for i,(h,xc) in enumerate([(244,57),(311,67),(393,81)]):
        p=coatline(h,.13)
        p[0]=xc
        p[1]=np.interp(h,hs,[np.interp(xc,z[:11,0],z[:11,1]) for z in aa])-4
        normal=unit(V([.38,-1,0]))
        ax=unit(V([1,.38,0]))
        rings=[]
        for rad,dep in [(0,-5),(7.7,-5),(9,0),(9.3,2.7),(8.6,3.6),(7.1,3.5),(6.55,2.8),(5.9,3.9),(3,5.1),(0,5.4)]:
            rings.append([p+rad*(ax*sin(t)+V([0,0,-1])*cos(t))+normal*dep for t in angles(14)])
        grid('Brass button',reflect(rings,s),'button',coatweights(*reflect(p,s)),flip=s<0,den=2.1,meta=(s,i))
# a single inner storm flap sits immediately inside the vent
flap=[]
for h in [449,464,505,551,583,603,607]:
    z=coatpt(h,1,1)
    flap.append([[q,z[1]-10-4.5*sm(h,449,600)-1.36*(q/20)**2,z[2]-2.3] for q in (21,14,7,0,-7,-14,-21)])
grid('Vent facing',flap,'vent',mix('TailBack.L','TailBack.R',.5),den=.98)
group='04 • Guernsey'
def jersey(i,t,x,y,h):
    amt=sm(h,153,200)*sm(h,370,353)
    r=(sin(26*t+1.31*sin(h*.074))*.76+.66*sin(31*t-h*.052)+.62*cos(14*t+h*.08))*amt
    return x+sin(t)*r-6*sin(t)*sm(y,524,575),y-cos(t)*r-8*sm(y,564,611)-6.8*sm(h,308,350)*sm(y,566,522),h+.85*amt*sin(8*t+.03*h)
def sweaterwt(x,y,h):
    if h<310:return torso(x,y,h)
    return mix('Pelvis','Thigh'+LR(1 if x>0 else -1),.48*sm(h,320,364)*sm(y,559,523)*sm(abs(x),0,26))
lathe('Cable knit',[(117,0,565,20,25),(126,0,564,29,32),(137,0,565,44,38),(151,0,566,59,43),(170,0,566,66,48),(190,0,565,68,52),(214,0,565,69,52),(234,0,566,65,49),(255,0,567,64,46),(271,0,568,64,46),(277,0,568,64,46),(284,0,568,60,44),(302,0,568,60,44),(311,0,568,63,47),(322,0,567,66,47),(339,0,567,70,49),(343,0,567,71,51),(348,0,568,71,51),(362,0,568,73,50),(366,0,568,72,49),(366,0,568,67,44)],36,'knit',sweaterwt,offset=pi,fn=jersey,den=1.84,expo=.88)
def collarh(i,t,x,y,h):return x+1.5*sin(t),y-4.4*max(cos(t),0)-sm(h,113,138)*4,h+10*cos(t)-1.95*abs(sin(t))+.5*sin(8*t)
lathe('Roll neck',[(113,0,561,20,23),(106,0,561,21,25),(105,0,561,24,27),(107,0,561,26,30),(111,0,561,27,31),(118,0,562,26,30),(133,0,563,28,32),(139,0,563,28,34),(142,0,564,31,34)],32,'roll',lambda x,y,h:mix('Chest','Neck',sm(h,145,107)*.61),offset=pi,fn=collarh,den=3.5)
# wide belt
lathe('Hide belt',[(281,0,565,61,42),(281,0,568,66,49),(283,0,568,67,50),(286,0,568,67,50),(303,0,568,67,50),(306,0,568,67,50),(308,0,568,66,49),(308,0,568,61,45)],24,'belt','Pelvis',fn=lambda i,t,x,y,h:(x-7*sin(t)*sm(y,527,575),y-10*sm(y,566,611),h),expo=.86,offset=pi,den=1.55)

