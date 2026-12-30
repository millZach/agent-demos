N,rect=pickle.load(open('atlas.bin','rb'))
uvs=mesh.uv_layers.new(name='Pigment')
a=[]
for c,f,uv in F:
 x,y,w,h=rect[c]
 for u,v in uv:a.extend([(x+.5+(w-1)*u)/N,1-(y+.5+(h-1)*v)/N])
uvs.data.foreach_set('uv',np.asarray(a,dtype='f'))
m=bpy.data.materials.new('Reedmaw | wet hide & old horn')
mesh.materials.append(m);m.use_backface_culling=True;m.use_nodes=True
nodes=m.node_tree.nodes;nodes.clear()
def node(kind,x,y):
 n=nodes.new(kind);n.location=x,y;return n
def tex(name,x,y,non=False):
 im=bpy.data.images.load(os.path.abspath(name+'.png'));im.name=name
 if non:im.colorspace_settings.name='Non-Color'
 im.pack();n=node('ShaderNodeTexImage',x,y);n.image=im;n.label=name;return n
def connect(a,at,b,bt):m.node_tree.links.new(a.outputs[at],b.inputs[bt])
out=node('ShaderNodeOutputMaterial',600,120)
bs=node('ShaderNodeBsdfPrincipled',240,120)
bs.inputs['Specular IOR Level'].default_value=.3
connect(bs,0,out,0)
albedo=tex('Reedmaw_Color',-590,340);connect(albedo,0,bs,'Base Color')
nor=tex('Reedmaw_Normal',-590,-300,True)
nm=node('ShaderNodeNormalMap',-185,-340);nm.inputs[0].default_value=1.0
connect(nor,0,nm,'Color');connect(nm,0,bs,'Normal')
orm=tex('Reedmaw_ORM',-590,30,True)
sep=node('ShaderNodeSeparateColor',-204,6)
connect(orm,0,sep,0);connect(sep,1,bs,'Roughness');connect(sep,2,bs,'Metallic')
g=bpy.data.node_groups.new('glTF Material Output','ShaderNodeTree')
g.interface.new_socket(name='Occlusion',in_out='INPUT',socket_type='NodeSocketFloat')
g.nodes.new('NodeGroupInput')
ao=node('ShaderNodeGroup',18,63);ao.node_tree=g;connect(sep,0,ao,0)
eyes=tex('Eyes',-590,-606)
connect(eyes,0,bs,'Emission Color');bs.inputs['Emission Strength'].default_value=.46
nodes.active=albedo
