"""Check both hands, arm clearance and the portrait crop across every delivered frame."""
import sys,json
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
import bpy,numpy as np
from mathutils.bvhtree import BVHTree
from audit import active_arm,meshes,coords
from actions import activate

args=sys.argv[sys.argv.index('--')+1:]
asset,report=args[:2]
stride=1 if '--all-soft' in args[2:] else 12
extended='--soft' in args[2:] or stride==1
extras=('Ponytail','Remiges','Scapulars','Leading crest','Greater coverts','Median coverts','Lesser coverts','Alula')
path=Path(asset).resolve()
if path.suffix.lower()=='.glb':
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(path))
else:
    bpy.ops.wm.open_mainfile(filepath=str(path))
scene=bpy.context.scene
arm=active_arm();objs=meshes()
skin=next(o for o in objs if 'seamless' in o.name)
cloth=next(o for o in objs if 'Draped wrap' in o.name)
nails=[o for o in objs if 'almond nails' in o.name]
stem=('UpperArm.','Forearm.','ElbowHalf.','ArmTurn','Hand.','WristHalf.','Thumb','Index','Middle','Ring','Little')
core=('Waist','Pelvis','Spine','Chest','Neck','Thigh.')
armset={side:set() for side in 'LR'}
bodyset=set()
for v in skin.data.vertices:
    g=skin.vertex_groups[max(v.groups,key=lambda x:x.weight).group].name
    if g.startswith(core): bodyset.add(v.index)
    if g.startswith(stem) and g[-1] in 'LR':
        if g.startswith('UpperArm.') and (v.co-arm.data.bones[g].head_local).length<.065: continue
        armset[g[-1]].add(v.index)
def faces(mesh,whitelist=None):
    return [f.vertices[:] for f in mesh.data.polygons if whitelist is None or all(i in whitelist for i in f.vertices)]
armfaces={side:faces(skin,ids) for side,ids in armset.items()}
bodyfaces=faces(skin,bodyset);fabric=faces(cloth)
other_faces={ob.name:faces(ob) for ob in objs if extended and ob.name.startswith(extras)}
def tree(points,faces):
    return BVHTree.FromPolygons(points,faces)
result={}
for prefix,frames in [('02',[1]),('03',[1]),('01',range(1,98))]:
    a=next(k for k in bpy.data.actions if k.name.startswith(prefix))
    events=[];near=100.;when=0;secondary=[];strands=[];sampled=0
    for f in frames:
        activate(arm,a,int(round(a.frame_range[0]))+f-1)
        points=coords(skin)
        handpts=np.vstack([points[list(ids)] for ids in armset.values()]+[coords(o) for o in nails])
        center=-.008 if prefix=='03' else .017
        width=(1.46 if prefix=='03' else 1.44)*9/16
        yaw=np.radians(179. if prefix=='03' else 0.)
        horizontal=(handpts[:,0]-center)*np.cos(yaw)+handpts[:,1]*np.sin(yaw)
        dx=width*.5-np.max(np.abs(horizontal))
        if dx<near: near=dx;when=f
        p=points.tolist()
        body=tree(p,bodyfaces)
        wrap=tree(coords(cloth).tolist(),fabric)
        obstacles={}
        if extended and (prefix!='01' or (f-1)%stride==0):
            sampled+=1
            for ob in objs:
                if ob.name in other_faces:
                    obstacles[ob.name]=tree(coords(ob).tolist(),other_faces[ob.name])
        for name,ponytail in obstacles.items():
            if not name.startswith('Ponytail'): continue
            others=[(n,tr) for n,tr in obstacles.items() if not n.startswith('Ponytail')]
            for label,tr in others+[('torso',body),('wrap',wrap)]:
                count=len(ponytail.overlap(tr))
                if count: strands.append(dict(frame=int(f),strand=name,against=label,pairs=count))
        for side in 'LR':
            fore=tree(p,armfaces[side])
            for name,other in obstacles.items():
                pairs=fore.overlap(other)
                if pairs:
                    ids=[j for i,_ in pairs for j in armfaces[side][i]]
                    focus=points[ids].mean(axis=0)
                    secondary.append(dict(frame=int(f),side=side,against=name,pairs=len(pairs),
                          center_mm=np.round(focus.astype(float)*1000,1).tolist()))
            for name,other in [('torso',body),('wrap',wrap)]:
                pairs=fore.overlap(other)
                if pairs:
                    ids=[j for i,_ in pairs for j in armfaces[side][i]]
                    focus=points[ids].mean(axis=0)
                    origin=arm.pose.bones['UpperArm.'+side].head
                    span=np.linalg.norm(np.asarray(origin)-focus)
                    events.append(dict(frame=int(f),side=side,against=name,pairs=len(pairs),
                           center_mm=np.round(focus.astype(float)*1000,1).tolist(),from_shoulder_mm=round(float(span)*1000,1)))
    result[prefix]=dict(frames=len(frames),minimum_horizontal_margin_mm=round(1000*float(near),3),
                        nearest_frame=when,intersections=events,extra_samples=sampled,hair_and_feathers=secondary,ponytail_to_body_or_wings=strands)
    if extended: print('Ponytail',prefix,sampled,len(strands),strands[:3],flush=True)
    if extended: print('Hair and feathers',prefix,sampled,len(secondary),secondary[:3],flush=True)
    print(prefix,'frames',len(frames),'margin mm',round(near*1000,3),'intersections',len(events),events[:4],flush=True)
Path(report).parent.mkdir(parents=True,exist_ok=True)
Path(report).write_text(json.dumps(result,indent=2)+'\n',encoding='utf8')
