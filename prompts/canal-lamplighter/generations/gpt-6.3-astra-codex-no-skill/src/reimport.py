import bpy,os,sys
os.chdir('/path/to/build')
args=sys.argv[sys.argv.index('--')+1:]
src='final/' if 'deliver' in args else 'checks/'
exec(compile(open('geom.py').read().split('tex=bpy.data.images')[0],'geom.py','exec'))
bpy.ops.import_scene.gltf(filepath=os.path.abspath(src+'lamp.glb'),disable_bone_shape=True)
rig=next(o for o in sc.objects if o.type=='ARMATURE')
obs=[o for o in sc.objects if o.type=='MESH']
print('Actual meshes',[(m.name,len(m.data.vertices),len(m.data.polygons)) for m in obs])
print('Bones',len(rig.data.bones),'animation',[(a.name,tuple(a.frame_range)) for a in bpy.data.actions])
print('NLA',[(tr.name,tr.mute) for tr in rig.animation_data.nla_tracks])
for tr in rig.animation_data.nla_tracks:tr.mute=True
hands=next(a for a in bpy.data.actions if 'Hands' in a.name);walk=next(a for a in bpy.data.actions if 'Walk' in a.name)
def show(act,f):
    rig.animation_data.action=act
    if act:rig.animation_data.action_slot=act.slots[0]
    for b in rig.pose.bones:b.matrix_basis=Matrix.Identity(4)
    sc.frame_set(f)
    C.view_layer.update()
show(None,0)
exec(compile(open('studio.py').read().split("if 'head' in args:")[0],"studio.py","exec"))
if 'rest' in args:
    for i,a in enumerate([0,90,180,-34]):
        snap('import'+str(i),(0,0,402),820,a,0 if i!=3 else 4,(500,885),3.9 if i==3 else 0)
    snap('beauty',(0,-8,114),258,0,0,(670,720))
    snap('above',(0,2,290),479,0,90,(600,600))
if 'motion' in args:
    for f in [0,6,12,18]:
        show(walk,f);snap('walk'+str(f),(0,0,401),850,{-1:1,0:146,6:-86,12:-24,18:47}[f],6,(500,840),4)
    for f in [0,16,20,40,60]:
        show(hands,f);snap('gesture'+str(f),(178,-14,383),98,0,0,(512,512))
    show(hands,20);snap('knuckles',(178,-20,383),84,61,4,(525,525))
if 'refit' in args:
    snap('sole',(0,-12,712),187,90,0,(510,595))
    for f,a in [(6,-93),(0,31),(16,174)]:
        show(walk,f);snap('refit'+str(f),(0,0,408),861,a,1,(446,806))
    for f,a in [(0,0),(20,-32),(60,180)]:
        show(hands,f);snap('cuticle'+str(f),(178,-14,383),103,a,1,(510,510))
