p='motion.py';s=open(p).read().replace('x=s*(23+3*sin(t*pi/24)**2)','x=s*(29+3.4*sin(pi*sm(t,13,24))**2)').replace('22 if pitch<0 else -68','30.5 if pitch<0 else -81')
s=s.replace("new.z+=swing[t]*S","""# solve the contact height against the render mesh, including its ink
 path=soles[s]
 low=(path @ np.array(q.to_matrix())[2]).min()
 new.z=S*swing[t]-low""")
s=s.replace(" a=begin(arm,'Walk')",""" global soles
 soles={}
 shoe=next(m for m in bpy.context.scene.objects if m.name.startswith('14 '))
 for s,suf in sides:
  soles[s]=np.array([np.array(v.co-world((s*99,8,690))) for v in shoe.data.vertices if v.co.x*s>0 and v.co.z<.049])
 a=begin(arm,'Walk')""")
s=s.replace("  shift('Pelvis',vector([9*sin(t-.17),1.8*sin(2*t),16.8+8.7*cos(2*t-.82)])*S)","""  dx=9*sin(t-.22);dy=1.5*sin(2*t)
  drop=-999
  for side,suffix in sides:
   f=(i if side==1 else i+12)%24
   target=step(side,f)[0]
   hip=offset['Pelvis']+Q['Pelvis']@(P['Thigh'+suffix].bone.head_local-P['Pelvis'].bone.head_local)+vector((dx,dy,0))*S
   a1=P['Thigh'+suffix].length;a2=P['Shin'+suffix].length
   delta=target-hip
   bend=[10,15,20,23,22,19,16,12,10,10,11,11,12,14,12,9]+[8]*8
   req=(-delta.z-sqrt(max(.0001,a1*a1+a2*a2+2*a1*a2*cos(radians(bend[f]))-delta.x**2-delta.y**2)))/S
   drop=max(drop,req)
  print('drop',i,round(drop,3))
  shift('Pelvis',vector([dx,dy,drop])*S)""")
s=s.replace("rx(2.6*cos(2*t-1.2))","rx(-1.3+1.35*cos(2*t-1.2))")
s=s.replace("setQ('Satchel'", "setQ('Satchel'").replace("rx(-4*cs)@ry(2.2*cos(2*t-.86)+2.)","rx(3.3*cs)@ry(1.35*cos(2*t-.86)+1.4)").replace("rx(-7*cs-3)@ry(-4+3*sin(2*t-.2))","rx(-7*cs-3)@ry(-5+2*sin(2*t-.2))")
s=s.replace("   a0=aim","   flare=(.5+.5*cos(2*t-.71-pi))**1.55 if s<0 else 0\n   a0=aim").replace(".335+.075*passing",".32+.095*passing+.11*flare").replace(".174+.115*passing",".173+.103*passing+.231*flare").replace("s*37)","s*54)").replace("s*.074,-.27","s*(.074+.13*flare),-.27").replace('s*76)','s*83)')
s=s.replace("   for s,suf in sides:\n    hands.pose(arm,suf[-1],n,1,frame=f)","""   rigframe(arm)
   for s,suf in sides:
    hands.pose(arm,suf[-1],n,1)
   insert(arm,f,True)""")
s=s.replace("  setq('Pelvis',rx(9 if i==1 else 0))","  setq('Pelvis',rx(9 if i==1 else 0))\n  shift('Pelvis',vector([0,0,0]))")
s=s.replace('  if i==1:shift', '  if i==1:shift')
open(p,'w').write(s)
p='core.py';s=open(p).read().replace("export_optimize_animation_keep_anim_armature=False","export_optimize_animation_keep_anim_armature=True")
open(p,'w').write(s)
p='lower.py';s=open(p).read().replace('c-a*19,c-a*21','c-a*15,c-a*17').replace('c-a*20,c-a*21.4','c-a*16,c-a*17.4')
open(p,'w').write(s)
