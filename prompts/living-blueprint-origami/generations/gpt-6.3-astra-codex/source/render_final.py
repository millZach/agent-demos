"""The Living Blueprint | VELA VX-27. Blender 5.2, background mode only.
python artwork.py
python raceart.py
# Keep the supplied 40-second stereo sound.wav next to the build scripts.
blender -b --factory-startup --python-exit-code 1 -P render_final.py -- --save
blender -b final.blend --python-exit-code 1 -P render_final.py -- --reuse --frames 1:2400
All shot cues are in seconds, with the opening exposure on Blender frame 1.
"""
import bpy, math, os, sys, random, argparse
import numpy as np
from mathutils import Vector, Quaternion, Euler
from math import sin,cos,pi,tau,sqrt,atan2,exp
from pathlib import Path
if not bpy.app.background: raise RuntimeError('Run with blender -b')
opt=argparse.ArgumentParser()
opt.add_argument('--save',action='store_true')
opt.add_argument('--reuse',action='store_true')
opt.add_argument('--fps',type=int,choices=[60],default=60)
opt.add_argument('--size',type=int,default=100)
opt.add_argument('--samples',type=int,default=64)
opt.add_argument('--folder',default='frames')
opt.add_argument('--frames')
opt.add_argument('--times')
opt.add_argument('--study',action='store_true')
opt.add_argument('--quick',action='store_true')
opt.add_argument('--portrait',action='store_true')
o=opt.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
base=Path(__file__).resolve().parent
if not o.reuse: bpy.ops.wm.read_factory_settings(use_empty=True)
s=bpy.context.scene
s.name='The Living Blueprint  |  VELA'
random.seed(27)
R=random.uniform
V=Vector
def clamp(t): return min(1,max(0,t))
def ease(a,b,t):
    x=clamp((t-a)/(b-a));return x*x*(3-2*x)
def lerp(a,b,q):return a*(1-q)+b*q
fps=s.render.fps if o.reuse else o.fps
def F(t):return round(t*fps)+1
def animate(obj,k,table,kind='BEZIER'):
    for t,v in table:
        setattr(obj,k,v)
        obj.keyframe_insert(data_path=k,frame=F(t),group='Choreography')
    if kind:
        owner=obj.id_data; act=owner.animation_data.action
        path=obj.path_from_id(k)
        for fc in act.layers[0].strips[0].channelbag(owner.animation_data.action_slot).fcurves:
            if fc.data_path!=path:continue
            for p in fc.keyframe_points:
                p.interpolation=kind
                if kind=='BEZIER':p.handle_left_type=p.handle_right_type='AUTO_CLAMPED'
def collection(name):
    global col
    col=bpy.data.collections.new(name);s.collection.children.link(col)
def link(name,data=None,parent=None,loc=(0,0,0)):
    ob=bpy.data.objects.new(name,data);col.objects.link(ob)
    if parent: ob.parent=parent
    ob.location=loc
    return ob
def configure():
    s.render.engine='CYCLES';s.render.fps=fps
    s.render.fps_base=1;s.frame_start=1;s.frame_end=F(40)-1
    if not o.reuse:
        s.render.resolution_x,s.render.resolution_y=(1080,1350) if o.portrait else (2560,1440)
    s.render.resolution_percentage=o.size
    s.render.image_settings.file_format='PNG'
    s.render.image_settings.color_mode='RGB';s.render.image_settings.compression=15
    s.render.use_file_extension=True;s.render.filepath='//frames/'
    s.render.use_persistent_data=True
    s.render.use_motion_blur=not o.quick;s.render.motion_blur_shutter=.473
    if not o.reuse:
        animate(s.render,'motion_blur_shutter',[(0,.384),(16.8,.384),(18.23,.581),(21.44,.639),(22.783,.742),(23.287,.632),(23.418,.701),(23.841,.803),(24.48,.783),(25,.674)])
    s.render.film_transparent=False
    s.unit_settings.scale_length=.1
    s.cycles.samples=o.samples;s.cycles.use_adaptive_sampling=True
    s.cycles.adaptive_threshold=.03
    s.cycles.max_bounces=4;s.cycles.diffuse_bounces=2;s.cycles.glossy_bounces=3
    s.cycles.transmission_bounces=3;s.cycles.transparent_max_bounces=32;s.cycles.volume_bounces=0
    s.cycles.sample_clamp_indirect=3;s.cycles.blur_glossy=.5
    s.cycles.device='GPU';s.cycles.use_denoising=True
    s.cycles.denoiser='OPTIX';s.cycles.denoising_use_gpu=True
    s.render.compositor_device='GPU'
    s.view_settings.view_transform='AgX';s.view_settings.look='AgX - High Contrast'
    s.view_settings.exposure=-1.563
    if o.frames or o.times or o.study:
        pref=bpy.context.preferences.addons['cycles'].preferences
        pref.compute_device_type='OPTIX';pref.refresh_devices()
        for dev in pref.devices:dev.use=dev.type=='OPTIX'
        active=[dv.name for dv in pref.devices if dv.use]
        print('ACTIVE GPU',active,'CYCLES OPTIX / DENOISER',s.cycles.denoiser,flush=True)
        if not active:raise RuntimeError('No OptiX device selected')
configure()
if not o.reuse:
    collection('00   •   Movement')
    ride=link('VELA VX-27  |  datum and launch')
    car=link('Monocoque / sprung mass',None,ride)
    def travel(t):
        k=max(0,t-21.5)
        return 1.34*k*k+.492*k**3
    def rear_line(d):
        # A cubic Hermite curve, parametrised by distance along the desk.
        # Each knot is (longitudinal distance, lateral offset, tangent).
        knots=[(0,0,0),(3.2,.048,-.0074111),(10.3,-.362,-.02568673),(17.8,-.014,.06967042),
               (29.1,.396,.00799788),(40,.322,-.014)]
        for (x0,y0,m0),(x1,y1,m1) in zip(knots,knots[1:]):
            if d<=x1:break
        h=x1-x0
        u=clamp((d-x0)/h)
        return y0+(y1-y0)*u*u*(3-2*u)+h*u*(1-u)*(m0*(1-u)-m1*u)
    def heading(d):
        return -atan2(rear_line(d+.001)-rear_line(d-.001),.002)
    def yaw(t):
        return heading(travel(t)) if t>21.5 else 0
    def move_xyz(t):
        d=travel(t);theta=yaw(t)
        return (-d+1.87*(1-cos(theta)),rear_line(d)-1.87*sin(theta),0)
    def steering(t,lat):
        if t<=21.5:return 0
        d=travel(t)
        # Separate Ackermann angles for the inside and outside uprights.
        dr=(heading(d+.014)-heading(d-.014))/.028
        return atan2(3.51*dr,1/cos(heading(d))+lat*dr)*ease(0,.41,d)

    times=[i/fps for i in range(17*fps,25*fps+1)]
    animate(ride,'location',[(t,move_xyz(t)) for t in times],'LINEAR')
    animate(ride,'rotation_euler',[(t,(0,0,yaw(t))) for t in times],'LINEAR')
    # The chassis squats on launch while the four loaded patches and the
    # unsprung parts remain on the desk. Outboard rod ends follow the hubs.
    def squat(t):
        return (.0089*exp(-((t-21.788)/.216)**2)-.0021*exp(-((t-22.103)/.171)**2))*ease(21.484,21.656,t)
    animate(car,'location',[(t,(0,0,.0011*sin(53*t)*ease(17,17.5,t)-.323*squat(t))) for t in times],'LINEAR')
    animate(car,'rotation_euler',[(t,(.0012*sin(t*61)*ease(17,18,t)+.052*yaw(t),squat(t),0)) for t in times],'LINEAR')
    def articulation(ob,rows,n):
        vg=ob.vertex_groups.new(name='Outboard / unsprung')
        for j,u in enumerate(rows):
            if u:vg.add(list(range(j*n,(j+1)*n)),float(u),'REPLACE')
        hook=ob.modifiers.new('Outboard pivot','HOOK')
        hook.object=ride;hook.vertex_group=vg.name
        hook.matrix_inverse.identity()
# Shader construction
def node(typ,x=0,y=0,**attrs):
    n=tree.nodes.new(typ);n.location=(x,y)
    for k,v in attrs.items():setattr(n,k,v)
    return n
def feed(n,k,v):
    if isinstance(v,bpy.types.NodeSocket):tree.links.new(v,n.inputs[k])
    else:n.inputs[k].default_value=v
    return n
def calc(op,a,b=0):
    n=node('ShaderNodeMath',operation=op);feed(n,0,a);feed(n,1,b);return n.outputs[0]
def add(a,b):return calc('ADD',a,b)
def sub(a,b):return calc('SUBTRACT',a,b)
def mul(a,b):return calc('MULTIPLY',a,b)
def bound(a,b=1):return calc('MINIMUM',calc('MAXIMUM',a,0),b)
def ramp(a,lo,hi):return bound(mul(sub(a,lo),1/(hi-lo)))
def vec(v,scale,op='MULTIPLY'):
    n=node('ShaderNodeVectorMath',operation=op);feed(n,0,v);feed(n,1,scale);return n.outputs[0]
def mix(f,a,b):
    n=node('ShaderNodeMixRGB');feed(n,0,f);feed(n,1,a);feed(n,2,b);return n.outputs[0]
def noise(v,sc,detail=2,rough=.56,dist=0):
    n=node('ShaderNodeTexNoise')
    for k,x in [('Vector',v),('Scale',sc),('Detail',detail),('Roughness',rough),('Distortion',dist)]:feed(n,k,x)
    return n.outputs[0]
def bump(h,k,dist,prev=None):
    n=node('ShaderNodeBump');feed(n,'Height',h);feed(n,'Strength',k);feed(n,'Distance',dist)
    if prev:feed(n,'Normal',prev)
    return n.outputs[0]
def img(key,coord=None,proj=False):
    im=bpy.data.images.load(str(base/'plates'/(key+'.png')),check_existing=True)
    im.colorspace_settings.name='Non-Color'
    n=node('ShaderNodeTexImage',image=im)
    if coord:feed(n,0,coord)
    if proj:n.projection='BOX';n.projection_blend=.18
    return n.outputs[0]
def tidy(g):
    # Lay out node columns by distance upstream from the output.
    depths={}
    def walk(n,k):
        if depths.get(n,-1)>=k:return
        depths[n]=k
        for inp in n.inputs:
            for l in inp.links:walk(l.from_node,k+1)
    for n in g.nodes:
        if 'Output' in n.bl_idname or n.bl_idname=='NodeGroupOutput':walk(n,0)
    yy={}
    for n,k in depths.items():
        n.location=(640-265*k,yy.get(k,300));yy[k]=n.location.y-(600 if n.type=='BSDF_PRINCIPLED' else 255 if len(n.inputs)>3 else 165)
def material(name):
    global tree,out
    m=bpy.data.materials.new(name);m.use_nodes=True;tree=m.node_tree;tree.nodes.clear()
    out=node('ShaderNodeOutputMaterial');return m
def shader(color,metal=0,rough=.38,coat=0,normal=None,em=None,strength=1,trans=0):
    n=node('ShaderNodeBsdfPrincipled')
    for k,x in [('Base Color',color),('Metallic',metal),('Roughness',rough),('Coat Weight',coat),('Coat Roughness',.155),('Transmission Weight',trans)]:feed(n,k,x)
    if normal:feed(n,'Normal',normal)
    if em is not None:feed(n,'Emission Color',em);feed(n,'Emission Strength',strength)
    return n.outputs[0]
def mixsh(q,a,b):
    n=node('ShaderNodeMixShader');feed(n,0,q);feed(n,1,a);feed(n,2,b);return n.outputs[0]
def finish(surf):feed(out,'Surface',surf);tidy(tree)
def plain(name,color,metal=0,rough=.38,coat=0,**kw):
    m=material(name);finish(shader(color,metal,rough,coat,**kw));return m
def group(name,outputs):
    global tree
    tree=bpy.data.node_groups.new(name,'ShaderNodeTree')
    for k,n in outputs:tree.interface.new_socket(name=n,in_out='OUTPUT',socket_type='NodeSocket'+k)
    return node('NodeGroupOutput')
def use(g):return node('ShaderNodeGroup',node_tree=g).outputs
gold=(1,.174,.003,1);ivory=(.92,.844,.678,1);black=(.006,.009,.014,1)
navy=(.004,.018,.059,1);silver=(.60,.67,.74,1);red=(.535,.008,.016,1);lemon=(1,.57,.04,1)
def make_materials():
    global tree,origami,mat,ink,warm,brass,steel,pencil,lead,wood,oak,chrome,window,dark,edge,board,etch,glow,ember,graph,ebony,alum,tube,grain,steelRule
    dest=group('01   Cotton rag  |   intaglio',[('Shader','Sheet'),('Vector','Station'),('Float','Fibre')])
    origami=tree
    tree.interface.new_socket(name='Reverse',in_out='INPUT',socket_type='NodeSocketFloat')
    turn=node('NodeGroupInput').outputs['Reverse']
    p=node('ShaderNodeTexCoord',object=car).outputs['Object']
    uv=node('ShaderNodeUVMap',uv_map='Plan').outputs[0]
    drawing=img('drawing',uv)
    # When the two returns open, only the outgoing (tyre) leaf has
    # the title block. The layer it leaves behind carries the die marks.
    verso=feed(node('ShaderNodeSeparateXYZ'),0,node('ShaderNodeUVMap',uv_map='Return').outputs[0]).outputs
    off=node('ShaderNodeValue',label='Turn of the margin').outputs[0]
    animate(off,'default_value',[(0,0),(25,25)],'LINEAR')
    peel=mul(verso[0],ramp(sub(off,verso[1]),-.047,.107))
    drawing=mul(drawing,sub(1,mul(peel,.956)))
    # Sample the sheet in the print shop, before it folds. Both the
    # linework and individual fibres keep their position through the
    # turn of the stock. A long machine direction breaks up the tooth.
    flat=vec(uv,(6.5,4.,1.))
    fleck=noise(flat,174,3,.653)
    fuzz=noise(vec(flat,(.39,3.25,1)),71,3,.617,.34)
    thread=img('tooth',vec(flat,(.553,.696,1.)))
    lint=img('tooth',vec(flat,(.206,.45,1.)))
    nap=add(mul(sub(thread,.492),.818),mul(sub(lint,.492),.561))
    tooth=bound(add(nap,add(mul(fleck,.381),mul(fuzz,.619))))
    # A print pass in dark Prussian blue. The two hairlines run from
    # the rim, through the concertina, across the shoulder and into the
    # longitudinal register. Score UVs travel with the moving stock.
    reg=feed(node('ShaderNodeSeparateXYZ'),0,node('ShaderNodeUVMap',uv_map='Score').outputs[0]).outputs
    def rail(d,width):
        broad=ramp(calc('ABSOLUTE',sub(d,.5)),.011*width,.008*width)
        fine=ramp(calc('ABSOLUTE',sub(d,.5+.019*width)),.0038*width,.0016*width)
        return calc('MAXIMUM',broad,fine)
    line=calc('MAXIMUM',rail(reg[0],1),rail(reg[1],.837))
    inkVal=bound(mul(1.718,calc('POWER',drawing,.669)))
    line=mul(line,ramp(tooth,.084,.28))
    bleed=mul(turn,ramp(calc('ABSOLUTE',sub(feed(node('ShaderNodeSeparateXYZ'),0,uv).outputs[1],.5)),.289,.365))
    inkVal=calc('MAXIMUM',mul(inkVal,sub(1,mul(.812,bleed))),mul(line,sub(1,mul(.319,bleed))))
    drawing=calc('MAXIMUM',mul(drawing,sub(1,mul(.731,bleed))),line)
    # A double ruling follows the unbroken outside edge on both faces.
    # It survives the crease as a fine stripe just behind the gold.
    border=feed(node('ShaderNodeSeparateXYZ'),0,node('ShaderNodeUVMap',uv_map='Hem').outputs[0]).outputs[0]
    stroke=ramp(calc('ABSOLUTE',sub(border,.509)),.0158,.0122)
    pinline=ramp(calc('ABSOLUTE',sub(border,.548)),.00366,.0014)
    printed=mul(calc('MAXIMUM',stroke,pinline),ramp(tooth,.097,.334))
    inkVal=calc('MAXIMUM',inkVal,mul(.977,printed))
    drawing=calc('MAXIMUM',drawing,printed)
    # A bank of three graduated oblique strokes straddles the rule.
    # Match the angle along the developed length on both sides of
    # the bead. The half on the tyre meets the half on the hub.
    gauge=feed(node('ShaderNodeSeparateXYZ'),0,node('ShaderNodeAttribute',attribute_name='Gauge').outputs['Vector']).outputs
    center,margin,start=gauge
    present=mul(ramp(start,1.,1.5),mul(ramp(center,-.002,.011),ramp(center,1.002,.989)))
    length=sub(calc('FRACT',mul(center,4.)),.5)
    nick=add(length,mul(margin,.644))
    def witness(q,half,offset,stop):
        ink=ramp(calc('ABSOLUTE',sub(nick,q)),half,half*.723)
        ink=mul(ink,mul(ramp(margin,offset,offset+.006),ramp(margin,stop,stop-.004)))
        return ink
    triplet=add(witness(-.093,.038,-.113,.058),add(witness(.009,.024,-.086,.058),witness(.086,.014,-.061,.058)))
    datum=mul(present,mul(triplet,ramp(tooth,.093,.299)))
    inkVal=calc('MAXIMUM',inkVal,mul(.985,datum))
    drawing=calc('MAXIMUM',drawing,mul(.316,datum))
    # A blind impression on the back of the return identifies both
    # shoulder panels when the reversed stock turns toward the camera.
    proof=node('ShaderNodeUVMap',uv_map='Proof').outputs[0]
    px,py,_=feed(node('ShaderNodeSeparateXYZ'),0,proof).outputs
    glyph=img('number',proof);glyph.node.extension='CLIP'
    dy=calc('ABSOLUTE',sub(py,.5))
    fine=ramp(calc('ABSOLUTE',sub(dy,.841)),.019,.007)
    thick=ramp(calc('ABSOLUTE',sub(dy,.749)),.031,.014)
    terminal=add(px,mul(.216,sub(.5,py)))
    bracket=mul(ramp(terminal,-.724,-.693),ramp(terminal,2.412,2.387))
    rule=mul(bracket,add(fine,thick))
    cutline=mul(ramp(dy,.774,.723),ramp(calc('ABSOLUTE',sub(terminal,.5)),.683,.707))
    ends=mul(cutline,bracket)
    flute=mul(ends,ramp(calc('FRACT',mul(terminal,12)),.227,.117))
    crest=bound(add(glyph,add(rule,mul(flute,.634))))
    stamp=mul(turn,mul(crest,ramp(tooth,.031,.314)))
    inkVal=calc('MAXIMUM',inkVal,stamp)
    drawing=calc('MAXIMUM',drawing,mul(.711,stamp))
    # The visor is a patch of the printed plan. It stays on the same
    # cotton fibres as the cabin sinks and the brow rises out of it.
    panel=feed(node('ShaderNodeSeparateXYZ'),0,node('ShaderNodeUVMap',uv_map='Crown').outputs[0]).outputs
    distance=calc('ABSOLUTE',sub(panel[0],.5))
    height=calc('ABSOLUTE',sub(panel[1],.5))
    windowline=mul(ramp(distance,.139,.127),ramp(height,.424,.396))
    dash=mul(ramp(calc('ABSOLUTE',sub(distance,.178)),.014,.007),ramp(height,.438,.411))
    rim=ramp(calc('ABSOLUTE',sub(panel[0],.602)),.014,.007)
    hatch=mul(.169,calc('SINE',add(mul(panel[0],222),mul(panel[1],141))))
    printmask=bound(add(dash,mul(windowline,sub(add(.949,hatch),mul(rim,.728)))))
    pivot=add(mul(distance,distance),mul(4.337,calc('POWER',sub(height,.369),2)))
    rivet=mul(ramp(pivot,.0072,.0051),ramp(pivot,.0014,.0024))
    printmask=mul(printmask,sub(1,mul(.917,rivet)))
    inkVal=calc('MAXIMUM',inkVal,printmask)
    drawing=calc('MAXIMUM',drawing,dash)
    # The air inlet is printed across the face that tucks below the
    # spine. A pair of narrow ruling lines surrounds the dark throat.
    chart=feed(node('ShaderNodeSeparateXYZ'),0,node('ShaderNodeAttribute',attribute_name='Plate').outputs['Vector']).outputs
    back=sub(chart[0],12.434)
    side=calc('ABSOLUTE',chart[1])
    field=calc('MAXIMUM',calc('ABSOLUTE',mul(back,3.776)),add(mul(side,.535),mul(back,.392)))
    throat=ramp(field,.929,.882)
    stitch=mul(ramp(field,1.123,1.082),ramp(field,1.009,1.044))
    screen=mul(.14,ramp(calc('SINE',add(mul(side,25),mul(back,62))),.716,.963))
    intake=add(stitch,mul(throat,sub(1,screen)))
    inkVal=calc('MAXIMUM',inkVal,intake)
    drawing=calc('MAXIMUM',drawing,stitch)
    # A witness on each cockpit rail lands on the end of the raised
    # tape. Its tail belongs to the drawing and stays on the shoulder.
    um=feed(node('ShaderNodeSeparateXYZ'),0,flat).outputs
    far=ramp(um[1],1.94,2.06)
    dx=sub(um[0],add(3.676,mul(far,.025)))
    dy=sub(calc('ABSOLUTE',sub(um[1],2)),add(.311,mul(far,.006)))
    axial=add(mul(dx,.873),mul(dy,.487))
    offside=calc('ABSOLUTE',sub(mul(dy,.873),mul(dx,.487)))
    extent=mul(ramp(axial,-.035,-.007),ramp(axial,.354,.301))
    support=mul(extent,ramp(chart[0],11.96,12.29))
    dash=ramp(calc('ABSOLUTE',sub(offside,.021)),.0037,.0011)
    socket=mul(support,ramp(offside,.0094,.0042))
    pin=mul(support,add(dash,ramp(offside,.0074,.0037)))
    inkVal=calc('MAXIMUM',inkVal,pin)
    drawing=calc('MAXIMUM',drawing,pin)
    # Roller scores are printed on both faces of the tyre return.
    # The centre tick at every fourth fold is longer. The two notches
    # at the ends of the strip meet on a single transverse line.
    belt=feed(node('ShaderNodeSeparateXYZ'),0,node('ShaderNodeUVMap',uv_map='Belt').outputs[0]).outputs
    j=mul(belt[0],16)
    course=calc('ABSOLUTE',sub(belt[1],2))
    edge=mul(ramp(course,.931,.846),ramp(belt[1],.72,.87))
    notch=calc('ABSOLUTE',sub(calc('FRACT',add(j,.5)),.5))
    quarter=calc('ABSOLUTE',sub(calc('FRACT',add(mul(j,.25),.5)),.5))
    strong=ramp(quarter,.066,.043)
    tread=mul(edge,ramp(notch,.034,.007))
    datum=ramp(calc('ABSOLUTE',sub(course,.588)),.019,.006)
    rule=ramp(calc('ABSOLUTE',sub(course,.643)),.0069,.002)
    ticks=mul(ramp(add(course,mul(strong,.181)),.498,.539),ramp(course,.792,.768))
    ticks=mul(ticks,ramp(notch,.029,.013))
    arrow=mul(strong,ramp(add(mul(notch,1.17),course),.162,.133))
    printbelt=mul(edge,bound(add(mul(datum,.753),add(mul(rule,.626),add(ticks,arrow)))))
    inkVal=calc('MAXIMUM',inkVal,mul(printbelt,ramp(tooth,.059,.322)))
    drawing=calc('MAXIMUM',drawing,printbelt)
    # Inspection stamp. A double broken circle, four fine centre
    # marks and the drawing number, printed in the original ink.
    source=node('ShaderNodeAttribute',attribute_name='Inspect').outputs['Vector']
    rx,ry,valid=feed(node('ShaderNodeSeparateXYZ'),0,source).outputs
    # Print on the exposed face only. Keep the paired registration
    # marks on the back when the far DRS endplate turns towards us.
    flap_side=ramp(valid,1.1,1.9)
    geom=node('ShaderNodeNewGeometry')
    normal_y=feed(node('ShaderNodeSeparateXYZ'),0,geom.outputs['Normal']).outputs[1]
    station_y=feed(node('ShaderNodeSeparateXYZ'),0,p).outputs[1]
    inside=mul(flap_side,ramp(mul(normal_y,station_y),.006,-.006))
    valid=bound(valid)
    stampuv=vec(source,(1.432,2.672,1))
    stampuv=vec(stampuv,(.5,.5,0),'ADD')
    number=img('number',stampuv)
    number.node.extension='CLIP'
    r2=add(mul(rx,rx),mul(ry,ry))
    def mark_circle(value,width):
        return ramp(calc('ABSOLUTE',sub(r2,value)),width,.536*width)
    circ=add(mark_circle(.22,.018),mul(.829,mark_circle(.271,.0063)))
    gap=calc('MINIMUM',calc('ABSOLUTE',rx),calc('ABSOLUTE',ry))
    notch=mul(ramp(gap,.009,.004),mul(ramp(r2,.142,.16),ramp(r2,.374,.349)))
    mark=bound(add(mul(number,sub(1.,inside)),add(mul(circ,ramp(gap,.021,.033)),notch)))
    keep=mul(valid,ramp(tooth,.128,.486))
    inkVal=mul(inkVal,sub(1,mul(.773,mul(keep,ramp(r2,.272,.221)))))
    inkVal=calc('MAXIMUM',inkVal,mul(mark,keep))
    drawing=mul(drawing,sub(1,mul(.934,mul(valid,ramp(r2,.274,.208)))))
    # The inside of the closing strip is printed in dense indigo
    # hatch. Two halves of the same dovetail cross the last open seam.
    # The front carries the title block on the inside of the strip.
    folded=calc('ABSOLUTE',sub(mul(center,2),1))
    seamage=sub(off,sub(gauge[2],mul(.807,folded)))
    turnin=mul(present,ramp(belt[1],.67,.893))
    within=mul(turnin,sub(1,node('ShaderNodeNewGeometry').outputs['Backfacing']))
    inner=mul(within,ramp(seamage,.592,.798))
    diagonal=add(mul(center,579.),mul(belt[1],29.1))
    hatch=add(.869,mul(.107,calc('SINE',diagonal)))
    inkVal=calc('MAXIMUM',inkVal,mul(inner,hatch))
    slot=calc('MINIMUM',center,sub(1.,center))
    key=add(mul(slot,2.134),mul(calc('ABSOLUTE',margin),.637))
    tab=mul(mul(present,ramp(key,.063,.054)),ramp(margin,-.157,-.135))
    clip=mul(tab,ramp(key,.029,.041))
    inkVal=calc('MAXIMUM',inkVal,mul(tab,.971))
    # Paired dimension rules distinguish the four tyre strips on the
    # drawing. The heavy graduated section line becomes the line of
    # tread blocks when the printed margins turn through a full circle.
    blank=feed(node('ShaderNodeSeparateXYZ'),0,node('ShaderNodeAttribute',attribute_name='AxlePlate').outputs['Vector']).outputs
    u,v,en=blank
    depth=calc('ABSOLUTE',sub(v,.496))
    extent=calc('ABSOLUTE',sub(u,.5))
    rule=calc('MAXIMUM',depth,mul(extent,.911))
    outline=ramp(calc('ABSOLUTE',sub(rule,.428)),.023,.012)
    trace=ramp(calc('ABSOLUTE',sub(rule,.385)),.009,.002)
    cuts=calc('ABSOLUTE',sub(calc('FRACT',add(mul(u,16),.5)),.5))
    kerf=ramp(cuts,.043,.013)
    stations=mul(ramp(depth,.215,.292),mul(kerf,ramp(rule,.373,.341)))
    field=mul(ramp(extent,.459,.407),ramp(depth,.371,.334))
    skirt=mul(field,ramp(depth,.236,.26))
    engrave=ramp(calc('SINE',add(mul(u,399),mul(v,51))),-.28,.161)
    linework=bound(add(add(outline,mul(.826,trace)),add(stations,mul(skirt,add(.23,mul(.593,engrave))))))
    live=mul(en,ramp(tooth,.142,.341))
    keying=mul(mul(live,field),ramp(depth,.161,.231))
    inkVal=mul(inkVal,sub(1,mul(keying,.743)))
    inkVal=calc('MAXIMUM',inkVal,mul(live,linework))
    drawing=calc('MAXIMUM',drawing,mul(mul(live,.472),outline))
    paper=mix(tooth,(.582,.498,.347,1),(1.119,1.104,1.037,1))
    dye=mix(line,navy,(.0018,.022,.109,1))
    scored=feed(node('ShaderNodeSeparateXYZ'),0,node('ShaderNodeAttribute',attribute_name='Scored').outputs['Vector']).outputs
    spans=[calc('ABSOLUTE',sub(scored[k],1)) for k in range(3)]
    radius=calc('MINIMUM',spans[0],calc('MINIMUM',spans[1],spans[2]))
    radius=add(radius,mul(sub(tooth,.5),.0022))
    trough=calc('MAXIMUM',ramp(radius,.009,.0012),mul(tread,.732))
    lip=ramp(calc('ABSOLUTE',sub(radius,.0081)),.0054,.0004)
    cotton=mix(inkVal,paper,dye)
    cotton=mix(mul(trough,.425),cotton,(.132,.083,.046,1))
    cotton=mix(mul(lip,.269),cotton,(1.41,1.258,1.03,1))
    grain=bump(sub(tooth,mul(inkVal,.178)),.606,.0052)
    normal=bump(sub(mul(lip,.313),trough),.744,.0061,grain)
    rag=shader(cotton,0,sub(.632,mul(trough,.181)),0,normal)
    tr=feed(node('ShaderNodeBsdfTranslucent'),0,(.71,.55,.25,1)).outputs[0]
    paper_bsdf=mixsh(add(.046,mul(lip,.048)),rag,tr)
    axis=feed(node('ShaderNodeSeparateXYZ'),0,p).outputs
    signal=node('ShaderNodeValue',label='Ink   /   catalytic front').outputs[0]
    animate(signal,'default_value',[(-1,-3.59),(0,-1.981),(.69,-1.74),(1.74,-.83),(2.95,-.25),(4.49,.48),(5.26,2.38),(5.53,3.75),(5.66,-3.56),(6.35,-1.63),(7.06,-.74),(8.16,1.81),(8.8,3.51),(11,4.4)],'LINEAR')
    field=sub(add(axis[0],add(mul(axis[1],.24),mul(noise(p,2,1),.63))),signal)
    # Let only the sharp ink scores conduct at the intake. The
    # cross-hatching inside the two throats stays in deep shadow.
    window=mul(ramp(chart[0],7.471,7.977),ramp(chart[0],9.677,9.171))
    mask=mul(window,mul(ramp(side,6.468,6.923),ramp(side,10.493,9.364)))
    wet=mul(ramp(fuzz,.283,.624),add(.457,mul(.744,ramp(tooth,.321,.746))))
    trace=mul(ramp(drawing,.18,.748),sub(1,mul(mask,.993)))
    brush=mul(ramp(calc('ABSOLUTE',field),.231,.018),mul(trace,wet))
    # Registration ink is conductive. A single hot front travels on the
    # printed witness, over the plate, through the axle gusset and up each
    # side of a rolling tyre. UV.y stores a time in seconds on the stock.
    conductor=feed(node('ShaderNodeSeparateXYZ'),0,node('ShaderNodeUVMap',uv_map='Conduct').outputs[0]).outputs
    clock=node('ShaderNodeValue',label='Axle score  /  seconds').outputs[0]
    animate(clock,'default_value',[(0,0),(25,25)],'LINEAR')
    age=sub(clock,conductor[1])
    extent=calc('ABSOLUTE',sub(conductor[0],.5))
    head=ramp(calc('ABSOLUTE',age),.104,.013)
    trail=mul(ramp(age,-.068,.033),ramp(age,1.177,.164))
    length=add(mul(5.776,trail),mul(21.53,head))
    thin=add(ramp(extent,.0097,.0037),mul(.146,ramp(extent,.038,.0067)))
    wire=mul(mul(length,thin),add(.442,mul(.918,ramp(tooth,.242,.683))))
    inkfire=node('ShaderNodeEmission')
    feed(inkfire,0,mix(head,(1,.378,.0003,1),(1,.686,.012,1)))
    # The reverse of the long return has the same registration tick
    # as the face. Fire travels on the paper abscissa while the rotating
    # lip crosses the window light. Clamp it to the double marginal rule.
    die=node('ShaderNodeUVMap',uv_map='Hem').outputs[0]
    ruled=feed(node('ShaderNodeSeparateXYZ'),0,die).outputs
    progress=sub(clock,ruled[1])
    rim=mul(ramp(progress,-.071,.046),ramp(progress,1.279,.292))
    depth=calc('ABSOLUTE',sub(ruled[0],.5))
    active=ramp(depth,.009,.0036)
    hair=ramp(calc('ABSOLUTE',sub(depth,.048)),.0024,.00046)
    current=add(mul(active,add(7.196,mul(22.481,ramp(calc('ABSOLUTE',progress),.117,.006)))),mul(hair,3.471))
    hot=mul(current,mul(rim,add(.358,mul(1.19,ramp(fleck,.291,.653)))))
    flash=sub(clock,add(add(7.851,mul(far,.043)),mul(.79,axial)))
    collar=mul(socket,add(mul(15.76,ramp(calc('ABSOLUTE',flash),.101,.038)),
                         mul(3.991,mul(ramp(flash,-.061,.01),ramp(flash,.398,.153)))))
    # A hot crease follows the registration marks through both banks.
    # It crosses each intake at its leading edge, travels down the
    # roof and comes back along the fold which disappears below it.
    lead=chart[0]
    def stroke_at(q,where,width):
        off=calc('ABSOLUTE',sub(q,where))
        return add(ramp(off,width,width*.29),mul(.126,ramp(off,width*3,width*.7)))
    def fireline(start,delay,span,plate):
        t=sub(clock,add(start,delay))
        n=ramp(calc('ABSOLUTE',t),.145,.027)
        tail=mul(ramp(t,-.068,.082),ramp(t,span,.128))
        return mul(plate,add(mul(29.128,n),mul(9.776,tail)))
    dot=mul(ramp(chart[1],-3.,3.),.119)
    nose_rail=mul(mul(stroke_at(lead,9,.039),ramp(side,6.961,7.008)),ramp(side,8.036,7.998))
    cap=fireline(add(1.714,dot),mul(sub(side,7),.38),1.447,nose_rail)
    panel=mul(ramp(lead,8.928,9.012),ramp(lead,13.141,12.886))
    upper=mul(stroke_at(side,8,.044),panel)
    lower=mul(stroke_at(side,11,.067),panel)
    cap=add(cap,fireline(add(2.094,dot),mul(sub(lead,9),.242),1.184,upper))
    cap=add(cap,fireline(sub(3.106,dot),mul(sub(13,lead),.233),.826,lower))
    hem=mul(mul(stroke_at(lead,13,.052),ramp(side,7.971,8.022)),ramp(side,11.073,10.966))
    cap=add(cap,fireline(3.074,mul(sub(side,8),.037),.691,hem))
    hinge=add(calc('ABSOLUTE',sub(um[1],2)),mul(sub(um[0],5.137),1.323))
    turn=mul(mul(stroke_at(hinge,2,.019),ramp(lead,15.912,16.023)),ramp(side,.56,.842))
    cap=add(cap,fireline(sub(2.094,dot),mul(sub(lead,16),.122),.689,turn))
    cap=mul(cap,add(.123,mul(1.221,ramp(fleck,.212,.591))))
    pulse=mul(datum,fireline(gauge[2],mul(margin,.883),.47,.348))
    latch=mul(clip,mul(ramp(seamage,.733,.853),ramp(seamage,1.168,1.012)))
    light=add(add(mul(brush,8.174),wire),add(add(hot,pulse),add(collar,cap)))
    feed(inkfire,1,add(mul(sub(1,mul(inner,.923)),light),mul(latch,7.411)))
    foil=node('ShaderNodeAddShader');feed(foil,0,paper_bsdf);feed(foil,1,inkfire.outputs[0])
    feed(dest,0,foil.outputs[0]);feed(dest,1,p);feed(dest,2,tooth);tidy(tree)
    dest=group('02   uTransmuteWave  |  front to rear',[('Float','Metal'),('Shader','Gold'),('Float','Burn'),('Float','Gilt'),('Float','Tow')])
    wave=tree
    obj=node('ShaderNodeTexCoord',object=car).outputs['Object']
    coords=feed(node('ShaderNodeSeparateXYZ'),0,obj).outputs
    # The catalyst runs down the centreline, branches across one lip at
    # a time, then races down the floor and escapes along exposed ridges.
    lat=calc('ABSOLUTE',coords[1])
    z=coords[2]
    # The wet edge briefly wicks along the deck and floor. The lip
    # and the side of each tyre pull another short front round the bead.
    deck=mul(ramp(z,.186,.298),ramp(z,.466,.379))
    floor=mul(ramp(z,.034,.057),ramp(z,.129,.081))
    inboard=ramp(lat,.977,.681)
    shoulder=mul(ramp(lat,.498,.698),ramp(lat,.875,.756))
    lip=mul(shoulder,mul(ramp(z,.193,.265),ramp(z,.428,.316)))
    x=add(coords[0],add(mul(z,-.453),mul(lat,.293)))
    shift=add(mul(deck,mul(inboard,-.093)),add(mul(lip,-.117),mul(floor,-.079)))
    x=add(x,mul(shift,ramp(coords[0],-2.686,-1.786)))
    w=node('ShaderNodeValue',name='uTransmuteWave',label='uTransmuteWave   /   station X').outputs[0]
    animate(w,'default_value',[(0,-4.2),(11.45,-2.91),(11.9,-2.49),(13,-1.46),(14.4,.095),(15.8,1.58),(16.83,2.81),(17,3.2),(25,8)],'LINEAR')
    # A molten film advancing over the satin-red panels. Keep the hot
    # edge close to the press line, with short fibres feeding its front.
    # A slightly longer halo remains on the rotating rubber shoulders.
    cowling=mul(ramp(coords[0],-1.02,-.544),ramp(coords[0],1.664,1.271))
    advance=add(mul(sub(noise(vec(obj,(.53,1,1.71)),3.34,3),.5),.069),mul(sub(noise(obj,31),.5),.0067))
    wav=sub(add(x,mul(advance,sub(1.,mul(.537,cowling)))),w)
    # Hot filaments follow the tooth of the paper. Drafting lines conduct
    # the foil a little way ahead of the change in base material.
    fibre=noise(vec(obj,(1.107,4.691,4.067)),42.811,2,.634,.263)
    # A few filaments carry the burn ahead of the score. Map the
    # original rule through both surfaces as a cooling gold impression.
    lint=noise(vec(obj,(.317,3.696,2.77)),83.74,2,.572,.127)
    filaments=mul(ramp(lint,.558,.721),ramp(fibre,.477,.662))
    drawn=noise(vec(obj,(.231,3.6,2.54)),12.37,3,.63,.129)
    resin=ramp(drawn,.511,.723)
    wav=add(wav,mul(sub(fibre,.478),.0081))
    wav=sub(wav,add(mul(filaments,.012),mul(resin,.0091)))
    distance=calc('ABSOLUTE',wav)
    halo=add(mul(7.621,ramp(distance,.0097,.0001)),mul(.732,calc('POWER',ramp(distance,.057,0),3)))
    halo=mul(halo,add(.477,mul(1.225,ramp(noise(obj,91,3),.188,.745))))
    plan=node('ShaderNodeUVMap',uv_map='Plan').outputs[0]
    scored=feed(node('ShaderNodeSeparateXYZ'),0,node('ShaderNodeUVMap',uv_map='Score').outputs[0]).outputs
    proof=calc('MAXIMUM',rail(scored[0],1),rail(scored[1],.837))
    printed=calc('MAXIMUM',img('drawing',plan),proof)
    heatmask=mul(ramp(wav,-.121,.005),ramp(wav,.347,.021))
    cooling=mul(ramp(wav,-.417,-.014),ramp(wav,.014,-.012))
    imprint=mul(cooling,mul(ramp(printed,.084,.583),ramp(fibre,.126,.417)))
    # A short, reflected meniscus follows the hottest line. Small beads of
    # cooler gold are swept into the engraved marks before they disappear.
    pool=add(wav,mul(resin,.037))
    bead=mul(ramp(pool,-.071,-.033),ramp(wav,.006,-.007))
    imprint=calc('MAXIMUM',imprint,mul(bead,add(.837,mul(.163,lint))))
    drops=mul(mul(ramp(drawn,.468,.723),ramp(wav,.106,.011)),ramp(wav,-.013,.008))
    halo=add(halo,mul(mul(drops,ramp(lint,.393,.602)),3.829))
    halo=add(halo,mul(mul(filaments,heatmask),1.399))
    scale=sub(1.,mul(cowling,.781))
    heatsink=mul(mul(heatmask,scale),mul(ramp(printed,.099,.5),mul(4.51,ramp(fibre,.201,.583))))
    halo=add(halo,heatsink)
    core=node('ShaderNodeEmission');feed(core,0,mix(ramp(distance,.023,.002),(1,.187,.0006,1),(1,.528,.004,1)));feed(core,1,halo)
    # Behind the luminous edge a brief mirror-gold meniscus picks up
    # the overhead strip, including while the car crosses into shadow.
    cool_width=add(.064,mul(.038,cowling))
    rivulet=add(mul(.011,filaments),mul(sub(fibre,.49),.013))
    skin=add(wav,rivulet)
    precious=mul(ramp(skin,.012,-.014),ramp(add(skin,cool_width),0,.042))
    imprint=calc('MAXIMUM',imprint,precious)
    # The last fibre ends of the drawing become unpainted twill.
    # Under the clear binder the weave is still visible for a few frames.
    strand=add(wav,add(mul(sub(fibre,.51),.015),mul(sub(lint,.518),.046)))
    twill=mul(mul(ramp(strand,-.246,-.129),ramp(strand,-.037,-.085)),cowling)
    feed(dest,0,ramp(wav,.014,-.014));feed(dest,1,core.outputs[0]);feed(dest,2,ramp(distance,.124,.013));feed(dest,3,imprint);feed(dest,4,twill);tidy(tree)
    # Between cotton and clear coat, expose a narrow strip of carbon tow.
    # Threads surviving the singe align progressively with the new twill.
    tree=origami
    stage=next(n for n in tree.nodes if n.type=='GROUP_OUTPUT')
    intensity=use(wave)[2]
    weave=img('twill',vec(p,(26.783,26.783,26.783)),True)
    cutaway=ramp(add(mul(intensity,.863),mul(tooth,.276)),.218,.846)
    tow_color=mix(weave,(.019,.017,.022,1),(.556,.499,.363,1))
    tow=shader(tow_color,.281,.408,.047,bump(weave,.62,.0022))
    feed(stage,0,mixsh(cutaway,foil.outputs[0],tow))
    tidy(tree)
    mat={}
    def livery(code,c,met=0,rough=.34,coat=0,stamp=None,em=None,power=0,trans=0):
        m=material('VELA   /   '+code);mat[code]=m
        sheet,p,tooth=use(origami);q,fire,heat,gilt,frontfilm=use(wave)
        normal=None
        if code=='carbon':
            # Each tow alternates twice over, twice under. A resin coat
            # sits above the tow normals. Grazing light picks out the whole
            # diagonal rather than a row of unresolved white pinpricks.
            tow_grid=vec(p,(33.232,33.232,33.232))
            tw=img('twill',tow_grid,True)
            tow=noise(vec(p,(1.4,4.7,1.389)),132,2,.628)
            seal=noise(p,47,3,.666)
            warp=ramp(tw,.173,.541)
            c=mix(warp,(.0022,.0038,.007,1),(.077,.092,.117,1))
            c=mix(mul(.263,tw),c,(.161,.189,.208,1))
            normal=bump(tw,.426,.00143,bump(tow,.163,.00024))
            rough=add(sub(.424,mul(.186,tw)),mul(.071,seal))
            coat=.191
            met=.479
        if code=='rubber':
            # Printed recto inside the rolled scroll. Only the witness
            # rules and a trace of ink show through the cotton verso.
            tree.links.new(node('ShaderNodeNewGeometry').outputs['Backfacing'],sheet.node.inputs['Reverse'])
            tirepos=node('ShaderNodeTexCoord').outputs['Object']
            grit=noise(tirepos,392,2);skin=noise(vec(tirepos,(.069,2.67,.092)),101,3,.691,.046)
            wear=noise(tirepos,34,4,.678,.21)
            shoulder=noise(vec(tirepos,(.322,2.781,.321)),46.302,3,.735,.374)
            speck=mul(ramp(shoulder,.601,.83),ramp(wear,.413,.641))
            fleck=ramp(noise(vec(tirepos,(.536,2.61,.487)),121,3,.678,.781),.643,.786)
            graining=mul(fleck,ramp(shoulder,.48,.652))
            normal=bump(add(mul(grit,.618),mul(skin,.382)),.692,.0043,bump(add(add(wear,mul(speck,1.92)),mul(graining,1.316)),.558,.0059))
            rough=add(.317,mul(add(mul(skin,.6),mul(wear,.4)),.327))
            c=mix(ramp(add(mul(wear,.556),mul(skin,.444)),.286,.689),(.004,.004,.005,1),(.045,.041,.039,1))
            c=mix(mul(speck,.49),c,(.191,.169,.133,1))
            c=mix(mul(graining,.614),c,(.165,.142,.132,1))
            # Polished high spots and fine abrasion follow the circumference,
            # becoming progressively less pronounced towards the mould seam.
            local=feed(node('ShaderNodeSeparateXYZ'),0,tirepos).outputs
            dist=calc('SQRT',add(mul(local[0],local[0]),mul(local[2],local[2])))
            running=ramp(dist,.304,.358)
            smear=noise(vec(tirepos,(.161,14.96,.156)),19,3,.641,.08)
            scrub=mul(running,ramp(add(mul(smear,.61),mul(wear,.39)),.367,.716))
            c=mix(mul(.52,scrub),c,(.091,.08,.069,1))
            track=noise(vec(tirepos,(.135,3.436,.137)),13.835,3,.678,.421)
            # Circumferential polishing around the hot tread alternates with
            # matt rubber on the cooler shoulders. The sidewall stays dry.
            stipple=ramp(add(mul(track,.743),mul(wear,.257)),.354,.636)
            rough=sub(add(rough,mul(.087,sub(1,stipple))),mul(.207,mul(scrub,add(.573,stipple))))
            c=mix(mul(running,mul(.243,stipple)),c,(.004,.003,.004,1))
            normal=bump(smear,.443,.00186,normal)
            # Coordinate U is arc length in the rotating tyre frame.
            # A single pass of the roller leaves a different pattern on
            # each side and each axle, including across the clasp.
            lathe=node('ShaderNodeUVMap',uv_map='Tread').outputs[0]
            pickup=feed(node('ShaderNodeSeparateXYZ'),0,img('vulcan',lathe)).outputs
            usable=feed(node('ShaderNodeSeparateXYZ'),0,lathe).outputs[1]
            travel=mul(running,ramp(usable,.0,.04))
            raised=mul(travel,pickup[0])
            polish=mul(travel,sub(pickup[1],.49))
            c=mix(mul(.638,raised),c,(.085,.073,.063,1))
            c=mix(mul(.742,mul(travel,ramp(pickup[1],.571,.869))),c,(.009,.008,.009,1))
            rough=add(rough,add(mul(.165,raised),mul(-.286,polish)))
            rough=calc('MAXIMUM',rough,.231)
            normal=bump(mul(travel,pickup[2]),.644,.0091,normal)
            # Raised diagonal hatching and a narrow flashing rib catch
            # the grazing strip on the dry portion of the shoulder.
            angular=feed(node('ShaderNodeSeparateXYZ'),0,lathe).outputs[0]
            knurl=mul(ramp(dist,.316,.33),ramp(dist,.348,.339))
            relief=mul(knurl,ramp(calc('SINE',add(mul(tau*287,angular),mul(dist,286))),.169,.762))
            relief=mul(relief,ramp(usable,.003,.037))
            normal=bump(relief,.572,.00083,normal)
            rough=add(rough,mul(relief,.104))
            c=mix(mul(.264,relief),c,(.003,.004,.006,1))
            # Late in the stint the tread is abraded in long irregular
            # bands. Distort the boundary by the smaller vulcanisation
            # pattern so the look survives a shallow camera angle.
            ribbon=noise(vec(tirepos,(.137,5.421,.133)),33.37,3,.727,.183)
            erosion=add(add(mul(.473,ribbon),mul(.268,wear)),mul(.259,shoulder))
            bruise=mul(travel,mul(ramp(erosion,.539,.683),ramp(grit,.331,.611)))
            tear=mul(travel,mul(ramp(erosion,.292,.467),ramp(skin,.549,.801)))
            c=mix(mul(bruise,.661),c,(.007,.007,.008,1))
            c=mix(mul(tear,.377),c,(.133,.114,.091,1))
            gritline=mul(raised,add(.632,mul(fleck,1.091)))
            c=mix(mul(.549,gritline),c,(.014,.012,.014,1))
            rough=add(rough,sub(mul(.159,gritline),mul(.112,bruise)))
            normal=bump(sub(add(mul(tear,.391),mul(bruise,.79)),gritline),.489,.0049,normal)
            # The sidewall is worked on a drum. Short radial strokes and
            # a dull, broken ring run across the polished mould surface.
            wall=mul(ramp(dist,.237,.258),ramp(dist,.349,.318))
            rub=noise(vec(lathe,(153.,12.,1.)),3.183,3,.624,.193)
            patches=noise(vec(lathe,(16.4,4.391,1.)),2.64,3,.718,.19)
            scuff=mul(wall,ramp(add(mul(.632,patches),mul(.368,rub)),.494,.733))
            trail=add(dist,add(mul(sub(fleck,.5),.0042),mul(sub(patches,.5),.009)))
            line=ramp(calc('ABSOLUTE',sub(trail,.311)),.012,.0007)
            abrasion=mul(scuff,add(.224,mul(line,1.863)))
            c=mix(mul(abrasion,.6),c,(.115,.098,.077,1))
            c=mix(mul(scuff,.174),c,(.119,.113,.106,1))
            normal=bump(mul(wall,rub),.37,.00102,normal)
            rough=add(rough,mul(.119,scuff))
        if code=='glass':
            # The visor coating shifts from polished indigo to copper
            # across the curved surface. Keep the slit itself smoked.
            angle=node('ShaderNodeLayerWeight')
            feed(angle,'Blend',.372)
            a=angle.outputs['Facing']
            c=mix(ramp(a,.014,.407),(.004,.012,.033,1),(.013,.097,.18,1))
            c=mix(ramp(a,.321,.869),c,(.284,.067,.017,1))
            rough=add(.084,mul(.086,noise(p,182.3,2,.532)))
            met=.773;coat=.781
        if code in ('vermilion','wine'):
            flake=noise(p,361,2);coatpeel=noise(p,97,3,.63)
            # A satin red base with fine aluminium flake under a separate
            # glass-clear lacquer. Flake normals scatter the base highlight
            # independently of the much sharper overhead strip in the coat.
            view=node('ShaderNodeLayerWeight')
            feed(view,'Blend',.328)
            edge_tone=(.233,.0019,.012,1) if code=='vermilion' else (.08,.001,.004,1)
            c=mix(mul(view.outputs['Facing'],.783),c,edge_tone)
            c=mix(add(mul(flake,.173),mul(ramp(flake,.617,.817),.199)),c,(.924,.041,.018,1))
            haze=noise(vec(p,(.786,2.76,1.228)),27.482,3,.63,.243)
            # Fine orange peel lives on the clear film, with a sparser
            # population of reflective aluminium platelets underneath it.
            cloud=noise(vec(p,(.416,1.313,1.552)),26.724,4,.692,.384)
            lay=add(mul(.551,cloud),mul(.449,haze))
            clearcoat=ramp(add(mul(coatpeel,.512),mul(lay,.488)),.346,.679)
            rough=add(.253,add(mul(clearcoat,.192),mul(noise(p,11.63,4),.059)))
            dust=ramp(noise(p,127,2,.591),.704,.792)
            sparkle=ramp(flake,.614,.772)
            c=mix(mul(sparkle,.112),c,(.693,.334,.221,1))
            c=mix(mul(dust,.083),c,(.466,.321,.273,1))
            normal=bump(flake,.441,.00113,bump(lay,.227,.00106))
            c=vec(c,(.917,.721,.773))
            met=.808;coat=.227
            # Briefly expose the 2x2 substrate ahead of the paint.
            loom=img('twill',vec(p,(33.232,33.232,33.232)),True)
            fibre=frontfilm
            strands=mix(ramp(loom,.165,.649),(.004,.006,.011,1),(.091,.108,.121,1))
            c=mix(fibre,c,strands)
            normal=bump(mul(fibre,loom),.462,.00139,normal)
            rough=add(rough,mul(fibre,sub(.319,rough)))
            met=add(met,mul(fibre,sub(.416,met)))
        if code in ('alloy','rim'):
            cut=noise(vec(p,(.776,4.21,32.561)),63,2,.71,.112)
            normal=bump(cut,.181,.00056)
            rough=add(.136,mul(.197,cut))
        if code=='titanium':
            temper=noise(p,5,2);c=mix(temper,(.023,.077,.315,1),(.762,.384,.09,1))
            # The exhaust casing has narrow heat colours around the weld.
            # Imperfect straw, violet and blue bands turn back into clean
            # titanium at the rolled edge of the outlet.
            station=feed(node('ShaderNodeSeparateXYZ'),0,p).outputs[0]
            weld=add(station,mul(sub(noise(p,57,3),.5),.0146))
            oxide=node('ShaderNodeValToRGB');feed(oxide,0,ramp(weld,2.121,2.367))
            oxide.color_ramp.elements[0].color=(.386,.427,.461,1)
            oxide.color_ramp.elements[1].color=(.45,.422,.383,1)
            for v,hue in [(.26,(.451,.269,.082,1)),(.374,(.577,.247,.068,1)),(.397,(.458,.492,.533,1)),(.445,(.364,.092,.188,1)),(.524,(.085,.033,.239,1)),(.683,(.034,.136,.367,1)),(.791,(.134,.211,.312,1)),(.885,(.49,.272,.099,1)),(.963,(.323,.197,.103,1))]:
                oxide.color_ramp.elements.new(v).color=hue
            c=mix(ramp(station,2.094,2.14),c,oxide.outputs[0])
            brush=noise(vec(p,(22,1,1)),57,2,.551,.04)
            normal=bump(brush,.164,.000637)
            rough=add(.152,mul(brush,.216))
        if code in ('vermilion','wine','rubber','carbon','rim','porcelain'):
            c=mix(gilt,c,(.911,.452,.073,1))
            rough=add(rough,mul(gilt,sub(.144,rough)))
            met=add(met,mul(gilt,sub(.852,met)))
            normal=bump(gilt,.619,.00084,normal)
        surface=shader(c,met,rough,coat,normal,em,power,trans)
        if code in ('vermilion','wine'):
            feed(surface.node,'Coat Roughness',add(.173,mul(.149,clearcoat)))
            feed(surface.node,'Coat Normal',bump(coatpeel,.363,.00094,bump(dust,.147,.00041)))
        if code=='carbon':
            feed(surface.node,'Anisotropic',add(.161,mul(.492,warp)))
            feed(surface.node,'Coat Normal',bump(seal,.17,.00032))
            feed(surface.node,'Coat Roughness',add(.128,mul(seal,.147)))
        if code in ('alloy','rim','titanium'):
            feed(surface.node,'Anisotropic',.373)
        if stamp:
            f=img(stamp,node('ShaderNodeUVMap',uv_map='Badge').outputs[0])
            surface=mixsh(f,node('ShaderNodeBsdfTransparent').outputs[0],surface)
            sheet=node('ShaderNodeBsdfTransparent').outputs[0]
        real=mixsh(q,sheet,surface)
        plus=node('ShaderNodeAddShader');feed(plus,0,real);feed(plus,1,fire)
        finish(plus.outputs[0] if not stamp else real)
    for args in [('vermilion',red,.489,.239,.311),('wine',(.21,.002,.009,1),.43,.26,.45),('carbon',black,.33,.27,.3),('rubber',black,.03,.49),('alloy',silver,.83,.215,.22),('titanium',silver,.89,.22),('shadow',(.002,.003,.004,1),.04,.57),('gold',(.96,.425,.037,1),.68,.21,.41),('stripe',(.96,.113,.005,1),.28,.26,.4),('rim',(.043,.056,.07,1),.83,.21,.3),('porcelain',(.94,.97,1,1),.26,.22,.49),('glass',(.007,.033,.058,1),.66,.105,.82,None,None,0,.09),('hot',(.56,.036,.002,1),.52,.24,0,None,(1,.09,.002,1),1.1),('lamp',(.94,.01,.001,1),.15,.2,0,None,(1,.004,.0004,1),5)]:
        livery(*args)
    for name in ['number','team','name','mark','tyre','compound','spec','hybrid','live','series','visor','tow','scrutineer']:
        livery(name,lemon if name in ['tyre','compound','mark','live'] else (.985,.96,.90,1),.14,.3,.21,name)
    edge=material('Cotton   /   uncoated');finish(use(origami)[0])
    foldstock=material('Cotton   /   scored overlay');mat['crease']=foldstock
    sheet,p,tooth=use(origami);q,fire,heat,gilt,frontfilm=use(wave)
    stamp=img('fold',node('ShaderNodeUVMap',uv_map='Badge').outputs[0])
    tint=mix(stamp,(1.041,.988,.849,1),navy)
    grainink=shader(mix(mul(tooth,.73),tint,mix(stamp,(.829,.763,.641,1),navy)),.015,.62,0,bump(add(tooth,mul(stamp,-.21)),.479,.0048))
    scatter=feed(node('ShaderNodeBsdfTranslucent'),0,(.91,.728,.46,1)).outputs[0]
    pressed=mixsh(.109,grainink,scatter)
    front=node('ShaderNodeAddShader');feed(front,0,pressed);feed(front,1,fire)
    finish(mixsh(q,front.outputs[0],node('ShaderNodeBsdfTransparent').outputs[0]))
    ink=plain('Intaglio  /  Prussian',navy)
    # A continuous printed sheet turns transparent at the catalyst front.
    folio=material('Sheet 01  /  hot pressed');mat['folio']=folio
    sheet,p,tooth=use(origami);q,fire,heat,gilt,frontfilm=use(wave)
    face=node('ShaderNodeAddShader');feed(face,0,sheet);feed(face,1,mixsh(.474,fire,feed(node('ShaderNodeEmission'),1,0).outputs[0]))
    finish(mixsh(q,face.outputs[0],node('ShaderNodeBsdfTransparent').outputs[0]))
    backstock=folio.copy();backstock.name='Sheet 01  /  reverse'
    mat['reverse']=backstock
    for g in backstock.node_tree.nodes:
        if g.type=='GROUP' and g.node_tree==origami:g.inputs['Reverse'].default_value=1
    # Internal suspension and fixtures emerge only when their local patch
    # has changed material. They are never paper-coated model parts.
    for code in ['vermilion','wine','carbon','rubber','alloy','titanium','shadow','gold','stripe','rim','porcelain','glass','hot','lamp']:
        m=mat[code]
        hidden=m.copy();hidden.name='Machined   /   '+code
        tree=hidden.node_tree
        for n in list(tree.nodes):
            if n.bl_idname=='ShaderNodeMixShader' and n.inputs[1].is_linked:
                src=n.inputs[1].links[0].from_node
                if src.bl_idname=='ShaderNodeGroup' and src.node_tree==origami:
                    clear=node('ShaderNodeBsdfTransparent')
                    tree.links.new(clear.outputs[0],n.inputs[1])
        mat['core_'+code]=hidden
    glow=material('Liquid gold  /  fold lines')
    p=node('ShaderNodeTexCoord',object=car).outputs['Object']
    ripple=noise(p,46,3,.71,.39)
    e=node('ShaderNodeEmission');feed(e,0,mix(ramp(ripple,.34,.791),(1,.197,.0002,1),(1,.662,.002,1)))
    feed(e,1,add(4.9,mul(63,calc('POWER',ramp(ripple,.218,.748),2.86))));finish(e.outputs[0])
    ember=plain('Hot gilding',gold,0,.28,0,em=(1,.325,.012,1),strength=41)
    warm=plain('Tool roll   /   saddle',(.166,.039,.011,1),.06,.62)
    brass=plain('Dividers   /   spun brass',(.74,.376,.092,1),.91,.235,.13)
    steel=plain('Calipers   /   satin steel',silver,.87,.243)
    chrome=plain('Machined bevels',(.44,.49,.545,1),.95,.145)
    pencil=plain('Drawing pencil  / orange lacquer',(.88,.184,.014,1),.16,.23,.5)
    lead=plain('Graphite',(.036,.045,.058,1),.54,.33)
    wood=material('Cedar / radial cut')
    local=node('ShaderNodeTexCoord').outputs['Generated']
    fir=noise(vec(local,(.082,1.802,1.668)),37,3,.54,.182)
    finish(shader(mix(ramp(fir,.203,.677),(.361,.149,.046,1),(.873,.577,.316,1)),.01,.55,0,bump(fir,.338,.0021)))
    for name,c in [('Ink',(.042,.023,.009,1)),('Foil',(.916,.636,.219,1))]:
        m=material('Drafting / '+name);mat['lead'+name]=m
        cut=img('lead',node('ShaderNodeUVMap',uv_map='Badge').outputs[0])
        fleck=noise(node('ShaderNodeTexCoord').outputs['Generated'],68,2)
        pr=shader(c,.612 if name=='Foil' else .086,.328,.083,bump(cut,.133,.00033))
        finish(mixsh(mul(cut,ramp(fleck,.112,.394)),node('ShaderNodeBsdfTransparent').outputs[0],pr))
    dark=plain('Studio',(.023,.034,.042,1),.19,.48)
    ebony=plain('Ebony',(.049,.022,.009,1),.02,.31,.27)
    alum=plain('Ceramic',(.65,.64,.55,1),.09,.3,.21)
    board=plain('Newsprint',ivory,0,.66)
    window=plain('Daylight',ivory,0,.45,0,em=(1,.826,.58,1),strength=1.17)
    steelRule=material('Metric   /   photo-etched scale')
    z=img('ruler',node('ShaderNodeUVMap',uv_map='Badge').outputs[0])
    brush=noise(vec(node('ShaderNodeTexCoord').outputs['Generated'],(3,340,1)),6,2)
    finish(shader(mix(z,mix(brush,(.316,.356,.392,1),(.706,.733,.771,1)),black),.792,.384,0,bump(brush,.138,.00051)))
    oak=material('Quarter-sawn oak   /   tung oil')
    coord=node('ShaderNodeTexCoord').outputs['Object']
    v=vec(coord,(.246,4.21,4.16))
    cut=noise(v,1.75,3,.52,.43)
    v=vec(v,vec(cut,(.27,.23,.1)),'ADD')
    rings=noise(v,9.6,3,.57,.36)
    pores=noise(vec(v,(1,2.4,1)),53,2,.61)
    b=add(mul(rings,.52),add(mul(pores,.23),mul(cut,.25)))
    color=mix(ramp(b,.26,.72),(.041,.012,.004,1),(.412,.194,.078,1))
    # Short, deep vessels and the honey-bright patches of medullary ray
    # exposed by the quarter cut. The polish wears thin over the pores.
    vessel=noise(vec(v,(.871,3.116,1)),96,2,.744,.049)
    streak=mul(ramp(vessel,.491,.293),ramp(pores,.613,.296))
    ray=noise(vec(v,(2.857,.417,1)),14.46,3,.662,.773)
    fleck=mul(ramp(ray,.594,.756),ramp(cut,.419,.679))
    color=mix(mul(streak,.887),color,(.036,.014,.006,1))
    color=mix(mul(fleck,.385),color,(.703,.469,.236,1))
    # Ring-porous oak, in alternate broad ribbons of late and earlywood.
    # The grain changes phase with the position of each separate stave.
    flakefield=feed(node('ShaderNodeSeparateXYZ'),0,v).outputs
    annual=add(mul(flakefield[1],20.456),add(mul(rings,1.863),mul(cut,10.637)))
    gap=add(.5,mul(.5,calc('SINE',annual)))
    spring=mul(ramp(gap,.663,1),ramp(rings,.613,.251))
    fleck2=noise(vec(v,(2.871,.671,1)),10.83,3,.682,.91)
    ray2=mul(ramp(fleck2,.536,.691),ramp(ray,.633,.782))
    color=mix(mul(.325,spring),color,(.058,.014,.003,1))
    color=mix(mul(.556,ray2),color,(.603,.29,.083,1))
    color=mix(mul(.392,mul(spring,ramp(pores,.478,.348))),color,(.021,.007,.004,1))
    h=add(mul(pores,.54),mul(rings,.46))
    # Intaglio on oak. The ink and the smoke-darkened timber share a
    # surface. The deposit sinks into individual pores under the tyre.
    table_pos=node('ShaderNodeNewGeometry').outputs['Position']
    xyz=feed(node('ShaderNodeSeparateXYZ'),0,table_pos).outputs
    x=xyz[0]
    y=sub(calc('ABSOLUTE',xyz[1]),.819)
    across=calc('ABSOLUTE',y)
    def cue(name,pts):
        m=node('ShaderNodeValue',label=name).outputs[0]
        animate(m,'default_value',pts,'LINEAR')
        return m
    lines=calc('MAXIMUM',ramp(across,.0057,.002),ramp(calc('ABSOLUTE',sub(across,.104)),.0047,.002))
    tick=calc('ABSOLUTE',sub(calc('FRACT',mul(add(add(x,2.831),mul(.57,y)),1/.373)),.5))
    lines=calc('MAXIMUM',lines,mul(ramp(tick,.019,.009),ramp(across,.087,.082)))
    paper_line=mul(lines,mul(ramp(x,-2.676,-2.669),ramp(x,2.613,2.607)))
    transfer=cue('Ink transfer',[(8.11,0),(9.36,1),(19.845,1),(20.52,0)])
    # Print exactly the same rear-overhang dimension from the drawing
    # onto the wood. The heat front erases the fine type a letter at a time.
    u0=add(.5,mul(add(2.18,mul(sub(x,2.377),.548)),1/6.5))
    v0=add(.5,mul(add(-1.351,mul(sub(xyz[1],-.881),.548)),.25))
    uv=node('ShaderNodeCombineXYZ');feed(uv,0,u0);feed(uv,1,v0)
    rear_note=img('drawing',uv.outputs[0])
    frame=mul(ramp(calc('ABSOLUTE',sub(x,2.377)),.116,.092),ramp(calc('ABSOLUTE',add(xyz[1],.881)),.047,.036))
    rear_note=mul(frame,ramp(rear_note,.179,.521))
    limit=mul(ramp(calc('ABSOLUTE',sub(x,2.49)),.006,.0034),ramp(across,.167,.151))
    dim_line=mul(ramp(calc('ABSOLUTE',sub(y,.118)),.0042,.0024),mul(ramp(x,1.881,1.886),ramp(x,2.49,2.487)))
    arrow=mul(ramp(sub(mul(.211,sub(2.49,x)),calc('ABSOLUTE',sub(y,.118))),-.002,.001),mul(ramp(x,2.398,2.402),ramp(x,2.49,2.488)))
    markings=bound(add(add(limit,dim_line),add(arrow,rear_note)))
    ink_mix=mul(bound(add(paper_line,markings)),transfer)
    color=mix(ink_mix,color,(.001,.004,.011,1))
    tail=cue('Loose rubber',[(18.34,1.836),(18.821,1.997),(19.226,2.367),(19.487,2.547),(20.143,3.124),(21.773,3.472)])
    grip=cue('Grip',[(18.34,0),(18.907,.54),(19.418,1),(21.97,1)])
    leave=cue('Patch',[(18.34,1.916),(19.211,1.655),(20.972,1.557),(21.5,1.541),(21.81,1.32),(22.23,.956),(22.71,.418),(23.31,-.194)])
    drag=noise(vec(table_pos,(.618,14.935,1)),12.47,4,.641,.272)
    flecks=noise(vec(table_pos,(2.476,6.731,1)),63.81,3,.71,.661)
    soot=add(mul(drag,.64),mul(flecks,.36))
    scuff=add(across,mul(.054,sub(noise(table_pos,13.387,3),.541)))
    margins=mul(ramp(scuff,.211,.137),add(.374,mul(.626,ramp(calc('ABSOLUTE',sub(across,.081)),.005,.017))))
    front=add(sub(tail,x),mul(sub(soot,.474),1.71))
    trail=mul(ramp(front,-.081,.49),ramp(add(sub(x,leave),mul(sub(soot,.46),.84)),-.141,.119))
    imprint=mul(grip,mul(trail,mul(margins,ramp(add(soot,mul(streak,.56)),.223,.422))))
    # Thin parallel streaks left in the low parts of the grain. A few
    # tread-width striations shear away from the edges of the hot patch.
    fret=noise(vec(table_pos,(.116,15.692,1)),21.938,2,.659,.182)
    bands=mul(mul(grip,trail),mul(ramp(scuff,.221,.176),ramp(fret,.428,.594)))
    imprint=bound(add(mul(1.143,imprint),mul(.562,bands)))
    # Hot grain tears open fine parallel channels in the layer of rubber.
    comb=noise(vec(table_pos,(.096,22.372,1)),16.752,3,.646,.086)
    peel=mul(ramp(comb,.629,.767),ramp(flecks,.294,.673))
    # The narrow printed witnesses break into the oak grain first. A
    # second, wider rubber front swallows their charred outline, leaving
    # long pinholes and an uneven edge along each contact patch.
    anchor=add(sub(tail,x),mul(sub(fret,.498),.371))
    patch=mul(ramp(scuff,.207,.166),ramp(anchor,-.041,.221))
    laid=mul(mul(grip,patch),ramp(sub(x,leave),-.026,.087))
    strand=mul(ramp(comb,.443,.606),ramp(flecks,.26,.473))
    twin=add(ramp(across,.018,.005),ramp(calc('ABSOLUTE',sub(across,.104)),.023,.003))
    stripe=mul(ramp(sub(tail,x),-.058,.131),ramp(sub(x,leave),.009,.138))
    bled=mul(mul(twin,stripe),mul(grip,.693))
    imprint=bound(add(imprint,add(bled,mul(laid,add(.681,mul(.344,strand))))))
    # Parallel ribbons split and wander as the track bridges the pores.
    # A few islands of polished oak survive in the centre of the stripe.
    flute=noise(vec(table_pos,(.29,23.29,1)),14.472,3,.667,.159)
    hole=mul(ramp(flute,.527,.78),ramp(drag,.311,.654))
    hollows=mul(ramp(fret,.429,.277),ramp(flecks,.409,.686))
    scars=add(mul(.803,hole),mul(.421,hollows))
    imprint=mul(imprint,sub(1,bound(add(mul(.793,peel),scars),.943)))
    # Slender tracks of untouched oak survive where the two rain grooves
    # lift clear. Rubber spray tapers out in the direction of wheelspin.
    nib=mul(.026,sub(noise(vec(table_pos,(.31,1.4,1)),6.95,2,.59),.46))
    torn=ramp(calc('ABSOLUTE',sub(add(across,nib),.084)),.023,.003)
    under=mul(torn,ramp(drag,.236,.635))
    dry=mul(ramp(fret,.489,.291),ramp(soot,.391,.606))
    imprint=mul(imprint,sub(1,bound(add(mul(.657,under),mul(.518,dry)),.848)))
    deposit=mix(ramp(add(mul(.674,soot),mul(.326,fret)),.34,.714),(.018,.013,.014,1),(.0007,.0011,.0015,1))
    color=mix(imprint,color,deposit)
    color=mix(mul(mul(markings,grip),ramp(front,.06,.21)),color,deposit)
    heatfront=mul(mul(ramp(calc('ABSOLUTE',front),.057,.0),margins),mul(grip,ramp(drag,.524,.672)))
    envelope=mul(ramp(calc('ABSOLUTE',sub(x,tail)),.209,.054),sub(1,ramp(sub(tail,x),.027,.178)))
    hot=mul(bound(add(markings,paper_line)),envelope)
    leadfire=mul(mul(margins,ramp(calc('ABSOLUTE',anchor),.044,.001)),mul(.482,ramp(fret,.438,.644)))
    heatfront=add(heatfront,add(mul(hot,1.192),leadfire))
    heatfront=mul(heatfront,cue('Oxidation',[(18.79,0),(19.063,1),(19.534,1),(20.153,.337),(20.446,0)]))
    oak_normal=bump(sub(h,mul(streak,1.84)),.533,.0069,bump(sub(ray2,spring),.286,.0021))
    finish(shader(color,.015,add(add(.266,mul(.286,pores)),mul(mul(imprint,.316),ramp(comb,.226,.721))),mul(.123,sub(1,imprint)),oak_normal,(1,.29,.002,1),mul(heatfront,6.7)))


# Mesh vocabulary. All articulated parts carry rest-space coordinates from the same drawing.
def asmat(m):return mat[m] if isinstance(m,str) else m
def mesh(name,vs,faces,m,parent=None,smooth=False,plan=None,badge=None,rev=False):
    me=bpy.data.meshes.new(name)
    me.from_pydata(vs,[],[list(reversed(f)) for f in faces] if rev else faces)
    ob=link(name,me,parent)
    if isinstance(m,list):
        for a in m:me.materials.append(asmat(a))
    elif m:me.materials.append(asmat(m))
    if smooth:me.polygons.foreach_set('use_smooth',np.ones(len(faces),dtype=np.bool_))
    def coords(n,uvs):
        layer=me.uv_layers.new(name=n)
        ids=np.zeros(len(me.loops),dtype=np.int32);me.loops.foreach_get('vertex_index',ids)
        a=np.asarray(uvs,dtype=np.float32)
        layer.data.foreach_set('uv',a[ids].reshape(-1))
    if plan is not None or isinstance(m,(str,list)) or m==edge:
        a=np.asarray(vs if plan is None else plan)
        coords('Plan',np.column_stack((.5+a[:,0]/6.5,.5+a[:,1]/4)))
    if badge is not None:coords('Badge',badge)
    return ob
def register(ob,points):
    me=ob.data
    layer=me.uv_layers.new(name='Score')
    index=np.zeros(len(me.loops),dtype=np.int32)
    me.loops.foreach_get('vertex_index',index)
    values=np.asarray(points,dtype=np.float32)
    assert len(values)==len(me.vertices)
    layer.data.foreach_set('uv',(values[index]+.5).reshape(-1))
def inspection(ob,frame):
    # The reverse of each rear corner carries the inspection mark
    # repeated on the folded endplate. Express the stamp in the
    # coordinates of the stock so the drawing turns with the surface.
    me=ob.data
    stamp=me.attributes.new(name='Inspect',type='FLOAT_VECTOR',domain='POINT')
    stamp.data.foreach_set('vector',np.asarray(frame,dtype=np.float32).ravel())
def signoff(ob,samples,border=True):
    # The numbered edge of one print. Position along its unfolded
    # length, offset across the paired rules, time of the ink front.
    me=ob.data
    coords=np.asarray(samples,dtype=np.float32)
    assert coords.shape==(len(me.vertices),3)
    tag=me.attributes.new(name='Gauge',type='FLOAT_VECTOR',domain='POINT')
    tag.data.foreach_set('vector',coords.ravel())
    if border:
        layer=me.uv_layers.new(name='Hem')
        ids=np.zeros(len(me.loops),dtype=np.int32)
        me.loops.foreach_get('vertex_index',ids)
        hrs=coords[ids,1:].copy()
        hrs[:,0]+=.5
        layer.data.foreach_set('uv',hrs.ravel())

def axle_print(ob,mapping):
    uv=np.asarray(mapping,dtype=np.float32)
    mark=ob.data.attributes.new(name='AxlePlate',type='FLOAT_VECTOR',domain='POINT')
    mark.data.foreach_set('vector',uv.ravel())

def guide_axle(rear):
    return ([.736,1.102,1.391,1.63,1.87,2.193,2.521,2.764,3.004] if rear
            else [-2.774,-2.586,-2.367,-2.16,-2.043,-1.911,-1.64,-1.124,-.506])

def ink_time(rear,side):
    return 5.469+rear*1.39+(side==1)*.31

def wave_bead(s,t0):
    return t0+.261+.807*abs(s*2-1)

def conduct(ob,marks):
    me=ob.data
    assert len(marks)==len(me.vertices)
    layer=me.uv_layers.new(name='Conduct')
    ids=np.zeros(len(me.loops),dtype=np.int32)
    me.loops.foreach_get('vertex_index',ids)
    coords=np.array(marks,dtype=np.float32)
    coords[:,0]+=.5
    layer.data.foreach_set('uv',coords[ids].reshape(-1))
def bevel(ob,r,segments=3,weight=True):
    if r:
        mod=ob.modifiers.new('Machined edge','BEVEL');mod.width=r;mod.segments=segments;mod.limit_method='ANGLE';mod.angle_limit=.41
        if weight:
            n=ob.modifiers.new('Face normals','WEIGHTED_NORMAL');n.keep_sharp=True
    return ob
def stock(ob,r=.006):
    if r:ob.modifiers.new('Paper stock','SOLIDIFY').thickness=r
    return ob
def cube(n,p,size,m,be=.005,parent=None,rot=None):
    a,b,c=[t/2 for t in size];vs=[(x,y,z) for z in [-c,c] for y in [-b,b] for x in [-a,a]]
    ob=mesh(n,vs,[(0,2,3,1),(4,5,7,6),(0,1,5,4),(1,3,7,5),(3,2,6,7),(2,0,4,6)],m,parent)
    ob.location=p
    if rot:ob.rotation_euler=rot
    return bevel(ob,be)
def smooth_path(pts,res=4):
    pts=[V(a) for a in pts]
    path=[]
    for i in range(len(pts)-1):
        a,b,c,d=pts[max(0,i-1)],pts[i],pts[i+1],pts[min(len(pts)-1,i+2)]
        for j in range(res):
            t=j/res
            path.append(.5*((2*b)+(-a+c)*t+(2*a-5*b+4*c-d)*t*t+(-a+3*b-3*c+d)*t*t*t))
    return path+[pts[-1]]
def faces_grid(na,nb,closed=False,caps=False):
    f=[]
    for i in range(na-1):
        for j in range(nb if closed else nb-1):
            a,b=i*nb+j,i*nb+(j+1)%nb
            f.append((a,b,b+nb,a+nb))
    if caps:f.extend([tuple(reversed(range(nb))),tuple(range((na-1)*nb,na*nb))])
    return f
def tubepts(pts,r,n=12):
    vs=[];p=[V(x) for x in pts];A=None
    for i,x in enumerate(p):
        d=(p[min(i+1,len(p)-1)]-p[max(i-1,0)]).normalized()
        if A is None:A=d.orthogonal().normalized()
        B=d.cross(A).normalized();A=B.cross(d).normalized()
        u=r[i] if isinstance(r,list) else r
        a,b=u if isinstance(u,tuple) else (u,u)
        for j in range(n):
            t=tau*j/n
            vs.append(tuple(x+A*(a*cos(t))+B*(b*sin(t))))
    return vs
def pipe(name,pts,r,m,parent=None,steps=12,res=1,caps=True):
    if res>1:pts=smooth_path(pts,res)
    vs=tubepts(pts,r,steps);ob=mesh(name,vs,faces_grid(len(pts),steps,True,caps),m,parent,steps>6)
    if caps:
        for p in ob.data.polygons[-2:]:p.use_smooth=False
    return ob
def rod(name,a,b,r,m,parent=None,steps=16,r2=None):
    return pipe(name,[a,b],r if r2==None else [r,r2],m,parent,steps)
def orb(name,p,size,m,parent=None,steps=20,rings=12):
    pts=[(cos(a)*sin(b)*size[0],sin(a)*sin(b)*size[1],cos(b)*size[2]) for b in [.0001+(pi-.0002)*i/rings for i in range(rings+1)] for a in [j*tau/steps for j in range(steps)]]
    ob=mesh(name,pts,faces_grid(rings+1,steps,True),m,parent,True,rev=True);ob.location=p;return ob
def loop(name,p,r,sr,m,parent=None,axis='y',n=64,steps=8,start=0,end=tau):
    def po(a):
        x,z=cos(a)*r,sin(a)*r
        return V(p)+V((x,0,z) if axis=='y' else (0,x,z) if axis=='x' else (x,z,0))
    return pipe(name,[po(start+(end-start)*i/n) for i in range(n+1)],sr,m,parent,steps,caps=end-start<6.28)
def badge(name,m,func,parent=None,nu=16,nv=3):
    uvs=[(i/nu,j/nv) for i in range(nu+1) for j in range(nv+1)]
    vs=[func(u,v) for u,v in uvs];return mesh(name,vs,faces_grid(nu+1,nv+1),m,parent,True,badge=uvs)
def appear(ob,start,stop,axis=(1,1,1),rebound=.035):
    final=V(ob.scale)
    animate(ob,'scale',[(t,tuple(a*(q if c else 1) for a,c in zip(final,axis))) for t,q in [(start,.00015),(stop-.024,1+rebound),(stop+.074,1-rebound*.46),(stop+.16,1)]])
    return ob
def show(ob,a,b=26):
    animate(ob,'hide_render',[(a-1/fps,True),(a,False),(b,True)],'CONSTANT')
def keymesh(ob,name,coords,cues,lo=-.4,hi=1.6):
    if not ob.data.shape_keys:ob.shape_key_add(name='Locked')
    k=ob.shape_key_add(name=name,from_mix=False);k.slider_min=lo;k.slider_max=hi
    k.data.foreach_set('co',np.asarray(coords,dtype=np.float32).reshape(-1))
    animate(k,'value',cues,'CONSTANT' if name.startswith(('Fold station','Score ','Snap ')) else 'BEZIER');return k
def fold(ob,start,end,initial=None,mid=None,frac=.49,overshoot=.045):
    v=[p.co.copy() for p in ob.data.vertices]
    if initial is None: initial=[(x,y,.013+z*.003) for x,y,z in v]
    if mid is None:
        mid=[(x+.048*math.sin(3*x),y*1.08,.016+z*.61+.06*abs(math.sin(y*5))) for x,y,z in v]
    t=lerp(start,end,frac)
    keymesh(ob,'Net  |  cotton rag',initial,[(start,1),(t,0)])
    keymesh(ob,'Valley fold   /   spring',mid,[(start,0),(t,1),(end-.03,-overshoot*2),(end+.065,overshoot*.8),(end+.16,0)])
    return ob
def lineglow(n,pts,begin,end,r=.005,parent=None,smooth=False):
    r=r*.59
    data=bpy.data.curves.new(n,'CURVE');data.dimensions='3D';data.bevel_depth=r;data.bevel_resolution=1;data.resolution_u=3;data.use_fill_caps=True
    if smooth: pts=smooth_path(pts,4)
    q=data.splines.new('POLY');q.points.add(len(pts)-1)
    q.points.foreach_set('co',np.array([(*p,1) for p in pts],np.float32).reshape(-1))
    data.materials.append(glow);ob=link(n,data,parent)
    d=end-begin
    animate(data,'bevel_factor_end',[(begin,0),(begin+.49*d,1)])
    animate(data,'bevel_factor_start',[(begin+.54*d,0),(end,1)]);show(ob,begin,end+.03)
    return ob
def partpanel(n,rows,m,par=None,smooth=False,th=.006,rev=False):
    pts=[p for row in rows for p in row]
    ob=mesh(n,pts,faces_grid(len(rows),len(rows[0])),m,par,smooth,rev=rev)
    return stock(ob,th)
def cotton_fuzz(ob,boundary,first,last,amount=335,transmute=False):
    # Small tapered loose fibres. Each strand root is barycentric on the rim,
    # so the fibres follow every fold rather than swimming through the paper.
    rng=np.random.default_rng(9143+len(boundary))
    slots=np.asarray(boundary)
    p=np.asarray([tuple(v.co) for v in ob.data.vertices])
    d=np.linalg.norm(p[slots[1:]]-p[slots[:-1]],axis=1)
    if d.sum()<.005:return
    picks=rng.choice(len(d),amount,p=d/d.sum())
    start=slots[picks];end=slots[picks+1]
    u=rng.uniform(.01,.99,(amount,1))
    r=rng.normal(size=(amount,3));r/=np.linalg.norm(r,axis=1,keepdims=True)
    norm=rng.normal(size=(amount,3));norm/=np.linalg.norm(norm,axis=1,keepdims=True)
    dr=r*rng.uniform(.0016,.0103,(amount,1))
    rw=norm*rng.uniform(.00029,.00074,(amount,1))
    def layout(verts):
        base=verts[start]*(1-u)+verts[end]*u
        return np.stack([base+rw,base-rw,base+dr],axis=1).reshape((-1,3))
    faces=np.arange(3*amount).reshape((-1,3)).tolist()
    v=layout(p)
    f=mesh('Cotton / edge nap',v.tolist(),faces,'crease' if transmute else board,ob.parent)
    f.location=ob.location;f.rotation_euler=ob.rotation_euler
    f.visible_shadow=False
    if ob.data.shape_keys:
        keys=ob.data.shape_keys
        for key in list(keys.key_blocks)[1:]:
            pos=np.empty(len(p)*3,dtype=np.float32);key.data.foreach_get('co',pos)
            if not f.data.shape_keys:f.shape_key_add(name='Locked')
            target=f.shape_key_add(name=key.name,from_mix=False)
            target.data.foreach_set('co',layout(pos.reshape((-1,3))).astype(np.float32).reshape(-1))
            target.slider_min=key.slider_min;target.slider_max=key.slider_max
        for key in list(keys.key_blocks)[1:]:
            f.data.shape_keys.key_blocks[key.name].relative_key=f.data.shape_keys.key_blocks[key.relative_key.name]
        if f.data.shape_keys and keys.animation_data:
            anim=f.data.shape_keys.animation_data_create()
            anim.action=keys.animation_data.action
            anim.action_slot=keys.animation_data.action_slot
    show(f,first,last)
    return f
def spin_group(name,z,t0,t1,axis=(1,1,1),par=None):
    e=link(name,None,par if par else car,(0,0,z))
    appear(e,t0,t1,axis);return e
def read_edge(source,ids):
    keys=source.data.shape_keys
    blocks=keys.key_blocks
    fc=keys.animation_data.action.layers[0].strips[0].channelbag(keys.animation_data.action_slot).fcurves
    lookup={c.data_path:c for c in fc}
    basis=np.array([list(blocks[0].data[i].co) for i in ids])
    sampled=[]
    for k in list(blocks)[1:]:
        delta=np.array([list(k.data[i].co-k.relative_key.data[i].co) for i in ids])
        sampled.append((lookup[k.path_from_id('value')],delta))
    def at(f):
        v=basis.copy()
        for c,delta in sampled:
            q=c.evaluate(f)
            if abs(q)>1e-7:v+=q*delta
        return v
    return at
def paper():
    global paper_stock
    collection('01   •   Sheet 01  /  one continuous folded net')
    # Each cross-section is a sequence of scored parallel returns. Stations
    # converge at the shoulder, nose and wheel hubs. Both sides share the spine.
    # X datum, shoulder breadth, crown of the crease, wing tip fold.
    stations=[
        (-3.25,.06,.002,0),(-2.92,.066,.002,0),(-2.68,.077,.017,0),(-2.49,.084,.122,0),
        (-2.15,.119,.199,.02),(-1.913,.14,.249,.104),(-1.64,.175,.39,.245),
        (-1.257,.219,.481,.108),(-.867,.28,.507,.354),(-.571,.362,.494,.624),
        (-.381,.481,.447,.623),(-.052,.513,.424,.637),(.345,.52,.508,.404),
        (.801,.419,.39,.521),(1.285,.316,.313,.109),(1.589,.235,.233,.224),
        (1.866,.17,.275,.441),(2.192,.112,.197,.119),(2.487,.111,.051,.062),
        (2.827,.081,.006,0),(3.25,.073,.003,0)]
    folds=[0,.117,.221,.346,.523,.784,1.07,1.342,1.641,2]
    # On the leading edge the two lips of the return meet at one
    # crease. Widen the outer panel by reclaiming the stock as far as
    # the nose attachment, then taper back to the axle spacing.
    front=[0,.108,.208,.307,.425,.425,.946,1.331,1.647,2]
    def layout(i):
        return [lerp(v,w,ease(4.7,8,i)) for v,w in zip(front,folds)]
    # The final shape of *this* sheet is the paper car. Station coordinates
    # are the spine, cockpit rail, valley, free lip, shoulder and keel.
    # A common row joins neighbouring panels without a single free seam.
    final_rows=[
      (-2.29,.143,.073,.099,.573,.102,.819,.09),
      (-2.46,.155,.065,.11,.607,.141,.894,.085),
      (-2.622,.199,.052,.146,.535,.098,.879,.078),
      (-2.47,.321,.117,.16,.258,.131,.534,.098),
      (-2.15,.385,.119,.224,.158,.216,.127,.146),
      (-1.913,.478,.151,.295,.151,.284,.141,.249),
      (-1.64,.59,.18,.364,.198,.318,.192,.228),
      (-1.257,.638,.22,.361,.235,.239,.202,.171),
      (-.864,.678,.286,.47,.344,.312,.418,.201),
      (-.572,.647,.293,.512,.552,.531,.685,.455),
      (-.372,.55,.232,.563,.572,.651,.793,.516),
      (-.04,.624,.232,.568,.576,.602,.838,.462),
      (.345,1.002,.202,.593,.547,.581,.856,.433),
      (.801,.889,.192,.501,.449,.536,.71,.389),
      (1.285,.694,.156,.458,.325,.411,.533,.311),
      (1.589,.56,.132,.387,.261,.354,.402,.243),
      (1.866,.462,.133,.33,.192,.323,.246,.237),
      (2.11,.417,.114,.323,.163,.307,.293,.201),
      (2.263,.351,.085,.271,.195,.25,.401,.192),
      (2.116,.329,.103,.249,.177,.219,.437,.177),
      (1.866,.276,.086,.205,.152,.194,.35,.145)]
    def shell(i,j,time,side):
        x,high,w,ledge,wing,peak,lip,outer=final_rows[i]
        mid=9<=i<=15
        tip=i<4
        if i<9:
            row=[(0,high),(w*.796,high*.724+.191*ledge),(w,.69*high+.31*ledge),
                 (w*.816,ledge),(w*.521,ledge-.023),(wing,peak),
                 (lip,outer),(lip*.761,outer*.88),(.428*lip,outer*.92),(.18*lip,.78*outer)]
        elif i<16:
            tub=(high+ledge)*.5 if i>11 else ledge+.031
            row=[(0,high),(w*.473,tub+.071*(i==12)),(w,ledge),
                 (w+.049,ledge+.05),(.326 if i<14 else .213,ledge-.167),
                 (wing,peak+.054*(i in (10,13))),(lip,outer+.053),(lip*.891,outer-.133),
                 (lip*.657,max(.124,outer-.233)),(lip*.319,.106)]
        else:
            row=[(0,high),(.47*w,high*.95),(w,ledge+.047),
                 (w*.937,ledge),(wing*.876,peak-.035),(wing,peak),
                 (lip,outer),(lip*.947,outer-.062),(lip*.633,.129),(.153*lip,.125)]
        y,z=row[j]
        if mid:
            if j in [3,5]:x+=[0,.028,-.082,.013,.061,-.014,.022][i-9]
            if j==5:x-=.063*(i in (9,10))
            if j==6 and i==11:x+=.041
        front=1-ease(-1.238,-.566,x)
        # Sequenced hinge, squeeze and overshoot. The centre folds first,
        # carrying the printed shoulders in and finally trapping the returns.
        start=lerp(1.182+.691*x,-1.378,front)
        if j<=2:
            foldtime=start
            duration=lerp(2.584,2.346,front)
        else:
            foldtime=lerp(1.315+.537*x+.353*(j-2),.144+.437*(j-3),front)
            if i in (5,6,7,15,16,17) and j>=6:foldtime=lerp(4.236,5.895,int(i>9))+.107*(j-6)
            duration=1.696 if j>=4 else 2.452
        if i<=3 and j>=3:foldtime=.331+.165*(j-3)
        if i<=1:foldtime=.583+.052*j;duration=1.084
        if i>=18 and j>=5:foldtime=6.159+.226*(j-5)
        u=(time-foldtime-.077*side*(j>0))/duration
        q=ease(0,1,u)
        wave=sin(q*pi)
        if j in (5,6) and mid:
            z+=wave*.172
            y+=wave*.12
        if j in (1,2,3) and i<=8:z+=wave*.041
        if j<=2 and 3<=i<=9:
            # Ridge peels off the board, then settles against its locking flap.
            z+=wave*.064*ease(-2.531,-1.051,x)
        if i<3 and j<=3:z=max(.071,z-.028)
        if i in (10,11,12,13) and j==7:x-=.036
        if i in (10,11,12,13) and j==6:x+=.017
        if i in (4,5,6,7,8) and j in (6,7,8):
            z+=wave*.142
        return x,y,z,q
    def waterbomb(i,j,side,time,p):
        """A pair of square reverse folds between two rectilinear axle leaves.
        On the long margins all positions are set by the same score angles.
        Each diagonal is a straight segment from an apex to the next corner.
        """
        if time<1.35 or time>7.49:return p
        x0=stations[i][0]
        phase=time-.051*side
        seat=ease(1.54,2.753,phase)
        late=ease(-.54,.789,x0)
        release=ease(5.214+late*1.22,6.215+late*1.21,phase)
        lock=seat*(1-release)
        if not lock:return p
        # From the centre ridge out to its two returns, collapse along
        # rulers aimed at six shared vertices. Keep long runs truly planar.
        if j<=6:
            if i<=7 and j<5:return p
            if j==5 and i<=7:return p
            stations_x=[-2.774,-2.586,-2.367,-2.16,-2.043,-1.911,-1.64,-1.124,
                        -.506,-.196,.115,.426,.736,1.102,1.391,1.63,1.87,2.193,2.521,2.764,3.004]
            # x, dorsal height, rib width, root of valley, inner and outer folds
            ridges=[
                (-1.257,.638,.22,.311,.181,.398,.079,.541,.028),
                (-.867,.701,.257,.35,.196,.442,.077,.658,.043),
                (-.571,.662,.288,.423,.198,.634,.594,.852,.546),
                (-.052,.59,.239,.401,.238,.63,.609,.939,.519),
                (.345,.854,.172,.341,.273,.603,.584,.882,.478),
                (1.285,.665,.119,.252,.139,.39,.368,.613,.331),
                (1.866,.417,.074,.203,.106,.265,.172,.352,.129),
                (2.487,.157,.056,.152,.078,.235,.113,.417,.059),
                (3.25,.038,.037,.104,.06,.253,.036,.446,.025)]
            v=ridges[0]
            for l,r in zip(ridges,ridges[1:]):
                if l[0]<=x0<=r[0]:
                    v=[lerp(c,d,(x0-l[0])/(r[0]-l[0])) for c,d in zip(l,r)]
                    break
            _,z,rail,root,floor,rib,h1,rim,h2=v
            x=x0
            if j==0:y=0
            elif j==1:y=rail*.81;z=z-.055
            elif j==2:y=rail;z=.886*z
            elif j==3:y=rail+.049;z=.483*z+.202*floor
            elif j==4:y=root;z=floor
            elif j==5:y=rib;z=h1
            else:y=rim;z=h2
            if i<8:
                x=stations_x[i];y=.524;z=.012
            if i>=17:
                d=max(0,x-2.193)
                ang=2.967*ease(5.299,6.66,phase)
                x-=d*(1-cos(ang));z+=d*sin(ang)
            # A longitudinal valley grows into a shoulder, then the entire
            # ridge returns over-centre around the line at its foot.
            q=clamp(1-abs(x0-.022)/1.408) if i>=9 else 0
            if j>=5:
                width=y-root;height=z-floor
                angle=.616*sin(pi*ease(2.75,4.318,phase))*q
                y=root+width*cos(angle)-height*sin(angle)
                z=floor+width*sin(angle)+height*cos(angle)
            if j<=2 and i<=8:lock*=.522
            if i>7 and j<6:
                wave=ease(2.827,4.312,phase-.28*x0)
                z=lerp(.713*z,z,wave)
                if j in (0,1,2):z+=.031*wave
            z=max(z,.013)
        else:
            x=[-2.774,-2.586,-2.367,-2.16,-2.043,-1.911,-1.64,-1.124,
               -.506,-.196,.115,.426,.736,1.102,1.391,1.63,1.87,2.193,2.521,2.764,3.004][i]
            # The two long gutters break simultaneously along the rule.
            # Keep the outer printed edge planted until the second hinge
            # passes through level, exposing the folded return underneath.
            lag=ease(-.506,.736,x)
            t0=5.469+1.39*lag+.31*(side==1)
            move=ease(t0-.805,t0-.023,time)
            fold=ease(3.085,4.422,phase)
            lean=ease(3.128,4.325,phase)*.763
            root=lerp(1.144-.205*lag,1.151-.096*lag,fold)
            radius=lerp(.383+.104*lag,.386+.087*lag,fold)
            radius=lerp(radius,.301+.068*lag,move)
            theta=lerp(lean,pi-.045,move)
            phi=lerp(-lean,pi+.04,ease(t0-.776,t0-.026,time))
            y=root
            z=.014
            if j>=8:
                y+=radius*cos(theta)
                z+=radius*sin(theta)
            if j==9:
                y+=radius*cos(phi)
                z+=radius*sin(phi)
                # Reverse the small triangular end over the inside face.
                corner=max(0,abs(x-.115)-2.646)
                tip=pi*ease(t0-.624,t0-.114,time)
                d=.5*corner*(1-cos(tip))
                x-=math.copysign(d,x-.115)
                y-=d*cos(phi)-.7071*corner*sin(tip)*sin(phi)
                z-=d*sin(phi)+.7071*corner*sin(tip)*cos(phi)
            # Four diamond folds pick up the margins, leaving a short
            # flat valley between axles. Each tip unfolds to a wheel belt.
            # The wheel belt takes its first shape from these same points.
            crest=ease(3.061,4.042,phase)*(1-ease(t0-.768,t0-.181,time))
            if j>=8 and crest>0:
                a=-1.64 if i<10 else 1.87
                along=abs(x-a)
                spread=clamp((1.114-along)/.884)
                spike=clamp((1.127-along)/1.127)
                outer=j==9
                gap=(.172+.402*spread if outer else -.046+.265*spread)
                if i in (9,10,11):gap-=.11 if outer else .102
                wy=root+gap
                wz=.017+(.156*spike if outer else .413*spike)
                wx=x-(x-a)*(.249 if outer else .124)*clamp(along/.768)
                if i in (9,10,11):
                    wx=x
                    wz+=.052*(i!=10)
                x=lerp(x,wx,crest);y=lerp(y,wy,crest);z=lerp(z,wz,crest)
        return tuple(lerp(old,target,lock) for old,target in zip(p,(x,y,z)))
    # A Jacobi pass shares the displacement of each overextended crease
    # between its two endpoints. Hold the registration marks, outer edge
    # and hero ridge more firmly than the tucked flaps. The return on
    # either side of the nose is an open boundary below the wing.
    ncols=19
    pattern=np.array([(x,y) for i,(x,*_) in enumerate(stations) for y in [-k for k in layout(i)[:0:-1]]+layout(i)],float)
    grid=np.arange(len(pattern)).reshape(-1,ncols)
    station=(grid.flatten()//ncols)
    band=abs(grid.flatten()%ncols-9)
    segments=np.array([(n,n+d) for n in range(len(pattern)) for d in (1,ncols)
                       if n+d<len(pattern) and (d>1 or n%19<18)
                       and not(d==1 and n//19<6 and n%19 in (4,13))],int)
    u0,u1=segments.T
    limit=np.linalg.norm(pattern[u0]-pattern[u1],axis=1)
    # A second pass includes the two diagonals
    # of each panel so a sharp rotating flap cannot shear like a cloth
    # quad. The small step toward the keyed pose at each iteration keeps
    # the distinct mountain and valley folds on the correct side.
    spans=set(map(tuple,segments.tolist()))
    for i in range(20):
        for k in range(18):
            if i<6 and k in (4,13):continue
            a=19*i+k
            spans.update([(a,a+20),(a+1,a+19)])
    ll,rr=np.array(sorted(spans)).T
    relaxed=np.linalg.norm(pattern[ll]-pattern[rr],axis=1)
    def constrain(verts,t):
        start=verts.copy()
        mov=np.array([.214,.625,.489,.7,.914,.936,.524,.815,.692,.32])[band]
        mov[(station<=2)&(band<=4)]=.124
        mov[(station<=7)&(band==5)]=.124
        close=1-ease(4.727,5.727,t)
        welded=(station<=6)&(band==5)
        lead=(station==0)&(band>=5)
        if close:
            target=start[welded].copy()
            target[:,1]=np.sign(pattern[welded,1])*.0001
            target[:,2]=.0091
            start[welded]=lerp(start[welded],target,close)
            verts[welded]=start[welded]
            start[lead,0]=verts[lead,0]=lerp(start[lead,0],start[lead,0].mean(),close)
        mov[(station<8)&(band==7)]=.191
        mov[(station>=8)&(station<=12)&(band==5)]=.319
        mov[(station>=9)&(station<=13)&(band==6)]=.254
        # A pressed leading edge should not soften to accommodate the
        # folds beneath it. Allow the hidden layers to slide more freely.
        lock=1-ease(5.27,6.454,t)
        mov[(station==9)&(band==6)]*=1-.947*lock
        mov[(station==12)&(band==5)]*=1-.949*lock
        mov[(station>9)&(station<14)&(band==6)]*=1-.853*lock
        mov[(station==8)&(band==5)]*=1-.768*lock
        mov[(station==6)&(band==8)]*=1-.661*lock
        mov[(station==16)&(band==8)]*=1-.624*lock
        mov*=.937
        signs=np.sign(pattern[:,1])
        W=(mov[ll]+mov[rr])[:,None]
        compliance=.00043/(.056+mov)
        # A sequence of opposing mountain and valley creases draws each
        # front corner into a fan, printed margin foremost. The middle
        # pleat is highest at the axle. Width vanishes into height until
        # the free ends are tucked against the underside of the nose.
        for side in (-1,1):
            phase=t-.113*(side==1)
            lift=ease(4.789,5.165,phase)
            tip=ease(5.114,5.469,phase)
            gather=ease(5.313,5.922,phase)
            press=lift*(1-ease(5.983,6.424,phase))
            if not press:continue
            start_width=np.array([.014,.409,.809,1.019,1.231])
            width=lerp(lerp(start_width,np.array([.028,.348,.617,.754,.947]),tip),
                       np.array([.07,.159,.242,.297,.371]),gather)
            heights=lerp(np.array([.012,.148,.02,.304,.028]),
                         np.array([.172,.301,.192,.278,.132]),gather)
            for i in range(10):
                peak=ease(2,6,i)
                scale=.059+.941*peak
                shoulder=ease(7,9,i)
                sail=ease(4,7,i)
                px=[-2.728,-2.549,-2.388,-2.24,-2.075,-1.919,-1.64,-1.267,-.871,-.51][i]
                for k in range(5,10):
                    v=19*i+9+side*k
                    # At the inner shoulder, turn over the same hinge as
                    # the lower sill, leaving the outer corner below it.
                    y=lerp(width[k-5], [.53,.815,.792,.712,.547][k-5],shoulder)
                    z=lerp(.01+scale*heights[k-5],[.372,.445,.239,.078,.028][k-5],shoulder)
                    dx=(k-6)*(.013*sail-.014*(1-sail))+.012*abs(k-7)*gather
                    dst=np.array([px+dx,side*y,z])
                    mix=press if i<9 else press*.743
                    verts[v]=start[v]=lerp(verts[v],dst,mix)
        # An inverted pleat pulls both sills inward. The fore and aft
        # ends of the margin stay wide at the axles. The triangular tips
        # turn under the shoulders before the tyres are released.
        for side in [-1,1]:
            p=t-.057*side
            turn=ease(2.987,4.479,p)*(1-ease(5.098,6.48,p))
            if not turn:continue
            for i in range(7,16):
                span=[0,.022,.68,1,1,.978,.823,.467,0][i-7]
                if not span:continue
                x=[-1.183,-.798,-.498,-.264,.071,.44,.821,1.266,1.573][i-7]
                angle=2.439*turn
                a0=.692+.267*cos(angle)
                for k in (7,8,9):
                    pt=19*i+side*k+9
                    yy=[.787,.807+.246*cos(angle),a0+.041*cos(angle)][k-7]
                    zz=[.191,.086-.057*sin(angle),.014][k-7]
                    tip=np.array([x+(.032*(k-7) if i<10 else -.016*(k-7)),side*yy,zz])
                    mix=ease(.249,.811,span)*ease(0,.819,turn)
                    verts[pt]=start[pt]=lerp(verts[pt],tip,mix)
        # Four dart folds anchored on the printed axles. Two straight
        # ridges, one valley. The oblique segment at the point is the
        # common boundary of the inverting triangles, not a curved spline.
        for side in (-1,1):
            time=t-.073*side
            cock=ease(2.861,3.86,time)
            pitch=ease(2.096,3.431,time)
            for i in range(7,16):
                leading=ease(7,9,i)
                width=1-ease(12,15,i)
                scale=leading*width
                up=1-ease(5.317+.234*(i-9),6.338+.21*(i-9),time)
                early=1-ease(.022,2.336,time)
                amount=scale*up
                if amount<=0:continue
                # A reverse fold forms the flat leading face. The lower
                # edge turns back behind the brow of the air intake.
                x=stations[i][0]
                vx=1-ease(9,14,i)
                roof=.631-.272*(x+.53)+.047*pitch
                bottom=.249-.094*(x+.53)
                bx=x-.114*vx
                wide=1.003-.209*pitch
                section=[
                   (x,.269,.234+.152*pitch),
                   (bx-.008,.348,.082+.117*pitch),
                   (bx-.056,wide-.218,roof-.067),
                   (bx-.098,wide,roof),
                   (bx-.006,wide-.099,bottom+.116*early),
                   (x+.031,wide+.261*early-.087*pitch,.069+.011*early),
                   (x+.021,wide+.684*early-.177*pitch,.011)]
                for k in range(3,10):
                    a=19*i+9+k*side
                    target=np.array(section[k-3])
                    target[1]*=side
                    gain=amount*(.799 if k<7 else .83*early)
                    if k==4:gain*=.612
                    start[a]=verts[a]=lerp(start[a],target,gain)
            for rear in (False,True):
                release=1-ease(4.643+1.39*rear,5.162+1.39*rear,t-.166*(side>0))
                fold=cock*release
                if not fold:continue
                centre=16 if rear else 6
                apex=1.868 if rear else -1.64
                for i in range(centre-3,centre+4):
                    x=stations[i][0]
                    d=x-apex
                    h=clamp(1-abs(d)/(.756 if d<0 else .814))
                    # The front and back tips run straight into a single apex.
                    for k in (6,7,8,9):
                        idx=19*i+9+k*side
                        ax=apex+d*(.871 if k<8 else .76)
                        y=[.546,.808+.1*h,1.225-.058*h,1.51-.188*h][k-6]
                        z=[.017,.027,.023+.462*h,.021+.216*h][k-6]
                        val=np.array([ax+(k-7)*d*.049,y*side,z])
                        amt=fold*(.992 if k>6 else .892)*min(1,h*2.768)
                        if i<5 and not rear:amt*=.384
                        start[idx]=verts[idx]=lerp(start[idx],val,amt)
        for iteration in range(424):
            edge=verts[rr]-verts[ll]
            dist=np.sqrt(np.einsum('ij,ij->i',edge,edge))
            d=np.maximum(0,1-1.019*relaxed/np.maximum(dist,1e-9))
            corrections=(d[:,None]*edge)/W
            shift=np.stack([np.bincount(ll,e,minlength=len(mov))-np.bincount(rr,e,minlength=len(mov)) for e in corrections.T],axis=-1)
            verts+=.281*mov[:,None]*shift+compliance[:,None]*(start-verts)
            verts[:,2]=np.maximum(verts[:,2],.0064)
            verts[:,1]=signs*np.maximum(verts[:,1]*signs,.0002)
            if close:
                verts[welded,1:]=lerp(verts[welded,1:],start[welded,1:],close)
                verts[lead,0]=lerp(verts[lead,0],start[lead,0],close)
        # The rear corrugations are pinched progressively closer together
        # along the axle. A common sequence of transverse fold stations
        # keeps each leaf outside the volume of the preceding leaf.
        for r,base_x in zip([17,18,19,20],[2.077,2.146,2.208,2.266]):
            a=19*r
            for j in range(-9,10):
                b=a+j+9
                q=ease(5.929+.683*ease(3,8,abs(j)),6.393+1.381*ease(3,8,abs(j)),t)
                verts[b,0]=lerp(verts[b,0],base_x,q)
        # Fold the storm flaps over hard dies. Each run between stations
        # is ruled, with only a single diagonal shoulder crease. The
        # overhang comes from reversing the next leaf under this ridge.
        for side in (-1,1):
            time=t-.081*side
            flare=1-ease(.417,2.602,time)
            lock=ease(2.695,3.806,time)
            seat=1-ease(5.088,6.348,time)
            punch=(flare+lock)*seat
            if punch<=0:continue
            for i in range(8,16):
                x=stations[i][0]
                section=clamp((x+.571)/1.856)
                s=ease(7,9,i)*(1-ease(13,15,i))
                lead=1-section
                y=.851-.23*section+.177*flare
                z=.694-.377*section-.112*flare
                if i==8:z=.191
                bx=x-.16*lead
                # The top of the pod is a folded straight-edge. A tuck
                # diving back below it casts a thin shadow on the next leaf.
                arc=[
                    (x-.081*lead,.315-.049*section,.254-.119*section),
                    (x-.092*lead,.39-.087*section,.221-.099*section),
                    (x-.136*lead,y-.226,z-.032),
                    (bx,y,z),
                    (bx+.07,y-.126+.018*flare,z-.21+.096*section),
                    (x-.012,y-.177+.438*flare,.127-.026*section),
                    (x+.044,y-.262+.956*flare,.021)]
                for k in range(3,10):
                    idx=19*i+9+k*side
                    q=np.array(arc[k-3])
                    q[1]*=side
                    gain=.982*punch*s*(1 if i>8 else 1-ease(4.8,5.298,t))
                    if k==3:gain*=.61
                    if k==4:gain*=.72
                    if k==9 and not lock:gain*=.916
                    verts[idx]=lerp(verts[idx],q,gain)
            for i in range(3,9):
                x=stations[i][0]
                h=clamp((x+2.49)/1.623)
                rise=.244+.42*h
                half=.083+.093*h
                front=[(x,0,rise),(x+.014,side*half*.621,rise-.014),
                       (x+.032,side*half,rise-.037),(x+.02,side*half*.992,rise-.178)]
                for k,p in enumerate(front):
                    idx=19*i+9+side*k
                    gain=.905*ease(2,4,i)*punch
                    verts[idx]=lerp(verts[idx],np.array(p),gain)
        # The downwash shoulder is formed around a reversing wedge.
        # Project the leading corner over the undercut. The two pins
        # behind it share a ruled plane down to the exit at station 13.
        for side in (-1,1):
            phase=t-.057*side
            initial=1-ease(.523,2.461,phase)
            middle=ease(2.661,3.998,phase)
            depth=(initial+middle)*(1-ease(4.916,5.563,phase))
            if depth<=0:continue
            for i in range(8,15):
                u=(stations[i][0]+.571)/1.856
                wing=clamp(1-u)
                wall=clamp(1-abs(i-10.5)/3.2)
                base_x=stations[i][0]-.185*wing
                width=.665+.211*wing+.077*initial
                roof=.253+.387*wing-.042*initial
                # Span of the corner turn and its folded lip.
                if i==8:
                    base_x=-.949
                    roof=.292
                    width=.642
                for k in (5,6,7,8,9):
                    idx=19*i+9+side*k
                    xyz=np.array([
                        (base_x-.011,width-.228,roof-.009),
                        (base_x-.096*wing,width,roof),
                        (base_x+.078*wing,width-.123,roof-.148),
                        (base_x+.092*wing,width-.212+.381*initial,.086),
                        (base_x+.138*wing,width-.19+.773*initial,.023)][k-5])
                    xyz[1]*=side
                    influence=min(1,.532+wall*1.211)
                    if i==8:influence=.917
                    if k>6:influence*=.869
                    if k>7 and i==8:influence*=.283
                    verts[idx]=lerp(verts[idx],xyz,depth*influence)
        # Outside leaves travel as four rigid triangular panels. The
        # two points of each straight hinge remain on the cutting mat
        # until the folded title is opened onto the wheel spindle.
        for side in (-1,1):
            dt=t-.064*side
            for rear in (False,True):
                centre=16 if rear else 6
                t0=5.469+rear*1.39+.31*(side>0)
                pct=ease(1.992,2.968,dt)*(1-ease(4.185+1.338*rear,4.673+1.531*rear,t))
                if not pct: continue
                rotation=ease(2.63+rear*.255,4.773+rear*.428,dt)
                angle=.138+2.298*rotation
                for i in (range(13,21) if rear else range(9)):
                    ix=19*i+9
                    # A straight score across the shoulder, angled slightly
                    # toward the centre of the sheet at the inboard corner.
                    x=[-2.811,-2.61,-2.399,-2.235,-2.074,-1.891,-1.64,-1.262,-.922,
                       -.571,-.381,-.052,.345,.853,1.232,1.569,1.87,2.149,2.363,2.599,2.811][i]
                    span=max(.0,1-abs(x-(1.87 if rear else -1.64))/.84)
                    h=.981+(.124 if rear else .182)*(1-ease(2.443,3.977,dt))
                    h+=.118*span
                    w=.298+.063*(1-rotation)
                    tip=angle*(.235+.765*span)
                    y=[.557,h-.284,h,h+w*cos(tip)]
                    z=[.011,.014,.016,.016+w*sin(tip)]
                    if not rear and i<=4:
                        h=.992+.121*(1-rotation)
                        y=[.519,.747,h,h+w*cos(tip)]
                        z=[.009,.011,.012,.013+.079*(i/4)*sin(tip)]
                    gain=(ease(12,15,i) if rear else 1-ease(7,9,i))
                    for k in range(6,10):
                        idx=ix+side*k
                        fold=np.array([x,side*y[k-6],z[k-6]])
                        verts[idx]=lerp(verts[idx],fold,gain*pct*(.827 if k==6 else 1))
            # Drive down the cockpit floor and raise its two converging
            # turned hems, leaving the surrounding valley visible above it.
            seat=ease(1.858,2.912,dt)*(1-ease(4.901,5.757,dt))
            for i in (9,10,11,12):
                for k in range(4):
                    idx=19*i+9+side*k
                    w=[.177,.189,.202,.195][i-9]
                    x=stations[i][0]
                    z=[.402,.287,.269,.527][i-9] if k==0 else [.574,.622,.638,.751][i-9]-.091*(k-1)
                    p=np.array([x,side*[0,w*.737,w,w+.034][k],z])
                    verts[idx]=lerp(verts[idx],p,seat*(.953 if k else .664))
        if t<6.348:
            fixed=verts.copy()
            # Stay pins hold the two edges of the projecting lip. The
            # scored ridge takes a little load, the reverse face much more.
            mobility=np.array([.25,.62,.421,.96,1.,.611,.24,.751,.938,.97])[band]
            mobility[(station<8)&(band>=5)]=.75
            mobility[(station==9)&(band==6)]=.021
            mobility[(station==12)&(band==6)]=.06
            mobility[(station<8)&(band<=2)]=.193
            mobility[(station<8)&(band==5)]=.126
            mobility[(station<8)&(band>=7)]=.283
            wind=mobility[:,None]
            weight=wind[ll]+wind[rr]
            for _ in range(125):
                edge=verts[rr]-verts[ll]
                length=np.sqrt(np.einsum('ij,ij->i',edge,edge))
                d=np.maximum(0,1-1.054*relaxed/np.maximum(length,1e-9))
                separation=(d[:,None]*edge)/weight
                impulse=np.stack([np.bincount(ll,e,minlength=len(mov))-np.bincount(rr,e,minlength=len(mov)) for e in separation.T],axis=-1)
                verts+=.274*wind*impulse+.0021/(.21+wind)*(fixed-verts)
                verts[:,2]=np.maximum(verts[:,2],.0064)
                verts[:,1]=signs*np.maximum(verts[:,1]*signs,.0002)
                if close:
                    verts[welded,1:]=lerp(verts[welded,1:],fixed[welded,1:],close)
        # Four stopped reverse folds. In the open portion of each arc
        # the two outer panels rotate together about a common straight
        # score. The stock narrows to a point at either end of that score.
        for side in (-1,1):
            dt=t-.097*side
            primary=ease(1.873,2.95,dt)
            receipt=1-ease(4.212,4.688,t)
            if not primary*receipt:continue
            # Rim cross-sections at the front wheel, waist and rear wheel.
            # Each is measured off the same axle and marked on the plan.
            xaxis=[-2.722,-2.571,-2.414,-2.254,-2.032,-1.862,-1.654,-1.366,-1.045,
                   -.781,-.59,-.234,.158,.699,1.16,1.405,1.673,1.971,2.222,2.483,2.805]
            for i in list(range(9))+list(range(13,21)):
                rear=i>=13
                theta=.039+1.619*ease(2.513+.217*rear,4.647+.427*rear,dt)
                d=[.018,.017,.014,.012,.022,.224,.461,.265,.049,0,0,0,0,.033,.142,.369,.552,.42,.291,.15,.015][i]
                base=[.805,.814,.822,.831,.838,.838,.838,.838,.838,
                      .652,.621,.599,.584,.674,.781,.781,.781,.781,.781,.781,.781][i]
                idx=19*i+9
                for k in range(7,10):
                    # A very small ramp at either end leaves a paper thickness
                    # between the opposing faces when the panels come to rest.
                    q=idx+side*k
                    v=[0,.463,1][k-7]
                    offset=(1-ease(.02,.334,d))*.147
                    point=np.array((xaxis[i],side*(base+(d*cos(theta)+offset)*v),
                                    .019+(.003+d*sin(theta))*v))
                    verts[q]=lerp(verts[q],point,primary*receipt)
            for i in [8,13]:
                for k in [7,8,9]:
                    idx=19*i+9+side*k
                    yy=[.743,.825,.887][k-7] if i==8 else [.618,.69,.776][k-7]
                    zz=[.213,.091,.062][k-7] if i==8 else [.153,.083,.041][k-7]
                    x=xaxis[i]+.061*(i==8)
                    verts[idx]=lerp(verts[idx],np.array([x,yy*side,zz]),primary*receipt)
            # Rake the intake in one sharp plane. Inverted leaves continue
            # under the leading edge, as far as the spine where they tuck.
            gain=ease(2.072,3.648,dt)*receipt
            for i in range(9,15):
                v=clamp((stations[i][0]+.571)/1.856)
                x=-.806+1.906*v
                y=.873-.226*v
                z=.643-.421*v
                for k in range(5,10):
                    idx=19*i+9+side*k
                    xx,yy,zz=[
                        (x+.121,y-.217,z-.028),
                        (x,y,z),
                        (x+.088,y-.144,z-.122),
                        (x+.149,y-.265,.196-.154*v),
                        (x+.205,y-.383,.026)][k-5]
                    span=1-ease(12,13,i)
                    verts[idx]=lerp(verts[idx],np.array([xx,side*yy,zz]),gain*span)

        # Before the two wheel darts lift, hold the title-block border
        # straight, as on a draughtsman's square. There are only two
        # corners on each side. The outer score folds on a line joining
        # them, so the ink rule still reads as a single piece of paper.
        gauge=ease(1.348,2.368,t)*(1-ease(2.803,3.603,t))
        if gauge:
            stations_x=[-2.709,-2.519,-2.331,-2.159,-1.971,-1.758,-1.512,
                        -1.18,-.849,-.61,-.43,-.113,.272,.703,1.166,1.433,
                        1.685,1.973,2.229,2.512,2.821]
            width=1.387+.198*(1-ease(1.406,2.464,t))
            for side in (-1,1):
                angle=ease(2.603,3.622,t-.116*side)*1.08
                for i in range(21):
                    x=stations_x[i]
                    h=clamp(1-abs(x+.18)/1.223)
                    for k in (7,8,9):
                        v=i*19+9+side*k
                        y=[width-.641+.038*h,width-.347,width-.347+.347*cos(angle)][k-7]
                        z=[.016+.316*h,.012+.11*h,.009+.347*sin(angle)][k-7]
                        if k==7 and i>15:y+=.086
                        ideal=np.array((x,side*y,z))
                        verts[v]=lerp(verts[v],ideal,gauge)
            # Each line on the outside of the intake is an uninterrupted
            # chord, with the cockpit return one plane lower.
            for side in (-1,1):
                for i in range(9,14):
                    v=(stations[i][0]+.571)/1.372
                    xx=-.664+1.355*v
                    for k,(y,z) in enumerate([
                        (0,.481+.183*v),(.091,.564+.121*v),(.174,.562+.079*v),
                        (.231,.465+.057*v),(.361,.348+.034*v),(.574,.517-.096*v),
                        (.824,.59-.184*v),(.903,.363-.098*v)]):
                        p=i*19+9+side*k
                        q=np.array([xx+(.083-.087*v)*(k<5),side*y,z])
                        verts[p]=lerp(verts[p],q,gauge)
        # Rigid table folds. The inverted U over the forward wall of
        # each sidepod is built from three rectangular leaves. A short
        # gusset between this wall and the tub forms the shadow channel.
        punch=ease(-1.143,-.199,t)*(1-ease(4.232,4.695,t))
        if punch:
            for side in (-1,1):
                dt=t-.087*side
                nose=.917-.351*ease(2.98,4.243,dt)
                for i in range(5,9):
                    x=stations[i][0]
                    h=[.241,.331,.409,.468,.651,.671][i-3]
                    w=[.081,.097,.113,.136,.158,.172][i-3]
                    hold=.016*(1-ease(.4,1.31,dt))
                    for k in range(4):
                        j=i*19+9+side*k
                        xx=x+.009*k
                        zz=h-[0,.029,.117,.231][k]+hold-.027*(i==6)
                        yy=side*w*[0,.749,1,.948][k]
                        verts[j]=lerp(verts[j],np.array((xx,yy,zz)),nose*punch*(.227 if i==6 else .912))
                # The forward shoulder grows from a diamond at the leading
                # corner. Its lower lip tucks back below the overhang first.
                lift=ease(1.226,2.516,dt)
                lock=ease(2.806,4.216,dt)
                tap=1-ease(0,1.727,dt)
                for i in range(8,15):
                    x=stations[i][0]
                    r=clamp((x+.571)/1.856)
                    kx=-.739+1.858*r
                    alpha=.936*sin(pi*ease(1.117,4.46,dt))+.165*tap
                    zy=.555-.204*r+.053*tap
                    yy=.579-.122*r+.032*tap
                    apex=zy+.266*sin(alpha)
                    lip=yy+.266*cos(alpha)
                    hx=kx-.045*(1-r)
                    # The wall leans underneath the overhang as the top
                    # closes. Its long edge stays straight on the real die.
                    facet=[(x,0,.443+.321*r),(x,.097,.556+.123*r),
                           (x,.193,.593+.084*r),(x-.021,.236,.487+.023*r),
                           (x-.044,yy-.141,zy-.224),
                           (kx,yy,zy),(hx,lip,apex),
                           (hx+.04,lip-.087,apex-.25),
                           (kx+.087,lip+.089,apex-.47)]
                    if i==8:
                        facet[4:]=[(-.875,.325,.303),(-.931,.476,.329),
                            (-.924,.677,.379),(-.9,.688,.203),(-.865,.913,.036)]
                    for k in range(4 if i==8 or i>=13 else 0,9):
                        idx=19*i+9+side*k
                        q=np.array(facet[k])
                        q[1]*=side
                        q[2]=max(.014,q[2])
                        amount=1-ease(12,15,i)
                        if k<=3:amount*=.856
                        if k>=7:amount*=.56+.436*lift
                        if k==8:amount*=.72*lift*(i>8)
                        verts[idx]=lerp(verts[idx],q,amount*punch)
        # Bend two straight marginal flaps into a paired Z return. The
        # oblique hinge is laid out in the flat. Rotate the outermost
        # vertex of each station around that same axis, so the free edge
        # still reads as a single, ruled strip even halfway through.
        jaws=ease(2.586,3.297,t)*(1-ease(4.243,4.693,t))
        if jaws:
            for side in (-1,1):
                dt=t-.073*side
                tilt=ease(3.097,4.56,dt)
                wall=ease(2.559,3.927,dt)
                # Flat shoulder, vertical intake, concave undercut.
                for i in range(8,15):
                    x=stations[i][0]
                    v=clamp((x+.571)/1.856)
                    top=.641-.206*v
                    y=.866-.133*v
                    hx=-.793+1.896*v
                    points=[
                        (hx+.128,.381,.377-.039*v),
                        (hx+.054,y-.26,top-.059),
                        (hx,y,top),
                        (hx+.089,y-.19,top-.163),
                        (hx+.136,y-.349,top-.38+.084*v),
                        (hx+.197,y-.433,.022)]
                    if i==8:
                        points=[(-.875,.309,.287),(-.93,.537,.344),(-.93,.797,.381),
                                (-.938,.728,.218),(-.964,.692,.112),(-.969,.76,.034)]
                    if i==14:
                        points=[(1.131,.353,.196),(1.079,.451,.316),(1.083,.703,.337),
                                (1.144,.639,.183),(1.184,.631,.08),(1.17,.792,.016)]
                    for j,(px,py,pz) in enumerate(points,4):
                        idx=i*19+9+side*j
                        dest=np.array([px,py*side,pz])
                        press=jaws*(.821+.179*wall)
                        if j>=7:press*=.539+.461*wall
                        verts[idx]=lerp(verts[idx],dest,press)
                for rear in (False,True):
                    direction=-1 if rear else 1
                    anchor=2.807 if rear else -2.726
                    r=.148+1.789*ease(3.076+.234*rear,4.443+.275*rear,dt)
                    for i in (range(15,21) if rear else range(8)):
                        ix=i*19+9
                        x=xaxis[i]
                        distance=direction*(x-anchor)
                        line=1.158-.213*distance
                        fold=(.146+.12*distance)*(ease(14.36,16.115,i) if rear else 1-.49*ease(6,7,i))
                        if not rear and i<5:
                            line=max(1.052,line)
                            fold=1.27-line
                        tilt=r*(ease(14.94,16.15,i) if rear else (ease(1,5,i)*.848+.152)*(1-.465*ease(6,7,i)))
                        reach=fold*(1-cos(tilt))
                        for j in [7,8,9]:
                            idx=ix+j*side
                            xx=x
                            yy=[max(.763,line-.266),line,line+fold-reach][j-7]
                            zz=.009+.003*(j-7)
                            if j==9:
                                xx-=direction*reach*.213
                                zz+=fold*sin(tilt)
                            target=np.array([xx,side*yy,zz])
                            verts[idx]=lerp(verts[idx],target,jaws)
        # Pin each mountain to a line on a folding die. The inner leg
        # forms a narrow valley beside the cockpit. A pair of rectangular
        # flats at the shoulder rotates on the long score in two beats.
        # Between beats the section can be read as three distinct planes.
        clampdown=ease(-1.22,-.16,t)*(1-ease(3.44,4.648,t))
        if clampdown:
            guideX=[-2.738,-2.524,-2.343,-2.173,-1.977,-1.761,-1.528,-1.153,-.829,
                    -.559,-.373,-.051,.342,.777,1.239,1.502,1.771,2.052,2.296,2.539,2.822]
            for side in (-1,1):
                dt=t-.091*side
                lift=ease(1.258,2.436,dt)
                hold=ease(2.518,3.661,dt)
                tilt=.623*(1-lift)+.013*lift
                for i in range(21):
                    x=guideX[i]
                    v=clamp((x+.559)/1.798)
                    h=clamp((x+1.153)/.594)*(1-ease(12.4,15.5,i))
                    top=.562-.181*v+.052*lift
                    px=x-.143*h*(1-v)
                    rail=.798-.121*v
                    bottom=rail-.173-.04*hold
                    profile=[
                        (x,0,.586+.133*v-.124*sin(1.47*pi*v)*lift),
                        (x,.075,.621+.066*v),
                        (x-.01,.137,.553+.046*v),
                        (x-.022,.166,.417+.059*v),
                        (x-.051,.251,.249+.056*v),
                        (px+.076,rail-.269,top-.123*sin(tilt)-.067),
                        (px,rail,top),
                        (px+.022,bottom,top-.225+.049*hold),
                        (px+.075,.729-.237*hold,.103+.094*hold),
                        (x,1.057-.584*hold,.011+.017*hold)]
                    for j,xyz in enumerate(profile):
                        if j<5 and (i<9 or i>13):continue
                        if j<=6 and i<8:continue
                        if i>14 and j==5:continue
                        if j<5:weight=.924*h
                        else:weight=h
                        if j==6 and i>14:
                            goal=np.array([x,.602,.031]);weight=.91*ease(14,18,i)*(1-.71*hold)
                        elif j>6:
                            tail=ease(13,18,i)
                            flat=[(x,.737+.065*tail,.019),(x,.995+.073*tail,.012),(x,1.315+.062*tail,.011)][j-7]
                            goal=lerp(np.array(flat),np.array(xyz),h)
                            weight=1-.931*hold*(1-h)
                        else:goal=np.array(xyz)
                        goal[1]*=side
                        ii=19*i+9+side*j
                        if j>=7:weight*=max(ease(1.581,2.36,t),ease(6,9,i))
                        verts[ii]=lerp(verts[ii],goal,weight*clampdown)
                    # At the back the diffuser blank stays flat on the
                    # board, leaving the rear score free to rotate later.
                    flatten=ease(13,17,i)*(1-ease(2.761,3.421,t))
                    if flatten:
                        for j in range(10):
                            ii=19*i+9+side*j
                            p=np.array((x,side*[0,.084,.171,.262,.363,.505,.658,.855,1.077,1.347][j],.01+.00041*(9-j)))
                            verts[ii]=lerp(verts[ii],p,flatten*clampdown)
        # Two book folds run along the title-block margin. The outside
        # rule swings as a single, straight edge. Its short end folds
        # first, opening a pair of large diagonals at the axle stations.
        book=ease(1.244,2.389,t)*(1-ease(3.597,4.627,t))
        if book:
            for side in (-1,1):
                dt=t-.147*side
                inner=ease(2.672,3.368,dt)
                under=ease(3.269,3.985,dt)
                for i in range(21):
                    x=guideX[i]
                    axle=ease(4,7,i)*(1-ease(15,18,i))
                    v=clamp((x+.559)/1.798)
                    taper=ease(7,9,i)*(1-ease(12,15,i))
                    foldtime=dt-.191*abs((x-.17)/2.68)
                    hinge=1.435*ease(2.138,2.922,foldtime)-.421*under
                    beta=-.929+.941*inner-.157*under
                    lip=np.array([x-.076*taper*(1-v),side*(.802-.037*v),.012+(.213-.037*v)*taper])
                    elbow=lip+np.array([.013,side*.287*cos(beta),.287*sin(beta)])*taper
                    elbow[1]+=side*.223*(1-taper)
                    elbow[2]=max(.010,elbow[2]+.096*inner*(1-taper))
                    foot=elbow+np.array([-.042*sin(hinge)*axle,side*.339*cos(hinge),.339*sin(hinge)])
                    for j,pt in enumerate([lip,elbow,foot],7):
                        idx=19*i+9+side*j
                        # The triangular relief at the two ends exhausts
                        # the crease without sweeping through the endplates.
                        power=book*lerp(1,.079,under)*lerp(.067,1,axle)
                        if j==7:power*=.871
                        if j==9 and i<=5:power*=.337
                        verts[idx]=lerp(verts[idx],pt,power)
        # Lift the dorsal fin from a diamond fold. Push the well down
        # at the two middle stations first. Its two edge rails stay level
        # as the triangular headrest turns upright behind the driver.
        well=ease(1.341,2.904,t)*(1-ease(4.561,6.204,t))
        if well:
            crown=ease(2.389,3.472,t)
            xs=[-.843,-.567,-.377,-.121,.249,.576,1.031,1.389,1.678]
            for i in range(8,17):
                r=i-8
                x=xs[r]
                ridge=[.659,.613,.467,.433,.688+.061*crown,.758+.177*crown,.647+.103*crown,.481,.289][r]
                line=[.597,.592,.546,.527,.677+.041*crown,.741+.102*crown,.636+.077*crown,.446,.26][r]
                width=[.179,.207,.223,.216,.187,.163,.136,.122,.118][r]
                bottom=[.271,.243,.223,.218,.244,.243+.054*crown,.193,.152,.105][r]
                wall=[.517,.547,.593,.608,.609,.657+.091*crown,.562,.385,.229][r]
                for side in [-1,1]:
                    cap=[(0,ridge),(.54*width,line),(width,wall),(width+.021,wall-.121),
                        (width+.068,bottom)]
                    for j,(y,z) in enumerate(cap):
                        idx=i*19+9+side*j
                        dest=np.array([x+(j>0)*.017*j,side*y,z])
                        power=well*(1-.579*(i==8))*(1-ease(14,17,i))
                        if j==4:power*=.24
                        verts[idx]=lerp(verts[idx],dest,power)
        # A short mountain, a long concave valley, and a reverse tuck
        # form the two outriggers as the stock is drawn in at the waist.
        shoulders=ease(1.428,2.346,t)*(1-ease(4.367,5.14,t))
        if shoulders:
            for side in (-1,1):
                dt=t-.134*side
                rotate=ease(2.263,3.399,dt)
                latch=ease(3.483,4.098,dt)
                shut=ease(3.457,4.514,dt)
                for i in range(8,16):
                    w=[.371,1,1,1,1,.87,.471,.041][i-8]
                    v=clamp((stations[i][0]+.571)/1.873)
                    x=-.612+1.795*v
                    angle=1.301-.463*rotate-.714*latch
                    hinge=.357+.127*rotate+.119*latch-.134*v
                    edgeY=.483-.047*v
                    tiltY=edgeY+.279*cos(angle)
                    tiltZ=hinge+.279*sin(angle)
                    faceY=tiltY+.265*cos(-.641-1.559*rotate)
                    faceZ=tiltZ+.265*sin(-.641-1.559*rotate)
                    for j,(dx,py,pz) in enumerate([
                            (.091,.26-.038*v,.218+.014*rotate-.031*v),
                            (-.007,edgeY,hinge),
                            (-.138*(1-v),tiltY,tiltZ),
                            (-.054,faceY,faceZ),
                            (.023,faceY+.131,faceZ-.244),
                            (.053,faceY+.423-.309*shut,max(.021,faceZ-.449))],4):
                        if i==8:dx-=.219
                        if i==15:dx+=.238
                        k=i*19+9+side*j
                        weight=w*shoulders
                        if j==8:weight*=.491+.441*shut
                        if j==9:weight*=.893*shut
                        if j==7:weight*=.837
                        verts[k]=lerp(verts[k],np.array([x+dx,side*py,max(pz,.011)]),weight)
        # A valley is scored from the nose to the tail. Then the two outer
        # leaves stand on their long edges, turn the print out and tuck
        # underneath the canopy, leaving a suspended lip over the intake.
        weight=ease(-1.215,-.117,t)*(1-ease(4.53,5.59,t))
        if weight:
            for side in [-1,1]:
                lag=t+.152*side
                advance=ease(.431,1.72,lag)
                gather=ease(1.129,2.51,lag)
                swing=ease(2.11,2.921,lag)
                flip=ease(2.752,3.654,lag)
                seat=ease(3.534,4.489,lag)
                pop=ease(3.155,3.998,lag)
                for i in range(6,21):
                    row=19*i+9
                    x=[-1.61,-1.269,-.931,-.676,-.506,-.198,.18,.609,1.058,
                       1.303,1.569,1.827,2.046,2.358,2.761][i-6]
                    # The two score lines meet in a pointed dart at each end.
                    q=max(0,min((x+1.269)/.763,(1.569-x)/1.389,1.))
                    f=clamp((x+.506)/.686)
                    v=clamp((x+.506)/1.115)
                    front=clamp((x+1.61)/.934)
                    slope=clamp((1.569-x)/1.389)
                    tail=clamp((1.569-x)/1.389)
                    shoulder=clamp((x+1.269)/.763)*(1-.119*f)*tail
                    # Gather the rear, then swing the whole triangular book
                    # outward about the two parallel scores at its base.
                    ox=x+.228*lerp(1,.24,q)*(1-gather)*ease(7,13,i)
                    high=(.018+.557*min(front**.46+.51*(1-front),tail))
                    high=lerp(high,.328+.34*front-.045*f+.159*pop*f,gather)
                    high*=lerp(1,.061+.939*slope,ease(12,16,i))
                    z2=max(.022,high-.067+.059*gather-.09*f*pop)
                    valley=max(.041,high-.327)
                    lip=.094+.134*front-.061*v
                    cap=[(0,high),(.087,high-.018),(.152+.033*front,z2),
                         (.162+.033*front,max(.033,z2-.121)),(lip,valley)]
                    # Construct each return from the width of the original
                    # sheet. The rise and over-centre snap are separate beats.
                    hinge=shoulder
                    ay=.219+.168*(1-hinge)
                    az=.017+.238*hinge+.072*hinge*gather
                    cap[4]=(ay,az)
                    ang1=(.927+.424*advance-.321*pop)*hinge
                    ang2=(1.352-.277*advance-1.001*pop)*hinge
                    ang3=(-1.271+.472*gather+1.619*swing-1.157*flip-1.755*seat)*hinge
                    ang4=(-1.172*hinge+.134*gather+1.203*swing+.723*flip-2.518*seat)
                    ang5=(-.629*hinge+.071*gather+1.41*swing+.997*flip-2.361*seat)
                    # Raise the front and rear corners on diagonal folds.
                    leaf=min(clamp((x+1.61)/.934),clamp((2.046-x)/1.437))
                    ang4=lerp(-.031,ang4,leaf)
                    ang5=lerp(-.016,ang5,leaf)
                    for angle,length in zip([ang1,ang2,ang3,ang4,ang5],[.256,.281,.269,.294,.352]):
                        ay+=length*cos(angle)
                        az=max(.008,az+length*sin(angle))
                        cap.append((ay,az))
                    # A pair of tall, straight leaves turn about the same
                    # baseline. The free corners collapse diagonally, while
                    # the center panel stays rigid between its end scores.
                    start=ease(1.24,2.396,lag)
                    angle=ease(2.241,3.226,lag)
                    gusset=ease(3.223,3.824,lag)
                    lock=ease(3.617,4.241,lag)
                    closing=ease(4.097,4.604,lag)
                    margin=min(clamp((x+1.61)/.934),clamp((2.046-x)/1.437))
                    flap=ease(5,7,i)*(1-ease(15,19,i))
                    if start and flap:
                        # Put the inner two scores over centre first. The
                        # border is the last surface to rotate around the lip.
                        line1=.123+.199*angle-.583*gusset-.919*lock-.981*closing
                        line2=.274+2.156*angle-.291*gusset-2.659*lock-1.277*closing
                        line3=.172+1.545*angle-.237*gusset-1.116*lock-.572*closing
                        narrow=.077*clamp((x+.676)/1.284)
                        tuck=ease(3.046,3.943,lag)
                        depth=.101+.2*min(front,tail)
                        panel=[(.225,depth),(.314+.125*tuck,.069+.407*tuck),(.593+.107*tuck-narrow,.078+.471*tuck)]
                        for a,h in zip((line1,line2,line3),(.265,.292,.35)):
                            yy,zz=panel[-1]
                            panel.append((yy+h*cos(a),max(.031,zz+h*sin(a))))
                        for j,(y,z) in enumerate(panel):
                            r=clamp((j-1)/4)
                            # The straight corner scores meet in two darts.
                            bend=.37*(1-margin)*r
                            y=lerp(y,.547+.821*r,bend)
                            z=lerp(z,.027,bend)
                            cap[4+j]=lerp(np.array(cap[4+j]),np.array([y,max(.009,z)]),start*flap)
                    for k,(y,z) in enumerate(cap):
                        if k==0 and side<0:continue
                        idx=row+side*k
                        if k<=3:
                            w=weight*ease(6,8,i)*(1-ease(13,17,i))
                            xx=x+(ox-x)*.35
                        else:
                            w=weight*ease(6,8,i)*(1-ease(14,19,i))
                            xx=ox+(k-5)*.018*(1-2*v)
                            xx+=start*flap*angle*clamp((k-6)/3)*(.149-.33*v)
                        if k>=7:
                            if i<=7:w*=.676+.324*gather
                            if t<1.377 and i>13:w*=1-ease(13,15,i)
                        if i==7 and k==5:z=min(z,.101);y=.335
                        if i==7 and k==6:z=min(z,.19)
                        dest=[xx,side*y,max(.009,z)]
                        verts[idx]=lerp(verts[idx],np.array(dest),w)
            # The spine is a folded channel. A hollow cockpit sits between
            # the sloping prow and an abrupt return for the engine cover.
            # Each score runs straight between neighbouring cross-sections.
            hollow=ease(-1.21,-.23,t)*(1-ease(4.48,5.38,t))
            if hollow:
                step=ease(1.798,3.568,t)
                back=ease(.638,2.422,t)
                for side in [-1,1]:
                    frame={
                        6:(-1.631,.461,.103,.366,.262,.049,.139),
                        9:(-.656,.637,.174,.605,.487,.212,.322),
                        10:(-.504,.492,.156,.611,.494,.211,.321),
                        11:(-.182,.477,.154,.616,.498,.207,.329),
                        12:(.084,.751+.034*step,.14,.641,.523,.218,.369),
                        13:(.502,.618+.231*step,.137,.614+.093*step,.49+.108*step,.201,.363+.062*step),
                        16:(1.446,.14+.209*step,.104,.126+.17*step,.087+.134*step,.201,.076+.037*step),
                        18:(2.003,.064,.093,.039,.021,.236,.023)}
                    main=list(frame)
                    for a,b in zip(main,main[1:]):
                        for i in range(a,b):
                            x=stations[i][0]
                            q=(x-stations[a][0])/(stations[b][0]-stations[a][0])
                            m=lerp(np.asarray(frame[a]),np.asarray(frame[b]),q)
                            cx,h,w,h1,h2,w4,h4=m
                            if i>=10:
                                h=lerp(max(.047,.642-.276*(cx+.656)),h,back)
                                h1=lerp(max(.022,.622-.302*(cx+.656)),h1,back)
                                h2=lerp(max(.021,.501-.331*(cx+.656)),h2,back)
                                h4=lerp(max(.021,.326-.237*(cx+.656)),h4,back)
                            for k,(y,z) in enumerate([(0,h),(w*.51,.475*h+.525*h1),(w,h1),(w+.021,h2),(w4,h4)]):
                                if k==0 and side<0:continue
                                wgt=ease(6,8,i)*(1-ease(14,18,i))
                                if k==4:wgt*=.553
                                pos=i*19+9+k*side
                                verts[pos]=lerp(verts[pos],np.array([cx+(k>2)*.022,y*side,z]),hollow*wgt)
        if -.8<t<4.695 or well:
            carry=verts.copy()
            # Ease the material in the corner gussets while protecting
            # the long straight score and the two points at its ends.
            free=np.ones(len(verts))
            free[band<=3]=.126
            free[(station<=7)&(band==5)]=.026
            free[(station<=5)&(band==6)]=.182
            free[(station>=8)&(station<=13)&(band==6)]=.154
            free[((station<=7)|(station>=15))&(band>=7)]=.053
            free[((station==6)|(station==16))&(band>=7)]=.018
            free[(station==8)&(band>=8)]=.076
            free[band==9]*=1-.997*gauge
            free[(station>=9)&(station<=13)&(band==6)]=.032
            free[(station>=9)&(station<=13)&(band==5)]=.086
            free[(station>=8)&(station<=13)&(band==4)]=.124
            if jaws:
                free[(station>=9)&(station<=13)&(band==7)]=.149
                free[(station>=9)&(station<=13)&(band==8)]=.21
                free[(station>=9)&(station<=13)&(band==9)]=.109
            if t>=4.695:
                free[:]=.624
                free[band==0]=.139
                free[(band>=7)|(station<8)|(station>=16)]=.0008
                free[(band==5)&(station>=10)&(station<=14)]=.376
            pin=verts.copy()
            weights=free[:,None]
            denom=weights[ll]+weights[rr]
            for _ in range(144):
                d=verts[rr]-verts[ll]
                dist=np.sqrt(np.einsum('ij,ij->i',d,d))
                diff=np.maximum(0,1-1.047*relaxed/np.maximum(dist,1e-8))
                forces=d*diff[:,None]/denom
                push=np.stack([np.bincount(ll,v,minlength=len(verts))-np.bincount(rr,v,minlength=len(verts)) for v in forces.T],axis=-1)
                verts+=.263*weights*push+.00168/(weights+.102)*(pin-verts)
                verts[:,2]=np.maximum(verts[:,2],.0064)
                verts[:,1]=signs*np.maximum(verts[:,1]*signs,.0002)
            verts[(station<5)&(band<=4)]=carry[(station<5)&(band<=4)]
            if t>=4.695:
                held=(band>=7)|(station<8)|(station>=16)
                verts[held]=carry[held]
        # After turning through ninety degrees the free lip is the
        # bottom leaf. A small step between the layers leaves room for
        # the rag stock when the next return closes above it.
        for side in (-1,1):
            for i in range(12,21):
                u=t-(.291 if side==1 else 0)-.082*(i-12)
                setdown=ease(5.777,6.197,u)*(1-ease(8.643,9.396,u))
                if not setdown:continue
                idx=19*i+9+side*np.arange(6,10)
                z=verts[idx,2]
                like=z.copy()
                like[3]=max(.009,min(z[3],z[1]-.031))
                like[2]=max(like[3]+.013,min(z[2],z[1]-.015))
                like[1]=max(like[2]+.015,z[1])
                like[0]=max(like[1]+.024,z[0])
                verts[idx,2]=lerp(z,like,setdown)
        fold=ease(5.322,5.825,t)*(1-ease(6.398,6.715,t))
        if fold:
            for i in range(4):
                for side in (-1,1):
                    for k in range(5,10):
                        idx=19*i+9+side*k
                        back=ease(5.951,6.391,t)
                        extra=verts[idx,1]*side
                        if i<3:
                            verts[idx,1]=side*lerp(extra,max(extra,.103+.091*(k-5)),fold*(1-back))
                        # Each ply in the return runs at a different rake.
                        # Splay the free lip towards the hinge and set the
                        # bottom of the roll a single thickness above the oak.
                        shim=[.01261,.00521,.00344,.00736][i]
                        step=[-.00678,-.00478,.0023,.001][i]
                        angle=[-3,-2,1,2,3][k-5]
                        rise=max(.008,verts[idx,2]+shim+step*angle)
                        level=lerp(.0081+(k-5)*.0009+.0007*i,rise,back)
                        verts[idx,2]=lerp(verts[idx,2],level,fold)
        # Compress the folded tail over the transverse diffuser crease.
        # Lift the lower leaves inside the roof before the pleats fan out.
        for i,z0 in enumerate((.197,.209,.231,.241,.264),16):
            a=19*i
            q=ease(6.837+.155*(i-16),8.196+.163*(i-16),t)
            if not q: continue
            row=verts[a:a+19]
            low=row[:,2].min()
            row[:,2]=lerp(row[:,2],z0+.012+(row[:,2]-low)*[.687,.605,.596,.539,.484][i-16],q)
        # The folded tip stands proud of the flat leading lip. It folds
        # back at station 2, floats over the foreplane and seats sharply.
        tip=(1-ease(1.418,5.383,t))*ease(-1.217,-.192,t)
        if tip:
            snap=ease(.342,1.363,t)
            for i in range(6):
                h=[.049,.071,.094,.053,.028,0][i]*(1-.579*snap)
                h+=.034*sin(3.14*snap)*(1-i/5)
                for k in range(-4,5):
                    idx=19*i+9+k
                    verts[idx,2]+=h*tip
        # The front return passes around the four wing roots. The tip
        # and the two cheeks sit over the stack. The paired flat leaves
        # pass beneath the stack and meet behind the rear blade.
        for i in range(5):
            for j in range(-9,10):
                k=abs(j)
                idx=19*i+9+j
                x,y,z=verts[idx]
                if k<5:
                    if i<2:
                        z=[.177,.151][i]+.0021*k+.008*tip*(1-ease(.316,1.388,t))
                    if i==2:
                        z=.197+.726*(z-.189)+.027-.002*k
                    if i==3:
                        z=max(.204+.021*(4-k),.22+.726*(z-.177))
                    if i==4:
                        z=max(.216+.014*(4-k),z)
                verts[idx,2]=z
        # Depress the innermost cockpit score as the two lips turn up.
        # The helmet rises on the return between them.
        sit=ease(6.22,7.79,t)
        if sit:
            for i,x in [(10,-.387),(11,-.012)]:
                for j in range(-3,4):
                    k=19*i+9+j
                    z=[.536,.552,.593,.598][abs(j)]
                    y=math.copysign([0,.083,.163,.259][abs(j)],j)
                    verts[k]=lerp(verts[k],np.array([x,y,z]),sit)
        return verts
    def tension(points,t):
        original=np.array(points,float)
        pts=original.copy()
        strength=1.0-.096*ease(6.821,8.721,t)
        if strength==0:return points
        # Ease the tucked edge of each return away from the hidden lip.
        # Preserve the angles of the title strip and its two wheel leaves.
        guide=np.array([.012,.098,.174,.561,.802,.968,1,.44,.194,.067])[band]
        guide[(station<8)&(band<=4)]*=.116
        guide[(station>=8)&(band==6)]*=.419
        guide[(station<8)&(band==5)]*=.338
        guide[band>=7]*=lerp(.893,.044,ease(1.113,2.551,t))
        # Stop long hidden underfolds at the two ends from pulling a side
        # score away from its stationary pier.
        bias=np.ones(len(pts))*.0077
        bias[(station<8)&(band==5)]=.148
        bias[band==0]=.187
        weight=guide[u0]+guide[u1]+.0001
        signs=np.sign(pattern[:,1])
        for step in range(57):
            delta=pts[u1]-pts[u0]
            lengths=np.linalg.norm(delta,axis=1)
            extend=np.maximum(0,lengths-limit*1.071)/np.maximum(lengths,1e-7)
            shifts=delta*(extend/weight)[:,None]
            reaction=np.stack([np.bincount(u0,d,minlength=len(pts))-np.bincount(u1,d,minlength=len(pts)) for d in shifts.T],axis=-1)
            pts+=.416*reaction*guide[:,None]+(original-pts)*bias[:,None]
            pts[:,2]=np.maximum(pts[:,2],.006)
            pts[:,1]=signs*np.maximum(pts[:,1]*signs,.0002)
        # The sheet has a paired return on the axis, a long row of straight
        # registration marks, and two standing pleats. Keep those features
        # in place while their hidden gussets take up the displacement.
        keep=np.ones(len(pts))
        keep[band>=7]=.009+.21*ease(5.362,6.943,t)
        keep[(band==6)&(station>=7)&(station<=14)]=.341
        keep[(band==5)&(station>=7)&(station<=14)]=.606
        keep[(station<8)&(band==5)]=ease(4.748,5.659,t)
        keep[(station<8)&(band==6)]=.896
        keep[(station>=8)&(station<=12)&(band<=2)]=.517
        # The side pods are made from a pair of large triangular reverse
        # folds. Seven parallel paper sections subdivide three flat facets,
        # all pinned to the same four break points. The end of the outside
        # flap turns over centre and tucks into the inlet.
        pts=lerp(original,pts,(strength*keep)[:,None])
        for side in [-1,1]:
            u=t-.066*side
            up=ease(1.413,2.669,u)*(1-ease(5.35,6.745,u))
            if not up:continue
            lift=ease(2.378,3.789,u)
            close=ease(3.982,5.261,u)
            # The dark valley between the tub and the shoulder.
            # The fold opens at the intake and runs to a point at the tail.
            rr=lerp(.272,.641,lift)-.246*close
            tip=lerp(-.51,-.877,lift)+.316*close
            # Inner valley, inside fold, near and far tips of the flap.
            anchors={
                7:[(-1.257,.298,.106),(-1.124,.194,.018),(-1.124,.529,.019)],
                8:[(-.851,.307,.053),(-.826,.487,.112),(-.866,.774,.06)],
                9:[(-.562,.313,.064),(-.437,.519,.489+.119*lift), (tip,1.018-.168*lift,.034+rr)],
                12:[(.338,.338,.119),(.393,.521,.474+.055*lift),(.438,.833,.451-.169*close)],
                15:[(1.573,.207,.071),(1.619,.43,.102),(1.64,.659,.053)],
                16:[(1.866,.181,.082),(1.87,.361,.051),(1.87,.698,.02)]}
            for l,r in zip(list(anchors),list(anchors)[1:]):
                for i in range(l,r):
                    q=(stations[i][0]-stations[l][0])/(stations[r][0]-stations[l][0])
                    for k in range(3):
                        if i==7 and k<2:continue
                        idx=19*i+9+side*(4+k)
                        new=lerp(np.asarray(anchors[l][k]),np.asarray(anchors[r][k]),q)
                        new[1]*=side
                        pts[idx]=lerp(pts[idx],new,up)
            # Long straight ridges keep the nose a folded wedge.
            for i in range(3,9):
                x=stations[i][0]
                w=lerp(.081,.247,(x+2.49)/1.623)
                high=lerp(.264,.696,min(1,(x+2.49)/1.375))
                for k in range(4):
                    idx=19*i+9+side*k
                    new=[x,side*w*[0,.682,1,.816][k],high*[1,.907,.737,.521][k]]
                    pts[idx]=lerp(pts[idx],np.array(new),up)
        pts=constrain(pts,t)
        return pts.tolist()
    from functools import lru_cache
    @lru_cache(None)
    def net(time,print_space=False):
        out=[]
        for i,(x,w,z,rise) in enumerate(stations):
            nose=1-ease(-1.142,-.55,x)
            wing=ease(-2.769,-2.31,x)*(1-ease(-2.19,-1.936,x))
            shoulder=ease(-1.45,-.47,x)*(1-ease(.70,1.65,x))
            center=ease(-2.66,-2.23,x)*(1-ease(2.103,2.57,x))
            end=ease(2.336,3.25,abs(x))
            for k in range(-9,10):
                j=abs(k);side=1 if k>=0 else -1
                if print_space:
                    out.append((x,side*layout(i)[j],.005));continue
                # Shoulders hinge before the nose locks, then tuck under the cockpit.
                q=ease(-1.47,1.28,time-.114*side)
                h=ease(-1.159,3.84,time-.135*side-.31*x)
                u=lerp(h,q,nose)
                nip=ease(1.53,5.351,time-.63*x-.211*side)
                tuck=ease(3.357,7.326,time-.857*x-.16*side)
                seat=ease(6.294,9.279,time-.495*x)
                crest=rise*(.848+.164*q)*(1-nip)
                root=z*max(u,(.995-.22*abs(x+.78))*ease(-2.49,-1.18,x)*(1-ease(-.472,.464,x)))*(1-.891*nip)
                alpha=(.4+.6*u)
                y1=w*.91
                y2=w+.146+.064*(i%2)
                y3=w+.279+.041*(1-i%2)
                y4=w+.395+.052*(i%2)
                flare=shoulder*(1-nip)
                w5=1.016-.12*nip+flare*.069
                # A long, low valley along the centre, two tall reverse folds and
                # a broad uninterrupted title margin which becomes the undertray.
                y=[0,y1,y2,y3,y4,w5,1.263,1.516,1.745,2][j]
                middle=.012+.083*shoulder
                zz=[root,root*.904,root*.41+crest*.57,middle+.016*center,crest+.014,middle*.25+.008,.008,.007,.007,.007][j]
                if j in (0,1,2,3,4,5):
                    zfold=zz*alpha
                    zz=max(.007,zfold*(1-wing))
                    if j<3 and -1.62<=x<.34:
                        zz=max(zz,root*[1.098,.827,.246][j])
                if j>=6:
                    zz+=end*(.021+.063*nip)*(10-j)*.36
                    zz+=.043*(1-center)*max(0,q-.57)*(j-6)
                # The strip at each axle is drawn toward the rim, starting
                # from a shared valley in the paper. End triangles retract last.
                axle=1-ease(.16,.58,min(abs(x+1.64),abs(x-1.87)))
                take=ease(5.61,6.985,time-.397-.402*x-.138*side)
                if j>=5:zz+=axle*.127*sin(pi*take)*(1 if j%2 else .19)
                xx=x*(1-.011*end*q-.074*end*nip)
                xx+=.029*(j%2)*rise*(1-nip)
                edge0=1.693-.188*end
                drawn=lerp(y,edge0*min(y/2,1),nip)
                ridge=(.085+.014*(i%3)) if j%2 else .012
                stop=[0,.11,.221,.338,.411,.53,.626,.734,.785,.847][j]
                stop-=axle*.228*easing[j] if j>=5 else 0
                y=lerp(drawn,stop,tuck)
                zz=lerp(zz,ridge*(.51+.46*(i%2)),tuck)
                xx=lerp(xx,x*.713,tuck)
                # The leading corners collapse on a diagonal reverse fold.
                # Oak is progressively exposed beneath each lifted element.
                led=ease(1.258,3.818,time-.144*side-.44*(x+2.5))
                scallop=(1-ease(-2.52,-1.76,x))*led
                crease=1-ease(.104,.542,abs(x+1.686))
                drop=crease*ease(2.853,5.248,time-.211*side)
                xx+=scallop*(.862-.311*(j%2)+.127*(j>=7))*(1-tuck)
                y*=1-(.595*drop+.279*scallop)*(1-tuck)
                zz+=scallop*(1-tuck)*(.102 if j in (2,4,7) else .004)
                zz+=drop*(1-tuck)*(.188 if j in (4,6,8) else .012)
                if j>=4:
                    gather=sin(pi*nip)*(1-tuck)*ease(-2.96,-2.14,x)
                    zz+=gather*(.153+.052*(i%3))*(1 if j in (4,6,8) else .002)
                    y-=.161*(j%2)*gather
                # Last, the stock pleats into the central floor.
                # The two outboard score lines curl back into the leading edge
                # of the floor. In mid-fold this shares the silhouette of
                # the sidepod. The unused tail is tucked into the diffuser.
                # The title-block edge is carried first into a long diagonal
                # squash fold. It forms three facets of the shoulder before
                # the two free corners turn in to become the rolling tongues.
                pocket=ease(1.169,3.134,time-.16*side-.31*x)
                draw=ease(3.942,5.482,time-.141*side-.537*x)
                lap=ease(4.34,6.714,time-.384*x-.14*side)
                # X: shoulder edge, first return height, triangle corner, outer hem
                keys=[(-3.25,.251,.038,.054,.621),(-2.68,.472,.097,.044,.926),
                      (-2.15,.766,.035,.167,1.101),(-1.64,.232,.049,.067,1.256),
                      (-1.257,.36,.033,.092,1.382),(-.87,.396,.163,.218,1.511),
                      (-.571,.662,.482,.723,1.596),(-.381,.768,.567,.609,1.553),
                      (.345,.838,.473,.284,1.382),(.801,.716,.431,.121,1.274),
                      (1.285,.538,.276,.522,1.304),(1.589,.416,.227,.293,1.417),
                      (1.866,.341,.114,.129,1.465),(2.487,.304,.109,.232,1.36),(3.25,.262,.086,.117,.699)]
                if j>=3:
                    for key1,key2 in zip(keys,keys[1:]):
                        if key1[0]<=x<=key2[0]:
                            px,baseY,lip,crown,hem=[lerp(a,b,(x-key1[0])/(key2[0]-key1[0])) for a,b in zip(key1,key2)]
                            break
                    inboard=ease(-1.364,-.462,x)*(1-ease(.538,1.567,x))
                    roller=1-ease(.17,.972,min(abs(x+1.642),abs(x-1.87)))
                    panel=(1-ease(-2.081,-1.376,x))
                    yy=[baseY*.72,baseY,baseY+.094,baseY+.146+inboard*.081,lerp(baseY,hem,.561),hem-.107,hem][j-3]
                    ht=[lip*.331,lip*.839,lip,crown,.061+.172*inboard,.016,.021+.048*roller][j-3]
                    # Mirror the long free leaf about the lower ridge. Its
                    # outside rim lands on the leading edge of the sidepod.
                    theta=draw*pi*.864
                    if j>=6:
                        span=yy-(baseY+.064)
                        yy=baseY+.064+span*cos(theta)
                        ht=lerp(ht,lip*.184+.016*(9-j),draw)+span*sin(theta)*(.412+.364*inboard)
                    # On each axle the outer quarter of the page stays flat,
                    # then rolls up with the wheel. No equally spaced pleats.
                    bridge=roller*draw
                    if j>=4:
                        yy=lerp(yy,[.274,.465,.699,.721,.968,1.037][j-4],bridge)
                        ht=lerp(ht,[.058,.11,.028,.021,.015,.012][j-4],bridge)
                    retreat=ease(5.336,6.441,time-.444*x-.10*side)
                    anchor=pocket*(1-retreat)
                    y=lerp(y,yy,anchor)
                    zz=lerp(zz,ht,anchor)
                    endtake=ease(2.31,3.511,time-.422*x)
                    xx=lerp(xx,max(-2.41,min(2.443,x))+.043*(j-5)*inboard*(1-draw),anchor*endtake)
                if j<=2:
                    exposed=pocket*(1-lap)*ease(-2.773,-2.203,x)*(1-ease(-1.317,-.945,x))
                    zz=lerp(zz,.013,exposed)
                    y=lerp(y,.078*j,exposed)

                fx,fy,fz,factor=shell(i,j,time,side)
                if 3<=i<=9 and j<=2:
                    factor=max(factor,ease(-1.453,.118,time))
                if 3<=i<=8 and j in (3,4):
                    bend=ease(-2.491,-2.125,x)*(1-ease(-1.4,-.773,x))
                    factor=max(factor,bend*ease(-1.584,.176,time))
                if 3<=i<=9 and j in (0,1,2,3):
                    # Cant the leading edge up with the back fold still under it.
                    fz-=.069*(1-ease(.017,1.486,time))*(1-j*.16)
                    fx-=.097*(1-ease(-.078,1.401,time))*ease(-2.53,-2.06,x)
                if i==2 and j<=3:
                    factor=max(factor,ease(-1.172,.013,time))
                if 3<=i<=8 and j in (3,4):
                    factor=max(factor,ease(-1.124,-.014,time))
                    if j==4:
                        fz=[.147,.212,.288,.327,.311,.219][i-3]
                        fy*=.71
                    if j==3:fy*=.91
                if i<=2 and j<=4:
                    fx=lerp([-2.237,-2.433,-2.611][i],[-2.33,-2.372,-2.535][i],j/4)
                    fz=[.098,.143,.235][i]-.014*j
                    fy=[.0,.041,.068,.071,.047][j]
                    factor=max(factor,ease(-1.081,-.134,time))
                if i<=7 and j==5 and time<4.1:
                    near=[.0004,.001,.001,.001,.001,.011,.021,.035][i]
                    y=lerp(y,near,1-ease(.12,3.068,time))
                    zz=lerp(zz,.011,1-ease(.098,3.167,time))

                if i<=7 and j==6:
                    y=lerp(y,[.683,.532,.477,.453,.403,.321,.423,.664][i],1-ease(.066,2.823,time))
                    zz=lerp(zz,.014,.954*(1-ease(.115,1.892,time)))
                if 7<=i<=11 and j==6:
                    zz+=(.057 if i==7 else .303 if i==8 else .431 if i==9 else .334 if i==10 else .293)*(1-ease(0,2.173,time))
                if 7<=i<=11 and j==4:
                    zz+=.097*(1-ease(0,2.794,time))
                if j==1 and i in (5,6,7,8):fz+=.032
                if j==2 and i in (5,6,7,8):fz-=.034
                xx=lerp(xx,fx,factor);y=lerp(y,fy,factor);zz=lerp(zz,fz,factor)
                # The first squash folds take two long draughting margins
                # up and back over the paper. A broad, flat area still bears
                # the inked section view. A low valley separates these ridges
                # from the nose before they lock into the shoulder.
                if 7<=i<=18:
                    k0=i-7
                    spread=1-ease(.146,2.826+.214*x,time-.116*side)
                    ctr=[.598,.623,.563,.384,.195,.139,.086,.018,.012,.011,.009,.008][k0]
                    dim=[.206,.246,.279,.288,.259,.223,.189,.166,.154,.157,.15,.143][k0]
                    crown=[.042,.113,.621,.629,.591,.533,.446,.236,.067,.026,.013,.007][k0]
                    lip=[.536,.719,1.047,1.107,1.109,1.103,1.076,.912,.643,.55,.473,.401][k0]
                    dx=[.0,.0,.0,.0,.0,.0,.0,.0,.0,.0]
                    if i in [8,9,10,11,12,13]:
                        fac=[.0,.251,.71,.927,.71,.295][i-8]
                        dx=[0,.016,.048,.06,.046,-.015,-.136,-.158,-.042,.0]
                        dx=[q*fac for q in dx]
                    ry=[0,dim*.77,dim,dim+.051,dim+.152,lip-.234,lip,lip+.146,1.588,1.964][j]
                    rz=[ctr,ctr*.882,ctr*.691,ctr*.472,.017,crown*.883+.007,crown+.007,.029,.01,.008][j]
                    if j==7 and 9<=i<=13:ry=lip-.148
                    if j==5:ry=max(dim+.197,ry)
                    if i==7 and j<4:spread=0
                    xx=lerp(xx,x+dx[j],spread)
                    y=lerp(y,ry,spread)
                    zz=lerp(zz,rz,spread)
                if j==5 and i<=7:
                    # Both front corners remain together beneath the nose
                    # until the chassis locks. Their shared seam then hinges
                    # up into the underbody, uncovering the desk.
                    keep=1-ease(2.715,4.12,time-.144*side)
                    y=lerp(y,.00012,keep)
                    zz=lerp(zz,.0102,keep)
                    xx=lerp(xx,min(x+.039*ease(.1,1.46,time),-.983),keep)
                # The long margins and the two pairs of corners are rigid
                # panels, each rotating about a single diagonal score. The
                # printed title block goes over centre as a unit, then folds
                # underneath to supply the wheel gusset. Keep the full paper
                # outline legible in the overhead pass.
                if j>=7:
                    t=time-.094*side
                    behind=ease(-.819,1.224,x)
                    stage=ease(1.041,1.968,t)*(1-ease(4.013+.819*behind,5.137+1.321*behind,t))
                    if stage:
                        tip=1-ease(-2.938,-1.454,x)
                        sx=x+.599*tip*ease(1.178,3.113,t)
                        sy=[1.148,1.538,1.911][j-7]-.046*ease(2.06,3.132,t)
                        theta=2.938*ease(2.758+.536*behind,4.688+.83*behind,t)
                        over=max(0,sy-1.147)
                        sz=.0093+over*sin(theta)
                        sy-=over*(1-cos(theta))
                        # Reflect a corner about its diagonal with a finite
                        # hinge angle, preserving the lengths of both edges.
                        if x<=0:
                            d=max(0,sy-sx-3.721)
                            phi=3.023*ease(1.328,2.736,t)
                            sx+=.5*d*(1-cos(phi))
                        else:
                            d=max(0,sy+sx-4.229)
                            phi=3.036*ease(2.219,3.517,t)
                            sx-=.5*d*(1-cos(phi))
                        sy-=.5*d*(1-cos(phi))
                        sz+=.70710678*d*sin(phi)
                        xx=lerp(xx,sx,stage);y=lerp(y,sy,stage);zz=lerp(zz,sz,stage)
                if j>=7:
                    # Squash the two long margins into a pair of triangular
                    # pockets. Keep a straight, continuous edge at the foot
                    # of the page as each pocket feeds its axle strip.
                    t=time-.137*side
                    frontage=1-ease(-1.318,-.426,x)
                    take=ease(3.347,4.199,t)*(1-ease(5.329-.187*frontage,6.337-.347*frontage,t))
                    if take:
                        idx=j-7
                        px=[-2.293,-2.494,-2.592,-2.452,-2.15,-1.913,-1.64,-1.257,-.867,-.571,
                            -.381,-.052,.345,.801,1.285,1.589,1.866,2.192,2.417,2.625,2.836][i]
                        apron=[.55,.736,.932,1.163,1.465,1.514,1.514,1.514,1.514,1.514,1.514,
                               1.514,1.514,1.514,1.514,1.514,1.514,1.514,1.401,1.193,.982][i]
                        rootline=[.301,.426,.515,.529,.54,.571,.62,.652,.866,.944,.944,.944,
                                  .944,.944,.847,.757,.647,.641,.641,.633,.623][i]
                        yt=[rootline,.5*(rootline+apron),apron][idx]
                        duct=[.011,.011,.013,.017,.028,.029,.137,.293,.373,.284,.19,.021,
                              .111,.228,.319,.213,.141,.034,.056,.081,.071][i]
                        level=duct*[.133,1,.026][idx]+.011
                        # Compress this diamond under the rolling bead. Its
                        # forward edge meets the released strip at six o'clock.
                        draw=ease(4.166,5.357,t-.211*x)
                        foldin=ease(4.117,5.278,t-.287*x)
                        if i<=7:
                            gain=clamp((i-2)*.381)
                            slide=[.006,.019,.025,.226,.391,.411,.388,.404][i]*gain
                            yt-=draw*slide*[.056,.361,.812][idx]
                            level=lerp(level,[.064,.108,.017][idx] if i in (5,6,7) else .019,draw)
                        else:
                            nip=ease(-1.281,-.72,x)*(1-ease(.875,1.878,x))
                            th=foldin*pi*.929
                            span=apron-rootline
                            distance=span*[0,.51,1][idx]
                            yt+=nip*distance*(cos(th)-1)
                            level+=nip*distance*sin(th)
                            px+=.173*foldin*nip*(1-idx*.5)
                        # The tail folds forward across its entire straight
                        # cross-grain score to make the base of the diffuser.
                        d=max(0,px-2.192)
                        alpha=2.967*ease(3.989,5.502,t-.027*j)
                        px-=d*(1-cos(alpha))
                        level+=d*sin(alpha)
                        xx=lerp(xx,px,take)
                        y=lerp(y,yt,take)
                        zz=lerp(zz,level,take)
                # The first reverse fold has two long scored flats with a
                # sharp change of slope over the axle. The two laps are
                # deliberately unequal so each edge remains visible.
                if 3<=i<=8 and j<=3:
                    b0=ease(.041,1.28,time)
                    t=1-ease(1.417,2.67,time)
                    if i==8:t*=.461
                    dx=[-2.476,-2.15,-1.913,-1.64,-1.257,-.867][i-3]
                    outx=dx-(.047-.041*b0)*(1-ease(-1.42,-.86,dx))
                    ridge=lerp(.244,.68,(dx+2.476)/1.219) if dx<=-1.257 else .667
                    if i>=6:ridge=lerp(.613,.682,(dx+1.64)/.773)
                    t0=lerp(.172,.65,(dx+2.476)/.836) if dx<=-1.64 else lerp(.65,.693,(dx+1.64)/.773)
                    ridge=lerp(t0,ridge,b0)
                    breadth=lerp(.084,.256,(dx+2.476)/1.609)
                    xx=lerp(xx,outx+[0,0,.014,.015][j],t)
                    y=lerp(y,breadth*[0,.733,1,.763][j],t)
                    zz=lerp(zz,ridge*[1,.947,.655,.476][j],t)
                if 7<=i<=14 and j in (4,5,6,7):
                    t=1-ease(.919,2.432,time-.046*side)
                    if i==7 and j in (4,5):t=0
                    dx=[-1.257,-.867,-.571,-.381,-.052,.345,.801,1.285][i-7]
                    slot=[.016,.166,.742,.704,.638,.559,.468,.054][i-7]
                    rise=.953*slot*(1-.305*ease(.072,1.78,time+.077*side))
                    lip=[.569,.712,1.107,1.093,1.068,1.038,1.005,.794][i-7]
                    depth=[0,.081,.255,.232,.191,.145,.079,.03][i-7]
                    tuck=[.366,.382,.416,.414,.421,.427,.432,.391][i-7]
                    sx=dx+depth*[.473,-.154,-.917,-.638][j-4]
                    sy=[tuck,lip-.256,lip,lip-.134][j-4]
                    sz=[.021,.833*rise+.01,rise+.013,.011][j-4]
                    if j==5 and i==8:sz=.076
                    xx=lerp(xx,sx,t);y=lerp(y,sy,t);zz=lerp(zz,sz,t)
                xx,y,zz=waterbomb(i,j,side,time,(xx,y,zz))
                if i>=16 and 3.037<time<7.855 and j in (5,6):
                    # Carry the outer half of the tail on the wheel leaf.
                    # Its hinge crosses the rear registration line.
                    phase=ease(2.541,3.285,time)*(1-ease(5.363,6.815,time))
                    extent=[1.87,2.193,2.521,2.764,3.004][i-16]
                    depth=(.917 if j==5 else 1)*phase
                    xx=lerp(xx,extent,depth)
                    y=lerp(y,.361 if j==5 else .698,depth)
                    zz=lerp(zz,.051 if j==5 else .02,depth)
                if i<=6 and j in (5,6):
                    # Turn the centre seam up into a shallow V, leaving a
                    # planar reverse behind the foreplane.
                    carry=ease(1.583,2.745,time)*(1-ease(5.369,6.427,time))
                    wx=[-2.774,-2.586,-2.367,-2.16,-2.043,-1.911,-1.64][i]
                    xx=lerp(xx,wx,carry)
                    release=ease(4.748,5.659,time)
                    y=lerp(y,.279*release if j==5 else .718,carry)
                    zz=lerp(zz,.011 if j==5 else .019,carry)
                if 3<=i<=6 and j==4:
                    zz=min(zz,[.078,.119,.196,.243][i-3]+.043*ease(.073,1.289,time))
                if i<=2 and j<=4:
                    # Roll the nose under the upper fold. Its lower return
                    # sits inside the bearing surface of the first element.
                    q=ease(.017,1.328,time)
                    xx=[-2.223,-2.451,-2.622][i]+.008*j
                    y=[.0,.031,.047,.059,.073][j]
                    zz=[.046,.054,.14+.046*q][i]-[.004,.005,.021][i]*j
                if i==7 and j==5:
                    tuck=ease(1.734,2.776,time)*(1-ease(4.748,5.659,time))
                    y=lerp(y,.011,tuck)
                    zz=lerp(zz,.019,tuck)
                if 4<=i<=12 and j<=3:
                    # A tapered spine runs up to a pair of standing cockpit
                    # rails. The inside reverse fold is already open at t=0.
                    start=1-ease(.836,2.524,time-.031*side)
                    low=[-.017,.019,.036,.033,.009,.0,-.024,-.038,-.056][i-4]
                    zz-=start*low*(1-.129*j)
                    if 8<=i<=12:
                        channel=[.108,.254,.281,.185,.0][i-8]
                        shape=1-ease(6.073,7.784,time)
                        if j<=2:
                            curl=[.009,.048,.066,.043,.0][i-8]
                            target=zz+[max(-channel,.119-zz),curl,.75*curl][j]
                            zz=lerp(zz,target,shape)
                            if j==1:y*=1-.22*shape
                out.append((xx,y*side,max(zz,.0064)))
        return tension(out,time) if not print_space else out
    easing=[0,0,0,0,0,.3,.48,.74,.925,1]
    # A folded hem is developed from the sheet itself. Turn the lip inward
    # between the first and second creases, then roll it out to catch the light.
    # The same indices survive from the flat drawing to the completed chassis.
    def returns(pts,t,flat=False):
        extended=[]
        for i in range(len(stations)):
            for k in range(19):
                p=V(pts[i*19+k])
                extended.append(tuple(p))
                if k not in (2,7,10,15):continue
                side=1 if k>9 else -1
                q=V(pts[i*19+k+1])
                inner,outer=(p,q) if side==1 else (q,p)
                pod=k in (2,15)
                height=0
                if not flat:
                    if pod:
                        height=[0]*9+[.018,.049,.033,.061,.048,.019,.004]+[0]*5
                        height=height[i]*ease(2.363,4.813,t)
                    else:
                        height=[0,.001,.004,.009,.017,.019,.021,.027,.031,.014,0,0,.026,.023,.013,.004,.0,.0,.0,.0,.0][i]
                        height*=ease(-1.342,-.113,t)
                if flat:
                    z1,z2=.288,.584
                else:
                    z1=.288
                    z2=.584
                    height=min(height,(outer-inner).length*.052)
                # Buckle normal to the panel. Only use the length left
                # between the two score lines, never length along the seam.
                tangent=outer-inner
                width=.272 if pod else .104
                normal=tangent.cross(V((1,0,0)))*(-side)
                if normal.length>1e-7:normal.normalize()
                available=sqrt(max(0,width**2-tangent.length_squared))
                h=min(height,.142*available+.0021)
                if pod and 8<=i<=14 and not flat:
                    # Mountain / valley / mountain: compress three leaves
                    # into the shadow of the rolled lip. The rim runs to
                    # a point at the intake and again at the rear wheel.
                    lock=(1-ease(.561,2.517,t))+ease(2.724,3.887,t)*(1-ease(4.876,5.448,t))
                    weight=[.216,.846,1,.953,.849,.472,.135][i-8]*lock
                    cap=.148*sqrt(max(.0,(1.16*width)**2-tangent.length_squared))
                    h=lerp(h,min(cap,.038+.005*clamp(1-abs(i-10)/3)),weight)
                delta=normal*h
                b=inner.lerp(outer,z1)+delta
                c=inner.lerp(outer,z2)-delta
                if not flat:b.z=max(b.z,.006);c.z=max(c.z,.006)
                extended.extend([tuple(b),tuple(c)] if side==1 else [tuple(c),tuple(b)])
        if not flat:
            for i in range(5):
                for side in [-1,1]:
                    for j in range(7,14):
                        idx=27*i+13+side*j
                        x,y,z=extended[idx]
                        scale=1-(.443 if i==4 else .66)*ease(4.109,4.624,t)
                        if i<3 and j>=10:
                            # Turn the tab flat just before it tucks beneath the front blade.
                            scale*=1-.442*ease(.667,1.651,t)*(1-ease(2.09,2.622,t))
                        extended[idx]=(x,y,.008+(z-.008)*scale)
        if not flat:
            # Constrain the fully developed pleats, including both returns.
            # Correct extension along the actual triangular score graph so
            # the printed dimensions cannot drift at a folded gusset. The
            # underside of the nose has two open rows and a moving seat.
            v=np.asarray(extended,float)
            # A crease running from the mouth of the intake to the lower
            # edge of the page separates two flat facets. Draw the two
            # scored faces from their three corners, with a second pair at
            # the rear of the pod. No surface-of-revolution on the paper.
            deploy=ease(-1.24,-.12,t)*(1-ease(4.57,5.462,t))
            if deploy:
                for side in [-1,1]:
                    clk=t+.302*side
                    lift=ease(.656,2.452,clk)
                    strike=ease(2.105,2.808,clk)
                    hang=ease(2.482,3.219,clk)
                    catch=ease(3.377,4.196,clk)
                    span=1.411
                    # y, z stations from the foot of the spine, through the
                    # top rim, the narrow reverse fold and on to the hem.
                    header=np.array([(.213,.212),(.328,.444),(.611,.488),(.759,.268),(1.037,.125),(span,.011)])
                    done=np.array([(.193,.293),(.279,.521),(.562,.576),(.527,.331),(.438,.067),(.778,.021)])
                    rim=lerp(header,done,lift)
                    core=lerp(np.array([(.224,.129),(.359,.351),(.627,.398),(.801,.194),(1.058,.067),(span,.011)]),
                              np.array([(.216,.257),(.339,.475),(.61,.522),(.594,.324),(.566,.041),(.896,.015)]),lift)
                    # A triangular flap is kicked out by the transverse
                    # reverse. Its apex tips under the next crease.
                    flare=hang*(1-catch)
                    rim[3:]=lerp(rim[3:],np.array([(.607,.405),(.861,.271),(1.17,.106)]),strike*(1-catch))
                    rim[4:]=lerp(rim[4:],np.array([(.892,.405),(.936,.754)]),flare)
                    core[3:]=lerp(core[3:],np.array([(.718,.367),(.791,.108),(1.116,.151)]),strike*(1-catch))
                    core[5]=lerp(core[5],np.array([(1.056,.332)]),flare)
                    front=np.array([(.046,.125),(.027,.044),(.418,.018),(.802,.015),(1.113,.012),(span,.009)])
                    rear=np.array([(.246,.044),(.451,.028),(.691,.024),(.897,.017),(1.137,.013),(span,.009)])
                    # The front and rear wheel bays take up the two end
                    # triangles of the margin. Their nearest corners
                    # move with the long edge instead of stretching it.
                    tuck=lift*(1-.771*strike*(1-catch))
                    front[3:,0]-=tuck*np.array([.073,.155,.197])
                    rear[3:,0]-=tuck*np.array([.074,.141,.192])
                    for i in range(6):
                        for col,to in ((12,1.084),(13,span)):
                            idx=27*i+13+side*col
                            v[idx,1]=lerp(v[idx,1],side*to,1-ease(.934,2.709,clk))
                    # Mount the short diagonal returns on the actual
                    # edges. The outside land on the intake stays level.
                    def points3(x,profile,bias):
                        return np.column_stack((x+np.array(bias),side*profile[:,0],profile[:,1]))
                    sections=[
                        (6,points3(-1.542,front,[0,-.028,-.068,-.079,-.054,-.068])),
                        (9,points3(-.683,rim,[.04,-.126,-.149,-.132,-.104,-.022+.095*flare])),
                        (12,points3(.044,core,[.037,.018,.019,.021,.043,.076])),
                        (16,points3(1.413,rear,[.109,.072,.039,0,0,.026])),
                        (20,points3(2.799,rear,[0,0,0,0,0,0]))]
                    for (a,lo),(b,hi) in zip(sections,sections[1:]):
                        for i in range(a,b+1):
                            if i==a and i>6:continue
                            u=(stations[i][0]-stations[a][0])/(stations[b][0]-stations[a][0])
                            prof=lerp(lo,hi,u)
                            if 0<u<1:
                                # Develop the two broad diagonals from the
                                # corners of the stock rather than draping
                                # narrow strips over a curved shoulder.
                                for left,right,p,dir in [(0,2,1,0),(2,5,3,1),(2,5,4,1)]:
                                    L,R,U,T=lo[left],lo[right],hi[left],hi[right]
                                    q=(folds[4+p]-folds[4+left])/(folds[4+right]-folds[4+left])
                                    if (a==6)==(dir==1):
                                        facet=(1-u-q)*L+q*R+u*U if q+u<=1 else (1-q)*U+(1-u)*R+(q+u-1)*T
                                    else:
                                        facet=(1-u)*L+q*T+(u-q)*U if u>=q else (1-q)*L+u*T+(q-u)*R
                                    w=min(1,3*min(u,1-u))
                                    k=(.867 if a in (6,12) else .083)*w
                                    if p==1:k*=.35
                                    prof[p]=lerp(prof[p],facet,k)
                            p,q=prof[2:4]
                            layer=q-p;d=np.linalg.norm(layer)
                            normal=np.array([0,-side*layer[2],side*layer[1]])
                            normal/=max(.00001,np.linalg.norm(normal))
                            h=.045*clamp((.276-d)/.094)*ease(6.1,9,i)*(1-ease(11.7,15,i))*lift
                            folded=[*prof[:3],lerp(p,q,.288)+h*normal,lerp(p,q,.584)-h*normal,*prof[3:]]
                            for j,point in enumerate(folded,6):
                                if i==6 and j<=7:continue
                                idx=27*i+13+side*j
                                wt=deploy*(.49 if j==6 else 1.)
                                if j<=7:wt*=ease(6,8,i)*(1-ease(12,16,i))
                                v[idx]=lerp(v[idx],point,wt)
                    # Fold the two narrow lips back into the page. The
                    # crease below each intake goes behind the top edge,
                    # then extends to the wheel bay as a flat return.
                    open_mouth=ease(-1.05,1.816,clk)
                    for i in (6,7,8,9,10):
                        target={
                            6:[(-1.547,.035,.023),(-1.512,.379,.017),(-1.542,.812,.018)],
                            7:[(-1.143,.256,.134),(-1.152,.434,.083),(-1.17,.721,.102)],
                            8:[(-.779,.306,.301),(-.789,.516,.286),(-.919,.669,.216)],
                            9:[(-.858,.321,.551),(-.917,.581,.566),(-.835,.682,.361)],
                            10:[(-.658,.342,.548),(-.719,.604,.562),(-.631,.666,.343)]
                        }[i]
                        left,top,outer=[np.asarray([p[0],p[1]*side,p[2]]) for p in target]
                        blend=deploy*(.526+.474*open_mouth)
                        for j,dest in ((7,left),(8,top),(9,lerp(top,outer,.288)),(10,lerp(top,outer,.584)),(11,outer)):
                            idx=i*27+13+side*j
                            w=blend*(1 if j<9 else ((.631 if i<=8 else .349)*(1-flare*.67)))
                            if i==6 and j==7:continue
                            v[idx]=lerp(v[idx],dest,w)
            # Only the nose and the two little intake points have
            # turned when the shutter opens. Keep the type block and
            # most of the plan flat until the second series of strokes.
            if t<3.731:
                bend=ease(-1.232,-.237,t)
                for side in [-1,1]:
                    clk=t-.279*side
                    travel=ease(1.651,3.39,clk)
                    release=bend*(1-travel)
                    if not release:continue
                    edge=1.302
                    for i in range(6,21):
                        # In the first raised dart the two top edges are
                        # parallel. The rear of the hood is a flat plan,
                        # and the aft triangle closes to a point at row 12.
                        phase=ease(1.442,2.662,clk)
                        ridge=np.interp(i,[6,7,8,9,10,11,12,13,20],
                            [.0,.064,.227,.563,.552,.508,.266,.023,0])
                        apex=np.interp(i,[6,7,8,9,10,11,12,13,15,20],
                            [.0,.11,.138,.192,.197,.142,.073,.063,0,0])
                        place=np.interp(i,[6,7,8,9,10,11,12,13,20],
                            [-1.6,-1.289,-.956,-.793,-.612,-.289,.08,.514,2.807])
                        press=lerp(ridge,apex,phase)
                        prowl=(1-phase)*ease(.081,.531,ridge)
                        line=np.array([(.304,.016),(.481-.126*prowl,.019+(.77+.202*prowl)*press),
                            (.616,.018+press),(.864-.292*prowl,.011+.026*press),(1.137-.155*prowl,.009),(edge,.009)])
                        for j in range(14):
                            k=i*27+13+side*j
                            px,py,pz=v[k]
                            if j<6:
                                # The height taken up in the shoulder is
                                # fed from the toe of the nose, then aft.
                                blend=ease(6,11,i)
                                rate=ease(1.421,3.156,t-.189*(i-10))
                                force=bend*blend*(1-rate)
                                hh=np.interp(i,[6,7,8,9,10,11,12,13,14,16,20],
                                    [.455,.443,.394,.346,.289,.183,.096,.031,.012,.009,.009])
                                level=max(.008,hh*(1-.147*j))
                                v[k,2]=lerp(pz,level,force)
                                v[k,1]=lerp(py,side*.037*j,force)
                                v[k,0]=lerp(px,place,force*.94)
                                continue
                            idx=[0,1,2,2.288,2.584,3,4,5][j-6]
                            a=min(4,int(idx))
                            y,z=lerp(line[a],line[a+1],idx-a)
                            z+=ease(6,9,i)*(1-ease(9,12,i))*.034*(j==9)
                            x=place
                            if j<=8:x-=.039*ease(6,8,i)*(1-ease(10,13,i))
                            if 7<=j<=10:x-=.112*prowl*(1-ease(8,11,j))
                            limit=.914 if j==6 else 1.
                            if i==6 and j<8:continue
                            if j==6:limit*=ease(6,9,i)
                            v[k]=lerp(v[k],np.array([x,y*side,z]),release*limit)
                    # It is the long straight double border which later
                    # becomes the outside of the rolling strip.
                    for i in range(6):
                        for j,y in [(11,.839),(12,1.132),(13,edge)]:
                            k=i*27+13+side*j
                            v[k,1]=lerp(v[k,1],y*side,release)
                            v[k,2]=lerp(v[k,2],.009,release)
            # Two straight folds take up the page in the wheel wells.
            # The upper score comes over centre first. Its heel lands
            # behind the end fence, leaving a valley around the spindle.
            for side in [-1,1]:
                action=t+.164*side
                load=ease(2.071,3.148,action)
                turn=ease(2.346,3.892,action)
                flip=ease(3.903,4.811,action)
                pressure=load*(1-ease(4.038,4.668,t))
                if pressure:
                    # Signed distances from the seam. Two rows of stock
                    # remain trapped flat below the forward cascade.
                    foil=np.array([(.017,.012),(.391,.013),(.711,.017),(.897,.019),(.983,.008)])
                    begin=np.array([(.017,.017),(.357,.218),(.579,.026),(.780,.208),(1.112,.043)])
                    end=np.array([(.017,.016),(.238,.417),(.431,.123),(.529,.375),(.773,.162)])
                    swing=lerp(begin,end,turn)
                    wheel=lerp(swing,np.array([(.02,.028),(.402,.126),(.779,.037),(1.012,.266),(1.323,.018)]),flip)
                    length=[-2.563,-2.46,-2.288,-2.125,-1.949,-1.737,-1.535,-1.189]
                    for i in range(8):
                        for j in range(7,14):
                            idx=27*i+13+side*j
                            # Feed the forward and aft ends into the two
                            # hinges. The inner leaves are seated at the
                            # second score while the outer heel rises.
                            u=j-7
                            f=[0,1,1.288,1.584,2,3,4][u]
                            r=min(int(f),3)
                            a=lerp(foil[r],foil[r+1],f-r)
                            b=lerp(wheel[r],wheel[r+1],f-r)
                            hi=[0.,0.,0.,.027,.547,.943,1.,.63][i]
                            y,z=lerp(a,b,hi)
                            x=length[i]-.047*min(1,abs(f-2))*(1-hi)+.046*hi*(u%2)
                            if i>=5:
                                z+=.032*(i==6 and j==12)
                                x-=.071*turn*hi*(j>=12)
                            if i==7:
                                y+=.145;z+=.036
                            curve=pressure*(.51 if i==7 else 1)
                            if i>3 and j==7:curve*=.414
                            v[idx]=lerp(v[idx],np.array([x,y*side,z]),curve)
            # The nose turns as a long, rigid ridge from the centre of
            # the upper foil. Overshoot at the wrist takes a single beat.
            if t<2.417:
                up=ease(.192,1.085,t)
                arc=(.051+.113*up-.106*ease(1.085,1.376,t))*(1-ease(1.376,2.421,t))
                for i in range(3,13):
                    for j in range(-6,7):
                        k=i*27+13+j
                        w=ease(3,8,i)*(1-ease(9,13,i))*(1-.746*ease(2,6,abs(j)))
                        v[k,2]=max(.012,v[k,2]+arc*w)
                        v[k,0]-=.173*arc*w
            # The unused leading border is a stiff, straight rule right
            # up to the first pull on the two corners.
            if t<2.42:
                for side in (-1,1):
                    turn=ease(.551,2.428,t)
                    for i in range(6):
                        for j in range(7,14):
                            idx=27*i+13+side*j
                            x=lerp([-3.196,-2.867,-2.632,-2.445,-2.113,-1.887][i],
                                   [-2.736,-2.511,-2.32,-2.161,-1.956,-1.771][i],turn)
                            y=[.001,.474,.579,.692,.839,1.094,1.302][j-7]
                            point=np.array([x,y*side,.0083])
                            v[idx]=lerp(v[idx],point,(1-ease(1.32,2.411,t))*(1-.34*(i==5)))
            # A single leading rule lies on the table while the four
            # blades open. Keep the two inside edges together until the
            # root of the axle turns clear of the nose in the last snap.
            ledge=ease(2.061,3.189,t)*(1-ease(5.167,5.62,t))
            if ledge:
                for i in range(7):
                    for side in [-1,1]:
                        span=[.989,.989,.989,.971,.912,.939,1.017][i]
                        x=[-2.589,-2.49,-2.318,-2.162,-1.979,-1.771,-1.535][i]
                        for j in range(8,14):
                            idx=27*i+13+side*j
                            a=[.395,.491,.587,.716,.897,1.][j-8]
                            p=np.array([x-.049*(j==13)*ease(2,5,i),side*a*span,.011])
                            if i>3:
                                p[2]+=ease(3,6,i)*[.211,.143,.077,.031,.248,.039][j-8]
                            w=ledge*[1.,1.,1.,.973,.866,.595,.241][i]
                            if i>3:w*=.142+.858*ease(4.081,4.686,t)
                            v[idx]=lerp(v[idx],p,w)
            if t<5.938:
                for i in range(6):
                    left,right=27*i+6,27*i+20
                    tip=(v[left]+v[right])*.5
                    tip[1]=0.
                    for side in [-1,1]:
                        k=27*i+13+side*7
                        v[k]=lerp(v[k],tip+[0.,.00016*side,0.],(1-ease(5.341,5.937,t))*(.228 if i==5 else 1.))
            # Margins turn UNDER the body. Three connected score lines
            # travel in sequence: raise the first ridge, invert the two
            # triangular ends, then swing the foot back under the sill.
            if 1.48<t<6.387:
                for side in [-1,1]:
                    clk=t+.173*side
                    for i in range(7,17):
                        q=i-7
                        x=[-1.179,-.938,-.762,-.577,-.286,.091,.51,.921,1.217,1.495][q]
                        near=[.255,.674,.972,1.,1.,1.,.894,.563,.208,.085][q]
                        orig=np.array([[.826,.048],[1.103,.017],[1.417,.011]])
                        # The ridge is straight on its two main leaves.
                        # Their tips are raised by the two shorter mitres.
                        low=abs(x+.187)
                        inner=lerp(np.array([[.774,.193],[1.031,.053],[1.367,.014]]),
                              np.array([[.778,.359],[1.064,.393],[1.367,.327]]),ease(2.316,2.867,clk))
                        peak=np.array([[.741,.352],[.938,.544],[1.034,.234]])
                        roll=np.array([[.612,.303],[.711,.103],[.407,.028]])
                        flat=np.array([[.508,.326],[.438,.058],[.106,.021]])
                        hood=lerp(inner,peak,ease(2.779,3.228,clk-.19*low))
                        hood=lerp(hood,roll,ease(3.082,3.912,clk-.32*low))
                        hood=lerp(hood,flat,ease(3.736,4.334,clk-.155*low))
                        # The foil takes up length at both ends of the
                        # pleat. Two triangular flaps terminate the scores.
                        raiseTip=ease(2.19,3.29,clk)*(1-ease(3.32,4.19,clk))
                        c=[0.,.127,.119,.096,.019,.014,.088,.174,.138,.014][q]
                        hood[2,1]+=c*raiseTip
                        hood[2,0]-=.69*c*raiseTip
                        hood[1,0]-=.337*c*raiseTip
                        hood[1,1]+=.073*c*raiseTip
                        settle=ease(3.338,4.217,clk)
                        outer=lerp(orig,np.array([[.623,.115],[.785,.043],[.969,.016]]),settle)
                        profile=lerp(outer,hood,near)
                        gather=ease(1.557,2.467,t)*(1-ease(5.51-.822*(i<=8),6.331-.738*(i<=8),t))
                        for j,(y,z) in enumerate(profile,11):
                            k=27*i+13+side*j
                            # The leading dart is carried back as the
                            # aft one folds forward along the same axis.
                            cx=x+settle*((-.139*x)-.003)*(j-11)/2
                            w=gather*(.011 if i in (7,16) else .567 if i in (8,15) else 1.)
                            if j==11:w*=[0,0,.091,.49,.86,.71,.27,.033,0,0][q]
                            if j==12:w*=[0,.071,.584,1.,1.,1.,.754,.49,.032,0][q]
                            if j==13:w*=[0,.333,.819,1.,1.,1.,.915,.671,.079,0][q]
                            if i>=13:w*=1-.974*ease(4.037,5.269,t)*ease(12,14,i)
                            v[k]=lerp(v[k],np.array([cx,side*y,z]),w)
                        if i in (10,11,12,13):
                            start=27*i+13+side*8
                            p,r=v[start],v[start+side*3]
                            for j,vv in [(1,.288),(2,.584)]:
                                idx=start+j*side
                                pt=lerp(p,r,vv)
                                pt[1]+=side*(.005 if j==1 else -.004)
                                v[idx]=lerp(v[idx],pt,gather)
            # Leave the far wheel stock on the table while the first
            # pair of suspension joints turn. Only the centre dart is
            # raised. It consumes a little length at the end of the
            # engine cover, keeping the outer register square.
            panel=ease(1.832,2.589,t)*(1-ease(5.388,5.921,t))
            if panel:
                lift=ease(3.12,5.161,t)
                toe=1.394+.174*lift
                reach=1.247-.112*lift
                for i in range(14,21):
                    x=toe+[-.681,-.32,0,.277,.566,.889,1.287][i-14]
                    for j in range(-13,14):
                        k=27*i+13+j
                        vj=abs(j)
                        outside=ease(5,10,vj)
                        line=np.interp(vj,[0,1,4,5,6,7,8,11,12,13],
                                [0,.051,.123,.17,.247,.366,.533,.72,.851,1])
                        factor=lerp(ease(15.77,17.883,i),ease(13,16,i),outside)
                        level=.0087+.00021*abs(j)
                        z=level+.084*max(0,1-vj/5)*max(0,18-i)
                        target=np.array([x,math.copysign(line*reach,j),z])
                        v[k]=lerp(v[k],target,panel*factor)


            # Straightedge fold. Start with two straight free edges.
            # Carry the entire side between the axle stations up on one
            # hinge, keeping the printed margin square to the table.
            # The return at each end is a triangle, scored at its tip.
            straight=ease(1.451,2.356,t)*(1-ease(3.302,3.65,t))
            if straight:
                for side in (-1,1):
                    clock=t+.092*side
                    draw=ease(2.321,3.246,clock)
                    lift=ease(2.635,3.322,clock)
                    close=ease(3.224,3.765,clock)
                    edge=1.262-.135*draw-.411*close
                    zedge=.011+.228*lift-.173*close
                    # The die spans three ruled bands. The middle line
                    # describes a single ridge from the intake back.
                    for i in range(21):
                        peak=max(.0,min(1.,(i-5)/3.,(17-i)/4.))
                        right=1-ease(14,17,i)
                        first=ease(3,5.5,i)
                        w=straight*(1-(1-right)*ease(2.672,3.324,clock))
                        sz=lerp(.012,.228,peak)
                        line=[(.746-.068*draw,sz+peak*(.134*draw-.067*close)),
                              (edge-.281+.107*lift-.028*close, .012+peak*(.053+.46*draw-.319*close)),
                              (edge,lerp(.009,zedge,peak))]
                        for j,(yy,zz) in enumerate(line,11):
                            idx=27*i+13+side*j
                            a=w
                            if j==11:a*=.298*(1-ease(11,13,i))
                            if j==12:a*=.862*(1-ease(12,15,i))
                            # The foremost locking fold stays below
                            # the four blades along their full width.
                            if not first:
                                yy=lerp(yy,[.705,.904,.993][j-11],draw if j<13 else lift)
                                zz=.0086
                            if j==13 and i<=7:
                                yy-=lift*(1-peak)*.114*first
                            v[idx,1:]=lerp(v[idx,1:],np.array([yy*side,zz]),a)
            # A pair of straight valley folds carry each intake. The
            # underside is pushed behind the overhang before the outer
            # margin returns, so the roof keeps its shape as the plan
            # rises below it. The panel centres share a common tangent.
            clamp_roof=ease(-1.128,-.09,t)*(1-ease(4.462,5.48,t))
            if clamp_roof:
                for side in [-1,1]:
                    clk=t+.083*side
                    lid=ease(.214,1.116,clk)
                    start=ease(1.094,2.461,clk)
                    seal=ease(2.461,4.247,clk)
                    for i in range(7,16):
                        d=i-7
                        x0=[-1.178,-.858,-.863,-.689,-.374,.001,.412,.827,1.117][d]
                        height=[.109,.326,.578,.566,.546,.516,.428,.202,.059][d]
                        y0=[.468,.557,.655,.657,.649,.614,.539,.488,.442][d]
                        h=height-(1-lid)*[0,.065,.167,.14,.122,.092,.084,.017,0][d]
                        y=y0-(1-lid)*.031
                        px=x0+(1-lid)*.059
                        gap=[.0,.042,.104,.095,.073,.041,.016,.022,0][d]
                        foot=[.086,.202,.341,.334,.326,.295,.179,.091,.036][d]
                        inward=.028+.086*seal
                        shoulder=np.asarray([px+.036,(y-.261)*side,h-.007])
                        upper=np.asarray([px,y*side,h])
                        lower=np.asarray([px+gap,(y+.029-inward)*side,
                                  max(.011,h-(height-foot)*(.79+.21*lid))])
                        if i==8:
                            # Bury the lower triangle behind the first
                            # upper corner to leave an actual intake.
                            shoulder[0]+=.067
                            upper[0]+=.055
                            lower[0]+=.014
                        for j in range(6,12):
                            k=i*27+13+side*j
                            if j==6:target=shoulder+[.036,-.119*side,-.217]
                            elif j==7:target=shoulder
                            else:target=lerp(upper,lower,[0,.288,.584,1][j-8])
                            share=[.129,.832,1,1,1,1,.911,.613,.013][d]
                            if j==6:share*=.775*(1-ease(10,12,i))
                            if j==7:share*=1-.891*ease(11,13,i)
                            if j==11:share*=.961
                            if i>12:share*=.326+.674*start
                            target[2]=max(target[2],.009)
                            v[k]=lerp(v[k],target,share*clamp_roof)
            # Keep one ruled strip flat under the wing while the longer
            # diagonal rolls under the sill. In the middle station the
            # foil hinges on a straight top rail, with a triangular dart
            # at each end to take up the spare width.
            rule=ease(2.738,3.322,t)*(1-ease(4.338,5.155,t))
            if rule:
                for side in [-1,1]:
                    clk=t+.041*side
                    flip=ease(3.307,3.818,clk)
                    drop=ease(3.615,4.227,clk)
                    plate=lerp(np.asarray([[.924,.511],[1.125,.257]]),
                               np.asarray([[.879,.499],[.842,.143]]),flip)
                    plate=lerp(plate,np.asarray([[.628,.106],[.324,.011]]),drop)
                    begin=np.asarray([[.836,.061],[.989,.0096]])
                    end=np.asarray([[1.023,.057],[1.239,.035]])
                    for i in range(4,17):
                        u=clamp((i-7)/2)
                        b=clamp((i-12)/4)
                        start=lerp(begin,plate,u)
                        goal=lerp(start,end,b)
                        for j in (12,13):
                            k=27*i+13+j*side
                            y,z=goal[j-12]
                            if i==4:z=.009
                            retain=rule*(.947 if j==13 else .848)
                            if i==16:retain*=.617
                            if i in (6,7) and j==12:z=.156
                            v[k,1:]=lerp(v[k,1:],np.array([side*y,z]),retain)
                        if i<8:
                            h=[.041,.143,.194,.182][i-4]
                            for j,q in zip([8,9,10,11],(0,.288,.584,1)):
                                k=27*i+13+side*j
                                aim=lerp(np.asarray([.396,h]),np.asarray([.653,.021]),q)
                                aim[0]*=side
                                v[k,1:]=lerp(v[k,1:],aim,rule*(1-.591*(i==7)))
            # Raise the narrow engine cover from a single triangular fold.
            # The stock at the seat goes down first. The adjacent edge
            # then stands vertically behind it and hinges over the car.
            fin=ease(2.132,3.197,t)*(1-ease(4.738,5.799,t))
            if fin:
                hinged=ease(2.487,3.65,t)
                for i in range(9,19):
                    px,h=[(-.684,.657),(-.502,.472),(-.201,.417),
                          (.013,.733),(.39,.986),(.811,.727),(1.083,.56),
                          (1.344,.399),(1.649,.224),(1.934,.037)][i-9]
                    live=fin*[.481,.883,1,1,1,1,1,.889,.537,.154][i-9]
                    wave=(1-hinged)*clamp((i-10)/3.)
                    h-=wave*.321
                    px+=wave*.094
                    if i>=12:
                        dy=[0,.073,.094,.115,.136,.166,.249]
                        dz=[0,-.078,-.101,-.124,-.148,-.244,-.418]
                    else:
                        dy=[0,.078,.104,.131,.157,.179,.275]
                        dz=[0,.049,.062,.076,.089,-.007,-.152]
                    for j in range(-6,7):
                        idx=27*i+13+j
                        v0=abs(j)
                        z=max(.009,h+dz[v0]*min(1.,h/.623))
                        target=np.array([px+.009*v0,math.copysign(dy[v0],j),z])
                        v[idx]=lerp(v[idx],target,live*(.978 if v0<5 else (.84 if v0==5 else .469)))
            # The first transverse crease lifts both intake roofs. Hold
            # them up as a pair of matched planes, pass the free edge
            # through vertical, then fold it back into the shadow.
            lock=ease(1.376,1.811,t)*(1-ease(4.237,4.697,t))
            if lock:
                for side in (-1,1):
                    when=t+.048*side
                    kick=ease(1.716,2.808,when)
                    snap=ease(2.617,3.424,when)
                    hold=ease(3.594,4.206,when)
                    for i in range(7,16):
                        px=[-1.163,-.985,-.781,-.608,-.306,.057,.471,.875,1.17][i-7]
                        u=clamp((px+.811)/1.638)
                        low=[.384,.247,0,0,0,0,.026,.119,.237][i-7]
                        fix=[.324,.197,1.,1.,1.,1.,.942,.698,.245][i-7]
                        h=.576+.083*kick-.057*snap-.048*hold-.127*u-low
                        a=.322+.071*kick-.011*hold-.036*u
                        dz=.031+.105*kick-.109*snap
                        rail=np.array([px+.058,a*side,h-dz])
                        top=np.array([px,(a+.259-.024*kick+.041*snap)*side,h])
                        # Bend along the score in a plane normal to the
                        # lid. The toe of this fold is free to turn in.
                        theta=1.053+.639*kick+.519*snap-.193*hold-.227*(i==9)
                        tangent=np.array([.23,side*cos(theta),-sin(theta)])
                        lip=top+.072*tangent
                        turn=top+.152*tangent
                        base=top+.261*tangent
                        if i==8:
                            rail[0]+=.038;rail[1]*=1.013
                            top[0]+=.083;top[1]*=.964
                            lip[0]+=.078;turn[0]+=.061;base[0]+=.041
                        for j in range(7,12):
                            idx=27*i+13+side*j
                            dest=[rail,top,lip,turn,base][j-7]
                            dest[2]=max(.012,dest[2])
                            v[idx]=lerp(v[idx],dest,lock*fix)
            # A long Z return pulls the ruled edge of the plan along the
            # desk. Use the same transverse score on all twenty bays. The
            # unsupported central leaf turns behind the intake at the lock.
            slide=ease(1.82,2.413,t)*(1-ease(4.419,5.204,t))
            width=1.262-.176*ease(2.564,3.158,t)-.156*ease(3.432,4.194,t)
            if slide:
                for side in (-1,1):
                    clock=t+.046*side
                    crest=ease(2.583,3.25,clock)
                    tuck=ease(3.491,4.124,clock)
                    for i in range(21):
                        bay0=max(0.,min(1.,(i-6)/3.,(16-i)/4.))
                        bay1=max(0.,min(1.,(i-2)/4.,(9-i)/3.))
                        h=.013+.041*bay1+.096*bay0+.112*bay0*crest-.174*tuck*bay0
                        lip=width-.303+.052*crest*bay0-.065*tuck*bay0
                        if i>=13 or i<=7:lip=max(lip,abs(v[27*i+13+side*11,1])+.044)
                        for j,y,z,weight in [(12,lip,h,.991),(13,width,.009,1)]:
                            n=27*i+13+side*j
                            v[n,1:]=lerp(v[n,1:],np.array([side*y,z]),weight*slide)
            # Retain the narrow waist after the shelf comes down.
            # The last move pivots the top edge towards the table and
            # pulls the printed end under the car to meet the floor.
            draw=ease(4.237,4.696,t)*(1-ease(4.697,5.161,t))
            if draw:
                for side in (-1,1):
                    for i in range(7,15):
                        y,z,yy,zz=[
                            (.785,.091,.951,.018),(.746,.168,.779,.011),
                            (.735,.243,.596,.011),(.718,.21,.52,.012),
                            (.695,.202,.499,.012),(.686,.203,.506,.012),
                            (.689,.167,.632,.011),(.698,.091,.843,.011)][i-7]
                        for j,py,pz in ((12,y,z),(13,yy,zz)):
                            n=27*i+13+side*j
                            a=draw*(.661 if i in (7,14) else 1)
                            v[n,1:]=lerp(v[n,1:],np.array([side*py,pz]),a)
            # The nose is an open book at the first exposure. Two
            # facing lips rise from the lower centre score, meet along
            # the spine, and ring back once as the lower blade locks.
            press=(.299+.184*ease(-.017,.431,t))*(1-ease(.68,1.064,t))
            if press:
                for i in range(4,10):
                    x=stations[i][0]
                    p=[.872,1.,1.,1.,.935,.342][i-4]*press
                    low=[.264,.249,.22,.198,.205,.226][i-4]
                    w=[.083,.107,.138,.159,.187,.208][i-4]
                    top=[.309,.342,.381,.406,.399,.373][i-4]
                    for j in range(-6,7):
                        idx=27*i+13+j
                        k=abs(j)
                        width=[0,.44,.618,.779,1,1.38,1.421][k]*w
                        high=min(top,low+.09)
                        z=[low,high,high+.017,high+.033,high+.057,
                           max(.176,low-.043),.069+.088*ease(7,9,i)][k]
                        if k==6 and i==4:z=.161
                        target=np.array([x+.006*k,math.copysign(width,j),z])
                        v[idx]=lerp(v[idx],target,p)
            # The unloaded fibres carry the prow past its seat at
            # 1.08 s. The two cheeks spring back as the fourth foil
            # strikes its stop a fraction of a second later.
            spring=ease(.789,1.076,t)*(1-ease(1.086,1.347,t))
            if spring:
                for i in range(4,10):
                    for j in range(-6,7):
                        idx=27*i+13+j
                        weight=spring*[.16,.61,.92,1.,.673,.22][i-4]
                        v[idx,2]+=weight*[.077,.073,.071,.069,.067,.042,.016][abs(j)]
                        v[idx,1]*=1-.092*weight
            guide=v.copy()
            square=ease(-1.223,-.321,t)*(1-ease(4.219,4.64,t))
            bands=np.flatnonzero(abs(subcol-13)==13)
            if t<4.625:
                reach=1.302-.04*ease(1.398,2.38,t) if t<2.38 else width
                guide[bands,1]=lateral[bands]*reach
                guide[bands,2]=.009
            # The margin is a long hinged tab. Rotate the printed
            # title around the straight score at the foot of the sill.
            # At each end a pair of narrower triangular gussets returns
            # the tab to the wheel stock, which stays down on the desk.
            roll=ease(2.108,2.706,t)*(1-ease(4.102,4.823,t))
            if roll:
                for side in (-1,1):
                    clk=t+.074*side
                    rise=ease(2.454,3.469,clk)
                    flip=ease(3.233,4.123,clk)
                    turn=.041+1.267*rise+.727*flip
                    y0=.947-.038*rise+.015*flip
                    z0=.042+.056*rise-.014*flip
                    for i in range(5,17):
                        span=clamp(min((i-5)/4.,(16-i)/4.))
                        m=roll*span
                        if not m:continue
                        start=27*i+13+side*12
                        x=v[start,0]
                        root=np.array([x,y0*side,z0])
                        tip=root+np.array([0,side*cos(turn),sin(turn)])*(.337-.057*flip)
                        tip[2]=max(.011,tip[2])
                        v[start]=lerp(v[start],root,m)
                        v[start+side]=lerp(v[start+side],tip,m)
                        guide[start+side]=v[start+side]

            # The long leading edge draws into the lowest wing return
            # in time with the four snapping chords. The two outside
            # corners converge on the endplate, then roll underneath.
            rollup=ease(.289,1.351,t)*(1-ease(1.812,3.304,t))
            if rollup:
                for side in (-1,1):
                    for i in range(6):
                        pull=rollup*[1.,1.,1.,.772,.418,.098][i]
                        for j in range(7,14):
                            k=i*27+13+side*j
                            progress=[0,.454,.551,.647,.789,.932,1.006][j-7]
                            width=progress+.27*(i/5.)*(j-7)/6.
                            rim=[-2.653,-2.494,-2.342,-2.215,-2.073,-1.876][i]+[.094,.075,.049,.025,.005,0][i]*progress
                            height=[.036+.013*progress,.012,.009,.009,.009,.009][i]
                            dest=np.array([rim,width*side,height])
                            v[k]=lerp(v[k],dest,pull)
                            if j==13:guide[k]=v[k]
            # The free sides close into two opposing reverse folds.
            # Pinch the middle under the tub and the corners under the
            # two front blades. The triangular ends are the stock for
            # the tyres. Their inked borders will come over last.
            apron=ease(1.71,3.286,t)*(1-ease(4.705,5.144,t))
            if apron:
                for side in (-1,1):
                    for i in range(9):
                        x=[-2.637,-2.478,-2.339,-2.189,-2.005,-1.808,-1.593,-1.341,-1.062][i]
                        a,b,c,d,h,g=[
                        (.407,.675,.897,1.099,.019,.023),
                        (.314,.541,.709,.882,.016,.014),
                        (.237,.439,.561,.708,.016,.017),
                        (.189,.274,.381,.497,.028,.013),
                        (.127,.215,.319,.243,.146,.205),
                        (.108,.196,.289,.223,.185,.277),
                        (.119,.231,.347,.353,.169,.266),
                        (.352,.487,.582,.627,.137,.237),
                        (.552,.636,.764,.818,.107,.229)][i]
                        influence=apron*(1-ease(3.648,4.697,t)*ease(5.24,7.,i))*(.651 if i==8 else 1.)
                        for j in range(7,14):
                            idx=27*i+13+side*j
                            if j==7:continue
                            value=clamp((j-8)/3.)
                            y=lerp(a,b,value)
                            z=.012+(.032*ease(3,6,i)+.117*ease(5.4,8,i))*(1-value)
                            if j==12:y,z=c,h
                            if j==13:y,z=d,g
                            px=x+.034*value+.027*(j==12)-.013*(j==13)
                            if i>=7 and j<=11:continue
                            v[idx]=lerp(v[idx],np.array([px,side*y,z]),influence)
                            if j==13:guide[idx]=v[idx]
            # Two corner folds travel the full width of the tail. The
            # apex of each leaf follows a circle centred on the scored
            # diagonal, closing to a dart behind the rising headrest.
            tail=ease(1.376,1.815,t)*(1-ease(3.648,4.237,t))
            if tail:
                for i in range(13,21):
                    s=stations[i][0]-stations[15][0]
                    x=1.17+.86*min(0,s)+.948*max(0,s)
                    frac=tail*[.185,.713,1.,1.,1.,1.,1.,1.][i-13]
                    for j in range(-13,14):
                        idx=i*27+13+j
                        side=np.sign(j)
                        step=t+.128*side
                        # From the shoulder to the axle the unrolled
                        # strip remains one ruled panel. A shallow diagonal
                        # under the rear corners takes up the end of the
                        # print before that long edge closes over the rim.
                        span=reach
                        y=abs(developed[idx,1])*.5*span
                        h=.016
                        if i<=15:h+=max(0,.43-.23*(i-13))*max(0.,1.-abs(j)/8.)
                        heel=span*.506
                        lip=max(0,y-heel)
                        skew=.023+.586*ease(1.828,2.881,step)+.338*ease(2.882,3.345,step)
                        skew*=1-.451*ease(3.313,3.649,step)
                        z=h+lip*sin(skew)
                        py=y-lip*(1-cos(skew))
                        fold=2.109*ease(2.718,3.694,step)
                        u=.564*span
                        length=1.193
                        c,d=u/math.hypot(u,length),length/math.hypot(u,length)
                        dist=max(0.,c*(x-1.557)+d*(py-span))
                        back=dist*(1-cos(fold))
                        target=np.array([x-c*back,(py-d*back)*side,z+.654*dist*sin(fold)])
                        v[idx]=lerp(v[idx],target,frac)
                        if abs(j)==13:guide[idx]=v[idx]

            # The two long margins stay on the oak until a pair of
            # diagonal scores lift a mitred tab between the axles. The
            # shoulder at station ten and its mate at twelve carry the
            # short top edge. The unused stock stays with the wheels.
            flap=ease(1.376,1.812,t)*(1-ease(3.648,4.237,t))
            if flap:
                for side in (-1,1):
                    step=t+.116*side
                    sweep=ease(2.239,2.787,step)
                    vertical=ease(2.765,3.256,step)
                    snap=ease(3.254,3.668,step)
                    width=1.295-.013*sweep-.014*vertical-.009*snap
                    for i in range(1,21):
                        spine=[-2.611,-2.476,-2.319,-2.159,-1.992,-1.813,-1.583,-1.265,-.951,-.757,-.572,-.263,.089,.488,.889,1.158,1.422,1.735,2.014,2.34,2.728][i]
                        wedge=clamp(min((spine+1.583)/1.011,(1.422-spine)/1.333))
                        roof=clamp(min((spine+1.265)/.508,(1.158-spine)/.67))
                        ybase=.814-.148*wedge
                        zbase=.012+wedge*(.247+.025*sweep+.044*vertical-.124*snap)
                        zbase+=.036*roof
                        # A continuous diagonal from each of the two
                        # registration marks to the outside corner.
                        top=(.001+.411*sweep+.337*vertical-.451*snap)*wedge
                        inset=(.032+.057*sweep+.311*vertical-.05*snap)*wedge
                        peak=width-inset
                        for j in range(7,14):
                            idx=27*i+13+side*j
                            x=spine+.07*(j>=12)*wedge
                            if j<=11:
                                if i<7 and j==7:continue
                                u=[0.,.503,.646,.795,1.][j-7]
                                y=lerp(.009 if i<=6 else .285,ybase,u)
                                z=.012
                                # Straight ridge and a recessed cheek
                                # running into the triangular reverse.
                                if i>=7:
                                    ridge=.012+.536*roof+.031*sweep*roof+.123*(1-roof)*wedge
                                    y0=.391-.041*vertical
                                    y1=.648+.021*sweep-.051*snap
                                    ps=clamp((j-8)/3.)
                                    h=lerp(ridge,zbase,ps)
                                    lip=lerp(y1,ybase,ps)
                                    if j==7:lip=y0;h=ridge-.035
                                    x+=roof*lerp(-.039,.05,u)
                                    z=lerp(z,max(.012,h),clamp(roof*1.057+.242*wedge))
                                    y=lerp(y,lip,roof)
                            elif j==12:
                                y=1.038-(.103+.035*vertical+.049*snap)*wedge
                                z=.013+wedge*(.148+.026*sweep+.246*vertical-.291*snap)
                            else:
                                y=peak
                                z=.014+top
                            if i>=14 and 8<=j<=11:
                                y=lerp(.587,.814,clamp((j-8)/3.))
                            if i<7 and j<=11:
                                u=clamp((developed[idx,1]*side-.465)/.879)
                                y=ybase*u
                                z=.012
                            if i==7 and j<=10:x+=.068
                            if i>13 and j==7:continue
                            if i==7 and j==7:continue
                            if i==8 and j==7:continue
                            share=flap*clamp(i/3.)
                            v[idx]=lerp(v[idx],np.array([x,y*side,z]),share)
                            if j==13:guide[idx]=v[idx]
            # The upper pair of corner leaves retain their width as
            # the middle of the drawing disappears into the waist.
            # Close the first score on the desk. The second kicks up
            # at the axles and forms the two opening roller creases.
            hold=ease(3.304,3.648,t)*(1-ease(4.697,5.161,t))
            if hold:
                for side in (-1,1):
                    step=t+.081*side
                    fall=ease(3.504,4.218,step)
                    nip=ease(4.187,4.684,step)
                    for i in range(8):
                        x=[-2.641,-2.475,-2.314,-2.166,-1.99,-1.812,-1.578,-1.273][i]
                        n=clamp((i-3)/2.)
                        factor=1-.17*(i==7)
                        for j in range(8,14):
                            idx=27*i+13+side*j
                            u=clamp((abs(developed[idx,1])-.452)/.886)
                            y=(.764-.122*fall-.031*nip)*u
                            z=.010+.024*n*(1-u)
                            y+=.078*(i==7)
                            if j==12:
                                y+=.241-.061*fall
                                z+=n*(.082*fall+.056*nip)*factor
                            if j==13:
                                y+=.499-.177*fall-.038*nip
                                z+=.011*fall+.036*n*nip
                            a=hold*(.661 if i==7 else 1.)
                            if i==7 and j<11:a*=.274
                            v[idx]=lerp(v[idx],np.array([x,y*side,z]),a)
                            if j==13:guide[idx]=v[idx]
            stiff=ease(-1.237,-.338,t)*(1-ease(4.788,5.42,t))
            thick=((abs(subcol-13)>=5)&(abs(subcol-13)<=7))|(abs(subcol-13)>=12)
            active=(rows[tip0]>=8)&(rows[tip1]<=14)&thick[tip0]&thick[tip1]
            minimum=active*.867*paper_span
            for it in range(488):
                edge=v[tip1]-v[tip0]
                size=np.sqrt(np.einsum('ij,ij->i',edge,edge))
                over=np.maximum(0,1-paper_span/np.maximum(size,1e-8))
                if stiff and it<326:
                    over+=.066*stiff*np.minimum(0,1-minimum/np.maximum(size,1e-8))
                pull=edge*(over/elastic)[:,None]
                opposed=np.stack([np.bincount(tip0,q,minlength=len(v))-np.bincount(tip1,q,minlength=len(v)) for q in pull.T],axis=-1)
                v+=.312*freedom[:,None]*opposed+.000037*(guide-v)
                v[:,1]=lateral*np.maximum(v[:,1]*lateral,.0001)
                v[:,2]=np.maximum(v[:,2],.0062)
                if t<5.581:v[bay,1]=guide[bay,1]
                v[fixed]=guide[fixed]
                if square and it<482:v[bands,1:]+=.614*square*(guide[bands,1:]-v[bands,1:])
            # The inner bevel of the front pleat lies flat once the axle
            # is set, with the unused paper along the hidden underside.
            if t>5.84:
                flatten=ease(5.849,6.309,t)
                for i in range(5,10):
                    for side in [-1,1]:
                        start=27*i+13+side*8
                        x=v[start];y=v[start+side*3]
                        for j,q in [(1,.288),(2,.584)]:
                            n=start+side*j
                            v[n]=lerp(v[n],lerp(x,y,q),flatten)
            # The front corners slip beneath the low blade stack.
            # Each is gathered into a flat tapered return whose other
            # end stops at the pivot of the rising front tyre.
            heading=ease(2.083,3.759,t)*(1-ease(4.704,5.371,t))
            if heading:
                heading*=(1-flap)*(1-hold)
                for side in (-1,1):
                    for i in range(7):
                        h=heading*(1-i/6.)**1.56
                        for j in range(8,14):
                            idx=27*i+13+j*side
                            v[idx,1]*=1-.437*h
                            v[idx,2]+=.0049*h*max(0,j-11)
            # A reverse fold takes each rear corner in towards the
            # centre of the drawing. The second crease starts halfway
            # up the leaf. Both triangular ends then move as planes.
            if 1.87<t<5.938:
                for side in (-1,1):
                    clk=t+.116*side
                    sweep=ease(3.76,4.081,clk)*(1-ease(5.091,5.778,clk))
                    unwind=ease(4.711,5.152,t)
                    angle=lerp(2.926,2.894,unwind)*sweep
                    wrist=lerp(.068,-.287,unwind)*sin(angle)
                    corner=v[16*27+13+side*13].copy()
                    tab=v[20*27+13+side*6]
                    n=np.array([abs(corner[1]-tab[1]),side*(tab[0]-corner[0])])
                    n/=np.linalg.norm(n)
                    reach=(v[20*27+13+side*13,:2]-corner[:2])@n
                    for i in range(16,21):
                        for j in range(7,14):
                            k=27*i+13+j*side
                            d=max(0.,(v[k,:2]-corner[:2])@n)
                            first=min(lerp(.505,.493,unwind)*reach,d)
                            second=d-first
                            v[k,:2]-=(first*(1-cos(angle))+second*(1-cos(wrist)))*n
                            v[k,2]+=first*sin(angle)+second*sin(wrist)
            extended=[tuple(p) for p in v]
        return extended
    rest=returns(net(-3,True),-3,True)
    faces=[]
    for i in range(len(stations)-1):
        for j in range(26):
            # The leading edge folds back to the two sides of the spine.
            # The folds form open bays below the cantilevered nose. The
            # shoulders are joined continuously across the cockpit station.
            if i<=5 and j in (6,19):continue
            a=i*27+j;b=a+27
            if (i+j)%2==0:faces+=[(a,b,b+1),(a,b+1,a+1)]
            else:faces+=[(a,b,a+1),(a+1,b,b+1)]
    tri=np.array(faces)
    tip0,tip1=np.unique(np.sort(np.vstack([tri[:,[0,1]],tri[:,1:],tri[:,[2,0]]]),axis=1),axis=0).T
    developed=np.asarray(rest)
    paper_span=1.009*np.linalg.norm(developed[tip1]-developed[tip0],axis=1)
    rows,subcol=np.divmod(np.arange(len(rest)),27)
    fixed=(rows<=3)&(abs(subcol-13)<=6)
    bay=(rows<=6)&(abs(subcol-13)==7)
    lateral=np.sign(developed[:,1])
    freedom=np.ones(len(rest))
    freedom[rows<5]=.268
    freedom[(rows>=7)&(abs(subcol-13)==6)]=.542
    freedom[fixed]=0
    elastic=freedom[tip0]+freedom[tip1]+.00065
    # The paper crown is part of the original sheet. Subdivide only
    # the long edges between the cowl and the headrest, including shared
    # diagonals. The two sides terminate with a fan at the cockpit rail.
    # In the open plate each new point is on its original printed edge.
    source_count=len(rest)
    splits={};links=[]
    def scored_edge(a,b):
        if abs(a%27-13)==abs(b%27-13)==5:return []
        if b<a:return scored_edge(b,a)[::-1]
        if (a,b) not in splits:
            splits[a,b]=[source_count+len(links)+k for k in range(3)]
            links.extend((a,b,u) for u in [.25,.5,.75])
        return splits[a,b]
    basefaces=faces
    faces=[]
    for f in basefaces:
        rs=[v//27 for v in f]
        if min(rs)<10 or max(rs)>13 or max(abs(v%27-13) for v in f)>5:
            faces.append(f);continue
        j=next(n for n in range(3) if rs.count(rs[n])==1)
        a,b,c=(f[(j+k)%3] for k in range(3))
        left=scored_edge(a,b)+[b];right=scored_edge(a,c)+[c]
        if len(left)==1:
            faces.extend((x,b,y) for x,y in zip([a]+right,right))
        elif len(right)==1:
            faces.extend((x,y,c) for x,y in zip([a]+left,left))
        else:
            faces.append((a,left[0],right[0]))
            for k in range(3):
                faces.extend([(left[k],left[k+1],right[k+1]),(left[k],right[k+1],right[k])])
    u,v,g=zip(*links)
    m0=np.array(u);m1=np.array(v);gain=np.array(g)[:,None]
    def detailed(coords):
        c=np.asarray(coords)
        return np.vstack((c,lerp(c[m0],c[m1],gain)))
    points=detailed(np.column_stack((rows,subcol-13)))
    station_x,signed=points.T
    rest=detailed(rest)
    tri2=np.array(faces)
    pairs=np.unique(np.sort(np.vstack([tri2[:,[0,1]],tri2[:,1:],tri2[:,[2,0]]]),axis=1),axis=0)
    P,Q=pairs.T
    brim=(station_x>=10)&(station_x<=13)&(np.abs(signed)<=5)
    give=(station_x>=8)&(station_x<18)&(np.abs(signed)<=6)
    P,Q=pairs[give[P]|give[Q]].T
    size2=np.linalg.norm(rest[P]-rest[Q],axis=1)*1.017
    # A sequence of transverse reverse folds. The brow tips up and
    # over the dark line on the drawing, then the headrest tucks under.
    foldpos=np.array([-.364,-.281,-.202,-.133,-.104,-.066,.017,.113,.182,.259,.377,.494,.606])
    foldht=np.array([.563,.551,.557,.611,.692,.78,.841,.853,.791,.722,.819,.903,.989])
    fraction=np.clip((station_x-10)*4,0,12)
    top=np.interp(fraction,np.arange(13),foldht)
    xx=np.interp(fraction,np.arange(13),foldpos)
    across=abs(signed)
    along=np.interp(fraction,np.arange(13),[0,0,.013,.233,.841,1,1,1,.922,.613,.864,1,1])
    lineY=np.interp(across,[0,1,2,3,4,5],[0,.081,.109,.133,.15,.219])
    lineZ=np.interp(across,[0,1,2,3,4,5],[0,.014,.036,.064,.104,.213])
    maskweight=np.interp(across,[0,1,2,3,4,5],[1,1,1,1,.938,.19])*brim
    compliant=np.where(give,.822,.0)
    compliant[(across<1.27)&brim]=.025
    compliant[(across<.5)&brim]=.007
    compliant[(station_x>=12.5)&(station_x<=13)&(across<=1.27)]=.047
    wgt=compliant[P]+compliant[Q]+.0004
    @lru_cache(None)
    def poses(t):
        if 4.237<t<4.697:
            # A rigid turn over the whole width of the sill. Move both
            # endpoints on arcs. The intermediate ridge rises in front
            # of the inner fold while the title turns to face the oak.
            u=(t-4.237)/.46
            pa,pb=poses(4.237),poses(4.697)
            shape=lerp(pa,pb,u)
            hinges=[4.237,4.363,4.475,4.581,4.697]
            py=np.interp(t,hinges,[.744,.656,.604,.674,.746])
            pz=np.interp(t,hinges,[.012,.077,.176,.314,.221])
            phi=np.interp(t,hinges,[1.372,.428,-.487,-1.493,-2.311])
            for side in (-1,1):
                for i in range(7,15):
                    j=27*i+13+side*12
                    share=[.137,.834,.989,1.,1.,.987,.783,.075][i-7]
                    centre=np.array([py*side,pz])
                    edge=centre+.302*np.array([side*cos(phi),sin(phi)])
                    edge[1]=max(edge[1],.014)
                    for k,dest in [(j,centre),(j+side,edge)]:
                        shape[k,1:]=lerp(shape[k,1:],dest,share)
            guide=shape[:source_count].copy()
            movable=(np.abs(subcol-13)>=12)&(rows>=6)&(rows<=15)
            ix=movable[tip0]|movable[tip1]
            aa,bb=tip0[ix],tip1[ix]
            distance=paper_span[ix]
            bail=movable.astype(float)
            weight=bail[aa]+bail[bb]
            for step in range(447):
                path=shape[bb]-shape[aa]
                length=np.sqrt(np.einsum('ij,ij->i',path,path))
                offset=path*(np.maximum(0,1-distance/np.maximum(length,.00001))/weight)[:,None]
                tension=np.stack([np.bincount(aa,r,minlength=source_count)-np.bincount(bb,r,minlength=source_count) for r in offset.T],axis=1)
                shape[:source_count]+=.291*bail[:,None]*tension+.000027*(guide-shape[:source_count])
            return shape
        cloud=detailed(returns(net(t),t))
        # Fold the channel behind the cockpit into an air inlet. The
        # two new shoulders are the same edge on the folded sheet and
        # on the drawing, including the recessed face under the brow.
        cabin=ease(1.821,3.267,t)*(1-ease(4.811,6.381,t))
        if cabin:
            lock=ease(3.147,5.161,t)
            k=np.array([9.,9.8,10.,10.5,11.,11.5,11.75,12.,12.25,12.5,12.75,13.,14.,15.])
            t0=np.interp(station_x,k,[-.681,-.52,-.485,-.332,-.198,-.042,.029,.111,.184,.184,.163,.246,.698,1.163])
            h0=np.interp(station_x,k,[.584,.527,.467,.397,.383,.391,.428,.538,.575,.648,.709,.742,.62,.431])
            rim=np.interp(station_x,k,[.543,.559,.561,.562,.562,.557,.556,.561,.542,.539,.537,.531,.487,.361])
            slide=np.interp(station_x,k,[0.,0.,0.,0.,0.,0.,0.,0.,.761,1.,1.,1.,.835,.472])
            h0+=slide*(.168*lock-.078)
            spread=np.interp(across,[0,1,2,3,4,5,6],[0,.065,.108,.148,.17,.196,.254])
            splay=np.interp(across,[0,1,2,3,4,5,6],[1.,1.,.98,.474,.091,.0,.0])
            zref=lerp(rim,h0,splay)-np.maximum(0,across-4)*.103
            axial=lerp(t0,.111+.282*(station_x-12),np.clip((across-2.)*.53,0,1.)*np.clip(np.minimum(station_x-11,14-station_x),0,1))
            marks=np.column_stack([axial+.013*(across-1),np.sign(signed)*spread,zref])
            blend=np.clip(np.minimum((station_x-8.86)*.991,(15.03-station_x)*.939),0,1.)
            blend*=cabin*np.clip((6.-across)*.487,0,1.)
            cloud=lerp(cloud,marks,blend[:,None])
        rise=ease(6.629,7.839,t)
        if cloud.shape[0]>source_count:
            y=lerp(abs(cloud[:,1]),lineY,along)
            ridge=np.clip((station_x-12.23)/.479,0,1)
            y*=1-.138*ridge
            z=top-lineZ*along*(1+.61*ridge)
            z=lerp(z,cloud[:,2],np.clip(.165*across,0,1)*(1-along))
            w=maskweight*rise
            dest=np.column_stack((xx,y*np.sign(signed),z))
            cloud=lerp(cloud,dest,w[:,None])
            absorb=np.clip((station_x-12)/1,0,1)*np.clip((18-station_x)/3,0,1)*np.clip((6.7-across)/3,0,1)
            cloud[:,0]-=absorb*rise*.129*(1.-.796*brim)
            guide=cloud.copy()
            flex=compliant
            denom=wgt
            if cabin:
                free=brim*np.clip((station_x-11.5)*1.889,0,1)
                flex=np.maximum(compliant,free*.638)
                denom=flex[P]+flex[Q]+.0004
            for it in range(2895 if cabin else (922 if rise else 689)):
                chord=cloud[Q]-cloud[P]
                d=np.sqrt(np.einsum('ij,ij->i',chord,chord))
                ratio=np.maximum(0,1-size2/np.maximum(d,1e-8))
                impulse=chord*(ratio/denom)[:,None]
                correction=np.stack([np.bincount(P,r,minlength=len(rest))-np.bincount(Q,r,minlength=len(rest)) for r in impulse.T],axis=-1)
                cloud+=.283*flex[:,None]*correction+(.000009 if cabin else (.000023 if rise else .000051))*(guide-cloud)
                cloud[signed==0,1]=0.
        return cloud
    # Extra longitudinal reverse scores take up the stock at the front
    # axle. Divide each affected triangle along a line on the drawing,
    # retaining a single shared edge where it reaches the next triangle.
    def sidewalls(rest,faces,points,frames):
        tris=np.array(faces)
        edges=np.unique(np.sort(np.vstack([tris[:,(k,(k+1)%3)] for k in range(3)]),axis=1),axis=0)
        flex=np.zeros(len(points))
        rows=np.arange(8,16)
        for side in (-1,1):
            for j in range(7,11):
                flex[rows*27+13+side*j]=1.
        a,b=edges[np.max(flex[edges],axis=1)>0].T
        reach=1.016*np.linalg.norm(rest[a]-rest[b],axis=1)
        for t,p in frames.items():
            if t<0 or t>3.32:continue
            q=p.copy()
            for side in (-1,1):
                for row,weight in zip(rows,[.268,.871,1,1,1,.973,.511,.093]):
                    indices=row*27+13+side*np.arange(6,12)
                    plane=p[indices,1:]*np.array([side,1.])
                    root,edge=plane[0],plane[-1]
                    # Lift the scored intake lip over centre. The upright
                    # and roof share one crease, with the other edge
                    # pivoting on the dark witness at the foot of the wall.
                    theta=np.interp(t,[0,.637,1.376,1.812,2.428,2.755,3.304],[.229,.376,.213,.02,-.317,-.453,.641])
                    theta+=.071*(row-10)
                    mid=root+.242*np.array([cos(theta),sin(theta)])
                    chord=edge-mid
                    leg=max(.001,np.linalg.norm(chord))
                    dx=(leg*leg+.265**2-.249**2)/(2*leg)
                    normal=np.array([-chord[1],chord[0]])/leg
                    top=mid+(dx/leg)*chord+normal*sqrt(max(0,.265**2-dx**2))
                    guide=np.stack([mid,top,lerp(top,edge,.288),lerp(top,edge,.584)])
                    q[indices[1:-1],1:]=lerp(plane[1:-1],guide,weight)*np.array([side,1.])
            for step in range(690):
                delta=q[b]-q[a]
                d=np.linalg.norm(delta,axis=1)
                corr=delta*(np.maximum(0,1-reach/np.maximum(d,1.e-9))/(flex[a]+flex[b]))[:,None]
                shifts=np.stack([np.bincount(a,r,minlength=len(q))-np.bincount(b,r,minlength=len(q)) for r in corr.T],axis=1)
                q+=.279*flex[:,None]*shifts
            frames[t]=q
        return frames
    def relief_mesh(rest,faces,points,frames):
        cut={}
        rules=[]
        expanded=[]
        count=len(rest)
        def score(a,b):
            i,j=sorted([a,b])
            if j>=source_count:return None
            k,l=abs(13-i%27),abs(13-j%27)
            if abs(k-l)!=1:return None
            line=min(k,l)
            if line not in (7,12):return None
            row=(i//27+j//27)*.5
            if row<2 or row>8:return None
            if (i,j) not in cut:
                cut[i,j]=count+len(rules)
                rules.append((i,j,row,line))
            return cut[i,j]
        for tri in faces:
            a,b,c=tri
            left,mid,right=score(a,b),score(b,c),score(c,a)
            m=sum(p is not None for p in [left,mid,right])
            if not m:
                expanded.append((a,b,c));continue
            for _ in range(3):
                if left is not None and mid is None:break
                a,b,c=b,c,a
                left,mid,right=mid,right,left
            if m==1:expanded.extend([(a,left,c),(left,b,c)])
            else:expanded.extend([(a,left,right),(left,b,c),(left,c,right)])
        u,v,line,col=np.array(rules).T
        u,v=u.astype(int),v.astype(int)
        def split(src):return np.vstack((src,.5*(src[u]+src[v])))
        rest=split(rest);points=split(points)
        edges=np.unique(np.sort(np.vstack([np.asarray(expanded)[:,(k,(k+1)%3)] for k in (0,1,2)]),axis=1),axis=0)
        a,b=edges[edges[:,1]>=count].T
        a0=a>=count
        limit=1.015*np.linalg.norm(rest[a]-rest[b],axis=1)
        def fold(vs,t):
            p=split(vs)
            # A straight ridge picks up the slack between registered
            # shoulders. Edge lengths limit the allowed height.
            k=col.astype(int)
            sign=np.sign(points[u,1]).astype(int)
            def at(i):
                left=i*27+13+k*sign
                right=left+sign
                vec=vs[right]-vs[left]
                width=rest[right]-rest[left]
                spare=np.sqrt(np.maximum(0,(width**2).sum(1)-(vec**2).sum(1)))
                return np.stack([np.zeros(len(vec)),-vec[:,2]*sign,vec[:,1]*sign],axis=1)*(.5*spare/np.maximum(.001,np.linalg.norm(vec[:,1:],axis=1)))[:,None]
            n=at(np.floor(line).astype(int))*.5+at(np.ceil(line).astype(int))*.5
            amp=np.interp(line,[2,3,4,5,6,7,8],[0,.394,.772,.986,1,.931,0])
            amp*=np.where(k==12,ease(.146,2.337,t)*(1-ease(4.13,4.697,t)),ease(1.407,2.862,t)*(1-ease(4.75,5.93,t)))
            p[count:]+=amp[:,None]*n
            for _ in range(137):
                delta=p[b]-p[a]
                d=np.linalg.norm(delta,axis=1)
                corr=delta*(np.maximum(0,1-limit/np.maximum(d,1.e-9))/(1.+a0))[:,None]
                step=np.stack([np.bincount(a,r,minlength=len(p))-np.bincount(b,r,minlength=len(p)) for r in corr.T],axis=1)
                p[count:]+=.284*step[count:]
            return p
        return rest,expanded,points,{t:fold(p,t) for t,p in frames.items()}
    stages=[-1.2,0, .425,.637,1.081,1.376,1.812,2.428,2.755,3.304,3.648,4.237,4.363,4.475,4.581,4.697,5.161,5.395,5.938,6.397,6.76,7.07,7.818,8.15,8.46,8.811,9.201,9.641,10.172,10.493,10.889,11.052]
    deformed_base=rest
    stations3d={t:poses(t) for t in stages}
    stations3d=sidewalls(rest,faces,points,stations3d)
    rest,faces,points,stations3d=relief_mesh(rest,faces,points,stations3d)
    station_x,signed=points.T
    def reference(n):
        r,k=points[n]
        return int(round(r)),int(round(k+13))
    paper=mesh('A0   /  scored cotton rag',rest,faces,'folio',car,False,rest)
    paper_stock=paper
    path=[.038,.042,.063,.082,.084,.088,.088,.086,.079,.074,.068,.066,.048,.041,.048,.042,.049,.042,.042,.04,.038]
    # Use the same signed abscissa on either side of every shared hinge.
    # The transverse scores terminate at the free margin.
    register(paper,[(abs(y)-path[reference(i)[0]],(x+1.64 if x<.08 else 1.866-x)) for i,(x,y,z) in enumerate(rest)])
    conduct(paper,[((x+1.64 if x<.08 else 1.866-x),4.033+1.39*(x>=.08)+.31*(y>0)
                   +.902*min(abs(y)/1.07,1.55)) for x,y,z in rest])
    # Measure perpendicular distance to each of the three scored lines
    # in developed paper coordinates. Encoding the triples per corner
    # keeps the narrow troughs the same width along both faces of a fold.
    die=np.zeros((len(paper.data.loops),3),np.float32)
    for face in paper.data.polygons:
        ids=list(face.vertices)
        for k in range(3):
            a,b,c=[ids[(k+m)%3] for m in range(3)]
            i,j=reference(b)
            m,n=reference(c)
            j,n=abs(j-13),abs(n-13)
            if j==n:
                active=j in (1,4,6,7,8,11,12) or (j==0 and i<10)
            elif m==i:
                active=i in (6,9,12,16,18) and min(j,n)>=6
            else:
                active=(min(i,m) in (5,6,7,8,12,15,16,17) and min(j,n) in (4,6,7,11,12))
            if min(b,c)>=len(deformed_base) and abs(abs(signed[b])-abs(signed[c]))<.01:active=True
            if not active:continue
            u,v,w=[V(rest[l]) for l in [a,b,c]]
            depth=(u-v).cross(w-v).length/max((w-v).length,.0001)
            if depth<.001:continue
            for idx in face.loop_indices:die[idx,k]=1
            die[face.loop_indices[k],k]=1+depth
    deboss=paper.data.attributes.new(name='Scored',type='FLOAT_VECTOR',domain='CORNER')
    deboss.data.foreach_set('vector',die.reshape(-1))
    plate=paper.data.attributes.new(name='Plate',type='FLOAT_VECTOR',domain='POINT')
    plate.data.foreach_set('vector',np.column_stack([station_x,signed,np.ones(len(points))]).astype(np.float32).ravel())
    wrap=paper.data.uv_layers.new(name='Return')
    for corner in paper.data.loops:
        x,y,_=rest[corner.vertex_index]
        i,j=reference(corner.vertex_index)
        d=abs(j-13)
        s0=(6.034 if i>=11 else 4.644)+.31*(y>0)
        weight=ease(9.3,11.9,d)*max(1-ease(7.6,9,i),ease(11,12,i))
        wrap.data[corner.index].uv=(weight,s0)
    crown=paper.data.uv_layers.new(name='Crown')
    for corner in paper.data.loops:
        x,y=points[corner.vertex_index]
        crown.data[corner.index].uv=( .5+x-11.106-.673*min(1,abs(y)/4)**1.525,.5+.1*y)
    proof=paper.data.uv_layers.new(name='Proof')
    for corner in paper.data.loops:
        x,y,_=rest[corner.vertex_index]
        proof.data[corner.index].uv=((x+.416)*1.833,(abs(y)-1.417)*3.561)
    rim=paper.data.uv_layers.new(name='Hem')
    for corner in paper.data.loops:
        idx=corner.vertex_index
        x,y,_=rest[idx]
        rim.data[corner.index].uv=(.5+abs(y)-1.936,2.196+.116*(x+2.44)+.291*(y>0))
    marks=[]
    for k,(x,y,z) in enumerate(rest):
        rear=station_x[k]>=10
        offset=station_x[k]-(12 if rear else 0)
        origin=1.87 if rear else -1.64
        u=.5+(np.interp(offset,range(9),guide_axle(rear))-origin)/(.722*pi)
        start=ink_time(rear,np.sign(y))-.686+.549*u
        marks.append((u,abs(y)-1.936,start if 0<=offset<=8 else -8))
    signoff(paper,marks,False)
    axle_print(paper,[(u,(abs(p[1])-1.341)/.659,float(t>0.)) for (u,d,t),p in zip(marks,rest)])
    imprint=[]
    for x,y,z in rest:
        u=x-2.871
        v=abs(y)-1.463
        imprint.append((((.778*u-.471*v) if y>0 else (.941*v-.429*u))/.489,
                        (.692*u+.627*v)/.489,1.))
    inspection(paper,imprint)
    paper.data.materials.append(mat['reverse'])
    stock(paper,.0057);paper.modifiers['Paper stock'].material_offset=1
    bevel(paper,.0017,2,False)
    # Paper hinges are exposed on twos. The camera, curling tyres, motes and
    # mechanical phases remain at full temporal resolution.
    def scores(i):
        curve=[]
        for j in [i-1,i]:
            if j<0 or j>=len(stages)-1:continue
            f0,f1=F(stages[j]),F(stages[j+1])
            frames=list(range(f0,f1,2 if fps==60 else 1))
            if j==len(stages)-2:frames.append(f1)
            for f in frames:
                u=(f-f0)/(f1-f0)
                phase=.146*u+.854*ease(.239,.972,u)
                # Hold the score open while it loads. Cross the steepest
                # part of the hinge in three to five exposures. A short
                # relaxation in the opposite direction precedes seating.
                if j in (3,4,7,8,9,10):
                    a,b=(.426,.862) if j==3 else (.356,.79)
                    phase=.109*u+.891*ease(a,b,u)
                    phase+=.063*ease(b-.095,b,u)*(1-ease(b,b+.126,u))
                    phase=min(1.,phase)
                # The thin stock goes over centre in a single stop-motion
                # exposure. Hold the last open angle just before the snap,
                # then expose the first clear return and seat it on twos.
                if j in (18,19,20,21):
                    loading,catch=[(.204,.883),(.367,.942),(.285,.894),(.349,.597)][j-18]
                    phase=loading*ease(0,.519,phase) if phase<.52 else lerp(catch,1,ease(.522,1,phase))
                curve.append(((f-1)/fps,phase if j==i-1 else 1-phase))
        if i<len(stages)-2:curve.append((stages[i+1],0))
        return curve
    for i,t in enumerate(stages):
        keymesh(paper,'Fold station %02d'%i,stations3d[t],scores(i))
    show(paper,-2,16.778)
    cotton_fuzz(paper,list(range(0,source_count,27)),-1,15.621,2923,True)
    cotton_fuzz(paper,list(range(26,source_count,27)),-1,15.621,1043,True)
    cotton_fuzz(paper,list(range(7)),-1,6.667,578,True)
    # A moving meniscus of ink sits on the actual score. Read the two
    # vertices on either side of the molten head on each exposure,
    # including stop-motion holds and the frame of each rebound.
    melt=plain('Gold / molten surface',(.882,.392,.016,1),.774,.173,.208,
               em=(1,.271,.001,1),strength=3.8)
    grains=random.Random(756)
    def fountain(nodes,begin,end):
        rail=read_edge(paper,nodes)
        frames=list(range(F(begin),F(end)+1))
        def place(f):
            row=rail(f)
            # The key values before the first exposure correspond to a
            # raised nose. Keep the lamp on that surface during preroll.
            n=len(row)-1
            u=clamp((f-frames[0])/(frames[-1]-frames[0]))
            x=n*(.064+(.874*u))
            length=np.linalg.norm(np.diff(row,axis=0),axis=1)
            marker=np.cumsum([0,*length])
            c=min(n-1,int(x))
            center=marker[c]+length[c]*(x-c)
            pts=[]
            for d in [-.162,-.113,-.066,-.025,-.007,.003,.016,.024,.041]:
                val=clamp((center+d)/marker[-1])*(marker[-1]-.00001)
                j=min(n-1,max(0,int(np.searchsorted(marker,val)-1)))
                p=lerp(row[j],row[j+1],(val-marker[j])/max(.0001,length[j]))
                p[2]+=.0059
                pts.append(p)
            return pts,lerp(.01,1,min(ease(0,.123,u),1-ease(.893,1,u)))
        def glass(f):
            pts,w=place(f)
            return tubepts(pts,[v*w for v in (.0011,.0047,.008,.0091,.012,.013,.0106,.0062,.0007)],8)
        obj=mesh('Gold / capillary front',glass(frames[0]),faces_grid(9,8,True,True),melt,car,True)
        for j,f in enumerate(frames[1:],1):
            keymesh(obj,'Score / liquid %d'%j,glass(f),[((f-2)/fps,0),((f-1)/fps,1),(f/fps,0)])
        show(obj,begin,end)
        bead=orb('Gold / star',place(frames[0])[0][5],(.0092,.0103,.0096),glow,car,10,7)
        animate(bead,'location',[((f-1)/fps,place(f)[0][5]+[0,0,.006]) for f in frames],'LINEAR')
        show(bead,begin+.016,end-.049)
        for j in range(18):
            f=grains.choice(frames[1:-1]);t=(f-1)/fps
            p=V(place(f)[0][4])
            w=grains.uniform(.0013,.0058)
            gold=orb('Gold / ejected droplet',p,(1.36*w,w,w),ember if j%3 else melt,car,6,4)
            v=V((grains.uniform(-.141,.421),grains.uniform(-.249,.249),grains.uniform(.183,.624)))
            life=grains.uniform(.105,.354)
            anim=[]
            for u in [0,.185,.436,.746,1]:
                anim.append((t+life*u,p+v*(1-exp(-1.544*u))*.554-V((0,0,.131*u*u))))
            animate(gold,'location',anim)
            animate(gold,'scale',[(t,(.002,)*3),(t+.057,(1,)*3),(t+life,(.021,)*3)])
            show(gold,t,t+life)
    fountain([i*27+13 for i in range(2,9)],-.362,.731)
    for a in (-1,1):
        fountain([i*27+13+8*a for i in range(8,15)],-.294+.17*a,1.361+.134*a)
        fountain([i*27+13+8*a for i in range(14,8,-1)]+[8*27+13+7*a],
                 3.284+.118*a,4.46+.118*a)
        fountain([i*27+13+12*a for i in range(11,3,-1)],3.897+.117*a,4.893+.128*a)
        fountain([i*27+13+13*a for i in range(5,16)],2.354+.151*a,3.23+.154*a)
        # Follow the actual sloped edges that carry the section hatch.
        for ids,on,off in [([(7,6),(8,7),(9,7),(9,8),(9,9),(9,10),(9,11)],1.543,2.723),
                           ([(6,13),(7,12),(8,11),(9,11),(9,10),(9,9),(9,8)],2.485,3.218),
                           ([(9,8),(9,9),(9,10),(9,11),(10,11),(11,11),(12,11)],3.366,4.513),
                           ([(12,8),(11,8),(10,8),(9,8),(9,7),(8,7)],4.067,4.918)]:
            fountain([i*27+13+a*j for i,j in ids],on-.107*a,off-.131*a)
    # The last strokes describe the rear elevation and the first
    # shoulders above the two axle folds.
    for a in (-1,1):
        fountain([18*27+13+a*j for j in range(14)],2.536-.15*a,3.429-.15*a)
        fountain([20*27+13+a*j for j in range(13,-1,-1)],3.271-.13*a,4.283-.16*a)
        fountain([i*27+13+a*8 for i in range(8,2,-1)],1.982-.114*a,2.777-.141*a)
        fountain([i*27+13+a*12 for i in range(2,7)],2.675-.187*a,3.567-.154*a)
        fountain([6*27+13+a*j for j in range(7,14)],3.736-.112*a,4.624-.113*a)
    tipids=[i*27+13 for i in range(3,10)]
    def wick(t):
        vv=poses(t)
        return tubepts([(vv[j][0],vv[j][1],vv[j][2]+.0037) for j in tipids],.0046,6)
    crest=mesh('Crown / scored spine',wick(0),faces_grid(len(tipids),6,True),glow,car,True)
    for i,t in enumerate(stages[:8]):
        keymesh(crest,'Snap %02d'%i,wick(t),scores(i))
    show(crest,-.28,1.492)
    for side in [-1,1]:
        for k in [2,4,6]:
            idx=13+{2:4,4:6,6:8}[k]*side
            for lo,hi,start,end in ([(8,14,-.153,1.199),(8,14,3.845,4.407)] if k==6 else [(5,9,-.504,1.796),(8,14,-.224,1.773),(13,17,2.183,3.237)]):
                ids=[i*27+idx for i in range(lo,hi+1)]
                def hotpath(t):
                    v=poses(t)
                    return tubepts([(v[j][0],v[j][1],v[j][2]+.0033) for j in ids],.0047 if k==2 else .0056,6)
                ob=mesh('Gilded seam  /  reverse fold',hotpath(0),faces_grid(len(ids),6,True),glow,car,True)
                for i,t in enumerate(stages[:20]):
                    keymesh(ob,'Score %02d'%i,hotpath(t),scores(i))
                show(ob,start,end+.11*side+.123*k)
        # Trace the mountain crease as it crosses the page. A short train
        # of hot ink passes from one contiguous segment to the next, keeping
        # each segment on the same animated edge as the printed reverse.
        for b in range(20):
            idx=13+side*12
            st=2.589+(b*.047)+.071*side
            def cut(t):
                p=poses(t)
                return tubepts([V(p[l*27+idx])+V((0,.0018*side,.00431)) for l in (b,b+1)],.0049,5)
            gleam=mesh('Ink / long reverse',cut(0),faces_grid(2,5,True),glow,car,True)
            for i,t in enumerate(stages[:20]):
                keymesh(gleam,'Score %02d'%i,cut(t),scores(i))
            show(gleam,st,3.467+.051*b+.086*side)
        # The axle marking is printed on the wheel leaf with Conduct.
def loft(n,section,m,par=None,refine=3,nb=20,expo=.78):
    # section = x, lateral centre, full half-breadth, keel, crown, top offset
    sec=np.asarray(section)
    cols=[]
    for i in range(len(sec)-1):
        a,b,c,d=sec[max(i-1,0)],sec[i],sec[i+1],sec[min(i+2,len(sec)-1)]
        for j in range(refine):
            t=j/refine
            h=b+(c-b)*t
            h[1:]=(.5*(2*b+(-a+c)*t+(2*a-5*b+4*c-d)*t*t+(-a+3*b-3*c+d)*t**3))[1:]
            cols.append(h)
    vs=[]
    def power(t):return math.copysign(abs(t)**expo,t)
    for x,y,w,k,z,d in cols+[sec[-1]]:
        for j in range(nb):
            a=j*tau/nb;b=power(sin(a))
            vs.append((x,y+max(w,.004)*power(cos(a))+d*b,(z+k)/2+(z-k)*b*.5))
    ob=mesh(n,vs,faces_grid(len(cols)+1,nb,True,True),m,par if par else car,True)
    return ob
def form(ob,start,end,peak=.72,spread=1.1,flare=0,side=0):
    # Build a hard-folded net from spaced ribs on the finished aero surface.
    # The facets and live crease edges disappear as the heat front reaches them.
    vs=np.array([tuple(p.co) for p in ob.data.vertices])
    nb=len(ob.data.polygons[-1].vertices)
    grid=vs.reshape((-1,nb,3))
    rows=len(grid);paper=grid.copy()
    # The intermediate silhouette is a separate set of flat-paper stations.
    # Every polygon retains its correspondence to a face of the finished shell.
    folded=[(1,.74),(.886,.688),(.813,.845),(.0,1.137),(-.813,.845),(-.886,.688),(-1,.74),(-.447,.11),(-.041,0),(.447,.11),(1,.74)]
    if 'Sidepod' in ob.name or 'Engine cover' in ob.name:
        folded=[(1.061,.911),(.813,.739),(.782,.924),(.021,1.069),(-.781,.927),(-.83,.733),(-1.061,.911),(-.596,.222),(-.204,.04),(.579,.149),(1.061,.911)]
    elif 'Nose' in ob.name or 'sill' in ob.name:
        folded=[(1.063,.42),(.712,.691),(.741,.793),(0,1.13),(-.741,.793),(-.712,.691),(-1.063,.42),(-.838,.27),(0,.064),(.838,.27),(1.063,.42)]
    elif 'Shark' in ob.name:
        folded=[(1,.39),(.704,.534),(.695,.704),(0,1.13),(-.694,.704),(-.705,.534),(-1,.39),(-.717,.08),(.0,.0),(.717,.08),(1,.39)]
    ribstep=7 if rows>23 else 5
    ribs=sorted(set([0,rows-1]+list(range(2,rows-2,ribstep))))
    rails=[round(x*nb) for x in [0,.055,.121,.25,.379,.445,.5,.626,.75,.873,1]]
    rgrid=grid.copy()
    for h,i in enumerate(ribs):
        col=grid[i];ky=col[:,1];kz=col[:,2]
        y0,w=.5*(ky.min()+ky.max()),.5*(ky.max()-ky.min())
        lo,hi=kz.min(),kz.max()
        for k,j in enumerate(rails[:-1]):
            py,pz=folded[k]
            seam=(1 if h%2 else -1)*.045
            rgrid[i,j]=[col[0,0],y0+w*py*(1+seam),lo+(hi-lo)*(pz+seam*abs(py))]
    for ii,(ia,ib) in enumerate(zip(ribs,ribs[1:])):
        for jj,(ja,jb) in enumerate(zip(rails,rails[1:])):
            a,b,c,d=[rgrid[i,j%nb] for i,j in [(ia,ja),(ib,ja),(ib,jb),(ia,jb)]]
            for i in range(ia,ib+1):
                u=(grid[i,0,0]-a[0])/(b[0]-a[0])
                for j in range(ja,jb):
                    v=(j-ja)/(jb-ja)
                    tri=min(u,v) if (ii+jj)%2 else max(0,u+v-1)
                    paper[i,j]=a+(b-a)*u+(d-a)*v+(c+a-b-d)*tri
    paper=paper.reshape((-1,3))
    zero=[];lift=[];locked=[];unfold=[]
    for (x,y,z),(xx,yy,zz) in zip(paper,vs):
        base=.0095+z*.008
        zero.append((x,y*spread+side*.045*z,base))
        lift.append((x+.077*(1-z),y*(1+.13*peak)+side*flare*(z-.17),base+peak*z+abs(y)*.056))
        locked.append((x,y,z))
        unfold.append((x+.131*z,y+(.294 if y>0 else -.294)*z,z))
    # Print ink in unfolded coordinates to avoid stretching the axial line into a blot.
    uv=ob.data.uv_layers['Plan'].data
    for l in ob.data.loops:
        x,y,z=unfold[l.vertex_index]
        uv[l.index].uv=(.5+x/6.5,.5+y/4)
    mid=lerp(start,end,.48)
    ob.cycles.use_deform_motion=False
    keymesh(ob,'Blank',zero,[(start,1),(mid,0)])
    keymesh(ob,'Flying crease',lift,[(start,0),(mid,1),(end-.033,-.072),(end+.069,.028),(end+.164,0)])
    station=float(vs[:,0].mean())
    keymesh(ob,'Crisp stock',locked,[(mid,0),(end-.033,1.072),(end+.069,.972),(end+.164,1),(13.58+station,1),(14.04+station,0)])
    w=ob.modifiers.new('Paper / burnish','EDGE_SPLIT')
    w.use_edge_angle=True;w.use_edge_sharp=False
    animate(w,'split_angle',[(13.64+station,.003),(14.16+station,1.39)])
    return ob
def wrapped(ob,n,m,func,side=0,nu=36,nv=8,offset=.003):
    from mathutils.bvhtree import BVHTree
    vs=[v.co for v in ob.data.vertices]
    bvh=BVHTree.FromPolygons(vs,[f.vertices[:] for f in ob.data.polygons])
    def point(u,v):
        x,y=func(u if side<=0 else 1-u,v)
        org,dr=((x,2*side,y),(0,-side,0)) if side else ((x,y,2.1),(0,0,-1))
        loc,normal,face,dist=bvh.ray_cast(org,dr)
        if loc is None:loc=V((x,0,y) if side else (x,y,0))
        return tuple(loc-offset*V(dr))
    g=badge(n,m,point,car,nu,nv)
    show(g,11.41);return g

def chassis():
    collection('02   •   Monocoque   /   27')
    nose=loft('Nose   /   impact structure',[
        (-2.606,0,.049,.151,.171,0),(-2.591,0,.071,.131,.193,0),(-2.512,0,.095,.122,.227,0),
        (-2.25,0,.106,.185,.283,0),(-1.95,0,.134,.292,.383,0),(-1.63,0,.171,.39,.513,0),
        (-1.23,0,.208,.374,.585,0),(-.83,0,.287,.244,.611,0),(-.61,0,.306,.201,.61,0),
        (-.48,0,.32,.16,.593,0)],'vermilion',refine=5,nb=28,expo=.493)
    form(nose,-1.62,1.376,.941,1.28)
    wrapped(nose,'Nose / race number','number',lambda u,v:(-2.038+.354*v,.104-.208*u),0,42,42,.00191)
    wrapped(nose,'Crest','mark',lambda u,v:(-2.393+.15*v,.081-.162*u),0,32,11,.0021)
    for a in [-1,1]:
        wrapped(nose,'Coachline','porcelain',lambda u,v:(-2.523+1.911*u,a*(.079+.127*u*u+.011*v)),nu=76,offset=.0022)
        wrapped(nose,'Gold key','gold',lambda u,v:(-2.48+1.84*u,a*(.071+.128*u*u+.0035*v)),nu=76,offset=.0024)
        wrapped(nose,'Type code','spec',lambda u,v:(-1.457+.317*u,.442+.063*v+.022*u),a)
        wrapped(nose,'Hybrid conductor','live',lambda u,v:(-1.065+.091*u,.416+.084*v),a,12,10,.0052)
        wrapped(nose,'Engine / homologation','hybrid',lambda u,v:(-.94+.263*u,.438+.049*v),a,27,5,.005)
        wrapped(nose,'Cowl / thermal seam','wine',lambda u,v:(-.952+.024*v+.003*u,.307+.265*v),a,3,18,.0039)
        for pos in (.079,.41,.867):
            wrapped(nose,'Dzus / panel screw','alloy',lambda u,v:(-.965+.024*pos+.008*u,.274+.259*pos+.008*v),a,2,2,.0056)
        for j,x in enumerate([-2.535,-2.325]):
            # The nose bears on two hollow, streamlined carbon saddles.
            top=.157 if not j else .218
            ob=loft('Nose / wing link',[(x+u,a*.059,.013*width,z0,top-dz,.002*a)
                  for u,width,z0,dz in [(-.04,.37,.082+.048*j,.027),(-.022,1,.076+.05*j,.0),(.018,.86,.079+.05*j,.0),(.077,.21,.089+.049*j,.003)]],
                  'carbon',car,3,12,.584)
            fold(ob,.49,1.28)
            rod('Wing link / flush screw',(x,.052*a,top-.036),(x,.074*a,top-.036),.0061,'alloy',car,12)
        # The spine uses the same returned positions as the paper net.
    belly=loft('Keel / bathtub',[(-1.61,0,.09,.224,.431,0),(-1.04,0,.217,.096,.536,0),(-.62,0,.32,.077,.594,0),(-.33,0,.335,.069,.433,0),(.35,0,.333,.077,.452,0),(1.37,0,.194,.113,.37,0),(2.17,0,.109,.176,.33,0)],'carbon',nb=16)
    form(belly,1.02,3.31)
    # Cockpit sills enclose a real opening around the driver and seat.
    for a in [-1,1]:
        sill=loft('Cockpit  /  sill',[(x,a*y,w,k,h,a*d) for x,y,w,k,h,d in [
            (-.74,.18,.089,.29,.597,0),(-.55,.193,.12,.20,.602,.008),(-.32,.259,.077,.234,.553,.004),(.02,.272,.065,.335,.568,0),(.265,.261,.101,.291,.649,0),(.47,.208,.141,.27,.68,0),(.88,.154,.12,.262,.569,0)]],'vermilion',nb=16)
        form(sill,1.66,3.65,.81,1.43,.094,a)
        rolled=pipe('Padded coaming',[(-.59,.047*a,.539),(-.526,.104*a,.578),(-.45,.163*a,.565),(-.29,.203*a,.541),(.05,.209*a,.55),(.26,.178*a,.618),(.351,.146*a,.603)],.022,'shadow',car,10,4);fold(rolled,2.18,3.72)
        # Sculpted undercut sidepods, forward-facing radiator openings and dropped tails.
        pod=loft('Sidepod   /   downwash',[(x,y*a,w,k,h,d*a) for x,y,w,k,h,d in [
            (-.574,.472,.114,.452,.52,.011),(-.522,.516,.188,.401,.546,.037),
            (-.402,.533,.241,.317,.572,.032),(-.18,.538,.265,.224,.581,.026),
            (.16,.538,.263,.185,.558,.017),(.56,.493,.231,.176,.482,.011),
            (.91,.433,.218,.164,.415,-.019),(1.22,.352,.185,.16,.344,-.036),
            (1.52,.246,.112,.166,.284,-.018),(1.74,.171,.055,.201,.259,0)]],
            'vermilion',refine=5,nb=40,expo=.497)
        # A high, outboard shoulder over a hollow waist. Draw the lower
        # surface inboard toward the throat of the floor, preserving the
        # full width around the leading edge of the radiator intake.
        for p in pod.data.vertices:
            x,y,z=p.co
            reach=ease(-.602,-.139,x)*(1-ease(.26,1.15,x))
            outer=ease(.392,.691,y*a)
            under=1-ease(.189,.346,z+.059*max(x,0))
            p.co.y+=a*reach*outer*(.021-.272*under)
            p.co.z+=.021*reach*outer*under
            # Break sharply from an inlet shoulder into the descending
            # channel, directing the reflection towards the back axle.
            p.co.z-=.045*ease(-.44,.085,x)*(1-ease(.072,.967,x))*ease(.414,.525,z)*sin(pi*clamp((a*y-.34)/.435))**2
        pod.data.update()
        form(pod,-.898+.17*a,4.47+.23*a,.76,1.22,.29,a)
        # Second pleat drives the shoulder inward before it locks.
        vert=[tuple(v.co) for v in pod.data.vertices]
        keymesh(pod,'Reverse fold',[(x-.021,y+a*.08*(z-.2),z+.24*max(0,1-abs(x))*(y*a-.36)*1.6) for x,y,z in vert],[(-1,0),(.4,.48),(2.2,.87),(3.57,.18),(4.42,0)])
        # The inlaid lower sweep and fasteners follow the compound curvature.
        wrapped(pod,'Undercut  /  carbon lip','carbon',lambda u,v:(-.179+1.197*u,.232+.031*(u-.83)**2+.015*v),a,55,3,.004)
        wrapped(pod,'Body seam','wine',lambda u,v:(.774+.033*v+.004*u,.259+.142*v),a,2,12,.007)
        for ii in range(8):
            x=-.157+.122*ii
            wrapped(pod,'Titanium quarter turn','alloy',lambda u,v:(x+.011*u,.248+.011*v),a,2,2,.006)
        wrapped(pod,'VELA / flank','name',lambda u,v:(-.173+.775*u+.022*v,.301+.149*v-.051*u),a,56,12,.005)
        wrapped(pod,'Weaver / signature','tow',lambda u,v:(.637+.117*u+.006*v,.339+.029*v-.014*u),a,34,5,.0056)
        wrapped(pod,'Scrutineering / ID','scrutineer',lambda u,v:(.821+.176*u,.301+.017*v-.023*u),a,23,4,.006)
        # The silver blade carries a thin edge of gold around the undercut.
        wrapped(pod,'Lower sweep','alloy',lambda u,v:(-.276+.991*u+.022*v,.27-.034*u+.024*(1-u)*v+.012*u**2),a,63,4,.0041)
        wrapped(pod,'Fillet / silver','alloy',lambda u,v:(-.385+1.51*u,.472-.163*u**2+.015*v),a,70,3,.006)
        wrapped(pod,'Fillet / gold','gold',lambda u,v:(-.385+1.51*u,.486-.163*u**2+.005*v),a,70,3,.006)
        wrapped(pod,'Inlet / piping','porcelain',lambda u,v:(-.236+.756*u,.249+.007*v-.021*u),a,49,2,.005)
        wrapped(pod,'Team / shoulder','team',lambda u,v:(-.233+.676*u,a*(.656-.052*v-.043*u)),0,63,9,.0024)
        # The inlet lip is a swept, open annulus. Its return turns into
        # the radiator duct, set back behind the forward-facing aperture.
        steps=64
        def contour(phi,dr=0):
            def corner(c):return math.copysign(abs(c)**.576,c)
            h,k=corner(cos(phi)),corner(sin(phi))
            y=.524+(.206+dr)*h+.019*k
            z=.474+(.046+dr)*k-.036*h*h+.014*h
            x=-.681+.034*h+.027*h*h-.021*k
            return np.array([x,y*a,z])
        def duct(n,rings,m):
            points=[]
            for dr,dx,wash in rings:
                for j in range(steps):
                    u=j*tau/steps
                    p=contour(u,dr)
                    p[0]+=dx
                    p[1]+=a*wash*cos(u)
                    points.append(tuple(p))
            ob=mesh(n,points,faces_grid(len(rings),steps,True),m,car,True,rev=a<0)
            fold(ob,2.22,4.49+.208*a)
            return ob
        duct('Radiator / swept return',[(.018,.264,.042),(.021,.164,.027),(.022,.065,.018),
            (.019,.008,.003),(.015,.002,0),(.008,-.001,0),(.003,.0,0),(0,.006,0),(-.0005,.019,0)],'carbon')
        duct('Radiator / inner wall',[(-.0005,.019,0),(-.006,.055,-.008),(-.011,.082,-.017)],'shadow')
        back=[tuple(contour(j*tau/steps,-.007)+np.array([.079,0,0])) for j in range(steps)]
        b=mesh('Radiator / matrix',back,[tuple(range(steps))],'shadow',car)
        fold(b,3.071,4.559+.21*a)
        for m in range(21):
            h=(m-10)*.083
            edge=.474-.036*h*h+.014*h
            u=.524+.187*h
            x=-.617+.031*h+.024*h*h
            p=rod('Radiator / thin fin',(x+.009,(u-.014)*a,edge-.035),(x-.014,(u+.014)*a,edge+.036),
                  .0017,'rim',car,6)
        for h in (-.563,-.081,.453):
            mx=-.681+.034*h+.027*h*h
            u=.524+.206*h
            z=.474-.036*h*h+.014*h
            fin=partpanel('Inlet / vertical vane',[[(mx-.019*v+dx,a*(u+.016*v-.074*dx),z+.048*v) for dx in (.008,.023,.064)] for v in (-1,0,1)],'carbon',car,True,.0039)
            fold(fin,3.16,4.611)
        # An overhanging blade and a single silver edge catch the window.
        ratios=np.linspace(-1,1,23)
        def lipline(h,dx=.0):
            z=.546-.035*h*h+.014*h
            return (-.724+.044*h+.059*h*h+dx,a*(.528+.242*h+.103*h*dx),
                    z+.036*dx-.391*dx*dx)
        upper=partpanel('Intake / waterfall',[ [lipline(h,dx) for dx in [0,.021,.064,.129,.213,.282]]
                       for h in ratios],'vermilion',car,True,.009)
        bevel(upper,.0034,3,False);fold(upper,2.646,4.58)
        front=pipe('Intake / foil key',[lipline(h,.0017) for h in ratios],.0019,'alloy',car,8)
        fold(front,3.11,4.637)
        for dy in (-.25,.87):
            cx,cy,cz=lipline(dy,.106)
            rod('Intake / fastener',(cx,cy,cz-.004),(cx,cy,cz+.002),.0047,'titanium',car,12)
        # Lower support, sharp secondary edge, and outwash fence.
        def railpoint(h,dx):
            y=.488+.242*h+.025*h*dx
            return (-.703+.068*h+.038*h*h+dx,a*y,.403+.023*h-.031*h*h-.021*dx)
        lower=partpanel('Intake / splitter',[[railpoint(h,dx) for dx in [0,.052,.137,.261]] for h in ratios],
                        'carbon',car,True,.007)
        fold(lower,2.92,4.527)
        wing=pipe('Intake / lower flash',[railpoint(h,.0021) for h in ratios],.0029,'vermilion',car,7)
        fold(wing,2.93,4.491)
        for j in range(8):
            x=.116+j*.083
            wrapped(pod,'Radiator / louvre','shadow',lambda u,v:(x+.032*u+.084*v,a*(.374+.16*v-.012*j)),0,5,8,.006)
        # The hot traces are drawn on the actual paper hinges above.
    cover=loft('Engine cover  /  spine',[(.208,0,.193,.351,.644,0),(.32,0,.29,.28,.748,0),(.482,0,.312,.222,.793,0),(.834,0,.319,.24,.705,0),(1.22,0,.277,.253,.603,0),(1.60,0,.219,.22,.511,0),(1.95,0,.142,.241,.446,0),(2.22,0,.117,.254,.362,0)],'vermilion',nb=22,expo=.94)
    form(cover,2.48,5.16,.55,1.52)
    fin=loft('Shark fin',[(.32,0,.043,.61,.807,0),(.376,0,.099,.599,.958,0),(.50,0,.109,.60,.974,0),(.899,0,.075,.524,.866,0),(1.27,0,.056,.458,.752,0),(1.78,0,.032,.407,.59,0),(2.015,0,.012,.394,.459,0)],'vermilion',nb=16,expo=.54)
    form(fin,3.14,5.27,.56,2.5)
    for a in [-1,1]:
        wrapped(fin,'27  /  dorsal','number',lambda u,v:(.696+.229*u,.751+.092*v-.065*u),a,24,8,.005)
        wrapped(fin,'Dorsal  /   titanium','alloy',lambda u,v:(.492+1.216*u,.912-.331*u+.026*v),a,46,4,.005)
        wrapped(cover,'Rear shoulder / lettering','series',lambda u,v:(.973+.28*u,.482+.046*v-.058*u),a,30,6,.005)
        wrapped(cover,'Charge / high voltage','live',lambda u,v:(.87+.081*u,.496+.077*v),a,14,11,.006)
        wrapped(cover,'Engine panel / break','wine',lambda u,v:(.808+.017*v+.005*u,.381+.257*v),a,3,18,.005)
        for j in range(6):
            x=.473+.061*j
            wrapped(cover,'Engine cover / heat gill','shadow',lambda u,v:(x+.031*u+.037*v,.555+.115*v-.0108*j),a,5,9,.0046)
            wrapped(cover,'Vent / bright edge','alloy',lambda u,v:(x+.003*u+.037*v,.555+.115*v-.0108*j),a,2,9,.0058)
    # Pitot, antenna and telemetry masts are planted on the cowl.
    for j,(x,y,bottom,h) in enumerate([(-.841,0,.604,.159),(-1.033,.042,.579,.128),(-1.13,-.044,.569,.114)]):
        g=spin_group('Telemetry / stalk',bottom,8.946+j*.148,9.67+j*.134)
        rod('Foot',(x,y,0),(x,y,.026),.012,'carbon',g,12,.008)
        rod('Telemetry aerial',(x,y,.021),(x+.014,y,h),.0045,'rim',g,8,.002)
        if not j:rod('Pitot head',(x-.029,y,h),(x+.026,y,h),.0042,'alloy',g,8)
    # Air intake with roll structure and telemetry camera.
    eng=spin_group('Airbox lock',.65,4.58,5.39)
    for r,x,colr in [(.105,.276,'vermilion'),(.091,.258,'carbon')]:
        loop('Roll hoop / scoop',(x,0,.198),r,.016,colr,eng,axis='x',n=40)
    rod('Airbox  /  throat',(.265,0,.198),(.39,0,.198),.092,'shadow',eng,48)
    rod('Roll hoop   /   blade',(.244,0,.115),(.249,0,.28),.009,'alloy',eng)
    cube('Timing transponder',(.43,0,.337),(.127,.166,.052),'carbon',.017,eng)
    cube('Timing signal',(.431,0,.37),(.092,.291,.027),'stripe',.011,eng)
    for a in [-1,1]:
        cube('Telemetry eye',(.391,.115*a,.37),(.045,.04,.023),'glass',.006,eng)
    cockpit=spin_group('Harness',.38,7.208,7.87,(0,0,1))
    orb('Driver   /   padded seat',(.066,0,.099),(.279,.226,.105),'shadow',cockpit)
    # Closed-face helmet, below the halo centreline. The smoke shield follows
    # the brow and tapers to two separate titanium tear-off posts.
    helmet=link('Helmet  /  chin and brow',None,cockpit,(.073,0,.276))
    animate(helmet,'rotation_euler',[(t,(0,tilt,turn)) for t,tilt,turn in [(13.71,.021,-.038),(17.2,.021,-.038),(17.46,.044,.007),(18.01,.015,.043),(21.31,.068,0),(21.63,-.073,.012),(22.29,-.017,-.089),(23.5,.008,.069),(24.98,-.004,-.053)]])
    shell=loft('Helmet  /  lacquer shell',[(-.183,0,.039,-.116,-.066,0),(-.151,0,.086,-.136,.068,0),(-.102,0,.126,-.142,.12,0),(-.01,0,.145,-.141,.155,0),(.078,0,.135,-.131,.143,0),(.143,0,.08,-.093,.085,0),(.163,0,.03,-.051,.052,0)],'porcelain',helmet,5,32,.797)
    def shield(u,v,offset=0):
        t=(u-.5)*2.976
        rad=(1-.098*(v-.5)**2+.078*cos(t))*(1+offset)
        return (-.016-.161*cos(t)*rad,.152*sin(t)*rad,.055+.035*cos(t)-(.066+.055*cos(t))*v)
    cover=partpanel('Helmet  /  iridium visor',[[shield(u,v,.023) for v in np.linspace(0,1,9)] for u in np.linspace(0,1,51)],'glass',helmet,True,.004)
    # The centre pleat beneath the halo carries a small pleated helmet.
    # Collapse the actual shell into a paper polyhedron. Every station
    # turns into the corresponding lacquer panel as the burn crosses it.
    def crimp(item,count,rows,columns,closed):
        grid=np.array([tuple(p.co) for p in item.data.vertices]).reshape((-1,count,3))
        result=grid.copy()
        for h,(ia,ib) in enumerate(zip(rows,rows[1:])):
            for k,(ja,jb) in enumerate(zip(columns,columns[1:])):
                a,b,c,d=[grid[i,j%count] for i,j in [(ia,ja),(ib,ja),(ib,jb),(ia,jb)]]
                for i in range(ia,ib+1):
                    t=(i-ia)/(ib-ia)
                    for j in range(ja,jb+1):
                        f=(j-ja)/(jb-ja)
                        w=max(0,t+f-1) if (h+k)%2 else min(t,f)
                        result[i,j%count]=a+t*(b-a)+f*(d-a)+w*(a+c-b-d)
        keymesh(item,'Facets  /  folded crown',result.reshape((-1,3)),[(7.161,1),(13.751,1),(14.319,0)])
        crease=item.modifiers.new('Cap / pressed fold','EDGE_SPLIT')
        crease.use_edge_angle=True;crease.use_edge_sharp=False
        animate(crease,'split_angle',[(13.759,.034),(14.356,1.524)])
        if closed:
            register(item,[(.09-abs(y),.196) for x,y,z in grid.reshape((-1,3))])
        else:
            register(item,[(.031*(j/count-.352),.097) for i in range(len(grid)) for j in range(count)])
    show(shell,13.613);show(cover,13.613)
    crimp(shell,32,[0,5,11,16,21,26,30],list(range(0,33,4)),True)
    crimp(cover,9,[0,9,19,25,31,41,50],[0,8],False)
    badge('Helmet / brow print','visor',lambda u,v:shield(.245+.51*(1-u),.282-.149*v,.062),helmet,32,3)
    for v,r,m in [(0,.007,'shadow'),(.096,.004,'gold'),(1,.005,'rim')]:
        pipe('Visor  /  edge gasket',[shield(u,v,.046) for u in np.linspace(0,1,49)],r,m,helmet,8)
    for side in [-1,1]:
        u=.026 if side<0 else .974
        p=V(shield(u,.486,.034))
        for r,l,m in [(.021,.008,'carbon'),(.014,.009,'alloy'),(.006,.011,'rim')]:
            rod('Visor  /  pivot',p,p+V((0,l*side,0)),r,m,helmet,20)
        p=V(shield(.126 if side<0 else .874,.617,.029))
        rod('Tear-off post',p,p+V((-.006,.006*side,0)),.006,'alloy',helmet,16)
        pipe('Helmet  /  cheek stripe',[(-.181,.037*side,-.07),(-.154,.087*side,-.056),(-.108,.134*side,-.047),(-.018,.15*side,-.038),(.098,.135*side,.041),(.157,.054*side,.061)],.014,'vermilion',helmet,10,4)
        pipe('Helmet  /  gold key',[(-.176,.043*side,-.09),(-.144,.098*side,-.075),(-.092,.138*side,-.062),(-.012,.151*side,-.054),(.107,.123*side,.027)],.0031,'gold',helmet,8,4)
        pipe('Helmet  /  lacquer band',[(-.129,.042*side,.087),(-.075,.051*side,.139),(.026,.055*side,.157),(.122,.053*side,.103),(.161,.028*side,.046)],.015,'vermilion',helmet,12,6)
        pipe('Helmet  /  brow vent',[(-.108,.044*side,.119),(-.087,.075*side,.123),(-.073,.084*side,.124)],.0051,'carbon',helmet,8,2)
        # Hip bolster, harness pad, steering grip and shift paddles.
        orb('Seat  /  bolster',(.091,.166*side,.126),(.174,.058,.082),'carbon',cockpit,24,12)
        pipe('Harness strap',[(.168,.15*side,.179),(.042,.163*side,.187),(-.087,.141*side,.088)],.023,'stripe',cockpit,10,3)
        pipe('Wheel / suede',[(-.235,.084*side,.238),(-.227,.126*side,.219),(-.202,.137*side,.159),(-.205,.101*side,.125)],.017,'shadow',cockpit,10,4)
        orb('Nomex  /  glove',(-.201,.121*side,.161),(.041,.031,.058),'wine',cockpit,18,12)
    cube('Wheel / display',(-.236,0,.183),(.031,.193,.093),'carbon',.017,cockpit,(0,-.17,0))
    for j in range(11):
        orb('Shift diode',(-.219,.013*(j-5),.217),(.006,.0048,.0048),'lamp' if j<7 else 'gold',cockpit,8,4)
    for a in [-1,1]:
        # The two-stage stalk carries a streamlined shell and the small
        # vertical vane that braces the mirror back to the intake.
        e=spin_group('Mirror   /   bracket',.477,4.18,5.26+.21*a)
        pipe('Mirror stalk',[(-.452,.251*a,.044),(-.422,.326*a,.101),(-.411,.391*a,.128),(-.405,.568*a,.152)],.0087,'carbon',e,10,4)
        vane=partpanel('Mirror / turning vane',[
            [(x+.031*u,a*(y+.004*u),z-.003*u) for u in [0,.37,.82,1]]
            for x,y,z in [(-.468,.615,.059),(-.456,.621,.071),(-.443,.633,.113),(-.441,.641,.148)]],'carbon',e,True,.0064)
        bevel(vane,.0014,2,False)
        housing=loft('Mirror  / red shell',[(x,a*y,w,lo,hi,a*tilt) for x,y,w,lo,hi,tilt in [
            (-.482,.561,.071,.159,.175,.003),(-.461,.561,.1,.144,.192,.003),
            (-.411,.56,.108,.137,.207,.003),(-.381,.56,.105,.136,.208,.003),
            (-.37,.56,.098,.141,.205,.003)]],'vermilion',e,3,24,.461)
        cube('Mirror / gasket',(-.369,.56*a,.173),(.008,.188,.058),'shadow',.0039,e)
        cube('Mirror glass',(-.364,.56*a,.173),(.003,.172,.047),'alloy',.00145,e)
        pipe('Mirror / lower seam',[(-.467,.629*a,.149),(-.442,.654*a,.148),
             (-.403,.661*a,.147),(-.371,.649*a,.15)],.0021,'carbon',e,7,3)
        rod('Mirror / retaining pin',(-.414,.66*a,.173),(-.414,.67*a,.173),.0042,'alloy',e,10)
    for a in [-1,1]:
        halo=[(-.455,0,.768),(-.386,.123*a,.782),(-.24,.229*a,.793),(.086,.254*a,.803),(.226,.236*a,.784),(.327,.187*a,.627)]
        tube=[(.023+.012*ease(19,30,j),.0235+.014*ease(19,30,j)) for j in range(31)]
        h=pipe('Halo  /  titanium wishbone',halo,tube,'carbon',car,16,6)
        # The slender hoop is a folded tape. Its printing starts at the
        # rear foot of the hoop on the flat plan. Measure along its five
        # straight runs and unfold each triangular section into the plane.
        # Both roots stay in register when the tape rises off the chassis.
        length=np.r_[0,np.cumsum(np.linalg.norm(np.diff(np.array(halo),axis=0),axis=1))]
        xroot,yroot=(.426,-.311) if a<0 else (.451,.317)
        plan=h.data.uv_layers['Plan']
        for face in h.data.polygons:
            seam=any(u%16==15 for u in face.vertices)
            for lid in face.loop_indices:
                r,v=divmod(h.data.loops[lid].vertex_index,16)
                if seam and v==0:v=16
                dist=length[-1]-np.interp(r,np.arange(6)*6,length)
                y=yroot+a*(v-11)*(.0109+.0056*ease(22,30,r))
                plan.data[lid].uv=(.5+(xroot-dist)/6.5,.5+y/4.)
        register(h,[(.0272*(j%16-11),.022*min(abs(j//16-i) for i in (0,6,12,18,24,29))) for j in range(16*31)])
        conduct(h,[(.0246*(j%16-11),7.346+.507*(j//16)/30+.043*(a>0)) for j in range(16*31)])
        fold(h,7.028,7.812,[(x,y,.531+.013*z) for x,y,z in [v.co for v in h.data.vertices]],[(x+.074,y*1.1,.595+(z-.56)*.7) for x,y,z in [v.co for v in h.data.vertices]])
        pts=[v.co.copy() for v in h.data.vertices]
        ribbon=[]
        def section_at(row,col):
            low,high=next((l,r) for l,r in [(0,5),(5,11),(11,16)] if l<=col<r)
            return pts[16*row+low].lerp(pts[16*row+high%16],(col-low)/(high-low))
        for j in range(len(pts)//16):
            k=(j//6)*6
            for u in range(16):
                v=section_at(k,u).lerp(section_at(min(k+6,30),u),(j-k)/6)
                spine=V(halo[k//6]).lerp(V(halo[min(k//6+1,5)]),(j-k)/6)
                ribbon.append(tuple(spine+(v-spine)*1.437))
        tape=np.array(ribbon).reshape((-1,16,3))
        for i in [0,len(tape)-1]:
            root=V(halo[0] if i==0 else halo[-1])
            tape[i]+=np.array(root)-tape[i].mean(axis=0)
        ribbon=tape.reshape(-1,3)
        keymesh(h,'Three-sided folded tape',ribbon,[(7.008,0),(7.756,1),(13.729,1),(14.388,0)])
        crease=h.modifiers.new('Triangular stock','EDGE_SPLIT')
        crease.use_edge_angle=True;crease.use_edge_sharp=False
        animate(crease,'split_angle',[(13.726,.154),(14.395,1.703)])
        show(h,7.014)
        l=pipe('Halo  /  racing edge',[(x,y,z+.0221) for x,y,z in halo[:-1]],.0051,'vermilion',car,10,4)
        fold(l,7.128,7.812,[(x,y,.544) for x,y,z in [v.co for v in l.data.vertices]])
        show(l,7.048)
    strut=pipe('Halo   /   central strut',[(-.371,0,.563),(-.394,0,.661),(-.455,0,.768)],[.034,.022,.029],'carbon',car,12)
    # Both legs and their central post share the same time curve and
    # centre at the front of the hoop, including the overshoot.
    stow=[];deploy=[]
    for j,p in enumerate(strut.data.vertices):
        x,y,z=p.co
        fraction=(j//12)*.5
        stow.append((x,y,.531+.013*z))
        deploy.append((x+.074*fraction,y*1.1,.558+.037*fraction+(z-.56)*.7))
    fold(strut,7.028,7.812,stow,deploy)
    conduct(strut,[(.0161*(j%12-4),7.079+.187*(j//12)/2) for j in range(len(strut.data.vertices))])
    show(strut,7.014)
    foot=loft('Halo foundation',[(-.522,0,.104,.517,.591,0),(-.478,0,.126,.541,.596,0),(-.409,0,.086,.54,.607,0),(-.374,0,.044,.545,.628,0),(-.335,0,.037,.538,.593,0)],'vermilion',car,3,14,.672)
    for a in [-1,1]:
        rod('Hoop / inserts',(-.396,.041*a,.592),(-.396,.041*a,.605),.009,'alloy',car,12)
        rod('Hoop / socket',(-.396,.041*a,.604),(-.396,.041*a,.606),.005,'rim',car,6)
        # Side access line and flush quarter turns set into the cowl.
        wrapped(nose,'Panel / break','wine',lambda u,v:(-1.207+.068*v+.0046*u,.371+.184*v),a,2,14,.0069)
        for x,z in [(-1.206,.396),(-1.168,.517),(-.897,.52),(-.805,.458)]:
            wrapped(nose,'Panel / insert','alloy',lambda u,v:(x+.011*u,z+.009*v),a,2,2,.008)

    fold(foot,6.947,7.338,[(x,y,.506) for x,y,z in [v.co for v in foot.data.vertices]])

def aero():
    collection('03   •   Aerodynamics  /  swan neck')
    # The rear margin is folded cross-grain first. The four deep folds
    # on each side turn into strakes only as the carbon front arrives.
    # In the paper state there is a common strip across the full diffuser.
    def concertina(fences):
        # (length, depth, rising edge of each lip)
        run=[(1.411,.128,.092),(1.741,.151,.08),(1.994,.182,.069),
             (2.174,.224,.059),(2.315,.258,.056)]
        half=[(.067,1)]
        for k in range(3):
            h=.117+.137*k
            half.extend([(h-.013,1),(h+.01,.031),(h+.023,0),(h+.045,1)])
        half.append((.484,1))
        cross=[(-y,q) for y,q in half[::-1]]+[(0,1)]+half
        plan=[]
        for j,(x,roof,sole) in enumerate(run):
            extent=0
            for k,(y,q) in enumerate(cross):
                if k:extent+=math.hypot(y-cross[k-1][0],(roof-sole)*(q-cross[k-1][1]))
                plan.append((x+.526,extent,0))
            for k in range(len(cross)):
                plan[-k-1]=(x+.526,plan[-k-1][1]-extent*.5,0)
        def pose(t):
            points=[]
            for j,(x,roof,sole) in enumerate(run):
                for k,(y,q) in enumerate(cross):
                    n=abs(y)
                    u=ease(6.042+n*.791,7.932+n*.807,t)
                    openup=ease(6.769+.57*n,8.321+.648*n,t)
                    px=lerp(1.686+(x-1.816)*.288,x,u)
                    py=y*lerp(.36,1,u)
                    qz=sole+(roof-sole)*q
                    pz=lerp(.108+(j-1.87)*.013+(k%2)*.004,qz,u)
                    pz+=.051*sin(pi*openup)*(.52-q)
                    points.append((px,py,pz))
            return points
        fan=mesh('Sheet / diffuser return',pose(9),faces_grid(len(run),len(cross)),'folio',car,False,plan)
        register(fan,[(.247*(x-2.656),.611) for x,y,z in plan])
        stock(fan,.0048)
        times=[6.006,6.46,6.897,7.367,7.731,8.061,8.366,8.713]
        for i,t in enumerate(times[:-1]):
            k=([(times[i-1],0)] if i else [])+[(t,1),(times[i+1],0)]
            keymesh(fan,'Reverse fold %02d'%i,pose(t),k)
        show(fan,6.005,16.912)
        for side,flap in fences:
            # The paired return tips are sewn to the lower endplate edge.
            # Sample that edge directly, including its little over-centre snap.
            keys=flap.data.shape_keys
            action=keys.animation_data.action
            curves={c.data_path:c for c in action.layers[0].strips[0].channelbag(keys.animation_data.action_slot).fcurves}
            def tab(f):
                pts=[]
                for j in range(5):
                    u=j/4
                    upper=V((0,0,0))
                    for ix,factor in ((0,1-u),(1,u)):
                        p=keys.key_blocks[0].data[ix].co.copy()
                        for item in list(keys.key_blocks)[1:]:
                            p+=(item.data[ix].co-item.relative_key.data[ix].co)*curves[item.path_from_id('value')].evaluate(f)
                        upper+=factor*p
                    i=2+j//2
                    px,roof,_=run[i]
                    if j%2:
                        px=.5*(px+run[i+1][0]);roof=.5*(roof+run[i+1][1])
                    lower=V((px,side*.484,roof))
                    ridge=lower.lerp(upper,.497)+V((.023*(1-u),-.046*side,-.018))
                    pts.extend((tuple(lower),tuple(ridge),tuple(upper)))
                return pts
            frames=list(range(F(8.969),F(10.698)+1))
            unfolded=[(2.526+j*.113,side*(.96+.098*k),0) for j in range(5) for k in range(3)]
            web=mesh('Sheet / tail saddle',tab(frames[-1]),faces_grid(5,3),'folio',car,False,unfolded)
            stock(web,.0047)
            register(web,[(.026+.081*(j-1),.287) for i in range(5) for j in range(3)])
            for k,f in enumerate(frames[:-1]):
                cues=([((f-2)/fps,0)] if k else [])+[((f-1)/fps,1),(f/fps,0)]
                keymesh(web,'Hinge %03d'%k,tab(f),cues)
            show(web,8.96,16.86)
    fences=[]
    # One accordion strip becomes four cambered blades. Both ends slide
    # in the planes of the moving fences while the folded returns close.
    uprights={}
    for side in [-1,1]:
        p=link('Front fence / hinge',None,car,(0,side*.997,.072))
        animate(p,'rotation_euler',[(t,(side*math.radians(k),0,0)) for t,k in [(-1.3,-90),(-.12,-46.15),(.073,-40.61),(.216,-36.11),(.324,-31.63),(.42,-34.74),(.532,-21.09),(.637,6.18),(.752,-3.43),(.837,1.035),(.941,0)]])
        uprights[side]=p
    fc=uprights[1].animation_data
    lean=next(c for c in fc.action.layers[0].strips[0].channelbag(fc.action_slot).fcurves if c.data_path=='rotation_euler' and c.array_index==0)
    times=[i/fps for i in range(0,round(1.5*fps))]+[1.5,11.462]
    def score_keys(ob,sets):
        for i,(t,row) in enumerate(zip(times,sets)):
            vals=([(times[i-1],0)] if i else [])+[(t,1),(times[i+1] if i+1<len(times) else 11.928,0)]
            k=keymesh(ob,'Foreplane %02d'%i,row,vals)
            animate(k,'value',vals,'LINEAR')
    chord=[0,.17,.53,.84,1]
    slats=[];previous=[]
    for j in range(4):
        def section(a,u):
            w=abs(a)
            x=-2.683+.099*j+.117*w*w+.046*ease(.1,.538,w)-.021*ease(.71,.983,w)+(.135-.007*j)*u-.012*j*w*w
            z=.066+.031*j+(.022+.0114*j)*u+.0046*sin(pi*u)+(.014+.0189*j)*ease(.126,.533,w)*(1-.301*ease(.598,.946,w))-.006*w+.018*w**5
            x-=(.057*j/3+.018*u)*w**5
            z-=.031*(1-ease(.063,.333,w))*(j/3)
            # Each inner root turns flat under the nose.
            z=lerp(.064+.0202*j+.0109*u,z,ease(.106,.362,w))
            return x,a*.997,z
        ys=np.linspace(-1,1,43)
        # Set a thickness of stock between neighbouring blades even at
        # the tight return by the nose. The outermost sections slide on
        # the endplate hinge, preserving their shared spanwise endpoints.
        def pitch_gap(upper,lower,tilt,shade):
            out=[]
            for i,w in enumerate(ys):
                line=upper[5*i:5*i+5]
                prior=lower[5*i:5*i+5]
                ax,_,az=zip(*line)
                bx,_,bz=zip(*prior)
                lo=max(ax[0],bx[0]);hi=min(ax[-1],bx[-1])
                offsets=[p for p in [*ax,*bx] if lo<=p<=hi]
                lift=0
                if offsets:
                    clearance=shade+.0021*ease(.041,.147,abs(w))
                    lift=max(0,clearance+(np.interp(offsets,bx,bz)-np.interp(offsets,ax,az)).max())
                adjust=math.copysign(1,w)*math.tan(tilt)*ease(.592,1,abs(w))
                for x,y,z in line:
                    out.append((x,y-lift*adjust,z+lift))
            return out
        # As resin takes the crease the leading edge retreats towards
        # the quarter chord. Preserve the four roots and their attachment
        # points against the fences, with daylight between the blades.
        def foil(y,u):
            length=ease(.131,.327,abs(y))*(1-ease(.711,.989,abs(y)))
            trim=length*(.104 if j==0 else .226)
            x,a,z=section(y,u+trim*(1-u))
            return (x+.019*length*(1-u)*ease(.422,.748,abs(y)),a,z+(.0038*j+.0009)*length-.027*length*ease(.535,.718,abs(y)))
        vs=[foil(y,u) for y in ys for u in chord]
        if j:vs=pitch_gap(vs,behind,0,.0148)
        slats.append(vs)
        printed=[(-3.063+.193*j+.132*v+.079*y*y,y,0) for y in ys for v in chord]
        ob=mesh('Front  /   element %d'%(j+1),vs,faces_grid(len(ys),5),['carbon','vermilion','carbon','vermilion'][j],car,True,printed)
        if j in (0,3):register(ob,[(.147*(v-.297),.47) for h in ys for v in [0,.17,.53,.84,1]])
        stock(ob,.011 if not j else .0081)
        trailing=ob.vertex_groups.new(name='Airfoil  /  taper')
        for k,weight in enumerate([.504,1,.742,.367,.067]):
            trailing.add(list(range(k,len(vs),5)),weight,'REPLACE')
        depth=ob.modifiers['Paper stock']
        depth.vertex_group=trailing.name
        animate(depth,'thickness_vertex_group',[(11.457,.719),(11.927,.047)])
        animate(depth,'thickness',[(11.457,.011 if not j else .0081),(11.928,.0056 if not j else .0041)])
        bevel(ob,.00061,2,False)
        # The paper blading is faceted, with four true spanwise bends and
        # a narrow return at the trailing edge. The foil section is released
        # only once combustion reaches the wing.
        ribs=[0,4/21,12/21,17/21,1]
        angular=[]
        for h in ys:
            w=abs(h);side=1 if h>=0 else -1
            for k in range(4):
                if ribs[k]-1e-6<=w<=ribs[k+1]+1e-6:break
            u0,u1=ribs[k:k+2];t=clamp((w-u0)/(u1-u0))
            for v in [0,.17,.53,.84,1]:
                aa=V(section(side*u0,0)).lerp(V(section(side*u0,1)),v)
                bb=V(section(side*u1,0)).lerp(V(section(side*u1,1)),v)
                r=aa.lerp(bb,t)
                kink=lerp([0,.008,.028,.009,-.001][k],[0,.008,.028,.009,-.001][k+1],t)
                r.x+=kink*(.487+j*.24)+(.006*j-.021*v)*ease(.037,.24,w)
                r.z+=.002*v+kink*(.305+j*.19)-.004*(v==1)+(.0237*j-.008*v)*ease(.099,.337,w)*(1-.236*ease(.826,1,w))
                # The four chords overlap in plan. In paper the fold over
                # the leading one-third of each blade is a little broader.
                # The thin slot beyond it reads as a single dark rule.
                wall=ease(.046,.25,w)*(1-ease(.729,1,w))
                r.x+=wall*(-.034*(1-v)+.005*v-.009*j)
                r.z+=wall*(-.0091*j-.011*(1-v)*(j>0)+.0064*v)
                r.z-=.023*ease(.147,.44,w)*(1-ease(.671,1,w))*ease(.53,.997,j/3)
                angular.append(tuple(r))
        def flutter(t):
            # Turn each straight chord about its leading crease. A second
            # diagonal in the inboard panel rises before the tip comes down.
            snap=.586+.213*j
            open_now=1-ease(-.286+.191*j,snap,t)
            open_now-=.167*exp(-((t-snap-.013)/.061)**2)
            open_now+=.054*exp(-((t-snap-.108)/.044)**2)
            tilt=lean.evaluate(F(t))
            frame=[]
            for i,(x,y,z) in enumerate(angular):
                row=i//5
                s0=abs(ys[row]);v=chord[i%5]
                x0,_,z0=angular[row*5]
                shoulder=max(0,1-abs(s0-.572)/.418)
                r=open_now*(.084+.115*shoulder+.079*j)*ease(.121,.342,s0)*(1-.962*ease(.526,.996,s0))
                dx=x-x0;dz=z-z0
                x=x0+dx*cos(r)-dz*sin(r)
                z=z0+dz*cos(r)+dx*sin(r)
                z+=open_now*((.006-.001*j)*shoulder+.022*ease(.147,.391,s0)*(1-.967*s0)-.006*j*s0)
                # Fold the blade ends into the hinge rather than beyond it.
                cap=float(np.interp(x,[-2.579,-2.562,-2.486,-2.199,-2.102,-2.059],[.077,.21,.326,.379,.354,.092]))
                z-=ease(.817,1,s0)*max(0,z-.072-(cap-.072)*cos(tilt))
                y-=math.copysign(1,y)*(z-.072)*math.tan(tilt)*ease(.592,1,s0)
                frame.append((x,y,z))
            # Fold along the two principal spanwise scores. Both faces
            # of each leaf seat against the moving fence, even when the
            # individual blades have different opening angles.
            for sign in (-1,1):
                ribs=(4,11,18,21)
                for col in range(5):
                    rail=[]
                    for h in ribs:
                        r=V(frame[5*(21+sign*h)+col])
                        lower=(.0124*j+.0023*col+(.019-.003*j)*open_now)*[0,1,.569,.633][ribs.index(h)]
                        r.z-=lower
                        r.y+=sign*lower*math.tan(tilt)*ease(.592,1,h/21)
                        rail.append(r)
                    for m in range(3):
                        for h in range(ribs[m],ribs[m+1]+1):
                            p=rail[m].lerp(rail[m+1],(h-ribs[m])/(ribs[m+1]-ribs[m]))
                            frame[5*(21+sign*h)+col]=tuple(p)
            # Unfold the broad transverse fan. It starts as a single
            # shallow panel with a pair of angular peaks. The four chords
            # break from it in sequence, latching from the front back.
            for side in (-1,1):
                lock=.558+.209*j+.027*side
                loading=1-ease(lock-.323,lock,t)
                loading+=.046*exp(-((t-lock+.326)/.102)**2)
                loading-=.057*exp(-((t-lock-.047)/.046)**2)
                if abs(loading)<.0001:continue
                a=math.tan(tilt)
                for ix in range(4,22):
                    k=21+side*ix
                    u=ix/21.
                    peak=np.interp(ix,[4,11,18,21],[0,1,.133,0])
                    fan=ease(4.,8.9,ix)
                    for col,v in enumerate(chord):
                        x,y,z=frame[k*5+col]
                        xopen=x-.019*(3-j)*peak-.023*peak*(1-v)
                        zopen=.094+.0241*j+.011*v+peak*(.147+.011*j+.012*v)
                        height=lerp(z,zopen,fan*loading)
                        delta=height-z
                        frame[k*5+col]=(lerp(x,xopen,loading),y-side*delta*a*ease(.592,1,u),height)
                for col in range(5):
                    for L,H in [(4,11),(11,18),(18,21)]:
                        left=V(frame[5*(21+side*L)+col])
                        right=V(frame[5*(21+side*H)+col])
                        for h in range(L+1,H):
                            frame[5*(21+side*h)+col]=tuple(left.lerp(right,(h-L)/(H-L)))
            return frame
        phases=[flutter(t) for t in times]
        if j:phases=[pitch_gap(s,b,lean.evaluate(F(t)),.0136) for t,b,s in zip(times,previous,phases)]
        score_keys(ob,phases)
        if j>0:
            def tucked(retreat,entry):
                out=[]
                for idx in range(len(ys)):
                    p=V(retreat[idx*5+4]);q=V(entry[idx*5])
                    # The narrow valley is shorter than either chord.
                    valley=p.lerp(q,.562)+V((-.018,0,-.013))
                    out.extend([tuple(p),tuple(valley),tuple(q)])
                return out
            bands=[tucked(left,right) for left,right in zip(previous,phases)]
            blank=[(-3.063+.193*j-.061*(1-v)+.079*y*y,y,0) for y in ys for v in [0,.5,1]]
            # Open the slots between the blades. Paper tabs at the nose,
            # the two adjusters and the fences carry the folded returns.
            tabs=[f for i,f in enumerate(faces_grid(len(ys),3)) if i//2 in (0,7,14,19,20,21,22,27,34,41)]
            dart=mesh('Front / flap valley',tucked(behind,vs),tabs,'folio',car,False,blank)
            stock(dart,.0031)
            score_keys(dart,bands);show(dart,-.5,12.697)
        previous=phases;behind=vs
        cotton_fuzz(ob,list(range(0,len(vs),5)),-.211,11.627,1187)
        mod=ob.modifiers.new('Four creases','EDGE_SPLIT')
        mod.use_edge_angle=True;mod.use_edge_sharp=False
        animate(mod,'split_angle',[(11.41,.016),(11.923,1.247)])
        edgepts=[tuple(V(v)+V((0.,0.,.00055))) for v in vs[4::5]]
        trim=pipe('Trailing foil   /   inlay',edgepts,.00129,'alloy' if j!=2 else 'stripe',car,8)
        fold(trim,-1.132+.115*j,.602+j*.212,[(x-.019*j,y*1.01,.018+j*.002) for x,y,z in [v.co for v in trim.data.vertices]],[(x+.086*(1-abs(y)),y*.974,z+(.037+.026*j)*(.31+abs(y))+.034) for x,y,z in [v.co for v in trim.data.vertices]],.53,.049)
        if j==0:
            # Draw the entire forward cut edge up into the first blade.
            # Both edges of the pleat sample the keyed material. As the
            # front closes, a Z-shaped lip rolls up under the leading
            # edge. Only the central saddle remains visible behind it.
            for side in [-1,1]:
                ribs=[0,9,11,13,16,19,21]
                load=[13+side*i for i in range(7,14)]
                ids=[5*(21+side*i) for i in ribs]
                blade=read_edge(ob,ids)
                page=read_edge(paper_stock,load)
                def web(f):
                    t=(f-1)/fps
                    a=blade(f);b=page(f)
                    drawn=ease(.088,1.317,t)
                    seat=ease(1.812,3.304,t)
                    pts=[]
                    for k,(head,toe) in enumerate(zip(a,b)):
                        distance=max(0.,head[0]-toe[0])
                        airborne=ease(.102,.277,distance)
                        q=ribs[k]/21
                        toe=lerp(toe,head+np.array([.074,0,-.022]),seat)
                        ridge=lerp(head,toe,.292)
                        heel=lerp(head,toe,.638)
                        ridge[0]-=.073*airborne
                        ridge[2]=lerp(head[2]-.014,[.025,.056,.078,.104,.089,.053,.029][k],airborne)
                        heel[2]=toe[2]+.009-.003*seat
                        heel[0]+=lerp(.027,.019,airborne)
                        ridge[0]+=lerp(.008,.021,seat)*(1-airborne)
                        pts.extend([head,ridge,heel,toe])
                    return pts
                ft=list(range(1,F(3.323)+1))
                blank=[]
                for k,i in enumerate(ribs):
                    pos=V(paper_stock.data.vertices[load[k]].co)
                    for r in range(4):
                        blank.append((pos.x+.451*(1-r/3),pos.y,0))
                leaf=mesh('Front / reverse paper hinge',web(ft[-1]),faces_grid(7,4),'folio',car,False,blank)
                stock(leaf,.0041)
                register(leaf,[(.264*(k-3),-.257*(r-1.036)) for k in range(7) for r in range(4)])
                conduct(leaf,[(.16*(r-1),-.025+.751*(i/21)) for i in ribs for r in range(4)])
                for k,f in enumerate(ft[:-1]):
                    curve=([((f-2)/fps,0)] if k else [])+[((f-1)/fps,1),(f/fps,0)]
                    keymesh(leaf,'Wing return %d'%k,web(f),curve)
                show(leaf,-.4,12.49)
        if j in (1,2):
            for side in [-1,1]:
                ids=[(21+side*i)*5 for i in range(22)]
                def slim(row):return [(row[k][0]-.0024,row[k][1],row[k][2]+.0031) for k in ids]
                vane=pipe('Scored / intermediate foil',slim(vs),.00158,glow,car,5)
                score_keys(vane,[tubepts(slim(row),.00158,5) for row in phases])
                show(vane,-.4,.452+.145*j)
        if j in (0,3):
            # Hot leading edges use the same shape-key positions as their blades.
            for side in [-1,1]:
                ids=[5*k for k in range(21,43)] if side==1 else [5*k for k in range(21,-1,-1)]
                def track(row):return [(row[i][0]-.003,row[i][1],row[i][2]+.004) for i in ids]
                foil=pipe('Scored   /  gold foil',track(vs),.0039,glow,car,7)
                score_keys(foil,[tubepts(track(row),.0039,7) for row in phases])
                show(foil,-.4,.627+j*.216)
        for a in [-1,1]:
            edgeids=[(21+a*h)*5 for h in range(22)]
            cue=.59+j*.216
            line=lineglow('Auric ink / leading edge',[(phases[-1][l][0],phases[-1][l][1],phases[-1][l][2]+.0021) for l in edgeids],cue,1.71+j*.216,.0051,car)
            # Seat the highlights on the animated leading edge through
            # the final snap and the short backlash of the pitch pins.
            for section_id,lp in enumerate(line.data.splines[0].points):
                path=[]
                for step,tt in enumerate(times[:-1]):
                    if tt<cue-.061:continue
                    x,y,z=phases[step][edgeids[section_id]]
                    path.append((tt,(x,y,z+.0021,1)))
                animate(lp,'co',path,'LINEAR')
    # Two narrow folded saddles pin the rear chord to the lower nose
    # return. Sample both moving edges, including their different rebounds.
    # Each stay keeps the same length across its transverse reverse fold.
    for a in (-1,1):
        sole=read_edge(ob,[(21+a)*5+k for k in range(5)])
        pad=read_edge(paper_stock,[27+13+a*4,13+a*4])
        def saddle(frame):
            base=sole(frame)
            fore,aft=pad(frame)
            u=(base[:,0]-fore[0])/(aft[0]-fore[0])
            cap=fore+(aft-fore)*u[:,None]
            mid=(base+cap)*.5
            gap=np.linalg.norm(base-cap,axis=1)
            mid[:,1]-=a*np.sqrt(np.maximum(0,.017**2-.25*gap**2))
            return np.stack((base,mid,cap),axis=1).reshape(-1,3)
        records=[]
        for f in range(F(0),F(11.762)+1):
            pose=saddle(f)
            if records and np.max(np.abs(pose-records[-1][1]))<1e-6:continue
            records.append((f,pose))
        records.append((F(12.24),saddle(F(12.24))))
        layout=[(-2.527+.109*v,a*(.043+.017*j),0) for v in chord for j in range(3)]
        stay=mesh('Front / folded saddle',records[-1][1],faces_grid(5,3),'folio',car,False,layout)
        stock(stay,.0036)
        for i,(f,pose) in enumerate(records[:-1]):
            t=(f-1)/fps
            k=keymesh(stay,'Seat %03d'%i,pose,[(t,1),((records[i+1][0]-1)/fps,0)])
            cue=([((records[i-1][0]-1)/fps,0)] if i else [])+[(t,1),((records[i+1][0]-1)/fps,0)]
            animate(k,'value',cue,'CONSTANT')
        show(stay,-.51,12.352)
    for a in [-1,1]:
        # End plates pivot about their bottom crease with a sinusoidal hinge path.
        silhouette=[(-2.574,.071),(-2.562,.197),(-2.486,.265),(-2.199,.322),(-2.102,.296),(-2.059,.099),(-2.145,.062)]
        plate=uprights[a]
        points=[(x,0,z-.07) for x,z in silhouette]
        end=mesh('Winglet  /  folding endplate',points,[tuple(range(len(points)))],'vermilion',plate,plan=[(x,a*(.905+z),0) for x,_,z in points])
        top=[(x,y,z+(.096 if i in (2,3,4) else .036 if i==1 else 0)) for i,(x,y,z) in enumerate(points)]
        keymesh(end,'Standing ear',top,[(-.31,1),(1.303,.851),(11.434,.847),(11.973,0)])
        stock(end,.013);bevel(end,.004,3)
        for x,z in [(-2.499,.028),(-2.446,.153),(-2.145,.181),(-2.116,.045)]:
            rod('Counterbore',(x,.009*a,z),(x,.015*a,z),.011,'rim',plate,16)
            rod('Countersunk fastener',(x,.014*a,z),(x,.016*a,z),.0065,'alloy',plate,6)
        badge('Front / insignia','mark',lambda u,v:(-2.421+.192*(u if a<0 else 1-u),.023*a,.066+.104*v),plate)
        badge('Wing / inspector','series',lambda u,v:(-2.455+.247*(u if a<0 else 1-u),.022*a,.026+.029*v),plate)
        pipe('Winglet   /  trap',[(x,.006*a,z-.067) for x,z in silhouette[1:5]],.008,'carbon',plate,res=3)
        ear=lineglow('Winglet   /   crease',[(x,.0027*a,z) for x,_,z in points],-.63,1.07,.0078,plate)
        for i,lp in enumerate(ear.data.splines[0].points):
            x,_,z=points[i]
            delta=top[i][2]-z
            animate(lp,'co',[(t,(x,.0027*a,z+delta*v,1)) for t,v in [(-.31,1),(1.303,.851),(11.434,.847),(11.973,0)]])
        # Each slot has a pair of machined feet seated on the chord,
        # with an arched web carrying the load from one foil to the next.
        # The outboard adjuster runs on a tiny threaded barrel.
        for rib in [6,13,18]:
            row=21+a*rib
            for step in range(3):
                j=row*5
                bottom,top=slats[step:step+2]
                foot=V(bottom[j+3])
                heel=V(top[j+1])
                mid=(foot+heel)*.5
                mid.x-=.009 if rib==13 else .003
                shape=[]
                for p,d in [(foot,.011),(mid,.0068),(heel,.01)]:
                    shape.append([tuple(p+V((u*d,0,u*.0034))) for u in (-1,0,1)])
                adjust=partpanel('Wing / slot stay',shape,'carbon',car,True,.0061)
                bevel(adjust,.001,2,False)
                pad=V(top[j+1])
                # Countersunk fasteners and the small milled face of the
                # barrel lie along the correct local airfoil normal.
                across=V(top[j+2])-V(top[j])
                normal=V((-across.z,0,across.x)).normalized()
                rod('Wing / bush',pad-.004*normal,pad+.002*normal,.0061,'rim',car,12)
                rod('Wing / screw',pad+.0018*normal,pad+.00239*normal,.0042,'alloy',car,6)
                if rib==13:
                    rod('Wing / micrometer',foot.lerp(mid,.38),mid.lerp(heel,.56),.0057,'rim',car,10)
                    rod('Wing / clavette',mid-V((0,.006,0)),mid+V((0,.006,0)),.0037,'alloy',car,10)
        # Floor, turning vanes and diffuser strakes.
        outline=[(-1.176,.235),(-1.105,.481),(-.81,.716),(-.48,.781),(.303,.752),(.98,.724),(1.362,.713),(1.553,.526),(2.247,.485)]
        floor=partpanel('Ground effect   /   floor', [[(x,0,.088),(x,y*a*.84,.087+.034*ease(1,2.24,x)),(x,y*a,.09+.096*ease(1,2.24,x))] for x,y in outline],'carbon',car,True,.019)
        fold(floor,1.36,5.23)
        def floor_fold(ob):
            pts=[]
            for j,vv in enumerate(ob.data.vertices):
                x,y,z=vv.co
                pts.append((x,y*.682,z+.077*abs(y)+.033*abs(sin(x*2.37))))
            keymesh(ob,'Folded keel',pts,[(1.431,0),(5.47,1),(13.195,1),(13.82,0)])
        floor_fold(floor)
        # A carbon roof for the floor inlet. Three swept vanes separate
        # the channels under the leading edge, ending on the lower plane.
        rails=[(-1.117,.397,.237),(-1.044,.531,.263),(-.921,.626,.259),
               (-.793,.708,.232),(-.691,.747,.199),(-.521,.769,.144),(-.282,.755,.112)]
        def runner(t,dx=0):
            return [(x+dx,a*(.27+(y-.27)*t),z+.016*sin(pi*t)-.018*(1-t)) for x,y,z in rails]
        top=partpanel('Floor / throat vane',[runner(v) for v in [0,.23,.49,.77,1]],'carbon',car,True,.008)
        bevel(top,.002,2,False);fold(top,3.16,4.821)
        for t0 in [.451,.721,.997]:
            rail=runner(t0)
            g=partpanel('Floor / channel strake',[[p,(p[0]-.018*t0,p[1]-.041*a,.088)] for p in rail],'carbon',car,True,.006)
            bevel(g,.002,2,False);fold(g,3.12,4.87)
        edge=pipe('Floor / flash',[tuple(V(k)+V((0,.004*a,.002))) for k in runner(1)],.0031,'alloy',car,8,4)
        fold(edge,3.217,4.837)
        # Turned outer lips, detailed with two little groups of vanes.
        for h in range(5):
            x0=-.186+h*.088
            airguide=partpanel('Floor / scroll vane',[
                [(x0+dx,(.745+dy)*a,z),(x0+dx-.024,(.787+dy)*a,z+.009)]
                for dx,dy,z in [(.004,.0,.113),(.018,-.005,.134),(.048,-.012,.139),(.073,-.013,.122)]],
                'carbon',car,True,.0048)
            fold(airguide,3.931,4.516)
        # The trailing lip is suspended just above the floor.
        turns=[(.248,.771,.132),(.394,.77,.132),(.675,.758,.134),
              (1.007,.733,.146),(1.165,.734,.171),(1.314,.744,.183)]
        hwing=partpanel('Floor / scythe edge',[
            [(x,a*(y+v),z+.269*v) for v in [-.069,-.031,0]] for x,y,z in turns],'carbon',car,True,.008)
        fold(hwing,3.891,5.075)
        for x,y,z in turns[1:]:
            rod('Floor / blade stay',(x,a*(y-.039),.084),(x,a*(y-.019),z),.0044,'alloy',car,10)
        for i in range(2):
            coords=[(-1.106,.391+.088*i,.232),(-.796,.62+.094*i,.174),(-.446,.734+.047*i,.129),(-.29,.728+.031*i,.121),(.077,.721+.026*i,.113),(.793,.708+.017*i,.103),(1.34,.702+.012*i,.154)]
            fence=partpanel('Floor   /  edge wing', [[(x,a*y,z),(x+.009,a*(y-.019),.088)] for x,y,z in coords],'carbon',car,True,.012)
            fold(fence,1.11+i,5.46+.13*i);floor_fold(fence)
        path=[(-1.106,a*.48,.232),(-.796,a*.714,.174),(-.446,a*.781,.129),(-.29,a*.759,.121),(.077,a*.747,.113),(.793,a*.725,.103),(1.34,a*.714,.154)]
        strip=pipe('Floor   /  pinstripe',path,.0047,'stripe',car,8,5)
        fold(strip,2.66,5.63);floor_fold(strip)
        for j in range(4):
            y=.155+j*.093
            slat=partpanel('Venturi  /   strake',[[(x,y*a,z),(x,(y+.025)*a,.064)] for x,z in [(1.382,.119),(1.986,.223),(2.31,.265)]],'carbon',car,False,.014)
            fold(slat,5.17,6.43+.168*j)
        # DRS structure.
        pylon=pipe('Swan neck   /   support',[(1.97,.112*a,.275),(2.131,.126*a,.466),(2.201,.132*a,.618),(2.155,.132*a,.687),(2.08,.13*a,.662)],(.027,.012),'carbon',car,12,5)
        neck=[tuple(v.co) for v in pylon.data.vertices]
        fold(pylon,8.94,10.4,[(x-.249,y*.871,.114+.019*z) for x,y,z in neck],[(x+.021,y*.948,.56*z+.035) for x,y,z in neck])
        show(pylon,8.932)
        flap=partpanel('Rear  /  end fence',[[(2.00,a*.482,.39),(2.384,a*.51,.369)],[(2.013,a*.515,.616),(2.469,a*.528,.661)],[(2.045,a*.531,.845),(2.495,a*.539,.932)]],'vermilion',car,False,.0168)
        for loopid in flap.data.loops:
            x,y,z=flap.data.vertices[loopid.vertex_index].co
            flap.data.uv_layers['Plan'].data[loopid.index].uv=(.5+(x+.163)/6.5,.5+a*(z+.229)/4)
        inspection(flap,[((-a)*(v.co.x-2.253)/.251,(v.co.z-.697)/.243,2.) for v in flap.data.vertices])
        bevel(flap,.0041,3);show(flap,8.96)
        fold(flap,8.96,10.49,[(x-.23,a*(.251+z*.172),.078+z*.049) for x,y,z in [v.co for v in flap.data.vertices]],[(x-.061,a*(.389+.231*(z-.27)),.176+z*.60) for x,y,z in [v.co for v in flap.data.vertices]])
        fences.append((a,flap))
        # Recessed endplate hardware and the long cut at the DRS hinge.
        # Project onto the actual two facets of the outer plate. Centre
        # the stock on the score so the printed film registers on both sides.
        from mathutils.bvhtree import BVHTree
        flap.modifiers['Paper stock'].offset=0
        fence=BVHTree.FromPolygons([v.co for v in flap.data.vertices],[p.vertices[:] for p in flap.data.polygons])
        def outer(x,z,depth=.00953):
            pos,_,_,_=fence.ray_cast(V((x,a*.8,z)),V((0,-a,0)))
            assert pos is not None,(x,z)
            return pos+V((0,a*depth,0))
        fitting=spin_group('DRS  /  ferrules',.574,9.625,10.53)
        for x1,z1 in [(2.072,.658),(2.088,.81),(2.232,.849),(2.427,.861),(2.427,.707),(2.371,.568)]:
            yy=abs(outer(x1,z1,.0084).y)
            h=z1-.574
            rod('DRS pivot',(x1,a*(yy-.017),h),(x1,a*(yy+.0024),h),.0112,'rim',fitting,20)
            rod('DRS / key',(x1,a*(yy+.0024),h),(x1,a*(yy+.0034),h),.0069,'alloy',fitting,6)
            rod('DRS / socket',(x1,a*(yy+.0034),h),(x1,a*(yy+.0039),h),.0034,'shadow',fitting,6)
        p=badge('DRS fence  /  27','number',lambda u,v:outer(2.116+.281*(u if a<0 else 1-u),.612+.19*v),car,24,12)
        show(p,11.48)
        for j in range(3):
            pts=[outer(2.137+.223*u+.015*j,.458+.038*j+.047*u,.0096) for u in np.linspace(0,1,7)]
            wing=pipe('Tail   /  pressure bleed',pts,.0052,'carbon',car,8);fold(wing,9.21,10.51,[(x-.15,y,.125+.01*z) for x,y,z in [v.co for v in wing.data.vertices]])
    for j in range(4):
        def point(y,u):
            if j<2:
                # Channel the two beam elements around the collector. The
                # lower surface runs just above the rain light and the upper
                # surface arches clear of the hot lip and the wastegates.
                edge=.302+.046*j+.099*u+.053*y*y
                centre=(.273+.019*u) if j==0 else (.527+.041*u)
                z=lerp(centre,edge,ease(.316,.814,abs(y)))
                return 2.013+.25*u+.084*j,y*.462,z
            return 2.006+.263*u+.186*(j-2),y*(.527+.008*(j-2)+.002*u),.646+.125*(j-2)+.105*u+.038*y*y-.023*sin(pi*u)
        rows=[[point(y,u) for u in [0,.21,.53,.82,1]] for y in np.linspace(-1,1,29)]
        el=partpanel('Rear  /  beam' if j<2 else 'Rear  /  DRS',rows,'vermilion' if j==3 else 'carbon',car,True,.0161 if j>=2 else .021)
        bevel(el,.0036,2,False)
        verts=[v.co for v in el.data.vertices]
        show(el,8.12+.41*j)
        if j>=2:
            register(el,[(.271*(u-.755),abs(y)-.133) for y in np.linspace(-1,1,29) for u in [0,.21,.53,.82,1]])
        fold(el,8.12+.41*j,9.44+.48*j,[(x-.169-.04*j,y*.871,.131+.003*j) for x,y,z in verts],[(x+.021,y*.948,.56*z+.138*(i%5/4)) for i,(x,y,z) in enumerate(verts)])
        if j==3:
            wing_curve=BVHTree.FromPolygons(verts,[p.vertices[:] for p in el.data.polygons])
            def stamp(y,u,rise):
                v,n,_,_=wing_curve.find_nearest(V(point(y,u)))
                return v+n*rise
            g=badge('VELA / rear','name',lambda u,v:stamp(.726-1.452*u,.246+.609*v,.00114),car,56,13);show(g,11.3)
            g=badge('Rear  /   valance','team',lambda u,v:stamp(1.348*u-.674,.416+.391*v,-.01731),car,56,13);show(g,11.3)
        if j>=2:
            # The visible line follows the moving flap, including rebound.
            def wickline(pts):
                return tubepts([(x,y,z+.0047) for x,y,z in pts[4::5]],.00362,6)
            line=mesh('DRS / conducting hem',wickline(verts),faces_grid(29,6,True),glow,car,True)
            mid=[(x+.021,y*.948,.56*z+.138*(i%5/4)) for i,(x,y,z) in enumerate(verts)]
            fold(line,8.12+.41*j,9.44+.48*j,wickline([(x-.169-.04*j,y*.871,.131+.003*j) for x,y,z in verts]),wickline(mid))
            show(line,9.479+.29*(j-2),10.556+.455*(j-2))
    concertina(fences)
    mech=spin_group('DRS  /  actuator',.53,9.8,10.94)
    cube('DRS  /  actuator',(2.187,0,.244),(.22,.082,.094),'carbon',.036,mech)
    rod('DRS  /  linkage',(2.18,0,.267),(2.377,0,.362),.014,'alloy',mech)
    cube('Diffuser  /  spine',(2.25,0,-.34),(.146,.119,.157),'carbon',.018,mech)
    for u in (-1,1):
        for v in (-1,1):
            x=2.324
            y=.049*u
            z=-.337+.065*v
            rod('Rain light / screw',(x-.007,y,z),(x+.002,y,z),.0042,'alloy',mech,12)
            rod('Rain light / socket',(x+.002,y,z),(x+.0025,y,z),.0023,'shadow',mech,6)
    for j in range(4):
        for k in range(3):
            y=(k-1)*.031
            z=-.39+j*.036
            cube('Rain light / gasket',(2.326,y,z),(.011,.028,.03),'rim',.0037,mech)
            cube('Rain light / lens',(2.332,y,z),(.012,.024,.025),'wine',.0038,mech)
            cube('Rain light / emitter',(2.337,y,z),(.005,.0183,.0186),'lamp',.0021,mech)
            for n in (-1,0,1):
                rod('Rain light / flute',(2.339,y+n*.0051,z-.009),(2.339,y+n*.0051,z+.009),.00112,'vermilion',mech,6)

def running_gear():
    collection('04   •   Running gear  /  four scrolls')
    for rear in (False,True):
        x=1.87 if rear else -1.64
        w=.204 if rear else .159
        for a in [-1,1]:
            y=a*(1.023-w);z=.361
            t0=ink_time(rear,a)
            t1=t0+1.38
            wheel=link(('Rear' if rear else 'Front')+(' L' if a<0 else ' R')+'   /   spindle',None,ride,(x,y,z))
            def offset(t):
                # The strip waits underneath its own margin. Roll outside
                # the wing fence, then draw the wheel onto the carrier.
                return (.372 if rear else .566)*(1-ease(t0+.668,t1+.04,t))
            hinges=[t0-.847,t0-.686,t0-.514,t0-.342,t0-.14,t0+.041,t0+.683,t0+1.019,t1+.04]
            animate(wheel,'location',[(t,(x,y+a*offset(t),z)) for t in hinges])
            h=.361
            # Roll a non-flat tire cross-section from the paper strip.
            half=[(0,.36),(.27,.36),(.413,.3598),(.432,.3576),(.446,.3576),(.462,.3598),(.775,.358),(.851,.356),(.916,.351),(.971,.339),(1.0,.319),(1.018,.29),(1.013,.26),(.998,.239),(.978,.228),(.929,.224),(.895,.233)]
            section=[(-b,r) for b,r in half[:0:-1]]+half
            n=96
            def unroll(q):
                vs=[]
                for angle in np.linspace(-pi,pi,n+1):
                    for lat,rad in section:
                        # Bend along a changing radius while keeping strip length.
                        d=angle*q
                        crimp=ease(.321,.965,q)
                        depth=(h-rad)*(.027+.973*crimp)
                        xx=(h/q-depth)*sin(d) if q>0 else angle*h
                        zz=(h/q)*(1-cos(d))+depth*cos(d) if q>0 else depth
                        yy=w*lat+math.copysign(.82*(h-rad)*(1-crimp),lat)
                        vs.append((xx,yy,zz-h+.015*(1-q)))
                return vs
            vs=unroll(1)
            # Read the three material rails of this wheel leaf on the
            # actual keyed sheet. The belt starts folded against those
            # coordinates and inherits the same drawing in developed space.
            pivots=range(12,21) if rear else range(9)
            ids=[27*i+13+a*j for i in pivots for j in (11,12,13)]
            origin=np.array([x,y+a*offset(t0),z])
            crease=read_edge(paper_stock,ids)
            raw=np.array([paper_stock.data.vertices[i].co[:] for i in ids]).reshape(9,3,3)
            posed=crease(F(t0-.825)).reshape(9,3,3)-origin
            guide=guide_axle(rear)
            def register_leaf(grid,xx,yy):
                u=float(np.interp(x+xx,guide,range(9)))
                v=2*clamp(.5+.5*a*yy/(w+.117))
                k=min(7,int(u));j=min(1,int(v))
                p=lerp(grid[k,j],grid[k+1,j],u-k)
                r=lerp(grid[k,j+1],grid[k+1,j+1],u-k)
                return lerp(p,r,v-j)
            plan=[tuple(register_leaf(raw,xx,yy)) for xx,yy,_ in unroll(0)]
            mapping=[(k//len(section)/n,(abs(p[1])-1.341)/.659,1.) for k,p in enumerate(plan)]
            # The reverse leaf at the left rear unwinds with its print
            # on the outside. Lay out both rows about the title-block rule.
            if rear and a<0:plan=[(px,-3.31-py,pz) for px,py,pz in plan]
            tire=mesh('Slick  /   continuous scroll',vs,faces_grid(n+1,len(section)),'rubber',wheel,True,plan,rev=True)
            lathe=tire.data.uv_layers.new(name='Tread')
            start=.147*(a+1)+.556*rear
            for corner in tire.data.loops:
                ix,iy=divmod(corner.vertex_index,len(section))
                lathe.data[corner.index].uv=(ix/n+start,.5+.44*a*section[iy][0])
            belt=tire.data.uv_layers.new(name='Belt')
            for corner in tire.data.loops:
                ix,iy=divmod(corner.vertex_index,len(section))
                belt.data[corner.index].uv=(ix/n,2+a*section[iy][0])
            matched=[]
            for i in range(n+1):
                u=i/n
                for lateral,radius in section:
                    # The blank turns down at the shoulder. Its outside
                    # edge becomes the last longitudinal score on the rim.
                    across=radius-.233
                    if lateral*a<.758:across+=.174*(.758-lateral*a)
                    offset=-across
                    matched.append((u,offset,wave_bead(u,t0)))
            signoff(tire,matched)
            axle_print(tire,mapping)
            register(tire,[(w*.686-a*yy,(-1 if rear else 1)*xx) for xx,yy,zz in unroll(0)])
            conduct(tire,[(xx,t0+.169+.296*clamp(.5+.5*a*yy/(w+.114))) for xx,yy,zz in unroll(0)])
            # The rubber meets the desk over a finite patch at full load.
            # A deformation cage lives on the upright, independent of spin.
            lattice=bpy.data.lattices.new('Sidewall / loading')
            lattice.points_u=2;lattice.points_v=3;lattice.points_w=64
            lattice.interpolation_type_w='KEY_LINEAR'
            cage=link('Contact patch',lattice,ride,(x,y,z))
            cage.scale=(.946,.654,.848)
            cage.hide_render=True;cage.display_type='WIRE'
            halfz=max(v.co.z for v in lattice.points)
            halfy=max(v.co.y for v in lattice.points)
            halfx=max(v.co.x for v in lattice.points)
            cage.scale=(.453/halfx,.305/halfy,.3936/halfz)
            for pt in lattice.points:
                px,py,pz=pt.co
                h0=pz*cage.scale.z+z
                # Support the tread on the table plane. The fourth cage
                # station is the edge of a roughly 12 mm long footprint.
                flat=z-.3936*(1-6/63)
                load=1-ease(flat,.083,h0)
                dz=-h0 if h0<=flat+.00001 else -flat*load
                pt.co_deform=(px,py*(1+.029*load),pz+dz/cage.scale.z)
            mod=tire.modifiers.new('Loaded contact patch','LATTICE')
            mod.object=cage
            animate(mod,'strength',[(t1+.154,0),(t1+.468,1)])
            # Clasp the seam before the rebound. The cuff, bead, rim
            # and ink line all contact on the same exposure.
            def roll_timing(j):
                ticks=[t0+q for q in [0,.276,.552,.828,1.104,1.247,1.38]]
                return ([(ticks[j-1],0)] if j else [])+[(ticks[j],1),(ticks[j+1],0)]
            for j,q in enumerate([0,.23,.51,.76,.961,1.]):
                cues=roll_timing(j)
                keymesh(tire,'Curl  %02d'%j,unroll(q),cues)
            keymesh(tire,'Seam lock',[(px,py*1.042,pz) for px,py,pz in vs],[(t1-.08,0),(t1+.033,1),(t1+.105,-.33),(t1+.18,0)],-2)
            def polygon_stock(ob,verts,nseg,nprof):
                # Sixteen straight folds in each paper tyre. Keep the rounded
                # contact patch for the vulcanised version beneath it.
                turn=[]
                stride=nseg//16
                for k in range(nseg+1):
                    lo=(k//stride)*stride
                    hi=min(lo+stride,nseg)
                    for v in range(nprof):
                        p=V(verts[lo*nprof+v]).lerp(V(verts[hi*nprof+v]),(k-lo)/stride)
                        turn.append(tuple(p))
                centre=14.167+x
                keymesh(ob,'Circumferential return',turn,[(t0+.312,0),(t1-.03,1),(centre-.271,1),(centre+.551,0)])
                cuts=ob.modifiers.new('Rolled scores','EDGE_SPLIT')
                cuts.use_edge_angle=True;cuts.use_edge_sharp=False
                animate(cuts,'split_angle',[(centre-.261,.231),(centre+.334,1.681)])
            polygon_stock(tire,vs,n,len(section))
            def unfurl(ob,flat,layer=-1):
                # The upper gate peels away from the return already below it.
                pleat=[];pleat2=[]
                for xx,yy,zz in flat:
                    level=.0038*(layer+1)+.0015*yy+.0007*abs(xx)+.025*(zz+.361)
                    p=register_leaf(posed,xx,yy)
                    p[2]=max(-.357,p[2]-.0097+.293*level)
                    pleat.append(tuple(p))
                    # Open the transverse pleat between its two corners.
                    # The spine of the triangle is the last line to go flat.
                    v=clamp(1-abs(xx)/1.133)
                    ramp=.032+.149*v
                    # The lower leg slides underneath the wing fence
                    # before the top leaf is allowed to stand upright.
                    if not rear:ramp*=.493+.507*ease(-.478,-.198,xx)
                    pleat2.append((lerp(p[0],xx,.829),lerp(p[1],yy,.797),-.353+level+ramp*(1-clamp(abs(yy)/(.11+w)))))
                for name,pts,vals in [('Pocket',pleat,[(t0-.824,1),(t0-.384,0)]),('Fan',pleat2,[(t0-.824,0),(t0-.384,1),(t0-.012,0)])]:
                    k=keymesh(ob,name,pts,vals)
                    k.relative_key=ob.data.shape_keys.key_blocks[1]
                folded=[]
                for xx,yy,zz in flat:
                    wedge=min(1,max(0,(abs(xx)-.827+.57*yy*a)/.352))
                    folded.append((xx,yy,zz+.021*wedge))
                tuck=keymesh(ob,'Over centre',folded,[(t0-.174,0),(t0-.043,1),(t0+.264,0)])
                tuck.relative_key=ob.data.shape_keys.key_blocks[1]
                show(ob,t0-.825)
            unfurl(tire,unroll(0))
            if a<0:cotton_fuzz(tire,list(range(0,len(vs),len(section))),t0-.018,t1+.024,1976)
            # Foreground ribbon rises out of the stock, pinches against the
            # contact patch and rolls inward to become the concentric bead.
            tname='Net  /   rolling joint'
            for layer in range(2):
                nb=5
                def band(q,layer=layer):
                    out=[]
                    for j in range(49):
                        angle=pi*(2*j/48-1)
                        u=q;d=angle*u
                        rampout=sin(pi*q)
                        for k in range(nb):
                            v=k/(nb-1)
                            radius=.359-.0386*(layer+v)*ease(.285,.792,q)
                            step=.0116*sin(pi*v)*ease(.267,.82,q)
                            r0=.36
                            xx=(r0/u)*sin(d)+(radius-r0)*sin(d) if u>0 else angle*r0
                            zz=(r0/u)*(1-cos(d))+(r0-radius)*cos(d)*u if u>0 else 0
                            accent=.0016*rampout*abs(sin(6*angle))*v
                            yy=w+.009+.004*layer+step*.43+accent
                            yy+=(1-ease(.285,.793,q))*.051*(layer+v)
                            yy+=rampout*(.014-.004*layer)*(.8+.2*cos(angle*2))
                            zz+=.028*rampout*max(0,1-abs(angle))*v
                            out.append((xx,a*yy,zz-h+.02*(1-u)))
                    return out
                projected=[tuple(register_leaf(raw,px,py)) for px,py,_ in band(0)]
                strip=mesh(tname,band(1),faces_grid(49,nb),edge,wheel,False,projected)
                register(strip,[(.05*((i%5)/4-.472) if layer==0 else .47,(-1 if rear else 1)*xx) for i,(xx,yy,zz) in enumerate(band(0))])
                conduct(strip,[(.061*((i%5)/4-.449) if layer==0 else .244,t0+.465+.886*abs(xx)/1.131)
                               for i,(xx,yy,zz) in enumerate(band(0))])
                stock(strip,.0029)
                for j,q in enumerate([0,.23,.51,.76,.961,1.]):
                    cues=roll_timing(j)
                    keymesh(strip,'Curl %02d'%j,band(q),cues)
                if a<0:cotton_fuzz(strip,list(range(0,49*nb,nb)),t0-.018,t1+.024,536)
                station=14.22+x
                keymesh(strip,'Slip inside sidewall',[(px,.806*py,pz) for px,py,pz in band(1)],[(station-.772,0),(station-.294,1)])
                polygon_stock(strip,band(1),48,nb)
                unfurl(strip,band(0),layer)
                show(strip,t0-.825,station-.282)
            # Each end of the bridge is copied directly from its moving edge.
            # The tops of the folds track the sheet on twos, even while the
            # spindle and its rolling edge travel continuously.
            row=16 if rear else 6
            column=13+a*(7 if rear else 6)
            fold_edge=read_edge(paper_stock,[27*(row+k)+column for k in [-1,0,1]])
            roll_edge=read_edge(tire,[(48+3*k)*len(section)+(2 if a>0 else len(section)-3) for k in [-2,-1,0,1,2]])
            spread_indices=([41,34,25,14,3],[55,62,71,82,93])
            fanedge=read_edge(tire,[ii*len(section)+(2 if a>0 else len(section)-3) for side in spread_indices for ii in side])
            location=[c for c in wheel.animation_data.action.layers[0].strips[0].channelbag(wheel.animation_data.action_slot).fcurves if c.data_path=='location']
            if not rear:
                # The surplus rectangle between the two wheel leaves is
                # taken up in a reverse fold. Its end shares the seven
                # samples across the unrolling tyre, its root the five
                # stations of the long hinge in the original sheet.
                ids=[2,6,12,16,20,26,30]
                if a<0:ids=ids[::-1]
                tyre_end=read_edge(tire,[96*len(section)+i for i in ids])
                hinge=read_edge(paper_stock,[27*i+13+a*11 for i in range(8,13)])
                hem=read_edge(paper_stock,[27*12+13+a*j for j in (11,12,13)])
                # The corner roll starts on the full width of the title
                # strip. The contact line walks round the inside bead, and
                # the diagonal closes into the root of the wishbone.
                seat_rail=read_edge(paper_stock,[27*i+13+a*11 for i in range(6,13)])
                arc=read_edge(tire,[i*len(section)+j for i in range(54,97) for j in ids])
                def valley(f):
                    t=(f-1)/fps
                    offset=np.array([c.evaluate(f) for c in location])
                    belt=arc(f).reshape(43,7,3)+offset
                    edge=seat_rail(f);back=hem(f)
                    def mark(grid,d):
                        b=min(len(grid)-2,max(0,int(d)))
                        return lerp(grid[b],grid[b+1],d-b)
                    engage=ease(t0-.375,t0+.147,t)
                    wind=ease(t0+.126,t0+.727,t)
                    shut=ease(t0+.417,t0+.974,t)
                    toe=mark(belt,42*(1-wind))
                    bottom=mark(edge,6-3.676*engage-2.324*wind)
                    ylip=back[-1]-back[0]
                    out=[]
                    for j in range(5):
                        u=j/4
                        root=mark(edge,2.+4*u)
                        for k in range(7):
                            v=k/6
                            # As a contact patch rolls over, its upstream
                            # face turns normal to the rotating sidewall.
                            tip=mark(toe,(1-.984*wind)*k)
                            heel=bottom+(1-engage)*v*ylip
                            heel+=np.array([-.097*v,.072*a*v,-.051*v])*engage
                            p=lerp(tip,heel,u)
                            if j>0:
                                p+=(1-v)*(1-engage)*(root-lerp(toe[0],back[0],u))
                                p[2]=max(.006,p[2]-.009*u*v)
                            # An accordion pleat shrinks onto the axle as
                            # the inboard edge of the wheel returns.
                            knee=max(0,1-abs(u-v)*1.998)
                            rise=sin(pi*ease(t0-.231,t0+.493,t))
                            p[0]+=(-.047*knee+.009*(j%2))*rise*sin(pi*u)
                            p[1]-=a*(.061*knee+.014*(1-j%2))*rise*sin(pi*u)
                            p[2]+=rise*sin(pi*u)*(.135*knee+.015*(j%2))
                            p[2]+=.208*v*u*math.exp(-((t-t0+.012)/.127)**2)
                            p[0]+=.072*v*u*math.exp(-((t-t0+.041)/.152)**2)
                            p[2]+=sin(pi*u)*.012*(1-k%2)*engage*(1-shut)
                            p[0]-=v*.058*(1-abs(2*u-1))*wind
                            # A full-width triangular reverse. The first edge runs
                            # along the crease on the sill. Fold the other corner
                            # up into a rigid, diagonal tent before drawing it in.
                            dart=ease(t0+.114,t0+.253,t)*(1-ease(t0+.357,t0+.632,t))
                            if dart and j>0:
                                rail=6-3.676*engage-2.324*wind
                                foot=mark(edge,max(0.,rail-.974*v))
                                delta=min(2*u,2*(1-u))
                                ridgeline=min(u*2,v*1.5,2*(1-u))
                                corner=lerp(tip,foot,u)
                                corner[2]+=.056*delta+.239*ridgeline
                                corner[0]-=.053*ridgeline
                                corner[1]+=a*.084*ridgeline
                                p=lerp(p,corner,dart)
                            # Let the last strip curl under the carrier.
                            lift=ease(t0+.584,t0+.939,t)
                            ledge=lerp(tip,bottom,u)
                            ledge[0]-=.013*v*sin(pi*u)
                            ledge[1]+=a*.011*v*min(1,u*2)
                            ledge[2]+=.036*sin(pi*u)
                            p=lerp(p,ledge,lift)
                            if j==0:p=tip
                            if j==4 and k==0:p=bottom
                            out.append(tuple(p))
                    return out
                cuts=list(range(F(t0-.826),F(t0+.993)+1))
                blank_end=unroll(0)
                # Put the printed marginal rule back in register. The
                # closing corner uses the same developed coordinates as
                # the tread at one end, and the sheet at the other.
                sheetplot=[];lines=[];copper=[]
                for j in range(5):
                    u=j/4
                    station=np.array([paper_stock.data.vertices[27*(8+j)+13+a*col].co[:] for col in (11,12,13)])
                    for k,key in enumerate(ids):
                        xx,yy,_=blank_end[96*len(section)+key]
                        v=k/6
                        developed=register_leaf(raw,xx,yy)
                        b=2*clamp(.5+.5*a*yy/(w+.117))
                        sample=lerp(b,k/3,u)
                        m=min(1,int(sample))
                        q=lerp(station[m],station[m+1],sample-m)
                        if j==0:q=developed
                        if k==0 and j>0:q=station[0]
                        sheetplot.append(tuple(q))
                        narrow=lerp(w*.686-a*yy,-.512*v,u)
                        lines.append((narrow,lerp(xx,.279,u)))
                        copper.append((narrow,t0+.362-.264*u))
                palm=mesh('Sheet / corner reverse',valley(cuts[-1]),faces_grid(5,7),'folio',car,False,sheetplot)
                stock(palm,.0041)
                register(palm,lines)
                conduct(palm,copper)
                for j,f in enumerate(cuts[:-1]):
                    cue=([((f-2)/fps,0)] if j else [])+[((f-1)/fps,1),(f/fps,0)]
                    keymesh(palm,'Gusset %03d'%j,valley(f),cue)
                show(palm,t0-.823,t0+.989)
            lip=read_edge(paper_stock,[27*i+13+a*13 for i in range(9)]) if not rear else None
            def joint(f):
                t=(f-1)/fps
                openup=ease(t0-.832,t0-.041,t)
                pleat=ease(t0-.246,t0+.347,t)
                raiseup=ease(t0+.311,t1-.038,t)
                pinch=ease(t0+.759,t1+.248,t)
                shoulder=fold_edge(f)
                rim=roll_edge(f)+np.array([c.evaluate(f) for c in location])
                hub=np.array([x,y-a*(w-.009),.317])
                out=[]
                for col in range(7):
                    h=col/6
                    for k in range(5):
                        root=shoulder[1]+(shoulder[0 if k<2 else 2]-shoulder[1])*(abs(k-2)*(.402-.202*pinch))
                        if not rear:
                            root=lerp(shoulder[1],root,.032+.968*ease(t0-.541,t0+.264,t))
                        reach=rim[k].copy()
                        reach=lerp(reach,hub+np.array([.023*(k-2),.0,.019*(1-k%2)]),raiseup)
                        edge=lerp(root,reach,h)
                        ridge=[0,-.069,-.047,.086,.01,.017,0][col]*pleat*(1-pinch)
                        drop=[0,.13,.18,.138,.099,.045,0][col]*openup*(1-raiseup)
                        crease=[0,.022,.01,.034,.001][k]*(1-abs(2*h-1))
                        edge[2]=max(.011,edge[2]+ridge-drop+crease)
                        if 0<col<6:
                            clear=ease(t0-.391,t0+.217,t)
                            edge[2]=lerp(.0062+.001*k,edge[2],clear)
                        edge[0]+=(k%2)*.031*openup*(1-pinch)*sin(pi*h)
                        out.append(tuple(edge))
                # A narrow reverse turn climbs from six o'clock. The contact
                # edge stays sewn into the roll while the top of the gusset
                # follows the rising axle and folds behind the inner face.
                top=np.array(out[-5:])
                for j in [1,2]:
                    for k in range(5):
                        p=lerp(top[k],rim[k],j/2)
                        p[1]-=a*.028*raiseup*(2-j)
                        out.append(tuple(p))
                # Corner triangle, two mountain creases, one reverse fold.
                # Each side of the axle shares its edge with this fan. As the
                # bead coils, these triangles concertina behind the upright.
                edgepts=fanedge(f)+np.array([c.evaluate(f) for c in location])
                for d in [-1,1]:
                    edge_index=0 if d==-1 else 4
                    for j in range(5):
                        v=(j+1)/5
                        rest=edgepts[j+(5 if d==1 else 0)]
                        take=ease(t0+.062,t0+.615,t+.117*v)
                        peak=sin(pi*take)
                        length=1-.996*take
                        foot=np.array(out[40+edge_index])
                        for k in range(9):
                            u=min(1,k/6)
                            root=np.array(out[k*5+edge_index])
                            p=root.copy()
                            r1=shoulder[0 if d==-1 else 2]
                            reach=rest-foot
                            vv=lerp(.966+.034*u,1,ease(.25,.95,u))
                            p+=length*vv*reach
                            p[1]+=a*(v*.077*(1-u)*length+.047*peak*(1 if j%2 else -1))
                            p[2]=max(.009,root[2]+min(.27,reach[2])*length*u+.07*peak*(1 if j%2 else -.56))
                            p[2]+=(.049+.023*(k%2))*(1-u)*length*openup*(1 if j%2 else .031)
                            p[0]+=d*.067*v*(1-u)*length
                            p[0]+=d*.009*v*take
                            p[2]-=.004*v*take
                            if k<8:
                                p[2]=lerp(.0063+.0007*(j%2),p[2],ease(t0-.218,t0+.236,t))
                            if k==8:p=lerp(foot+np.array([.003*d*v,0,-.003*v]),rest,length)
                            if not rear and d<0:
                                # Clear the leading cascade: turn the free
                                # corner beneath it, then release it on the
                                # far side of the end fence.
                                keep=(1-ease(-1.963,-1.788,p[0]))*(1-ease(1.073,1.135,abs(p[1])))
                                p[2]=lerp(p[2],.0068+.013*openup+.004*(j%2)*openup,keep)
                            out.append(tuple(p))
                if not rear:
                    # The inside corners are folded down against the page,
                    # never torn away. Sew the second station of the return
                    # to the actual title edge. Alternate peaks force a fan
                    # that narrows while the outer wrap turns about the axle.
                    release=ease(t0-.767,t0-.342,t)
                    slip=ease(t0+.167,t0+.743,t)
                    weight=release*(1-slip)
                    if weight:
                        source=lip(f)
                        pins=[6+.419*(i-2) for i in range(5)]
                        def draw(i):
                            j=min(7,int(i))
                            return lerp(source[j],source[j+1],i-j)
                        def bellows(indices,rail,v):
                            start=draw(rail)
                            end=np.array(out[indices[8]])
                            ripple=ease(t0-.56,t0+.12,t)*(1-ease(t0+.156,t0+.758,t))
                            for col in range(1,8):
                                i=indices[col]
                                u=(col-1)/7
                                point=lerp(start,end,u)
                                r=(.138+.077*ripple)*(1-.818*v)*(1-.524*abs(2*u-1))
                                point[2]+=r*[0,0,1,.041,.889,0,.797,.018][col]
                                point[0]+=(v-.541)*.071*sin(pi*u)
                                front=(1-ease(-2.05,-1.904,point[0]))*(1-ease(1.054,1.126,abs(point[1])))
                                if col>1:
                                    point[2]=lerp(point[2],.007+.009*(col%2),front)
                                out[i]=tuple(lerp(np.array(out[i]),point,weight))
                        for k in range(5):
                            bellows([i*5+k for i in range(9)],pins[k],abs(k-2)*.076)
                        for m in range(2):
                            for j in range(5):
                                base=45+(5*m+j)*9
                                rail=lerp(pins[4*m],[1,8][m],(j+1)/5)
                                bellows([base+i for i in range(9)],rail,(j+1)/5)
                    # Complete the corner of the inboard fan. Its long edge
                    # follows the title return while the end of the tyre is
                    # still unrolling. At the curl, both ridges collapse
                    # together, exposing the oak between the wishbones.
                    hinge_tip=hinge(f)[1]
                    spare=tyre_end(f)[0]+np.array([c.evaluate(f) for c in location])
                    vanish=ease(t0-.292,t0+.377,t)
                    catch=ease(t0-.816,t0-.49,t)*(1-vanish)
                    for j in range(1,5):
                        u=j/4
                        for k in range(1,9):
                            h=(k-1)/7
                            skin=np.array(out[126+k])
                            sidefold=lerp(hinge_tip,spare,h)
                            crease=.117*(1-abs(2*h-1)) if j==2 else .0036
                            sidefold[2]=max(.008,sidefold[2])
                            p=lerp(skin,sidefold,u*catch)
                            p[2]+=catch*crease
                            p[1]+=a*.013*(1-u)*catch
                            p[0]+=.002*j*(1-catch)
                            p[2]-=.0018*(1-catch)*u
                            out.append(tuple(p))
                return out
            ff=list(range(F(t0-.827),F(t1+.31)))
            blank=joint(ff[0]);unfolded={ff[0]:np.asarray(blank)}
            plan=[];flat_rim=unroll(0)
            for j in range(9):
                for k in range(5):
                    oldx,oldy,_=paper_stock.data.vertices[27*row+column].co
                    end=flat_rim[(48+3*(k-2))*len(section)+(2 if a>0 else len(section)-3)]
                    # Develop all eight panels in the drawing plane and
                    # take the far edge directly from the rolled leaf.
                    # This keeps the dimension ticks sharp inside the fan.
                    tx,ty,_=register_leaf(raw,end[0],end[1])
                    u=j/8
                    plan.append((lerp(oldx+.126*(k-2),tx,u),lerp(oldy,ty,u),0))
            faces=faces_grid(9,5)
            for d in [-1,1]:
                side_col=0 if d==-1 else 4
                previous=[k*5+side_col for k in range(9)]
                for j in range(5):
                    nxt=[]
                    for k in range(9):
                        i=len(plan)
                        nxt.append(i)
                        end=flat_rim[spread_indices[0 if d==-1 else 1][j]*len(section)+(2 if a>0 else len(section)-3)]
                        tx,ty,_=register_leaf(raw,end[0],end[1])
                        u=k/8
                        plan.append((lerp(oldx+d*(.312+.086*j),tx,u),lerp(oldy,ty,u),0))
                        if k:
                            p0,p1,p2,p3=previous[k-1],previous[k],i,i-1
                            f=[(p0,p1,p2),(p0,p2,p3)] if k%2==j%2 else [(p0,p1,p3),(p3,p1,p2)]
                            faces.extend(f if d==1 else [tuple(reversed(tri)) for tri in f])
                    previous=nxt
            if not rear:
                last=list(range(127,135))
                for j in range(1,5):
                    nxt=[]
                    for k in range(1,9):
                        u=j/4;v=(k-1)/7
                        nxt.append(len(plan))
                        plan.append((-.863+.357*u,a*(.918+.32*v),0))
                        if k>1:faces.append((last[k-2],nxt[k-2],nxt[k-1],last[k-1]))
                    last=nxt
            bridge=mesh('Sheet / axle and bead',blank,faces,'folio',car,False,plan)
            register(bridge,[(.47,(-1 if rear else 1)*(xx-x)) for xx,yy,zz in plan])
            conduct(bridge,[(xx-x,t0-.534+.703*min(1,(i//5)/7)) for i,(xx,yy,zz) in enumerate(plan)])
            stock(bridge,.0047)
            def trace(pts):
                return [(x,y,z+.0043) for x,y,z in pts[3:35:5]]
            seam=pipe('Foil / folded joint',trace(blank),.0023,glow,car,6)
            for i,f in enumerate(ff[1:],1):
                curve=[((ff[i-1]-1)/fps,0),((f-1)/fps,1)]+([((ff[i+1]-1)/fps,0)] if i<len(ff)-1 else [])
                pts=joint(f);unfolded[f]=np.asarray(pts)
                keymesh(bridge,'Ridge %d'%i,pts,curve)
                keymesh(seam,'Ridge %d'%i,tubepts(trace(pts),.0023,6),curve)
            show(bridge,t0-.824,14.786+x)
            show(seam,t0-.237,t1+.149)

            # An engraved rim is carried with the stock, without a floating
            # proxy curve between the edge and the rolling contact point.
            band_indices=list(range(3,(n+1)*len(section),len(section)))
            def heatscore(source):
                return tubepts([(source[i][0],source[i][1]-.0026,source[i][2]+.001) for i in band_indices],.00166,5)
            if a<0:
                hotstrip=mesh('Rim / running crease',heatscore(vs),faces_grid(n+1,5,True),glow,wheel,True)
                for j,q in enumerate([0,.23,.51,.76,.961,1.]):
                    cues=roll_timing(j)
                    keymesh(hotstrip,'Tuck %02d'%j,heatscore(unroll(q)),cues)
                show(hotstrip,t0+.271,t1-.195)
            # Gold traces follow the cross-section as the bead closes.
            for k in [-1,1]:
                pts=[((h-.007)*sin(theta),w*.942*k,-(h-.007)*cos(theta)) for theta in np.linspace(-pi,pi,25)]
                lineglow('Rim / foil seam',pts,t1-.11,t1+.76,.0062,wheel)
            centre=link('Hub  /  radial lock',None,wheel)
            appear(centre,t0+.573,t1+.04,(1,1,1),.07)
            animate(centre,'location',[(t0+.501,(0,0,-.298)),(t0+.842,(0,0,-.201)),(t1-.108,(0,0,0))])
            def disc(n,b,c,r,m,step=56):
                return rod(n,(0,b*a,0),(0,c*a,0),r,m,centre,step)
            # The two selvages of the tyre are the stock for the hub.
            # The radial leaves share their outside boundary with the
            # travelling bead. As the strip bends the
            # inboard folds shorten, drawing the inner hem to the axle.
            # The seam at twelve o'clock closes last. No scale animation
            # is used on either of these paper surfaces.
            for outer in [True,False]:
                sidewall=a if outer else -a
                count=40 if outer else 32
                flank=len(section)-1 if sidewall>0 else 0
                rail=read_edge(tire,[j*len(section)+flank for j in range(97)])
                parameters=np.linspace(0,96,count+1)
                take=np.minimum(parameters.astype(int),95)
                portion=(parameters-take)[:,None]
                def read_rim(f):
                    v=rail(f)
                    return lerp(v[take],v[take+1],portion)
                profile=[(.003,.06,.003),(.043,.06,.019),(.054,.019,.024),(.079,.017,.033),
                         (.118,.017,.051),(.181,.017,.065),(.197,.023,.074),(.222,.024,.079),(.233,-.105*w,.084)]
                if not outer:
                    profile=[(.006,.002,.004),(.071,-.009,.033),(.136,-.021,.059),(.192,.006,.064),(.233,-.105*w,.084)]
                nr=len(profile)
                plot=[];faces=[]
                for j in range(count+1):
                    theta=tau*j/count-1.5*pi
                    for k,(_,_,pr) in enumerate(profile):
                        if outer:
                            # Transfer the ten-rib plan view on this very
                            # axle to the turn of the rim. The ink land
                            # and each ridge share the same radial datum.
                            rr=profile[k][0]
                            r=.674*rr
                            phi=theta-.142+.221*ease(.079,.174,rr)
                            plot.append(((-1.64 if not rear else 1.866)+r*cos(phi),1.339*a+r*sin(phi),0))
                        else:plot.append((x+pr*3*cos(theta),y+pr*3*sin(theta),0))
                    if j==count:break
                    for k in range(nr-1):
                        l=j*nr+k;m=l+nr
                        if j%4 in [0,3]:faces.extend([(l,m,l+1),(l+1,m,m+1)])
                        else:faces.extend([(l,m,m+1),(l,m+1,l+1)])
                def pleats(f):
                    bead=read_rim(f)
                    dt=(f-1)/fps-t0
                    q=float(np.interp(dt,[0,.276,.552,.828,1.104,1.247,1.38],[0,.23,.51,.76,.961,1,1]))
                    pts=[]
                    for j in range(count+1):
                        sector=tau*j/count-pi
                        b=j%4
                        theta=sector*q
                        px,py,pz=bead[j]
                        length=math.hypot(px,pz)
                        # As the tyre closes, line up each inward fold
                        # with its own radial line from bead to spindle.
                        index=ease(.778,1.027,dt)
                        ct=lerp(cos(theta),-pz/length,index)
                        st=lerp(sin(theta),px/length,index)
                        mag=math.hypot(ct,st)
                        ct/=mag;st/=mag
                        # Hinge the actual lengths of the eight spoke
                        # segments, including their relief, first into a
                        # zigzag and then into the shaped brake duct.
                        # Reverse the sequence in the lower return.
                        if outer:
                            peak=(1.,-.16,-.344,-.16)[b]
                            facet=(1,0,-.38,0)[b]
                            bend=[0.,0.,0.,.021,.025,.032,.002,0.,0.]
                            direction=(-1,1,-1,1,-1,1,1,1)
                        else:
                            peak=.027 if j%2 else -.005
                            facet=0
                            bend=[0.,.7071,1.,.7071,0.]
                            direction=(-1,1,1,1) if rear else (-1,1,-1,1)
                        parts=[(r,y+peak*h) for (r,y,_),h in zip(profile,bend)]
                        leaves=[]
                        for k in reversed(range(nr-1)):
                            dr=parts[k+1][0]-parts[k][0]
                            dy=parts[k][1]-parts[k+1][1]
                            run=math.hypot(dr,dy)
                            high=direction[k]*(1.438-.069*(k==nr-2))
                            low=atan2(dy,dr)
                            lag=.121*abs(sector/pi)+.076*(nr-2-k)/(nr-2)
                            lag+=.042*facet*(1-abs(sector/pi))
                            opened=ease(.341,1.059,dt-lag)
                            angle=lerp(high,low,opened)
                            leaves.append((run,angle))
                        # The small difference between a circular hub and
                        # a sixteen-sided rim is folded into the valleys.
                        # Preserve all segment lengths while holding the
                        # centre of the print just off the spindle axis.
                        limit=length-profile[0][0]
                        def sweep(t):
                            return sum(run*cos(lerp(abs(ang),pi*.5,t)) for run,ang in leaves)
                        adjust=0.
                        if dt>.704 and sweep(0.)>limit:
                            lo=0.;hi=1.
                            for _ in range(16):
                                mid=(lo+hi)*.5
                                if sweep(mid)<limit:hi=mid
                                else:lo=mid
                            adjust=hi
                        radius=throw=0.
                        path=[(px,py,pz)]
                        for run,ang in leaves:
                            ang=lerp(ang,math.copysign(pi*.5,ang),adjust)
                            radius+=run*cos(ang)
                            throw+=run*sin(ang)
                            # Fold flush to the slanting plane of the rear
                            # pocket. Tip upright as its two leaves part.
                            if not rear and not outer and a<0 and dt<-.646:
                                angle=-.119*(1-clamp((dt+.752)/.106))
                                dy=throw*cos(angle)-radius*sin(angle)
                                dz=throw*sin(angle)+radius*cos(angle)
                                path.append((px,py+sidewall*dy,pz+dz))
                            elif rear and sidewall<0 and dt<-.53:
                                if outer:
                                    angle=-.363*(1-clamp((dt+.723)/.065))
                                    dy=throw*cos(angle)-radius*sin(angle)
                                    dz=throw*sin(angle)+radius*cos(angle)
                                    path.append((px,py+sidewall*dy,pz+dz))
                                else:
                                    angle=-.398*(1-clamp((dt+.716)/.184))
                                    path.append((px+throw*sin(angle),py+sidewall*throw*cos(angle),pz+radius))
                            else:
                                path.append((px-st*radius,py+sidewall*throw,pz+ct*radius))
                        pts.extend(reversed(path))
                    return pts
                seq=list(range(F(t0-.812),F(t1+.228)+1))
                crown=mesh('Hub / returning spokes' if outer else 'Hub / inner folds',pleats(seq[-1]),faces,'folio',wheel,False,plot)
                # The same rule that circles the bead runs to the centre
                # dart on every fourth rib. Illuminate the ten ribs in
                # order from the contact patch up to the twelve o'clock lock.
                if outer:
                    signed=[(j/count,.233-rr,wave_bead(j/count,t0)) for j in range(count+1) for rr,_,_ in profile]
                    signoff(crown,signed)
                    stamps=[];wires=[]
                    for j in range(count+1):
                        lag=abs(j-count*.5)/(count*.5)
                        for k in range(nr):
                            spoke=[.001,.091,.146,.102][j%4]
                            stamps.append((max(.027*(3-k),spoke*1.617),.218))
                            wires.append((spoke,t0+.472+.637*lag+.196*(1-k/(nr-1))))
                    register(crown,stamps);conduct(crown,wires)
                stock(crown,.0023)
                if outer:bevel(crown,.00052,2,False)
                for j,f in enumerate(seq[:-1]):
                    cues=[((f-1)/fps,1),(f/fps,0)]
                    if j:cues.insert(0,((f-2)/fps,0))
                    keymesh(crown,'Return %03d'%j,pleats(f),cues)
                show(crown,t0-.81,14.91+x)

            # A faint layer of picked-up rubber accumulates against each
            # shoulder. All flakes share one mesh, parented to the wheel.
            bits=random.Random(1192+int(rear)*81+a)
            flecks=[];patches=[]
            for k in range(487):
                theta=bits.uniform(0,tau)
                shoulder_side=bits.choice([-1,1]);u=bits.triangular(.08,.947,.824)
                radius=float(np.interp(u,[b for b,r in half],[r for b,r in half]))
                radial=V((sin(theta),0,-cos(theta)))
                tdir=V((cos(theta),0,sin(theta)))
                cross=V((0,1,0))
                p=radius*radial+cross*(shoulder_side*u*w)
                size=bits.uniform(.0016,.0067)
                path=bits.uniform(1.116,3.645)
                apex=len(flecks);flecks.append(tuple(p+radial*size*bits.uniform(.19,.814)))
                for j in range(6):
                    angle=tau*j/6
                    flecks.append(tuple(p+tdir*size*path*cos(angle)+cross*(size*sin(angle)+.311*size*cos(angle))-radial*.00056))
                    patches.append((apex,apex+1+j,apex+1+(j+1)%6))
            treadbits=mesh('Pickup / rubber grain',flecks,patches,'rubber',wheel,True)
            pickup=treadbits.modifiers.new('Rubber pickup / loaded patch','LATTICE');pickup.object=cage
            show(treadbits,14.74+x)
            # Tiny flash at the two mould parting lines. Leave broken
            # sprues on the shoulders, clear of the loaded contact face.
            stems=[];skin=[]
            for flank in [-1,1]:
                for i in range(92):
                    angle=(i+start)*tau/92
                    row=i%3==1
                    r,u=(.314,1.003) if row else (.338,.969)
                    radial=V((cos(angle),0,sin(angle)))
                    tang=V((-sin(angle),0,cos(angle)))
                    axial=V((0,flank,0))
                    normal=(radial*(.23 if row else .476)+axial).normalized()
                    basepoint=radial*r+axial*(w*u)-normal*.0012
                    axis=normal.cross(tang)
                    height=bits.triangular(.0028,.0087,.0039)
                    radius=bits.uniform(.00072,.00121)
                    lean=bits.uniform(-.0021,.0032)
                    start_idx=len(stems)
                    for t,scale in ((0,1.426),(.321,.921),(1,.551)):
                        root=basepoint+normal*height*t+tang*lean*t*t
                        for j in range(5):
                            pt=root+(tang*cos(tau*j/5)+axis*sin(tau*j/5))*radius*scale
                            stems.append(tuple(pt))
                    for k in range(2):
                        for j in range(5):
                            p=start_idx+5*k+j;b=start_idx+5*k+(j+1)%5
                            skin.append((p,b,b+5,p+5))
                    skin.append(tuple(range(start_idx+10,start_idx+15)))
            vents=mesh('Rubber / shoulder vents',stems,skin,'rubber',wheel,True)
            mod=vents.modifiers.new('Parting line / load','LATTICE');mod.object=cage
            show(vents,13.451+x)
            disc('Barrel',-w*.98,w*.85,.23,'rim',72)
            disc('Brake rotor',w*.85,w*.881,.189,'alloy')
            disc('Rotor core',w*.881,w*.884,.123,'titanium')
            disc('Hub flange',w*.878,w*.944,.072,'carbon')
            # The caliper is fastened to the upright, never to the spinning rotor.
            clampbody=link('Stationary caliper',None,ride,(x,y,z))
            appear(clampbody,t1-.222,t1+.094)
            cube('Caliper',(.146,a*w*.916,.031),(.063,.023,.142),'vermilion',.011,clampbody,(0,.227,0))
            for j in [-1,1]:
                rod('Caliper bolt',(.146+.013*j,a*w*.935,.031-.046*j),(.146+.013*j,a*w*.951,.031-.046*j),.008,'alloy',clampbody,8)
            # Piston bosses, retaining wire and opposing thermal slots remain
            # stationary behind the moving faces of the forged spokes.
            for j in [-1,1]:
                centre_y=a*(w*.928+.007)
                cyl=.142+.008*j
                rod('Caliper / piston',(cyl,centre_y-a*.012,.032+.028*j),(cyl,centre_y,.032+.028*j),.022,'wine',clampbody,20)
                rod('Caliper / screw',(cyl,centre_y,.032+.028*j),(cyl,centre_y+a*.0016,.032+.028*j),.009,'titanium',clampbody,10)
            pipe('Pad spring',[(.127,a*(w*.928+.007),-.029),(.116,a*(w*.928+.01),.016),(.122,a*(w*.928+.008),.065),(.159,a*(w*.928+.006),.087)],.0023,'alloy',clampbody,7)
            for r in [.132,.141,.154,.176,.184,.187]:
                loop('Turned rotor',(0,a*w*.883,0),r,.0013,'titanium' if r in (.132,.184) else 'rim',centre,n=64,steps=5)
            for i in range(16):
                b=tau*i/16
                # Machined swept blades and cross-drilled discs.
                for j in [0,1]:
                    c=b+j*.125;r=.152+.017*j
                    rod('Rotor drilling',(r*cos(c),a*w*.88,r*sin(c)),(r*cos(c),a*w*.889,r*sin(c)),.0058,'shadow',centre,7)
                blade=[]
                for r,k,da in [(.049,.993,-.03),(.124,.97,.065),(.221,.962,.157)]:
                    blade.append([(r*cos(b+da+e),a*w*k,r*sin(b+da+e)) for e in [0,.131,.177]])
                spoke=partpanel('Forged blade',blade,'rim' if i%2 else 'carbon',centre,True,.018)
                bevel(spoke,.002,2,False)
                if not i%2:
                    # Diamond-cut chamfers break up the graphite spoke faces.
                    line=[(r*cos(b+t),a*(w*f+.0093),r*sin(b+t)) for r,f,t in [(.07,.984,.029),(.131,.973,.103),(.209,.963,.173)]]
                    pipe('Machined leading edge',line,.0024,'alloy',centre,6,3)
            for r,rad,p,m in [(.227,.012,.969,'rim'),(.211,.004,.975,'alloy'),(.235,.004,.995,'stripe'),(.25,.0032,1.014,'rubber'),(.316,.0024,1.007,'rubber'),(.327,.004,.997,'rubber'),(.076,.006,.996,'rim'),(.058,.005,1.016,'alloy')]:
                loop('Bead  /  lathe',(0,a*w*p,0),r,rad,m,centre,n=80)
            for off in [0,pi]:
                loop('Inside / carcass mark',(0,-a*w*1.023,0),.285,.0026,'gold',centre,n=35,start=off-.832,end=off+.832)
                loop('Compound ring',(0,a*w*1.023,0),.287,.0052,'gold',centre,n=32,start=off-.683,end=off+.683)
                loop('Sidewall  /  foil',(0,a*w*1.021,0),.305,.0025,'stripe',centre,n=32,start=off-.64,end=off+.64)
            # Embossed mould codes, alignment arrows and balance weights.
            for pos in [.815,2.314,3.984,5.477]:
                for j in range(8):
                    radius=.255+.002*(j%2)
                    span=.01 if j%3 else .025
                    loop('Mould code',(0,w*a*1.019,0),radius,.0014 if j%2 else .0022,'rim',centre,n=3,steps=4,start=pos+.036*j,end=pos+.036*j+span)
                loop('Retaining clip',(0,w*a*.988,0),.202,.0041,'alloy',centre,n=8,steps=6,start=pos,end=pos+.065)
            for lower in (False,True):
                def label(u,v):
                    t=(1.5 if lower else .5)*pi+(u-.5)*(1 if a==1 else -1)*(1.044 if lower else 1.23)
                    r=.267+.037*v
                    return (cos(t)*r,a*w*1.024,sin(t)*r)
                badge('Sidewall  /  compound','compound' if lower else 'tyre',label,centre,44,4)
                def internal(u,v):
                    t=(1.5 if lower else .5)*pi+(u-.5)*(-1 if a==1 else 1)*.995
                    r=.274+.024*v
                    return (cos(t)*r,-a*w*1.024,sin(t)*r)
                badge('Inside / tyre print','tyre' if lower else 'scrutineer',internal,centre,34,4)
            disc('Central lock',w*.93,w*1.03,.052,'rim',12)
            disc('Outer lockring',w*1.03,w*1.047,.046,'gold',12)
            disc('Hex drive',w*1.047,w*1.062,.037,'titanium',12)
            disc('Recess',w*1.062,w*1.066,.031,'shadow',12)
            disc('Spindle',w*1.066,w*1.069,.021,'rim',12)
            disc('Retention pin',w*1.069,w*1.074,.013,'shadow',12)
            for r,p,m in [(.052,1.03,'alloy'),(.043,1.05,'gold'),(.039,1.051,'rim'),(.028,1.066,'alloy'),(.018,1.07,'titanium')]:
                loop('Tooling cuts',(0,w*a*p,0),r,.0017,m,centre,n=44,steps=5)
            for i in range(6):
                b=tau*i/6
                rod('Lock bolt',(.066*cos(b),a*w,.066*sin(b)),(.066*cos(b),a*(w+.009),.066*sin(b)),.006,'alloy',centre,6)
            for side in [-1,1]:
                for upper in [False,True]:
                    if rear:
                        p=(x+side*.222,a*.077,(.393 if upper else .282)-.036*side)
                    else:
                        p=(x+.123+side*.268,a*.103,(.461 if upper else .391)+.054*side)
                    # A tapered socket ties both inboard pivots into the bulkhead.
                    support=rod('Inboard clevis',V(p)-V((0,a*.086,0)),V(p)+V((0,a*.099,0)),.0167,'carbon',car,12,.0143)
                    fold(support,t0-.136,t0+.989)
                    bush=rod('Inboard bush',V(p)+V((0,a*.073,0)),V(p)+V((0,a*.094,0)),.0181,'alloy',car,16)
                    fold(bush,t0-.094,t0+1.169)
                    q=(x+side*.058,y-a*(w+.024),.46 if upper else .251)
                    # A double reverse fold pulls each wishbone directly off
                    # the continuous wheel gusset. The outer end rises with
                    # the hub while the inner crease peels back to the chassis.
                    # Only after locking do the five paper facets round into
                    # the teardrop aero section used by the moving car.
                    aa=t0+.083*upper+.044*side
                    ends=np.asarray([p,q])
                    station=[0,.177,.435,.721,.913,1]
                    centres=[tuple(lerp(ends[0],ends[1],u)) for u in station]
                    vs=tubepts(centres,[(.0133+.0095*u,.0094-.0003*u) for u in station],10)
                    column_id=2+side*(1 if upper else 2)
                    def track(f,locked=False):
                        t=(f-1)/fps;dt=t-aa
                        g=unfolded[f]
                        out=[]
                        wshift=location[1].evaluate(f)-y
                        for j,u in enumerate(station):
                            if locked:
                                centre=lerp(ends[0],ends[1],u)
                                peel=lock=1;shut=1
                            else:
                                now=dt-.149*u
                                peel=ease(.086,.746,now)
                                lock=ease(.467,1.228,now)
                                shut=ease(.284,.889,now)
                                stem=g[j*5+column_id] if j<3 else g[(j+1)*5+column_id]
                                # The outside of the pleat still rides on the
                                # gusset as the apex of its ridge comes up.
                                landing=lerp(ends[0],ends[1],u)
                                landing[1]+=u*wshift
                                hinge=sin(math.pi*peel)
                                centre=lerp(stem,landing,peel)
                                centre[2]+=hinge*(.017+.092*upper)*sin(pi*u)
                                centre[0]+=side*.048*sin(pi*lock)*sin(pi*u)
                                centre[2]-=.087*u*peel*(1-lock)
                            for n0 in range(10):
                                v=n0 if n0<5 else 9-n0
                                width=(.004+.023*peel-.0134*shut)*(1+.2*u)
                                z1=(.00046+.00139*shut)*(1 if n0<5 else -1)
                                z1+=(1-abs(v-2))*(.001+.0103*shut+.014*sin(pi*shut))
                                out.append((centre[0]+(v-2)*width,centre[1],centre[2]+z1))
                        return out
                    flatpts=track(ff[-1],True)
                    plan_arm=[(x+side*.176+(v-2)*.023,lerp(a*.133,y,u),0)
                              for u in station for v in [0,1,2,3,4,4,3,2,1,0]]
                    bar=mesh('Suspension  /  A-arm',vs,faces_grid(len(station),10,True,True),'carbon',car,True,plan_arm)
                    cues=list(range(F(aa+.054),F(aa+1.43),2))+[F(aa+1.43)]
                    while cues[-1]>ff[-1]:cues.pop()
                    def lip(pts):
                        return tubepts([(px,py,pz+.00181) for px,py,pz in pts[2::10]],.00164,5)
                    scored=upper and (side>0)==rear
                    if scored:
                        tracer=mesh('Wishbone / hinge glint',lip(flatpts),faces_grid(len(station),5,True),glow,car,True)
                        show(tracer,aa+.263,aa+1.731)
                    for j,f in enumerate(cues):
                        at=(f-1)/fps
                        wt=[] if not j else [((cues[j-1]-1)/fps,0)]
                        wt.append((at,1))
                        if j+1<len(cues):wt.append(((cues[j+1]-1)/fps,0))
                        else:wt.extend([(13.442+x,1),(13.97+x,0)])
                        pos=track(f) if j<len(cues)-1 else flatpts
                        keymesh(bar,'Gusset %02d'%j,pos,wt)
                        if scored:keymesh(tracer,'Hinge %02d'%j,lip(pos),wt)
                    # The folded end of each link has its own little dart.
                    # Attach one row to the five corners of the actual moving
                    # section, and the other directly to the inner hub. The
                    # same return becomes the real rod-end under the wave.
                    register(bar,[(.041*(v-2),.372) for u in station for v in [0,1,2,3,4,4,3,2,1,0]])
                    conduct(bar,[(.039*(v-2),aa+.374+.706*u) for u in station for v in [0,1,2,3,4,4,3,2,1,0]])
                    iface=round((atan2(q[0]-x,.361-q[2])/tau+.5)*count)
                    inner=read_edge(crown,[(iface+k)*nr+1 for k in [-1,0,1]])
                    tip=read_edge(bar,[50,51,52,53,54])
                    def dart(f):
                        rim=inner(f)+np.array([e.evaluate(f) for e in location])
                        if rim[0,0]>rim[-1,0]:rim=rim[::-1]
                        start=tip(f)
                        end=np.array([rim[0],.5*(rim[0]+rim[1]),rim[1],.5*(rim[1]+rim[2]),rim[2]])
                        mid=.493*start+.507*end
                        mid[:,2]+=.012*np.array([.1,-.47,1,-.47,.1])
                        bend=ease(aa+.716,aa+1.163,(f-1)/fps)
                        mid[:,0]+=side*(1-bend)*.029
                        return np.vstack([start,mid,end])
                    meet=aa+(1.149 if upper else .737)
                    f0=F(meet);f1=F(t1+.318)
                    fan=mesh('Arm / folded eye',dart(f1),faces_grid(3,5),'folio',car,False,
                             [(x+side*.176+(v-2)*.023,q[1]+a*r*.037,0) for r in range(3) for v in range(5)])
                    register(fan,[(.041*(v-2),.372) for r in range(3) for v in range(5)])
                    stock(fan,.0026)
                    for f in range(f0,f1):
                        c=([((f-2)/fps,0)] if f>f0 else [])+[((f-1)/fps,1),(f/fps,0)]
                        keymesh(fan,'Eye %03d'%f,dart(f),c)
                    show(fan,meet,15.059+x)
                    articulation(bar,station,10)
                    seam=bar.modifiers.new('Thin reversed fold','EDGE_SPLIT')
                    seam.use_edge_angle=True;seam.use_edge_sharp=False
                    animate(seam,'split_angle',[(13.417+x,.154),(14.025+x,1.32)])
                    show(bar,aa+.053)
                    socket=rod('Rod end',V(q)+V((0,-a*.055,0)),V(q)+V((0,a*.052,0)),.017,'alloy',ride,12)
                    fold(socket,aa+.45,aa+1.49)
                    # Collet around the rotating end. A captive pin and
                    # thin conical washers are distinct under raking light.
                    ball=V(q)
                    run=(V(p)-ball).normalized()
                    for lo,hi,w0,w1,m in [
                        (.003,.036,.0247,.0218,'rim'),
                        (.034,.041,.0223,.0228,'alloy'),
                        (.041,.087,.0218,.0162,'carbon')]:
                        rod('Outboard / ferrule',ball+run*lo,ball+run*hi,w0,m,ride,16,w1)
                    pin=ball+V((0,-a*.007,.021))
                    rod('Outboard / bearing',pin-V((0,0,.012)),pin,.0152,'alloy',ride,16)
                    rod('Outboard / lock',pin,pin+V((0,0,.007)),.0097,'rim',ride,6)
            for offset in [0,.107]:
                px=x+(.012 if rear else .159)-.44*offset
                pz=(.397 if rear else .49)-offset*.63
                push=rod('Pushrod',(px,a*.077,pz),(x-.032-offset*.47,y-a*(w-.008),.251+offset),.0098,'titanium' if not offset else 'carbon',car,12)
                fold(push,t0+.49,t1+.32);articulation(push,[0,1],12)
                # A machined turnbuckle, a hex locknut and a witness
                # band flank each pushrod end. The inner pivots move
                # with the sprung tub and the outer ends with the wheel.
                root=V((px,a*.077,pz))
                tip=V((x-.032-offset*.47,y-a*(w-.008),.251+offset))
                for lo,hi,r,rb,m,count in [
                    (.202,.288,.014,.0132,'rim',16),
                    (.287,.361,.0122,.0122,'alloy',14),
                    (.359,.402,.0164,.0164,'titanium' if rear else 'alloy',6),
                    (.401,.438,.0138,.0102,'rim',16),
                    (.424,.437,.0118,.0117,'gold',16),
                    (.817,.892,.0101,.0148,'rim',16),
                    (.891,.926,.0157,.0157,'alloy',6),
                    (.926,.979,.0122,.0122,'rim',16)]:
                    part=rod('Pushrod / adjuster',root.lerp(tip,lo),root.lerp(tip,hi),r,m,car,count,rb)
                    articulation(part,[lo,hi],count)
            for b in [-1,1]:
                y0=y-a*(w+.019)
                linkrod=rod('Upright', (x+b*.047,y0,.222),(x+b*.045,y0,.477),.017,'rim',ride,12)
                fold(linkrod,t0+.234,t1+.051)
                end=rod('Spindle / radial lock',(x,y0,.361),(x,y,.361),.061,'alloy',ride,20)
                fold(end,t0+.369,t1+.127)
            # Rotation is derived from ground travel after the burnout.
            angles=[];clamp_turns=[]
            path=0;last=(x,y)
            for t in times:
                theta=yaw(t);m=move_xyz(t)
                pos=(m[0]+cos(theta)*x-sin(theta)*y,m[1]+sin(theta)*x+cos(theta)*y)
                if t>21.5:path+=math.hypot(pos[0]-last[0],pos[1]-last[1])
                last=pos
                k=max(t-18.21,0)
                slip=(22*k*k if t<21.5 else 22*(21.5-18.21)**2+10.8*(1-exp(-(t-21.5)*12))) if rear else 0
                steer=0 if rear else steering(t,y)
                angles.append((t,(0,-path/.36-slip,steer)))
                clamp_turns.append((t,(0,0,steer)))
            animate(wheel,'rotation_euler',angles,'LINEAR')
            if not rear:animate(clampbody,'rotation_euler',clamp_turns,'LINEAR')


def tools_and_table():
    collection('06   •   Oak  /  studio tools')
    # Long oak staves with individually varied end grain.
    for j in range(-6,7):
        ob=cube('Quarter-sawn oak',(-16+R(-3,3),1.61*j,-.175),(74,1.608,.35),oak,.008)
    def ruler(x,y,a,L=6):
        group=link('Metric rule',None,None,(x,y,.027));group.rotation_euler.z=a
        cube('Tool steel',(0,0,0),(L,.354,.054),steel,.011,group)
        badge('Metric  /  etched graduations',steelRule,lambda u,v:((u-.5)*(L-.015),(v-.5)*.338,.0275),group,1,1)
        loop('Ferrule',(-L/2+.062,.007,.028),.034,.006,chrome,group,'z',32)
        rod('Bore',(-L/2+.062,.007,.027),(-L/2+.062,.007,.029),.032,ebony,group,24)
    ruler(-.657,2.854,.091)
    ruler(-9.74,-1.885,.064)
    ruler(-16.897,2.398,-.235)
    ruler(-26.07,-2.199,.168)
    ruler(-35.784,2.396,-.19)
    ruler(-34.912,-.997,.011)
    def pencil_at(x,y,a,paint,length=2.15):
        par=link('2H  /  drafting pencil',None,None,(x,y,.063272));par.rotation_euler=(0,-.001708,a)
        shaft=rod('Lacquer',(.234,0,0),(length,0,0),.065,paint,par,6)
        bevel(shaft,.00133,3)
        # Stamp into the face of the hexagon nearest the key light.
        a0=V((0,-.39,.921))
        sides=[v.co.copy() for v in shaft.data.vertices[:6]]
        k=max(range(6),key=lambda i:(sides[i]+sides[(i+1)%6]).dot(a0))
        p1,p2=(sides[j%6] for j in (k,k+1))
        if p2.y<p1.y:p1,p2=p2,p1
        def graphite(u,v):
            co=p1.lerp(p2,.095+.81*v);co.x=.641+u*.983
            return tuple(co+.00072*a0)
        badge('Lead / grade','leadInk' if paint==pencil else 'leadFoil',graphite,par,1,1)
        rod('Sharpened wood',(.05,0,0),(.242,0,0),.014,wood,par,12,.065)
        rod('Point',(0,0,0),(.058,0,0),.0017,lead,par,12,.016)
        rod('Ferrule',(length,0,0),(length+.147,0,0),.064,chrome,par,28)
        for i in range(4):loop('Knurl',(length+.014+i*.037,0,0),.064,.003,brass,par,'x',20,5)
        rod('Eraser',(length+.144,0,0),(length+.245,0,0),.061,warm,par,20)
        for off in [.28,.295,length-.11,length-.08]:
            rod('Gilt band',(off,0,0),(off+.009,0,0),.066,brass,par,6)
    for params in [(-2.72,-2.15,-.29,pencil),(-2.09,-2.055,-.238,dark),(2.659,2.413,.397,pencil),(-4.13,1.859,1.96,pencil),(-5.19,-1.813,-1.928,ebony),(-9,1.87,2.94,dark),(-11.63,1.98,2.99,pencil),(-14.17,-3.794,-1.03,pencil),(-18.61,-3.148,2.56,ebony),(-23.64,2.132,1.82,pencil),(-28.89,2.081,2.35,dark),(-34.166,-2.756,-.57,pencil),(-37.43,2.064,2.75,pencil),(-19.918,2.682,2.141,pencil)]:
        pencil_at(*params)
    def dividers(x,y,a):
        g=link('Dividers  /  brass',None,None,(x,y,.091874));g.rotation_euler.z=a
        rod('Hinge',(0,0,-.091874),(0,0,.09),.176,brass,g,56)
        for r,h,m in [(.141,.09,chrome),(.104,.101,brass),(.057,.117,steel)]:
            rod('Pivot',(0,0,h-.004),(0,0,h+.014),r,m,g,40)
        cube('Screw slot',(0,0,.133),(.085,.014,.003),lead,.001,g,(0,0,.641))
        rod('Handle',(.133,0,0),(.512,0,0),.056,brass,g,16)
        for i in range(14):
            loop('Knurl',(.263+i*.017,0,0),.057,.0055,brass,g,'x',18,6)
        for side in [-1,1]:
            p=link('Leg',None,g);p.rotation_euler.z=.246*side
            rod('Divider leg',(-.057,0,0),(-1.86,0,0),.082,brass,p,8,.043)
            cube('Polished facet',(-.92,0,.058),(1.427,.05,.015),brass,.005,p,(0,-.028,0))
            rod('Steel point',(-1.83,0,0),(-2.526,0,-.067),.054,chrome,p,16,.002)
            rod('Collet',(-1.72,0,0),(-1.958,0,0),.065,brass,p,16)
            rod('Thumb screw',(-1.822,0,.031),(-1.822,0,.116),.031,chrome,p,16)
            rod('Adjustment',(-.876,.03*side,0),(-.876,.358*side,0),.019,chrome,p,14)
        rod('Shaft',(-.864,-.523,0),(-.864,.523,0),.022,chrome,g,16)
        for j in range(16):
            loop('Pitch',(-.864,-.21+j*.027,0),.023,.004,steel,g,'y',12,5)
        for a in [-.141,.141]:
            rod('Knurled wheel',(-.864,a-.038,0),(-.864,a+.038,0),.092,brass,g,30)
    dividers(3.223,-2.24,.33)
    dividers(4.55,1.34,-.78)
    dividers(-5.16,2.43,-.126)
    dividers(-11.733,4.063,.54)
    dividers(-39.539,-2.032,pi-.16)
    # The camera skims a brass technical pen and the graduated edge of
    # a triangular rule. Both remain clear of the swept wheel envelope.
    pen=link('Lead holder / barrel',None,None,(-3.967,-1.373,.0891))
    pen.rotation_euler.z=-1.914
    for ident,left,right,r0,r1,metal in [
        ('Lead',-.044,.071,.007,.007,lead),('Clutch',.053,.181,.018,.039,chrome),
        ('Chuck',.168,.503,.039,.087,brass),('Grip',.49,1.059,.086,.086,brass),
        ('Barrel',1.058,2.611,.081,.081,ebony),('Button',2.598,2.786,.083,.072,brass)]:
        rod(ident,(left,0,0),(right,0,0),r0,metal,pen,32,r1)
    for ii in range(34):
        loop('Grip / score',(.499+.0164*ii,0,0),.086,.003,brass,pen,'x',32,6)
    for x in (.484,1.058,1.107,2.594):
        loop('Lead holder / ring',(x,0,0),.083,.0053,chrome,pen,'x',32,6)
    # Three ruled bevels and a brushed lip, seen almost edge-on.
    prism=link('Triangular scale',None,None,(-17.213,-1.672,.0))
    prism.rotation_euler.z=-.102
    prism.scale=(1.,.486,.327)
    # The extrusion has a closed triangular section with a flat base.
    extent=.15588457
    profile=[(-extent,.0001),(extent,.0001),(0,.2701)]
    tri=mesh('Scale / aluminium',[(a,y,z) for a in (-2.941,2.941) for y,z in profile],
             faces_grid(2,3,True,True),steel,prism)
    bevel(tri,.006,3)
    for a in (-1,1):
        rib=link('Scale / profile',None,prism,(0,0,.0901))
        rib.rotation_euler.x=a*pi/3
        cube('Enamel',(.0,0,.0908),(5.876,.049,.0019),ebony,.0009,rib)
        cube('Bright edge',(.0,-.0265,.091),(5.874,.006,.0022),brass,.0009,rib)
        for sign in [-1,1]:
            badge('Scale / etched marks',steelRule,
                lambda u,v:((u-.5)*5.852*sign,sign*(.033+v*.116),.09036),rib,1,1)
    # Off-axis dressing remains defocused in the macro shots.
    for x,y in [(-6.717,4.6),(9.534,2.531),(-42.03,5.147)]:
        rod('Pencil pot',(x,y,0),(x,y,1.32),.443,dark,None,48)
        for h in [.055,1.24,1.31]:loop('Brass rim',(x,y,h),.44,.018,brass,None,'z')
        for j in range(14):
            u,v=R(-.215,.215),R(-.215,.215);z=R(1.55,2.56)
            p=(x+1.68*u,y+1.68*v,z)
            rod('Pencil',(x+u,y+v,1.282),p,.05,random.choice([pencil,ebony,lead,brass]),None,6)
            rod('Cedar',p,(p[0]+u*.124,p[1]+v*.124,z+.18),.05,wood,None,7,.002)
    # Wrapped plan sets with inked edges, scalloped open ends and brass clips.
    for x,y,ang in [(-3.756,5.516,-.186),(9.067,.416,.077),(-24.792,5.43,.779)]:
        g=link('Print archive',None,None,(x,y,.316));g.rotation_euler.z=ang
        pts=[];plan=[]
        for t in np.linspace(-.403,15.84,99):
            r=.312-t*.0091
            for j in [-1,1]:
                x1=j*2.11+.042*t/15.84
                pts.append((x1,r*sin(t),r*cos(t)))
                plan.append((x1*1.431,1.97-.24*t,0))
        leaf=mesh('Blueprint   /   spiral',pts,faces_grid(99,2),edge,g,True,plan)
        stock(leaf,.011)
        for xx in [-1.63,1.143]:
            rod('Leather retaining strap',(xx,0,0),(xx+.119,0,0),.318,warm,g,48)
            loop('Brass piping',(xx+.113,0,0),.32,.0074,brass,g,'x',48)
            loop('Brass piping',(xx+.007,0,0),.32,.0074,brass,g,'x',48)
    cube('Studio wall',(-17,9,3),(88,.25,21),dark,.01)
    cube('Studio wall',(11.6,0,3),(.25,31,21),dark,.01)
    cube('Studio wall',(-53,0,3),(.25,31,21),dark,.01)
    daylight=material('Atelier  /   glazing')
    uv=node('ShaderNodeUVMap',uv_map='Badge').outputs[0]
    landscape=img('outlook',uv)
    glass=node('ShaderNodeEmission');feed(glass,0,landscape);feed(glass,1,2.75);finish(glass.outputs[0])
    animate(glass.inputs[1],'default_value',[(0,2.75),(21.47,2.75),(22.657,2.094),(23.74,1.529),(25,1.793)])
    cube('Apron',(-16,8.49,.471),(78,.126,.942),ebony,.026)
    cube('Window stool',(-16,8.38,.867),(82,.342,.111),ebony,.026)
    for i in range(-16,5):
        x=3.29*i
        pane=badge('Window   /  diffuser',daylight,lambda u,v:(x+3.29*(u-.5),8.74,.854+7.462*v),None,1,1)
        for corner in pane.data.uv_layers['Badge'].data:
            u,v=corner.uv
            corner.uv=((i+16+u)/21,v)
        cube('Mullion',(x+1.641,8.618,4.051),(.123,.19,9.6),dark,.028)
        for j in [-1,1]:
            cube('Mullion',(x+j*.542,8.686,4.051),(.034,.059,9.6),dark,.007)
        for z in [1.095,2.473,4.007,5.496,7.194]:
            cube('Mullion',(x,8.657,z),(3.288,.086,.05),dark,.008)
    # A brass swing-arm task lamp catches the sun in the background.
    for x,y in [(2.667,5.239),(-28.469,6.04)]:
        for z,r,mt in [(0,.792,dark),(.118,.731,brass),(.184,.657,ebony)]:
            rod('Lamp  /  base',(x,y,z),(x,y,z+.103),r,mt,None,52)
        for side in [-1,1]:
            path=[(x+.058*side,y,.241),(x+.065*side+.462,y+.114,1.641),(x+.06*side-.684,y-.096,2.871)]
            pipe('Lamp  /  parallelogram',path,.041,brass,None,12)
            for p in path:
                orb('Friction joint',p,(.076,.08,.083),chrome,None,12,8)
        rod('Spun shade',(x-.68,y-.1,2.877),(x-1.006,y-.122,2.369),.236,dark,None,48,.59)
        rod('Opal',(x-1.006,y-.122,2.369),(x-1.045,y-.124,2.318),.552,window,None,48)
        for j in range(6):
            rod('Lamp / counterweight',(x+.187,y,.419+j*.068),(x+.269,y,.419+j*.068),.051,brass,None,12)
    # Brass and steel gauge blocks with graduated rings near the far edge.
    for x,y,r in [(1.92,3.824,.293),(2.574,3.578,.227),(-4.923,2.892,.212),(-12.21,3.02,.236),(-19.99,3.824,.184)]:
        rod('Gauge',(x,y,0),(x,y,.113),r,steel,None,48)
        rod('Gauge / inset',(x,y,.112),(x,y,.134),r*.836,ebony,None,56)
        for h in [.074,.124]:
            loop('Gauge / ring',(x,y,h),r,.011,brass,None,'z',56)
        loop('Gauge / inner',(x,y,.135),r*.604,.016,chrome,None,'z',48)
        for k in range(28):
            angle=k*tau/28
            rod('Index',(x+r*.698*cos(angle),y+r*.698*sin(angle),.136),(x+r*.88*cos(angle),y+r*.88*sin(angle),.136),.0053,brass,None,5)
def optical_gate(g,incoming):
    src=g.nodes.new('CompositorNodeImage')
    mask=bpy.data.images.load(str(base/'plates'/'falloff.png'),check_existing=True)
    mask.colorspace_settings.name='Non-Color';src.image=mask
    sc=g.nodes.new('CompositorNodeScale');sc.inputs['Type'].default_value='Render Size'
    g.links.new(src.outputs[0],sc.inputs[0])
    mulnode=g.nodes.new('ShaderNodeMath');mulnode.operation='MULTIPLY_ADD'
    g.links.new(sc.outputs[0],mulnode.inputs[0]);mulnode.inputs[1].default_value=-1.066;mulnode.inputs[2].default_value=.16
    value=g.nodes.new('CompositorNodeExposure')
    g.links.new(incoming,value.inputs['Image']);g.links.new(mulnode.outputs[0],value.inputs['Exposure'])
    return value.outputs[0]
def lighting():
    collection('07   •   Light  /  ribbon boxes')
    world=bpy.data.worlds.new('Atelier');s.world=world;world.use_nodes=True
    bg=world.node_tree.nodes.get('Background');feed(bg,'Color',(.195,.297,.468,1));feed(bg,'Strength',.205)
    def area(name,pos,target,power,sx,sy,color):
        source=bpy.data.lights.new(name,'AREA');source.energy=power;source.shape='RECTANGLE';source.size=sx;source.size_y=sy;source.color=color
        ob=link(name,source,None,pos);ob.rotation_euler=(V(target)-V(pos)).to_track_quat('-Z','Y').to_euler();return ob
    area('Window key',(-2.51,3.83,5.79),(0,0,.17),136,4.71,2.48,(1,.873,.719))
    area('Camera bounce',(-2.99,-4.7,3.21),(0,0,.3),148,4.36,1.45,(.568,.759,1))
    area('Edge  /   brass',(4.72,1.45,3.75),(.4,0,.22),266,4.78,.53,(1,.598,.226))
    area('Roof strip',(.21,-.82,6.37),(0,0,0),125,6.18,.423,(1,.953,.892))
    area('Gantry',(-12,.7,5.7),(-12,0,.2),1851,19,2.22,(1,.833,.617))
    area('Tracking fill',(-12,-4.2,2.4),(-12,0,0),1173,20,2.5,(.832,.89,1))
    sun=bpy.data.lights.new('Sunlight / late morning','SUN');sun.energy=13.46;sun.color=(1,.713,.428);sun.angle=.023
    # A large overhead flag feathers the reflection at the far
    # end of the table. Keep the race number in the negative.
    animate(sun,'energy',[(0,14.36),(10.92,13.116),(11.455,13.054),(12.824,10.781),(14.333,8.336),
            (15.49,6.674),(16.545,4.312),(17.125,4.406),(17.15,9.417),(17.491,9.511),
            (21.5,11.34),(22.408,11.07),(22.891,12.889),(23.297,9.463),
            (23.689,11.327),(24.727,10.83),(24.99,11.731)])
    beam=link('Sunlight',sun,None,(5,4,6));beam.rotation_euler=V((-.761,-1.428,-.811)).to_track_quat('-Z','Y').to_euler()
    for ob in s.objects:
        if ob.name.startswith(('Window   /  diffuser','Studio wall','Mullion')):
            ob.visible_shadow=False
    area('Window stripe',(-32,4.2,4.21),(-32,0,.22),1771,22,1.378,(1,.793,.51))
    area('Tracking bounce',(-32,-4.13,2.24),(-32,0,0),827,24,2.27,(.713,.84,1))
    kick=area('Track / grazing light',(-24,-4.42,.651),(-24,0,.25),345,27.45,.199,(.52,.814,1))
    animate(kick.data,'energy',[(0,0),(21.47,0),(23.29,182),(24.995,345)])
    # A second lighting angle is used on the return track after the cut.
    # Rake across the floor and rear shoulder, away from the race number.
    angle=V((.189,-1.428,-.994)).to_track_quat('-Z','Y').to_euler()
    animate(beam,'rotation_euler',[(0,beam.rotation_euler.copy()),(21.483,beam.rotation_euler.copy()),(21.5,angle)],'CONSTANT')
    # A mullion shadows the near corner. Slashes of light cross the moving car.
    for j in range(-11,4):
        x=j*4.771+6.89
        flag=cube('Window   /   shadow',(x,6.64,4.16),(.953,24,.038),dark,0,None,(0,0,.794))
        flag.visible_camera=False;flag.visible_glossy=False;flag.visible_diffuse=False
    # One deeper moving shade lies between the windows. At launch the
    # illuminated carbon rim alternately enters full sun and open shade.
    for x,w in [(-9.713,1.542),(-18.13,2.983),(-28.68,2.5)]:
        flag=cube('Window   /  transom',(x,6.64,4.16),(w,24,.038),dark,0,None,(0,0,.338))
        flag.visible_camera=False;flag.visible_glossy=False;flag.visible_diffuse=False
    for j in range(198):
        x,y,z=R(-7,5),R(-.53,4.9),R(.23,3.71);r=R(.001,.0041)
        p=orb('Mote',(x,y,z),(r,r,.79*r),board if j%6 else window,None,5,3)
        animate(p,'location',[(0,(x,y,z)),(11,(x-.26,y+.107,z+.22)),(25,(x-.65,y-.2,z+.52))])
    area('Flank  /  rim',(.6,-3.7,1.64),(.5,0,.34),147,3.97,.459,(.55,.687,1))
    area('Tail / bounce',(4.59,-3.317,1.224),(2.26,0,.34),88,1.91,.646,(.723,.848,1))
    early={'Camera bounce':.539,'Edge  /   brass':1.121,'Roof strip':.107,'Window key':.49,'Gantry':.112,'Tracking fill':.063,'Flank  /  rim':.514,'Tail / bounce':.099}
    late={'Camera bounce':1.046,'Edge  /   brass':.91,'Roof strip':.46,'Window key':1.045,'Gantry':.566,'Tracking fill':.703,'Flank  /  rim':.887,'Tail / bounce':.853}
    for light in bpy.data.lights:
        if light.name not in early:continue
        power=light.energy
        if light.name=='Edge  /   brass':
            curve=[(0,1.121),(9.713,1.121),(11.39,1.063),(12.89,.587),(14.33,.254),(16.71,.185),(17.12,.156),(17.15,.897),(21.5,.893),(22.53,.716),(25,.82)]
        else:
            curve=[(0,early[light.name]),(9.713,early[light.name]),(13.71,late[light.name])]
        animate(light,'energy',[(t,power*v) for t,v in curve])
    blue=area('Tempered bounce',(1.716,-3.361,1.307),(-.073,0,.349),146,1.476,.34,(.457,.801,1))
    animate(blue.data,'energy',[(0,117),(2.534,103),(3.672,143),(5.34,94),(6.69,120),(12.21,138),(13.816,141),(16.016,147)])
    kicker=area('Fold light',(-.314,2.617,1.682),(-.413,-.227,.35),305,2.922,.472,(1,.79,.473))
    animate(kicker.data,'energy',[(0,298),(9.2,282),(11.66,288),(13.55,74),(14.333,59),(16.8,57),(17.12,49),(17.15,168),(19,193),(22,132)])
    # Broad studio flags and low grazing strips shape the lacquer and
    # catch the satin carbon floor without blowing the ivory highlights.
    ribs=[area('Sill / grazing reflection',(-2.861,-3.769,.436),(.1,0,.24),137,3.901,.176,(.516,.736,1)),
          area('Silver edge',(2.594,-3.162,1.886),(1.081,0,.403),212,.548,2.289,(.682,.787,1)),
          area('Canopy rim',(-2.173,1.833,1.742),(0,0,.392),165,3.661,.116,(1,.91,.703)),
          area('Sunbox',(3.89,2.416,1.171),(0,0,.292),183,3.926,.141,(1,.49,.162))]
    for g in ribs:
        e=g.data.energy
        if g.name in ('Canopy rim','Sunbox'):
            # Feather the reflections as the tip of the nose catches the light.
            a,b=(.49,.284) if g.name=='Canopy rim' else (.244,.186)
            animate(g.data,'energy',[(0,.061*e),(2.87,.158*e),(8.42,.228*e),(11.39,.396*e),(12.56,.322*e),(14.33,.449*a*e),(16.78,.894*b*e),(17.12,.9*b*e),(17.15,.903*e),(18.3,.929*e),(19.16,.694*e),(21.376,.887*e),(22.867,.423*e),(24.99,.542*e)])
        else:
            animate(g.data,'energy',[(0,.061*e),(2.87,.158*e),(8.42,.228*e),(11.39,.396*e),(12.56,.351*e),(15.37,.531*e),(16.78,.894*e),(18.3,.929*e),(19.16,.694*e),(21.376,.887*e),(22.867,.435*e),(24.99,.546*e)])
        attach=g.location.copy()
        animate(g,'location',[(21.49,attach)]+[(t,tuple(attach+V(move_xyz(t)))) for t in np.linspace(21.5,25,45)])
    # Long low reflections introduced at the end of the material
    # sweep. Roll the cool light down the exposed carbon sill, then
    # skim over the curved profile at speed.
    for name,pos,aim,watts,w,h,tint in [
       ('Flank / silver strip',(-.684,-3.199,.721),(-.14,-.47,.276),71,3.679,.277,(.541,.733,1)),
       ('Flank / ceiling return',(1.982,-1.448,3.989),(.15,0,.264),132,1.476,2.698,(.762,.836,1))]:
        lamp=area(name,pos,aim,watts,w,h,tint)
        animate(lamp.data,'energy',[(t,watts*m) for t,m in [
            (15.58,0),(16.38,.566),(16.932,.797),(17.219,.48),(18.974,.179),
            (21.396,.141),(21.878,.717),(23.31,.951),(24.236,1.122),(25,.914)]])
        animate(lamp,'location',[(21.49,pos)]+[(t,tuple(V(pos)+V(move_xyz(t)))) for t in np.linspace(21.5,25,68)],'LINEAR')
        show(lamp,15.579)
    # Warm, short-throw practicals are keyed to the creases. Moving light
    # under the folds gives the gold a reflection in adjacent ivory, wood
    # and lacquer even when the active line itself is outside the frame.
    def goldspill(name,points,radius=.066):
        bulb=bpy.data.lights.new(name,'POINT')
        bulb.color=(1,.339,.033);bulb.shadow_soft_size=radius
        bulb.use_custom_distance=True;bulb.cutoff_distance=radius*6.8
        spot=link(name,bulb,car)
        animate(spot,'location',[(t,(x,y,z)) for t,x,y,z,w in points],'LINEAR')
        animate(bulb,'energy',[(t,w) for t,x,y,z,w in points],'LINEAR')
    for a in [-1,1]:
        goldspill('Gold / scoring the wing',[
            (-.15,-2.454,.217*a,.194,.292),(0,-2.503,.548*a,.204,.713),
            (.294,-2.464,.821*a,.138,.841),(.707,-2.376,.976*a,.121,.401),
            (1.011,-2.477,.841*a,.146,.523),(1.431,-2.51,.384*a,.137,.711),
            (1.806,-2.581,.106*a,.106,.0)],.071)
        goldspill('Gold / side crease',[
            (-.183,-1.264,.266*a,.237,.0),(.019,-.837,.744*a,.241,.548),
            (.581,-.491,.929*a,.416,1.128),(1.105,-.303,1.082*a,.512,.812),
            (1.671,.142,1.019*a,.361,.606),(2.044,.509,.971*a,.284,.0),
            (2.734,-.776,.572*a,.198,.0),(3.324,-.664,.631*a,.351,.84),
            (3.971,-.146,.846*a,.512,.746),(4.609,.512,.691*a,.443,.0)],.09)
        goldspill('Gold / undercut',[
            (11.552,-2.616,.152*a,.148,0),(11.813,-2.552,.351*a,.215,.381),
            (12.252,-2.364,.974*a,.185,.61),(12.518,-1.986,1.056*a,.259,.54),
            (12.91,-1.623,1.058*a,.387,.704),(13.344,-1.197,.829*a,.334,.473),
            (13.781,-.488,.721*a,.441,.54),(14.212,-.089,.843*a,.433,.519),
            (14.84,.546,.706*a,.436,.749),(15.389,1.141,.663*a,.297,.62),
            (15.85,1.553,1.052*a,.339,.662),(16.133,1.917,1.084*a,.391,.82),
            (16.541,2.321,.543*a,.509,.442),(16.887,2.557,.499*a,.774,0)],.085)
    goldspill('Gold / up the nose',[
         (-.112,-2.55,-.03,.199,0),(.027,-2.321,-.079,.279,.476),
         (.518,-1.962,-.127,.397,.779),(.88,-1.461,-.173,.529,.815),
         (1.217,-1.088,-.246,.582,.934),(1.677,-.796,-.307,.611,0)],.054)
    goldspill('Gold / canopy',[
         (11.386,-2.726,0,.248,.0),(11.876,-2.394,0,.369,.386),
         (12.439,-1.69,-.218,.641,.521),(13.319,-.985,-.269,.711,.593),
         (13.962,-.277,-.275,.727,.657),(14.346,.1,-.297,.816,.44),
         (14.594,.516,-.239,.96,.678),(15.021,.893,-.21,.842,.478),
         (15.766,1.673,-.27,.586,.365),(16.15,2.029,-.195,.687,.389),
         (16.471,2.289,-.161,.928,.514),(16.737,2.495,0,.923,0)],.062)
    # Optical halation is applied in scene-linear light.
    g=bpy.data.node_groups.new('Gold   /   diffusion','CompositorNodeTree')
    s.compositing_node_group=g
    g.interface.new_socket(name='Image',in_out='OUTPUT',socket_type='NodeSocketColor')
    source=g.nodes.new('CompositorNodeRLayers');output=g.nodes.new('NodeGroupOutput')
    glare=g.nodes.new('CompositorNodeGlare')
    for k,v in [('Type','Fog Glow'),('Quality','High'),('Threshold',3.05),('Strength',.541),('Size',.65)]:glare.inputs[k].default_value=v
    g.links.new(source.outputs['Image'],glare.inputs['Image']);g.links.new(optical_gate(g,glare.outputs['Image']),output.inputs[0]);tidy(g)

def effects():
    collection('05   •   Exhaust  /  ignition')
    global tree
    def hotsteel(headers=False):
        hot=material('Titanium   /   stepped heat tint' if headers else 'Titanium   /   thermal ramp')
        page,p,tooth=use(origami);q,fire,heat,gilt,frontfilm=use(bpy.data.node_groups['02   uTransmuteWave  |  front to rear'])
        v=node('ShaderNodeValue',name='Exhaust temperature').outputs[0]
        animate(v,'default_value',[(0,0),(15.5,0),(16.89,.12),(17.4,1.45),(17.63,.36),(18.1,1.91),(19.6,1.07),(20.3,2.7),(21.48,3.61),(22,1.59),(25,.81)])
        if headers:
            page=node('ShaderNodeBsdfTransparent').outputs[0]
            x=feed(node('ShaderNodeSeparateXYZ'),0,p).outputs[0]
            heatband=mul(ramp(x,1.26,1.411),ramp(x,1.955,1.635))
            ox=add(mul(ramp(x,1.292,1.877),.554),mul(noise(p,10.446,3,.621),.438))
            bands=node('ShaderNodeValToRGB')
            feed(bands,0,ox)
            bands.color_ramp.elements[0].color=(.514,.337,.153,1)
            bands.color_ramp.elements[1].color=(.41,.47,.521,1)
            for at,cc in [(.238,(.604,.363,.162,1)),(.37,(.287,.092,.133,1)),(.497,(.081,.038,.272,1)),(.666,(.052,.174,.405,1)),(.818,(.135,.265,.32,1))]:
                bands.color_ramp.elements.new(at).color=cc
            tool=noise(vec(p,(1,1,7.91)),47.46,3,.613)
            surf=shader(bands.outputs[0],.858,add(.132,mul(.168,tool)),.239,bump(tool,.273,.00044),
                (1,.067,.001,1),mul(mul(v,heatband),add(.224,mul(.243,noise(p,27)))))
        else:
            spot=noise(vec(p,(2.867,1,1)),31,4,.663,.216)
            mill=noise(vec(p,(15.594,1,1)),64,2,.643)
            surf=shader(mix(spot,(.034,.037,.158,1),(.78,.39,.123,1)),.84,.213,.27,bump(mill,.268,.00043),
                (1,.077,.001,1),mul(v,add(.636,mul(spot,2.571))))
        plus=node('ShaderNodeAddShader');feed(plus,0,mixsh(q,page,surf));feed(plus,1,fire);finish(plus.outputs[0])
        return hot
    hot=hotsteel()
    tempered=hotsteel(True)
    for a in [-1,1]:
        for j in range(5):
            x=1.227+.092*j
            pts=[(x,a*.137,.338),(x+.056,a*(.306-.014*j),.387+.005*j),
                 (x+.141,a*(.333-.014*j),.328+.004*j),
                 (1.797+.039*j,a*(.248-.027*j),.262+.027*j),
                 (1.943,a*(.154-.022*j),.297+.032*j),
                 (2.105,a*(.042+.014*sin(j*1.24)),.354+.019*j)]
            path=pipe('Header   /   titanium',pts,.0213,tempered,car,16,5)
            show(path,15.002)
            for t in [1,2]:
                vec0=(V(pts[t+1])-V(pts[t-1])).normalized()
                joint=loop('Header / weld',V(pts[t]),.02136,.00154,'alloy',car,'z',24,5)
                q=vec0.to_track_quat('Z','Y')
                for vert in joint.data.vertices:
                    vert.co=V(pts[t])+q@(vert.co-V(pts[t]))
    # A hollow, rolled exhaust with a heat-stained weld, recessed throat and
    # shield fasteners. Only the inner liner is incandescent.
    for r,m,start,end in [(.085,'titanium',1.94,2.114),(.074,'shadow',2.11,2.159),(.054,'hot',2.156,2.16)]:
        p=rod('Exhaust / collector',(start,0,.404),(end,0,.404),r,m,car,40);fold(p,7.55,9.24)
    for j,(m,profile) in enumerate([
        ('titanium',[(2.074,.088),(2.168,.083),(2.229,.078),(2.28,.074),(2.341,.078),(2.362,.081),(2.363,.078)]),
        (hot,[(2.363,.078),(2.362,.075),(2.347,.073),(2.318,.07),(2.301,.069)]),
        ('shadow',[(2.301,.069),(2.23,.071),(2.151,.074)])]):
        vs=[(x,r*cos(t),.404+r*sin(t)) for x,r in profile for t in np.arange(64)*tau/64]
        collector=mesh('Rolled titanium / heat shield',vs,faces_grid(len(profile),64,True),m,car,True,[(x,z,0) for x,y,z in vs])
        fold(collector,7.55,9.24)
    for x,rad,th,m in [(2.207,.078,.0041,'alloy'),(2.224,.078,.003,'titanium'),(2.321,.076,.0024,'alloy'),(2.357,.081,.0022,'titanium')]:
        rim=loop('Exhaust  /  lip',(x,0,.404),rad,th,m,car,'x',48)
        fold(rim,7.71,9.29)
    for i in range(26):
        phi=i*tau/26
        bead=orb('Collector / TIG bead',(2.215,.079*cos(phi),.404+.079*sin(phi)),(.0051,.0046,.0041),'titanium',car,8,4)
        appear(bead,8.98,9.173)
    for a in [-1,1]:
        # Rolled wastegate lips. The inner and outer walls share the
        # rounded return and the dark floor lies deep in the bore.
        profile=[(2.212,.0272),(2.258,.0278),(2.304,.0277),(2.315,.0284),
                 (2.318,.0279),(2.319,.0263),(2.318,.0248),(2.311,.0242),(2.241,.0233)]
        axis=np.linspace(0,tau,41)[:-1]
        vs=[(x,.123*a+r*cos(u),.347+r*sin(u)+.008*(2.318-x)) for x,r in profile for u in axis]
        wall=mesh('Wastegate / return',vs,faces_grid(len(profile),40,True),'titanium',car,True)
        wall.data.materials.append(mat['rim'])
        for face in wall.data.polygons:
            if face.index>=6*40:face.material_index=1
        fold(wall,7.764,9.07)
        rod('Wastegate / throat',(2.24,.123*a,.348),(2.243,.123*a,.348),.024,'shadow',car,40)
        for x,sz in [(2.238,.0291),(2.309,.0282),(2.319,.0271)]:
            loop('Gate / return',(x,.123*a,.347),sz,.00142,'alloy' if x!=2.309 else 'titanium',car,'x',36,6)
    # Hexagonal captive bolts and paired lockwire secure the rear shroud.
    for j in range(8):
        theta=tau*(j+.5)/8
        ya,za=.081*cos(theta),.404+.081*sin(theta)
        off=V((0,cos(theta),sin(theta)))
        rod('Exhaust / stud',V((2.188,ya,za))-.004*off,V((2.188,ya,za))+.008*off,.008,'alloy',car,6)
        rod('Exhaust / recess',V((2.188,ya,za))+.008*off,V((2.188,ya,za))+.0089*off,.0034,'shadow',car,6)
        if j%2:
            pts=[(2.188+.006*sin(pi*u),.09*cos(theta-u*pi/4),.404+.09*sin(theta-u*pi/4)) for u in np.linspace(0,1,9)]
            pipe('Stainless / safety wire',pts,.00136,'alloy',car,5)
    pops=[17.36,17.69,18.13,18.95,19.58,20.23,20.51,21.11,21.48,22.47,23.66,24.54]
    light=bpy.data.lights.new('Tailfire','POINT');light.color=(1,.323,.107);light.shadow_soft_size=.076
    link('Combustion',light,car,(2.608,0,.423))
    discharge=bpy.data.lights.new('Reaction zone','POINT');discharge.color=(.136,.261,1)
    discharge.shadow_soft_size=.042;discharge.use_custom_distance=True;discharge.cutoff_distance=.326
    link('Gas reflection',discharge,car,(2.425,-.011,.399))
    animate(discharge,'energy',[(t+dt,v) for t in pops for dt,v in [(-.054,0),(0,.41),(.052,.232),(.121,0)]],'LINEAR')
    animate(light,'energy',[(t+dt,v) for t in pops for dt,v in [(-.05,0),(0,8.53),(.053,3.116),(.135,0)]],'LINEAR')
    # A continuously sampled emissive turbulent jet. The outer mixing layer
    # is hotter at the mouth and rolls into isolated pockets of burning fuel.
    def plume():
        m=material('Combustion   /   turbulent mixing layer')
        p=node('ShaderNodeTexCoord').outputs['Generated']
        xyz=feed(node('ShaderNodeSeparateXYZ'),0,p).outputs
        x=xyz[0]
        # A thin blue reaction zone is anchored inside the rolled lip.
        # Advect the turbulence outwards as fresh gas enters the throat.
        drift=node('ShaderNodeCombineXYZ')
        animate(drift.inputs[0],'default_value',[(17,0),(25,-35.234)],'LINEAR')
        gas=vec(p,drift.outputs[0],'ADD')
        coord=vec(gas,(.761,1.773,2.429))
        fluct=node('ShaderNodeTexNoise');fluct.noise_dimensions='4D'
        for k,v in [('Scale',2.423),('Detail',3.794),('Roughness',.617),('Distortion',.326),('Vector',coord)]:feed(fluct,k,v)
        animate(fluct.inputs['W'],'default_value',[(17,0),(25,17.84)],'LINEAR')
        swirl=fluct.outputs[0]
        curl=noise(vec(gas,(1.23,1.434,1.178)),2.648,3,.626,.671)
        # The hot stream only starts mixing once it has left the lip.
        shear=ramp(x,.052,.947)
        y=add(sub(xyz[1],.5),mul(mul(shear,.439),sub(swirl,.49)))
        z=add(sub(xyz[2],.5),mul(mul(shear,.519),sub(curl,.567)))
        radial=calc('SQRT',add(mul(y,y),mul(z,z)))
        core=add(.09,mul(.036,calc('COSINE',mul(x,31.424))))
        wall=add(mul(core,ramp(x,.694,.216)),mul(sub(swirl,.5),mul(.128,shear)))
        film=ramp(calc('ABSOLUTE',sub(wall,radial)),.047,.007)
        # A thin flame photobleaches at its root and cools to cobalt.
        jet=mul(mul(ramp(x,.023,.123),ramp(x,.599,.087)),mul(film,add(.323,mul(swirl,.816))))
        jet=add(jet,mul(mul(ramp(x,.351,.101),ramp(x,.053,.105)),mul(ramp(radial,.147,.022),.418)))
        # A ragged orange secondary burn. Only the outer filaments carry
        # fuel far enough aft to split off from the blue pressure cells.
        axial=noise(vec(gas,(.327,3.236,2.381)),4.912,3,.603,.33)
        layer=add(add(mul(.464,swirl),mul(.326,axial)),mul(.21,curl))
        plume_width=mul(add(.064,mul(.147,x)),ramp(x,1.042,.572))
        ledge=add(sub(plume_width,radial),mul(sub(layer,.493),add(.181,mul(x,.514))))
        ribbon=ramp(calc('ABSOLUTE',ledge),.082,.002)
        rim=add(mul(.757,ribbon),mul(.243,ramp(ledge,-.024,.057)))
        streak=mul(ramp(add(mul(.638,axial),mul(.362,swirl)),.454,.647),rim)
        last=mul(mul(ramp(x,.215,.416),ramp(x,.996,.546)),streak)
        q=add(mul(jet,1.124),mul(last,.637))
        tintnode=node('ShaderNodeValToRGB')
        feed(tintnode,0,add(x,mul(sub(curl,.509),.441)))
        tintnode.color_ramp.elements[0].color=(.182,.379,1,1)
        tintnode.color_ramp.elements[1].color=(1,.18,.011,1)
        for at,colr in [(.113,(.103,.299,1,1)),(.257,(.023,.071,1,1)),(.36,(.168,.037,.63,1)),(.404,(1,.178,.017,1)),(.536,(1,.556,.148,1)),(.711,(1,.323,.037,1))]:
            tintnode.color_ramp.elements.new(at).color=colr
        tint=tintnode.outputs[0]
        em=node('ShaderNodeVolumePrincipled');feed(em,'Density',.003);feed(em,'Emission Color',tint);feed(em,'Emission Strength',mul(q,65))
        feed(out,'Volume',em.outputs[0]);tidy(tree)
        return m
    jet=plume()
    e=link('Gas pulse',None,car,(2.32,0,.404))
    fire=cube('Jet   /  expansion volume',(.397,0,.0),(.794,.349,.357),jet,0,e)
    animate(e,'scale',[(t+dt,(q*R(.76,1.14),q**.42,q**.46)) for t in pops for dt,q in [(-.05,.017),(0,1),(.035,.737),(.079,.895),(.146,.012)]],'LINEAR')
    animate(fire,'hide_render',[(t+dt,hide) for t in pops for dt,hide in [(-.113,True),(-.045,False),(.151,True)]],'CONSTANT')
    # Grazing pinpoints chase the ink transfer in the oak shader.
    for a in [-1,1]:
        for k in range(3):
            b=a*(.819+.104*(k-1))
            t=18.762+.126*k
            for j in range(3):
                phase=t+j*.061+.023*cos(4*k+j)
                pts=[(0,0,0),(.012,.0002,0),(.022,.0004,0),(.048+.007*j,.0007,0)]
                stroke=pipe('Incandescent ink',pts,[.0005,.0024,.0017,.0002],glow,None,6)
                animate(stroke,'location',[(phase,(1.889,b,.0013)),(phase+.421,(2.248+.067*sin(7.2*j+3.14*k),b+(j-1)*.018,.0015)),(phase+.865,(2.539,b+(j-1)*.024,.0013))])
                show(stroke,phase,phase+.816)
            lineglow('Ink  /  burnout',[(2.603-i*.027,b+.0012*sin(.3+i*.49),.0012) for i in range(196)],18.153+.114*k,19.048+.163*k,.0027 if k else .0031)

    # Beaded rubber at the start of the burnout and streaks kicked off the patch.
    debris_rng=random.Random(92)
    for side in [-1,1]:
        for j in range(91):
            sc=debris_rng.uniform(.002,.015)
            x=debris_rng.uniform(2.123,2.913)
            y=side*(.819+debris_rng.uniform(-.22,.22))
            fleck=orb('Marble',(x,y,.004),(sc*1.738,sc*.564,sc*.397),lead,None,6,4)
            release=18.72+(x-1.69)*1.28+debris_rng.uniform(.019,.679)
            show(fleck,release)
            # A lifted fragment skips twice, then settles into the streak.
            dt=(.079+.061*abs(sin(j*3.314)))*(.563+.437*ease(2.174,2.688,x))
            start=1.962
            pts=[]
            for k in range(19):
                u=k/18
                h0=u/.692 if u<.692 else (u-.692)/.308
                bounce=4*h0*(1-h0)*(1 if u<.692 else .19)
                height=.51*9.81*10*(.692*dt)**2*.25
                pos=lerp(start,x,u*(1.314-.314*u))
                pts.append((release+u*dt,(pos,lerp(side*.819,y,u),sc*.419+.00028+height*bounce)))
            animate(fleck,'location',pts,'LINEAR')
            animate(fleck,'rotation_euler',[(release,(.0,.0,.0)),(release+dt,(0,pi*2,1.46*sin(j*12.6)))],'LINEAR')
    # On each side of the contact patch a row of vortices rolls up.
    # Backtrace the radii of the two sheets in an expanding section of
    # air. The tread gives the gas its initial speed along the plank,
    # then the smoke opens out and cools as it rises.
    smoke=material('Burnout   /   scattering')
    smoke.cycles.volume_step_rate=.443
    box=node('ShaderNodeTexCoord').outputs['Generated']
    x,y,z=feed(node('ShaderNodeSeparateXYZ'),0,box).outputs
    age=node('ShaderNodeValue',label='Convection').outputs[0]
    heat=node('ShaderNodeValue',label='Shed from tread').outputs[0]
    animate(age,'default_value',[(18,0),(25,4.311)],'LINEAR')
    animate(heat,'default_value',[(18.557,.017),(18.898,.058),(19.256,.138),
            (19.693,.469),(20.13,.937),(20.55,.864),(21.21,1.227),(21.849,.844),
            (22.4,.541),(23.33,.098)],'LINEAR')
    seed=node('ShaderNodeObjectInfo').outputs['Random']
    adv=add(mul(x,1.538),mul(x,mul(x,1.033)))
    convect=add(sub(adv,mul(age,add(1.621,mul(.469,seed)))),mul(seed,6.371))
    flow=node('ShaderNodeCombineXYZ')
    feed(flow,0,convect);feed(flow,1,mul(y,1.433));feed(flow,2,z)
    q=flow.outputs[0]
    moving=node('ShaderNodeTexNoise');moving.noise_dimensions='4D'
    feed(moving,'Vector',q);feed(moving,'Scale',2.736)
    feed(moving,'Detail',3.234);feed(moving,'Distortion',.486)
    feed(moving,'Roughness',.571);feed(moving,'W',mul(age,.556))
    drift=moving.outputs[0]
    texture=sub(noise(q,6.319,3,.633,.296),.5)
    billow=sub(drift,.507)
    pulse=add(mul(convect,4.515),mul(billow,4.133))
    phase=add(mul(convect,2.137),mul(texture,1.932))
    u=ramp(x,.011,.923)
    walk=calc('POWER',u,.752)
    taper=mul(ramp(x,.994,.517),ramp(x,.001,.051))
    taper=mul(taper,mul(ramp(z,.001,.044),ramp(z,.964,.666)))
    taper=mul(taper,ramp(calc('ABSOLUTE',sub(y,.5)),.466,.327))
    # The centre of the flow oscillates more slowly than the eddies at
    # its edges. This separates a thin long wisp from a body of vapour.
    span=mul(add(.064,mul(.264,walk)),add(.867,mul(.286,drift)))
    y0=add(.5,mul(walk,add(mul(.123,calc('COSINE',phase)),mul(.414,billow))))
    buoyancy=add(.316,mul(.328,seed))
    z0=add(.092,mul(walk,add(buoyancy,add(mul(.137,calc('SINE',phase)),mul(.398,texture)))))
    def roll(sign):
        bias=mul(sign,add(.057,mul(walk,.079)))
        theta=add(pulse,add(mul(sign,2.23),mul(4.279,billow)))
        lateral=add(sub(y,y0),add(bias,mul(span,mul(.238,calc('COSINE',theta)))))
        high=add(sub(z,z0),mul(span,add(mul(.385,calc('SINE',theta)),mul(.87,billow))))
        height=mul(high,.711+.126*sign)
        dd=add(mul(height,height),mul(lateral,lateral))
        r2=calc('DIVIDE',dd,mul(span,span))
        volume=ramp(r2,1.223,.209)
        # Falloff in angular velocity rolls the advancing lower edge
        # back onto itself. The core travels as one small rotating plug.
        drive=mul(add(2.678,mul(walk,7.213)),sign)
        velocity=calc('DIVIDE',drive,add(.627,mul(2.538,r2)))
        twist=add(velocity,add(mul(.62,theta),mul(2.138,texture)))
        where=add(mul(height,calc('COSINE',twist)),mul(lateral,calc('SINE',twist)))
        sheet=add(where,mul(span,add(.334,mul(.716,texture))))
        level=calc('ABSOLUTE',sheet)
        feather=mul(volume,ramp(level,.042,.003))
        air=ramp(add(drift,mul(sign*.359,texture)),.328,.62)
        fine=mul(air,ramp(level,.011,.00017))
        return mul(volume,add(mul(feather,add(.189,mul(1.135,air))),mul(1.428,fine)))
    # The rubber initially comes off the tyre as confined jets. A low
    # turbulent core and a thin separated filament travel at different
    # speeds, rolling over each other as the wake opens out.
    plumes=add(mul(roll(-1),1.281),mul(roll(1),.614))
    sidewind=sub(y,add(y0,mul(.316,texture)))
    head=sub(z,add(z0,mul(.18,billow)))
    pocket=add(mul(sidewind,sidewind),mul(.473,mul(head,head)))
    envelope=ramp(calc('DIVIDE',pocket,mul(span,span)),1.972,.156)
    breathe=ramp(add(mul(.777,drift),mul(.336,texture)),.297,.531)
    mix0=add(mul(plumes,.837),mul(.297,mul(envelope,breathe)))
    # Only the first part is dense enough to cast an opaque silver lip.
    # A shallow trail underneath leaves the two skid edges exposed.
    h=add(sub(z,.085),mul(.026,texture))
    trail=mul(ramp(calc('ABSOLUTE',sub(y,.5)),.219,.034),ramp(calc('ABSOLUTE',h),.059,.010))
    trail=mul(trail,mul(ramp(x,.442,.054),ramp(drift,.317,.628)))
    depth=add(.321,mul(1.117,ramp(add(drift,mul(.39,texture)),.293,.706)))
    density=mul(mul(mul(heat,depth),taper),add(mul(trail,1.21),mul(mix0,1.089)))
    vol=node('ShaderNodeVolumePrincipled')
    feed(vol,'Color',(.643,.711,.827,1))
    feed(vol,'Density',mul(density,2.847));feed(vol,'Anisotropy',.337)
    feed(vol,'Emission Color',(.656,.736,.882,1))
    feed(vol,'Emission Strength',mul(density,2.192))
    feed(out,'Volume',vol.outputs[0]);tidy(tree)
    for a in [-1,1]:
        p=cube('Tire smoke   /   sidewall',(.0,.0,.0),(1,1,1),smoke,0)
        # Keep the leading lip attached to the tyre up to lift-off and
        # let the plume roll on freely as the car clears the frame.
        def centre(t,reach,rise,dx):
            return (t,(1.953+dx+.5*reach,a*(.851+.049*reach),.5*rise-.046))
        anchors=[(18.559,.14,.117,0),(18.847,.433,.245,0),(19.651,1.683,.474,0),
                 (20.536,2.52,.739,0),(21.49,3.504,.916,0),(21.868,3.723,1.016,.16),
                 (22.42,4.148,1.294,.742),(23.371,4.66,1.352,2.811)]
        animate(p,'location',[centre(*v) for v in anchors])
        animate(p,'scale',[(t,(l,(.857+a*.057+.153*l),h)) for t,l,h,_ in anchors])
        show(p,18.561,23.376)
    # Keep the counter-based casting of gold, dust and offcuts independent
    # of changes to the number of animated smoke containers.
    for _ in range(2*15*5):random.random()
    collection('08   •   Foil  /   motes and wake')
    for k in range(228):
        if k<78:
            t=R(-.48,3.58);x=R(-2.58,-.594);y=R(-1.11,1.11);z=R(.104,.418)
        elif k<178:
            t=R(11.7,16.65);x=(t-14.31)*1.01;y=R(-.913,.913);z=R(.18,.746)
        else:
            t=random.choice(pops[:9])+R(-.038,.077);x=2.39;y=R(-.053,.053);z=.41
        life=R(.357,1.013);r=R(.0033,.0121);dx=R(.08,.59) if k<178 else R(.624,1.454)
        dot=orb('Gold leaf  /  ember',(x,y,z),(r*1.4,r,r*1.2),ember,None,5,3)
        animate(dot,'location',[(t,(x,y,z)),(t+life,(x+dx,y+R(-.18,.18),z+R(.143,.792)))],'LINEAR')
        animate(dot,'scale',[(t,(.16,)*3),(t+.079,(1,)*3),(t+life,(.001,)*3)]);show(dot,t,t+life)
    # Paper lint and leaf metal catch the light in the shallow volume
    # above the two standing creases. Each scrap loses its initial upward
    # velocity to drag and tumbles while it cools.
    bits=random.Random(299)
    foil=plain('Leaf / hot edge',(.934,.336,.029,1),.76,.299,0,em=(1,.443,.043,1),strength=10.8)
    for k in range(112):
        start=bits.uniform(-.733,.627) if k<43 else bits.uniform(2.821,6.226)
        x=-2.583+bits.random()*1.932
        side=bits.choice([-1,1])
        y=(.278+bits.random()*.696)*side
        z=bits.uniform(.13,.34) if x<-1.8 else bits.uniform(.396,.632)
        height=bits.uniform(.132,.712)
        life=bits.uniform(.339,1.063)
        size=bits.uniform(.002,.0072)
        spin=bits.uniform(3.1,7.686)
        curl=mesh('Leaf / lifted flake',[(size*x,size*y,size*z) for x,y,z in [(-.31,-.81,0),(.15,-1.6,.16),(.35,.31,.22),(.19,1.41,-.1),(-.38,.93,.24)]],[(0,1,2,4),(2,3,4)],foil if k%5 else ember)
        vx=bits.uniform(.096,.332)
        trajectory=[];roll=[]
        for u in [0,.19,.486,.876,1]:
            t=start+life*u
            trajectory.append((t,(x+vx*u,y+side*.087*sin(u*2.243),z+height*(1-exp(-3.213*u))-.11*u*u)))
            roll.append((t,(u*spin,k+u*1.29,.4*k-u*3.47)))
        animate(curl,'location',trajectory)
        animate(curl,'rotation_euler',roll)
        animate(curl,'scale',[(start,(.002,)*3),(start+.107*life,(1,)*3),(start+.586*life,(.77,)*3),(start+life,(.002,)*3)])
        show(curl,start,start+life)
    # A few desk-side nests of offcuts, leaving clear oak between them.
    storm=random.Random(1442)
    for k in range(82):
        xx=R(-40.731,-4.59);yy=R(-1.623,1.701);w=R(.043,.202);r=R(.046,.189);turn=R(2.617,5.591)
        x0,y0,span=[(-6.31,1.03,1.18),(-11.72,-.987,1.146),(-17.93,.461,1.316),(-20.19,-1.13,.656),(-24.18,1.16,.728),(-32.982,.492,1.56),(-38.844,1.076,1.372)][k%7]
        x=x0+storm.uniform(-span,span)
        y=y0+storm.uniform(-.51,.57)
        # A folded corner, an S-curl, the rolled ends of two long strips,
        # a planing wedge and an open saddle. Each profile is developed by
        # integrating a tangent along the cut edge. Its printed length is
        # invariant as the curvature and width change from scrap to scrap.
        mode=(k*11+k//3)%7
        length=r*turn*(1.246 if mode==2 else .916)
        if mode==2:w*=.583
        pts=[];pat=[]
        sx=sz=0
        n=27
        for h in range(n):
            u=max(0,h-.5)/(n-1)
            ang=[turn*(u-.456),1.071*sin(tau*u-1.096),turn*(u**1.634-.332),
                 -.11+1.027*ease(.564,.634,u),.193+.492*sin(4.665*u-2.39),
                 -1.316*ease(.483,.061,u)+.349*ease(.717,.99,u),turn*.729*(u-.697)][mode]
            if h:sx+=length/(n-1)*cos(ang);sz+=length/(n-1)*sin(ang)
            u=h/(n-1)
            taper=[1,.836+.156*u,1.026-.344*u,1.12-.881*u,.237+.864*u,1-.268*u,.838][mode]
            skew=[.037,-.068,.067,.091,-.12,.099,-.041][mode]*(u-.5)
            row=[]
            for j in [-.5,.5]:
                fray=sin(46*k+h*1.511+j*1.712)*.00374+cos(k*.616+h*2.862-j)*.00163
                ycut=w*j*taper+skew+fray
                dz=.023*j*sin(ang+u*1.742)
                row.append((sx,ycut,sz+dz))
                pat.append(((u-.5)*length,ycut))
            pts.append(row)
        xc=pts[n//2][0][0];zc=min(p[2] for row in pts for p in row)
        pts=[[(px-xc,py,pz-zc+.0045) for px,py,pz in row] for row in pts]
        g=partpanel('Drafting curl',pts,edge,None,True,.004)
        g.cycles.motion_steps=3
        for lp in g.data.loops:
            along,across=pat[lp.vertex_index]
            u0,v0=[(-1.12,-1.693),(-2.425,-.684),(1.083,1.666),(-.4,-1.621),(-2.824,.538),(.051,-1.389)][k%6]
            g.data.uv_layers['Plan'].data[lp.index].uv=(.5+(u0+.861*along)/6.5,.5+(v0+.919*across)/4)
        t=21.5+next((j*.01 for j in range(351) if move_xyz(21.5+j*.01)[0]-3.738<x),3.49)
        y1=1 if y>=0 else -1
        if (x < -30 and y < 0) or k in (15,24,36,57,66,78): y=.843+abs(y)*.49;y1=1
        drag=storm.uniform(.693,1.197);lift=storm.uniform(.537,1.288)
        if abs(y)<.911:lift=max(.886,lift)
        # The pressure front carries the near bundles above the driver's
        # eyeline, a few curl along the rail below the sidepod instead.
        if k%7 in (1,3) and y1<0:
            if k%3==0:lift=.344
            else:lift=max(lift,1.675)
        if k==26:lift=1.677
        animate(g,'location',[(t-.091,(x,y,0)),(t+.237,(x-.971*drag,y+.625*y1*drag,R(1.127,1.694)*lift)),(t+.749,(x-2.594*drag,y+1.67*y1*drag,R(.711,1.345)*lift)),(t+1.214,(x-3.115*drag,y+1.93*y1*drag,.16))])
        a=R(0,tau);animate(g,'rotation_euler',[(t-.091,(0,0,a)),(t+.73,(R(-7,7),R(2,9),a+R(-6,6)))])

    # Torn curls close to the lens catch a pulse of air from the nose.
    # Solve x-drag analytically. Lift peaks over the wing, then decays with
    # the roll. The curl twists as its loose corner unloads.
    for j,(kick,side,span) in enumerate([(22.371,1,.174),(22.737,-1,.196),(23.181,1,.234),(23.416,-1,.186),(23.521,1,.283),(23.706,1,.174),(23.924,-1,.201),(24.126,1,.22),(24.361,-1,.166),(24.673,1,.26)]):
        r=.116+.038*sin(2.196*j)
        q=[-1,-.53,0,.46,1]
        plot=[]
        # The near scraps are cut from ruled margins. A tangent integral
        # prevents texture stretch as the tips open under the bow wave.
        def curled(free):
            path=[]
            xx=zz=0
            for row in range(35):
                t=max(0,row-.5)/34
                curve=[4.38*(t-.376),1.688*sin(4.486*t-1.68),3.74*(t**1.915-.225),
                       1.413*ease(.416,.489,t)-.178,4.398*(t-.627)][(j+j//5)%5]
                ang=curve*(1-free*.416)+.183*free*sin(t*4.631)
                if row:xx+=cos(ang)*4.661*r/34;zz+=sin(ang)*4.661*r/34
                path.append((xx,zz))
            shape=[]
            for h,(xx,zz) in enumerate(path):
                u=h/34
                for i,y in enumerate(q):
                    taper=[1,.421+.579*u,1-.513*u,1-.774*u,.959][(j+j//5)%5]
                    ragged=.0049*(sin(11.737*h+3.911*j)+.383*cos(1.332*h+j))*y*y
                    yy=y*span*.5*taper+.06*(u-.5)+ragged
                    shape.append((xx-path[17][0],yy,zz+.028*y*sin(4.644*u+j)*(.441+free)))
                    if not free:
                        plot.append(([-1.54,-2.211,-.295,-2.83][j%4]+(4.661*u-1.93)*r,[-1.644,-1.699,-1.164,-.955][j%4]+yy*.93,0))
            bottom=min(p[2] for p in shape)
            return [(x,y,z-bottom+.006) for x,y,z in shape]
        strip=curled(0);fan=curled(1)
        turn=mesh('Scale / lifted edge',strip,faces_grid(35,5),edge,None,True,plot)
        stock(turn,.0048)
        if j==3:turn.scale=(.583,)*3
        keymesh(turn,'Pressure pulse',fan,[(kick-.071,0),(kick+.113,.921),(kick+.246,-.176),(kick+.452,.516),(kick+.731,0)])
        p=V(move_xyz(kick))
        speed=(travel(kick+.005)-travel(kick-.005))*100
        base=p+V((-2.791,side*(1.551 if j==3 else 1.242),.0))
        keys=[];rot=[]
        for dt in [-.111,-.047,0,.048,.102,.178,.25,.33,.44,.602,.79,1.021]:
            tm=max(0,dt+.046)
            d=.761*speed*(1-exp(-4.13*tm))/4.13
            lateral=side*(.499*tm+.072*sin(tm*6.7))
            alt=(.806+.373*(side==1)+.135*cos(j*3.7))*tm*8.331*exp(1-8.331*tm)
            if side<0:alt*=(.175 if j==3 else .412)
            keys.append((kick+dt,tuple(base+V((-d,lateral,alt+.016)))))
            rot.append((kick+dt,(2.7*sin(tm*5.14)*side,8.14*tm+1.117*sin(7.226*tm),.34*j+1.133*sin(tm*4.71))))
        animate(turn,'location',keys);animate(turn,'rotation_euler',rot)
        turn.cycles.motion_steps=3
    # Let the offcuts land on the lowest point of their changing silhouette.
    # Evaluate the curl and Euler keyframes in local space. Support the
    # tumbling sheet at both edges of each exposure, with a short easing
    # window so a switch between corners does not pop the centre of mass.
    scraps=sorted((g for g in s.objects if g.name.startswith(('Drafting curl','Scale / lifted'))),key=lambda g:g.name)
    def curves(o):
        motion=o.animation_data
        return motion.action.layers[0].strips[0].channelbag(motion.action_slot).fcurves
    for ix,curl in enumerate(scraps):
        rows=curves(curl)
        axes=[next(fc for fc in rows if fc.data_path=='rotation_euler' and fc.array_index==axis) for axis in range(3)]
        parts=[next(fc for fc in rows if fc.data_path=='location' and fc.array_index==axis) for axis in range(3)]
        # Keep the loose strips on the clear side of the three steel rules.
        dx,dy={34:(0,.416),39:(0,.329),40:(0,.528),59:(-.901,0),
               83:(.517,-.571),85:(0,-.396),86:(1.057,.469),88:(0,-.898)}.get(ix,(0,0))
        for curve,delta in zip(parts,(dx,dy)):
            if not delta:continue
            for pin in curve.keyframe_points:
                pin.co[1]+=delta
                pin.handle_left[1]+=delta
                pin.handle_right[1]+=delta
            curve.update()
        xyz=np.array([v.co[:] for v in curl.data.vertices])
        sh=curl.data.shape_keys
        if sh:
            load=curves(sh)[0]
            dpos=np.array([v.co[:] for v in sh.key_blocks[1].data])-xyz
        z=parts[2]
        start=int(z.keyframe_points[0].co[0])-2
        stop=min(F(25)+2,int(z.keyframe_points[-1].co[0])+2)
        if stop<=start:continue
        fs=np.arange(start,stop+1,dtype=int)
        def floor(t):
            r=Euler(tuple(ch.evaluate(float(t)) for ch in axes)).to_matrix()
            w=(xyz+dpos*load.evaluate(float(t))) if sh else xyz
            return .00455-float(np.min(w@(np.array(r[2])*np.array(curl.scale))))
        raw=np.array([z.evaluate(float(f)) for f in fs])
        needed=np.array([floor(t) for t in np.arange(start-.5,stop+.6,.5)])
        support=np.maximum.reduce([needed[k:k+2*len(fs):2] for k in range(3)])
        if not np.any(support>raw+.0001):continue
        # Inelastic contact at the heel. No repeated bouncing on the desk.
        clear=support.copy()
        for lag in (1,2,3,4):
            clear[lag:]=np.maximum(clear[lag:],support[:-lag]-.0077*lag**2)
            clear[:-lag]=np.maximum(clear[:-lag],support[lag:]-.0077*lag**2)
        settled=np.maximum(clear,raw)
        z.keyframe_points.clear()
        z.keyframe_points.add(len(fs))
        z.keyframe_points.foreach_set('co',np.stack((fs,settled),axis=-1).astype(np.float32).ravel())
        for k in z.keyframe_points:k.interpolation='LINEAR'
        z.update()

def camera_rig():
    collection('09   •   Lens  /  motion control')
    # Seconds, look-at point, azimuth from broadside, elevation, field width,
    # focal length, f-stop, focus pull toward camera, and roll in degrees.
    shots=[
        ('01   /   Score',[
          (0,(-1.358,-.094,.288),-53.843,13.118,4.053,54,1.232,.556,-3.141),
          (1.45,(-1.546,-.096,.289),-57.229,13.235,3.648,57,1.174,.45,-2.601),
          (1.922,(-1.173,-.067,.284),-58.726,14.462,4.513,57,1.385,.501,-2.241),
          (2.45,(-.327,-.02,.273),-56.638,16.059,6.057,58,1.618,.393,-1.811),
          (2.92,(-.312,-.012,.271),-50.449,16.527,6.353,60,1.689,.337,-1.294),
          (3.2333,(-.283,-.012,.271),-46.471,17.214,6.432,61,1.732,.321,-.832)]),
        ('01B  /   Reverse fold',[
          (3.2333,(-.283,-.012,.271),-46.471,17.214,6.432,61,1.732,.321,-.832),
          (3.536,(-.283,-.015,.278),-43.443,17.573,6.456,62,1.816,.314,-.625),
          (3.93,(-.261,-.022,.286),-39.211,17.426,6.436,64,1.831,.322,-.193),
          (4.38,(-.253,-.024,.288),-34.812,17.254,6.421,65,1.797,.347,.036),
          (4.66,(-.253,-.039,.286),-32.398,17.516,6.324,66,1.748,.359,.313),
          (5.05,(-.272,-.076,.278),-30.132,18.418,6.247,67,1.651,.381,.529),
          (5.44,(-.311,-.094,.269),-29.116,19.337,6.218,68,1.587,.404,.609)]),
        ('02   /   Scroll',[
          (5.44,(-1.524,-.923,.148),-51.225,26.334,3.433,72,1.188,.313,-2.264),
          (5.79,(-1.499,-.776,.196),-49.047,24.717,3.524,67,1.347,.366,-2.096),
          (6.15,(-1.495,-.764,.262),-48.047,21.193,3.424,62,1.434,.460,-2.115),
          (6.39,(-1.565,-.792,.314),-45.498,18.73,3.101,63,1.451,.409,-2.088),
          (6.54,(-1.629,-.799,.332),-41.64,17.612,2.847,63,1.385,.342,-1.977),
          (6.8,(-1.754,-.689,.341),-34.846,15.153,2.359,65,1.283,.237,-1.245)]),
        ('02B  /   Double wishbone',[
          (6.8,(-1.707,-.432,.374),13.61,42.749,1.779,71,1.28,.17,2.071),
          (7.129,(-1.512,-.361,.393),27.091,40.71,1.944,76,1.344,.126,1.72),
          (7.409,(-1.159,-.411,.427),22.124,34.81,2.013,75,1.243,.089,1.181)]),
        ('02C  /   Cockpit',[
          (7.409,(-.118,-.101,.609),-55.316,27.1,1.909,72,1.243,.057,-1.576),
          (7.65,(-.069,-.082,.643),-50.13,29.892,1.786,74,1.249,.047,-1.823),
          (7.861,(-.017,-.069,.686),-43.711,32.716,1.721,75,1.37,.019,-1.978),
          (8.08333,(.037,-.059,.693),-37.128,34.446,1.634,76,1.466,.046,-2.216)]),
        ('02D  /   Rear axle',[
          (8.08333,(1.59,-.565,.325),22.91,18.32,2.737,66,1.141,.212,1.692),
          (8.347,(1.771,-.519,.345),34.519,19.15,2.844,67,1.074,.216,2.034),
          (8.52,(1.771,-.42,.367),44,21.6,3.083,65,1.028,.192,2.503)]),
        ('03   /   DRS',[
          (8.52,(1.314,.016,.443),28,40,4.26,58,1.21,.339,-2.65),
          (9.187,(1.281,-.042,.442),33,32.4,4.109,60,1.153,.271,-1.14),
          (9.847,(1.962,-.044,.424),49,23,2.623,68,1.317,.107,.824),
          (10.364,(2.096,-.096,.492),62,13.628,2.134,71,1.298,.089,-.54),
          (10.683,(2.202,-.124,.564),69,9.517,2.181,69,1.188,.106,-1.417)]),
        ('03B  /   Lock',[
          (10.683,(-.066,-.019,.411),-27,21.127,6.143,62,.862,.359,-.368),
          (11.23,(-.269,-.026,.403),-40,15.6,5.728,61,.764,.517,-1.17),
          (11.5,(-.286,-.018,.396),-44,15.031,5.637,61,.712,.56,-1.43)]),
        ('04   /   Gild',[
          (11.5,(-2.341,-.325,.19),-64,13,1.687,79,1.26,.164,1.941),
          (11.86,(-2.431,-.492,.161),-48,17.2,1.462,74,1.3,.063,2.247),
          (12.267,(-2.303,-.583,.183),-41,20.46,1.885,68,1.251,.13,1.26),
          (12.6667,(-1.852,-.393,.278),-44,24,2.779,58,1.097,.231,.84)]),
        ('04B  /   Bead',[
          (12.6667,(-1.826,-.811,.342),-38,9.3,1.696,69,1.171,.136,-1.55),
          (12.91,(-1.727,-.798,.329),-27,13.11,1.883,70,1.137,.181,-1.41),
          (13.29,(-1.321,-.616,.365),-15,22.426,2.137,71,1.192,.131,-2.76)]),
        ('05   /   Weave',[
          (13.29,(-.773,-.373,.396),-14,16,2.616,68,.984,.226,-1.31),
          (13.82,(-.456,-.426,.429),-24,13.17,2.078,75,1.262,.194,-2.31),
          (14.333,(-.037,-.26,.559),-21,15.442,1.761,74,1.772,.07,-1.21),
          (14.87,(.412,-.316,.494),6,12.8,2.294,68,1.163,.226,-.549),
          (15.51,(.95,-.28,.444),19,15.671,3.547,66,1.02,.217,.961)]),
        ('06   /   Vela',[
          (15.51,(.003,-.069,.367),-24,18,6.236,59,1.021,.242,-1.11),
          (17.15,(-.316,-.023,.374),-42.6,12.256,5.758,62,1.064,.568,-1.431)]),
        ('07   /   Fire',[
          (17.15,(2.237,-.099,.403),68,6.25,2.179,58,.91,.035,-1.42),
          (17.96,(2.256,-.117,.416),62,7.1,2.442,58,.95,.031,-.77),
          (18.88,(2.151,-.194,.388),51,8.9,2.924,62,.92,.051,.42)]),
        ('08   /   Rubber',[
          (18.88,(2.148,-.876,.179),15,22,1.447,69,1.829,.044,-2.123),
          (19.227,(2.179,-.831,.15),24,33.3,1.273,77,1.968,.032,-1.531),
          (19.604,(2.239,-.819,.143),37.59,31.23,1.549,71,1.803,.045,.836),
          (20.365,(2.135,-.172,.294),56.27,18.73,3.451,58,1.745,.206,1.269),
          (21.50,(1.708,-.069,.263),63,19.814,4.191,53,1.832,.351,-.31)]),
        ('09   /   Launch',[
          (21.50,(-.462,-.079,.361),-44.581,9.74,5.933,42,1.135,.445,-2.77),
          (22.31,(-.572,-.124,.35),-35.022,6.812,6.061,39,.716,.349,-1.463),
          (22.837,(-.701,-.199,.343),-40.52,8.547,5.832,39,.817,.381,-2.053),
          (23.282,(-1.374,-.696,.331),-50.747,13.127,4.926,43,1.144,.354,-3.941),
          (23.469,(-1.157,-.531,.354),-44.987,11.224,5.278,42,1.047,.427,-3.041),
          (23.881,(-.393,-.094,.411),-12.517,6.319,6.558,45,.716,.477,-1.463),
          (24.127,(-.178,-.086,.452),-1.673,3.137,6.408,48,.734,.526,-.273),
          (24.284,(-.163,-.104,.464),.814,3.447,6.409,48,.724,.53,.368),
          (24.617,(-.445,-.089,.421),-19.464,6.721,6.374,44,.712,.579,-.219),
          (25,(-.873,-.17,.358),-49.87,8.066,5.522,44,.778,.643,-2.094)])]
    if o.portrait:
        # Maintain the nose and active fold within the narrow frame.
        for n,cues in shots:
            for i,row in enumerate(cues):
                t,look,az,el,width,lens,stop,focus,roll=row
                if n[:2] in ('06','09'):az-=14
                cues[i]=(t,look,az,el,width*.91,lens,stop,focus,roll)
    for name,keys in shots:
        start,end=keys[0][0],keys[-1][0]
        camdata=bpy.data.cameras.new(name)
        cam=link(name,camdata);camdata.sensor_fit='HORIZONTAL';camdata.sensor_width=36
        camdata.clip_start=.025;camdata.clip_end=140
        camdata.dof.use_dof=True;camdata.dof.aperture_blades=9
        marker=s.timeline_markers.new(name,frame=F(start));marker.camera=cam
        if start==0:s.camera=cam
        positions=[];quats=[];lenskeys=[];stops=[];focus=[]
        cam.rotation_mode='QUATERNION'
        for f in range(F(start),F(end)+1):
            t=(f-1)/fps
            idx=min(len(keys)-2,max(0,sum(1 for k in keys if k[0]<=t)-1))
            def row(j):
                k=keys[min(len(keys)-1,max(0,j))]
                return np.array([*k[1],*k[2:]],dtype=float)
            a,b,c,d=[row(idx+j) for j in [-1,0,1,2]]
            u=clamp((t-keys[idx][0])/(keys[idx+1][0]-keys[idx][0]))
            v=.5*(2*b+(-a+c)*u+(2*a-5*b+4*c-d)*u*u+(-a+3*b-3*c+d)*u**3)
            if name.startswith(('09','01')):
                # Nonuniform monotone cubic. Keep the camera's actual
                # angular velocity continuous where the dolly changes pace.
                # A uniform spline produces a visible jolt at the short
                # approach and crushes the nose into the foreground blur.
                h=keys[idx+1][0]-keys[idx][0]
                h0=keys[idx][0]-keys[idx-1][0] if idx else h
                h2=keys[idx+2][0]-keys[idx+1][0] if idx+2<len(keys) else h
                def slope(v0,v1,h0,h1):
                    w0,w1=2*h1+h0,2*h0+h1
                    same=v0*v1>0
                    return (w0+w1)*v0*v1*same/np.where(same,w0*v1+w1*v0,1.)
                vin=slope((b-a)/h0,(c-b)/h,h0,h)
                vout=slope((c-b)/h,(d-c)/h2,h,h2)
                if idx==len(keys)-2:vout=.747*(c-b)/h
                v=b+(c-b)*u*u*(3-2*u)+h*u*(1-u)*((1-u)*vin-u*vout)
            az,el,w,lens,ap,pull,roll=v[3:]
            az,el=math.radians(az),math.radians(el)
            offset=V((sin(az)*cos(el),-cos(az)*cos(el),sin(el)))
            target=V(v[:3])+V(move_xyz(t));dist=w*lens/36
            if t>=17.25:
                j=ease(17.25,18,t)*(.0038+.0008*ease(21,21.75,t))
                target+=V((j*sin(53*t),j*cos(71*t),j*sin(92*t)))
            loc=target+offset*dist
            q=(-offset).to_track_quat('-Z','Y')@Quaternion((0,0,1),math.radians(roll))
            if quats and q.dot(quats[-1][1])<0:q.negate()
            positions.append((t,loc));quats.append((t,q));lenskeys.append((t,lens));stops.append((t,ap));focus.append((t,dist-pull))
        for obj,path,table in [(cam,'location',positions),(cam,'rotation_quaternion',quats),(camdata,'lens',lenskeys),(camdata.dof,'focus_distance',focus),(camdata.dof,'aperture_fstop',stops)]:animate(obj,path,table,'LINEAR')
def reveal():
    # Only the folded net, turned-down flaps and rolled tyre stock are visible
    # in the paper phase. The fittings appear locally under the arriving wave.
    opaque=('Front  /   element','Winglet  /  folding','Rear  /  end','Rear  /  beam','Rear  /  DRS',
            'Slick  /','Suspension  /  A-arm','Halo  /  titanium','Halo   /','Swan neck','Ground effect   /   floor',
            'Front / folded saddle')
    for ob in list(s.objects):
        if ob.type!='MESH' or ob.name.startswith(opaque):continue
        for slot in ob.material_slots:
            m=slot.material
            if m and m.name.startswith('VELA   /   '):
                new=mat.get('core_'+m.name.split('   /   ',1)[1])
                if new:
                    slot.material=new
                    if not ob.animation_data:show(ob,11.302)
def build():
    make_materials();paper();chassis();aero();running_gear();effects();reveal()
    tools_and_table();lighting();camera_rig()
    sys.path.insert(0,str(base))
    import raceway
    raceway.extend()
    # A scored edge changes its tessellation at the fold. Never interpolate
    # unmatched triangles across a shutter interval. Camera and object
    # transforms still integrate over the full exposure, including wheelspin.
    for ob in s.objects:
        if ob.type=='CURVE' or (ob.type=='MESH' and any(m.type in ('BEVEL','EDGE_SPLIT') for m in ob.modifiers) and ob.data.shape_keys):
            ob.cycles.use_deform_motion=False
    s.frame_set(1)
    print('Scene has',len(s.objects),'objects,',len(s.timeline_markers),'camera cuts')
    print('Timeline',s.frame_start,s.frame_end, 'fps',fps)
    if o.save:
        bpy.context.preferences.filepaths.save_version=0
        cwd=Path.cwd();os.chdir(base)
        # Include the final mix for timeline playback. Image renders still use
        # the active scene camera and the scene-linear compositor.
        if (base/'sound.wav').is_file():
            edit=s.sequence_editor_create()
            edit.strips.new_sound('VELA   /   48 kHz mix','sound.wav',channel=1,frame_start=1)
            s.render.use_sequencer=False;s.sync_mode='AUDIO_SYNC'
        bpy.ops.file.pack_all()
        os.chdir(cwd)
        for audio in bpy.data.sounds:
            if audio.packed_file:audio.filepath='//sound.wav'
        # The files are packed. Make even the stored unpack destinations relative.
        for image in bpy.data.images:
            if image.packed_file:
                name='//plates/'+Path(image.filepath).name
                image.filepath_raw=name
                for part in image.packed_files:part.filepath=name
        for screen in bpy.data.screens:
            for area in screen.areas:
                for space in area.spaces:
                    if space.type=='FILE_BROWSER' and space.params:
                        space.params.directory=b'//'
        bpy.ops.wm.save_as_mainfile(filepath=str(base/'final.blend'),compress=True,relative_remap=False)
if not o.reuse:build()
def render():
    dest=base/o.folder;dest.mkdir(parents=True,exist_ok=True)
    def expose(name):
        path=dest/(name+'.png');s.render.filepath=str(path)
        if path.exists() and path.stat().st_size>4096 and o.reuse:return
        s.cycles.adaptive_threshold=.014 if F(18.771)<=s.frame_current<=F(21.5) else .03
        print('EXPOSE',s.frame_current,s.camera.name,path.name,flush=True)
        # Recreate the Cycles scene after a seek or camera cut. A cross-shot
        # cache can retain a transparent layer from the previous setup.
        last=getattr(expose,'prior',None)
        s.render.use_persistent_data=(last==(s.frame_current-1,s.camera.name))
        expose.prior=(s.frame_current,s.camera.name)
        bpy.ops.render.render(write_still=True)
    if o.study:
        collection('Studies')
        s.timeline_markers.clear();s.frame_set(F(16.99));cam=link('Orthographic',bpy.data.cameras.new('Fitting'));s.camera=cam
        cam.data.type='ORTHO'
        for label,v,scale in [('side',(0,-1,0),6.08),('top',(0,0,1),6.2),('front',(-1,0,0),3.48),('quarter',(-.73,-1,.48),6.0)]:
            cam.location=V((0,0,.466))+V(v)*6;cam.rotation_euler=(-V(v)).to_track_quat('-Z','Y').to_euler()
            cam.data.ortho_scale=scale;expose(label)
    if o.times:
        for tm in map(float,o.times.split(',')):
            s.frame_set(F(tm));expose('%05.2f'%tm)
    if o.frames:
        frames=[]
        for part in o.frames.split(','):
            r=list(map(int,part.split(':')))
            frames.extend(range(r[0],r[1]+1,r[2] if len(r)==3 else 1) if len(r)>1 else r)
        for frame in frames:
            s.frame_set(frame);expose('%05d'%frame)
if o.study or o.times or o.frames:render()
