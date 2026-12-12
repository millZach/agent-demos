"""The breakaway fruit, a timber pedestal and thinning sheets of juice."""
orign=np.array([0.,0.,1.516],dtype='f')
def rest(m):return node(m,'Attribute',attribute_name='rest').outputs['Vector']
m=mat('Jade skin and irregular pale stripes',rough=.395)
v=rest(m)
x,y,z=parts(m,vec(m,'MULTIPLY',v,(2.146,2.801,2.933)))
angle=mathnode(m,'ARCTAN2',y,z)
wiggle=noisy(m,v,11.,6,.63,.79)
squiggle=noisy(m,v,40.,4,.6,.38)
tex=mathnode(m,'ADD',mathnode(m,'MULTIPLY',angle,10),mathnode(m,'ADD',mathnode(m,'MULTIPLY',wiggle,6.6),mathnode(m,'MULTIPLY',squiggle,4.9)))
field=mathnode(m,'ADD',.5,mathnode(m,'MULTIPLY',mathnode(m,'SINE',tex),.48))
mottled=noisy(m,v,20.,6,.69,1.3)
jade=color(m,field,[(.05,(.017,.072,.005)),(.37,(.034,.154,.011)),(.52,(.113,.258,.027)),(.81,(.306,.492,.061)),(.98,(.399,.543,.096))])
stipple=color(m,mottled,[(.31,(.04,.134,.052)),(.51,(.762,.707,.563)),(.665,(1.43,1.28,.99))])
setbs(m,'Base Color',blend(m,.78,jade,stipple,'MULTIPLY'))
setbs(m,'Coat Weight',.19);setbs(m,'Coat Roughness',.28)
bump(m,blend(m,.4,noisy(m,v,145.,4),mottled),.0018,.41)
shellFac=node(m,'Value').outputs[0];shellFac.default_value=0
restNormal=vec(m,'MULTIPLY',v,(4.61,7.84,8.61))
n=node(m,'VectorMath',operation='NORMALIZE');put(m,n,0,restNormal)
put(m,m.node_tree.nodes.get('Bump'),'Normal',blend(m,shellFac,n.outputs[0],node(m,'NewGeometry').outputs['Normal']))
skin=m
def organic(name,c,d,rough,amp,coating=0):
    m=mat(name,rough=rough)
    v=rest(m)
    t=noisy(m,v,42.,5,.68,.8)
    cell=noisy(m,v,281.,3,.6,.43)
    setbs(m,'Base Color',color(m,blend(m,.29,t,cell),[(.316,c),(.638,d)]))
    bump(m,blend(m,.75,t,cell),amp,.64)
    setbs(m,'Coat Weight',coating)
    setbs(m,'Coat Roughness',.12)
    if coating>.30:
        setbs(m,'Emission Color',d);setbs(m,'Emission Strength',.066)
    return m
pith=organic('Pale chlorophyll',(.387,.55,.16),(.974,.995,.598),.469,.0023)
pith2=organic('Heart of the rind',(.704,.394,.244),(1.,.862,.669),.37,.0022,.2)
pulp=organic('Wet fibrous flesh',(.347,.0049,.009),(.96,.052,.062),.261,.0064,.49)
pulp2=organic('Torn cells',(.462,.007,.017),(1.,.142,.099),.272,.0041,.39)
pip=mat('Glossy brown seed',(.019,.0055,.0028),.244)
setbs(pip,'Coat Weight',.55)
juice=mat('Concentrated juice',(.779,.036,.021),.129)
setbs(juice,'Transmission Weight',.43)
setbs(juice,'IOR',1.335)
setbs(juice,'Coat Weight',.68)
setbs(juice,'Coat Roughness',.085)
setbs(juice,'Emission Color',(.85,.054,.016));setbs(juice,'Emission Strength',.081)
mistmat=mat('Fine illuminated spray',(.98,.216,.116),.242)
setbs(mistmat,'Emission Color',(1.0,.401,.256));setbs(mistmat,'Emission Strength',.72)
setbs(mistmat,'Metallic',.27)
fruitmats=[skin,pith,pith2,pulp,pulp2,pip,juice,mistmat]
with open('fruit.bin','rb') as fp:data=pickle.load(fp)
ids=data['ids']
# Small droplets catch the sun more often than an infinitesimal point would.
bodies=data['kind'][ids]
data['base'][bodies==2]*=1.39
data['base'][bodies==5]*=1.53
original=data['base']+data['center'][ids]
co0=original+orign
fruit=mesh('Fractured watermelon',co0,data['faces'],fruitmats,mids=data['mats'])
attr(fruit,'rest',original)
maidx=np.array(data['mats'])
fruit.data.polygons.foreach_set('use_smooth',(maidx==0)|(maidx>=5))
axis=data['axis'][ids]
rotcross=np.cross(axis,data['base'])
rotline=axis*np.sum(axis*data['base'],axis=1,keepdims=True)
rotbase=data['base']-rotline
# A solid continuous surface supplies unbroken normals before rupture.
rows=[]
for j in range(98):
    t=pi*(j/97-.5)*.99999
    rows.append([(.4661*sin(t),.3571*cos(t)*cos(tau*i/156),.3411*cos(t)*sin(tau*i/156)) for i in range(156)])
intact=rings_mesh('Taut skin',rows,skin,orign)
intact0=np.asarray(rows,'f').reshape(-1,3)
attr(intact,'rest',intact0)
def dent_weights(q):
    return np.exp(-((q[:,1]/.097)**2+((q[:,2]-.033)/.098)**2))*np.clip(-q[:,0]*6,0,1)
wi=dent_weights(intact0)
wf=dent_weights(original)
wo=np.exp(-((original[:,1]/.14)**2+((original[:,2]-.033)/.126)**2))*np.clip(original[:,0]*6,0,1)
# Long timbers have split ends and darkened, torn vertical fibers.
m=mat('Seasoned cottonwood',rough=.69)
p=coords(m)
warped=vec(m,'MULTIPLY',p,(9,9,.45))
w=noisy(m,warped,3.4,6,.664,2.16)
fine=noisy(m,warped,21,5,.68,1.65)
w=blend(m,.369,w,fine)
wood=color(m,w,[(.248,(.033,.016,.006)),(.394,(.11,.049,.019)),(.517,(.248,.152,.080)),(.642,(.533,.393,.233)),(.798,(.762,.617,.473))])
bump(m,blend(m,.39,fine,w),.011,.68)
zh=parts(m,p)[2]
wetdrive=node(m,'Value').outputs[0];wetdrive.default_value=0
wetness=mathnode(m,'ADD',mathnode(m,'MULTIPLY',w,.84),mathnode(m,'MULTIPLY',zh,.45))
wetness=color(m,wetness,[(.73,(0,0,0)),(.914,(1,1,1))])
wetness=mathnode(m,'MULTIPLY',wetness,wetdrive)
setbs(m,'Base Color',blend(m,wetness,wood,(.21,.014,.006)))
setbs(m,'Roughness',blend(m,wetness,(.76,.76,.76),(.14,.14,.14)))
woodmat=m
post=obj('Shuddering timber',None)
rows=[]
path=[]
for j in range(4):
    for k in range(33):
        t=k/32
        a=(.146,-.139);b=(.146,.139);c=(-.146,.139);d=(-.146,-.139)
        l,r=[(a,b),(b,c),(c,d),(d,a)][j]
        if k==32:continue
        x=mix(l[0],r[0],t);y=mix(l[1],r[1],t)
        g=rnd(-.0028,.0016)-(.006 if k==0 else 0)
        path.append((x,y,g,rnd(-.009,.002)))
for j in range(18):
    z=mix(-.033,1.174,j/17)
    row=[]
    for x,y,g,h in path:
        w=1.+g*4.7+rnd(-.004,.004)
        row.append((x*w,y*w,z+(h if j==17 else 0)))
    rows.append(row)
timber=rings_mesh('Cleft timber',rows,woodmat,parent=post,smoothly=False)
dark=mat('Open fissure',(.035,.014,.006),.86)
splits=[];fibers=[]
for i in range(86):
    face=rng.randrange(4);a=face*pi/2
    x=.145 if face%2==0 else .138;y=rnd(-.123,.123);z=rnd(.16,1.18)
    ht=rnd(.043,.42)
    pts=[]
    for j in range(7):
        w=(j/6)
        xx=x+rnd(-.00055,.0012);yy=y+.003*sin(w*8+z*20)+.003*w
        pts.append((xx*cos(a)-yy*sin(a),xx*sin(a)+yy*cos(a),z-w*ht,.09+.8*sin(pi*w)))
    splits.append(pts)
for i in range(73):
    a=rng.randrange(4)*pi/2
    x=.145 if abs(cos(a))>.1 else .138;y=rnd(-.131,.131);z=rnd(.43,1.15)
    length=rnd(.016,.108);l=rnd(.004,.021)
    fibers.append([((x+l*t*t)*cos(a)-y*sin(a),(x+l*t*t)*sin(a)+y*cos(a),z+t*length,1.25-t) for t in [0,.47,1]])
lines('Split end grain',splits,dark,post,.0018)
lines('Loose wooden fibers',fibers,woodmat,post,.00091)
# Stretched flaps of liquid thin into narrow fingers between the correlated droplets.
sheetverts=[];sheetfaces=[];sheetrng=np.random.default_rng(381)
for k,(start,flow,side,r0,life) in enumerate(data['sprays']):
    rows=31;cols=19
    for i in range(rows):
        for j in range(cols):
            u=i/(rows-1);s=j/(cols-1)*2-1
            idx=len(sheetverts)
            sheetverts.append([*start,*flow,*side,r0,life,u,s,sheetrng.uniform(.87,1.13),k])
            if i and j and (u<.32 or sheetrng.random()>.074+.15*u):
                sheetfaces.append([idx-cols-1,idx-cols,idx,idx-1])
sheetvals=np.asarray(sheetverts,'f')
sheets=mesh('Lacerated membranes of juice',sheetvals[:,:3]+orign,sheetfaces,juice,smoothly=True)
soft=sheets.modifiers.new('Surface tension','SUBSURF')
soft.levels=1;soft.render_levels=2
soft.boundary_smooth='ALL'
# Beads of juice along the tips of each ribbon.
bite=np.arange(len(sheetvals))
take=bite[((sheetvals[:,11]>.69)&(bite%13==0))|((abs(sheetvals[:,12])>.99)&(bite%7==0))]
beadgeo=[];beadfaces=[]
for k in range(len(take)):
    s=len(beadgeo)
    radius=sheetrng.uniform(.0024,.0073)
    for j in range(4):
        a=pi*(j/3-.5)*.992
        for i in range(6):
            b=tau*i/6
            beadgeo.append((radius*cos(a)*cos(b),radius*cos(a)*sin(b),radius*sin(a)*1.21))
            if j:
                l=s+6*(j-1)+i;r=s+6*(j-1)+(i+1)%6
                beadfaces.append((l,r,r+6,l+6))
beadgeo=np.asarray(beadgeo,dtype='f')
beadids=np.repeat(take,24)
beads=mesh('Refracting edge droplets',beadgeo,beadfaces,juice,smoothly=True)
def juice_anim(time):
    a=sheetvals;age=np.clip(time-a[:,9],0,2);life=a[:,10]
    u=a[:,11];s=a[:,12];j=a[:,13];k=a[:,14]
    fade=np.clip((life-age)/.12,0,1)
    u1=.714+(.76*(u-.46)+.088*np.sin(7.12*s+k)*u+.042*np.sin(4*u+7*s+k))*(.84+.16*j)*fade
    d=np.clip(age,0,.65)
    pts=orign+a[:,:3]+a[:,3:6]*(u1*d)[:,None]
    pts+=a[:,6:9]*((s*.76+.282*np.sin(6*u+2*s+k))*fade*d*(.5+u))[:,None]
    pts[:,2]+=d*(np.sin(6*u+s*4+k)*.25*fade-4.905*d)
    pts[:,2]-=np.where((age>life)|(age<.005),5.,0.)
    sheets.data.vertices.foreach_set('co',np.asarray(pts,dtype='f').ravel())
    sheets.data.update()
    beads.data.vertices.foreach_set("co",np.asarray(pts[beadids]+beadgeo*fade[beadids,None],dtype="f").ravel());beads.data.update()
def fruitanim(f):
    idx=max(0,min(257,int(f)-343))
    tim=float(data['times'][idx]);dt=max(f-355,0)
    amount=ss(345,358,f)*(1-ss(358,376,f))*.073
    shellFac.default_value=ss(353,375,f)
    intact.hide_render=f>=353
    fruit.hide_render=f<353
    sheets.hide_render=beads.hide_render=f<356 or tim>.535
    if not intact.hide_render and f>=343:
        q=intact0.copy();q[:,0]+=wi*amount
        intact.data.vertices.foreach_set('co',q.ravel());intact.data.update()
    if not fruit.hide_render:
        pos=data['pos'][idx]
        rot=data['rot'][idx][ids,None]
        q=pos[ids]+rotbase*np.cos(rot)+rotcross*np.sin(rot)+rotline
        q[:,0]+=wf*amount+wo*ss(389,405,f)*(1-ss(405,418,f))*.064
        q[data['fixed'][ids],0]+=.014*exp(-tim*2.6)*sin(tim*52)
        fruit.data.vertices.foreach_set('co',np.asarray(q,'f').ravel());fruit.data.update()
    if not sheets.hide_render:juice_anim(tim)
    wetdrive.default_value=ss(399,456,f)*.96
    post.rotation_euler[1]=.0119*exp(-tim*2.6)*sin(tim*52)
    return tim

