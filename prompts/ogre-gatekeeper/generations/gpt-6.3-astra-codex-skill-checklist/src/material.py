uvdata=pickle.load(open('art/uv.bin','rb'))
coords=np.array([(u,1-v) for f in uvdata for u,v in f[::-1]],dtype='f').ravel()
uv=mesh.uv_layers.new(name='Pigment')
uv.data.foreach_set('uv',coords)
mat=bpy.data.materials.new('Gatewarden  |  Iron, oxhide and madder')
mat.use_nodes=True;mat.use_backface_culling=False
nodes=mat.node_tree.nodes;link=mat.node_tree.links.new
bs=nodes.get('Principled BSDF')
bs.location=(140,180)
nodes.get('Material Output').location=(520,160)
def node(kind,x,y,name):
    no=nodes.new(kind);no.location=x,y;no.label=name
    return no
def tex(k,h,name,color=False):
    no=node('ShaderNodeTexImage',-780,h,name)
    no.image=bpy.data.images.load(os.path.abspath('art/'+k+('.jpg' if k=='color' else '.png')))
    if not color:no.image.colorspace_settings.name='Non-Color'
    no.image.pack()
    return no
base=tex('color',460,'Paint and patina',True);orm=tex('orm',150,'R • Occlusion   G • Roughness   B • Metal');normal=tex('normal',-170,'Engraving and skin relief')
link(base.outputs[0],bs.inputs['Base Color'])
nm=node('ShaderNodeNormalMap',-255,-270,'OpenGL');nm.inputs['Strength'].default_value=.76
link(normal.outputs[0],nm.inputs['Color']);link(nm.outputs[0],bs.inputs['Normal'])
split=node('ShaderNodeSeparateColor',-410,80,'Surface channels')
link(orm.outputs[0],split.inputs[0]);link(split.outputs[1],bs.inputs['Roughness']);link(split.outputs[2],bs.inputs['Metallic'])
g=bpy.data.node_groups.new('glTF Material Output','ShaderNodeTree')
g.interface.new_socket(name='Occlusion',in_out='INPUT',socket_type='NodeSocketFloat')
gi=node('ShaderNodeGroup',-113,426,'Baked occlusion for glTF')
gi.node_tree=g;link(split.outputs[0],gi.inputs[0])
mesh.materials.append(mat)

