f='head.py';s=open(f).read().replace('-.47*j*sm(i,8,5)','-.48*j*max(.048,sm(i,8,5))')
s=s.replace("U.append((u,min(419,pt(d))))","U.append((u,min(419,max(101,pt(d)))))")
s=s.replace("18,-3,90","18,-3,90")
open(f,'w').write(s)
f='lower.py';s=open(f).read().replace("""  g.block(A([53,u*15-1,302]),(back(1),-right(1),dz(1)),(7,12,30),2,'bag','bark')""","""  g.block(A([54,u*15-1,302]),(back(1),-right(1),dz(1)),(7,19,30),2,'bag','bark')
  g.block(A([46.5,u*27-1,302]),(right(1),back(1),dz(1)),(7,8,27),1.75,'hide','belt')
  g.tube([(46.5,u*30.5-1,294),(46.5,u*32.-1,294)],1.4,'brass',6)""")
# lift pocket edges from the cloth
s=s.replace('(35,-10),(37,-17),(38,-22)','(36,-10),(38,-16),(40,-21)').replace('(18,6),(22,2),(26,-4),(28,-10),(29,-16),(29.6,-21)','(18,6),(22,2),(26,-4),(29,-10),(31,-16),(32,-22)')
s=s.replace('g=Geo(\'09   Parachute trousers\',\'Pelvis\',.73)','g=Geo(\'09   Parachute trousers\',\'Pelvis\',.75)')
open(f,'w').write(s)
f='core.py';s=open(f).read().replace("export_rest_position_armature=True","export_rest_position_armature=True,export_anim_slide_to_zero=True");open(f,'w').write(s)
f='make.py';s=open(f).read().replace('export(save=True)',"""if 'delivery' in sys.argv:
 from delivery import deliver
 deliver(arm,'final/kite' if 'final' in sys.argv else 'test/candidate')
else:export(save=True)""")
open(f,'w').write(s)
