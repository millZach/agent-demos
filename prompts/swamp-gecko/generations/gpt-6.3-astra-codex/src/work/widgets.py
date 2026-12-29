# Single-line widgets. Object datablocks are referenced by bones only, outside the scene.
from mathutils import Color
def lines(name,strips):
    vertices=[];edges=[]
    for pts,closed in strips:
        start=len(vertices)
        vertices.extend([tuple(U*V(p)) for p in pts])
        edges.extend([(start+i,start+i+1) for i in range(len(pts)-1)])
        if closed:edges.append((len(vertices)-1,start))
    me=bpy.data.meshes.new('Picker '+name)
    me.from_pydata(vertices,edges,[])
    return bpy.data.objects.new('Picker '+name,me)
def circle(a,b,shift=V(),n=32):
    return ([shift+a*cos(2*pi*k/n)+b*sin(2*pi*k/n) for k in range(n)],True)
def picker(b,o):
    b.custom_shape=o
    b.use_custom_shape_bone_size=False
    b.custom_shape_wire_width=1.72
def frame_axes(name):
    inv=axes_q[name].inverted()
    return inv@X,inv@Y,inv@Z
for n in data.bones:
    pb=pose[n.name]
    pb.lock_scale=(True,True,True)
    if n.name not in ('Pelvis','Root') and ' IK' not in n.name and ' Pole' not in n.name:pb.lock_location=(True,True,True)
    if ' Pole' in n.name:
        pb.lock_rotation=(True,True,True)
        pb.lock_rotation_w=True
    if n.name in ['Head','Jaw','Pelvis','Spine','Chest','Root']:n.color.palette='THEME09'
for (s,hind),(ik,pole) in iknames.items():
    dx,dy,dz=frame_axes(ik)
    reach=norm(rest[ik][2]-rest[ik][1])
    perp=norm(V((reach.y,-reach.x,0)))
    right=axes_q[ik].inverted()@perp
    fwd=dz.cross(right)
    center=fwd*.486-dz*.134
    picker(pose[ik],lines(ik,[circle(right*.706,fwd*.578,center),([center+fwd*.45+right*.116,center+fwd*.692,center+fwd*.45-right*.116],False)]))
    c=.135
    picker(pose[pole],lines(pole,[([v*c for v in (X,Y,-X,-Y)],True),([v*c for v in (X,Z,-X,-Z)],True),([v*c for v in (Y,Z,-Y,-Z)],True)]))
    data.bones[ik].color.palette='THEME04' if s>0 else 'THEME02'
    data.bones[pole].color.palette=data.bones[ik].color.palette
dx,dy,dz=frame_axes('Root')
picker(pose['Root'],lines('Move',[circle(dx*2.79,dy*3.63,dy*.334,56),([dy*(-3.266)+dx*.27,dy*(-3.62),dy*(-3.266)-dx*.27],False)]))
for n,r,y in [('Pelvis',1.201,.02),('Spine',1.206,.007),('Chest',1.04,.03),('Head',1.543,-.353)]:
    dx,dy,dz=frame_axes(n)
    picker(pose[n],lines(n,[circle(dx*r,dz*(r*.825),dy*y)]))
for j in range(8):
    n='Tail.%02d'%(j+1)
    radius=back[tailp[j]][3]+.087
    picker(pose[n],lines(n,[circle(X*radius,Z*radius,n=20)]))
for n in ['Eye.L','Eye.R']:
    picker(pose[n],lines(n,[circle(X*.254,Z*.254,Y*.609,n=20)]))
# Match the orientation to the eyelids, use the local X hinge for the jaw.
for n,r in [('Lily',.511),('Bloom',.288),('Jaw',.419)]:
    axis=Y*data.bones[n].length/U
    picker(pose[n],lines(n,[circle(X*r,Z*r,axis)]))
for n in [n for n in rest if 'toes' in n]:
    picker(pose[n],lines(n,[circle(X*.26,Z*.103,Y*.38,n=16)]))
for cin in ['Hind legs','Forelegs']:
    cl=data.collections[cin]
    for bn in list(cl.bones):
        if 'toes' in bn.name:
            data.collections['Paw controls'].assign(bn)
            cl.unassign(bn)
    cl.is_visible=False
for n in data.bones:
    if n.name.startswith('Tail.'):rgb=(.11,.70,.99)
    elif ' Pole' in n.name or ' IK' in n.name or 'toes.' in n.name:rgb=(.35,.83,1.) if n.name.endswith('.L') else (1.,.314,.205)
    elif n.name in ('Lily','Bloom'):rgb=(1.,.41,.72)
    elif n.name.startswith('Eye') or n.name=='Jaw':rgb=(1.,.867,.362)
    else:rgb=(.99,.697,.17)
    n.color.palette='CUSTOM'
    n.color.custom.normal=rgb
    n.color.custom.select=(.74,1.,.552)
    n.color.custom.active=(1.,1.,1.)
