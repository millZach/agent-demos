import os,sys,bpy
os.chdir('/path/to/build')
sys.dont_write_bytecode=True
sys.path.insert(0,os.getcwd())
sys.path.append('~/.agents/skills/blender-game-assets/hands')
def load(name):exec(compile(open(name+'.py').read(),name+'.py','exec'),globals())
load('studio')
args=sys.argv[sys.argv.index('--')+1:]
def camera(x,y,d,W,H,ang=0,elev=0,pix=720,path='view',samples=3):
 sc.render.engine='CYCLES';sc.cycles.samples=samples;sc.cycles.use_denoising=False
 sc.cycles.max_bounces=1;sc.cycles.transparent_max_bounces=32
 sc.render.film_transparent=False
 if not sc.world:sc.world=D.worlds.new('Pearl')
 sc.world.node_tree.nodes.get('Background').inputs[0].default_value=(.77,.76,.755,1);sc.world.color=(.76,.75,.745);sc.view_settings.view_transform='Standard';sc.view_settings.look='None'
 sc.render.image_settings.file_format='PNG';sc.render.image_settings.color_mode='RGB'
 sc.render.resolution_x=round(pix*W/H);sc.render.resolution_y=pix;sc.render.resolution_percentage=100
 a=radians(ang);b=radians(elev)
 off=Vector((sin(a)*cos(b),-cos(a)*cos(b),sin(b)))*8
 ca=D.cameras.new(path);ca.type='ORTHO';ca.ortho_scale=max(W,H)*S
 ob=D.objects.new(path,ca);sc.collection.objects.link(ob);sc.camera=ob;ob.location=Vector(world((x,y,d)))+off;ob.rotation_euler=(-off).to_track_quat('-Z','Y').to_euler()
 sc.render.filepath=os.path.abspath('check/'+path+'.png')
 bpy.ops.render.render(write_still=True)
 bpy.data.objects.remove(ob,do_unlink=True)
def pictures(cam):
 for k in cam:
  camera(*shots[k],path=k)
shots={'face':(0,0,77,132,142,0,0,790),'side':(0,0,77,132,142,-90,0,790),'head':(0,0,77,132,142,47,7,790),'top':(0,0,70,160,160,0,90,600),'rear':(0,0,77,132,142,180,0,700),
 'bust':(0,0,101,174,202,0,0,810),'front':(0,0,380,514,774,0,0,1060),'left':(0,0,380,300,774,-90,0,1060),'back':(0,0,380,514,774,180,0,1060),'angle':(0,0,374,474,778,35,7,1060)}
shots.update(righthead=(0,0,77,132,142,90,0,650), bod=(0,0,213,500,441,0,0,930),bside=(0,0,220,245,460,-90,0,860),bback=(0,0,213,500,441,180,0,880), mid=(0,0,207,375,344,38,8,810))
shots.update(lhand=(179,-18,333,160,210,0,0,770),rhand=(-179,-18,333,160,210,180,0,770),sneck=(0,0,123,150,145,75,4,670))
shots.update(boots=(0,-12,681,318,157,20,8,620), low=(0,0,522,304,490,0,0,920),lowback=(0,0,522,304,490,180,0,920),lowside=(0,0,522,235,490,-90,0,920))
shots.update(gear=(0,0,295,258,245,0,0,830),tool=(0,0,338,228,188,-34,6,690),pouch=(0,0,326,252,170,57,12,700),rope=(0,0,261,260,320,180,0,820),susp=(0,0,195,271,215,0,0,740))
shots.update(rside=(0,0,380,300,774,90,0,1060),topgear=(0,0,175,220,220,164,54,700))
shots.update(toolrear=(0,0,334,232,214,-126,1,710),toolsid=(0,0,334,188,214,-90,1,710),toolhigh=(0,0,310,255,232,-44,44,740),toolside=(0,0,334,233,226,-61,2,705),should=(0,0,165,246,146,164,56,578))
load('head')
if os.path.exists('body.py'):load('body')
else:bone('Head',(0,0,97),(0,0,43))
load('jaw');face();group('01  •  Portrait');bridgejaw()
if os.path.exists('hair.py'):
 load('hair');hair();goggles()
load('detailhand');load('rest');load('collar');body()
if os.path.exists('lower.py'):load('lower');lower()
if os.path.exists('kit.py'):load('kit');kit()
arm=skeleton()
finalize(arm)
if os.path.exists('moves.py'):load('moves');moves()
if 'fit' in args:load('fit')
if 'contact' in args:load('contact')
if 'stress' in args:arm.data.pose_position='POSE';load('stress');stress()
if 'save' in args:load('save')
pictures([a for a in args if a in shots])

