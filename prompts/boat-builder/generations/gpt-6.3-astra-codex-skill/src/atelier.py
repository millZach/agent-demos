"""Cut the workwear on a single atlas, with relief from height fields at texel resolution."""
exec(open('paint.py').read().split("if __name__")[0])
from math import floor
import sys
TILES={
'canvas':(1360,644,'wax'),'bib':(448,356,'wax'),'pocket':(288,242,'wax'),
'red':(862,398,'linen'),'sleeve':(488,316,'linen'),'cuff':(540,114,'linen'),'collar':(480,104,'linen'),'fly':(50,165,'linen'),
'denim':(568,616,'denim'),'boot':(561,358,'hide'),'cap':(294,170,'hide'),'welt':(650,72,'sole'),'tread':(192,380,'sole'),'lace':(80,156,'lace'),'quarters':(340,244,'hide'),
'strap':(78,894,'strap'),'belt':(1050,83,'belt'),'frog':(132,342,'pouch'),'pouch':(264,234,'pouch'),'edge':(90,194,'pouch'),
'wood':(232,390,'ash'),'block':(234,190,'block'),'end':(144,144,'end'),'brass':(96,96,'brass'),'iron':(96,96,'iron'),'dark':(100,100,'dark')}
palette={'wax':([83,76,63],.802),'linen':([136,72,61],.81),'denim':([65,60,57],.836),
'hide':([102,79,64],.574),'sole':([98,77,60],.73),'lace':([151,111,78],.73),
'strap':([112,83,67],.682),'belt':([138,101,75],.644),'pouch':([100,74,60],.68),
'ash':([186,143,96],.544),'block':([175,136,98],.68),'end':([160,126,91],.68),
'brass':([168,137,102],.497),'iron':([168,159,144],.344),'dark':([47,34,29],.773)}
def crack(n,span,shades=(16,86)):
    """Broken lighter burnish tracks."""
    c=Image.new('L',(W,H));d=ImageDraw.Draw(c)
    for i in range(int(n)):
        t=R.uniform(0,6.28);r=R.exponential(span);xx=R.uniform(0,W);yy=R.uniform(0,H)
        xy=(xx,yy);tint=int(R.uniform(*shades))
        for k in range(5):
            t+=R.normal(0,.24);nextxy=xy[0]+.2*r*cos(t),xy[1]+.2*r*sin(t)
            d.line((xy,nextxy),fill=int(tint*(1-abs(k-2)*.21)),width=int(R.choice([1,1,1,2,2,3])))
            xy=nextxy
    return nd.gaussian_filter(np.array(c,dtype='f'),.92)
def source(g):
    # reference swatches, remove broad lighting
    cl={'linen':(1476,501,52,83),'wax':(884,344,105,151),'strap':(1396,455,26,109),'pouch':(313,362,33,31),'belt':(916,288,50,14),'hide':(600,709,31,29),'denim':(168,547,43,111),'block':(157,310,31,21),'ash':(165,379,8,32)}
    if g not in cl:return 0
    i,j,w,h=cl[g]
    m=ref[j:j+h,i:i+w].astype('f').mean(2)
    m-=nd.gaussian_filter(m,6)
    m=nd.map_coordinates(m,[y/2.5+noise(31)*3,x/2.5+noise(42)*3],order=1,mode='reflect')
    return m
def relief_ao(z):
    h,w=z.shape
    # Bake from the triangulated height field, sampling at twice texture resolution.
    dense=np.array(Image.fromarray(z.astype('f')).resize((w*2,h*2),Image.Resampling.BICUBIC))
    outside=np.zeros_like(dense)
    for i,j in [(0,1),(1,1),(1,0),(1,-1),(0,-1),(-1,-1),(-1,0),(-1,1)]:
        slope=np.zeros_like(dense)
        for k in [1,2,4,7,13,21]:
            dz=np.roll(dense,(k*i,k*j),(0,1))-dense
            slope=mx(slope,dz*(2./(k*np.hypot(i,j))))
        outside+=slope*slope/(1+slope*slope)
    return sat(1.-outside.reshape(h,2,w,2).mean((1,3))*.15)
def make(tile,w,h,g):
    coord(w,h)
    color,rough=palette[g]
    global R
    a0,a1,a2,a3,a4=noise(1),noise(2.5),noise(7),noise(21),noise(54)
    gr=source(g)
    t=sat(noise(2)*.9+.64)
    detail=2.35*a0+1.5*a1+1.9*a2+2.7*a3+3*a4
    weave=sin(x*pi*.82+sin(y*2.2)*.8)*sin(y*pi*.82+.2*cos(x*1.1))
    ao=np.ones_like(x)*.995
    m=0
    rough=rough-a1*.019-a3*.023
    z=.05*a0+.10*a1+.14*a2+.25*a3+.4*a4
    high=mx(0,noise(2.1)-1.94)**1.4*22+mx(0,noise(4)-2.19)*26
    flecks=mx(0,noise(1)-2.5)**1.15*20
    dirt=mx(a2+.44*a3-1.45,0)*8.
    if g=='wax':
        marks=crack(W*H/1420,24)
        sm=mx(0,noise(11)-1.82)*13+mx(0,noise(6)-1.88)*13
        detail=detail*.84+gr*.81+marks*(.36+.52*t)+sm+high+flecks*.9-dirt+weave*4
        z+=weave*.078+.024*gr+.009*detail
        rough-=.0019*marks
        # characteristic scuffs from working the bench
        if tile=='canvas':
            abrasion=exp(-((mn(x,W-x)/241)**2+((v-.57)/.32)**2))
            detail+=abrasion*(.51*marks+2.81*a2+high*1.12+sm+3.7)
            ao*=1-.32*smooth(.17,.015,v)
        if tile=='bib':ao*=1-.32*smooth(.83,1,v)
    if g=='linen':
        detail=detail*1.06+gr*.57+weave*6+high*.24+flecks*.52+2*sin(y*1.51)+2*sin(x*2.6)
        z+=weave*.11+gr*.012
        # puckered cotton, compressed diagonally
        r=0
        for _ in range(W*H//2500):
            X=x-R.uniform(0,W);Y=y-R.uniform(0,H);a=R.uniform(-.58,.58) if tile=='sleeve' else R.uniform(0,pi)
            i=X*cos(a)+Y*sin(a);j=Y*cos(a)-X*sin(a)+.003*i*i+.7*a2
            q=exp(-(i/R.uniform(18,63))**2)
            r+=q*(.7*exp(-((j-4)/6)**2)-exp(-(j/3.6)**2))
        z+=r*.78;detail+=r*8
        if tile=='red':ao*=1-.24*smooth(.89,1,v)
        if tile=='sleeve':ao*=1-.27*smooth(.84,.96,v)
    if g=='denim':
        detail=detail*.88+weave*4+gr*.41+high*.53+flecks*.4+crack(W*H/1800,20,(8,59))*(.34+.32*t)
        z+=weave*.095+gr*.024
        ao*=.60+.4*smooth(.31,.53,v)
    if g in ['belt','pouch','strap','hide','sole','lace']:
        coarse=mx(a3-1.09,0)*6.+mx(a2-1.2,0)*4
        wear=crack(W*H/910,15,(10,97))
        pits=mx(0,-a1*.7-.26*a2-.28*a3-1.17)*21
        detail=1.17*detail+gr*.52+high*1.05+coarse+wear*(.51+.44*t)-pits-2.
        z+=.027*(detail-2*pits)+.08*a0
        if g=='lace':detail+=7*sin(y*1.4+x*.42);z+=.19*sin(y*1.4+x*.42)
        if g=='sole':detail+=4*sin(y*.78+noise(30));z+=.19*sin(y*.78+noise(30))
        if g=='hide':
            detail+=flecks+high*.45+crack(W*H/800,23,(10,63))*.47
            if tile=='boot':detail+=smooth(.66,1,v)*11;ao*=.7+.3*smooth(0,.14,v)
            if tile=='cap':
                detail+=19+11*sin(u*pi)+7*sin(v*6.28)
                rough-=.089
            if tile=='boot':detail+=7.5*sin(v*15.)*sin(u*6.)
            if tile=='quarters':detail+=5.
        rough=rough-.0018*detail
    if g in ['ash','block','end']:
        i=x+2.6*noise(24,75)+a4*4
        grain=noise(2.,40)*6+noise(6,84)*6
        if g=='end':i=np.hypot(x-54,y+2)+a3*1.14
        layers=sin(.66*i)+sin(.39*i)*.6+.34*sin(i*1.09)
        detail=grain*.73+gr*.55+detail*.84+layers*4.-mx(0,noise(2.6)-1.85)**1.2*29-flecks
        if g=='block':
            detail+=crack(W*H/460,24)*.71
            detail+=11.3*exp(-((abs(v-.48)-.414)/.057)**2)+3.2
        if g=='end':
            detail+=13.*sin(i*.37+a3*.53)+7.*sin(i*.54)-14.*exp(-((u-.44)/.22)**2-((v-.63)/.17)**2)
            z+=.29*sin(i*.39)
        z+=.022*detail
    if g in ['iron','brass']:
        m=.80 if g=='brass' else .93
        z*=.21;detail=detail*1.37+6*noise(8,2)+a4*6
        rough+=a2*.057+.042*a4
    def seam(d,L,stitch=1,edge=1,period=8.5,light=1,width=1):
        nonlocal detail,z,ao
        # relief on both sides of sunk seam, with discrete raised thread
        d=(d+.205*a2+.23*a3)/width
        valley=exp(-(d/1.57)**2);lip=exp(-((d-2.6)/2.1)**2);shade=exp(-(d/4.1)**2)
        wrinkle=exp(-(d/10.)**2)*a2*.42
        hit=(.5+.5*sin(2*pi*(L+.23*a1)/period))
        thread=(.62+.37*hit)*smooth(.075,.23,hit)*exp(-(d/1.18)**2)*stitch
        detail+=light*edge*(17*lip-30*valley+6*wrinkle)+thread*(89+7*a1)
        z+=.27*wrinkle+edge*(.51*lip-1.21*valley)+.95*thread
        ao*=1-.23*shade*edge+.12*thread
    def trim(d,L,dst,amt=1):
        nonlocal detail,z,ao
        seam(d-dst,L,amt,.73)
        e=exp(-((d-1.8)/2.3)**2);detail+=26*e-21*exp(-(d/1.)**2);z+=e*1.6
    U=mn(x,W-x);V=mn(y,H-y)
    if tile=='canvas':
        trim(U,y,7,.85);seam(U-13,y,.22,.25)
        seam(H-y-22,x,.85,1.26);trim(H-y,x,4,.46)
        seam(abs(U-.255*W)-3,y,.56,.58)
        detail+=smooth(23,20,H-y)*6
    if tile in ('pocket','bib'):
        trim(U,y,9,.84);trim(y,x,6,.61);seam(y-(34 if tile=='pocket' else 19),x,.86,1.)
        if tile=='pocket':
            trim(H-y,x,9,.97);seam(x-W/2,y,.9,.76)
            detail+=smooth(34,32,y)*5
        else:seam(x-W/2,y,.38,.45)
    if tile=='red':
        seam(103+18*(abs(u-.5)*3.8)**2-y+1200*smooth(.16,.18,abs(u-.5)),x,.55,1.1)
    if tile in ('fly','strap','frog','edge','collar','belt','quarters'):
        d=V if tile=='belt' else U
        trim(d,x if tile=='belt' else y,8,.52 if g=='linen' else .77)
        if tile in ('collar','quarters','strap','frog'):trim(V,x,6,.52)
        if tile=='belt':
            for a in range(-3,4):
                d=np.hypot(x-W/2-a*37,y-H/2)
                hole=smooth(5,3,d)
                detail+=23*exp(-((d-5.5)/1.5)**2)-99*hole
                z-=2*hole
                ao*=1-.62*hole
    if tile=='pouch':
        trim(U,y,15,.87);trim(H-y,x,12,.9);trim(y,x,5,.75);seam(y-36,x,.8);seam(x-W/2,y,.78,.62)
        detail+=smooth(.26,.02,v)*6
    if tile=='sleeve':trim(y,x,8,.5)
    if tile=='cuff':
        trim(V,x,6,.5)
        seam(y-42+6*sin(u*19),x,.14,1.23)
        detail+=7*sin(y*.133+1.6*sin(u*19))
    if tile=='red':detail+=2*a2
    if tile=='denim':
        for q in [.25,.75]:
            seam(abs(x-W*q)-5,y,.64);seam(x-W*q,y,0,.53)
    if tile=='boot':
        trim(y,x,7,.57);seam(y-31,x,.62);seam(abs(x-W*.50)-13,y,.65)
        seam(abs(x-W*.50)-35,y,.45,.53);trim(U,y,8,.67)
    if tile=='cap':trim(y,x,8,.7)
    if tile=='welt':seam(y-14,x,.81,.9);seam(y-34,x,0,.9);seam(y-49,x,.15,.6)
    if tile=='denim':
        # Diagonal pressure creases turn around knee, calf and ankles.
        for i,dy in enumerate([206,222,246,269,292,312]):
            az=(u-.04)*2*pi
            q0=(v*349.-dy+(7.+(i%3)*2.7)*sin(az*1.45+2.*i)+3.4*sin(az*2.91-i))
            pr=.46+.48*cos(az*2.+i*.72)
            trough=exp(-((q0+1.6)/2.86)**2)*pr
            lip=exp(-((q0-3.8)/4.23)**2)*pr
            detail+=14.*lip-15.*trough
            z+=2.61*lip-1.74*trough
    if tile=='collar':
        d=H-y;seam(d-11.,x,.78,.85)
        detail+=7.3*exp(-((d-6)/4.)**2)-13*exp(-((d-1.)/3.)**2)
    if tile=='fly':detail+=12.0*exp(-((U-5)/3.5)**2)-22*exp(-((U-1)/2.2)**2)
    if tile=='cuff':
        fold=exp(-((v-.419+.036*sin(u*21))/.062)**2)
        detail-=fold*19;z-=fold*2.1
    if tile=='pocket':
        detail+=8.*exp(-((y-1.4)/7.)**2)+10.*exp(-((U-7.)/6.)**2)
        detail-=12.*exp(-((U-2.)/2.3)**2)
    if tile in ['boot','quarters','cap']:
        detail+=12.*exp(-((U-5.)/4.)**2)+12.*exp(-((V-5.)/4.)**2)
        rough=rough-.077*smooth(.46,.18,v)
    if tile=='canvas':
        detail+=6.*smooth(24,19,H-y)
        seam(abs(U-.24*W)-12,y,.3,.44)
    # Resolve the microscopic surface normals and sky visibility separately.
    # Texture-scale relief as a dense grid. Evaluate eight horizons one strip at a time.
    ao*=relief_ao(z)
    if tile=='sleeve':color=[124.,66.,55.]
    if tile=='cuff':color=[126.,65.,54.]
    if tile=='red':detail-=smooth(.27,.39,u)*smooth(.73,.61,u)*6.
    if tile in ['welt','tread']:
        color=[123,96,74]
        detail+=10.*cos(v*8.1)
    if tile=='welt':detail+=16*smooth(.35,.1,v)-18*smooth(.78,.93,v)
    if tile=='edge':detail+=11
    if tile=='block':detail+=high*.75-flecks*.94+crack(W*H//480,16)*.69
    if tile=='canvas':
        detail+=mx(a2-1.2,0)*4.6+high*.45+mx(0.,noise(6)-1.75)*9
        detail+=13*smooth(25,20,H-y)
    if tile=='sleeve':
        detail+=4.*a3+6*r
    if tile=='cuff':detail+=10.*sin(y*.178+2.2*sin(u*16))
    if tile=='bib':detail+=a3*2.5+2.8*mx(0.,noise(4)-1.68)
    if tile=='wood':color=[189,143,90]
    if tile in ['pocket','canvas','bib']:color=[81.5,74.5,61.]
    if g=='linen':
        detail+=r*6.77
        ao*=sat(1.+mn(r,0)*.146)
    if tile=='denim':
        detail+=high*.5+flecks*.45+gr*.35+crack(W*H//2700,29,(10,82))*.53
    if tile=='strap':detail+=1.57*a3
    if tile=='pouch':
        seam(x-W/2,y,.91,.97)
        detail+=3.5*high**.68+3.6*a2
    if tile in ['boot','quarters','cap']:detail+=mx(.0,v-.66)*16+crack(W*H//590,35,(6,63))*.55
    if tile in ('canvas','pocket','bib'):
        patina=smooth(19,4,U)
        if tile=='canvas':patina=mx(patina*.57,smooth(25,16,H-y))
        if tile=='pocket':patina=mx(patina,smooth(12,3,V))
        color=np.array(color)+patina[...,None]*np.array([11,6,-2])
    if tile=='cap':detail+=12.3*exp(-((u-.49)/.31)**2)
    if tile in ['boot','quarters','cap']:detail-=3.7
    if tile=='canvas':
        # Rubbed-in sawdust and the warmer horizontal highlights where the wax has worn.
        aged=smooth(.41,.035,mn(u,1-u))*smooth(.09,.19,v)*smooth(.94,.59,v)
        color=color+((.72+.73*a3+.52*a2)*aged)[...,None]*[6.3,4.16,.94]
        detail-=mx(0.,detail-26.)*.34
    if tile=='strap':color=[113.,85.,71.]
    if tile=='belt':color=[136.,100.,75.]
    if tile=='brass':detail+=5.
    c=(np.array(color,dtype='f')+detail[...,None]*np.array([1.07,.96,.814],dtype='f')+a3[...,None]*[1.36,.2,-.6])/255
    return img(c),img(normal(z)),img(orm(ao,rough,m))
def pack():
    global R
    n=2048;pad=7;Q=1.
    while True:
        slots={};row=np.zeros(n,dtype=int)
        for k,(w,h,mat) in sorted(TILES.items(),key=lambda i:-i[1][1]):
            w,h=int(Q*w),int(Q*h);width=w+2*pad
            v=np.lib.stride_tricks.sliding_window_view(row,width).max(axis=1)
            x=int(v.argmin());y=int(v[x]);row[x:x+width]=y+h+pad*2;slots[k]=(x+pad,y+pad,w,h)
        if row.max()<n:break
        Q*=.975
    print('scale',round(Q,2),'occupancy',sum(q[2]*q[3] for q in slots.values())/n**2)
    A=[Image.new('RGB',(n,n),color=t) for t in [(87,59,51),(128,128,255),(255,182,0)]]
    for k,(x,y,w,h) in slots.items():
        R=np.random.default_rng(355+sum(ord(j)**2 for j in k))
        out=make(k,w,h,TILES[k][2])
        for z,im0 in zip(A,out):
            z.paste(Image.fromarray(np.pad(np.array(im0),((pad,pad),(pad,pad),(0,0)),mode='edge')),(x-pad,y-pad))
    for z,s in zip(A,['','.n','.o']):z.save('tex/Work'+s+'.png',compress_level=3)
    json.dump({k:[f/n for f in q] for k,q in slots.items()},open('tex/atlas.json','w'))
if __name__=='__main__':pack()
