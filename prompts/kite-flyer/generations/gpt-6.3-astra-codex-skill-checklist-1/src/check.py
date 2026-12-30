import json,sys,struct
with open(sys.argv[1],'rb') as f:
 header=f.read(12)
 js,kind=struct.unpack('<II',f.read(8))
 g=json.loads(f.read(js))
print('materials',g.get('materials'))
print('skeleton',[(len(s['joints']),s.get('name')) for s in g['skins']])
print('meshes',[(m.get('name'),len(m['primitives']),m.get('extras')) for m in g['meshes']])
print('tris',sum(g['accessors'][p['indices']]['count']//3 for m in g['meshes'] for p in m['primitives']))
print('vertices',sum(g['accessors'][p['attributes']['POSITION']]['count'] for m in g['meshes'] for p in m['primitives']))
for a in g['animations']:print('clip',a['name'],len(a['channels']),g['accessors'][a['samplers'][0]['input']])
print(g.get('extensionsUsed'),g['images'])
