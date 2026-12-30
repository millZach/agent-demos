import struct,json
data=open('final/kite.glb','rb').read()
tag,v,n,jlen,t=struct.unpack_from('<4sIIII',data,0)
assert n==len(data) and v==2 and tag==b'glTF'
g=json.loads(data[20:20+jlen]);buf=memoryview(data)[28+jlen:]
acce=g['accessors']
if __name__=='__main__':
 print('bytes',len(data))
 print('images',g.get('images'));print(g.get('materials'))
 for a in g['animations']:
  print(a['name'],len(a['channels']),min(acce[s['input']]['min'][0] for s in a['samplers']),max(acce[s['input']]['max'][0] for s in a['samplers']))
 print('skin',[(s['name'],len(s['joints'])) for s in g['skins']])
 for m in g['meshes']:
  print('mesh',m['name'],len(m['primitives']))
  for p in m['primitives']:
   print('triangles',acce[p['indices']]['count']/3,'vertices',acce[p['attributes']['POSITION']]['count'],p)
