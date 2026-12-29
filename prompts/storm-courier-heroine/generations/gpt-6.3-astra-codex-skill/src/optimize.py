exec(open('modify.py').read().split("edit('gear")[0])
edit('anatomy.py',('face_rows,48,','face_rows,np.r_[np.arange(0,12,2),np.arange(12,36),np.arange(36,49,2)]/48,'),('24,22,knits','22,(V([155.8,158,169,174,179,188,204,225,244,266,283,298,307,317,324,330,347,360,367])-155.8)/(367-155.8),knits'),('simple(skin),7,7,','simple(skin),7,6,'),("simple('322f38',ends=.14),8,3","simple('322f38',ends=.14),7,2"))
edit('head.py',("],28,15,simple('172e30')","],22,12,simple('172e30')"),
 ("lock('Nape feather',pts,nv=nv","lock('Nape feather',pts,nv=nv if radd else 11,nu=8 if radd else 7"))
edit('costume.py',("surface(name,fn,nu,2,c,(295,45),cyclic=False)","surface(name,fn,nu,1,c,(295,45),cyclic=False,flip=True)"),
 ("surface('Facing',fn,2,15","surface('Facing',fn,1,20 if fun is shell else 4"),
 ("return p*(1-V(offset)*t[...,None])","return p*(1-V(offset)*t[...,None]) if bottom else p*mix(V([1,1,1]),V([.94,.94,1]),t[...,None])+arr(0,0,.8*t)"),
 ("surface('Collar lining',inside,32,6","surface('Collar lining',inside,32,10"),
 ("surface('Hood placket',f,1,10,simple(gold),(20,60),cyclic=False)","surface('Hood placket',f,1,10,simple(gold),(20,60),cyclic=False)"),
 ("def hoodfall(p,t,u,v):","""def collar_bottom(u,v):
 return mix(collar(u,np.ones_like(u)),inside(1-u,np.ones_like(u)),v[...,None])
surface('Undercollar',collar_bottom,32,1,simple('ad7014'),(145,15),cyclic=False)
def hoodfall(p,t,u,v):"""))
edit('gear.py',("20,16,boottex","18,15,boottex"),("18,7,satcheltex","18,6,satcheltex"))
edit('trail.py',("7,10,(42,93)","6,8,(42,93)"),("10,12,(86,128)","8,11,(86,128)"),('bronze,7,3','bronze,6,3'))
edit('stylize.py',('dec.ratio=.435','dec.ratio=.425'),(' bm.normal_update()',' bmesh.ops.delete(bm,geom=[v for v in bm.verts if not v.link_faces],context="VERTS")\n bm.normal_update()'),("'Cheeks':.49","'Cheeks':.53"),("'Ear':.4","'Ear':.48"),("'Cargos':.92","'Cargos':1.1"),("'Windbreaker':.83","'Windbreaker':.98"),("'Boot':.8","'Boot':.97"))
