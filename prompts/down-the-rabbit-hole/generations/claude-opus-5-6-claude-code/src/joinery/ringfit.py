"""ringfit.py   lib_ringedge set under a walkway over real cases, with the film's own dimensions (library ring 3); from below and from above"""
import bpy,os,math
from mathutils import Vector,Matrix
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
sc=bpy.context.scene; R=7-.645*3; zt=0.; r=R-.385
with bpy.data.libraries.load(os.path.abspath('assets/joinery.blend')) as (s,d): d.collections=['JNR_lib_ringedge','JNR_lib_bay_a','JNR_lib_bay_b','JNR_lib_glazed','JNR_lib_bay_c']
C={c.name:c for c in d.collections}
def wall_mw(a,R,z): return Matrix.Translation((math.cos(a)*R,math.sin(a)*R,z))@Matrix.Rotation(a-math.pi/2,4,'Z')
def place(n,m): e=bpy.data.objects.new('i',None); e.instance_type='COLLECTION'; e.instance_collection=C[n]; e.matrix_world=m; sc.collection.objects.link(e)
a=math.pi/2-.50
for n,w,dp in (('JNR_lib_bay_a',1.1,.328),('JNR_lib_glazed',1.2,.362),('JNR_lib_bay_b',1.25,.354),('JNR_lib_bay_c',1.0,.34)):
    da=2*math.atan((w/2+.004)/(R-dp)); place(n,wall_mw(a+da/2,R,zt-.115-2.4)); a+=da
n=round(2*math.pi*r/.30)
for i in range(n):
    b=2*math.pi*i/n
    if math.pi/2-.55<b<math.pi/2+.6: place('JNR_lib_ringedge',wall_mw(b,r+.185,zt-.113)@Matrix.Diagonal((2*math.pi*r/n/.30,1,1,1)))
def band(name,P,k=400):
    V=[((r+p)*math.cos(2*math.pi*i/k),(r+p)*math.sin(2*math.pi*i/k),zt+z) for p,z in P for i in range(k)]; F=[(j*k+i,j*k+(i+1)%k,(j+1)*k+(i+1)%k,(j+1)*k+i) for j in range(len(P)-1) for i in range(k)]
    me=bpy.data.meshes.new(name); me.from_pydata(V,[],F); me.materials.append(bpy.data.materials['JNR_mahogd']); sc.collection.objects.link(bpy.data.objects.new(name,me))
band('deck',[(.73,-.045),(0,-.045),(0,0),(.73,0)]); band('nose',[(.004,.004),(-.016,.006),(-.026,-.004),(-.028,-.020),(-.020,-.034),(-.010,-.040),(-.012,-.055),(.004,-.062)])
w=bpy.data.worlds.new('w'); sc.world=w; w.use_nodes=True; w.node_tree.nodes['Background'].inputs[0].default_value=(.05,.05,.055,1)
sc.render.engine='CYCLES'; cy=sc.cycles; P=bpy.context.preferences.addons['cycles'].preferences; P.compute_device_type='OPTIX'; P.get_devices()
for v in P.devices: v.use=v.type=='OPTIX'
cy.device='GPU'; cy.samples=48; cy.use_denoising=True; cy.max_bounces=6; sc.view_settings.view_transform='AgX'; sc.render.resolution_x=1200; sc.render.resolution_y=700
cam=bpy.data.cameras.new('c'); co=bpy.data.objects.new('c',cam); sc.collection.objects.link(co); sc.camera=co; cam.lens=30; cam.clip_start=.01
l=bpy.data.lights.new('l','AREA'); l.size=.25; l.energy=60; l.color=(1,.66,.36); lo=bpy.data.objects.new('l',l); sc.collection.objects.link(lo)
for k,(c,t) in dict(below=((.2,r-1.0,-.75),(.05,r,-.10)),above=((.2,r-1.6,1.3),(.05,r,-.45))).items():
    co.location=c; co.rotation_euler=(Vector(t)-Vector(c)).to_track_quat('-Z','Y').to_euler(); lo.location=Vector(c)+Vector((-.8,.1,.1)); lo.rotation_euler=(Vector(t)-lo.location).to_track_quat('-Z','Y').to_euler()
    sc.render.filepath='/root/work/alice/out/joinery/fit_%s.png'%k; bpy.ops.render.render(write_still=True); print('FIT',k,flush=True)
