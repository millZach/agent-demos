nt=mat.node_tree
geom=nt.nodes.new('ShaderNodeNewGeometry')
pink=nt.nodes.new('ShaderNodeEmission');pink.inputs['Color'].default_value=(1,0,1,1)
mix=nt.nodes.new('ShaderNodeMixShader')
nt.links.new(geom.outputs['Backfacing'],mix.inputs[0]);nt.links.new(p.outputs[0],mix.inputs[1])
nt.links.new(pink.outputs[0],mix.inputs[2])
nt.links.new(mix.outputs[0],nt.nodes.get('Material Output').inputs[0])
scene.cycles.samples=3
