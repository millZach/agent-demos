"""Santa Elena. In Blender, run with ROOT set to the project containing assets/, quarry.hdr.
Geometry is laid out in metres. The ship faces +X with Three.js Y up.
The small binary contains indexed Blender meshes grouped by material and pivot.
"""
import bpy,bmesh,glob,gzip,struct,json,random
from math import *
from pathlib import Path
from mathutils import Vector
import numpy as np
root=Path(globals().get('ROOT',bpy.path.abspath('//')))
rnd=random.Random(108)
R=rnd.random
V=Vector
def face_reference():
    # Transfer facial planes from Infinite by Lee Perry-Smith (CC BY 3.0).
    # Register using both orbital centres, nose bridge, chin and mouth. The
    # actors retain their skulls, mouth topology, cheeks, eyes and animation.
    from mathutils.bvhtree import BVHTree
    buf=(root/'LeePerrySmith.glb').read_bytes()
    size=struct.unpack('<I',buf[12:16])[0]
    info=json.loads(buf[20:20+size])
    def field(k,m):
        b=info['bufferViews'][k]
        start=28+size+b.get('byteOffset',0)
        return np.frombuffer(buf[start:start+b['byteLength']],dtype='<f4' if k else '<u2').reshape(-1,m)
    u,v,w=field(1,3).T
    x=.046*w+.0061
    y=.012+.054*(v-1.779-.075*(u+.11))
    z=-.0488*(u+.121+.067*(v-1.779))
    face=np.column_stack([x,y,z]).tolist()
    return BVHTree.FromPolygons(face,field(0,3).tolist(),all_triangles=True)
faceScan=face_reference()
def strain_map():
    # Bake a small object-space relief of the exertion pose in millimetres.
    # Red/green store signed slopes over the face projection, blue stores cavity.
    # Apply the same displacement to the corresponding facial key below.
    import zlib
    N=512
    y,z=np.mgrid[-124:76:complex(N),-100:100:complex(N)]
    d=np.abs(z)
    def bell(x,w):return np.exp(-(x/w)**2)
    def groove(x,w):
        return -.68*bell(x,w)+.244*bell(x-2*w,w*1.61)+.129*bell(x+1.94*w,w*1.32)
    streak=.28*np.sin(z*.962+y*.273)+.26*np.cos(y*1.73+z*.077)
    u=d-(9.3-.463*y-.00152*y*y)+.24*streak
    smile=groove(u,1.41)*bell(y+46.,16.)
    malar=bell(y+13.,10.)*bell(d-42.,15.)
    eyeLine=y-1.1-.026*(d-34.)**2+.3*streak
    folds=.429*groove(eyeLine,1.19)+.31*groove(eyeLine+3.56,1.1)
    folds*=bell(d-36.,12.)
    crease=groove(y-20.4+.023*(d-33.)**2+.22*streak,1.16)*bell(d-34.,12.)
    for h,m in [(8.,-.48),(11.,-.09),(14.,.218)]:
        diff=y-h-m*(d-51.)+.37*streak+.009*(d-51.)**2
        crease+=.615*groove(diff,.86)*bell(d-53.,7.4)
    forehead=groove(d-3.8-.18*(y-26.)+.22*streak,1.12)*bell(y-30.,11.)
    for i in range(3):
        forehead+=.384*bell(z,36.)*groove(y-40.-6.6*i+1.74*np.sin(z*.144+i*.462)+.38*streak,.84)
    chin=groove(y+73.4+.0038*d**2,1.25)*bell(z,17.)
    grain=np.random.default_rng(1841).normal(.0,.038,(N,N))
    field=1.16*smile+.92*malar+.852*forehead+1.23*folds+.654*crease+.462*chin+grain
    dy,dz=np.gradient(field,200/(N-1))
    cavity=np.clip(.834+field*.432-malar*.382,.193,.986)
    pix=(np.clip(np.stack([.5-.91*dz,.5-.91*dy,cavity],axis=-1),0,1)*255+.5).astype('uint8')
    def chunk(id,data):return struct.pack('>I',len(data))+id+data+struct.pack('>I',zlib.crc32(id+data))
    buf=b''.join(bytes([0])+row.tobytes() for row in pix[::-1])
    data=bytes.fromhex('89504e470d0a1a0a')+chunk(b'IHDR',struct.pack('>IIBBBBB',N,N,8,2,0,0,0))
    data+=chunk(b'IDAT',zlib.compress(buf,6))+chunk(b'IEND',b'')
    path=root/'strain.png'; path.write_bytes(data)
    tex=bpy.data.images.load(str(path),check_existing=True)
    tex.reload();tex.colorspace_settings.name='Non-Color';tex.pack()
    # Sample only the face region from the two CC0 MakeHuman skin maps.
    # Align to our different nose, eye and jaw landmarks. The wrinkle normal
    # texture carries only expression-specific changes, never albedo.
    H=512
    def sample(file):
        atlas=bpy.data.images.load(str(root/file),check_existing=True)
        atlas.colorspace_settings.name='Non-Color'
        w,h=atlas.size
        buf=np.empty(w*h*4,dtype=np.float32)
        atlas.pixels.foreach_get(buf)
        a=buf.reshape(h,w,4)[:,:,:3]
        X=np.interp(y,[-124,-110,-90,-63,-31,0,12,34,76],[21,37,57,86,116,146,158,181,222])
        Y=z*(1.027+.227*(d/82.)**2)
        hU=np.clip((446.-110.*X/245.)/448.,.756,.989)
        hV=np.clip(1.-(231.+110.*Y/245.)/448.,.364,.613)
        x0=(hU*w).astype(int);y0=(hV*h).astype(int)
        fx=(hU*w-x0)[...,None];fy=(hV*h-y0)[...,None]
        result=(a[y0,x0]*(1-fx)+a[y0,x0+1]*fx)*(1-fy)+(a[y0+1,x0]*(1-fx)+a[y0+1,x0+1]*fx)*fy
        bpy.data.images.remove(atlas)
        return result
    dry=sample('pores.png')
    bristle=sample('stubble.png')
    def smoothstep(a,b,x):
        k=np.clip((x-a)/(b-a),0.,1.)
        return k*k*(3.-2.*k)
    weight=.151+.75*(1.-smoothstep(-81.,-52.,y-.71*d))
    image=dry*(1.-weight[...,None])+bristle*weight[...,None]
    # Use the colour variation from the same scan without its original eyes or lips.
    ref=bpy.data.images.load(str(root/'Map-COL.jpg'),check_existing=True)
    ref.colorspace_settings.name='Non-Color'
    refW,refH=ref.size
    raw=np.zeros(refW*refH*4,dtype='f')
    ref.pixels.foreach_get(raw)
    raw=raw.reshape(refH,refW,4)[:,:,:3]
    ix=np.clip(221.-z*(.891+.241*(d/71.)**2),96.,352.)
    iy=np.interp(y,[-124,-102,-63,-34,-21,12,31,76],[274,250,208,182,169,132,115,63])
    tone=raw[((1.-iy/444.)*refH).astype(int),(ix*refW/444.).astype(int)]
    bpy.data.images.remove(ref)
    # The weathering follows the local contours without crossing the eyes or lip seam.
    mask=.754*(1.-bell(y-12.,10.)*bell(d-33.,21.))*(1.-bell(y+62.,12.)*bell(z,27.))
    image=image*(1.-mask[...,None])+tone*np.array([.932,.856,.777])*mask[...,None]
    base=image.mean(axis=2)
    lo=base.copy()
    for shift in (1,2,4,10):
        lo=.25*(np.roll(lo,shift,0)+np.roll(lo,-shift,0)+np.roll(lo,shift,1)+np.roll(lo,-shift,1))
    contrast=np.clip(1.+1.175*(base-lo),.528,1.22)
    image*=contrast[...,None]
    pix=(np.clip(image,0.,1.)*255+.5).astype('uint8')
    buf=b''.join(bytes([0])+row.tobytes() for row in pix[::-1])
    data=bytes.fromhex('89504e470d0a1a0a')+chunk(b'IHDR',struct.pack('>IIBBBBB',H,H,8,2,0,0,0))
    data+=chunk(b'IDAT',zlib.compress(buf,6))+chunk(b'IEND',b'')
    path=root/'weathered.png';path.write_bytes(data)
    shade=bpy.data.images.load(str(path),check_existing=True)
    shade.reload();shade.pack()
    return field
relief=strain_map()
def mix(a,b,f):return a+(b-a)*f
def sat(x):return min(1,max(0,x))
def ease(x):
    f=sat(x)
    return f*f*(3-2*f)
# Work in an isolated scene, leaving other open scenes alone.
name='Santa Elena III'
if name not in bpy.data.scenes: bpy.data.scenes.new(name)
scene=bpy.context.window.scene=bpy.data.scenes[name]
for obj in list(scene.objects):bpy.data.objects.remove(obj,do_unlink=True)
palette=dict(walnut='784129',tar='281b14',rail='482615',teak='bd8a56',planks='ab774e',mahogany='922e20',blue='152934',gold='cd863a',gilt='efd084',coal='110e0b',glass='ffaf56',iron='262429',cord='93714a',oak='ad652f',copper='78503d',bone='c4a885',skin='b97350',lip='904836',hair='2a1b15',brow='33221a',eye='b7a695',cloth='d5c4a6',belt='42271c',cuff='c5b693',hose='343338',sash='8d211b',boot='2f2018',coat='203a4b',lace='d7b892')
parts={}; offsets={};tag='stern'
def part(name,off=(0,0,0)):
    global tag
    tag=name;offsets[tag]=off
def bucket(m):
    return parts.setdefault((tag,m),[[],[],[],[]])
def patch(m,n,k,fn,flip=False):
    verts,uv,sh,faces=bucket(m);a=len(verts)
    for j in range(k+1):
        for i in range(n+1):
            p=fn(i/n,j/k)
            verts.append(p[:3]);uv.append(p[3:5] if len(p)>4 else (i/n,j/k));sh.append(p[5] if len(p)>5 else 1.)
            if i and j:
                q=a+j*(n+1)+i;f=(q-n-2,q-n-1,q,q-1)
                faces.append(f[::-1] if flip else f)
def box(m,x,y,z,w,h,d,yaw=0,tilt=0,tint=1.):
    # Duplicated face edges ensure crisp corners and continuous grain along each strake.
    verts,uv,sh,faces=bucket(m);c,s=cos(yaw),sin(yaw);ct,st=cos(tilt),sin(tilt)
    pts=[]
    for i in range(8):
        X=(i%2-.5)*w;Y=((i//2)%2-.5)*h;Z=(i//4-.5)*d
        X,Y=ct*X-st*Y,st*X+ct*Y
        pts.append((x+X*c+Z*s,y+Y,z+Z*c-X*s))
    for j,ids in enumerate([(0,2,3,1),(4,5,7,6),(0,1,5,4),(2,6,7,3),(0,4,6,2),(1,3,7,5)]):
        a=len(verts)
        for q in ids:
            X,Y,Z=pts[q];verts.append((X,Y,Z))
            uv.append(((Z if j>3 else X)*.315,(Z if j in (2,3) else Y)*.54))
            sh.append(tint)
        faces.append((a,a+1,a+2,a+3))
def path(m,pts,rad,n=7,tint=1.,caps=True):
    pts=[V(p) for p in pts];b=None;vs,uv,sh,fs=bucket(m);start=len(vs)
    for j,p in enumerate(pts):
        a=(pts[min(j+1,len(pts)-1)]-pts[max(0,j-1)]).normalized()
        if b is None:b=a.orthogonal().normalized()
        c=a.cross(b).normalized();b=c.cross(a).normalized()
        rr=rad[j] if isinstance(rad,(tuple,list)) else rad
        for i in range(n):
            u=i*tau/n
            vs.append(tuple(p+(b*cos(u)+c*sin(u))*rr));uv.append((j/len(pts),i/n));sh.append(tint)
            if j:
                q=start+j*n+i;l=start+j*n+(i+1)%n
                fs.append((q-n,l-n,l,q))
    if caps:
        fs.append(tuple(reversed(range(start,start+n))));fs.append(tuple(range(len(vs)-n,len(vs))))
def rod(m,a,b,r,n=7):path(m,[a,b],r,n)
def oval(m,x,y,z,w,h,d,n=10,k=7,tint=1.):
    def fn(u,v):
        a=u*tau;b=(v-.5)*3.139
        return (x+w*cos(a)*cos(b),y+h*sin(b),z+d*sin(a)*cos(b),u,v,tint)
    patch(m,n,k,fn,True)
def lathe(m,x,y,z,profile,n=16,fold=0):
    def fn(u,v):
        i=round(v*(len(profile)-1));p=profile[i];a=tau*u
        Y,r=p[:2];d=p[2] if len(p)>2 else r;cx=p[3] if len(p)>3 else 0
        w=1+fold*(.46*sin(a*11+v*3)+.34*sin(a*17-v*4)+.21*cos(a*7+3*sin(v*8)))
        light=.95
        if m=='skin' and tag=='body':
            light=.38+.29*ease((Y-.328)/.156)-.36*ease((Y-.51)/.098)+.042*sin(11*a+v)
            w+=.012*sin(9*a+v*2)
        if tag=='body' and m=='cloth':
            Y-=.047*ease((Y-.402)/.143)*abs(sin(a))**2
        if m in ('cloth','hose','sash','cuff'):
            stress=sin(v*pi)**.5
            ridge=.034*sin(a*6+v*23+2*cos(4*a))+.025*sin(v*36+4*sin(a*3-v*3))+.012*sin(v*74+3*cos(6*a))
            w+=ridge*stress
            Y+=stress*.008*sin(3*a+v*5)
            light=min(1.,.79+ridge*2.8+.54*(w-1))
        return (x+cx+w*r*cos(a),y+Y,z+w*d*sin(a),u,v,light)
    patch(m,n,len(profile)-1,fn,True)
def bead(m,x,y,z,h,r):
    lathe(m,x,y,z,[(h*a,r*b) for a,b in [(0,.94),(.08,1),(.12,.73),(.23,.91),(.32,.66),(.6,.46),(.79,.68),(.86,1),(1,1)]],8)
def spiral(p,m,r=.037):
    path(m,p,r,6)
def decorate(x,z,y,w,side):
    for t in [-1,1]:
        pts=[]
        for j in range(24):
            a=j/23*1.65*pi;b=(1-j/28)
            pts.append((x+t*w*(.58-.51*cos(a)*b),y+.32*w*sin(a)*b,z+side*.06))
        spiral(pts,'gold',.032)
    oval('gilt',x,y,z+.06*side,.071,.123,.044)
def width(x):
    return 5.43*(1-.342*max(0,-x/19)**3-.975*max(0,x/20.25)**3.52)
def sheer(x):return 1.4*max(0,-x/19)**2.4+.98*max(0,x/20)**3
def deck(x):return 4.2+sheer(x)
def beam(x,y):
    t=sat((y+4.17-.52*sheer(x))/8.35)
    return width(x)*(.047+.965*sqrt(max(.001,1-(1-t)**3.21))-.092*ease((t-.63)/.37))
def sheerline(x,h):return h+sheer(x)*(.57+.43*sat((h+3.35)/6))
def sidecurve(x,h):
    Y=sheerline(x,h)
    return x+(.25+.98*sat((h+2)/7))*max(0,x/20.3)**6-.82*sat((h+3)/9)*max(0,-x/19)**7,Y,beam(x,Y)
def hull(side):
    part('stern' if side<0 else 'bow')
    start,end=(-19.,1.5) if side<0 else (1.5,20.25)
    for s in (-1,1):
        # Planks on the curved hull. End grain converges to the rising stem.
        levels=[-4.13,-3.98,-3.79,-3.55,-3.27,-2.92,-2.6,-2.25,-1.91,-1.56,-1.23,-.87,-.51,-.14,.22,.57,.9,1.23,1.54,1.84,2.15,2.46,2.77,3.09,3.42,3.74,4.08,4.38,4.67,4.98,5.17]
        for j,(a,b) in enumerate(zip(levels,levels[1:])):
            m='copper' if a<-.85 else 'tar' if a<.22 else 'walnut' if a<1.53 else 'teak' if a<3.1 else 'blue' if a<3.74 else 'mahogany'
            val=.68+R()*.34
            def plank(u,v):
                x=mix(start,end,u);h=mix(a,b,v)
                f=(1-u if side>0 else u)**28
                x+=f*(1.24*sin(1.031*h+2*s)+.32*cos(3.26*h)+.176*cos(16.9*h))
                X,Y,Z=sidecurve(x,h);c=sin(pi*v)**.14
                return X,Y,s*(Z+.018*c),X/8+.218*j,.19+.033*v,val*(.44+.56*c)
            patch(m,47,3,plank,s<0)
        for h,rad,m in [(-.5,.092,'tar'),(.33,.145,'tar'),(.53,.044,'copper'),(1.37,.165,'rail'),(1.57,.061,'gold'),(3.09,.129,'rail'),(3.25,.072,'gold'),(3.68,.079,'gilt'),(4.1,.121,'rail'),(4.94,.069,'gold'),(5.18,.128,'oak')]:
            pts=[]
            for i in range(53):
                x=mix(start,end,i/52);X,Y,Z=sidecurve(x,h);pts.append((X,Y,s*(Z+.07)))
            path(m,pts,rad,9)
        for i in range(26):
            x=mix(start,end,(i+.32)/26);X,Y,Z=sidecurve(x,5.18)
            box('oak',X,Y-.5,s*(Z-.094),.115,1.23,.145)
            if x< -9.65:continue
            h=.4+.39*ease((x-11)/6)
            bead('rail',X,Y,s*Z,h,.072)
            if x<19.41:
                x2=x+(end-start)/26;X2,Y2,Z2=sidecurve(x2,5.18)
                rod('oak',(X,Y+h,s*Z),(X2,Y2+.4+.39*ease((x2-11)/6),s*Z2),.069)
        for i in range(9):
            x=-17.32+i*2.124 if side<0 else 2.69+i*1.91
            X,Y,Z=sidecurve(x,2.32)
            slope=(sidecurve(x+.12,2.32)[2]-sidecurve(x-.12,2.32)[2])/.24
            yaw=-atan(s*slope)
            def face(m,du,dv,off,w,h,d):
                box(m,X+du*cos(yaw)+off*s*sin(yaw),Y+dv,s*Z-du*sin(yaw)+off*s*cos(yaw),w,h,d,yaw)
            face('coal',0,0,.033,1.05,1.04,.084)
            for q in [-1,1]:
                face('rail',.534*q,0,.091,.074,1.05,.135)
                face('oak',0,.526*q,.077,1.154,.063,.112)
                face('mahogany',0,.485*q,.115,.985,.048,.062)
                face('iron',.31*q,.61,.26,.083,.07,.53)
            face('walnut',0,.57,.295,1.096,.084,.56)
            if x<15.6:decorate(X,s*(beam(x,Y+1.17)+.114),Y+1.16,.73,s)
        # Torn frames and broken strakes in clusters around the fault.
        for j in range(7):
            h0=R()*7.2-3.47
            for n in range(1+int(R()*3)):
                y=h0+n*.195
                z=beam(1.5,y)*s
                reach=.163+1.19*R()**1.6
                hy=(R()-.56)*1.17
                path('teak' if n==0 else 'walnut',[(1.5+side*.8,y,z*.96),(1.52,y+hy*.24,z*.97),(1.5-side*reach,y+hy,z*.93+R()*.34)],[.139,.087+.049*R(),.027],5)
        for j in range(3):
            x=1.5+side*(.34+j*.62)
            pts=[]
            for i in range(22):
                y=-3.95+i*.38
                if i>8 and j==0:x-=side*.094
                pts.append((x,y,s*(beam(x,y)-.27)+.28*sin(1.64*y+j)))
            path('oak',pts[:13+j*4],.18,8)
        for j in range(4):
            x=1.5+side*(.4+R()*1.1);y=4.33-.26*j;z=s*(3.88+R()*.7)
            path('cord',[(x-side*2.63*u,y-(1.74+j*1.27)*u-.4*sin(4*u),z+.34*sin(6*u+.75*j)) for u in np.linspace(0,1,15)],.038,5)
        for i in range(12):
            x=mix(start,end,(i+.23)/12)
            pts=[]
            for j in range(13):
                X,Y,Z=sidecurve(x,-4+j*.684);pts.append((X,Y,s*(Z-.16)))
            path('rail',pts,.152,6)
    for i in range(42):
        z=(i-20.5)*.251
        def board(u,v):
            x=mix(start,end,u);zz=z+(v-.5)*.249
            offset=.64*sin(z*1.12)+1.13*sin(z*1.83+1.24)+.47*cos(i*4.93)+.214*cos(12.44*v)*cos(6.44*i)
            x+=offset*(1-u if side>0 else u)**9
            occl=1-.51*ease((abs(zz)-3.9)/1.2)-.42*exp(-((x+2.16)**2+zz**2)*1.72)
            rim=sat(sin(v*pi)*16)
            wear=(.88+.105*cos(i*9.8)+.076*sin(i*2.3+x*.91))*max(.15,occl)*(.42+.58*rim)
            return x,deck(x)-.007*(1-rim),min(beam(x,deck(x)),max(-beam(x,deck(x)),zz)),x/2.61+i*.281,(i+.036+v*.935)/13,wear
        patch('planks',42,3,board,True)
    for h in [-2.21,1.02,3.58]:
        patch('tar',28,3,lambda u,v:(mix(start,end,u),h,beam(mix(start,end,u),h)*(.94*(2*v-1)),2*u,v),True)
    for j in range(-3,4):box('oak',1.5+side*2.48,3.94,j*1.26,4.35+1.96*R(),.25,.24,0,.012*R())
    tip=start if side<0 else end
    patch('walnut',13,38,lambda u,v:(sidecurve(tip,mix(-4.139,5.17,v))[0],sheerline(tip,mix(-4.139,5.17,v)),(2*u-1)*sidecurve(tip,mix(-4.139,5.17,v))[2],u,v*3),side>0)
    path('tar',[(1.5,-4.08,0),(tip*.75,-4.08,0),(tip,-3.4,0)],.261)
def pane(x,y,z,w,h,a):
    c,s=cos(a),sin(a)
    def rect(m,u,v,d,W,H,l):
        box(m,x+c*u+s*d,y+v,z-s*u+c*d,W,H,l,a)
    rect('coal',0,0,0,w+.16,h+.17,.097);rect('glass',0,0,.061,w,h,.046)
    levels=bucket('glass')[2];levels[-24:]=[.365+.62*(.5+.5*sin(x*2.3+y*4.1+z*2.793)) if x<-10 else .43]*24
    if sin(x*1.64+z*2.08+y*3.13)>.25 and x<-10:
        for a in [-1,1]:
            w0=w*(.17+.31*(.5+.5*sin(z*2+x)))
            rect('tar',a*(w-w0)*.5,0,.089,w0,h,.04)
    for j in [-1,0,1]:
        rect('gold' if j else 'rail',w*.52*j,0,.116,.067 if j else .032,h+.13,.083)
        rect('gold' if j else 'rail',0,h*.51*j,.114,w+.11,.091 if j else .041,.074)
    for j in [-1,1]:
        rect('rail',.25*j*w,0,.105,.019,h,.055)
        rect('rail',0,.25*j*h,.102,w,.019,.055)
    rect('gilt',0,h*.5+.084,.1,w+.23,.043,.175)
def gallery():
    part('stern')
    # Gilded double quarter galleries. Rail tops sweep up toward the transom.
    def edge(x):return beam(x,7.4)+.19+.216*sat((-x-10)/7)
    for s in [-1,1]:
        def facade(u,v):
            x=mix(-19.67,-9.53,u)
            return (x,mix(deck(x)-.29,7.5,v),s*edge(x),x/5,v,.9)
        patch('mahogany',36,8,facade,s>0)
        for y,r,m in [(5.64,.16,'rail'),(5.88,.073,'gold'),(6.02,.058,'gilt'),(7.12,.1,'gold'),(7.42,.21,'rail'),(7.61,.069,'gilt'),(8.39,.071,'gold'),(8.54,.106,'oak')]:
            pts=[]
            for j in range(25):
                x=mix(-19.73,-9.53,j/24);pts.append((x,y+.66*max(0,-(x+14.6)/5.1)**2 if y>8 else y,s*(edge(x)+.086)))
            path(m,pts,r,9)
        for j in range(9):
            x=-19.05+j*.99;z=s*(edge(x)+.039)
            pane(x,6.586,z,.687,.886,(pi if s<0 else 0)-s*.174)
            for off in [-.441,.441]:bead('gold',x+off,5.99,z,1.142,.085)
        for i in range(32):
            x=-19.51+i*.318;h=.85+.66*max(0,-(x+14.6)/5.1)**2
            bead('gold' if i%3==0 else 'oak',x,7.59,s*(edge(x)+.067),h,.078)
        for j in range(9):
            x=-9.36+j*.303;y=7.245-j*.327;z=s*3.58
            box('oak',x,y,z,.364,.142,1.58)
            box('gold',x+.168,y-.02,z,.041,.066,1.6)
            for k in [-1,1]:
                bead('rail',x,y,z+k*.717,.84,.059)
                if j==0:
                    rod('oak',(x-.27,y+.98,z+k*.717),(x+2.7,y-2.047,z+k*.717),.075,10)
                    rod('rail',(x-.27,y-.17,z+k*.717),(x+2.7,y-3.12,z+k*.717),.122)
    patch('planks',25,12,lambda u,v:(mix(-19.59,-9.51,u),7.4,edge(mix(-19.59,-9.51,u))*(2*v-1),u*1.3,v*2.45),True)
    box('mahogany',-9.78,5.91,0,.42,3.02,9.11)
    for z in [-1.92,1.92]:pane(-9.49,5.94,z,1.11,1.21,pi/2)
    for z in [-2.73,-.98,.98,2.73]:bead('gold',-9.42,4.56,z,2.72,.093)
    for y in [4.78,7.19,7.38]:box('oak',-9.46,y,0,.33,.149,9.22)
    for j in range(-4,5):box('walnut',-9.463,5.74,j*.17,.184,2.45,.165)
    for y in [4.83,6.37,6.79]:box('iron',-9.344,y,0,.048,.094,1.58)
    oval('gilt',-9.25,5.62,-.49,.089,.081,.079)
    for j in range(-9,10):bead('oak',-9.503,7.452,j*.275,.973,.079)
    box('oak',-9.52,8.49,0,.226,.172,5.32)
    # Transom light wells and sunburst carving.
    box('blue',-19.64,6.91,0,.39,3.77,7.64)
    for j in range(-4,5):
        pane(-19.88,6.59,j*.817,.585,.885,-pi/2)
        if abs(j)<=3:pane(-19.88,5.08,j*.853,.565,.66,-pi/2)
    for y in [4.55,5.61,5.86,7.19,7.46,8.19,8.64]:
        path('gold',[(-19.99,y+.18*(j/16)**2,.24*j) for j in range(-16,17)],.081,8)
    for j in range(-4,5):
        for s in [-1,1]:
            pts=[]
            for i in range(29):
                a=i/28*tau;q=.39*(1-i/33);pts.append((-20.054,7.86+q*sin(a),j*.816+s*(.32-q*cos(a))))
            path('gilt',pts,.031,6)
    oval('blue',-19.836,8.73,0,.275,1.363,1.514,24,16)
    for j in range(38):
        a=tau*j/38;r=1.3 if j%2==0 else .91
        rod('gold',(-20.125,8.76+.455*sin(a),.455*cos(a)),(-20.085,8.76+r*sin(a),r*cos(a)),[.073,.006])
    oval('gilt',-20.201,8.76,0,.154,.464,.464,22,13)
    rod('rail',(-18.41,7.33,0),(-20.22,14.53,0),[.152,.061],14)
    for s in [-1,1]:
        for x in [-18.95,-10.15]:rod('gold',(x,7.38,s*beam(x,7.4)),(x,9.075,s*beam(x,7.4)),.06)
    box('oak',-11.09,7.91,0,.251,1.045,.296)
    rod('gold',(-11.545,8.416,0),(-10.89,8.416,0),.103)
def fore():
    part('bow')
    path('rail',[(18.83,-3.68,0),(20.3,.1,0),(21.57,5.44,0),(23.6,7.27,0)],[.39,.32,.218,.109],14)
    rod('oak',(13,4.17,0),(30.33,10.5,0),[.27,.093],16)
    for j in range(19):
        x=18.6+j*.611;y=4.17+(x-13)*.365
        rod('tar',(x,y,0),(x+.128,y+.047,0),.242-j*.0077,12)
    for s in [-1,1]:
        for j in range(5):
            pts=[]
            for k in range(23):
                u=k/22
                pts.append((15.1+8.2*u,3.44+j*.409-.42*sin(u*pi)+u**2.8*3.1,s*(.18+2.96*(1-u)**1.7)))
            path('gold' if j%2 else 'rail',pts,.084,8)
        for i in range(11):
            x=20.9+i*.235;y=4.47+i*.245;z=s*(.24+.084*sin(i*.36))
            path('gilt',[(x,y,z),(x-.5,y+.49,z*1.25),(x-.83,y+.94,z*1.44)],[.13,.094,.013])
        path('gold',[(23.14,6.61,.14*s),(23.64,7.11,.21*s),(23.86,7.61,.19*s),(24.4,7.52,.19*s)],[.214,.161,.18,.021],11)
        rod('cord',(18.,4.7,1.48*s),(29.01,10.072,0),.047)
    rod('tar',(20.51,.48,0),(28.17,9.77,0),.074)
def furnishings():
    for x in [-4.64,4.25]:
        part('bow' if x>0 else 'stern')
        y=deck(x)+.13
        box('coal',x,y,-.24,3.91,.24,2.44)
        for i in range(-10,11):box('oak',x+i*.184,y+.126,-.24,.068,.083,2.49)
        for i in range(-7,8):box('oak',x,y+.126,-.24+i*.166,3.89,.083,.065)
        for s in [-1,1]:
            box('teak',x,y+.132,-.24+s*1.34,4.06,.139,.18)
            box('teak',x+s*1.98,y+.132,-.24,.15,.143,2.78)
    for x,z in [(-6.29,-3.75),(-5.92,-2.9),(-5.25,-3.5),(-6.5,3.87),(-14.58,-2.7),(-15.75,-2.45),(5.56,-3.83),(6.44,-3.37),(7.84,3.48),(13.,2.11)]:
        part('stern' if x<0 else 'bow')
        y=7.4 if x< -10 else deck(x)
        lathe('walnut',x,y,z,[(0,.344),(.27,.399),(.52,.421),(.76,.41),(1,.353),(1.01,.008)],24)
        for j in range(20):
            a=tau*j/20
            path('rail',[(x+sin(a)*r,y+h,z+cos(a)*r) for h,r in [(0,.344),(.27,.4),(.52,.421),(.76,.41),(1,.353)]],.008,4)
        for dy,r in [(.044,.367),(.236,.41),(.717,.428),(.914,.384)]:rod('iron',(x,y+dy,z),(x,y+dy+.054,z),r,24)
    for j in range(10):
        x=-7+j*2.3;z=(-1 if j%2 else 1)*(beam(x,deck(x))-.914)
        part('stern' if x<1.5 else 'bow')
        y=deck(x)
        path('cord',[(x+(.177+.00099*i)*cos(.14*i),y+.055+.019*sin(i*.016),z+(.177+.00099*i)*sin(.14*i)) for i in range(300)],.023,5)
    # Ship's boat, with clinker planks, internal frames and oars on chocks.
    for s in (-1,1):
        for i in range(9):
            a=i/9
            def dinghy(u,v):
                x=-1.25+4*(u-.5);k=(u-.5)*2;l=a+v*.108
                return x,4.72+1.04*l+.43*k*k,-1.63+s*(1-k**2)*(.12+.88*sqrt(l)),u,.21+v*.039,.76+v*.24
            part('stern');patch('gold' if i==8 else 'walnut',24,2,dinghy,s<0)
        path('rail',[(-1.25+2*k,5.79+.43*k*k,-1.63+s*(1-k*k)) for k in np.linspace(-1,1,27)],.068)
    for dx in [-1.18,-.54,.25,1.05]:
        box('oak',-1.25+dx,5.61,-1.63,.23,.08,1.78*(1-(dx/2)**2))
        box('tar',-1.25+dx,4.594,-1.63,.143,.39,1.52)
    for x in [-3.04,-2.83]:rod('planks',(x,5.67,-1.86),(x+3.7,6.036,-1.38),.048)

def crew():
    # Head dimensions in the original Blender Studio sheet, converted to local metres.
    with bpy.data.libraries.load(str(next(root.glob('assets/*/*.blend')))) as (a,b):
        b.objects=['GEO-head_animation_realistic']
    head=b.objects[0]
    scene.collection.objects.link(head)
    if head.modifiers: head.modifiers[0].levels=min(2,head.modifiers[0].total_levels)
    bpy.context.view_layer.update()
    dep=bpy.context.evaluated_depsgraph_get()
    evaluated=head.evaluated_get(dep)
    me=evaluated.to_mesh()
    part('head',(0,1.592,0))
    skin,tex,shade,faces=bucket('skin')
    for v in me.vertices:
        x,y,z=v.co
        X=-.939*y-.031;Y=(z-.293)*.937;Z=.958*x
        if Y<-.127:X*=.87;Z*=.82
        orbit=exp(-((Y-.015)/.014)**2-((abs(Z)-.033)/.021)**2)
        jaw=exp(-((Y+.093)/.049)**2)
        brow=exp(-((Y-.037)/.012)**2-((abs(Z)-.035)/.022)**2)
        X+=.0036*brow-.004*orbit
        Z*=1+.061*jaw
        skin.append((X,Y,Z));tex.append((x+1,z+.5))
        shade.append(.94-.43*orbit-.26*jaw-.23*exp(-((Y+.036)/.009)**2)-.43*ease((Y-.046)/.045)-.09*abs(Z)/.083)
    for p in me.polygons:
        if min(skin[i][1] for i in p.vertices)>-.161:faces.append(tuple(p.vertices))
    evaluated.to_mesh_clear()
    bpy.data.objects.remove(head,do_unlink=True)
    for s in [-1,1]:
        oval('eye',.0776,.013,.0335*s,.0114,.0063,.0134,20,12,.86)
        oval('brow',.0888,.0133,s*.0326,.00158,.00537,.0054,18,10)
        oval('coal',.09,.01365,s*.0326,.00081,.0032,.0032,12,7)
        for q in range(9):
            d=(q-4)*.00076
            path('brow',[(.1003,.025+d,s*(.012-.00069*q)),(.10026,.0293+d,s*.029),(.0929,.032+d*.81,s*.047),(.081,.027+d*.57,s*(.06+.00042*q))],[.00041,.00126,.0011,.00023],4,tint=.48+.46*(q%3)/3)
        oval('brow',.115,-.031,s*.012,.0017,.0018,.0041)
    oval('coal',.09,-.061,0,.0054,.0107,.021,26,14,.18)
    for j in range(8):
        z=(j-3.5)*.00481
        oval('bone',.1018-12*z*z,-.0606,z,.00149,.00451,.00255,12,6,.552)
    for j in range(5):
        path('lip',[(.109-j*.00022,-.055-j*.00034,-.014),(.11-j*.00019,-.055-j*.00034,0),(.109-j*.00022,-.055-j*.00034,.014)],.00067,4)
    # Smooth interpolating curves for locks plastered back by the rain.
    # Locks share a sweep, with finer wet ends sticking to the forehead.
    def tress(pts,r,c,n=4,steps=2):
        P=[V(p) for p in pts]; smooth=[];rad=[]
        for i in range(len(P)-1):
            a,b,d,e=P[max(0,i-1)],P[i],P[i+1],P[min(i+2,len(P)-1)]
            for j in range(steps):
                t=j/steps
                smooth.append(b+.5*t*(d-a+t*(2*a-5*b+4*d-e+t*(3*b-a-3*d+e))))
                rad.append(mix(r[i],r[i+1],t))
        smooth.append(P[-1]);rad.append(r[-1])
        path('hair',smooth,rad,n,tint=c)
    for i in range(118):
        a=mix(.779,tau-.779,i/117)
        z=.081*sin(a);x=.097*cos(a)-.018
        length=.123+.093*R()
        s=1 if z>=0 else -1
        q=R()-.5
        tress([(x*.81,.106,z*.78),(x,.065,z*1.037),(x-.031,.031,z*1.054),(x-.047,-.019,z*1.038),(x-.061+q*.013,-length*.41,z*.91),(x-.089+q*.012,-length*.72,z*.664+.032*q),(x-.117-.031*R(),-length*.884,z*.466+q*.043)],[.0054,.009,.0072,.007,.0058,.0032,.00022],.42+.56*R(),5)
    oval('hair',-.044,.069,0,.111,.061,.0804,42,22)
    for j in range(293):
        z=R()*.153-.0765;q=z/.0765
        Y=.083+.009*R()-.034*q*q+.0036*sin(9*q+.6)
        b=.0024*sin(15*q+.13)+.0042*R()
        brush=.003*sin(15*q)+.0038*R()
        m=.39+.58*R()
        tress([(.089-.045*q*q,Y-.018,z),(.083-.031*q*q,Y+.017,z-.003),(.058-.02*q*q,.123-.049*q*q+b,z+.013),(-.015,.134-.049*q*q+brush,z+.017),(-.071,.115-.047*q*q+b,z+.013),(-.119,.074-.039*q*q+brush,z*.871),(-.139,-.012+.015*R(),z*.637)],[.0013,.0058*m,.0054*m,.0062*m,.0076*m,.0062,.00061],.44+.49*R(),4,3)
    for j in range(139):
        h=R()-.5
        z=.142*h-.007
        g=cos(53*h)
        d=.003+.027*R()+.047*(.5+.5*g)**5
        side=.019+.022*cos(h*17)+R()*.009
        x=.102-7.49*z*z
        k=.49+.4*R()
        tress([(.012,.124,z+.009),(.069,.103+g*.004,z-.014),(x,.082+.009*g,z-.006),(x+.003+.005*R(),.068-d*.36,z+side*.16),(x+.003-.014*R(),.071-d*.77,z+side*.61),(.092-.4*abs(z),.056-d,z+side)],[.0019*k,.0027*k,.0019*k,.0013*k,.00069*k,.00012],.26+.71*R(),4,3)
    for s in (-1,1):
        for i in range(38):
            t=R()
            tress([(.062,.076,s*.063),(.043-.018*t,.043,s*.074),(.028-.021*t,.019,s*.078),(.012+.018*t,-.009,s*.074),(.031-.018*t,-.057*t,s*.068)],[.0026,.0034,.0026,.0016,.00022],.31+.53*R(),4)
    # Loose wet locks trace the temple and turn back over the ear.
    for sign in (-1,1):
        for n in range(89):
            m=R(); h=R()
            x=.039+.042*m
            z=sign*(.086-.036*m*m)
            tress([(.058-.015*h,.106,.044*sign),(x,.085+.01*h,z*.93),(x-.016*h,.049+.021*m,z),(.018+.023*m,.031+.017*h,z*.7+.032*sign),(-.025-.013*m,.029+.016*h,.088*sign),(-.045-.03*m,-.005-.046*h,.078*sign),(-.102-.05*h,-.066-.03*m,.068*sign)],[.00083,.00167,.00253,.00162,.00163,.00109,.00011],.33+.62*R(),4)
    part('queue',(0,1.592,0))
    for j in range(54):
        a=tau*j/53;r=R()
        tress([(-.084,.014,.061*sin(a)),(-.139,-.064+.03*cos(a),.034*sin(a)),(-.172,-.145+.013*cos(a),.018*sin(a)),(-.21,-.19+.021*cos(a),.029*sin(a)),(-.244-r*.057,-.261+r*.064,.031*sin(a+.5))],[.013,.009,.007,.009,.0007],.37+.54*r)
    path('sash',[(-.157,-.117,0),(-.169,-.141,0)],.029,12)
    def brim(u,v):
        t=u*tau;q=.5+.5*cos(3*t+.12);r=.107+(.122-.065*q)*v
        return -.014+cos(t)*r,.061+v*v*(.102*q+.012),sin(t)*r,u,v
    part('hat',(0,1.592,0))
    patch('belt',60,11,brim)
    path('gold',[brim(i/72,1)[:3] for i in range(73)],.0056)
    lathe('belt',-.014,0,0,[(.052,.115,.103),(.135,.116,.104),(.17,.097,.092),(.174,.002,.002)],36,.018)
    part('scarf',(2,1.592,0))
    lathe('sash',-.009,0,0,[(.043,.112,.087),(.051,.119,.095),(.065,.116,.097),(.072,.121,.098),(.09,.117,.096),(.116,.107,.088),(.135,.079,.067),(.145,.003,.001)],36,.039)
    for i in [-1,1]:
        path('sash',[(-.113,.066,0),(-.174,.023,.044*i),(-.23,-.012,.01*i),(-.298,-.04,.059*i)],[.034,.024,.022,.013],5)
    part('beard',(0,1.592,0))
    for s in (-1,1):
        for j in range(184):
            a=R()
            z=s*.062*sin(a*1.571)
            x=.094-.075*a**1.49+.0045*R()
            y=-.088+.057*a*a+.015*R()
            h=.011+.011*R()
            tress([(x,y,z),(x+.002,y-.011,z*1.03),(x-.004,y-h*.72,z*.96),(x-.016+.008*R(),y-h,z*.91)],[.0014,.0018,.0011,.00009],.39+.61*R())
    part('moustache',(0,1.592,0))
    for s in (-1,1):
        for i in range(45):
            j=R()
            y=-.046+.005*j
            tress([(.105,y,s*.002),(.111,y-.003,s*.011),(.106,y-.007-.004*j,s*.019),(.099,y-.011-.003*j,s*.027),(.089,y-.017-R()*.004,s*(.034+.005*j))],[.0012,.00181,.0013,.0011,.00012],.42+.52*R(),4,2)
    # Shape the linen around load lines from the waist, shoulder seams and rolled cuffs.
    palette.update(binding='ccae79',weft='b7a181',nail='bd8263',stitch='7a5d43',blouse='c1ae92',leather='583720',cordage='765333',shadehair='2a180f')
    def soft(points,t):
        i=min(len(points)-2,int(t*(len(points)-1)));f=t*(len(points)-1)-i
        a,b,c,d=[points[max(0,min(len(points)-1,i+k))] for k in [-1,0,1,2]]
        return tuple(B+.5*f*((C-A)+f*((2*A-5*B+4*C-D)+f*(-A+3*B-3*C+D))) for A,B,C,D in zip(a,b,c,d))
    def crease(x):
        return sin(x)+.43*sin(2*x+.85)+.14*cos(3*x+.43)
    part('body',(0,.891,0))
    # Waist to neck. The chest sits forward of the spine and the shoulder line slopes down.
    profile=[(-.051,.134,.178,-.012),(-.007,.148,.191,-.015),(.04,.133,.17,-.01),(.09,.126,.165,-.009),(.131,.136,.179,-.006),(.154,.166,.192,-.008),(.185,.153,.179,-.006),(.224,.141,.172,-.003),(.308,.141,.182,-.004),(.373,.146,.202,.001),(.422,.138,.211,.005),(.461,.126,.206,.005),(.495,.104,.186,-.005),(.536,.09,.148,-.007),(.558,.079,.088,-.004)]
    def blouse(a,v,edge=0):
        y,depth,width,cx=soft(profile,v)
        side=abs(sin(a));front=max(0,cos(a))**6
        g=exp(-((v-.385)/.216)**2)
        stress=(.0059+.00278*g)*crease(12*a+1.75*sin(7*v+2*a)+.57*sin(7*a))*sin(pi*v)**.61
        stress+=g*(.0053*crease(52*v-5.3*cos(3*a+v*7)+3*sin(a*6+1.7))+.003*cos(79*v+a*11))
        stress+=.0022*crease(23*a+22*v+2*sin(3*a-7*v))
        stress-=.005*exp(-((v-.76)/.112)**2)*front
        y+=g*.015*sin(3*a-v*7)-.041*side**2*ease((y-.388)/.117)+.007*sin(a*5+v*6)*sin(pi*v)**2
        return (cx+(depth+stress+edge)*cos(a),y,(width+stress+edge)*sin(a),a/tau*3,v*2.,sat(.76+stress*12.-.18*side**3*ease((v-.46)/.27)-.19*ease((v-.81)/.2)))
    def opening(v):return .017+.425*ease((v-.79)/.191)
    def shirt(u,v):return blouse(opening(v)+(tau-opening(v)*2)*u,v)
    patch('cloth',80,52,shirt,True)
    lathe('skin',.017,0,0,[(.318,.09,.071,.029),(.398,.107,.096,.014),(.462,.105,.097,.008),(.523,.074,.072),(.572,.056,.063),(.632,.053,.061)],32)
    # Bias cut facing, open collar, rolled edge and a knotted kerchief.
    for s in (-1,1):
        def facing(u,v):return blouse(s*(opening(v)+u*.102),v,.004+.002*sin(pi*u))
        patch('cloth',4,42,facing,s>0)
        path('stitch',[blouse(s*(opening(v)+.067),v,.007)[:3] for v in np.linspace(.26,.98,39)],.00144,4)
        def lapel(u,v):
            a=(.47+v*2.69)*s
            x=.008+(.088+.044*u+.019*exp(-v*9))*cos(a)
            y=.571-.077*u+v*.014-(.041+.069*u)*exp(-v*7)+.006*sin(v*13)*u
            z=(.102+.055*u)*sin(a)+.014*s*u
            return x,y,z,u,v,.79+.17*u
        patch('cloth',9,23,lapel,s<0)
        path('cloth',[lapel(1,i/25)[:3] for i in range(26)],.004)
        path('skin',[(.054,.526,.089*s),(.051,.559,.061*s),(.04,.609,.053*s),(.027,.626,.056*s)],[.016,.014,.01,.004])
    for j in range(4):
        r=blouse(.063,.329+j*.092,.009)
        oval('bone',*r[:3],.005,.007,.006,8,6)
    def kerchief(u,v):
        a=tau*u
        r=.111+.014*sin(v*12+a*1.98)+.005*sin(a*9+v*6)+.041*max(0,cos(a))**4-.022*v
        return .014+r*cos(a),.469+v*.083-.088*max(0,cos(a))**5+.013*sin(a*3),r*1.07*sin(a),u,v,.586+v*.26+.12*sin(13*v+a*2)
    part('kerchief',(0,.891,0))
    patch('sash',46,12,kerchief,True)
    oval('sash',.169,.408,0,.026,.029,.034,18,14)
    for s in (-1,1):
        def strip(u,v):
            return .176+.009*cos(v*9+u*3),.418-v*(.103+.011*s),s*(.015+.048*v+.032*(u-.5)+.013*sin(v*5)),u,v,.69+.21*cos(u*6)
        patch('sash',6,16,strip)
    part('body',(0,.891,0))
    lathe('sash',-.004,0,0,[(-.034,.152,.193),(-.015,.16,.202),(.009,.153,.195),(.018,.16,.202),(.05,.147,.184),(.081,.151,.188),(.092,.146,.186),(.11,.154,.194),(.124,.145,.184)],54,.036)
    def strap(u,v):
        a=u*tau
        return -.006+.173*cos(a),.005+.064*v-.011*sin(a)+.008*cos(2*a),.206*sin(a),u*4,v,.83+.16*cos(v*tau)
    patch('belt',60,4,strap,True)
    for v in (.087,.911):path('leather',[strap(i/64,v)[:3] for i in range(65)],.0026,4)
    path('gold',[(.171,.014,-.041),(.171,.079,-.041),(.171,.079,.041),(.171,.014,.041),(.171,.014,-.041)],.0064,8)
    path('gold',[(.17,.046,-.045),(.18,.047,.011)],.004)
    for i in range(4):
        a=.38+i*.157
        oval('copper',-.006+.174*cos(a),.038,.208*sin(a),.004,.006,.005,8,5)
    oval('hose',-.021,-.045,0,.133,.102,.176,28,14,.69)
    part('vest',(2,.891,0))
    for s in [-1,1]:
        def vest(u,v):
            gap=.131+.54*ease((v-.64)/.36)
            a=(gap+u*(pi-gap+.021))*s
            b=list(blouse(a,.016+.94*v,.013))
            b[1]-=(.032+.079*max(0,cos(a))**4)*(1.-v)**4
            b[1]+=.009*sin(v*7.4+u*2.)
            b[0]+=.028*cos(a)*exp(-((v-.173)/.201)**2)
            b[2]+=.025*sin(a)*exp(-((v-.173)/.201)**2)
            return b
        patch('coat',34,35,vest,s>0)
        for i in (.0,.016):path('leather',[vest(i,t)[:3] for t in np.linspace(0,1,40)],.0041)
        for j in range(9):
            x,y,z=vest(.027,j*.086+.061)[:3]
            oval('gold',x+.006,y,z,.008,.008,.008,10,7)
    # Wide breeches over the hips taper into gathered knees and soft leather boots.
    def tailored(tag,mat,profile,location,tension,n=40):
        part(tag,location)
        def seam(u,v):
            a=u*tau
            y,w,d,c=soft(profile,v)
            dr=tension*(.0058*crease(9*a+2.4*sin(4*v+2*a))+.0045*crease(v*38.4+3.2*sin(a*2.8-v*4.1))+ .0023*sin(29*a-7*v))
            dr*=.38+sin(pi*v)**.6
            h=.008*sin(4*a+v*6)*tension*sin(pi*v)
            return c+(w+dr)*cos(a),y+h,(d+dr)*sin(a),u*2.5,v*1.65,sat(.755+16*dr-.21*cos(v*pi)**10)
        patch(mat,n,36,seam,True)
        return seam
    thigh=tailored('thigh','hose',[(-.061,.065,.069,-.014),(-.013,.127,.094,-.015),(.066,.13,.112,-.005),(.167,.119,.102,0),(.243,.102,.094,0),(.285,.099,.087,.008),(.313,.091,.087,0),(.352,.093,.084,0),(.373,.078,.074,.008),(.404,.073,.071,.002),(.451,.057,.05,0),(.47,.025,.023,0)],(0,.86,.115),.84)
    for v in (.692,.752):path('hose',[thigh(i/42,v)[:3] for i in range(43)],.006)
    calf=tailored('calf','boot',[(-.043,.038,.044,0),(.008,.066,.064,0),(.043,.077,.078,0),(.081,.065,.065,0),(.143,.074,.064,-.009),(.199,.069,.065,-.006),(.28,.05,.047,0),(.313,.052,.049,.003),(.346,.049,.047,0),(.379,.054,.053,0),(.409,.053,.049,0),(.431,.048,.044,0)],(0,.456,.115),.39)
    lathe('leather',0,0,0,[(.022,.078),(.031,.081),(.073,.075),(.085,.072),(.091,.064)],36,.04)
    for i in range(3):lathe('boot',0,0,0,[(.292+i*.031,.052),(.31+i*.031,.055),(.321+i*.031,.05)],22,.063)
    sleeve=tailored('upper','cloth',[(-.075,.015,.016,0),(-.057,.055,.059,0),(-.025,.071,.077,0),(.026,.074,.078,0),(.077,.073,.072,.002),(.126,.072,.071,.004),(.182,.074,.072,.004),(.203,.072,.073,.002),(.228,.079,.079,0),(.267,.071,.072,0),(.293,.067,.069,0),(.326,.063,.061,0),(.35,.055,.058,0),(.365,.032,.034,0)],(0,1.336,.22),.717,48)
    for v in [.27,.34]:
        path('cloth',[sleeve(v,i/25)[:3] for i in range(2,21)],.0038)
    for k in range(3):
        def cuff(u,v):
            a=u*tau;y=.26+.023*k+.038*v+.011*sin(a*2.1+.56*k)
            r=.077-.002*k+.004*sin(v*pi)+.004*cos(a*7+v*1.74)+.0023*cos(a*11-v+k)
            return r*cos(a),y,r*sin(a),u,v,.61+.28*sin(pi*v)
        patch('cuff',42,6,cuff,True)
    part('lower',(0,.986,.22))
    # Rotate a section of the anatomical base mesh into the elbow-wrist frame.
    with bpy.data.libraries.load(str(next(root.glob('assets/*/*.blend')))) as (a,b):
        b.objects=['GEO-body_male_realistic']
    source=b.objects[0];scene.collection.objects.link(source)
    if source.modifiers: source.modifiers[0].levels=min(2,source.modifiers[0].total_levels)
    bpy.context.view_layer.update()
    ref=source.evaluated_get(bpy.context.evaluated_depsgraph_get())
    arm=ref.to_mesh()
    vs,uv,sh,fs=bucket('skin')
    origin=V((.284,.01,1.112)); up=V((.368,-.058,.886))-origin
    length=up.length;up.normalize()
    left=up.cross(V((0,1,0))).normalized(); front=left.cross(up)
    ids={}
    for v in arm.vertices:
        offset=v.co-origin; x=offset.dot(left);z=offset.dot(front);u=offset.dot(up)/length
        if -.015<u<1.036 and x*x+z*z<.074**2:
            angle=np.arctan2(z,x)
            ridge=exp(-((u-.47)/.25)**2)
            tendon=cos(5.*angle+3.6*u+.77*cos(5.*u))
            tension=sin(8.*angle+3.1*u+sin(u*6.2))
            vessel=exp(-((tension-.73)/.174)**2)*ease((u-.21)/.19)*ease((.95-u)/.23)
            r=1.+.077*ridge*tendon+.024*vessel+.016*tension
            x*=r;z*=r
            ids[v.index]=len(vs)
            vs.append((x*(1.08-.089*ease((u-.37)/.64)),.342*u,z*1.017))
            uv.append((x*5,u));sh.append(.743+.18*sin(u*pi)+.077*tendon-.096*vessel-.38*ease((.32-u)/.27)-.19*ease((u-.75)/.24))
    for face in arm.polygons:
        if all(i in ids for i in face.vertices):fs.append(tuple(ids[i] for i in face.vertices))
    ref.to_mesh_clear();bpy.data.objects.remove(source,do_unlink=True)
    oval('skin',0,.013,0,.044,.036,.042,20,12,.43)
    oval('skin',.001,.338,-.001,.031,.044,.031,24,14,.82)
    for i in range(3):
        pts=[]
        for u in np.linspace(.18,.321,12):
            x=.003+(i-1)*.011+.004*cos(u*26+i)
            r=.044-.017*ease((u-.17)/.147)
            pts.append((x,u,-sqrt(max(.00011,r*r-x*x))))
        path('skin',pts,[.0003+.0015*sin(k*pi/11) for k in range(12)],4,tint=.93)
    for j in range(2):
        path('belt',[(.004+.031*cos(i*tau/30),.292+.006*j+.003*sin(i*tau/30),.032*sin(i*tau/30)) for i in range(31)],.0038,7)
    part('foot',(0,.099,.112))
    lathe('boot',0,0,0,[(-.083,.158,.064,.068),(-.049,.161,.068,.068),(-.006,.136,.062,.06),(.018,.096,.064,.023),(.076,.063,.057,0)],26,.022)
    lathe('coal',0,0,0,[(-.098,.158,.065,.068),(-.079,.162,.069,.068)],26)
    part('grip',(.1,.633,.22))
    # Rope runs through the palm along X. A varying knuckle radius keeps each digit distinct.
    oval('skin',-.008,.029,.029,.049,.023,.036,28,14,.91)
    oval('skin',-.031,.018,.041,.041,.027,.024,24,16,.86)
    path('skin',[(-.063,.019,.045),(-.039,.025,.044),(-.016,.028,.032),(.009,.034,.021)],[.024,.03,.032,.018],18,tint=.82)
    for j in range(4):
        u=(j-1.5)*.0235
        size=[.886,1.021,.964,.831][j];r=.00941*size
        tx=u*.984
        pts=[(u,.034,.038),(u,.043,.02),(u,.042,-.005),(u,.035,-.023),(u,.023,-.036),(tx,-.001,-.043),(tx,-.019*size,-.038),(tx,-.032*size,-.026),(tx,-.04*size,-.007)]
        pts=[(x+(.051*j-.078)*(.027-y),y*(.96+.06*cos(j*1.54)),z) for x,y,z in pts]
        for f in np.linspace(0,1,5):
            X,Y,Z=pts[0]
            oval('skin',X*(1.-.186*f)-.016*f,Y-.01*f,Z+.006*f,r*1.19,r*1.269,r*1.168,12,8)
        path('skin',pts,[r*1.19,r*1.071,r*1.11,r*.984,r*1.063,r*.929,r*1.024,r*.886,r*.69],14)
        for k in (2,4,6):oval('skin',*pts[k],r*1.03,r*1.109,r*1.153,13,9)
        for k in (1,3):
            X,Y,Z=pts[k]
            oval('skin',X,Y+.00131,Z-.00031,r*.991,r*1.221,r*1.106,11,9)
        oval('nail',tx,-.043*size,-.016,.0065,.0016,.0072)
        path('skin',[(u,.046,.009),(u-.011,.047,.025),(-.029+u*.49,.038,.047)],[.003,.0039,.001],5,tint=.91)
    path('skin',[(-.025,.018,.043),(-.039,.004,.043),(-.051,-.014,.035),(-.052,-.028,.023),(-.041,-.039,.005),(-.025,-.042,-.008)],[.021,.017,.014,.0136,.011,.009],11)
    oval('nail',-.032,-.049,-.005,.0081,.002,.0074)
    # Fuse the hand volumes inside Blender and relax the knuckle transitions.
    # Preserve a cylindrical channel for the twisted hemp and the pressure pads
    # of all four fingers. Fingernail meshes keep their own surface material.
    hand=bpy.data.meshes.new('GripVolume')
    hr=bpy.data.objects.new('GripVolume',hand)
    scene.collection.objects.link(hr)
    old,_,_,faces=parts['grip','skin']
    hand.from_pydata(old,[],faces);hand.update()
    bpy.context.view_layer.objects.active=hr
    hr.select_set(True)
    hand.remesh_voxel_size=.00108
    hand.remesh_voxel_adaptivity=.016
    with bpy.context.temp_override(object=hr,active_object=hr,selected_objects=[hr]):
        bpy.ops.object.voxel_remesh()
    relax=hr.modifiers.new('Pressure pads','SMOOTH')
    relax.factor=.542;relax.iterations=7
    bpy.context.view_layer.update()
    settled=hr.evaluated_get(bpy.context.evaluated_depsgraph_get())
    model=settled.to_mesh()
    if len(model.vertices)<700:raise ValueError('Grip surface is incomplete')
    verts=[];tex=[];brightness=[]
    for v in model.vertices:
        x,y,z=v.co
        R0=sqrt(y*y+z*z)+.00001
        pad=.03084+.00092*cos(160*x+atan2(z,y)*3.)
        r=max(pad,R0)
        W=ease((.046-r)/.015)
        verts.append((x,y*r/R0,z*r/R0));tex.append((x*9,y*9))
        row=ease((.038-z)/.023)*ease((.042-abs(x))/.009)
        valley=exp(-(sin((x+.0016*y)*pi/.0235)/.411)**2)
        contact=exp(-((R0-.033)/.0061)**2)
        brightness.append(.968-.32*W-.619*valley*row-.079*contact-.045*ease((.018-y)/.048)+.038*sin(x*272+y*60))
    parts['grip','skin']=[verts,tex,brightness,[tuple(p.vertices) for p in model.polygons]]
    settled.to_mesh_clear()
    bpy.data.objects.remove(hr,do_unlink=True)
    if not hand.users:bpy.data.meshes.remove(hand)
def helm():
    # Turned spokes, a laminated wooden rim and small brass pins.
    part('wheel',(-11.38,8.44,0))
    for x in (-.142,.142):
        for rad,r,m in [(.841,.068,'walnut'),(.883,.035,'oak'),(.789,.016,'gold'),(.911,.013,'gold')]:
            path(m,[(x,rad*cos(i*tau/98),rad*sin(i*tau/98)) for i in range(99)],r,11)
        rod('oak',(x-.092,0,0),(x+.092,0,0),.201,32)
        for k in range(10):
            a=tau*k/10
            def spoke(r):
                return x,r*cos(a),r*sin(a)
            profile=[(.16,.065),(.24,.061),(.265,.044),(.28,.055),(.301,.04),(.505,.033),(.613,.061),(.697,.058),(.75,.038),(.92,.038),(.962,.035),(1.037,.049),(1.093,.039),(1.124,.015)]
            path('teak',[spoke(h) for h,r in profile],[r for h,r in profile],12,tint=.74+.21*R())
            for r in (.206,.32,.705,.752,.937):
                rod('gold',spoke(r),spoke(r+.017),.066 if r in (.206,.705) else .046,12)
            oval('gilt',x+.063*(1 if x>0 else -1),.843*cos(a),.843*sin(a),.014,.02,.02)
            if x<0:rod('walnut',(-.161,.256*cos(a),.256*sin(a)),(.161,.256*cos(a),.256*sin(a)),.048)
    rod('gold',(-.244,0,0),(.244,0,0),.125,24)
    for i in range(21):
        a=i/20
        path('cord',[(-.116+.232*a,.307*sin(j*tau/24),.307*cos(j*tau/24)) for j in range(25)],.008,5)
def rig():
    palette.update(hemp='493d2f',canvas='dbceb7',spar='af926c',twine='997455')
    for k,(x,y,H,W,yaw) in enumerate([(-13.9,7.4,16.8,10.4,-.696),(-2.16,deck(-2),26.2,17.5,-.69),(10.68,deck(10),22.,14.1,-.65)]):
        name='mast'+str(k)
        part(name,(x,y,0))
        # Banded and spliced spars with cheeks and two fighting tops.
        def timber(u,v):
            h=v*(H+1.16);r=.337-.237*v
            return r*sin(tau*u),h,r*cos(tau*u),u*1.08+.216*k,h*.484,.83+.12*sin(u*62.83)**2
        patch('spar',40,24,timber)
        for j in np.arange(0,H,1.45):
            r=.36-j/H*.226
            rod('iron',(0,j,0),(0,j+.113,0),r,20)
            if j<.01:
                rod('tar',(0,j,0),(0,j+.22,0),r+.088,20)
                for i in range(12):
                    a=i*tau/12
                    rod('iron',(.394*sin(a),.19,.394*cos(a)),(.394*sin(a),.248,.394*cos(a)),.027)
        for v in (.54,.84):
            h=H*v;r=.79 if v>.8 else 1.37
            rod('tar',(0,h-.47,0),(0,h,0),[.24,r],16)
            rod('oak',(0,h,0),(0,h+.124,0),r,16)
            for j in range(12):
                a=j*tau/12
                rod('rail',(r*sin(a),h,r*cos(a)),(r*sin(a),h+.57,r*cos(a)),.029)
            path('hemp',[(r*sin(a),h+.57,r*cos(a)) for a in np.linspace(0,tau,25)],.045)
        part('lines'+str(k),(x,y,0))
        for s in (-1,1):
            for i in range(7):
                dx=-2.62+i*.56;z=s*(width(x)*.95)
                A=V((dx,.36,z));B=V((dx*.13,H*.54,.58*s))
                path('hemp',[tuple(A.lerp(B,t)) for t in np.linspace(0,1,24)],[mix(.044,.029,t) for t in np.linspace(0,1,24)],6)
                for h in (.34,.78):
                    oval('rail',dx,h,z,.125,.155,.112)
                    for j in (-1,1):rod('twine',(dx+j*.079,h-.12,z+s*.07),(dx+j*.079,h+.12,z+s*.07),.02,5)
                if i<6:
                    for j in range(2,32):
                        p=A.lerp(B,j/32)
                        rod('hemp',p,p+V((.56*(1-.87*j/32),0,0)),.019,4)
            for i in range(4):rod('hemp',(-1.36+i*.54,H*.54,s),(0,H*.94,s*.19),.029,5)
            for i in range(3):path('hemp',[((-4.54+i)*(1-u),H*(.79+i*.087)*u,s*(width(x)-.51)*(1-u)) for u in np.linspace(0,1,21)],.035,5)
        part(name,(x,y,0))
        if k>0:
            path('iron',[(-.176,2.921,.166),(-.425,2.921,.304),(-.46,2.855,.33),(-.46,2.712,.33),(-.416,2.666,.33)],[.037,.031,.027,.023,.013],9)
            rod('iron',(-.161,3.238,.143),(-.386,2.92,.283),.021)
        if k==2:
            part('stayStem',(x,y,0))
            for i in range(3):
                a=V((0,H*(.73+.133*i),0));b=V((14+i*2.24,4.02+i*.84,0))
                path('hemp',[a.lerp(b,u)+V((0,-.31,.048*i))*sin(pi*u) for u in np.linspace(0,1,49)],.043,6)
        else:
            part('stay'+str(k),(x,y,0))
            for i in range(2):
                x2,y2,h2=[(-2.16,deck(-2),26.2),(10.68,deck(10),22.)][k]
                path('hemp',[(mix(0,x2-x,u),mix(H*(.83+.15*i),y2-y+h2*(.61+.18*i),u)-(.82+.54*i)*sin(pi*u),.123*sin(u*pi*2)) for u in np.linspace(0,1,37)],.034,6)
        for j in range(3):
            w=W*[1,.825,.552][j];h=H*[.344,.255,.174][j];top=H*[.526,.807,.999][j]
            angle=yaw+j*.052
            def frame(X,Y,Z):
                return .366+cos(angle)*X+sin(angle)*Z,Y+top,cos(angle)*Z-sin(angle)*X
            part('yard'+str(k)+str(j),(x,y,0))
            rod('rail',frame(0,0,-w*.564),frame(0,0,w*.564),[.139-j*.024,.126-j*.025],10)
            def lanyard(pts,rad,side,section):
                # Longitudinal coordinates and signed side drive rope failure.
                _,uv0,_,_=bucket('hemp')
                start=len(uv0)
                path('hemp',pts,rad,6)
                for a in range(len(pts)):
                    for b in range(6):
                        uv0[start+a*6+b]=(a/(len(pts)-1),side*section)
            for s in (-1,1):
                A=frame(0,0,w*.54*s);B=frame(.27,-h*.962,w*.435*s)
                C=frame(0,min(H*.114,H-top+1.14),0)
                lanyard([V(A).lerp(V(C),u)+V((-.049,-.062,0))*sin(pi*u) for u in np.linspace(0,1,24)],.036,s,2)
                lanyard([V(A).lerp(V(B),u)+V((-.069,-.071,.043*s))*sin(pi*u) for u in np.linspace(0,1,31)],.032,s,3)
                lanyard([V(B).lerp(V((-2,.85,s*(width(x)-1))),a)+V((-.11,-.32,.078*s))*sin(a*pi) for a in np.linspace(0,1,39)],.038,s,4)
                oval('rail',*A,.094,.204,.104)
                length0=len(bucket('hemp')[1])
                oval('hemp',*B,.089,.157,.094)
                for a in range(length0,len(bucket('hemp')[1])):bucket('hemp')[1][a]=(1,s*3)
            for i in range(-8,9):
                rod('twine',frame(-.081,.11,i*w/16),frame(.081,-.119,i*w/16),.032)
            if j==2 and k!=1:
                for a in range(36):oval('canvas',*frame(0,-.083,(a-17.5)*w/35),.162+.063*R(),.13+.12*R(),w/28)
                continue
            # Keep the quad grid and bolt UVs for deterministic wind deformation in Three.js.
            part('sail'+str(k)+str(j),(x+.366,y+top,0))
            n,m=84,40
            def panel(u,v):
                q=2*u-1
                return h*(.093*v+.239*sin(v*pi))*(1-.55*q*q),-h*v+h*.097*(1-q*q)*v**4,w*(u-.5)*(1-.146*v+.062*sin(v*pi)),u,1-v
            patch('canvas',n,m,panel)
            faces=bucket('canvas')[-1]
            ripped=j==0 and k==2
            cuts=[0 if ripped else (int(R()**3*5) if R()<.16 else 0) for i in range(n)]
            keep=[]
            for ix,f in enumerate(faces):
                u=ix%n;v=ix//n
                if (not ripped) and v>=m-cuts[u]:continue
                keep.append(f)
            faces[:]=keep
def portraits():
    # Two sculpt variants in addition to the neutral crew head. Transform
    # skin, hair, lips, lids, irises and teeth together to keep them registered.
    for person in (4,5):
        key='head'+str(person)
        offsets[key]=(3.42+(person-4)*.41,1.592,0)
        for (partName,matName),(points,uv,light,polygons) in list(parts.items()):
            if partName!='head':continue
            xyz=np.array(points,dtype=float)
            x,y,z=xyz.T
            right=z>.0
            weight=np.clip((x-.009)/.072,0,1)
            def region(h,w,span,r):return np.exp(-((y-h)/w)**2-((np.abs(z)-span)/r)**2)*weight
            nose=region(-.017,.046,0,.015)
            bulb=region(-.024,.016,0,.024)
            cheek=region(-.009,.019,.053,.023)
            hollow=region(-.047,.026,.052,.018)
            jaw=region(-.081,.029,.047,.037)
            chin=region(-.097,.024,0,.033)
            brow=region(.032,.012,.03,.027)
            lid=region(.013,.012,.033,.021)
            temple=region(.04,.041,.071,.021)
            corner=region(-.059,.014,.023,.011)
            lip=region(-.056,.014,0,.031)
            ear=np.exp(-((y-.003)/.048)**2-((np.abs(z)-.079)/.011)**2)
            fold=np.exp(-((np.abs(z)-(.013-.268*y))/.0031)**2-((y+.047)/.022)**2)*weight
            crease=region(.002,.004,.034,.017)
            if person==5:
                dx=.0041*brow+.0049*nose+.0011*bulb+.0032*cheek-.0068*hollow+.0029*chin-.0016*fold-.0019*crease
                dy=-.002*bulb+.0012*right*corner-.005*chin-.0018*right*lid-.0017*brow
                dz=z*(.059*jaw-.048*hollow+.016*cheek-.059*temple+.039*ear)-.0018*nose
                shade=1.-.131*fold-.067*hollow-.17*crease-.14*lid-.081*ear
            else:
                dx=-.0042*nose+.003*bulb+.0038*hollow-.002*cheek+.0036*brow-.003*chin-.0026*fold-.0021*crease
                dy=.0018*right*brow-.003*bulb+.0036*chin-.0036*corner+.0021*jaw
                dz=z*(.072*cheek+.08*hollow+.042*jaw+.048*temple+.137*bulb)+.004*nose
                shade=1.-.25*fold-.08*hollow-.21*crease-.09*lid-.113*ear
            coords=np.stack((x+dx,y+dy,z+dz),axis=1).tolist()
            parts[key,matName]=(coords,uv.copy(),(np.array(light)*(shade if matName=='skin' else 1.)).tolist(),polygons.copy())
def sailor(person):
    # Two seamen at the head of the line use distinct anatomical sculpts. The
    # original eye transforms are local to the sculpt, with no hand-set offsets.
    from mathutils.bvhtree import BVHTree
    seed=random.Random(9287+person*18).random
    with bpy.data.libraries.load(str(next(root.glob('assets/*/*.blend')))) as (a,b):
        b.objects=['GEO-head_sculpting_realistic'+s for s in ('','.sclera.R','.iris.R','.sclera.L','.iris.L')]
    for o in b.objects:scene.collection.objects.link(o)
    sculpt=b.objects[0]
    refine=sculpt.modifiers.new('Close portrait','SUBSURF')
    refine.levels=1 if person==5 else 0
    bpy.context.view_layer.update()
    ref=sculpt.evaluated_get(bpy.context.evaluated_depsgraph_get())
    mesh=ref.to_mesh()
    tag='head'+str(person)
    part(tag,(3.83 if person==5 else 3.42,1.592,0))
    def to_local(v):
        x,y,z=v
        return (-.919*y-.043,(z-.285)*.937,x*.956)
    points=np.array([to_local(p.co) for p in mesh.vertices])
    x,y,z=points.T
    weight=np.clip((x-.018)/.054,0.,1.)
    def mask(h,w,span,r):
        return weight*np.exp(-((y-h)/w)**2-((np.abs(z)-span)/r)**2)
    mouth=mask(-.054,.012,0,.029)
    socket=mask(.012,.012,.032,.023)
    neck=np.clip((-.108-y)/.046,0,1)
    jaw=mask(-.081,.034,.045,.028)
    cheek=mask(-.021,.017,.043,.023)
    brow=mask(.031,.009,.027,.026)
    ear=np.exp(-((np.abs(z)-.077)/.021)**2)*np.exp(-((y+.01)/.046)**2)
    line=np.exp(-((np.abs(z)-(.009-.334*y))/.0024)**2-((y+.043)/.018)**2)*weight
    temple=mask(.011,.027,.067,.018)
    lid=mask(-.001,.005,.032,.018)
    fold=mask(.003,.0028,.036,.014)
    chin=mask(-.092,.021,0,.025)
    # Malar eminence, orbicularis and the diagonal from nose to mouth.
    hollow=mask(-.043,.018,.048,.022)
    trough=mask(-.005,.004,.04,.013)
    rim=mask(.019,.0022,.032,.014)
    x+=.0011*cheek+.0036*chin-.00071*line-.00094*fold-.00141*temple+.00254*brow
    x+=.00093*lid-.000941*trough-.00078*hollow+.00042*rim
    y+=.00113*cheek+np.sign(y-.0115)*.00104*socket
    z*=1.+.071*chin-.021*hollow+.054*jaw
    y-=.0015*chin+.00078*lid+.0012*mouth*(z<0)
    z*=1.+.038*jaw-.027*temple+.013*cheek-.14*neck
    # Give the two sailors different ages, profiles and facial proportions.
    nose=mask(-.019,.028,0,.017)
    wing=mask(-.029,.011,.016,.011)
    lidEdge=np.exp(-((y-.009)/.014)**2-((np.abs(z)-.034)/.019)**2)*weight
    jawBone=mask(-.071,.027,.048,.026)
    if person==4:
        x+=-.0037*nose+.0012*wing+.00079*cheek-.0034*chin+.0036*hollow+.0013*jawBone
        y+=.0009*z/.067*jawBone+.0028*chin+.0024*wing
        z*=1.+.094*jawBone+.07*hollow+.08*wing+.017*cheek
    else:
        x+=.0036*nose+.00074*wing+.00073*jawBone+.0017*chin-.00034*cheek+.00154*hollow
        y+=.0007*cheek-.0014*chin-.00232*nose+.00094*wing
        z*=1.+.038*jawBone+.026*wing-.021*cheek+.022*hollow
    # Keep the eyelid margins and disconnected lips intact. Perspective
    # projected displacement blends to zero over the jaw hinge and hairline.
    delta=np.zeros(len(x),float)
    def smooth(a,b,v):
        f=np.clip((v-a)/(b-a),0.,1.)
        return f*f*(3.-2.*f)
    active=smooth(.019,.064,x)*smooth(-.119,-.091,y)*smooth(.083,.051,y)*smooth(.084,.063,np.abs(z))
    active*=1.-.984*mask(.011,.011,.034,.021)
    active*=1.-.992*mask(-.062,.011,0,.028)
    active*=.975 if person==5 else .873
    for i in np.nonzero(active>.001)[0]:
        u,v,w=points[i]
        q,n,i0,dist=faceScan.ray_cast(V((.173,v,w if person==5 else -w)),V((-1,0,0)),.158)
        if q is None:continue
        delta[i]=.032*tanh((q.x-u)/.032)*active[i]
    x+=delta
    # An older narrow, long-faced man and a younger, broad-nosed sailor.
    if person==5:
        z*=1.-.06*jaw-.04*chin-.031*hollow
        x+=.0012*wing+.00154*brow-.00287*cheek
        y-=.0041*chin+.0023*jaw+.0013*cheek
    else:
        z*=1.-.077*hollow-.05*cheek+.093*nose
        x+=.0053*wing-.0017*brow-.0034*jawBone+.0029*chin-.0034*hollow
        y+=.00082*jawBone-.003*nose
    # Preserve the sculpted nose, lips and eyelids. Bake occlusion into small folds.
    light=.973-.166*socket-.248*ear-.114*line-.085*jaw-.072*lid-.108*fold-.131*temple-.198*neck
    light-=.34*np.clip((y-.049)/.043,0,1)+.233*np.clip((.01-x)/.06,0,1)
    light-=.186*mask(-.039,.005,.009,.012)
    light-=.237*mask(-.063,.00174,0,.026)+.113*trough+.043*hollow+.073*rim+.033*line
    light-=.182*mask(-.068,.008,.024,.016)
    uv=np.stack([z+.5,y+.5],axis=1)
    keep=np.where(y>-.163)[0]
    ids={k:i for i,k in enumerate(keep)}
    faces=[tuple(ids[k] for k in f.vertices) for f in mesh.polygons if all(k in ids for k in f.vertices)]
    pts=points[keep].tolist()
    parts[tag,'skin']=(pts,uv[keep].tolist(),np.clip(light[keep],.19,.998).tolist(),faces)
    ref.to_mesh_clear()
    tree=BVHTree.FromPolygons(pts,faces)
    for key in ('brow','lip','eye','coal','bone'):
        parts.pop((tag,key),None)
    matrix=sculpt.matrix_world.inverted()
    for i,o in enumerate(b.objects[1:]):
        pupil=i%2==1
        verts,uv,sh,fs=bucket('brow' if pupil else 'eye')
        start=len(verts)
        for p in o.data.vertices:
            x,y,z=to_local(matrix@o.matrix_world@p.co)
            x+=.00231 if not pupil else .00439
            if pupil:y+=.00021;z-=.00056
            r=hypot(abs(z)-.03295,y-.0118)
            verts.append((x,y,z));uv.append((r,y))
            sh.append(.27+.69*ease((r-.0021)/.0014) if pupil else .733+.12*ease((.006-r)/.004))
        fs.extend(tuple(start+k for k in q.vertices) for q in o.data.polygons)
    for o in b.objects:bpy.data.objects.remove(o,do_unlink=True)
    # Salt-stained linen wrapped around the hairline with a sewn selvedge.
    # The softer hair at the temples hangs below this band.
    palette.update(indigo='41465a',selvedge='a08e68')
    def tie(u,v):
        a=tau*u
        ridge=.0022*sin(16.8*v+1.44*sin(a*3.42)+a*2.)+.00081*cos(39*v+4*a)
        l=.038+.009*sin(a+.41)
        height=.029+.026*cos(a)+.0046*sin(3*a+.21)+l*v
        shrink=.008*v*v
        radius=.104+.011*abs(cos(a))+ridge
        return -.014+cos(a)*(.129+ridge-shrink),height+.0026*sin(5*a+v),sin(a)*(radius-shrink*.69),1.7*u,v*.074,.77+.136*sin(16.*v+a)+.044*sin(a*21)
    patch('indigo',84,18,tie,True)
    for v in [.109,.901]:
        path('selvedge',[tie(u/115,v)[:3] for u in range(116)],.00097,5,tint=.621)
    oval('indigo',-.139,.034,-.018,.024,.023,.031,20,11)
    for s in (-1,1):
        def flounce(u,v):
            return -.144-.119*v+s*.021*v+.005*sin(v*7+u),.038-.102*v*v+.009*sin(4*v+.6*s)+.027*(u-.5),s*(.014+v*.031+.018*cos(5*v+.6*u)),u,v
        patch('indigo',5,14,flounce)
    # Lay individual hairs on the face by ray casting against the sculpt.
    def surface(y,z,off=.0008):
        loc,n,idx,d=tree.ray_cast(V((.175,y,z)),V((-1,0,0)),.141)
        if loc:return (loc.x+off,y,z)
    def lock(points,radius,value):
        if all(points):path('brow',points,radius,4,tint=value)
    for side in (-1,1):
        for j in range(49):
            k=seed();z=side*(.056+.019*k);f=.014*seed()
            path('hair',[(.064,.066,z),(.058,.038+f,z+.002*side),(.052,.009+f,z),(.034,-.005+f,z-.004*side),(.035+.01*k,-.021+f,z-.009*side)],[.00131,.0019,.0011,.00071,.00013],5,tint=seed()*.54+.44)
        for j in range(67):
            z=.009+seed()*.049;u=(z-.009)/.049
            y=.023+.0088*sin(u*2.92)+.0046*seed()-.002*(side>0.)
            q=.003+.0061*seed()
            lock([surface(y+(.004-.005*u)*f,(z+q*f)*side,.00025+.00087*sin(pi*f)) for f in (0,.36,.72,1.)],[.00026,.00041,.00039,.00009],.53+.41*seed())
        # Each lid sits on the cornea, tapering to the inner and outer canthi.
        # The eyelash margin shares the blink and heave shape keys.
        for upper in (0,1):
            def lidPatch(u,v):
                d=.0202+.0267*u
                m=sin(pi*u)**.71
                center=.01048+.00097*u
                reach=(.00536+.00017*side) if upper else -.00418
                y=center+m*reach+(1 if upper else -1)*v*(.0065+.00217*m)
                edge=.0771+sqrt(max(0.,.0133**2-(d-.033)**2-(center+m*reach-.01183)**2))
                q=surface(y,d*side,-.00062)
                outer=q[0] if q and q[0]>.067 else .0843
                x=mix(edge+.00019,outer,v**1.24)+.00081*sin(v*pi)
                return x,y,d*side,u,v,.714+.164*v+.093*m*sin(v*pi)
            patch('skin',34,11,lidPatch,(side>0)==upper)
            if upper:
                for idx in range(39):
                    u=.093+idx*.0215
                    pt=lidPatch(u,.044)
                    X,Y,Z=pt[:3]
                    length=.00161+.00112*seed()
                    path('brow',[(X,Y,Z),(X+.0013,Y-.00047,Z+side*.00031),(X+length,Y-.00024,Z+.00084*side)],[.000141,.000139,.000031],3,tint=.49+seed()*.34)
            else:
                path('skin',[lidPatch(u,.057)[:3] for u in np.linspace(.19,.85,29)],.00032,6,tint=.942)
            lock([lidPatch(u,.021)[:3] for u in np.linspace(.033,.96,28)],.00033 if upper else .000097,.449 if upper else .736)
        # Wind-combed whiskers with a broken contour around the jaw.
        for j in range(1374 if person==5 else 381):
            z=.073*seed()**.77
            top=-.072+.047*(z/.074)**1.62+.031*(seed()-.49)+.00351*cos(z*324.)
            y=-.109+(top+.109)*seed()
            if z>.056 and y<-.084:continue
            if z<.021 and y>-.074+.0016*seed():continue
            k=(.00251+.0082*seed()+.0031*(z<.024))*(.25+.75*ease((top-y)/.016))*(1. if person==5 else .63)
            q=surface(y,side*z,.00013)
            if not q:continue
            X,Y,Z=q
            drift=side*(seed()-.664)*.0039+.00086*sin(264.*z+61*y)
            off=.00058+.00273*seed()
            lock([q,(X+off,Y-.31*k,Z+drift),(X+off-.067*k,Y-.77*k,Z+.53*drift),(X+off-.31*k,Y-k,Z-.0031*side)],[(.00032+.00009*seed())*ease((top-y)/.009),.000371*ease((top-y)/.006),.000275,.000046],.39+.56*seed())
        for j in range(122):
            z=.069*seed()**.748
            y=-.109+(.035+.061*(z/.07)**2)*seed()
            if y>-.072 and z<.032:continue
            if y>-.019 and z<.048:continue
            k=(.00066+.00147*seed())*(1.-.31*z/.074)
            strand=surface(y,side*z)
            if not strand:continue
            X,Y,Z=strand
            lock([strand,(X+.0014,Y-k*.43,Z+side*.001),(X+.0001-k*.41,Y-k,Z+side*k*.087)],[.00029,.00031,.00006],.61+.38*seed())
        for j in range(147 if person==5 else 23):
            z=.00041+.025*seed()
            y=-.044-.0093*seed()-.005*z/.027
            lock([surface(y-(.0059+.0044*z/.025)*f,(z+.008*f)*side,.00018+.00127*f) for f in (0,.36,.65,1.)],[.00017,.00027,.00019,.000056],.55+.43*seed())
        oval('brow',.0882,.0115,side*.033,.0017,.0021,.002,10,6,.261)
        oval('eye',.09182,.01346,side*.03346-.00197,.00094,.00093,.00097,12,8)
    oval('coal',.0902,-.069,0,.0053,.0159,.023,22,12,.211)
    for j in range(8):
        z=(j-3.5)*.00472
        oval('bone',.0996-12*z*z,-.0631,z,.0022,.00483,.00262,12,9,.604)
    # Keep the hanging hair behind the pinna and out of the concha.
    hairPts=parts[tag,'hair'][0]
    for idx,(X,Y,Z) in enumerate(hairPts):
        keep=ease((.034-abs(X+.009))/.014)*ease((.044-abs(Y+.007))/.021)*ease((abs(Z)-.061)/.011)
        hairPts[idx]=(X,Y,Z*(1.-.334*keep))
    if person==4:
        for key in ('selvedge','indigo'):parts.pop((tag,key),None)
def fracture():
    # Interior scarf joints and oak frames. The two bundles peel away from
    # their respective halves on independent hinges after the first impact.
    gen=random.Random(4271).random
    for side in (-1,1):
        for block in range(3):
            origin=(1.5+side*(1.13+block*.38),3.46-block*2.22,(-2.92+block*2.46)*side)
            part(('crushBow' if side>0 else 'crushStern')+str(block),origin)
            for j in range(12):
                z=(j-6)*.217
                length=1.36+gen()**1.53*3.14
                y=.13*gen()-.06
                slope=(gen()-.48)*.197
                box('teak' if j%3 else 'walnut',-side*length*.44,y,z,length,.105,.204,0,slope,.52+gen()*.38)
                for k in range(3):
                    off=.082*(k-1)
                    x=-side*length*.889
                    a=gen()*.6+.037
                    path('oak',[(x,y+slope*x,z+off),(x-side*.24,y+slope*x-.019,z+off),(x-side*a,y+slope*x+(gen()-.5)*.137,z+off+.036*gen())],[.056,.039,.002],5,tint=.52+.36*gen())
            for i in range(4):
                h=gen()*.74-.47;w=gen()*.23+.085
                a=(.46*side,.23,i*.67-1.21);b=(-side*(1.1+gen()),.2+h,a[2]+.152)
                c=(-side*(2.5+gen()*3.62),h*.7,a[2]+gen()*.56)
                path('rail',[a,b,c],[w*.94,w*.74,w*.041],6)
                if i<2:
                    path('cord',[(mix(b[0],c[0],u),mix(b[1],c[1],u)-(1.+i*.54)*sin(u*pi),mix(b[2],c[2],u)+.18*sin(6*u)) for u in np.linspace(0,1,22)],.035)
            box('tar',-.53*side,-.072,0,.253,.221,2.77,.07)
            part('bow' if side>0 else 'stern')
            # Half attached vertical frames with jagged split tops.
            for j in (-1,1):
                x,y,z=origin
                off=j*(4.22+.31*gen());top=1.+gen()*2.94
                pts=[(x+side*.52,y-1.39,off*.82),(x,y-.51,off),(x-side*.26,y+.24,off),(x-side*(.26+gen()),min(4.03,y+top),off*.96)]
                path('walnut',pts,[.155,.226,.16,.061],7)
                for k in range(5):
                    r=gen()-.5
                    path('teak',[pts[-2],pts[-1],(pts[-1][0]+r*.35,pts[-1][1]+gen()*.26,pts[-1][2]+r*.26)],[.05,.037,.0017],4)
def appurtenances():
    palette.update(candle='fff0b9',fin='4f6265',fish='829193',slate='69747b',belly='ddd8c3',onyx='080a0d',glassrim='ddae72')
    part('lamp',(0,6.5,9.7))
    lathe('candle',0,0,0,[(-.172,.106),(-.152,.126),(.148,.148),(.171,.122)],8)
    for s in (-1,1):
        lathe('copper',0,0,0,[(.152*s,.128),(.163*s,.171),(.188*s,.173),(.193*s,.132),(.245*s,.071),(.259*s,.026)],8)
        rod('glassrim',(0,.169*s,0),(0,.176*s,0),.174,8)
    for i in range(8):
        a=i*tau/8
        rod('iron',(.126*cos(a),-.177,.126*sin(a)),(.154*cos(a),.179,.154*sin(a)),.011,6)
    path('gold',[(.058*cos(a),.287+.066*sin(a),0) for a in np.linspace(0,tau,19)],.012,6)
    for big in (False,True):
        part('shark' if big else 'shoal',(0,-7 if big else -10,0))
        station=[(-.79,.017,.031,.028),(-.71,.037,.043,.024),(-.59,.047,.049,.02),(-.42,.065,.075,.017),(-.23,.094,.105,.009),(-.06,.116,.132,.002),(.2,.151,.168,0),(.34,.158,.176,0),(.48,.147,.169,-.003),(.61,.132,.151,-.007),(.77,.096,.114,-.017),(.856,.079,.082,-.024),(.95,.051,.041,-.032),(1,.004,.004,-.036)]
        if not big:station=[(-.76,.013,.022,0),(-.58,.022,.044,0),(-.42,.046,.081,0),(-.14,.087,.159,.017),(.19,.107,.195,.03),(.42,.095,.164,.037),(.71,.065,.111,.039),(.85,.044,.066,.013),(1,.005,.004,.0)]
        def bodyline(u,v):
            x,w,r,y=station[round(u*(len(station)-1))]
            a=-.29+tau*v
            return x,y+r*sin(a),w*cos(a),u,v,.76+.21*cos(v*4*pi)+.027*cos(73*u+12*v)
        for top in (0,1):
            def section(u,v):
                a=.573*v if top else .573+.427*v
                return bodyline(u,a)
            patch(('slate' if big else 'fish') if top else 'belly',len(station)-1,24,section,True)
        def fin(rows):
            # Leading and trailing edges in each cross-section of the fin.
            def shape(u,v):
                a,b,r=rows[round(v*(len(rows)-1))]
                t=u*tau
                p=V(a).lerp(V(b),.5+.5*cos(t))
                p[2 if a[2]==0 else 1]+=r*sin(t)
                return *p,u,v,.7+.29*(1.-v)
            patch('fin',12,len(rows)-1,shape)
        fin([((.37,.129,0),(-.075,.103,0),.021),((.308,.194,0),(.042,.186,0),.015),((.226,.29,0),(.088,.258,0),.009),((.103,.374,0),(.068,.37,0),.005),((.052,.385,0),(.045,.38,0),.001)] if big else [((.72,.113,0),(-.32,.105,0),.016),((.25,.314,0),(-.18,.18,0),.003)])
        fin([((-.55,.056,0),(-.716,.051,0),.007),((-.626,.127,0),(-.657,.124,0),.002)])
        fin([((-.986,-.203,0),(-1.01,-.21,0),.003),((-.832,-.083,0),(-.936,-.09,0),.012),((-.68,.029,0),(-.868,.003,0),.029),((-.782,.16,0),(-.954,.157,0),.017),((-.94,.308,0),(-1.018,.29,0),.009),((-1.105,.391,0),(-1.119,.384,0),.0015)] if big else [((-.958,-.221,0),(-.969,-.217,0),.001),((-.675,0,0),(-.84,0,0),.019),((-.927,.244,0),(-.966,.235,0),.001)])
        for s in [-1,1]:
            fin([((.485,-.061,s*.096),(.124,-.07,s*.091),.026),((.332,-.084,s*.25),(.086,-.079,s*.229),.017),((.108,-.101,s*.412),(-.031,-.11,s*.404),.012),((-.187,-.128,s*.592),(-.208,-.133,s*.593),.001)])
            fin([((-.166,-.051,s*.061),(-.31,-.044,s*.062),.014),((-.409,-.107,s*.207),(-.436,-.101,s*.202),.005)])
            oval('onyx',.809,.003,s*(.087 if big else .054),.016 if big else .034,.017 if big else .034,.009,16,10)
            oval('eye',.819,.009,s*(.094 if big else .063),.003,.004,.002)
            if big:
                for i in range(5):
                    x=.465+i*.033
                    path('onyx',[(x-.032*sin(a*pi),-.087+a*.13,s*(.148-.017*i/4-.018*abs(2*a-1))) for a in np.linspace(0,1,11)],.0034,5)
                path('onyx',[(.936,-.066,s*.027),(.898,-.089,s*.042),(.851,-.097,s*.056),(.755,-.093,s*.079),(.734,-.077,s*.086)],.004)
    part('crate',(0,-12,0))
    for j in range(-2,3):box('teak',0,0,j*.191,.976,.948,.184,0,0,.84+.15*R())
    for q in [-1,1]:
        for w in [-1,1]:
            box('tar',0,.42*q,.49*w,1.05,.096,.067)
            box('walnut',.474*w,0,.49*q,.09,1.01,.078)
            box('walnut',.49*w,.42*q,0,.07,.093,1.05)
        box('teak',0,0,q*.51,.094,1.24,.05,0,.78)
    part('barrel',(0,-12,2))
    lathe('oak',0,0,0,[(-.56,.001),(-.55,.342),(-.31,.388),(.01,.42),(.32,.388),(.55,.342),(.56,.001)],18)
    for y,r in [(-.45,.383),(-.19,.421),(.19,.421),(.45,.383)]:rod('iron',(0,y-.027,0),(0,y+.027,0),r,18)
def export():
    data=bytearray();meta=[]
    keys={}
    for (tag,m),(verts,uv,shade,faces) in parts.items():
        if not faces:continue
        if len(verts)!=len(uv) or len(verts)!=len(shade) or any(min(f)<0 or max(f)>=len(verts) for f in faces):
            raise ValueError('Invalid vertex data for '+tag+'.'+m)
        geo=bpy.data.meshes.new(tag+'.'+m)
        geo.from_pydata([(x,-z,y) for x,y,z in verts],[],faces);geo.update()
        obj=bpy.data.objects.new(tag+'.'+m,geo);scene.collection.objects.link(obj)
        x,y,z=offsets[tag]
        obj.location=(x,-z,y)
        if tag.startswith('sail'):obj.rotation_euler.z=[-.696,-.69,-.65][int(tag[-2])]+int(tag[-1])*.052
        if tag in ['upper','lower','thigh','calf']:obj.rotation_euler.x=pi
        if tag in ['body','queue','kerchief','head','head4','head5','grip','hat','vest','upper','lower','thigh','calf','foot','scarf','beard','moustache']:obj.location.y-=11
        mat=bpy.data.materials.get('SEL.'+m) or bpy.data.materials.new('SEL.'+m)
        c=[(i/255)**2.2 for i in bytes.fromhex(palette[m])]
        mat.diffuse_color=(*c,1)
        geo.materials.append(mat)
        geo.shade_smooth()
        # Keep keyed expression deltas on the face, brows and lip geometry. Values use local metres.
        if tag in ('head','head4','head5','moustache','beard') and m in ('skin','lip','eye','brow','hair') and not (m=='hair' and tag.startswith('head')):
            coords=np.array(verts,dtype=np.float32); X,Y,Z=coords.T
            F=np.clip((X-.029)/.059,0,1)
            crease=(.055 if tag in ('head4','head5') else .059)-.0019*np.abs(Z)/.021
            lower=np.clip((-Y-crease+.0011)/.0034,0,1)*np.clip((.032-np.abs(Z))/.013,0,1)
            lower=np.maximum(lower,np.clip((-Y-.061)/.024,0,1))
            if tag in ('head4','head5'):
                # Follow the two disconnected lip surfaces in the sculpture.
                # A height threshold alone catches both lips and closes the mouth.
                d=np.abs(Z)
                scale=np.clip((.037-d)/.018,0.,1.)
                lower=np.clip((-Y-.0627)/.004,0.,1.)*scale
                lower=np.maximum(lower,np.clip((-Y-.066)/.023,0,1))
                if m=='skin':
                    mask=(d<.0245)&(X>.083)&(np.abs(Y+.063)<.015)
                    neighbors={}
                    for f in faces:
                        if all(mask[i] for i in f):
                            for i in f:neighbors.setdefault(i,set()).update(f)
                    connected=[i for i in neighbors if Y[i]<-.072]
                    floor=set(connected)
                    for i in connected:
                        for j in neighbors[i]:
                            if j not in floor:floor.add(j);connected.append(j)
                    if tag=='head5' and not .13<len(connected)/len(neighbors)<.84:raise ValueError('Lip topology changed')
                    for i in neighbors:
                        alpha=ease((.0244-d[i])/.0059)
                        lower[i]=mix(lower[i],float(i in floor),alpha)
                else:
                    lower=np.where(Y<-.0636,1.,0.)*scale
            if m in ('eye','brow','lip') and not (m=='brow' and tag in ('head4','head5')):lower*=0
            if m=='hair' and tag=='moustache':lower*=.23
            brow=np.exp(-((Y-.033)/.017)**2-((np.abs(Z)-.027)/.026)**2)
            eye=np.exp(-((Y-.014)/.009)**2-((np.abs(Z)-.035)/.019)**2)
            jaw=np.column_stack((-.006*lower,.001*brow-.0116*lower-.006*brow*(1.-np.abs(Z)/.031),-.087*Z*np.exp(-((Y+.059)/.021)**2)))*F[:,None]
            tense=np.exp(-((Y+.022)/.016)**2-((np.abs(Z)-.051)/.017)**2)
            lipSide=np.exp(-((Y+.059)/.012)**2-((np.abs(Z)-.021)/.012)**2)
            jaw[:,0]+=(.004*tense-.0022*lipSide)*F
            jaw[:,1]+=(.00597*tense-.0044*lipSide+.0023*(Z<0)*brow)*F
            frown=np.exp(-((Y-.021)/.014)**2-((np.abs(Z)-.014)/.021)**2)
            snarl=np.exp(-((Y+.051)/.011)**2-((np.abs(Z)-.017)/.015)**2)
            jaw[:,1]+=(-.0047*frown+.0009*snarl*(1.-lower)-.0018*lipSide)*F
            if tag in ('head4','head5'):
                jaw[:,0]*=.83
                jaw[:,1]*=.58
                raiseLip=np.exp(-((Y+.055)/.013)**2-((np.abs(Z)-.013)/.017)**2)*(1-lower)
                # Press the lips together on the downbeat. Pull the commissures back,
                # flare the alar rim and raise the upper lid as his gaze shifts.
                tension=np.exp(-((Y+.031)/.012)**2-((d-.017)/.007)**2)
                elev=np.exp(-((Y-.0173)/.0068)**2-((d-.034)/.015)**2)
                topLip=np.exp(-((Y+.0601)/.006)**2-(d/.021)**2)
                jaw[:,1]+=F*(.0010*raiseLip+.00289*lower+.0008*tense+.00169*elev-.00211*topLip+.0021*tension)
                jaw[:,2]+=F*np.sign(Z)*(.0035*lipSide+.0023*tension)
                jaw[:,0]+=F*(-.0041*lipSide+.0011*tension+.0014*tense+.0032*lower)
                jaw[:,0]+=F*(.0003*raiseLip+.0012*lower)
                jaw[:,2]+=F*(np.sign(Z)*.0023*raiseLip)
                jaw[:,1]+=.0026*F*brow*np.clip((.04-d)/.025,0.,1.)
                jaw[:,1]-=F*(.0018*np.exp(-((Y-.025)/.008)**2-((d-.032)/.021)**2)+.00136*snarl*(Z>.0))
                jaw[:,0]-=F*(.00365*tense+.00183*lipSide)
            jaw[:,2]+=F*(.00223*np.sign(Z)*snarl-.0036*np.sign(Z)*frown)
            jaw[:,0]+=F*(.0032*frown+.0013*snarl)
            blink=np.column_stack((-.0013*eye,-(Y-.013)*eye*1.54-.0027*brow,-.064*Z*brow))*F[:,None]
            if m=='eye':blink[:,0]-=.0055
            if tag in ('head4','head5'):
                cheekTension=np.exp(-((Y+.008)/.013)**2-((np.abs(Z)-.043)/.021)**2)
                blink[:,0]+=.0018*F*cheekTension
                blink[:,1]+=F*(.0034*cheekTension-.0016*brow)
            actions=[('Heave',jaw),('Squint',blink)]
            if tag in ('head4','head5'):
                # The extra pose acts on the cheek pad, eyelids and brow as
                # well as the lips, whiskers and the hinge of the jaw.
                def around(h,w,z,k):
                    return np.exp(-((Y-h)/w)**2-((d-z)/k)**2)*F
                side=np.sign(Z)
                bias=np.clip(Z/.033,-1.,1.)
                inner=around(.028,.012,.021,.017)
                orbit=around(.012,.0068,.034,.0153)
                oblique=around(-.013,.014,.045,.019)
                tension=around(-.042,.012,.022,.013)
                bridge=around(.018,.015,.011,.008)
                corner=around(-.06,.013,.026,.013)
                clench=around(-.073,.021,.053,.019)
                top=around(-.056,.012,.012,.015)*(1.-lower)
                bottom=around(-.072,.017,.018,.026)*lower
                # Raise one corner and stretch the other. Pull up the outer lids
                # and draw down the brow at the root of the nose.
                squeeze=np.zeros_like(jaw)
                squeeze[:,0]=.0028*inner+.0015*oblique-.0036*corner+.0011*bridge+.0008*clench
                squeeze[:,1]=-.0044*inner-.0019*bridge+.0045*oblique+.0031*tension+.00167*bias*oblique
                squeeze[:,1]+=top*(.0023+.0026*bias)+corner*(.00283*bias-.0018)-.00348*bottom
                if m=='skin':
                    j=np.clip(np.round((Y+.124)*2555.),0,511).astype('i')
                    i=np.clip(np.round((Z+.1)*2555.),0,511).astype('i')
                    squeeze[:,0]+=.00106*relief[j,i]*F
                    squeeze[:,1]+=.0008*around(.014,.009,.034,.016)
                squeeze[:,2]=side*(.0032*clench+.0033*corner+.0026*tension-.0036*inner)+.0018*bottom
                if m!='eye':
                    squeeze[:,1]+=(.0117-Y)*orbit*(.351-.052*bias)
                if m=='eye':
                    squeeze*=.04
                    squeeze[:,2]-=.00071
                if m=='brow':
                    mask=(Y>.005)&(Y<.0185)&(d<.041)&(d>.026)
                    squeeze[mask,1]=.00034
                    squeeze[mask,2]=-.00071
                if tag=='head4':
                    squeeze[:,2]*=-.54
                    squeeze[:,1]*=.68
                    squeeze[:,1]+=corner*(.0026-.0026*bias)
                    jaw[:,1]+=.0028*lower
                actions.append(('Exertion',squeeze))
                # The men react separately to the same load. Hold a breath through
                # the pull, then break the seal of the lips to call through the rain.
                # The helix and the eyes stay attached to the cranium.
                lead=tag=='head5'
                lift=around(-.059,.010,.012,.014)*(1.-lower)
                commissure=around(-.061,.011,.024,.014)
                masseter=np.exp(-((Y+.061)/.023)**2-((d-.057)/.015)**2-((X-.043)/.037)**2)
                alar=around(-.034,.009,.017,.009)
                nearLid=around(.0116,.0074,.033,.017)
                temple=around(.027,.009,.042,.018)
                canthus=around(.008,.009,.048,.012)
                bag=around(-.001,.008,.038,.018)
                nasolabial=around(-.046,.017,.028,.009)
                sternum=around(-.096,.020,.017,.034)
                held=np.zeros_like(jaw)
                # Shorten the distance between the cheek pad and the orbit, with a
                # sweep up and out at the lateral canthus.
                held[:,1]=-.0032*inner+.0016*temple-.0024*bias*inner+.0047*bag+.0027*canthus
                held[:,1]+=(.011-Y)*nearLid*(.69+.165*bias)+.0032*oblique+.0031*alar
                held[:,1]+=(-.0048+.0022*bias)*commissure+(.0038+.0019*bias)*lift+.0019*lower*F
                held[:,0]=.0026*bag+.0023*oblique-.0023*nasolabial-.0035*commissure+.0032*inner
                held[:,2]=side*(.0048*masseter+.0053*commissure+.0031*alar-.0028*inner)
                held[:,2]+=-.0033*sternum+.0016*lower*F
                call=np.zeros_like(jaw)
                # The lower jaw pivots back under the ear. Its rotation opens the
                # mouth most under the incisors. Keep the upper teeth fixed.
                hinge=lower*np.clip((X+.008)/.116,0.,1.)
                call[:,0]=-.0063*hinge+.0013*lift-.0027*commissure+.0015*alar-.0017*nasolabial
                call[:,1]=-.0124*hinge+.0034*lift-(.0037+.0031*bias)*commissure+.0023*alar
                call[:,1]+=.0036*temple+.0023*canthus+.0051*bias*inner+.0019*bag
                call[:,2]=.0022*hinge+side*(.0026*commissure-.0017*sternum+.0023*alar+.0014*masseter)
                if not lead:
                    held[:,1]-=.0029*bias*lift+.0018*commissure
                    held[:,2]+=.0027*side*commissure
                    call[:,1]=.78*call[:,1]+.0062*bias*commissure-.0051*bias*inner
                    call[:,2]-=.0042*hinge
                if m=='eye':
                    held[:]=0
                    call[:]=[.0003,.00051,-.0011]
                if m=='brow':
                    pupil=(Y>.004)&(Y<.017)&(d<.039)&(d>.027)
                    held[pupil]=0
                    call[pupil]=[.0003,.00051,-.0011]
                actions.extend([('Brace',held),('Cry',call)])
            obBasis=obj.shape_key_add(name='Basis')
            for title,delta in actions:
                key=obj.shape_key_add(name=title)
                posed=coords+delta
                key.data.foreach_set('co',np.column_stack((posed[:,0],-posed[:,2],posed[:,1])).astype('f').ravel())
                key.value=.55 if title=='Heave' else .41 if title=='Exertion' else .17
            keys[tag+'.'+m]=np.round(np.stack([act[1] for act in actions])*5000.).clip(-127,127).astype('i1').tobytes()
        if tag.startswith('sail') and m=='canvas':
            k,j=map(int,tag[4:])
            points=np.array(verts,dtype='f');u,v=np.array(uv,dtype='f').T
            v=1.-v;q=2*u-1;h=-np.min(points[:,1]);w=np.ptp(points[:,2])
            sw=np.sin(v*pi)
            s=1.+k*.51-j*.33
            obj.shape_key_add(name='Luff')
            shapes=[]
            for i,label in enumerate(('Close hauled','Gust','Foundered')):
                p=points.copy()
                # Tension fields radiate from the clews and the lashings along the yard.
                a=1 if i==0 else -1
                g=k*3+j
                side=[1,-1,1,-1,1,1,-1,1,-1][g]
                shear=[.27,-.41,.12,.27,-.36,.49,-.48,.17,.37][g]
                fullness=[.66,.85,.83,1.06,.73,.56,.87,1.04,.77][g]
                q1=q*side
                # The loaded and slack clews put the pressure centre in a
                # different place on each sheet. All displacements vanish at the yard.
                load=fullness*(.899+.15*a*np.sin(v*2.04+q1*1.328+g*2.14)+shear*q+a*.042)
                drape=v*(1-q*q)
                fold=np.zeros_like(u)
                for c in [-1,1]:
                    edge=(1.-c*q)
                    t=1.021-v
                    stress=np.exp(-edge*2.37)*(.36+.61*v)*(.783+.34*c*side)
                    r=np.arctan2(edge+.02,t+.016)
                    r+=.132*np.sin(v*3.56+q*3.01+g+.5*a)*t
                    fold+=(np.sin((12.+2.15*g)*r+2.*g+c)*.72+.34*np.sin((19.+1.7*c+g)*r+a))*stress
                wick=6.+1.37*g
                draw=np.sin(wick*q+v*(.91*side-2.*q)+.71*np.sin(1.62*q+g)+.61*a)
                hems=np.sin(u*(87.-g)+3.1*np.sin(8.51*u+g)+q*v*3.81+v*.71*a)
                crimp=hems*np.exp(-5.*v)*(.52+.33*draw)+.427*draw*np.exp(-1.62*v)
                ridge=np.sin((4.39+g*.67)*q+v*3.62+s*1.68+.718*np.sin(q*4.42+v*2.-g)+a)
                b=v+shear*.354*sw*q
                puff=(.108*b+.242*np.sin(b*pi))*(.252+.748*(1-q*q)**.738)
                release=[.124,.071,.11,.066,.187,.173,.243,.074,.099][g]
                p[:,0]=h*(puff*load+v*(.049*fold+.022*ridge)+.061*crimp*sw+.026*sw*q1+release*v**2*np.maximum(0.,q1)**2)
                p[:,1]=h*(-v+(.123+.035*side)*drape*v**3+.026*sw*ridge+.033*v*fold+release*q1*v**2)
                p[:,2]=w*(u-.5)*(1.-(.137+.067*shear)*v+.058*sw)+v*h*(.037*fold+.029*ridge+.09*shear*v)
                if i==2:
                    # Flatten the pressure pocket and gather wet cloth around the yard.
                    folds=np.sin(16.6*u+4.57*v+s)+.42*np.sin(43*u+v*12.89+j)
                    p[:,0]=h*(.066*folds*v-.116*sw+.093*q*sw)
                    p[:,1]=h*v*(-.481+.082*folds+.061*q-.086*ridge)
                    p[:,2]=w*(u-.5)*(1-.43*v)+h*v*(.18+.13*ridge)
                if k==2 and j==0:
                    # Tension pulls the torn hem to different heights. Arc
                    # lengths and fold depths vary on either side of each rip.
                    edge0=np.zeros_like(u)
                    lift=np.zeros_like(u)
                    for centre,amp,span,bias in [(.099,.145,.027,1),(.195,.08,.018,-1),(.369,.234,.031,-1),(.453,.098,.023,1),(.562,.335,.019,1),(.661,.457,.056,-1),(.8,.327,.045,-1),(.953,.163,.031,1)]:
                        dist=(u-centre)/span
                        pin=np.exp(-np.abs(dist)**1.34)
                        edge0+=amp*pin
                        lift+=.087*bias*pin*(1.-dist)
                    flutter=np.sin(57*u+v*3.1+a)*.02+.014*np.sin(137.*u+2*v)
                    p[:,1]+=h*(edge0+flutter)*v**3
                    p[:,2]+=h*(lift+.047*np.sin(51.*u+2.1*v+a))*v**3
                    p[:,0]+=h*(.49*lift+.055*np.sin(u*41.+a))*v**3
                key=obj.shape_key_add(name=label,from_mix=False)
                key.data.foreach_set('co',np.column_stack((p[:,0],-p[:,2],p[:,1])).astype('f').ravel())
                key.value=[.48,.52,0][i]
                shapes.append(p)
            keys[tag+'.'+m]=np.round(np.stack(shapes)*1600.).astype('<i2').tobytes()
        tex=geo.uv_layers.new()
        ids=np.empty(len(geo.loops),dtype=np.int32)
        geo.loops.foreach_get('vertex_index',ids)
        tex.data.foreach_set('uv',np.array(uv,dtype=np.float32)[ids].ravel())
        geo.calc_loop_triangles()
        idx=np.empty((len(geo.loop_triangles),3),dtype='<u4')
        geo.loop_triangles.foreach_get('vertices',idx.ravel())
        # Pack Blender's evaluated vertex normals and surface colour in a compact stream.
        ns=np.empty((len(verts),3),dtype=np.float32);geo.vertices.foreach_get('normal',ns.ravel())
        ns[:,1],ns[:,2]=ns[:,2].copy(),-ns[:,1].copy()
        morph=keys.get(tag+'.'+m,b'')
        meta.append([tag,m,palette[m],len(verts),len(idx)*3,('wind' if tag.startswith('sail') else 'acting' if morph and tag in ('head4','head5') else bool(morph))])
        data.extend(np.array(verts,dtype='<f4').tobytes())
        data.extend(np.array(uv,dtype='<f4').tobytes())
        data.extend(np.round(np.column_stack((ns,shade))*127).clip(-127,127).astype('i1').tobytes())
        data.extend(idx.tobytes())
        if morph:data.extend(morph+b' '*(-len(morph)%4))
    header=json.dumps(meta).encode()
    header+=b' '*(-len(header)%4)
    raw=struct.pack('<I',len(header))+header+data
    (root/'vessel.bin').write_bytes(gzip.compress(raw,compresslevel=5,mtime=0))
    print('Blender export',len(meta),'parts',sum(i[4] for i in meta)//3,'triangles',len(raw),'bytes')
def dress_deck():
    """Pose the editable .blend for inspection using a sample of the film at 8.3 s."""
    import json
    from mathutils import Matrix
    pose=root/'deck_pose.json'
    if not pose.exists():return
    layout=json.loads(pose.read_text())
    names=['Workshop','Sailors','Lamps','Rigging','Hull']
    folders={}
    for n in names:
        c=bpy.data.collections.get('Elena III - '+n)
        if not c:c=bpy.data.collections.new('Elena III - '+n)
        if c.name not in scene.collection.children:scene.collection.children.link(c)
        folders[n]=c
    M=Matrix(((1,0,0,0),(0,0,-1,0),(0,1,0,0),(0,0,0,1)))
    def place(obj,group):
        for c in tuple(obj.users_collection):c.objects.unlink(obj)
        folders[group].objects.link(obj)
    for ob in list(scene.objects):
        tag,m=ob.name.split('.')[:2]
        multiple=tag in ('body','queue','kerchief','head','head4','head5','grip','hat','vest','upper','lower','thigh','calf','foot','scarf','beard','moustache','lamp')
        if multiple or tag in ('barrel','crate','shoal','shark'):place(ob,'Workshop')
        elif tag.startswith(('sail','mast','stay','yard','lines')):place(ob,'Rigging')
        else:place(ob,'Hull')
        if tag.startswith('crush') or tag not in layout or tag=='body' and len(layout[tag][0][1])!=len([v for k,v in parts if k==tag]):continue
        slot=[material for t,material in parts if t==tag].index(m)
        for j,(items,colors) in enumerate(layout[tag]):
            obj=ob
            if multiple:
                obj=ob.copy();folders['Lamps' if tag=='lamp' else 'Sailors'].objects.link(obj)
                if slot>=len(colors):continue
                rgb=colors[slot]
                key='SEL.'+m+'-'+rgb
                material=bpy.data.materials.get(key) or bpy.data.materials.new(key)
                material.diffuse_color=(*[(i/255)**2.2 for i in bytes.fromhex(rgb)],1.)
                obj.material_slots[0].link='OBJECT';obj.material_slots[0].material=material
            t=Matrix([items[i:i+4] for i in range(0,16,4)]).transposed()
            obj.matrix_world=M@t@M.transposed()
    folders['Workshop'].hide_viewport=True;folders['Workshop'].hide_render=True
    # The animated heaving line lives in Three.js. Draw its resting route for editing.
    curve=bpy.data.curves.new('Hauling line','CURVE')
    curve.dimensions='3D';curve.bevel_depth=.034;curve.bevel_resolution=2
    s=curve.splines.new('POLY')
    pts=[(-8.46,-2.17,5.079),(3.8,-2.17,5.36),(5.8,-1.82,8.67),(10.68,-.6,16.62)]
    s.points.add(len(pts)-1)
    for pt,co in zip(s.points,pts):pt.co=(*co,1.)
    cord=bpy.data.objects.new('Hauling line',curve)
    curve.materials.append(bpy.data.materials['SEL.cord'])
    folders['Rigging'].objects.link(cord)
    for area in bpy.context.screen.areas:
        if area.type=='VIEW_3D':
            space=area.spaces.active;space.shading.type='SOLID';space.shading.color_type='MATERIAL'
            space.shading.show_cavity=True;space.overlay.show_overlays=False
            v=space.region_3d
            v.view_location=(.83,0,12)
            v.view_rotation=V((-48,57,-9)).to_track_quat('-Z','Y')
            v.view_distance=58;v.view_perspective='PERSP'
def breaker():
    # Cross-sections of the travelling bore from the seaward trough to the wake.
    # Each pair is (horizontal excursion in the direction of the swell, elevation).
    frames=[
      ('Lift',[(-40,0),(-36,.09),(-32,.3),(-28,.88),(-24,2),(-20,4.2),(-16,8.7),(-12,14.6),(-8,22.1),(-4,28),(0,30.6),(4,30.25),(8,28.4),(12,24.1),(16,19.4),(20,14),(24,9),(28,4.9),(32,1.81),(36,.32),(40,0)]),
      ('Pitch',[(-40,0),(-36,.1),(-32,.28),(-28,.6),(-23,1.13),(-17,2.6),(-11.47,6.53),(-7.8,13.6),(-7.86,21.18),(-10.68,27.8),(-11.37,30.21),(-9.32,32.41),(-4.1,33.46),(2.8,32.27),(9.6,29.14),(16.86,22.4),(23,14.66),(27.82,7.62),(32,2.86),(36,.4),(40,0)]),
      ('Overturn',[(-40,0),(-36,.12),(-32,.28),(-28,.67),(-22,1.31),(-16,2.64),(-9.1,6.5),(-6.66,12.16),(-8.13,17.33),(-11.91,21.26),(-15.18,21.87),(-16.61,23.32),(-13.18,28.34),(-7.34,30.96),(.92,30.29),(10.76,24.85),(19.21,16.63),(26.04,8.13),(31.73,3.14),(36,.52),(40,0)]),
      ('Strike',[(-40,0),(-36,.1),(-32,.36),(-28,.61),(-22,1.27),(-17,2.86),(-11.32,6.78),(-10.89,11.06),(-15.26,12.94),(-18.01,8.51),(-20.12,-1.61),(-22.87,1.37),(-21.81,12.96),(-15.93,23.06),(-6.9,27.64),(3.6,24.06),(14.81,17.16),(24.1,9.85),(31.21,3.86),(36,.66),(40,0)]),
      ('Run up',[(-40,0),(-36,.14),(-32,.66),(-30,1.04),(-28,2.13),(-26,3.3),(-24,3.34),(-22,4.1),(-20,6.2),(-19,5.1),(-21.7,3.66),(-24.71,7.84),(-22.5,13.66),(-17.14,18.33),(-11.31,19.78),(-3.26,14.61),(9.78,12.32),(21.54,8.68),(30.6,3.13),(36,.54),(40,0)]),
      ('White water',[(-40,0),(-36,.16),(-32,1.36),(-28,3.13),(-24,4.77),(-20,5.4),(-16,5.91),(-12,7.23),(-8,8.34),(-4,8.73),(0,9.41),(4,10.1),(8,9.76),(12,8.88),(16,7.11),(20,5.7),(24,3.64),(28,2.62),(32,1.37),(36,.28),(40,0)])
    ]
    count=321
    shape=[]
    for title,curve in frames:
        samples=[]
        for i in range(count):
            t=i/(count-1)*(len(curve)-1)
            j=min(int(t),len(curve)-2)
            u=t-j
            a,b,c,d=[np.array(curve[q],float) for q in (max(0,j-1),j,j+1,min(len(curve)-1,j+2))]
            x,height=.5*(2*b+(c-a)*u+(2*a-5*b+4*c-d)*u*u+(-a+3*b-3*c+d)*u**3)
            samples.append((x,max(0,height)))
        shape.append(samples)
    geo=bpy.data.meshes.new('BreakerAtlas')
    pts=[(x,l/2,h) for l in range(-48,49) for x,h in shape[0]]
    quads=[(i,i+1,i+count+1,i+count) for i in range(len(pts)-count) if (i+1)%count]
    geo.from_pydata(pts,[],quads);geo.update();geo.shade_smooth()
    wave=bpy.data.objects.new('Roller | wave train',geo)
    scene.collection.objects.link(wave)
    wave.location=(0,60,0);wave.hide_set(True);wave.hide_render=True
    # Write evaluated Blender shape key rows into the Three.js vertex displacement atlas.
    rows=[]
    for j,(title,_) in enumerate(frames):
        key=wave.shape_key_add(name=title,from_mix=False)
        a=np.array([(x,l/2,h) for l in range(-48,49) for x,h in shape[j]],dtype='f')
        key.data.foreach_set('co',a.ravel())
        key.value=1. if j==2 else 0.
        co=np.empty(len(pts)*3,'f');key.data.foreach_get('co',co)
        rows.extend([round(float(x),4) for x in co.reshape(-1,3)[:count,(0,2)].ravel()])
    (root/'swell.js').write_text('// Blender roller cross sections. Generated by build_ship.py.\nexport default '+json.dumps(rows,separators=(',',':'))+'\n')
def sky():
    if (root/'squall.jpg').exists():return
    img=bpy.data.images.load(str(root/'quarry.hdr'))
    px=np.empty(len(img.pixels),np.float32);img.pixels.foreach_get(px)
    pixels=px.reshape(-1,4);a=pixels[:,:3];a[:]=np.minimum(1,a/max(.0001,np.quantile(a[::13],.976)))
    img.pixels.foreach_set(px);img.file_format='JPEG';img.filepath_raw=str(root/'squall.jpg');img.save()
    bpy.data.images.remove(img)
hull(-1);hull(1);gallery();fore();furnishings();crew();helm();rig();appurtenances();fracture();portraits();sailor(4);sailor(5);export();sky();dress_deck();breaker()
bpy.context.view_layer.update()
scene.render.engine='BLENDER_EEVEE_NEXT' if bpy.app.version[0]<5 else 'BLENDER_EEVEE'
bpy.ops.wm.save_as_mainfile(filepath=str(root/'Santa-Elena.blend'),compress=True)
