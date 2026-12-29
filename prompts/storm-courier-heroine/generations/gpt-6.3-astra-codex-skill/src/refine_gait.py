exec(open('modify.py').read().split("edit('gear")[0])
edit('rig.py',('down=15+5.8*cos(2*A-1.19)','down=12.7+8.75*cos(2*A-.85)'),
 ('q(5+1.8*cos(A*2-.6*i),1.8*sin(A-.43*i)+.6*i,4.4*cos(A-.45))','q(1.5+1.4*cos(A*2-.6*i)+i*.44,1.6*sin(A-.43*i)+.64*i,4.8*cos(A-.21*i))'),
 ('swing=4.5+21.2*armcos','swing=4.1+17.35*armcos'),
 ('bring=12 if s==1 else 7.5','''clearance=math.exp(-((armcos-.27)/.74)**4)
  bring=(10.2-3.45*clearance if s==1 else 6.2-8.9*clearance)'''),
 ('elbow=swing-13-6.2*(1-armcos)','elbow=swing-11.5-3.5*(1-armcos)'),
 ("put('Forearm'+a,q(elbow,s*(bring+3),s*6))","put('Forearm'+a,q(elbow,s*(bring+2),s*1.6))"),
 ('handr=q(elbow+4,s*(bring+3.7),s*(29+4*armcos))','''handr=q(elbow+7,s*(bring+8.2),s*1.5) @ Quaternion(Vector((s*.34,-.065,-1)).normalized(),radians(s*(58+4*armcos)))'''),
 ('bend=-11-2*(3-j) if j<4 else -7','bend=-14-2.5*(3-j) if j<4 else -8'),
 ('(36,14,128),(38,-16,161),(39,-41,196)','(36,14,128),(38,-34,161),(39,-43,196)'),
 ('Y=-130+500*phase','Y=-133+500*phase'),
 ('(39+3.8*ease','(41+5.3*ease'),
 ('(0,-10),(.125,0)','(0,-10),(.105,0)'),
 ('H+.75','H+.12'))
edit('head.py',('[34,22],[37,17],[38,7],[37,-16],[39,-35],[40,-47],[43,-55],[45,-56],[45,-57]','[34,22],[37,16],[38,-2],[37,-35],[39,-42],[40,-47],[43,-54],[45,-56],[45,-57]'))
edit('anatomy.py',('   x-=depth*sn(t)*val','   val*=smooth(418,438,z)\n   x-=depth*sn(t)*val'))
edit('core.py',('lat=(v-.5)*(pi-.035)','lat=(v-.5)*pi'),('  return self.surface(name,fun,nu,nv,c,tex,w,caps=True,**kwargs)','  return self.surface(name,fun,nu,nv,c,tex,w,caps=False,**kwargs)'))
edit('stylize.py',(' bm.to_mesh(o.data)',' bmesh.ops.delete(bm,geom=[v for v in bm.verts if not v.link_faces],context="VERTS")\n bm.to_mesh(o.data)'),(' dec=obj.modifiers.new',' dec=obj.modifiers.new'),('dec.ratio=.53','dec.ratio=.435'),(" print('Ink final'"," me.polygons.foreach_set('use_smooth',[True]*len(me.polygons))\n print('Ink final'"))
edit('motion_test.py',('a=xyz[:len(xyz)//2];b=xyz[len(xyz)//2:]','a=xyz[xyz[:,0]>0];b=xyz[xyz[:,0]<0]'))
edit('delivery.py',("bpy.ops.export_scene.gltf(filepath=","print('glTF properties',list(bpy.ops.export_scene.gltf.get_rna_type().properties.keys()))\nbpy.ops.export_scene.gltf(filepath="),('export_animations=True,','export_animations=True,export_anim_slide_to_zero=True,'))
