from jacket import *
boots='17  /  Trail boots'
soles='18  /  Lug soles'
laces='19  /  Lacing'
leather=('413c3d','363237','302d31','242126')
pr=[(748,16,25.5,29,.79),(751,16,26,30,.79),(766,16,24.8,29,.8),(768,16,24,28,.8),(774,16,23.2,27.6,.84),(786,15,21.8,27.4,.84),(792,14,22.8,29,.85),(799,13,21.2,30.5,.78),(805,10,23.4,34,.77),(811,7,23.7,38,.74),(818,1,25,45,.71),(824,-4,26,50,.68),(828,-10.5,27.6,56.7,.68),(834,-11.3,28.6,58.1,.66),(840,-11.5,29.4,58.5,.64),(847,-11.5,29,58,.65)]
# angle, height
holes=[(30,758),(31,775),(32,790),(33,804),(30,814),(30,820.6)]
p=fabric(747,848,leather,res=(620,322))
def upper(p):
    D=p.draw;L=p.line
    D('M14 748 L18 780 L20 803 L19 810 Q20 823 38 825 Q58 815 80 819 Q98 820 128 828 L180 828 L180 748 Z','3c3638','151319',1.9)
    D('M20 766 L180 766 L180 773 L24 771 M50 774 L126 773 L95 779 L80 788 L107 797 L57 789','242126')
    D('M49 772 L114 772 L89 778 L87 785 L99 790 L57 786 Z','302b2f')
    D('M114 786 L117 796 L68 808 Q80 808 97 805 Q59 812 48 801 Q62 806 87 798 Z','252126')
    D('M117 763 L148 752 L175 754 L163 763 Z M27 749 L105 748 L86 752 L39 752 Z','54494a')
    D('M92 843 Q107 794 183 809 L184 847 Z','302e30',noir,2.1)
    L('M99 844 Q107 798 183 813','534c4d',1.5)
    D('M0 828 Q17 826 37 828 Q52 815 88 825 Q63 819 43 833 L0 834 Z','29252b')
    L('M0 831 Q12 830 31 832 Q52 822 67 822','19171d',1.4)
    D('M0 833 L32 834 L53 831 L43 835 Q28 840 0 836 Z','514b4c')
    L('M45 753 L42 794 Q37 802 53 812 M60 769 L52 786 L86 794','1d1920',1.25)
    D('M0 843 L54 840 L96 842 L180 841 L180 848 L0 848','211e23')
    for a,t in holes:
        p.ell(a,t,7.5,3.8,'201f22')
        p.ell(a,t,6,2.95,'906133','151015',1.)
        p.ell(a,t,3.65,1.84,'221d1f','bd8a50',.76)
sym(p,upper)
p.rect(-180,747,360,2,'5d5452')
rubber=fabric(838,866,('535051','484448','454245','403c3d'),res=(576,96))
rubber.rect(-180,839,360,4,'655f5c')
rubber.rect(-180,843,360,1.1,'241f23')
rubber.rect(-180,846,360,1.3,'615954')
rubber.rect(-180,856,360,14,'373336')
rubber.rect(-180,864,360,2,'241f23')
for a in range(-168,180,16):
    rubber.draw([(a,859),(a+1,856),(a+4.2,856),(a+5.2,866),(a,866)],'1a1719')
    rubber.line([(a+5,858),(a+6.7,863)],'595355',.97)
rubber.rect(-12,853,24,15,'2b292d',noir,1.6)
rubber.rect(-8,855,16,9,'413b3e')
solepr=[(839,-11,29,58,.67),(842,-11,31,59.5,.67),(848,-11,32,61,.68),(855,-11,32,61,.68),(864,-11,32,61,.68),(865.3,-11,30.4,60,.66)]
cord=Paint(48,32,0,0,100,100,grad(0,0,100,0,[(0,'dba056'),(.13,'b27740'),(.29,'724322'),(.56,'99582d'),(.72,'794824'),(.91,'efb762'),(1,'dba056')]))
tongue=Paint(140,150,0,0,100,100,grad(0,0,100,0,[(0,'464041'),(.15,'2d282a'),(.5,'242126'),(.82,'342e2e'),(1,'464041')]))
tongue.rect(0,0,100,34,'51494b')
tongue.rect(0,4,100,5,'696060')
tongue.rect(0,32,100,4,'231d21')
def boot(s):
    suf=suffix(s)
    def w(x,y,t):
        if t<801:return bw('Shin'+suf,'Foot'+suf,smooth((t-763)/41))
        return bw('Foot'+suf,'Toe'+suf,smooth((-y-21)/27))
    def point(x,y,t):
        return A([s*(78+x-.102*(y-15)),y+.1*x,t])
    def mod(i,a,v):return point(*v)
    def form(name,pr,n,tex,cap,mod,ink):
        loft(name,[(t,0,y,r,d,k) for t,y,r,d,k in pr],n,w,lambda i,j,v:tex(j*360/n-180,pr[i][0]),ink,cap,mod,pi)
    form(boots,pr,18,p,['221e22','211d21'],mod,.69)
    def solemod(i,a,v):
        x,y,t=v
        t-=max(0,1-abs(y-1)/16.5)*8*smooth((t-850)/11)
        t-=max(0,1-abs(y+73)/30)*4
        t+=max(0,1-abs(y+12)/35)*3*(1-smooth((t-843)/12))
        return point(x,y,t)
    # Connect opposing side walls under the arch
    ns=24
    rings=[[solemod(i,a,A([r*sp(sin(a),k),y-d*sp(cos(a),k),t])) for a in (np.arange(ns)*2*pi/ns+pi)] for i,(t,y,r,d,k) in enumerate(solepr)]
    grid(soles,rings,w,lambda i,j,v:rubber(j*360/ns-180,solepr[i][0]),.67,['241e23',False])
    m=Mesh()
    for v in rings[-1]:m.vert(v,w)
    for j in range(ns//2):
        f=list(dict.fromkeys([j,j+1,(-j-1)%ns,(-j)%ns]))
        if s>0:f=f[::-1]
        m.face(f,[solid('282529' if j%3 else '312c30')]*len(f))
    # flat sole strip is oriented downward
    add(soles,m.p,m.b,m.f,m.uv)
    path(boots,[(*point(0,-10,743),10,3),(*point(0,-11,745),13,4),(*point(0,-12,756),14,4),(*point(0,-12,770),11,4)],w,wrap(tongue,8,4),.58,n=8,cap='393337')
    def string(knots,r=.96,samples=None):
        # Low-sided piping
        path(laces,[(*point(*a),r) for a in knots],w,wrap(cord,4,samples or len(knots)),0,n=4,axis=(0,0,1),samples=samples,cap='5f3a1d')
    params=PchipInterpolator([a[0] for a in pr],[a[1:] for a in pr])
    def loc(t,u,z):
        y,r,d,k=params(t)
        a=radians(np.interp(t,[q[1] for q in holes],[q[0] for q in holes]))
        x=sin(a)**k*u
        return (x*r,y-d*(1-abs(x)**(2/k))**(k*.5)-z,t)
    for i in range(len(holes)-1):
        t1=holes[i][1];t2=holes[i+1][1]
        for u in [-1,1]:
            if False:continue
            string([loc(mix(t1,t2,t),u*(1-2*t),1.6+(5 if i==0 else (2 if u==1 else 1.5))*sin(pi*t)) for t in [0,.32,.68,1]],r=1.12)
    for side in [-1,1]:
        string([(0,-20,757),(side*10,-20,756),(side*18,-18,759),(side*19,-16,764),(side*15,-16,767),(side*8,-18,764),(0,-20,757)],1.22,11)
        string([(side*1,-20,757),(side*8,-20,770),(side*10,-18,783),(side*11,-17,793)],1.17,6)
    ball(laces,point(0,-21,757),(3.5,2.7,3.4),w,'c08a44',.53,7,4)
    ball(laces,point(0,-23.5,756),(1.7,.67,.91),w,'f5c276',0,6,4)
for s in [1,-1]:boot(s)
