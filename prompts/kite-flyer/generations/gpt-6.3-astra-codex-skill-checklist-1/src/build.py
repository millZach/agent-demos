import sys,os,bpy,math,cairo,re
import numpy as np
from math import pi,sin,cos,atan2,sqrt,radians,exp,acos
from mathutils import Vector as V,Matrix,Quaternion as Q
from collections import defaultdict
root='/path/to/kite'
os.chdir(root)
args=sys.argv[sys.argv.index('--')+1:]
def read(name):exec(compile(open(name+'.py').read(),name+'.py','exec'),globals())
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene
sc.render.fps=24
sc.view_settings.view_transform='Standard'
sc.render.engine='CYCLES'
sc.cycles.samples=3
sc.cycles.use_denoising=False
sc.render.film_transparent=False
sc.world=bpy.data.worlds.new('Parchment • studio')
sc.world.use_nodes=True
sc.world.node_tree.nodes.get('Background').inputs[0].default_value=(.71,.71,.71,1)
sc.render.image_settings.color_mode='RGB'
sc.render.image_settings.file_format='PNG'
sc.render.resolution_percentage=100
sc.render.image_settings.compression=15
sc.render.use_file_extension=True
bpy.context.preferences.filepaths.save_version=0
U=.00245
def C(p):return V((p[0]*U,p[1]*U,(752-p[2])*U))
def D(p):return V((p[0]*U,p[1]*U,-p[2]*U))
def clamp(x,a=0.,b=1.):return min(b,max(a,x))
def lerp(a,b,t):return a+(b-a)*t
def smooth(t): t=clamp(t);return t*t*(3-2*t)
def interp(x,pts):
 if x<=pts[0][0]:return pts[0][1]
 for (a,l),(b,h) in zip(pts,pts[1:]):
  if x<=b:return lerp(l,h,(x-a)/(b-a))
 return pts[-1][1]
def sgn(a):return 1 if a>=0 else -1
def sp(x,p):return sgn(x)*abs(x)**p
def side(s):return '.L' if s>0 else '.R'
def both(fn):
 for s in [-1,1]:fn(s,side(s))
def rgb(h):return tuple(int(h[i:i+2],16)/255 for i in [0,2,4])
class Art:
 def __init__(self,name,w,h,color,area=None):
  self.name=name;self.w=w;self.h=h
  self.im=cairo.ImageSurface(cairo.FORMAT_RGB24,w,h);self.c=c=cairo.Context(self.im)
  c.set_line_cap(cairo.LINE_CAP_ROUND); c.set_line_join(cairo.LINE_JOIN_ROUND)
  self.col(color);c.paint()
  if area is None:area=[0,0,1,1]
  self.x,self.y,self.X,self.Y=area
  c.scale(w/(self.X-self.x),h/(self.Y-self.y));c.translate(-self.x,-self.y);tiles[name]=self
 def uv(self,x,y):return ((x-self.x)/(self.X-self.x),(y-self.y)/(self.Y-self.y))
 def col(self,color):
  if isinstance(color,str):self.c.set_source_rgb(*rgb(color))
  else:self.c.set_source(color)
 def grad(self,*cols,line=None):
  g=cairo.LinearGradient(*(line or (self.x,self.y,self.x,self.Y)))
  for i,col in enumerate(cols):
   t,col=col if type(col)==tuple else (i/(len(cols)-1),col)
   g.add_color_stop_rgb(t,*rgb(col))
  return g
 def bg(self,*args,**kwargs):self.col(self.grad(*args,**kwargs)); self.c.paint();return self
 def finish(self,f,l=None,w=1):
  if f:self.col(f);self.c.fill_preserve()
  if l:self.col(l);self.c.set_line_width(w);self.c.stroke()
  self.c.new_path();return self
 def path(self,data,f=None,l=None,w=1):
  c=self.c
  if type(data)==str:
   it=iter(re.findall(r'[MLCZ]|-?(?:\d+\.?\d*|\.\d+)',data))
   for ch in it:
    if ch=='Z':c.close_path();continue
    if ch in 'MLC':cmd=ch;ch=next(it)
    n=[float(ch)]+[float(next(it)) for i in range(5 if cmd=='C' else 1)]
    if cmd=='M':c.move_to(*n);cmd='L'
    elif cmd=='C':c.curve_to(*n)
    else:c.line_to(*n)
  else:
   c.move_to(*data[:2])
   for i in range(2,len(data),2):c.line_to(*data[i:i+2])
  return self.finish(f,l,w)
 def line(self,data,col,w=1):return self.path(data,None,col,w)
 def ell(self,x,y,r,ry,col,l=None,w=1):
  c=self.c;c.save();c.translate(x,y);c.scale(r,ry);c.arc(0,0,1,0,pi*2);c.restore();return self.finish(col,l,w)
 def box(self,x,y,X,Y,col,l=None,w=1):
  self.c.rectangle(x,y,X-x,Y-y);return self.finish(col,l,w)
tiles={}
def tile(name):
 if name not in tiles:Art(name,12,12,name)
 return tiles[name]
def pack():
 global AT
 for a in tiles.values():
  scale={'complexion':.94,'amber':.91,'mouth':.86,'ear':.74,'arms':.63,'fingers':.67,'thumb':.62,'cord':.46}.get(a.name,.49)
  if a.w>12:
   h,w=int(a.h*scale),int(a.w*scale)
   new=cairo.ImageSurface(cairo.FORMAT_RGB24,w,h)
   cn=cairo.Context(new);cn.scale(w/a.w,h/a.h);cn.set_source_surface(a.im)
   cn.get_source().set_filter(cairo.FILTER_BEST);cn.get_source().set_extend(cairo.EXTEND_PAD);cn.paint()
   a.w,a.h,a.im=w,h,new
 AT=2048
 while True:
  x=y=h=0
  for a in sorted(tiles.values(),key=lambda a:-a.h):
   if x+a.w+16>AT:x=0;y+=h;h=0
   a.at=(x+8,y+8);x+=a.w+16;h=max(h,a.h+16)
  if y+h<=AT:break
  AT*=2
 print('Atlas',AT,'extent',y+h,'tiles',len(tiles))
 out=cairo.ImageSurface(cairo.FORMAT_RGB24,AT,AT)
 c=cairo.Context(out)
 for a in tiles.values():
  x,y=a.at
  c.save();c.rectangle(x-8,y-8,a.w+16,a.h+16);c.clip();c.set_source_surface(a.im,x,y);c.get_source().set_extend(cairo.EXTEND_PAD);c.paint();c.restore()
 out.write_to_png('work/Kestrel.png')
def toUV(tex,uv):
 a=tiles[tex]
 return ((a.at[0]+.5+clamp(uv[0])*(a.w-1))/AT,1-(a.at[1]+.5+clamp(uv[1])*(a.h-1))/AT)
def blend(a,b,t):
 if t<=.00001:return a
 if t>=.99999:return b
 d=defaultdict(float)
 for w,u in [(a,1-t),(b,t)]:
  for k,v in weights(w).items():d[k]+=v*u
 return dict(d)
def weights(w):
 return {w:1} if isinstance(w,str) else w
def seq(x,stops):
 if x<=stops[0][0]:return stops[0][1]
 for (a,l),(b,h) in zip(stops,stops[1:]):
  if x<=b:return blend(l,h,(x-a)/(b-a))
 return stops[-1][1]
class Part:
 def __init__(self,name):
  self.name=name;self.pts=[];self.W=[];self.out=[];self.fs=[];self.keys=defaultdict(dict)
  parts.append(self)
 def v(self,p,w,ol=0):
  self.pts.append(V(p));self.W.append(w)
  factor=[1.43,1.16,1.94,1.78,2.02,1.89,1.97,1.86,1.68][int(self.name[:2])-1]
  self.out.append(ol*factor);return len(self.pts)-1
 def key(self,name,i,p):self.keys[name][i]=V(p)
 def face(self,ids,tex,uv=None,flip=False,out=True):
  if len(set(ids))<3:return
  if uv==None:uv=[(.5,.5)]*len(ids)
  tile(tex)
  if flip:ids=ids[::-1];uv=uv[::-1]
  self.fs.append((ids,tex,uv,out))
 def patch(self,rows,tex,uv=None,loop=False,flip=False,out=True):
  n=len(rows[0]);m=len(rows)
  for j in range(m-1):
   for i in range(n if loop else n-1):
    corners=[(i,j),(i,j+1),(i+1,j+1),(i+1,j)]
    ids=[rows[y][x%n] for x,y in corners]
    self.face(ids,tex,[(x/(n if loop else n-1),y/(m-1)) if uv is None else uv(x,y) for x,y in corners],flip,out)
 def mesh(self):
  vs=[C(p) for p in self.pts]
  fs=[f[0] for f in self.fs]
  m=bpy.data.meshes.new(self.name);m.from_pydata(vs,[],fs);m.update()
  norms=[v.normal.copy() for v in m.vertices]
  self.olmap={}
  for k,(ids,tex,uv,out) in enumerate(self.fs):
   if out and any(self.out[i] for i in ids):
    for i in ids:
     if i not in self.olmap:
      self.olmap[i]=len(vs)
      vs.append(vs[i]+norms[i]*self.out[i]*U)
    fs.append([self.olmap[i] for i in reversed(ids)])
  if self.olmap:
   bpy.data.meshes.remove(m);m=bpy.data.meshes.new(self.name);m.from_pydata(vs,[],fs);m.update()
  obj=bpy.data.objects.new(self.name,m);body.objects.link(obj)
  m.materials.append(mat)
  if self.olmap:m.materials.append(ink)
  uvl=m.uv_layers.new(name='Illustration')
  data=[]
  for i,f in enumerate(m.polygons):
   if i<len(self.fs):
    ids,tex,uv,out=self.fs[i]
    for a in uv:data+=toUV(tex,a)
   else:f.material_index=1;data+=[.5,.5]*len(f.vertices)
   f.use_smooth=True
  uvl.data.foreach_set('uv',data)
  groups={}
  for i,w in enumerate(self.W):
   ww=sorted(weights(w).items(),key=lambda a:-a[1])[:4];sumw=sum(v for k,v in ww)
   for k,v in ww:
    if v<.00001:continue
    if k not in bones:raise ValueError(k)
    if k not in groups:groups[k]=obj.vertex_groups.new(name=k)
    groups[k].add([i,self.olmap[i]] if i in self.olmap else [i],v/sumw,'REPLACE')
  if self.keys:
   obj.shape_key_add(name='Basis')
   for name,k in self.keys.items():
    sk=obj.shape_key_add(name=name,from_mix=False);sk.value=0
    for i,p in k.items():
     sk.data[i].co=C(p)
     if i in self.olmap:sk.data[self.olmap[i]].co=C(p)+norms[i]*self.out[i]*U
  obj.parent=rig;mod=obj.modifiers.new('Pose','ARMATURE');mod.object=rig
  m.calc_loop_triangles()
  print('   ',self.name,len(m.vertices),len(m.loop_triangles),len(self.olmap))
  self.obj=obj
  return len(m.loop_triangles)
parts=[];bones={}
def bone(name,head,tail,parent=None,roll=None):
 bones[name]=(V(head),V(tail),parent,roll);return name
def rigging():
 global body,rig
 body=bpy.data.collections.new('01   /   KITE     •     game mesh');sc.collection.children.link(body)
 sk=bpy.data.armatures.new('Flight • Deform')
 rig=bpy.data.objects.new('Kite',sk);sc.collection.objects.link(rig)
 bpy.context.view_layer.objects.active=rig;rig.select_set(True)
 bpy.ops.object.mode_set(mode='EDIT')
 for name,(h,t,p,roll) in bones.items():
  b=sk.edit_bones.new(name);b.head=C(h);b.tail=C(t)
  if p:b.parent=sk.edit_bones[p]
  if roll is not None:b.align_roll(D(roll).normalized())
 bpy.ops.object.mode_set(mode='OBJECT');sk.display_type='OCTAHEDRAL'
 sk.show_names=False;rig.show_in_front=False
def paint():
 global mat,ink
 pack()
 pic=bpy.data.images.load(root+'/work/Kestrel.png');pic.name='Kestrel • painted atlas';pic.pack()
 for name,picture in [('Kite  /  cel',True),('Ink  /  contours',False)]:
  m=bpy.data.materials.new(name);m.use_nodes=True;m.use_backface_culling=True
  tree=m.node_tree;tree.nodes.clear();nd=tree.nodes;link=tree.links.new
  output=nd.new('ShaderNodeOutputMaterial');output.location=(300,0)
  e=nd.new('ShaderNodeBackground');e.location=(50,0)
  if picture:
   mat=m;t=nd.new('ShaderNodeTexImage');t.location=(-300,0);t.image=pic;link(t.outputs[0],e.inputs[0]);nd.active=t
  else:ink=m;e.inputs[0].default_value=(*[v**2.2 for v in rgb('21141b')],1);m.diffuse_color=(*e.inputs[0].default_value[:3],1)
  link(e.outputs[0],output.inputs[0])
def closedgrid(M,pts,w,tex,ol=0,uv=None,flip=False,caps=(True,True),edge=None):
 rows=[]
 for j,line in enumerate(pts):
  rows.append([M.v(p,w(p,i,j) if callable(w) else w,ol(p,i,j) if callable(ol) else ol) for i,p in enumerate(line)])
 M.patch(rows,tex,uv,True,flip)
 for j,t in [(0,caps[0]),(len(rows)-1,caps[1])]:
  if t:
   col=t if type(t)==str else tex
   M.face(rows[j],col,None,flip^(j!=0))
 return rows
def loft(M,profile,n,w,tex,ol=0,p=1,flip=False,caps=(True,True),offset=0,transform=None,uv=None):
 # z, X radius, Y radius, X centre, Y centre, optional power
 pts=[]
 for j,row in enumerate(profile):
  z,rx,ry,cx,cy=row[:5]
  power=row[5] if len(row)>5 else p
  line=[]
  for i in range(n):
   a=(i/n-.5)*2*pi+offset
   pt=(cx+rx*sp(sin(a),power),cy-ry*sp(cos(a),power),z)
   line.append(transform(V(pt),a,j) if transform else pt)
  pts.append(line)
 return closedgrid(M,pts,w,tex,ol,uv or (lambda i,j:(i/n,(profile[j][0]-profile[0][0])/(profile[-1][0]-profile[0][0]))),flip,caps)
def tube(M,points,rs,w,tex,n=6,ol=0,axis=None,ratio=1,caps=(True,True),loop=False):
 pts=[V(x) for x in points];rows=[];prev=V(axis) if axis else None
 for j,o in enumerate(pts):
  d=(pts[(j+1)%len(pts) if loop else min(len(pts)-1,j+1)]-pts[(j-1)%len(pts) if loop else max(0,j-1)]).normalized()
  if prev is None:prev=V((0,1,0)) if abs(d.y)<.95 else V((1,0,0))
  x=(prev-d*d.dot(prev)).normalized();y=d.cross(x);prev=x
  r=rs[j] if isinstance(rs,(list,tuple)) else rs
  ring=[]
  for i in range(n):
   a=i*2*pi/n;pt=o+(x*cos(a)+y*sin(a)*ratio)*r
   ring.append(M.v(pt,w(pt,i,j) if callable(w) else w,ol))
  rows.append(ring)
 M.patch(rows+[rows[0]] if loop else rows,tex,loop=True)
 if not loop:
  for j,t in [(0,caps[0]),(-1,caps[1])]:
   if t:M.face(rows[j],t if type(t)==str else tex,None,j==-1)
 return rows
def sphere(M,o,r,w,col,n=10,l=5,ol=0,trans=None):
 return loft(M,[(o[2]-r[2]*sin(a),r[0]*cos(a),r[1]*cos(a),o[0],o[1]) for a in np.linspace(1.4,-1.4,l)],n,w,col,ol,transform=trans)
def bez(cp,t):
 cp=list(map(V,cp))
 while len(cp)>1:cp=[a.lerp(b,t) for a,b in zip(cp,cp[1:])]
 return cp[0]
def curved(cp,steps):return [bez(cp,i/steps) for i in range(steps+1)]
def controls(n):return [i/n for i in range(n+1)]
read('head')
if 'face' not in args:
 read('body')
 read('hands')
 read('kit')
rigging();paint()
print('TOTAL TRIS',sum(m.mesh() for m in parts),len(bones),'bones',flush=True)
if 'face' not in args:read('motion')
if 'hc' in args or 'wc' in args:read('collision')
read('stage')
if 'test' in args:read('stress')
if 'export' in args:read('deliver')
