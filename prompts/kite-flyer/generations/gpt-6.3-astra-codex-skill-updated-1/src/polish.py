# Final surface polish
p='build.py';s=open(p).read()
s=s.replace(' return m\nmats=',' nt.nodes.active=tex\n return m\nmats=')
s=s.replace("sc.world=bpy.data.worlds.new('Studio');sc.world.color=(.42,.42,.42)","""sc.world=bpy.data.worlds.new('Studio');sc.world.color=(.72,.70,.68)
sc.render.film_transparent=False
cam=place(bpy.data.objects.new('Portrait camera',bpy.data.cameras.new('Ortho')))
cam.data.type='ORTHO';cam.data.ortho_scale=2.08
cam.rotation_mode='QUATERNION';cam.rotation_quaternion=rz(18)@rx(86)
cam.location=V((0,0,.928))+cam.rotation_quaternion@V((0,0,4))
cam.hide_set(True);sc.camera=cam
sc.render.resolution_x=760;sc.render.resolution_y=1120
sc.world.color=(.7,.685,.665)""")
s=s.replace("sc.frame_start=1;sc.frame_end=25","sc.frame_start=1;sc.frame_end=24")
s=s.replace("walk=action('Walk')","walk=action('Walk')")
s=s.replace('sc.render.fps=24;','sc.render.fps=24;')
open(p,'w').write(s)
p='face.py';s=open(p).read().replace("patch([(.1,270,311),(1.6,296,316),(2.2,307,313)],'ac6142',.44)","""ridge=[]
 for v in [271,276,284,292,296,300,305,309,312,315]:
  a=1-(abs(v-302)/32)**2
  ridge.append([pt(.55,v,.22),pt(.56+1.45*a,v,.23)])
 grid(ridge,'Head','a05b40',loop=False)""")
open(p,'w').write(s)
