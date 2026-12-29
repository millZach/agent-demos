exec(open('fit.py').read().split("edit('anatomy'")[0])
edit('forms',(' if rev:fq=fq[:,::-1]',' if rev:fq=fq[:,::-1]\n quads=len(fq) if mat not in ("kilt","ear","beard") else 0'),('part=SimpleNamespace(name=name','part=SimpleNamespace(quads=quads,name=name'))
edit('rig',('motion_mats=A([motion','''assert np.all(good)
 merge=np.concatenate([np.arange(len(a.faces))<2*a.quads for a in parts])
 motion_mats=A([motion'''),('motion=motion_mats,mat=mat[good]','motion=motion_mats,mat=mat[good],merge=merge'))
edit('build_ogre',(' mesh.from_pydata(p.tolist(),[],f.tolist())',''' # Keep the authored cross-sections as editable quad loops in the working file.
 source=data['mat'];merge=data['merge']
 polygons=[];loops=[];ids=[]
 k=0
 while k<len(f):
  ids.append(int(source[k]))
  if merge[k]:
   assert f[k,2]==f[k+1,2] and f[k,0]==f[k+1,1]
   polygons.append([int(f[k,2]),int(f[k+1,0]),int(f[k,0]),int(f[k,1])])
   loops.extend((uv[k,2],uv[k+1,0],uv[k,0],uv[k,1]))
   k+=2
  else:
   polygons.append(f[k].tolist());loops.extend(uv[k])
   k+=1
 mesh.from_pydata(p.tolist(),[],polygons)
 print('Editable quads',np.count_nonzero(merge)//2)'''),
 ('np.ones(len(f),dtype=bool)','np.ones(len(polygons),dtype=bool)'),
 ('np.ascontiguousarray(uv,dtype=np.float32)','np.ascontiguousarray(loops,dtype=np.float32)'),
 (' mesh.materials.append(surface())',''' # face-set numbers for isolation in sculpt mode
 patches=mesh.attributes.new('.sculpt_face_set','INT','FACE')
 patches.data.foreach_set('value',np.asarray(ids,dtype=np.int32)+1)
 mesh.materials.append(surface())'''),
 ('arm.show_in_front=False','arm.show_in_front=True'),
 ('arm.select_set(False)\nbpy.context.view_layer.objects.active=arm','arm.select_set(True)\nbpy.context.view_layer.objects.active=arm'))
