with open('work/uv.pkl','rb') as fp:uvset=pickle.load(fp)
uv_dict={id(shape):uvset[i] for i,shape in enumerate(shapes)}
def uvs_for(g):return uv_dict[id(g)]
def select_mat(g):
 return mats['iris'] if g['mat'] in ('eye','white') else mats['hide']
def texture(m,name,col,loc):
 im=bpy.data.images.load(os.path.abspath('work/'+name+'.png'),check_existing=True)
 if not col:im.colorspace_settings.name='Non-Color'
 if not im.packed_file:im.pack()
 t=m.node_tree.nodes.new('ShaderNodeTexImage');t.image=im;t.location=loc
 return t.outputs['Color']
hide=mats['hide']=mat('Fen • painted hide','716348')
n=hide.node_tree.nodes
link=hide.node_tree.links.new
p=n.get('Principled BSDF')
p.location=(170,160)
n.get('Material Output').location=(510,100)
link(texture(hide,'Bog_Paint',True,(-520,405)),p.inputs['Base Color'])
link(texture(hide,'Bog_Sheen',False,(-520,70)),p.inputs['Roughness'])
ns=n.new('ShaderNodeNormalMap');ns.location=(-125,-240);ns.inputs['Strength'].default_value=.85
link(texture(hide,'Bog_Relief',False,(-520,-302)),ns.inputs['Color'])
link(ns.outputs[0],p.inputs['Normal'])
iris=mats['iris']=mat('Lantern • amber','ffd473',.29)
p=iris.node_tree.nodes.get('Principled BSDF')
te=texture(iris,'Bog_Paint',True,(-520,390))
for k in ['Base Color','Emission Color']:iris.node_tree.links.new(te,p.inputs[k])
p.inputs['Emission Strength'].default_value=.61
