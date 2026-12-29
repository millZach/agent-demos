from forge import *
def strands(freq,brightness=1.,bun=False,off=0.):
    def tex(x,y,z,u,v):
        U=freq*u+off
        phase=U+.32*np.sin(v*10+np.sin(U*.33+v*3)*1.1)+.13*np.sin(v*12-U*.87)
        grain=noise(phase*2.5,v*7.5)
        fine=noise(phase*5,v*8)
        locks=noise(phase*.4,v*3)
        glow=.075*np.sin(phase*2+v*7)+.06*np.cos(phase*4.5+v*3)
        a=.971+.121*grain+.115*fine+.118*locks+glow+.082*np.cos(phase*9.7)
        a*=1-.257*S(z,38,91)-.07*S(y,540,592)
        if bun:a*=1.07+.19*np.cos((v-.28)*5)
        else:a*=1-.12*g(v,.06)+.08*g(v-.25,.16)
        col=tint([166,154,142],a*brightness)
        return dict(col=col,height=.15*grain+.08*fine+.16*locks+.085*np.cos(phase*5.8),bump=.62,rough=.61)
    return tex
# From the centre part, up and over the crown, then gathered under the tie
guides=np.array([
[(0,568,22),(0,579,25),(0,590,31),(0,598,42),(0,601,52),(0,601,60),(0,599,68),(0,597,73),(0,596,79)],
[(0,555,21),(7,566,21),(10,580,25),(11,590,32),(11,597,43),(10,600,53),(8,599,63),(6,597,71),(4,596,79)],
[(0,546,22),(10,550,21),(18,561,24),(21,576,28),(21,587,36),(19,595,48),(15,598,59),(11,598,69),(6,596,79)],
[(0,537,24),(11,539,22),(22,545,27),(27,555,31),(29,569,37),(27,582,44),(23,592,55),(17,596,67),(9,596,79)],
[(0,530,28),(12,530,25),(22,534,29),(28,540,36),(32,551,43),(32,566,50),(29,581,56),(21,591,67),(11,596,79)],
[(0,527,33),(11,525,30),(20,528,34),(26,533,42),(32,542,50),(34,554,56),(31,571,62),(24,587,70),(12,596,79)],
[(0,531,38),(12,528,33),(19,530,39),(24,533,48),(29,539,55),(34,550,61),(33,565,66),(27,583,73),(12,596,81)],
[(16,534,47),(21,535,49),(24,538,56),(29,544,62),(30,550,66),(31,559,68),(32,571,71),(26,585,76),(12,595,84)],
[(23,542,62),(25,546,64),(27,551,66),(28,556,69),(28,562,71),(29,568,74),(29,576,77),(24,587,80),(11,595,87)],
[(23,561,72),(24,565,73),(26,569,76),(28,573,79),(27,578,82),(25,584,84),(22,589,85),(17,592,86),(9,595,89)],
[(19,566,79),(21,568,83),(23,571,86),(23,576,89),(21,582,92),(18,586,94),(15,590,94),(10,593,93),(6,595,91)],
[(0,570,89),(4,571,91),(9,573,94),(13,577,97),(13,581,98),(11,586,98),(8,590,97),(6,592,95),(3,595,92)],
[(0,573,92),(0,575,95),(0,577,97),(0,580,98),(0,583,99),(0,587,99),(0,590,98),(0,593,96),(0,595,92)]],float)
def hair():
    for s in [-1,1]:
        # richly fluted silver mass
        u=np.linspace(0,12,34);t=np.linspace(0,8,22)
        P=CubicSpline(np.arange(9),CubicSpline(np.arange(13),guides)(u),axis=1)(t).transpose(1,0,2)
        U,V=np.meshgrid(u,t)
        P[:,:,0]*=s
        # soft recession of the part
        P[:,:,2]+=.93*g(P[:,:,0],1.25)*S(P[:,:,2],48,30)
        norm=unit(np.cross(np.gradient(P,axis=1),np.gradient(P,axis=0)))*(-s)
        ripple=.6*np.sin(U*6.1+.67*np.sin(V*1.23+U*2))+.26*np.cos(U*11.4+V*.77)
        ripple*=S(U,0,.9)*S(U,12,11)*S(V,0,.85)
        P+=norm*.77*ripple[...,None]
        sheet('Silver sweep',P,strands(53,1.,off=s*10),(320,330),'Head',rev=s>0,joint='hair')
        # locks on outer contour
        for k,(i,r) in enumerate([(2.5,1.5),(3.6,1.88),(4.55,2.15),(5.36,2.39),(6.28,2.12),(9.5,1.5)]):
            guide=CubicSpline(np.arange(13),guides)(i+s*.086)
            T=spline(guide,15,'c')
            T[:,0]=s*T[:,0]
            w=np.linspace(0,1,len(T))
            amp=(np.sin(w*pi)**.48)*r+.22
            T+=np.stack([s*.77*np.cos(12*w+k),.65*np.sin(12*w+k*2),.55*np.sin(13*w+k)],1)
            path=np.column_stack((T,amp*1.27,amp*.7))
            tube('Swept lock',path,6,strands(13,1.00+(k%2)*.04,off=6*s+k),(53,205),'Head',cap=0)
        forelock=[(.63,527,35,.43),(7,524.8,31,2),(14,525.2,32,3.3),(20,528.2,39,3.65),(24.5,532,48,3.75),(31.8,541,56,3.57),(35.6,549,61,3.44),(36.8,559,67,3.12),(34,566,72,2.05),(28,570,76,.31)]
        tendril=[(16,532,35,.31),(20.6,532,44,1.54),(24,534.5,53,1.83),(26.7,538,60,2.22),(30.5,542,66,2.21),(34.6,545,72,1.64),(35.3,546,78,1.27),(34.1,544,84,.85),(32.4,543,91,.48),(33.7,541,97,.36),(35.1,540.5,103,.10)]
        for k,path in enumerate((forelock,tendril)):
            p=spline(path,23,'c');p[:,0]*=s
            p[:,1]+=s*np.sin(np.linspace(0,5,len(p)))*1.1
            p[:,0]+=s*1.53*S(p[:,2],57,67)
            if k==0:p[:,1]-=.86
            wt='Head' if k==0 else lambda x,y,z,u,v:Wpair('Head','Curl'+side(s),S(z,61,77))
            tube('Loosened wisp',p,7,strands(9,1.034 if not k else 1.08,off=7*s),(57 if not k else 36,213),wt,cap=0)
            for j in range(2):
                fly=p.copy()
                wave=np.linspace(0,3*pi,len(fly))
                fly[:,0]+=s*(2.2+np.sin(wave+j*2)*1.4)*p[:,3]**.5
                fly[:,1]-=np.sin(wave*1.14+j*1.4)*1.7+1
                fly[:,2]+=np.sin(wave*1.73+j)*1.5
                fly[:,3]=np.clip(fly[:,3]*.107,.045,.24)
                tube('Flyaway',fly,3,[(194,174,153),(147,129,114)][j],(4,10),wt,cap=0)
        # Fine escaped strands crossing the high temple
        strand=np.array([(19,534,43,.1),(22,533,53,.32),(27,537,61,.29),(36,541,72,.34),
                         (38,544,79,.24),(36,545,87,.17),(34,543,93,.15),(35,541,101,.13),(37,542,108,.065)],float)
        strand[:,0]*=s
        for j in range(2):
            p=spline(strand,24,'c')
            p[:,0]+=s*(np.cos(p[:,2]*.29+s)*1.3+1.51*j)
            p[:,1]-=1.8*j
            p[:,2]+=2.78*(s+j)*S(p[:,2],60,107)
            p[:,3]=np.clip(p[:,3],.064,.35)
            tube('Wisps',p,3,[(164,150,137),(203,191,178)][j],(5,21),lambda x,y,z,u,v,s=s:Wpair('Head','Curl'+side(s),S(z,60,76)),cap=0)
        for i in [2,4,6,8]:
            T=spline(guides[i],22,'c');T[:,0]*=s
            n=unit(T-[0,561,61])
            T+=n*(1.95+1.7*np.sin(np.linspace(0,4*pi,22)+i*s))[:,None]
            line('Silver thread',T,.135,(185,170,154),'Head',3,sz=(4,8),cap=0)
    # loose coiled knot 
    def knot(P,a,t):
        ang=t+.56*np.sin(2*a+.65)
        d=1+.062*np.sin(5*ang)+.047*np.cos(9*ang)
        return cols(np.cos(a)*np.sin(ang)*d,-np.cos(a)*np.cos(ang)*d,np.sin(a)+.027*np.cos(5*ang))
    ball('Chignon',(0,602.5,83.85),(17.5,15.3,17.8),25,12,strands(49,1.02,True),(300,158),'Bun',mod=knot)
    for k in range(7):
        t=np.linspace(-1.56,1.55,11)
        a=k*2*pi/7+.56*np.sin(2*t+.65)
        P=cols(17.65*np.cos(t)*np.sin(a),602.5-15.38*np.cos(t)*np.cos(a),83.85+17.55*np.sin(t),1.28*np.cos(t)**.44+.08)
        tube('Twined lock',P,4,strands(6,1.03,True,k),(30,108),'Bun',cap=0)
