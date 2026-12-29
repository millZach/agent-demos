cat='Details'
# Close-fitting silver undercut, with a dipped front hairline.
ang=np.arange(32)*pi/16
Q=[]
for k,(t,rx,cy,ry) in enumerate([(23,7,-14,10),(25,14,-12,21),(29,20,-11,28),(33,23,-9,34),(36,25,-8,36.5),(45,28,-6,35.8),(56,29,-5,35.7),(68,28,-3,32.5),(80,25,0,26),(90,21,1,22),(98,14,4,15),(102,9,5,10)]):
    x=rx*sin(ang);y=cy-ry*cos(ang)
    z=t+smooth((t-25)/10)*smooth((62-t)/19)*(3*G(x/4)-1.2)*np.maximum(0,cos(ang))
    if t>=36:
        y+=smooth((t-34)/20)*smooth((cos(ang)-.25)/.63)*6
    if t>=68:
        x*=1-smooth((t-60)/15)*smooth((cos(ang)+.13)/.3)*.23
    Q.append(np.stack([x,y,z],-1))
patch(Q,'locks2','Head',True,caps=True)
# Locks travel along the crown and curl around the pin at the nape.
hairPaths=[
 [[.05,-45,34.8],[6,-46,32],[13,-43,32.75],[18.5,-39,40],[23.5,-34,49],[28.4,-23,57],[30,-11,62],[27,3,65],[20,17,69],[10,24,75],[3,27,79]],
 [[.1,-42,29],[9,-42,27],[17,-38,30],[23,-34,38],[28,-25,45],[30,-11,52],[29,3,58],[24,17,66],[14,26,73],[4,28,80]],
 [[.2,-33,26],[10,-34,25.5],[18,-29,29],[25,-21,35],[29,-10,42],[29,4,50],[26,15,58],[20,23,67],[10,28,77]],
 [[.2,-20,25],[10,-21,24.4],[18,-16,27],[24,-9,33],[26,2,38],[26,12,46],[23,21,54],[16,28,65],[6,31,75]],
 [[.2,-7,25],[8,-7,24],[17,-2,28],[21,8,34],[22,17,42],[19,25,52],[13,30,64],[5,31,76]],
 [[.1,4,26],[8,5,26],[14,12,30],[16,21,38],[15,28,49],[10,31,59],[3,32,75]],
 [[.1,13,30],[7,16,31],[10,23,38],[9,29,49],[5,32,60],[2,32,77]],
 [[.1,14,30],[3,22,34],[6,28,41],[6,31,50],[2,33,64],[.1,32,76]],
 [[23,-16,64],[26,-7,68],[25,3,72],[22,14,75],[15,21,78],[6,26,80]],
 [[21,-2,74],[24,5,78],[20,16,82],[14,22,84],[6,25,81]],
 [[16,-6,84],[21,5,87],[19,12,90],[11,19,90],[4,24,84]]]
def hairNormal(p):
    return unit((p-[0,-6,60])*[1.1,.87,.95])
for s in (1,-1):
    l=control(s)
    for k,path in enumerate(hairPaths):
        n=22 if k<2 else 12 if k<7 else 9
        p=spline(path,n)*[s,1,1]
        t=seq(n)
        outward=hairNormal(p)
        p[:,2]-=1.42*G((p[:,2]-27)/9)
        p[:,0]+=s*1.28*G((p[:,2]-55)/19)*sin(t*pi)
        p+=outward*ch((.55*sin(t*16+k*1.2+s)+.45*sin(t*9+s*k))*(1.1 if k<5 else .75))
        radii=(1.55+1.26*sin(t*pi)**.67,2.5+(3.6 if k<7 else 2.8)*sin(t*pi)**.7)
        if k==0:radii=(.65+2.1*sin(t*pi)**.63,.65+4.6*sin(t*pi)**.7)
        tube(p,radii,'locks'+str([1,0,1,0,0,1,0,0,2,0,2][k]),'Head',7,vec=outward)
        if k in (0,1,2,4,6,9):
            axis=unit(np.cross(unit(np.gradient(p,axis=0)),outward))
            for j in range(1 if k>1 else 2):
                q=p+outward*ch(radii[0]+(1+sin(t*23+2.1*k))*(1.17-j*.75))-axis*ch((j*4-1.4)*sin(t*pi))
                q[[0,-1]]=p[[0,-1]]
                q=spline(q,17) if len(q)<17 else q
                phase=seq(len(q))
                tube(q,.045+.21*sin(phase*pi),'silver' if (j+k)%2==0 else 'silverm','Head',3,caps=False)
    # Long light temple waves lifted off the silhouette.
    bone('Wisp'+l,(s*29,-25,57),(s*33,-25,99),'Head')
    def wisp(p,i,j):return blend('Head','Wisp'+l,smooth((p[2]-54)/22))
    for j,points in enumerate((
        [(13,-41,33),(21,-38,43),(25,-33,53),(29,-27,59),(32,-22,64),(34,-16,72),(31,-17,80),(32,-19,87),(34,-21,92),(32,-22,99),(33,-22,106)],
        [(26,-31,49),(31,-27,57),(33,-19,62),(37,-10,68),(36,-3,74),(33,-5,76),(32,-14,73),(33,-18,67)],
        [(24,-31,52),(30,-26,60),(32,-20,65),(30,-17,69),(29,-18,73),(31,-18,78),(33,-21,82),(32,-22,87)],
        [(21,-33,52),(24,-29,58),(26,-26,64),(24,-24,69),(25,-24,75),(24,-24,81),(23,-25,86)],
        [(20,-6,80),(23,1,86),(21,7,91),(16,8,94),(12,4,96)])):
        if j==3:continue
        p=spline(points,25 if j==0 else 18)*[s,1,1];t=seq(len(p))
        p[:,0]+=(1.1*sin(t*12+j+s)+.65)*sin(pi*t)
        p[:,2]+=smooth(t)*(-3 if s==1 else 3)
        r=.075+[2.35,.85,1.0,.8,1.3][j]*(1-t)**1.38
        tube(p,(r,r*1.52),'locks'+str([1,0,0,3,2][j]),wisp,5)
        if j==0 or j==1:
            q=p.copy();q[:,0]+=s*1.56*sin(pi*t)*sin(t*7+.5)
            tube(q,.065+.14*(1-t),'silverm',wisp,3,caps=False)
# Coiled chignon
bun=bone('Chignon',(0,23,76),(0,42,88),'Head')
oval([0,32.8,84.5],[17.5,14,16.9],'locks2',bun,16,9)
for j in (-1,1):
    p=spline([(0,1,26.4),(1.8,12,28),(3,22.5,32.8),(4.8,29,39),(5.7,32.2,49),(3,33,57),(0,33,73)],13)*[j,1,1]
    tube(p,(a([1.9]*13),5.9),'locks0','Head',7,vec=hairNormal(p))
    for k in range(3):
        p=spline([(.5,-45,34.6),(6,-46,32.5),(12,-44,33),(17,-40,39),(21,-37,48),(25,-32,55),(29,-24,61),(33,-15,65),(33,-9,69),(32,-6,75)],23)
        t=seq(23)
        p[:,0]+=k*.72+sin(t*13+k)*1.1
        p[:,1]-=1+sin(t*14+j)
        p[:,2]-=2.4*k*sin(t*pi)
        tube(p*[j,1,1],.05+(.61 if k==0 else .27)*sin(pi*t)**.54,'locks3' if k!=2 else 'silverm','Head',4,caps=False)
for k in range(10):
    t=seq(10)
    angle=.2*pi*k+t*1.35
    u=pi*t
    p=np.stack([17*cos(angle)*sin(u),33+14.1*cos(u),84.5+16.4*sin(angle)*sin(u)],-1)
    tube(p,(.4+2.2*sin(u)**.5,.95+4.65*sin(u)**.55),'locks'+str([0,2,0,1][k%4]),bun,6,vec=unit(p-[0,33,84.5]))
for k in range(3):
    angle=seq(18)*pi*1.65+k*2.09
    tube(np.stack([19*cos(angle),35+8*sin(angle*2+k),84.3+18.8*sin(angle)],-1),.23,'silverm',bun,3,caps=False)

# The forward part is made of short, finer locks rather than a solid fringe.
for s in [-1,1]:
    for j in range(4):
        p=spline([(0.08,-44,35.1),(3,-46.2,33.8),(8,-46.7,32.8),(13,-44,34.6),(17,-40,40),(21,-37,49),(25,-35,55),(31,-29,60),(34,-21,65),(36,-13,72),(33,-11,79)],23)
        q=seq(len(p))
        p[:,0]=s*(p[:,0]+j*.41+sin(q*16+j*.51)*sin(q*pi)*1.55)
        p[:,1]+=sin(j*1.9)*sin(q*15+2.3)-.13*j
        p[:,2]-=sin(q*pi)*(2.35*j+1.77*cos(q*17+s))
        p[:,2]+=1.84*sin(24*q+j*2.4)*smooth((q-.33)/.56)
        tube(p,(.12+.33*sin(pi*q),.15+.85*sin(q*pi)),['locks1','locks3','locks0','locks1','locks3'][j],'Head',4,caps=False,vec=hairNormal(p))
    # Parting at the roots
    for j in range(2):
        p=spline([(0,-46,34.6),(.7,-46,31),(4,-41,26),(6,-34,23),(8,-24,22),(9,-13,23),(7,5,27)],12)
        p[:,0]=s*(p[:,0]+j*.58)
        p[:,1]+=j*3.12
        tube(p,.3+2.23*sin(seq(12)*pi),'locks1' if j!=0 else 'locks3','Head',5,caps=False)
