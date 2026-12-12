"""VEYRN • Linnet TT   |   metric assembly and studio
Run blender -b --python build.py to regenerate both the assembly and GLB.
Optional -- preview 1 (or 2,3) builds fresh previews without touching the deliverables.
"""
import bpy, sys, os, time, math, json, random
from pathlib import Path
from math import sin, cos, pi, tau, sqrt, atan2, radians
from mathutils import Vector as V, Matrix
ROOT=Path(__file__).resolve().parent
os.chdir(ROOT)
sys.path.insert(0,str(ROOT))
import studio
START=time.perf_counter()
args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
random.seed(1967)
bpy.ops.wm.read_factory_settings(use_empty=True)
S=bpy.context.scene
S.unit_settings.system='METRIC'
bpy.context.preferences.filepaths.save_version=0
studio.device(S)
X=V((1,0,0))
Y=V((0,1,0))
Z=V((0,0,1))
O=V((0,0,0))
bike=bpy.data.collections.new('VEYRN    /    LINNET 650 TT     •     1967')
S.collection.children.link(bike)
def group(name):
    global part
    part=bpy.data.collections.new(name)
    bike.children.link(part)
    print('Assembly',name,round(time.perf_counter()-START,2),flush=True)

def material(name,base,metal=0,rough=.4,coat=0,texture=None,glass=0):
    m=bpy.data.materials.new(name)
    m.use_nodes=True
    m.diffuse_color=(*base,1)
    m.metallic=metal
    m.roughness=rough
    tree=m.node_tree
    p=tree.nodes.get('Principled BSDF')
    for k,val in [('Base Color',(*base,1)),('Metallic',metal),('Roughness',rough),('Coat Weight',coat),('Coat Roughness',.115),('Transmission Weight',glass)]:
        p.inputs[k].default_value=val
    if glass:
        # Keep direct illumination inside the lamp and gauge cans.
        ray=tree.nodes.new('ShaderNodeLightPath')
        clear=tree.nodes.new('ShaderNodeBsdfTransparent')
        mix=tree.nodes.new('ShaderNodeMixShader')
        ray.location=(-360,460); clear.location=(60,400); mix.location=(450,260)
        output=tree.nodes.get('Material Output')
        output.location=(665,240)
        tree.links.new(ray.outputs['Is Shadow Ray'],mix.inputs[0])
        tree.links.new(p.outputs[0],mix.inputs[1])
        tree.links.new(clear.outputs[0],mix.inputs[2])
        tree.links.new(mix.outputs[0],output.inputs['Surface'])
    if texture:
        freq,depth,ramp,age,brush=texture
        def node(t,x,y):
            n=tree.nodes.new('ShaderNode'+t)
            n.location=(x,y)
            return n
        def noise(scale,y,br=1):
            coord=node('TexCoord',-1350,y)
            mult=node('VectorMath',-1130,y)
            mult.operation='MULTIPLY'
            mult.inputs[1].default_value=(1,1,br)
            tree.links.new(coord.outputs['Object'],mult.inputs[0])
            n=node('TexNoise',-920,y)
            n.inputs['Scale'].default_value=scale
            n.inputs['Detail'].default_value=2.4
            n.inputs['Roughness'].default_value=.65
            tree.links.new(mult.outputs[0],n.inputs['Vector'])
            return n.outputs[0]
        grain=noise(freq,-340,brush)
        bump=node('Bump',-450,-360)
        bump.inputs['Strength'].default_value=.34
        bump.inputs['Distance'].default_value=depth
        tree.links.new(grain,bump.inputs['Height'])
        tree.links.new(bump.outputs['Normal'],p.inputs['Normal'])
        roughness=node('MapRange',-440,0)
        roughness.inputs[3].default_value=rough-ramp
        roughness.inputs[4].default_value=rough+ramp
        tree.links.new(grain,roughness.inputs[0])
        tree.links.new(roughness.outputs[0],p.inputs['Roughness'])
        if age:
            var=node('ValToRGB',-440,310)
            for i,v in enumerate([1-age,1+age]):
                el=var.color_ramp.elements[i]
                el.color=(*(min(1,f*v) for f in base),1)
                el.position=.18+.65*i
            tree.links.new(noise(47,300),var.inputs[0])
            tree.links.new(var.outputs[0],p.inputs['Base Color'])
    return m
chrome=material('Chromium • hand buffed',(.71,.75,.79),1,.143)
ally=material('Alloy • polished',(.61,.636,.65),.93,.226,.12,(135,.000013,.09,.08,2))
satin=material('Aluminium • drawn grain',(.46,.492,.508),.91,.306,.15,(42,.000024,.13,.09,31))
cast=material('Lost sand casting',(.262,.278,.284),.79,.375,0,(865,.00017,.14,.13,1.2))
iron=material('Cylinder iron',(.067,.078,.086),.72,.38,0,(630,.00013,.09,.12,1))
black=material('Stove black • lacquer',(.009,.014,.018),.39,.236,.32)
green=material('Bottle green • hand laid cellulose',(.008,.094,.071),.62,.218,.52,(170,.000011,.025,.07,1))
cream=material('Warm ivory • vitreous enamel',(.91,.789,.54),.18,.27,.3)
gilt=material('Pale gold leaf',(.91,.54,.157),.72,.245,.3)
brass=material('Carburettor brass',(.63,.322,.071),.83,.294)
bronze=material('Oiled manganese chain',(.255,.168,.078),.74,.331)
nut=material('Hardened steel',(.24,.264,.28),.92,.243)
dark=material('Through drilled • shadow',(.0025,.0036,.0042),0,.61)
rubber=material('Moulded nitrile',(.013,.016,.019),0,.49,0,(580,.00013,.11,.12,1))
tyre=material('Carbon rubber • wax bloom',(.023,.025,.028),0,.54,0,(678,.000165,.12,.15,1))
tread=material('Scuffed crown • road dust',(.032,.031,.029),0,.66,0,(584,.00022,.15,.28,1))
raised=material('Raised lettering',(.058,.059,.057),0,.58)
saddle=material('Oxblood hide • burnished',(.176,.044,.015),0,.415,.135,(652,.00033,.19,.38,1))
welt=material('Cordovan • bound edge',(.067,.013,.006),0,.35,.17,(500,.00028,.19,.28,1))
flax=material('Waxed flax',(.72,.43,.20),0,.51)
red=material('Vermilion enamel',(.63,.033,.011),.2,.29,.34)
tailred=material('Ruby tail lens',(.61,.006,.004),.32,.181,.55,glass=.27)
porcelain=material('White ceramic',(.88,.843,.72),0,.23,.41)
dial=material('Dial • midnight',(.006,.012,.015),.03,.47)
mint=material('Luminous ink',(.72,.88,.71),0,.395)
optical=material('Flint • headlight glass',(.932,.981,1),0,.025,.12,glass=1)
watch=material('Quartz clock crystal',(.992,1,1),0,.021,0,glass=1)
wp=watch.node_tree.nodes.get('Principled BSDF')
wp.inputs['IOR'].default_value=1.093
wp.inputs['Specular IOR Level'].default_value=.18
for fm in [mint,cream,red]:
    inp=fm.node_tree.nodes.get('Principled BSDF').inputs
    inp['Emission Color'].default_value=fm.diffuse_color
    inp['Emission Strength'].default_value=.07
blued=material('Chromium • heat oxide film',(.71,.75,.79),1,.164)
colour=blued.node_tree.nodes.new('ShaderNodeVertexColor')
colour.layer_name='Temper'
blued.node_tree.links.new(colour.outputs[0],blued.node_tree.nodes.get('Principled BSDF').inputs[0])
heat=[material('Tempered chrome %02d'%i,c,1,.2) for i,c in enumerate([(.53,.35,.146),(.44,.255,.111),(.356,.17,.144),(.265,.158,.28),(.18,.168,.38),(.18,.25,.412),(.264,.365,.52),(.39,.43,.47),(.5,.467,.349),(.62,.526,.346),(.683,.616,.469),(.716,.691,.63),(.715,.73,.748)])]
# Every mesh is emitted directly. Dressed plates use evaluated rolled edges.
def mesh(name,verts,faces,mat,smooth=True,bevel=0):
    me=bpy.data.meshes.new(name)
    me.from_pydata(verts,[],faces)
    me.update()
    ob=bpy.data.objects.new(name,me)
    part.objects.link(ob)
    me.materials.append(mat)
    if smooth:
        me.polygons.foreach_set('use_smooth',[True]*len(me.polygons))
    if bevel:
        mod=ob.modifiers.new('Rolled edge','BEVEL')
        mod.width=bevel
        mod.segments=3
        mod.harden_normals=True
        mod=ob.modifiers.new('Face weighting','WEIGHTED_NORMAL')
        mod.keep_sharp=True
    return ob
def basis(n):
    n=V(n).normalized()
    u=(Z if abs(n.z)<.94 else Y).cross(n).normalized()
    return u,n.cross(u),n
def loft(name,rows,mat,cyclic=False,wrap=True,cap=True,smooth=True,flip=False,bevel=0):
    m=len(rows)
    n=len(rows[0])
    faces=[]
    for j in range(m if cyclic else m-1):
        a=j*n
        b=((j+1)%m)*n
        for i in range(n if wrap else n-1):
            k=(i+1)%n
            faces.append((a+i,a+k,b+k,b+i))
    if not cyclic and cap and wrap:
        faces.extend([tuple(range(n-1,-1,-1)),tuple(range((m-1)*n,m*n))])
    if flip: faces=[f[::-1] for f in faces]
    ob=mesh(name,[p for row in rows for p in row],faces,mat,smooth,bevel)
    if smooth and cap and not cyclic and wrap:
        for j in [-2,-1]: ob.data.polygons[j].use_smooth=False
    return ob
def lathe(name,c,n,profile,mat,N=48,loop=False,smooth=True,phi=0):
    u,v,n=basis(n)
    ring=[u*cos(tau*i/N+phi)+v*sin(tau*i/N+phi) for i in range(N)]
    rows=[[V(c)+n*h+q*r for q in ring] for h,r in profile]
    return loft(name,rows,mat,cyclic=loop,smooth=smooth)
def rod(name,a,b,r,mat,N=24,e=0):
    a=V(a); b=V(b)
    d=b-a; h=d.length
    e=min(e,h*.475,r*.9)
    prof=[(0,r),(h,r)] if not e else [(0,r-e),(.29*e,r-.29*e),(e,r),(h-e,r),(h-.29*e,r-.29*e),(h,r-e)]
    return lathe(name,a,d,prof,mat,N,smooth=N>9)
def cyl(name,c,n,r,h,m,N=40,e=0):
    d=V(n).normalized()*h*.5
    return rod(name,V(c)-d,V(c)+d,r,m,N,e)
def tor(name,c,n,R,r,m,N=56,K=10):
    return lathe(name,c,n,[(sin(tau*i/K)*r,R+r*cos(tau*i/K)) for i in range(K)],m,N,True)
def sphere(name,c,r,m,n=24,k=12,ext=None):
    ext=ext or (1,1,1)
    rows=[]
    for j in range(k+1):
        a=-1.569+3.138*j/k
        rows.append([V(c)+r*V((ext[0]*cos(tau*i/n)*cos(a),ext[1]*sin(tau*i/n)*cos(a),ext[2]*sin(a))) for i in range(n)])
    return loft(name,rows,m)
def plate(name,c,u,v,outline,h,mat,e=0):
    u=V(u).normalized(); v=V(v).normalized(); n=u.cross(v).normalized()
    if sum(p[0]*q[1]-p[1]*q[0] for p,q in zip(outline,outline[1:]+outline[:1]))<0: outline=outline[::-1]
    return loft(name,[[V(c)+x*u+y*v+s*h*.5*n for x,y in outline] for s in (-1,1)],mat,smooth=False,bevel=e)
def box(name,c,sz,m,e=0,u=X,v=Y):
    a,b,h=sz
    return plate(name,c,u,v,[(-a/2,-b/2),(a/2,-b/2),(a/2,b/2),(-a/2,b/2)],h,m,e)
def bolt(name,c,n,r=.006,m=chrome,washer=True):
    n=V(n).normalized(); c=V(c)
    if washer: cyl(name+' • washer',c,n,r*1.28,r*.31,nut,24,r*.09)
    lathe(name,c,n,[(-.83*r,.62*r),(.05*r,.62*r),(.07*r,.9*r),(.22*r,r),(.72*r,r),(.86*r,.82*r)],m,6,False,False,pi/6)
    cyl(name+' • socket',c+n*.862*r,n,r*.42,r*.016,dark,6)
def path(points,steps=6,closed=False):
    pts=list(map(V,points)); n=len(pts)
    def p(i): return pts[i%n if closed else max(0,min(i,n-1))]
    out=[]
    for i in range(n if closed else n-1):
        a,b,c,d=[p(i+j) for j in (-1,0,1,2)]
        ab=(b-a).length; bc=(c-b).length; cd=(d-c).length
        v1=(c-a)*(bc/max(.000001,ab+bc))
        v2=(d-b)*(bc/max(.000001,bc+cd))
        for j in range(steps):
            t=j/steps
            out.append(b*(1-t*t*(3-2*t))+c*(t*t*(3-2*t))+t*(1-t)**2*v1-t*t*(1-t)*v2)
    if not closed: out.append(pts[-1])
    return out
def pipe(name,pts,r,m,N=12,step=0,closed=False):
    pts=path(pts,step,closed) if step else list(map(V,pts))
    rows=[]; k=len(pts)
    for j,p in enumerate(pts):
        n=(pts[(j+1)%k if closed else min(j+1,k-1)]-pts[j-1 if closed else max(0,j-1)]).normalized()
        u=basis(n)[0] if not j else (u-u.dot(n)*n).normalized()
        v=n.cross(u)
        q=r[j] if isinstance(r,list) else r
        rows.append([p+q*(cos(tau*i/N)*u+sin(tau*i/N)*v) for i in range(N)])
    return loft(name,rows,m,cyclic=closed)
def wire(name,pts,r=.003,m=rubber,N=12): return pipe(name,pts,r,m,N,9)
def pol(c,r,a): return V(c)+r*(X*cos(a)+Z*sin(a))
def sp(q,d): return math.copysign(abs(q)**d,q)
def arcpts(c,u,v,r,a,b,N): return [V(c)+r*(u*cos(a+i*(b-a)/N)+v*sin(a+i*(b-a)/N)) for i in range(N+1)]

# A small single-stroke alphabet drawn on a 6 x 10 grid. No font files.
GLYPH={
'A':'00 2A 4A 60|15 55','B':'00 0A 4A 69 67 45 05|45 64 61 40 00','C':'69 5A 1A 09 01 10 50 61',
'D':'00 0A 4A 68 62 40 00','E':'6A 0A 00 60|05 55','F':'6A 0A 00|05 55','G':'68 5A 1A 09 01 10 50 61 65 35',
'H':'00 0A|60 6A|05 65','I':'10 50|30 3A|1A 5A','J':'1A 6A 62 50 20 01 03','K':'0A 00|04 6A|25 60',
'L':'0A 00 60','M':'00 0A 35 6A 60','N':'00 0A 60 6A','O':'09 1A 5A 69 61 50 10 01 09',
'P':'00 0A 5A 69 66 55 05','Q':'09 1A 5A 69 61 50 10 01 09|33 60','R':'00 0A 5A 69 66 55 05|35 60',
'S':'68 5A 1A 09 06 15 55 64 61 50 10 02','T':'0A 6A|3A 30','U':'0A 02 10 50 62 6A',
'V':'0A 30 6A','W':'0A 10 35 50 6A','X':'0A 60|00 6A','Y':'0A 35 6A|35 30','Z':'0A 6A 00 60',
'0':'08 2A 4A 68 62 40 20 02 08','1':'17 3A 30|10 50','2':'08 2A 5A 69 67 01 00 60',
'3':'09 1A 5A 69 67 45 25|45 63 61 50 10 01','4':'50 5A 03 63','5':'6A 0A 06 56 64 61 50 10 01',
'6':'69 5A 2A 08 02 20 40 62 64 55 15 04','7':'0A 6A 20','8':'15 06 09 1A 5A 69 66 55 15 04 01 10 50 61 64 55',
'9':'01 10 40 62 68 4A 2A 08 06 15 55 66','-':'05 65','.':'30 31','/':'00 6A',' ':'','+':'05 65|38 32'}
def label(name,st,c,u,v,h,m,wt=.112,tracking=.93,width=1,slant=0,R=0):
    verts=[]; faces=[]
    c=V(c); u=V(u).normalized(); v=V(v).normalized(); normal=u.cross(v).normalized()
    def pos(x,y,z=0):
        if R: return c+(R+y)*sin(x/R)*u+((R+y)*cos(x/R)-R)*v+normal*z
        return c+x*u+y*v+normal*z
    r=h*wt*.5
    for j,ch in enumerate(st):
        for line in GLYPH[ch].split('|'):
            pts=[(((j-(len(st)-1)/2)*tracking+(int(p[0],16)-3)*.1)*width*h+slant*(int(p[1],16)-5)*.1*h,(int(p[1],16)-5)*.1*h) for p in line.split()]
            for (x0,y0),(x1,y1) in zip(pts,pts[1:]):
                a=atan2(y1-y0,x1-x0); ca=cos(a);sa=sin(a)
                off=len(verts)
                for z in (-max(.00075,r*.59),r*.22):
                    for x,y,t,f in [(x0,y0,-1,-1),(x1,y1,1,-1),(x1,y1,1,1),(x0,y0,-1,1)]:
                        verts.append(pos(x+r*(.48*t*ca-f*sa),y+r*(.48*t*sa+f*ca),z))
                for ids in [(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]: faces.append(tuple(off+i for i in ids))
    return mesh(name,verts,faces,m,False)
def wheel(ax,front):
    sc='Front' if front else 'Rear'
    group(('01' if front else '02')+'    /    '+sc+' wheel  •  40 wire  /  WM')
    C=V((ax,0,.330))
    q=.241 if front else .229
    w=.045 if front else .053
    # Contoured rim with deep centre, rounded hooked flanges and raised bead.
    p=[(0,q-.019),(.009,q-.019),(.012,q-.017),(.014,q-.009),(.017,q-.006),(.023,q-.007),(.026,q-.007),(.028,q-.005),(.029,q+.003),(.032,q+.005),(.032,q+.008),(.030,q+.009),(.027,q+.009),(.023,q+.002),(.015,q+.001),(0,q+.001)]
    lathe('Rolled alloy rim',C,Y,(p+[(-x,y) for x,y in p[-2:0:-1]])[::-1],ally,160,True)
    for s in (-1,1):
        tor('Polished rim lip',C+s*.031*Y,Y,q+.006,.0021,chrome,160,8)
    shoulder=.332-w
    p=[(0,q-.001),(.025,q-.001),(.029,q+.009),(w-.005,q+.012),(w-.002,q+.018),(w-.0006,shoulder-.009),(w,shoulder),(w-.00015,shoulder+.003)]
    p.extend([(w*cos(i*pi/100),shoulder+(w-.0045)*sin(i*pi/100)) for i in range(4,51,2)])
    lathe(sc+' • bias ply casing',C,Y,(p+[(-x,y) for x,y in p[-2:0:-1]])[::-1],tyre,192,True)
    # Road-contact blocks are sweeps on a toroidal crown, with chamfered land edges.
    vs=[]; fs=[]
    for row in range(64):
        for s in (-1,1):
            for typ,(low,high,skew) in enumerate([(0.018,.397,.40),(.436,.83,.39),(.872,1.275,-.14)]):
                a0=(row+(s==1)*.5+(.16 if typ==1 else .51 if typ==2 else -.25))
                cols=[(0,-.005),(0,-.001),(.055,0),(.48,0),(.945,0),(1,-.001),(1,-.005)]
                start=len(vs)
                for t,dh in [(0,-.0055),(.001,-.0015),(.06,0),(.29,0),(.52,0),(.75,0),(.94,0),(.999,-.0015),(1,-.0055)]:
                    theta=low+t*(high-low)
                    for b,db in cols:
                        ang=tau*(a0+b*(.88-.05*typ)+skew*t+.04*sin(t*pi))/64
                        r=shoulder+(w+dh+db)*cos(theta)
                        p=C+(X*cos(ang)+Z*sin(ang))*r+s*Y*(w+dh+db)*sin(theta)
                        p.z=max(.00002,p.z)
                        vs.append(p)
                for i in range(8):
                    for j in range(6):
                        a=start+7*i+j
                        f=(a,a+1,a+8,a+7)
                        fs.append(f if s<0 else f[::-1])
    mesh('64 pitch • chevron tyre tread',vs,fs,tread)
    for s in (-1,1):
        side=s*Y
        u=-s*X
        for dr,lat in [(-.014,-.0015),(-.011,-.0007),(.011,-.0011),(.014,-.0018)]:
            tor('Sidewall moulding',C+side*(w+lat),Y,shoulder-.003+dr,.00118,tyre,160,8)
        def legend(text0,angle,h):
            a=radians(angle)
            va=Z*cos(a)+u*sin(a); ua=u*cos(a)-Z*sin(a)
            label('Raised tyre legend • '+text0,text0,C+va*(shoulder-.004)+side*(w+.00018),ua,va,h,raised,.145,1.10,1,.15,shoulder-.004)
        legend('HARTFELL',-18,.014)
        legend('3.25 - 19' if front else '4.00 - 18',45,.009)
        legend('SPRINT  TT',164,.012)
        legend('NYLON  4PR',251,.008)
    # Twin staggered flanges: alternate elbow direction on each side, two-cross.
    r=.115 if front else .091
    cyl('Cast drum • barrel',C,Y,r-.018,.099,cast,96,.003)
    for i in range(-4,5):
        cyl('Drum cooling ring',C+.009*i*Y,Y,r-.008,.003,ally,80,.00092)
    for s in (-1,1):
        side=s*Y
        cyl('Spoke flange',C+side*.045,side,r+.0015,.006,ally,96,.001)
        tor('Spoke bead',C+side*.048,side,r-.013,.0025,nut,96)
        for j in range(20):
            k=2*j+(s>0)
            phase=tau*k/40
            d=1 if j%2==0 else -1
            angle=phase+d*2*tau/20
            B=pol(C+side*.045,r-.0048,angle)
            A=pol(C+side*.008,q-.016,phase)
            bend=B+side*d*.0055
            n=(A-bend).normalized()
            pipe('Lace %02d  •  '%(k+1)+('pull' if d==1 else 'push'),[B-side*d*.004,B+side*d*.003,bend+n*.0023,A],.00161,chrome,10)
            cyl('Spoke rivet',B-side*d*.0037,Y,.00325,.0028,chrome,12,.00075)
            rod('Brass spoke nipple',A-n*.019,A,.0033,ally,12,.00045)
            rod('Nipple hex',A-n*.014,A-n*.006,.00372,nut,6)
            rod('Dimple',A-n*.006,A,.00495,chrome,16,.001)
    a=-.55
    b=pol(C,q-.018,a); v=X*cos(a)+Z*sin(a)
    rod('Schrader stem',b,b-.028*v,.004,rubber)
    cyl('Valve dust cap',b-.03*v,v,.005,.011,brass,12,.001)
    # Front twin leading shoe plates. Rear near side carries a single leading shoe.
    for s in (-1,1):
        if s==1 and not front: continue
        side=s*Y
        r0=r-.015
        D=C+side*.051
        lathe('Brake anchor plate',D,side,[(-.004,r0),(.001,r0+.002),(.004,r0),(.006,r0-.007),(.0066,r0-.013),(.012,r0-.029),(.013,.027),(.018,.022),(.018,.016)],satin,96)
        for rad in [r0,r0-.008,.026]:
            tor('Machined concentric',D+side*((.0043 if rad==r0 else .0067) if rad>.03 else .014),side,rad,.0016,chrome,96)
        for i in range(8):
            t=tau*(i+.5)/8; p=pol(D+side*.007,r0-.012,t)
            bolt('Hub rivet',p,side,.0031,chrome,False)
        for i in [-2,-1,0,1,2]:
            t=pi+i*.29
            rod('Stiffening web',pol(D+side*.012,.023,t),pol(D+side*.008,r0-.014,t),.00235,ally)
        # Scoops have a curved duct, an open dark mouth and individual guard bars.
        B=D+side*.011
        ws=.92 if front else .57
        rows=[]
        for dx,dy,h in [(.003,-.005,.016),(.03,.005,.03),(.056,.018,.036),(.085,.024,.034)]:
            rows.append([B+ws*(dx*X+z*Z+y*side) for z,y in [(-h,-.010),(-h,dy*.6),(-h*.8,dy),(h*.8,dy),(h,dy*.6),(h,-.01)]])
        loft('Cast ram scoop',rows,ally,smooth=False,flip=s==-1,bevel=.00145)
        vent=B+ws*(.0852*X+.007*side)
        box('Scoop mouth',vent,(.002,.026*ws,.051*ws),dark,.0006)
        for j in range(-5,6):
            p=vent+X*.0011+Z*j*.0046*ws
            rod('Intake gauze',p-side*.013*ws,p+side*.013*ws,.00048,nut,8)
        for j in range(-2,3):
            p=vent+X*.0011+side*j*.0048*ws
            rod('Intake gauze',p-Z*.025*ws,p+Z*.025*ws,.00048,nut,8)
        if front:
            ends=[]
            for i in (-1,1):
                a=B-side*.002+X*.022+i*Z*.070
                b=a-X*.078+.015*Z
                cyl('Brake cam',a,side,.011,.019,nut,32,.002)
                rod('Forged cam arm',a+side*.008,b+side*.008,.006,chrome,24,.001)
                bolt('Cam bolt',a+side*.011,side,.007)
                bolt('Clevis',b+side*.011,side,.0045,brass)
                ends.append(b+side*.008)
            rod('TLS balance link',*ends,.0028,chrome)
            cyl('Turnbuckle',(ends[0]+ends[1])*.5,Z,.005,.039,nut,6)
            rod('Cable reaction',C+side*.062-.072*X+.023*Z,C+side*.08-.062*X+.059*Z,.007,cast)
            if s==-1:
                wire('Brake cable • exposed core',[ends[0],(.628,-.085,.34),(.638,-.08,.389)],.00195,chrome)
                cyl('Brake adjuster',(.638,-.08,.389),Z,.005,.024,brass,6)
        else:
            a=D+side*.016-X*.043-Z*.031; b=a+X*.022-Z*.064
            rod('Rear brake lever',a,b,.006,chrome)
            bolt('Brake pinch',a,side,.006)
            rod('Rear brake pull',b,(-.225,-.114,.259),.0028,chrome)
    cyl('Through spindle',C,Y,.013,.237 if front else .273,nut,36,.001)
    for s in (-1,1):
        cyl('Axle spacer',C+Y*s*.082,Y,.018,.04,ally,36,.0015)
        bolt('Axle nut',C+Y*s*(.118 if front else .135),Y*s,.015)
wheel(.7,True)
wheel(-.7,False)

group('03    /    Welded double cradle • rear suspension')
rear=V((-.7,0,.330))
pivot=V((-.195,0,.354))
F=V((.7,0,.330))
rake=.49
U=V((-rake,0,1)).normalized()
T=V((1,0,rake)).normalized()
def fork(z,s=0): return F+(z-.33)*U/U.z+Y*.100*s
def stem(z):return fork(z)-T*.055
rod('Head stock',stem(.811),stem(.947),.032,black,52)
for z in [.808,.947]:
    cyl('Headset bearing',stem(z),U,.036,.016,chrome,48,.0025)
for s in [-1,1]:
    side=s*Y
    frame=[stem(.894)+side*.015,(.292,s*.042,.805),(.248,s*.073,.740),(.135,s*.121,.713),(-.185,s*.097,.707),(-.329,s*.098,.705),(-.492,s*.094,.704),(-.657,s*.092,.708)]
    pipe('Featherweight top tube',frame,.01525,black,20,9)
    a=stem(.839)+side*.017
    pts=[a,(.322,s*.062,.724),(.303,s*.072,.615),(.276,s*.075,.475),(.239,s*.082,.302),(.198,s*.088,.221),(.117,s*.099,.186),(-.126,s*.098,.184),(-.194,s*.106,.216),(-.205,s*.111,.353),(-.218,s*.113,.435),(-.264,s*.107,.591),(-.303,s*.099,.705)]
    pipe('Continuous cradle • mandrel bends',pts,.016,black,22,9)
    wire('Lug seam',[a,(.349,s*.045,.793),(.306,s*.051,.785),(.268,s*.063,.756)],.0128,black,16)
    rod('Rear triangulation',(-.206,s*.112,.354),(-.301,s*.108,.468),.013,black,24)
    rod('Upper triangulation',(-.301,s*.108,.468),(-.497,s*.094,.704),.013,black,24)
    rod('Rear loop stay',(-.407,s*.096,.597),(-.635,s*.092,.708),.0105,black,20)
    plate('Pivot lug',(-.211,s*.108,.349),X,Z,[(-.055,.012),(-.013,.065),(.01,.061),(.031,-.033),(-.01,-.05)],.011,black,.004)
    plate('Rearset carrier',(-.235,s*.125,.344),X,Z,[(-.09,-.048),(-.074,-.060),(.035,-.013),(.048,.023),(.017,.05),(-.038,.018)],.013,satin,.005)
    for x,z in [(-.253,.349),(-.272,.324),(-.293,.311)]:
        cyl('Recess', (x,s*.132,z),side,.008,.0023,iron,32,.001)
    y=.120 if s==1 else .096
    A=pivot+side*y
    B=rear+side*y
    rod('Swinging arm • box',A,B,.018,black,24,.002)
    plate('Axle slot',B,X,Z,[(-.042,-.021),(.036,-.021),(.059,-.014),(.059,.014),(.036,.021),(-.042,.021)],.025,black,.005)
    box('Chain tension block',B+side*.013,(.049,.008,.029),nut,.004)
    rod('Axle adjuster',B-X*.047,B-X*.021,.005,chrome,12)
    bolt('Tensioner nut',B-X*.045,-X,.006)
    bolt('Fulcrum',pivot+side*.134,side,.013)
    # Telescopic shocks with actual pitched wire.
    A=V((-.656,s*.143,.348)); B=V((-.489,s*.132,.691))
    d=B-A; L=d.length; n=d.normalized()
    for j,P in enumerate([A,B]):
        rod('Shock mount',P,P-side*.047,.0158,black,28,.0017)
        cyl('Shock eye',P,side,.021,.028,ally,32,.0035)
        cyl('Shock eye bush',P+.014*side,side,.013,.006,rubber,32,.002)
        bolt('Shock mounting',P+side*.018,side,.0095)
    rod('Shock lower body',A+n*.014,A+n*.153,.0196,nut,36,.003)
    rod('Polished damper shaft',A+n*.13,B-n*.013,.011,chrome)
    for i in range(5):
        cyl('Preload adjuster',A+n*(.051+i*.006),n,.022,.0038,chrome,36,.00045)
    for P in [A+n*.086,B-n*.046]: cyl('Spring platform',P,n,.032,.014,ally,44,.003)
    rod('Upper shroud',B-n*.049,B-n*.008,.026,chrome,36,.004)
    u,v,_=basis(n)
    coil=[]
    for i in range(373):
        t=i/372
        a=10.75*t*tau
        coil.append(A+n*(.093+(L-.150)*t)+.025*(u*cos(a)+v*sin(a)))
    pipe('Progressive spring • 10¾ turns',coil,.0046,chrome,12)
    # Rearsets, folding rubbers and heel rest.
    pc=V((-.304,s*.135,.302))
    rod('Footrest stem',pc,pc+side*.107,.009,nut,20,.001)
    cyl('Pillion support boss',pc,side,.017,.027,ally,32,.002)
    cyl('Footrest rubber',pc+side*.075,side,.014,.083,rubber,36,.003)
    for i in range(13): cyl('Rest rib',pc+side*(.038+.006*i),side,.0157,.0035,tyre,28,.0011)
    cyl('Footrest end',pc+side*.118,side,.0125,.0055,ally,32,.001)
    rod('Gear change' if s==1 else 'Foot brake',pc+side*.024,(-.179,s*.158,.264),.0067,ally,20,.002)
    rod('Toe piece',(-.179,s*.154,.264),(-.179,s*.215,.264),.0095,rubber,28,.002)
    rod('Actuation rod',(-.237,s*.160,.284),(-.221,s*.11,.259),.0045,nut)
rod('Swingarm spindle',pivot-.139*Y,pivot+.139*Y,.020,black)
for x,hh,y in [(-.49,.7,.094),(-.306,.705,.098),(.135,.711,.117),(.198,.22,.088),(-.117,.184,.09),(-.229,.477,.101)]:
    rod('Cross member',(x,-y,hh),(x,y,hh),.0125,black)
wire('Rear seat loop',[(-.653,-.092,.708),(-.756,-.085,.712),(-.804,-.061,.713),(-.816,0,.713),(-.804,.061,.713),(-.756,.085,.712),(-.653,.092,.708)],.0125,black,16)
A=V((-.146,.107,.229)); B=V((-.253,.31,.006))
plate('Stand drop bracket',(-.151,.098,.216),X,Z,[(-.034,.009),(.011,.033),(.021,.009),(.015,-.034),(-.013,-.031)],.021,black,.003)
rod('Stand lug',A-Y*.026,A+Y*.035,.015,black)
stand=wire('Side stand',[A,A+V((-.019,.088,-.014)),B+V((.037,-.017,.029)),B],.010,black,16)
box('Stand shoe',B,(.068,.032,.012),black,.004)
toe=wire('Stand toe',[B,B+Y*.035,B+Y*.046+Z*.016],.006,nut)
# Trim the welds at the plane of the shoe, as on a surface grinder.
for keeper in (stand,toe):
    for vert in keeper.data.vertices:
        vert.co.z=max(vert.co.z,.00012)
    keeper.data.update()
bolt('Stand pivot',A+Y*.036,Y,.011)
group('04    /    Final drive    •    5/8 inch duplex plates')
pitch=.015875
R1=pitch/(2*sin(pi/40)); R2=pitch/(2*sin(pi/19))
c1=rear+.074*Y
# Solve centre distance for a whole, even number of links along both tangents.
length=106*pitch
def length_at(d):
    delta=math.asin((R1-R2)/d)
    return 2*sqrt(d*d-(R1-R2)**2)+(pi+2*delta)*R1+(pi-2*delta)*R2
d=.598
for i in range(5): d-=(length_at(d)-length)*.5
c2=c1+X*sqrt(d*d-.019*.019)+Z*.019
a0=math.asin(.019/d)
delta=math.asin((R1-R2)/d)
a1=a0+pi/2-delta
a2=a0-pi/2+delta
l=sqrt(d*d-(R1-R2)**2)
L1=R1*(pi+2*delta)
L2=R2*(pi-2*delta)
def along(s):
    if s<L1:return pol(c1,R1,a1+s/R1)
    s-=L1
    if s<l:return pol(c1,R1,a2).lerp(pol(c2,R2,a2),s/l)
    s-=l
    if s<L2:return pol(c2,R2,a2+s/R2)
    return pol(c2,R2,a1).lerp(pol(c1,R1,a1),(s-L2)/l)
for C,R,K,offset in [(c1,R1,40,a1),(c2,R2,19,a2+((pitch-(L1+l)%pitch)%pitch)/R2)]:
    rows=[]
    radii=[(.0,-.005),(.155,-.0048),(.276,-.0035),(.401,.003),(.46,.0041),(.54,.0041),(.599,.003),(.724,-.0035),(.845,-.0048)]
    for h,rim in [(-.004,False),(-.004,True),(.004,True),(.004,False)]:
        rows.append([pol(C+Y*h,R+dr if rim else R*.75,offset+tau*(j+q)/K) for j in range(K) for q,dr in radii])
    loft('%d tooth sprocket'%K,rows,nut,cyclic=True,smooth=False,flip=True,bevel=.00055)
    cyl('Final drive • carrier',C-Y*.023,Y,R*.43,.048,cast,64,.002)
    for j in range(7):
        a=tau*j/7
        v=X*cos(a)+Z*sin(a); u=Z*cos(a)-X*sin(a)
        plate('Spider',C+v*R*.557,v,u,[(-.25*R,-.118*R),(.25*R,-.16*R),(.25*R,.16*R),(-.25*R,.118*R)],.009,satin,.002)
        bolt('Sprocket fixing',C+v*R*.69+Y*.004,Y,R*.055)
for i in range(106):
    A=along(i*pitch); B=along(((i+1)%106)*pitch); n=(B-A).normalized()
    up=n.cross(Y)
    cyl('Roller %03d'%i,A,Y,.00476,.012,iron,12,.00035)
    cyl('Roller pin %03d'%i,A,Y,.00255,.0203,ally,12,.00035)
    outline=[(-.013,0),(-.012,.0036),(-.009,.0054),(-.006,.0054),(0,.00385),(.006,.0054),(.009,.0054),(.012,.0036),(.013,0),(.012,-.0036),(.009,-.0054),(.006,-.0054),(0,-.00385),(-.006,-.0054),(-.009,-.0054),(-.012,-.0036)]
    for s in [-1,1]:
        plate('Chain %03d • '%i+('outer' if i%2 else 'inner'),(A+B)*.5+Y*s*(.0084 if i%2 else .0063),n,up,outline,.00172,bronze if i%2 else nut,.00038)
group('05    /    Telescopic fork  •  mudguards')
for s in (-1,1):
    side=s*Y
    rod('Fork leg • slider',fork(.302,s),fork(.573,s),.0255,ally,48,.006)
    cyl('Axle clamp',fork(.33,s),Y,.029,.039,ally,48,.003)
    bolt('Pinch bolt',fork(.31,s)+side*.021,side,.005)
    rod('Stanchion',fork(.515,s),fork(.986,s),.0176,chrome,48,.0018)
    for z in [.544,.555,.564,.771]:
        cyl('Gaiter collar',fork(z,s),U,.0285,.009,chrome,48,.001)
    profile=[(0,.024),(.012,.024)]
    L=(.777-.563)/U.z
    for i in range(16):
        h=(L-.024)/16
        for t,r in [(0,.022),(.18,.024),(.36,.031),(.46,.032),(.63,.032),(.78,.030)]:
            profile.append((.012+(t+i)*h,r))
    profile.extend([(L-.012,.023),(L,.023)])
    lathe('16 fold gaiter',fork(.563,s),U,profile,rubber,40)
    for z in [.793,.957]:
        cyl('Yoke collar',fork(z,s),U,.03,.031,ally,40,.0025)
        bolt('Fork clamp',fork(z,s)+side*.029,side,.0065)
    bolt('Preload cap',fork(.983,s),U,.0165)
    P=fork(.48,s)
    rod('Mudguard bridge support',P,P+T*.04,.0075,ally)
    bolt('Bridge lug',P+T*.036+side*.005,side,.0055)
for z in [.793,.957]:
    plate('Billet yoke',fork(z),T,Y,[(-.075,-.029),(-.035,-.107),(.012,-.125),(.026,-.098),(.019,0),(.026,.098),(.012,.125),(-.035,.107),(-.075,.029)],.022,satin,.005)
rod('Steering post',stem(.921),stem(.957)+U*.013,.015,nut,32)
bolt('Steering stem nut',stem(.957)+U*.012,U,.021)
def guard(center,o1,o2,r,w,m):
    rows=[]
    for i in range(101):
        a=radians(o1+(o2-o1)*i/100)
        row=[]
        for j in range(25):
            b=-1.14+2.28*j/24
            ang=a+radians(2.1*(cos(b)-1)*(math.exp(-(100-i)*.7)-math.exp(-i*.7)))
            row.append(pol(center+Y*w*sin(b),r-w*(1-cos(b))*.73,ang))
        rows.append(row)
    shell=loft('Rolled mudguard',rows,m,wrap=False,cap=False)
    mod=shell.modifiers.new('Gauge 18','SOLIDIFY');mod.thickness=.00185
    for j in [0,-1]:
        pipe('Guard seam',[row[j] for row in rows],.00245,chrome,10)
        pipe('End trim',rows[j],.0019,chrome,10)
    for j in [10,14]:pipe('Lining',[row[j] for row in rows],.00105,gilt,8)
guard(F,34,156,.359,.068,green)
guard(rear,34,116,.354,.073,black)
for s in (-1,1):
    for a in [52,144]:
        b=pol(F+Y*s*.061,.332,radians(a))
        wire('Fender steady',[fork(.48,s)+.035*T,(.642 if a==144 else .695,s*.073,.523),b],.0041,chrome)
        bolt('Fender rivet',b,s*Y,.0044)
    rod('Tail guard stay',(-.49,s*.096,.704),(-.496,s*.061,.59),.006,black)

group('06    /    648 cm³ parallel twin  •  dry sump')
crank=V((.081,0,.323))
# Rocker-box and cylinder geometry share a 6.3 degree inclination.
up=V((.11,0,1)).normalized()
fw=Y.cross(up)
def eng(z,y=0,x=0):return crank+(z-.323)*up/up.z+y*Y+x*fw
def outline2(points,steps=15):
    return [(p.x,p.y) for p in path([(x,z,0) for x,z in points],steps,True)]
def ovalPlate(name,c,u,v,rx,ry,h,m,e,k=.60,N=144):
    return plate(name,c,u,v,[(rx*sp(cos(tau*i/N),k),ry*sp(sin(tau*i/N),k)) for i in range(N)],h,m,e)
outline=outline2([(-.168,.331),(-.149,.393),(-.106,.414),(-.036,.414),(.004,.451),(.16,.453),(.211,.395),(.222,.325),(.202,.265),(.156,.217),(.093,.201),(-.06,.211),(-.141,.248)])
case=plate('Crankcase • split casting',O,X,Z,outline,.21,cast,.008)
# Machine a recess for the inner run of chain behind the primary cover.
cutter=box('Mill',(-.159,.094,.342),(.264,.075,.135),iron)
relief=case.modifiers.new('Chain clearance','BOOLEAN')
relief.operation='DIFFERENCE'
relief.object=cutter
relief.solver='EXACT'
bpy.context.view_layer.update()
case.data=bpy.data.meshes.new_from_object(case.evaluated_get(bpy.context.evaluated_depsgraph_get()))
case.modifiers.clear()
bpy.data.objects.remove(cutter,do_unlink=True)
rod('Countershaft',c2-Y*.043,c2,.014,nut,32,.001)
ovalPlate('Sump pan',(.04,0,.205),X,Y,.123,.083,.033,iron,.005)
for i in range(-6,7):
    box('Sump fin',(.04,.011*i,.189),(.194,.0044,.018),satin,.0021)
bolt('Sump drain',(.058,0,.181),-Z,.012)
for s in (-1,1):
    side=s*Y
    # Distinct clutch cover and timing chest.
    if s==1:
        out=outline2([(-.166,.327),(-.152,.381),(-.117,.413),(-.052,.425),(.073,.421),(.139,.406),(.175,.362),(.182,.317),(.145,.251),(.063,.229),(-.068,.226),(-.138,.258)])
    else:
        out=outline2([(-.134,.348),(-.106,.391),(-.018,.41),(.009,.434),(.14,.436),(.194,.391),(.204,.338),(.183,.269),(.128,.221),(.05,.222),(-.01,.245),(-.045,.284),(-.107,.30)])
    plate('Paper gasket',side*.109,X,Z,out,.0095,iron,.002)
    plate('Primary chaincase' if s==1 else 'Timing chest',side*.126,X,Z,out,.032,ally,.008)
    pipe('Case joint • bead',[(x,s*.138,z) for x,z in out],.003,chrome,10,0,True)
    for j in range(0,len(out),15):
        x,z=out[j]
        bolt('Case screw',(x*.924+.002,s*.142,.33+(z-.33)*.914),side,.0047,nut)
    C=V((-.066 if s==1 else .083,s*.137,.323))
    rad=.096 if s==1 else .082
    lathe('Clutch dome' if s==1 else 'Cam gear cover',C,side,[(0,rad),(.005,rad),(.011,rad-.002),(.019,rad-.01),(.027,rad-.026),(.031,rad-.043),(.032,rad-.047)],ally,92)
    tor('Case witness',C+side*.011,side,rad-.002,.00165,chrome,92)
    cyl('Timing medallion',C+side*.032,side,.034,.005,green,64,.0017)
    tor('Badge rim',C+side*.0348,side,.032,.0017,gilt)
    label('Maker stamp','VEYRN',C+side*.0351,-s*X,Z,.010,cream,.15,.98,1,.19)
    for j in [-1,1]:
        bolt('Inspection screw',C+side*.035+Z*j*.021,side,.003,chrome,False)
    C2=V((.102 if s==1 else -.068,s*.143,.341))
    rr=.056 if s==1 else .046
    lathe('Alternator cap' if s==1 else 'Breaker points cover',C2,side,[(-.004,rr),(.004,rr),(.009,rr-.004),(.013,rr-.012),(.014,rr-.013)],satin,72)
    for j in [-1,0,1]:
        rod('Raised casting rib',C2+side*.014+j*.009*Z-.028*X,C2+side*.014+j*.009*Z+.028*X,.00215,chrome,12)
    for i in range(4):
        bolt('Slotted fastener',pol(C2+side*.014,rr-.012,pi*i/2+.6),side,.0036,nut,False)
    cyl('Oil level plug',(-.012,s*.147,.395),side,.014,.013,brass,6)
    cyl('Inspection button',(-.012,s*.154,.395),side,.0088,.0023,ally,36,.0006)
    rod('Slotted recess',(-.017,s*.155,.392),(-.007,s*.155,.398),.0009,iron,10)
    plate('Front engine hanger',(.223,s*.095,.313),X,Z,[(-.041,.068),(.048,.028),(.026,-.048),(-.038,-.044)],.014,black,.005)
    for x,z in [(.201,.28),(.207,.36),(.244,.316)]:
        bolt('Hanger bolt',(x,s*.104,z),side,.0085)
    plate('Rear engine hanger',(-.159,s*.099,.315),X,Z,[(-.044,.071),(.028,.052),(.02,-.068),(-.046,-.075)],.015,black,.004)
    for x,z in [(-.143,.33),(-.188,.256)]:
        bolt('Gearbox mount',(x,s*.107,z),side,.008)
# Flanged barrel block and fin stacks with exposed bright edge.
ovalPlate('Base flange',eng(.442),fw,Y,.087,.125,.024,cast,.005,.39)
for s in (-1,1):
    cyl('Cylinder liner',eng(.517,s*.059),up,.058,.151,iron,56,.002)
    for x in (-.063,.06):
        rod('Tie stud',eng(.443,s*.089,x),eng(.651,s*.089,x),.0063,nut,16)
        bolt('Barrel nut',eng(.457,s*.089,x),up,.010,chrome)
for i in range(11):
    z=.46+i*.011
    rx=.079+.002*cos(i*.6)
    ry=.128+.003*cos(i*.41)
    ovalPlate('Barrel • fin %02d'%(i+1),eng(z),fw,Y,rx,ry,.0058,iron,.00125,.57)
    ovalPlate('Diamond-cut edge',eng(z+.0004),fw,Y,rx+.00035,ry+.00035,.00135,nut,.00025,.57)
ovalPlate('Copper head gasket',eng(.581),fw,Y,.082,.124,.006,bronze,.001,.46)
ovalPlate('Combustion head',eng(.614),fw,Y,.083,.121,.071,cast,.004,.53)
for i in range(7):
    z=.586+i*.0107
    ovalPlate('Head • fin %02d'%(i+1),eng(z),fw,Y,.094+.003*sin(i*.72),.138+.005*sin(i*.68),.0048,satin,.0011,.52)
for q0 in (-1,1):
    x=.051*q0
    ovalPlate('Rocker box flange',eng(.656,0,x),fw,Y,.039,.132,.013,nut,.003,.46)
    ovalPlate('Twin rocker cover',eng(.671,0,x),fw,Y,.036,.128,.031,ally,.007,.52)
    for i in range(-2,3):
        rod('Polished cover rib',eng(.685,-.095,x+i*.010),eng(.685,.095,x+i*.010),.0025,satin,12)
    for s in (-1,1):
        C=eng(.67,s*.128,x)
        cyl('Rocker spindle end',C,s*Y,.017,.016,satin,40,.003)
        bolt('Rocker spindle',C+s*.008*Y,s*Y,.008,brass)
        plug=eng(.69,s*.081,x)
        cyl('Valve inspection',plug,up,.024,.011,chrome,36,.0015)
        cyl('Inspection hex',plug+up*.006,up,.014,.008,nut,6)
for s in (-1,1):
    side=s*Y
    for x in (-.084,.085):
        rod('Pushrod tunnel',eng(.433,s*.05,x*.82),eng(.596,s*.05,x),.0109,chrome,32)
        for z in [.461,.57]:
            cyl('Tube seal',eng(z,s*.05,x*(.82+.18*(z-.433)/.163)),up,.013,.014,brass,28,.001)
    # Spark plugs and copper-core braided leads to coils under tank.
    P=eng(.625,s*.132,-.006)
    n=(side*.63+up*.87).normalized()
    cyl('Plug • copper seal',P,n,.014,.009,brass,28,.0015)
    cyl('Plug • shoulder',P+n*.009,n,.012,.013,chrome,6)
    cyl('Porcelain insulator',P+n*.025,n,.0078,.025,porcelain,32,.0011)
    for j in range(4):cyl('Glaze rib',P+n*(.019+.0041*j),n,.0094,.0023,porcelain,28,.0009)
    cyl('Suppressor boot',P+n*.044,n,.0103,.024,black,32,.0027)
    wire('HT lead',[P+n*.052,(.104,s*.161,.691),(.063,s*.16,.704),(-.017,s*.141,.679),(-.069,s*.104,.673)],.0039,rubber)
    rod('Ignition coil',(-.087,s*.104,.673),(-.035,s*.104,.673),.016,black,24,.002)
    rod('Coil bracket',(-.082,s*.106,.666),(-.082,s*.106,.712),.008,nut,20,.001)
    wire('Oil return',[(-.154,s*.101,.307),(-.151,s*.135,.407),(-.063,s*.126,.46),(.038,s*.123,.527),(.061,s*.144,.603)],.00395,nut)
    bolt('Banjo union',(.061,s*.144,.603),side,.008,brass)
group('07    /    Monobloc twin slide carburettors')
for s in [-1,1]:
    side=s*Y
    C=V((-.056,s*.073,.591))
    n=V((-1,0,.045)).normalized()
    rod('Manifold',C-X*.018,eng(.603,s*.071,-.065),.024,iron,36,.0017)
    for x in [-.033,.022]:
        cyl('Manifold clamp',C+X*(x+.024),X,.028,.009,chrome,48,.0014)
    cyl('Carb body',C,Z,.029,.082,cast,40,.004)
    cyl('Mixing throat',C,n,.025,.083,satin,40,.002)
    cyl('Float bowl',C-.047*Z,Z,.032,.036,satin,40,.003)
    cyl('Bowl seam',C-.032*Z,Z,.034,.005,ally,40,.001)
    bolt('Drain jet',C-.065*Z,-Z,.008,brass)
    cyl('Slide cap',C+.045*Z,Z,.024,.017,ally,36,.002)
    for j in range(18):
        a=tau*j/18
        cyl('Cap knurl',C+.045*Z+.024*(X*sin(a)+Y*cos(a)),Z,.0013,.011,nut,8)
    cyl('Cable ferrule',C+.058*Z,Z,.005,.017,brass,6)
    cyl('Pilot jet',C-.006*Z+side*.029,side,.009,.017,brass,6)
    rod('Mixture screw',C+side*.036,C+side*.044,.003,chrome)
    wire('Bowden split',[C+.065*Z,(-.042,s*.051,.678),(-.017,s*.028,.713),(.119,s*.033,.730),(.172,s*.033,.730),(.27,.013,.743),(.309,.016,.748)],.0024,rubber)
    # Revolved bell mouth with dark throat and rolled lip, open down its bore.
    lathe('Velocity stack',C,n,[(.032,.024),(.053,.023),(.07,.024),(.081,.027),(.089,.033),(.094,.041),(.097,.042),(.099,.041),(.099,.039),(.095,.032),(.089,.027),(.081,.0235),(.067,.0208),(.032,.0208)],ally,64,True)
    cyl('Venturi shadow',C+n*.049,n,.0209,.002,dark)
    tor('Bell lip',C+n*.096,n,.041,.0019,chrome)
    cyl('Fuel union',C-.034*Z+side*.032,side,.0086,.013,brass,6)
    wire('Fuel feed',[C-.034*Z+side*.025,C-.04*Z+side*.049,(-.142,s*.138,.56),(-.18,s*.133,.627),(-.157,s*.125,.719)],.0049,welt)
    cyl('Reserve tap',(-.157,s*.125,.720),Z,.011,.053,brass,6)
    bolt('Petrol cock',(-.157,s*.135,.704),side,.008)
    port=V((-.12 if s<0 else -.139,s*.148,.351))
    rod('Oil feed banjo',port-side*.021,port+side*.006,.0106,brass,32,.0015)
    bolt('Banjo cap',port+side*.007,side,.0073,chrome)
    wire('Oil hose',[port,(-.168,s*.157,.371),(-.199,s*.149,.401),(-.314,s*.149,.444),(-.324,s*.145,.494),(-.318,s*.12,.509)],.006,rubber)
group('08    /    Kickstart • exhaust system')
A=V((-.096,-.151,.268))
rod('Starter spindle',A+Y*.055,A-.044*Y,.016,nut,32,.0025)
bolt('Starter clevis',A-Y*.045,-Y,.012)
pipe('Kick start lever',[A-.042*Y,(-.117,-.209,.31),(-.129,-.214,.394),(-.174,-.21,.453),(-.183,-.211,.468)],.0093,chrome,20,8)
rod('Kickstart folding pedal',(-.183,-.202,.468),(-.183,-.289,.468),.009,ally)
rod('Starter grip',(-.183,-.218,.468),(-.183,-.29,.468),.0126,rubber,32,.001)
for j in range(10):cyl('Pedal rings',(-.183,-.225-.0062*j,.468),Y,.0139,.0032,tyre,28,.0007)
bolt('Pedal end',(-.183,-.29,.468),-Y,.007)
for s in [-1,1]:
    side=s*Y
    C=eng(.610,s*.079,.091)
    n=V((1,s*.46,-.115)).normalized()
    cyl('Exhaust port',C,n,.03,.031,iron,48,.0028)
    for j in range(4):
        cyl('Port fin',C+n*(.006+.005*j),n,.033-j*.001,.0033,satin,40,.0009)
    pts=path([C,C+n*.031,(.27,s*.138,.585),(.318,s*.151,.533),(.332,s*.152,.466),(.315,s*.151,.388),(.271,s*.15,.267),(.229,s*.149,.197),(.169,s*.147,.168),(.094,s*.147,.162),(-.074,s*.145,.161),(-.215,s*.164,.164),(-.321,s*.178,.179)],10)
    ob=pipe('Swept header • straw to blue oxides',pts,.0212,blued,36)
    oxide=ob.data.color_attributes.new(name='Temper',type='FLOAT_COLOR',domain='POINT')
    dist=0
    for j in range(len(pts)):
        if j:dist+=(pts[j]-pts[j-1]).length
        for k in range(36):
            t=min(len(heat)-.0001,max(0,(dist+.003*sin(.34*k))/.274*len(heat)))
            ix=int(t)
            a=V(heat[ix].diffuse_color);b=V((heat+[chrome])[ix+1].diffuse_color)
            oxide.data[j*36+k].color=a.lerp(b,t-ix)
    P=V((-.315,s*.178,.178)); v=V((-.611,s*.018,.120)).normalized()
    lathe('Reverse cone • rolled megaphone',P,v,[(-.014,.024),(.014,.024),(.018,.022),(.062,.024),(.472,.054),(.514,.056),(.526,.0558),(.584,.035),(.592,.033),(.594,.031),(.59,.029),(.581,.029),(.521,.051),(.51,.052),(.06,.019),(-.014,.019)],chrome,88,True)
    for h,r in [(.005,.024),(.067,.025),(.52,.056),(.587,.034)]:tor('Exhaust seam',P+v*h,v,r,.00175,nut if h==.005 else ally)
    cyl('Baffle depth',P+v*.548,v,.043,.002,dark)
    cyl('Baffle tube',P+v*.559,v,.021,.022,dark)
    tor('Inner baffle lip',P+v*.569,v,.022,.0023,iron)
    cyl('Inset baffle',P+v*.568,v,.022,.003,dark)
    cyl('Muffler strap',P+v*.237,v,.039,.022,nut,52,.001)
    wire('Silencer hanger',[P+v*.237+Z*.031,(-.541,s*.152,.273),(-.522,s*.097,.34)],.0078,ally)
    bolt('Silencer hanger bolt',(-.522,s*.118 if s<0 else s*.136,.34),side,.008)

group('09    /    Hand-beaten endurance tank  •  livery')
def soft(t):return min(1,max(0,t))**2*(3-2*min(1,max(0,t)))
def interp(data,x):
    if x<=data[0][0]:return data[0][1]
    if x>=data[-1][0]:return data[-1][1]
    for i in range(len(data)-1):
        a,b=data[i:i+2]
        if x<=b[0]:
            q=data[max(0,i-1)];r=data[min(len(data)-1,i+2)]
            t=(x-a[0])/(b[0]-a[0]); k=b[0]-a[0]
            return a[1]+(b[1]-a[1])*t*t*(3-2*t)+(b[1]-q[1])/(b[0]-q[0])*k*t*(1-t)**2-(r[1]-a[1])/(r[0]-a[0])*k*t*t*(1-t)
def tank(x,b,s=-1,d=0):
    a=(x-.016)/.304
    f=max(.00004,1-abs(a)**4)**.405
    w=f*interp([(-.29,.098),(-.217,.126),(-.055,.152),(.087,.17),(.204,.171),(.287,.161),(.32,.14)],x)
    z=interp([(-.29,.787),(-.24,.797),(-.13,.808),(.045,.824),(.199,.833),(.32,.842)],x)
    h=interp([(-.29,.073),(-.228,.096),(-.085,.113),(.094,.127),(.192,.129),(.32,.105)],x)
    # Concave recess with a defined upper break for each knee.
    bay=.033*soft((x+.289)/.097)*soft((.046-x)/.146)*soft((b-.91-(x+.14)*.74)/.45)*soft((2.77-b)/.39)
    # Deep underside tunnel straddles the twin top rails.
    y=(w+d)*sp(sin(b),.72)-bay
    tunnel=soft((b-1.85)/1.05)*(.021+.106*soft((x-.151)/.146))
    x-=.017*soft((x-.225)/.095)-.021*soft((-.23-x)/.058)
    return V((x,s*y,z+.012+(h+d-.005)*sp(cos(b),.78)+tunnel))
def bothTank(x,b,d=0):return tank(x,b if b<=pi else tau-b,-1 if b<=pi else 1,d)
xs=[.016-.304*cos(pi*(i+.012)/140.024) for i in range(141)]
loft('Fuel cell  •  21 litre',[[bothTank(x,tau*j/112) for j in range(112)] for x in xs],green)
for s in (-1,1):
    side=s*Y
    def panel(t,v,d=.00063):
        # Elliptical ends, swept in plan to follow the shoulder.
        x=.016+.291*sp(sin(t),.68)
        mid=1.566+.074*sin(1.7*t)
        half=(.864-.063*t)*max(.00001,cos(t))**.48
        return tank(x,mid+v*half,s,d)
    Tvals=[-pi/2+.002+(pi-.004)*i/130 for i in range(131)]
    rows=[[panel(t,-1+2*j/42) for j in range(43)] for t in Tvals]
    loft('Brushed alloy • knee scallop',rows,satin,wrap=False,cap=False,flip=s==1)
    for v,r,m in [(1,.00175,gilt),(-1,.00175,gilt),(-.941,.00084,green)]:
        pipe('Hand-lined shoulder',[panel(t,v,.0012) for t in Tvals],r,m,10)
    pipe('Gold tank crown line',[tank(x,.185,s,.00058) for x in xs],.00108,gilt,10)
    pipe('Fine crown line',[tank(x,.242,s,.00048) for x in xs],.00052,cream,8)
    P=tank(.119,1.285,s,.001)
    a=(tank(.132,1.285,s)-tank(.106,1.285,s)).normalized()
    u=-s*a
    v=(tank(.119,1.165,s)-tank(.119,1.405,s)).normalized()
    n=u.cross(v).normalized()
    v=n.cross(u)
    P=P+n*.001
    # Winged shield. The three speed lines flare towards the tips.
    ovalPlate('Shield foot',P-n*.0031,u,v,.059,.029,.009,green,.001,.91)
    for k in [-1,1]:
        for i in range(3):
            start=.039
            end=.097-i*.010
            points=[]
            for j in range(16):
                t=j/15
                x=.119-s*k*(start+(end-start)*t)
                a=1.285-(.006-.008*i+.007*t)/.13
                points.append([tank(x,a+da,s,dr) for da,dr in [(.023,.0003),(.023,.0031),(-.023,.0031),(-.023,.0003)]])
            loft('Gilt wing',points,gilt,smooth=False,bevel=.00072,flip=k==1)
    ovalPlate('Maker cartouche',P+n*.003,u,v,.064,.033,.0055,gilt,.0015,.97)
    ovalPlate('Cloisonné',P+n*.006,u,v,.0595,.029,.0035,green,.001,.95)
    label('VEYRN • gold inlay','VEYRN',P+n*.0086+v*.001,u,v,.0208,cream,.146,.94,1,.17)
    label('Birmingham designation','650',P+n*.0080-v*.017,u,v,.0058,gilt,.135,1.06)
    plate('Scarlet lozenge',P+n*.0083+v*.019,u,v,[(-.011,0),(0,.005),(.011,0),(0,-.005)],.0013,red,.00025)
# Saddle leather girth with fitted edge binding and contrasting saddle stitches.
for s in [-1,1]:
    vals=[i*2.71/80 for i in range(81)]
    rows=[[tank(-.006+u*.018,b,s,.0041) for u in [-1,-.86,-.5,0,.5,.86,1]] for b in vals]
    ob=loft('Leather tank band',rows,saddle,wrap=False,cap=False,flip=s==-1)
    mod=ob.modifiers.new('Harness leather','SOLIDIFY');mod.thickness=.00365
    for x,e in [(-.024,1),(.012,-1)]:
        pipe('Bound strap edge',[tank(x,b,s,.0042) for b in vals],.00155,welt,10)
        for j in range(0,44):
            a=j*.0607
            rod('Hand stitch',tank(x+e*.0037,a,s,.00409),tank(x+e*.0037,a+.033,s,.00409),.00059,flax,6)
    B=tank(-.006,1.565,s,.0058)
    u=V((1,s*.117,0)).normalized()
    v=Z
    side=Y*s
    for k in (-1,1):
        rod('Buckle',B+u*k*.023-Z*.029,B+u*k*.023+Z*.029,.0029,brass)
        rod('Buckle',B+v*k*.028-u*.023,B+v*k*.028+u*.023,.0031,brass)
    rod('Harness pin',B+Z*.028+side*.002,B+side*.004-.005*Z,.0021,brass,16)
    for j in [-1,0,1]:
        cyl('Girth eyelet',B+Z*(j*.014-.006),side,.0036,.002,brass,20)
        cyl('Eyelet hole',B+Z*(j*.014-.006)+side*.001,side,.0019,.001,dark,16)
C=tank(.137,0,-1)
n=(Z-X*.026).normalized()
lathe('Filler • neck',C,n,[(-.015,.047),(-.003,.05),(.001,.049),(.003,.046),(.005,.041),(.012,.041)],ally,72)
tor('Cap seal',C+n*.011,n,.041,.002,rubber)
lathe('Filler • racing flip cap',C,n,[(.012,.044),(.015,.045),(.022,.045),(.024,.043),(.026,.037),(.027,.033)],chrome,72)
tor('Concentric machining',C+n*.027,n,.029,.0009,nut)
box('Cap hinge',C+X*.044+Z*.014,(.018,.033,.018),satin,.004)
rod('Hinge pin',C+X*.045+Z*.017-.019*Y,C+X*.045+Z*.017+.019*Y,.0055,nut)
box('Flip catch',C-X*.04+Z*.026,(.038,.029,.009),ally,.004)
rod('Safety catch',C-X*.054+Z*.024-Y*.018,C-X*.054+Z*.024+Y*.018,.0042,chrome)
for j in range(8):
    p=C+n*.003+.045*(X*cos(j*pi/4)+Y*sin(j*pi/4))
    bolt('Flange screw',p,n,.0033,nut,False)
group('10    /    Saddle shop    •    oil tank and tail unit')
def saddleRow(x,b,dist=0):
    a=(x+.448)/.188
    f=max(.00001,1-abs(a)**8)**.46
    z=.75+.034*soft((-.495-x)/.13)+.012*soft((x+.347)/.082)
    h=.043+.015*soft((-.47-x)/.155)
    w=.127+.016*soft((-.34-x)/.22)-.036*soft((x+.389)/.127)
    rib=.0057*max(0,cos(b))**.45*abs(cos((x+.28)*pi/.028))**8*soft((x+.616)/.043)*soft((-.268-x)/.03)
    return V((x,-(w*f+dist)*sp(sin(b),.65),z+(h*f+dist)*sp(cos(b),.63)-rib))
xs=[-.448-.188*cos((i+.025)*pi/250.05) for i in range(251)]
loft('Saddle • pleated hide',[[saddleRow(x,tau*j/56) for j in range(56)] for x in xs],saddle)
for j in range(12):
    x=-.28-.028*j
    pipe('Ribbed seam',[saddleRow(x,b*.024,.0005) for b in range(-52,53)],.00105,welt,8)
for s in (-1,1):
    pipe('Seat piping',[saddleRow(x,s*1.26,.0005) for x in xs],.0033,welt,10)
    for i in range(43):
        x=-.612+.0078*i
        rod('Top stitch',saddleRow(x,s*1.15,.00023),saddleRow(x+.0043,s*1.15,.00023),.00067,flax,7)
    pipe('Base piping',[saddleRow(x,s*2.25,.0003) for x in xs],.0026,black,10)
ovalPlate('Seat pan',(-.499,0,.721),X,Y,.267,.115,.015,black,.004,.61)
def hump(x,b,d=0):
    t=(x+.866)/.301
    w=.143*max(.00005,1-abs(1-t)**2.5)**.493*(1-.33*soft((t-.8)/.2))
    top=.771+.124*(1-(1-t)**2)**.62-.056*soft((t-.747)/.253)
    bottom=.713+.034*(1-t)**2
    z=(top+bottom)/2
    return V((x,-(w+d)*sp(sin(b),.83),z+((top-bottom)/2+d)*sp(cos(b),.815)))
xs=[-.866+.301*i/104 for i in range(105)]
loft('Seat hump • alloy tail fairing',[[hump(x,tau*j/72) for j in range(72)] for x in xs],green)
for s in [-1,1]:
    for b in [.209,.274,2.03,2.122]:
        pipe('Tail coachline',[hump(x,b*s,.0006) for x in xs],.00163 if b in [.209,2.03] else .00076,gilt,9)
# padded face meets the pleated seat
ovalPlate('Hump bolster',(-.589,0,.825),Y,Z,.133,.054,.055,saddle,.016,.78)
for s in [-1,1]:
    side=s*Y
    outline=outline2([(-.463,.635),(-.428,.676),(-.287,.677),(-.265,.634),(-.268,.506),(-.305,.474),(-.36,.498),(-.447,.607)])
    plate('Oil reservoir' if s==-1 else 'Battery box',side*.07,X,Z,outline,.113,green,.009)
    pipe('Oil tank edge bead',[(x,s*.124,z) for x,z in outline],.0035,black,10,0,True)
    C=V((-.364,s*.13,.593))
    u=-s*X
    ovalPlate('Competition roundel • rim',C,u,Z,.090,.069,.006,gilt,.0015,.97)
    ovalPlate('Roundel • ceramic',C+side*.003,u,Z,.086,.065,.005,cream,.0014,.97)
    label('Isle entry • 67','67',C+side*.0065,u,Z,.078,green,.186,.892,.91,.165)
    for x,z in [(-.436,.655),(-.284,.645),(-.297,.5)]:
        bolt('Dzus', (x,s*.128,z),side,.0041,chrome)
cyl('Oil filler',(-.404,-.106,.675),Z,.022,.015,ally,36,.0025)
# Tail lamp, reflector, plate and rubber mounting.
plate('Number plate stay',(-.858,0,.698),Y,Z,[(-.027,-.067),(-.031,.036),(.031,.036),(.027,-.067)],.034,black,.004)
rod('Rear lamp mounting',(-.75,0,.711),(-.886,0,.731),.026,black)
C=V((-.879,0,.752))
cyl('Stop lamp body',C,-X,.043,.047,chrome,64,.005)
lathe('Ruby stop light',C,-X,[(.022,.038),(.03,.038),(.04,.035),(.046,.029),(.048,.02)],tailred,64)
for i in range(4):tor('Fresnel ring',C-X*(.048-.0006*i),X,.009+i*.006,.0016,tailred)
for s in (-1,1):bolt('Lamp screw',C-X*.042+Y*s*.029,-X,.0032)
C=V((-.95,0,.627));v=V((.295,0,1)).normalized();u=-Y;n=u.cross(v)
mount=V((-.858,0,.668))
post=rod('Plate bracket',mount,C,.017,black)
# Mitre the end of the stay in the plate's plane. The painted face must stay clear.
axis=(C-mount).normalized()
for vertex in list(post.data.vertices)[24:]:
    vertex.co-=axis*((vertex.co-C).dot(n)+.0018)/axis.dot(n)
post.data.update()
assert max((p.co-C).dot(n) for p in post.data.vertices)<-.001
box('Plate • steel',C,(.207,.115,.010),chrome,.004,u,v)
box('Plate enamel',C+n*.005,(.198,.108,.005),black,.002,u,v)
for j,txt in enumerate(['VYR','67 F']):
    label('Registration '+txt,txt,C+n*.008+v*(.024-.049*j),u,v,.036,porcelain,.139,1.175)
for s in (-1,1):bolt('Plate screw',C+n*.008+Y*.085*s+v*.037,n,.0045)

group('11    /    Seven inch lamp    •    optical glass')
L=V((.618,0,.850))
beam=V((1,0,.039)).normalized()
H=beam.cross(Y).normalized()
lathe('Headlight bowl • pressed steel',L,beam,[(-.134,.018),(-.132,.034),(-.124,.056),(-.111,.071),(-.092,.084),(-.072,.092),(-.051,.097),(-.027,.099),(-.019,.100),(-.011,.101),(-.008,.098),(-.014,.095),(-.061,.091),(-.082,.079),(-.112,.061),(-.128,.03),(-.13,.018)],green,96,True)
tor('Bowl seam',L-beam*.016,beam,.1,.0025,black,96)
lathe('Headlamp rim • chrome',L,beam,[(-.015,.099),(-.012,.104),(-.008,.105),(.005,.105),(.012,.103),(.016,.098),(.018,.092),(.017,.089),(.012,.088),(.010,.095),(-.015,.097)],chrome,112,True)
tor('Lens gasket',L+beam*.017,beam,.09,.00175,rubber,96)
# Parabola, focused filament, wire supports and a physically fluted biconvex cover.
dish=[(-.089+.103*(i/42)**2,.008+.082*i/42) for i in range(42,-1,-1)]
lathe('Parabolic silver reflector',L,beam,dish+[(x-.0018,r) for x,r in dish[::-1]],chrome,112,True)
rod('Lamp holder',L-beam*.102,L-beam*.06,.016,nut,36,.002)
rod('Bulb base',L-beam*.073,L-beam*.046,.012,brass,32,.001)
sphere('Bulb • envelope',L-beam*.040,.019,optical,36,20,(1.34,1,1))
for s in (-1,1):
    rod('Filament support',L-beam*.052+Y*s*.004,L-beam*.032+Y*s*.007,.00085,nut,8)
pipe('Tungsten helix',[L-beam*.032+Y*(-.007+i*.0002)+.0018*(H*cos(i*.86)+beam*sin(i*.86)) for i in range(71)],.00048,brass,7)
rows=[]
for k in range(2):
    for j in range(1,75):
        r=.091*(j if k==0 else 75-j)/74
        row=[]
        for i in range(384):
            a=tau*i/384
            y=r*cos(a);z=r*sin(a)
            sag=.016+.018*(1-(r/.091)**2)
            pitch=.0067 if abs(z)<.024 else .009
            flute=.00065*(.5+.5*cos(tau*y/pitch))+.00021*cos(tau*z/.023)
            if k==0:sag+=flute
            else:sag-=.003
            row.append(L+beam*sag+Y*y+H*z)
        rows.append(row)
loft('Prismatic glass • fluted',rows,optical,flip=True)
for s in (-1,1):
    side=s*Y
    a=fork(.855,s)+side*.004
    b=L-X*.056+side*.102
    cyl('Lamp ear clamp',a,U,.024,.040,black,36,.002)
    plate('Headlamp ear',a,X,Z,[(-.009,-.023),(.118,-.019),(.131,-.006),(.122,.014),(.044,.027),(-.007,.028)],.0085,satin,.003)
    rod('Bowl fixing',b-side*.014,b+side*.014,.012,nut)
    bolt('Lamp pivot',b+side*.014,side,.0094)
    bolt('Lamp ear pinch',a+side*.022,side,.006)
bolt('Bezel screw',L-H*.102+beam*.002,-H,.0045)
group('12    /    Chronometric clocks  •  brushed binnacles')
clockN=V((-.657,0,.754)).normalized()
rgt=-Y
top=clockN.cross(rgt)
for s in (1,-1):
    tach=s<0
    side=s*Y
    name='Rev counter' if tach else 'Speedometer'
    D=V((.447,s*.059,1.048))
    n=clockN; u=rgt;v=top
    lathe(name+' • can',D,n,[(-.072,.028),(-.07,.038),(-.064,.047),(-.061,.049),(-.013,.049),(-.01,.051),(-.007,.051),(-.006,.048)],black,88)
    tor('Instrument shell trim',D-n*.051,n,.049,.00185,chrome,84)
    lathe(name+' • bezel',D,n,[(-.012,.049),(-.01,.052),(-.007,.053),(.004,.053),(.008,.050),(.009,.0465),(.007,.045),(.004,.045),(.003,.047),(-.012,.047)],chrome,96,True)
    tor('Binnacle seal',D+n*.003,n,.045,.00125,rubber,88)
    cyl(name+' • dial',D-n*.003,n,.048,.0058,dial,88)
    cyl(name+' • glass',D+n*.0051,n,.0458,.00125,watch,88,.00036)
    # Mark the annulus in about 270 degrees. Zero lies at lower left.
    def rad(a):return u*sin(a)+v*cos(a)
    def dialpt(t,r):return D+rad(radians(-133+t*266))*r
    last=8 if tach else 7
    for j in range(last*10+1):
        t=j/(last*10)
        m=red if tach and t>.818 else mint
        r=.036 if j%10==0 else .0375 if j%5==0 else .039
        a=dialpt(t,r);b=dialpt(t,.042)
        rod('Graduation',a,b,.00063 if j%10==0 else .00030,m,8)
        if j%10==0:
            label('Numeral',str(j//10*(1 if tach else 20)),dialpt(t,.0303)+n*.00007,u,v,.0063 if tach else .0055,m,.144,.944,.94)
    if tach:
        pipe('Red line',[dialpt(.822+.178*j/37,.043) for j in range(38)],.00105,red,8)
    label(name+' signature','VEYRN',D+v*.016,u,v,.0045,cream,.158,.945,1,.16)
    label('Units','RPM X 1000' if tach else 'M P H',D+v*.009,u,v,.00285,mint,.149,1)
    if not tach:
        box('Odometer rim',D-v*.013,(.032,.0092,.0013),nut,.0004,u,v)
        box('Odometer aperture',D-v*.013+n*.00073,(.030,.0073,.00075),dark,0,u,v)
        for j,no in enumerate('012674'):
            P=D-v*.013+u*(j-2.5)*.0049+n*.00114
            if j==5:box('Tenths roller',P,(.0047,.0069,.00022),cream,0,u,v)
            label('Counter wheel',no,P+n*.00019,u,v,.00442,black if j==5 else porcelain,.138)
    else:
        label('Scale maker','RACING',D-v*.014,u,v,.0034,cream,.124,1.16)
    for j in [-1,1]:
        cyl('Dial screw',D+u*.015*j-v*.002,n,.00135,.00065,chrome,16,.00015)
        rod('Screw slot',D+u*.015*j-v*.003+n*.00037,D+u*.015*j-v*.001+n*.00037,.00024,iron,6)
    p=rad(radians(-131 if tach else -133))
    plate('Ivory needle',D+n*.002,p,n.cross(p),[(-.01,-.0014),(.034,-.00062),(.038,0),(.034,.00062),(-.01,.0014)],.00077,red if tach else cream,.00019)
    cyl('Needle shaft',D+n*.00017,n,.0016,.004,nut,16)
    cyl('Needle boss',D+n*.002,n,.004,.0028,chrome,32,.0005)
    cyl('Needle hub',D+n*.0035,n,.002,.0005,dial,28)
    base=D-n*.057
    rod('Clock cradle',base,fork(.963,.52*s),.0125,satin,28,.002)
    rod('Take-off',base,D-n*.091,.009,brass,16,.001)
    if tach:
        wire('Tacho drive',[D-n*.085,(.479,-.055,.935),(.391,-.076,.806),(.30,-.119,.696),(.209,-.145,.67),(.158,-.133,.663)],.0049,black)
    else:
        wire('Speedometer drive',[D-n*.089,(.498,.101,.956),(.531,.19,.913),(.533,.201,.788),(.495,.166,.64),(.571,.148,.49),(.649,.147,.38),(.698,.119,.336)],.0046,black)
rod('Indicator pedestal',(.391,0,.963),(.39,0,1.003),.010,black)
box('Warning light bridge',(.39,0,1.003),(.078,.028,.022),black,.005,u,v)
for j,m in enumerate([green,red,brass]):
    P=V((.39,0,1.003))+n*.011+u*(j-1)*.022
    cyl('Tell tale bezel',P,n,.007,.004,chrome,32,.001)
    cyl('Tell tale',P+n*.002,n,.0057,.003,m,32,.0009)
group('13    /    Controls  •  clip-ons and Bowden cables')
for s in [-1,1]:
    side=s*Y
    base=fork(.899,s)
    d=V((-.415,s,-.29)).normalized()
    out=V((1,.434*s,0)).normalized()
    cyl('Clip-on collar',base,U,.029,.032,nut,40,.002)
    bolt('Clip-on pinch',base+side*.025,side,.0075)
    rod('Clip-on tube',base,base+.259*d,.0111,chrome,36,.001)
    c=base+d*.105
    cyl('Twist throttle' if s==-1 else 'Horn / dip housing',c,d,.025,.032,black,40,.003)
    cyl('Control collar',c+d*.016,d,.021,.005,chrome,36,.001)
    cyl('Grip',base+d*.188,d,.0168,.128,rubber,44,.003)
    for j in range(29):
        cyl('Barrel rib',base+d*(.133+.004*j),d,.0174+.00135*sin(j*pi/28),.00275,tyre,32,.00067)
    for h,r in [(.127,.024),(.248,.02)]:cyl('Grip flange',base+d*h,d,r,.007,black,40,.0018)
    cyl('Bar end • steel',base+d*.256,d,.0165,.011,chrome,36,.002)
    bolt('End bung',base+d*.262,d,.005,nut,False)
    box('Switch body',c+Z*.018,(.029,.022,.019),black,.003,out,d)
    box('Rocker',c+.03*Z,(.017,.014,.009),red if s==-1 else cream,.002,out,d)
    cyl('Horn button',c-.024*out,out,.007,.006,brass,24,.001)
    pc=base+d*.071
    cyl('Lever perch',pc,d,.018,.023,ally,36,.002)
    axis=pc+out*.044-Z*.004
    rod('Perch arm',pc,axis,.011,satin,24,.002)
    cyl('Lever pivot',axis,Z,.013,.025,nut,32,.002)
    bolt('Lever screw',axis+.013*Z,Z,.0075)
    pts=[axis,axis+.026*d+.019*out,axis+.072*d+.026*out,axis+.141*d+.019*out,axis+.202*d-.001*out]
    pipe('Clutch lever' if s==1 else 'Brake lever',pts,.006,chrome,18,9)
    sphere('Lever ball',pts[-1],.010,ally)
    B=axis-.046*d+.019*out
    rod('Bowden adjuster',axis,B,.0065,brass,6)
    cyl('Adjuster lock',B+d*.009,d,.01,.005,nut,16,.0008)
    if s==-1:
        wire('Brake cable',[B,(.477,-.145,.918),(.521,-.173,.869),(.545,-.172,.75),(.525,-.138,.61),(.535,-.085,.504),(.632,-.08,.419),(.638,-.08,.392)],.00385,rubber)
        wire('Twist cables',[c-.018*Z,(.411,-.207,.829),(.374,-.182,.766),(.297,-.114,.682),(.263,-.055,.694),(.268,-.021,.717),(.309,.016,.748)],.0032,rubber)
    else:
        wire('Clutch cable',[B,(.49,.148,.927),(.515,.16,.803),(.436,.147,.698),(.205,.172,.671),(.102,.197,.629),(-.004,.171,.56),(-.12,.173,.484),(-.145,.177,.393)],.0042,rubber)
        C=V((-.144,.177,.391))
        cyl('Clutch cable ferrule',C,Z,.006,.026,brass,6)
        rod('Clutch actuator',C-Z*.015,(-.118,.177,.351),.0059,chrome)
        bolt('Clutch actuator pivot',(-.118,.179,.351),side,.008)
        rod('Clutch actuator shaft',(-.118,.179,.351),(-.118,.116,.351),.011,iron)

# Compliant fuel tank isolators and bosses.
group('14    /    Tank mountings')
for s in (-1,1):
    for x,y,z in [(.133,.102,.714),(-.114,.08,.714)]:
        cyl('Fuel mounting eye',(x,s*y,z+.011),Z,.022,.022,rubber,28,.003)
        cyl('Frame bobbin',(x,s*y,z+.024),Z,.016,.026,black,28,.002)
        bolt('Tank stud',(x,s*(y+.020),z+.011),Y*s,.006,nut)
# Studio equipment is kept out of the portable glTF.
if args and args[0]=='preview':
    studio.studio(S)
    studio.preview(S,'r'+args[1],args[2:] or ['broad','hero','other','tail','head','closeup-1','closeup-2','closeup-3'],640,10)
else:
    bpy.context.view_layer.update()
    dg=bpy.context.evaluated_depsgraph_get()
    stats={}
    for coll in bike.children:
        n=0
        for ob in coll.objects:
            me=ob.evaluated_get(dg).data
            n+=sum(len(p.vertices)-2 for p in me.polygons)
        stats[coll.name]=[len(coll.objects),n]
    print('BIKE TOTALS',sum(p[0] for p in stats.values()),sum(p[1] for p in stats.values()),flush=True)
    (ROOT/'parts.json').write_text(json.dumps(stats,indent=2,ensure_ascii=False),'utf8')
    # Give glTF a clean PBR fallback. Rich procedural shading stays in the native file.
    restore=[]
    for mat in bpy.data.materials:
        if not mat.use_nodes:continue
        nt=mat.node_tree
        shader=nt.nodes.get('Principled BSDF')
        if not shader:continue
        for key in ['Roughness','Normal','Base Color']:
            for link in list(shader.inputs[key].links):
                if link.from_node.type!='VERTEX_COLOR':
                    restore.append((nt,link.from_socket,link.to_socket))
                    nt.links.remove(link)
        output=nt.nodes.get('Material Output')
        if output:
            for link in list(output.inputs['Surface'].links):
                if link.from_node!=shader:
                    restore.append((nt,link.from_socket,link.to_socket))
                    nt.links.new(shader.outputs[0],output.inputs['Surface'])
    bpy.ops.export_scene.gltf(filepath=str(ROOT/'bike.glb'),export_format='GLB',export_apply=True,export_animations=False,export_cameras=False,export_lights=False,export_yup=True,export_extras=True)
    for nt,source,dest in restore:nt.links.new(source,dest)
    studio.studio(S)
    S.render.resolution_x=2160
    S.render.resolution_y=2700
    S.cycles.samples=128
    S.render.filepath='//hero.png'
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type=='VIEW_3D':
                spc=area.spaces.active
                spc.overlay.show_overlays=False
                spc.shading.color_type='MATERIAL'
                spc.region_3d.view_distance=2.72
                spc.region_3d.view_location=(0,0,.511)
                spc.region_3d.view_rotation=(V((0,0,.511))-V((2.27,-3.5,1.26))).to_track_quat('-Z','Y')
    bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/'bike.blend'),compress=True)
    print('FINISHED BUILD %.2f s'%(time.perf_counter()-START),flush=True)

