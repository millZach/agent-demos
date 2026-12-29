lidobj=next(o for o in obs if o.name.startswith('16'))
lidobj.shape_key_add(name='Basis')
dst=pickle.load(open('art/lids.bin','rb'))
assert len(lidobj.data.vertices)==sum(map(len,dst))
for i,k in enumerate(['Blink.L','Blink.R']):
 sk=lidobj.shape_key_add(name=k,from_mix=False)
 for j,p in enumerate(dst[i]):sk.data[len(dst[i])*i+j].co=point(p)
 sk.value=0
