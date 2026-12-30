def stress(f):
 reset()
 if f==0:
  walk(0)
  for s in (1,-1):
   su='.L' if s==1 else '.R'
   rigid('Thigh'+su,mirror(mx(51 if s>0 else -21)@my(-6),s))
   rigid('Calf'+su,mirror(mx(-23 if s>0 else -77)@my(-9),s))
   rigid('Foot'+su,mirror(mx(-3 if s>0 else -52),s))
   rigid('Toe'+su,globalrot['Foot'+su])
   armswing(s,0,[(.42,.66,.91),(.19,-.88,.54)] if s>0 else [(.46,-.5,.85),(.18,-.87,-.45)])
   rot('Pouch' if s==1 else 'Reel',mx(51 if s>0 else 2)@my(s*9))
 elif f==1:
  hipP=loc('Hips')+V((0,51,78));move('Hips',hipP-loc('Hips'))
  rigid('Spine',mx(-13));rigid('Chest',mx(-22));rigid('Neck',mx(-10));rigid('Head',mx(2))
  for s in (1,-1):
   ikleg(s,hipP,V((85*s,-3,653)),I,I)
   armswing(s,0,[(.43,-.49,.82),(.15,-.91,.01)])
   rot('Pouch' if s==1 else 'Reel',mx(41)@my(s*8))
 elif f==2:
  for s in (1,-1):
   su='.L' if s==1 else '.R'
   rigid('Clavicle'+su,mirror(my(17),s))
   rigid('UpperArm'+su,mirror(my(116),s))
   rigid('Forearm'+su,mirror(my(136),s))
   rigid('Hand'+su,mirror(my(136),s))
 elif f==3:
  rigid('Spine',mz(19));rigid('Chest',mz(39));rigid('Neck',mz(40));rigid('Head',mz(54))
  for s in [1,-1]:
   armswing(s,0,[(.56,.44,.932),(.29,.24,.91)] if s<0 else [(.43,-.37,.93),(.23,-.47,.91)])
 elif f==4:
  rigid('Neck',mz(19));rigid('Head',mz(61)@mx(-6))
 elif f==5:
  hp(18)
 elif f==6:
  for s in ('.L','.R'):arm.pose.bones['Lid'+s].scale.y=.102
  move('Mouth',(0,-.13,2.7))
 elif f==7:
  for s in ('.L','.R'):move('Eye'+s,(.52,.03,0))
  move('Brow.L',(0,0,-1.22))
  move('Mouth',(0,-.13,1.25))
act=action('QA')
for f in range(8):
 stress(f);key(f)
 for n in ('Lid.L','Lid.R','Brow.L','Eye.L','Eye.R','Mouth'):
  for a in ('scale','location'):arm.pose.bones[n].keyframe_insert(a,frame=f,group=n)
for f in range(8):
 play('QA',f)
 if f<5:
  for y in (0,70):
   view('test%d_%d'%(f,y),(0,0,370 if f!=2 else 285),791 if f!=2 else 982,y,0,(520,800))
 if f>=6:view('express'+str(f),(0,0,72),94,0,0,(580,580))
 if f==5:
  for y in (0,80,-45):
   view('fist'+str(y),(163,-15,335),72,y,0,(580,580))
bpy.ops.export_scene.gltf(filepath=os.path.abspath('stress.glb'),export_format='GLB',export_animations=True,export_animation_mode='ACTIONS',export_force_sampling=True,export_frame_range=False,export_anim_slide_to_zero=True,export_optimize_animation_size=True,export_optimize_animation_keep_anim_armature=False,export_rest_position_armature=True,export_current_frame=False,export_leaf_bone=False)
play('QA',1)
view('laceflex',(92,-18,683),169,80,0,(512,512))
play('QA',3)
view('thumbgear',(-92,0,342),160,-68,3,(514,514))
play('QA',0)
view('satchel',(64,-3,345),191,48,0,(514,514))
view('elbow',(90,0,231),169,64,1,(514,514))
play('QA',1)
view('napecheck',(0,20,178),150,-120,8,(514,514))
