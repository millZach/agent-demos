import bpy, sys, os
sys.argv = sys.argv[:sys.argv.index('--') + 1] + 'x.png --a LMP_table_brass --noflame --res 260x260 --spp 12 --dist .3 --lens 60 --tz .26'.split()
src = open('/root/work/alice/src/lamps/dark.py').read().replace('bpy.ops.render.render(write_still=True)', '0'); exec(src)
L = [o for o in bpy.data.objects if o.type == 'LIGHT'][0].data
print('USE', L.use_nodes, L.node_tree and [(n.type, n.name) for n in L.node_tree.nodes], [(l.from_node.name, l.from_socket.name, l.to_node.name, l.to_socket.name) for l in L.node_tree.links])
lp = [n for n in L.node_tree.nodes if n.type == 'LIGHT_PATH'][0]; print('OUTS', [o.name for o in lp.outputs])
mu = [n for n in L.node_tree.nodes if n.type == 'MATH' and n.operation == 'MULTIPLY_ADD'][0]
def go(n): sc.render.filepath = '/root/work/alice/out/lamps/l_%s.png' % n; bpy.ops.render.render(write_still=True)
go('singular')
L.node_tree.links.new(lp.outputs['Is Glossy Ray'], mu.inputs[0]); go('glossy')
L.node_tree.links.new(lp.outputs['Is Reflection Ray'], mu.inputs[0]); go('refl')
for l in list(mu.inputs[0].links): L.node_tree.links.remove(l)
mu.inputs[0].default_value = 1; go('zero')
