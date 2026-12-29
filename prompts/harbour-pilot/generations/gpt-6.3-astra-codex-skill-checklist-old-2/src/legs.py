from garb import *
trouser=[
# z, xc, yc, breadth, depth
(334,31,565,30,44),(346,31,565,31,45),(360,32,565,32,45.4),(372,33,565,33.5,47),(390,34,566,34.3,48),(406,35,566,35,47.4),(420,35.9,566.7,35.9,47),
(435,37.4,567,36.3,45.6),(455,40,567,36.75,45.15),(480,43.9,567,36.1,44.8),(516,49,568,35.5,43.55),
(538,52,568,34.95,42.56),(553,54,567.3,34.8,42.1),(565,55.2,566.6,34.7,42.8),(574,56.5,567.2,35.3,42.7),(584,57.7,569.4,35.2,41.6),(592,58.6,571,34.81,40.5),(600,59.9,572.2,34.2,40.7),(609,60.7,573.5,35.24,41.32),(616,61.6,574.7,35.9,41.1),(624,62.4,576,36.4,42.2),(632,63.5,576.9,36.2,41.78),(638,64.5,577,34.45,39.45),(643,65,577.7,31.3,36.42),(650,65.7,578.6,28.2,32.4),(657,66,579,25.2,30.5),(668,66,579.6,24.7,28.5)]
def legsWt(s):
    def wt(x,y,z,u,v):
        if z<500:
            t=S(z,357,451)
            t=max(t,.67*S(abs(x),5,51)*S(z,341,431))
            return Wpair('Hips','Thigh'+side(s),t)
        return Wpair('Thigh'+side(s),'Shin'+side(s),S(z-.12*(y-567),516,597))
    return wt
def twill(x,y,z,u,v):
    # dark slate serge
    dx=abs(x)
    ctr=np.interp(z,*np.array(trouser).T[:2])
    t=(dx-ctr)
    lc=sample(233+np.clip(dx,7,np.maximum(19,np.interp(z,[363,420,540,616,660],[32,49,72,78,79]))),np.clip(z,369,646))
    q=sample(245+tri((u*5+z*.001))*39,425+tri((z-406)/113)*106)
    q=mix(q,lc,S(y,592,542)*.7)
    folds=sample(np.clip(ctr+232+t*.68,266,317),np.clip(z,505,651))
    q=mix(q,folds,S(z,538,581)*S(y,601,541))
    q=mix(q,sample(580+np.clip(y-575,-27,27),np.clip(z,621,647)),S(z,608,623)*S(t,14,30))
    q=mix(q,[30,29,38],S(q[...,0],54,106))
    # Pressed centre fly, seam and scooped folds pooling at the boot tops
    k=abs(x)-ctr
    a=z+8.4*np.sin(k*.069+z*.074)+6.9*np.sin(t*.117)
    folds=.153*np.cos(a*.264)+.083*np.sin(a*.47)
    q=tint(q,1+folds*S(z,551,602)*S(z,656,643)-.27*g(dx-2.5,.76)*S(z,416,390))
    q=tint(q,1+.077*noise(x+y,z,1.26)+.034*np.cos((x-y+z)*3.1)-.26*g(u-.75,.008))
    fly=S(dx,9.7,0)*S(z,408,371)
    return dict(col=q*(1-.2*fly[...,None]),rough=.83,bump=1.17)
def pants(s):
    st=np.asarray(trouser,float)
    t=np.linspace(-pi,pi,21)[None,:]
    z,xx,yy,w,d=st.T[:,:,None]
    dx=np.sin(t);dy=-np.cos(t)
    x=xx+w*dx;y=yy+d*dy
    f=(z+np.sin(t*2+z*.018)*9.4+5*np.sin(3*t+.05*z))
    wrinkles=1.85*np.sin(f*.21)+1.11*np.cos(f*.32+1)+.79*np.sin(f*.1)
    r=(1.1*np.sin(5*t+z*.05)+.55*np.cos(9*t-.04*z))*S(z,413,482)
    r+=S(z,522,592)*wrinkles*S(z,660,637)*1.48
    x+=r*dx;y+=r*dy
    z=z+3.8*np.cos(2*t+z*.05)*S(z,509,599)
    P=cols(s*x,y,z)
    # Continuous saddle between the two inseams, with common vertices and weights
    u=np.linspace(0,pi,15)
    D=st[:7,4,None]
    C=st[:7,2,None]
    half=cols(s*st[:7,1,None]*2*np.sin(u),C-D*np.cos(u),st[:7,0,None])
    idx=np.arange(8,23)%20
    h=half[-1]
    h[:,2]-=13*np.cos(u)**4
    h[[0,-1],1]=C[-1,0]+D[-1,0]*np.array([-.838,.838])
    h[1:-1,0]=lerp(h[1:-1,0],P[7,idx[1:-1],0],.31)
    P[6,idx]=h
    P[6,20]=P[6,0]
    da=np.linspace(0,pi,7)
    P[6,2:9]=cols(0,C[-1,0]+D[-1,0]*.838*np.cos(da),407+14*np.sin(da))
    # interpolate the side faces of the rise into the thigh loops
    P[7]=lerp(P[7],P[6]+[0,0,15],.31)
    P[8]=lerp(P[8],P[6]+[0,0,35],.094)
    wt=legsWt(s)
    sheet('Serge',half,twill,(314,176),wt,rev=s<0,joint='trousers')
    sheet('Serge',P[6:],twill,(425,482),wt,rev=s<0,joint='trousers')
def footWt(s):
    def wt(x,y,z,u,v):
        if y<550 and z>756:return Wpair('Foot'+side(s),'Toe'+side(s),S(y,545,510))
        return Wpair('Shin'+side(s),'Foot'+side(s),S(z,731,786))
    return wt
def bootpaint(x,y,z,u,v):
    # combine uppers from the two boot views
    front=ip(z,(641,547),(659,546),(687,547),(704,552),(734,557),(750,557),(765,551),(776,542),(784,531),(790,519),(797,501),(808,499))
    back=ip(z,(641,610),(655,616),(687,615),(707,610),(742,604),(760,604),(781,609),(797,608),(813,605))
    c=sample(np.clip(y,front+1,back-1),np.clip(z,656,806))
    right=ip(z,(648,66),(700,67),(760,70),(810,78))
    q=sample(232+right+np.clip(abs(x)-right,-14,14),np.clip(z,656,804))
    C=mix(c,q,S(y,front+15,front+5))
    C=mix(C,[44,39,36],S(C[...,0],78,111))
    C=tint(C,.91+.047*noise(x+y,z,1.38)+.071*noise(x-y,z,.51)-.19*g(z-689,4)-.17*g(u-.75,.005))
    C=tint(C,1+.2*g(z-654,1.12)+.15*g(z-686,.8)-.17*g(z-683,1.31)+.13*g(z-799,4)*S(y,523,492))
    sideEdge=abs(x)-right
    vamp=16.8*np.sqrt(clamp((z-741)/16.0))
    seam=S(y,575,560)*g(abs(sideEdge)-vamp,1.12)*S(z,738,744)*S(z,788,771)
    sideSeam=558+10*np.cos((z-739)*.053)
    scuff=g(z-799,4)*S(y,523,501)
    k=1-.33*seam+.18*g(abs(sideEdge)-vamp-.98,.71)*S(z,736,744)*S(z,791,770)*S(y,575,560)
    k+=.17*g(z-654,1.01)+.24*g(z-686,1)-.28*g(z-683,.92)
    k+=(-.26*g(y-sideSeam,1.)+.13*g(y-sideSeam-1.45,.96))*S(z,721,742)*S(z,792,775)
    k-=.39*g(z-803,1.2)*S(y,533,513)
    k+=.38*scuff
    k-=.32*g(sideEdge-1,.94)*S(y,591,607)*S(z,690,701)
    # Curved backstay with a top-stitched counter
    heel=S(y,581,603)
    top=772+.086*sideEdge**2
    high=g(z-top,1.14)
    k+=heel*(.36*high-.35*g(z-top-1.4,1.3)+.24*g(z-801,1.14)+.15*g(z-758,3))
    k*=1-.16*S(z,705,764)*S(z,780,761)
    C=tint(C,k)
    C=C+np.clip(C-gaussian_filter(C,(2.6,2.6,0)),-24,24)*.8
    C=mix(C,[191,148,83],S(noise(x+y,z,.93),1.45,2.41)*.67)
    return dict(col=C,rough=.49+.06*noise(x+y,z,3),bump=.79)
def boot(s):
    wt=footWt(s)
    # shape instep and heel from side elevations. The shoe is slightly turned out.
    t=np.linspace(-pi,pi,25)[None,:]
    rows=np.array([
      (671,24,548,611),(682,26,546,614),(690,26.35,548,614),(702,25.7,550,613),(718,23.75,552,612),
      (729,21.85,554.9,610.65),(741,20,555.54,609.43),(750,19.3,554,608.62),(757,19.48,552,608.7),(765,19.85,548.2,609.15),
      (771,20.15,543,610.15),(775.5,20.3,537,611.3),(781,21.3,530,612),(786,22.6,522,612.3),(789.6,23.6,507,612.1),
      (792.6,24.18,500,611.8),(797.2,24.9,495.73,611.45),(802.65,25.6,494.2,610.8),(807.25,25.55,494.16,610.4),(810.,25.3,494.6,610.)])
    z,w,a,b=rows.T[:,:,None]
    # squarer around toe than shaft; a low arch lifts the sole
    dx=np.sin(t);dy=-np.cos(t)
    f=S(z,770,800)
    y=(b+a)*.5+(b-a)*.5*np.sign(dy)*abs(dy)**(1-.49*f)
    wid=(1+.045*g(y-524,16)-.165*g(y-563,15)-.035*g(y-602,20))
    out=w*np.sign(dx)*abs(dx)**(1-.44*f)*lerp(1,wid,f)
    y+=np.sin(t*4+z*.22)*g(z-758,18)*1.25
    x=67+S(z,690,753)*3.25+out+(583-y)*.126
    z=z+g(z-759,13)*np.sin(3*t+1.5)*1.4+S(z,785,807)*(-g(y-574,27)*8.42-g(y-611,17)*4.6)
    P=cols(x*s,y,z)
    sheet('Tarred boot',P,bootpaint,(474,306),wt,rev=s<0,loop=True)
    ring('Boot turnback',[(660,s*65.5,579,25.2,31),(653,s*65.5,579,26.5,34.2),(651.65,s*65.5,579,29.65,36.87),(652.74,s*65.5,579,31.17,37.7),(655.4,s*65.5,579,31.5,38),(682.98,s*66,579,30.88,37.5),(686.98,s*66.2,579,31.1,37.8),(689,s*66.2,579,29.7,36),(689.44,s*66.2,579,26.15,31)],22,bootpaint,(361,105),wt,mod=lambda x,y,z,t,v,st:(x,y,z+1.5*np.cos(t+.3)+.55*np.sin(3*t)),cap=2)
    # welt
    edge=P[-1].copy()
    def rubber(x,y,z,u,v):
        p=1+.068*noise(x+y,z,1.2)+.042*noise(x-y,z,.6)+.22*g(v-.19,.057)
        return dict(col=tint([40,33,27],p),rough=.71,bump=.8)
    def edgeat(r,h):
        C=edge.copy()
        C[:,0]+=(s*dx[0])*r;C[:,1]+=dy[0]*r
        C[:,2]+=h
        return C
    sole=np.stack([edgeat(0,-3.6),edgeat(1.42,-3.35),edgeat(2.01,-1.42),edgeat(1.89,3.11),edgeat(1.33,5),edgeat(-.48,5.6)])
    sheet('Welt',sole,rubber,(448,35),wt,rev=s<0,loop=True,cap=3)
    for Cx,Cy,D,w,z in [(78.5,523,29.98,26.42,813.2),(69,592.5,19.72,22.68,804.3)]:
        def square(x,y,z,t,v,st):
            rx=st[:,3:4];ry=st[:,4:5]
            dx=np.sin(t);dy=-np.cos(t)
            return s*(Cx+rx*np.sign(dx)*abs(dx)**.61-dy*ry*.109),Cy+ry*np.sign(dy)*abs(dy)**.61,z
        ring('Heel' if Cy>575 else 'Fore sole',[(z,Cx,Cy,w*.94,D*.96),(z+1,Cx,Cy,w,D),(819,Cx,Cy,w,D),(820.6,Cx,Cy,w-.8,D-.67)],20,rubber,(222,51),wt,mod=square,rev=s<0,cap=3)
    for j,y0 in enumerate([502,511,520,529,538,547,579,588,597,606]):
        w=18 if (j==0 or j>=5) else 23
        xx=70+(583-y0)*.127
        tube('Lug',[(s*(xx-w),y0,820.45),(s*xx,y0+2.45,820.45),(s*(xx+w),y0,820.45)],5,rubber,(18,47),wt,r=1.95,axis=[0,0,1])
