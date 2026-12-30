exec(open('round.py').read().split("do('current')")[0])
em=next(n for n in nt.nodes if n.type=='EMISSION')
out=next(n for n in nt.nodes if n.type=='OUTPUT_MATERIAL')
tex=next(n for n in nt.nodes if n.type=='TEX_IMAGE')
trans=next(n for n in nt.nodes if n.type=='BSDF_TRANSPARENT')
mix=next(n for n in nt.nodes if n.type=='MIX_SHADER')
bg=nt.nodes.new('ShaderNodeBackground')
nt.links.new(tex.outputs[0],bg.inputs[0])
other=nt.nodes.new('ShaderNodeOutputMaterial')
other.target='CYCLES'
nt.links.new(mix.outputs[0],other.inputs[0])
nt.links.new(bg.outputs[0],out.inputs[0])
out.is_active_output=True
print('TARGETS',out.is_active_output,other.is_active_output,nt.get_output_node('CYCLES'),nt.get_output_node('ALL'))
do('multi')
nt.links.new(mix.outputs[0],out.inputs[0])
nt.links.new(bg.outputs[0],other.inputs[0])
other.target='ALL'
out.target='CYCLES'
other.is_active_output=True
print('TARGETS',out.is_active_output,other.is_active_output,nt.get_output_node('CYCLES'),nt.get_output_node('ALL'))
do('multi2')
