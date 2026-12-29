from mathutils.bvhtree import BVHTree
from collections import defaultdict
rig.data.pose_position='POSE'
ob=objs[1]
lookup={}
with open('work/model.p','rb') as f:bones,patches=pickle.load(f)
targets={'Hand':['Palm','Jointed Pinky','Jointed Ring','Jointed Middle','Jointed Index','Jointed Thumb'],
    'Coat':['Oilskin','Bound edges','Brass coat button'],
    'Boot':['Tarred boot','Boot turnback','Lug','Fore sole','Heel'],
    'Leg':['Serge'],'Rope':['Coiled hawser'],'Glass':['Telescope','Leather case','Retainer'],
    'Jersey':['Aran jumper'],'Cuff':['Turnback'],'Tail':['Storm vent'],'Sleeve':['Oilskin sleeve'],
    'Scarf':['Fringe','Pine wool'],'Buttons':['Brass coat button'],'Collar':['Revers','Storm collar']}
uv=ob.data.uv_layers.active
uvdata=np.empty(2*len(uv.data),'f')
uv.data.foreach_get('uv',uvdata)
uvdata=uvdata.reshape(-1,2)
centers=uvdata[[p.loop_start for p in ob.data.polygons]]
regions=defaultdict(list)
for p in patches:
    K=p['name']
    for part,tags in targets.items():
        if K in tags or (K=="Welt" and part==("Boot" if p["points"][0,0,2]>405 else "Glass")):
            a,b=p['uv'][0,0],p['uv'][-1,-1]
            a,b=np.minimum(a,b),np.maximum(a,b)
            idx=np.flatnonzero((centers>=a-.000001).all(axis=-1) &(centers<=b+.000001).all(axis=-1))
            regions[part].extend(tuple(ob.data.polygons[i].vertices) for i in idx)
print('QA polys',[(k,len(m)) for k,m in regions.items()])
pairs=[('Hand','Coat'),('Leg','Coat'),('Boot','Coat'),('Leg','Rope'),('Leg','Glass'),('Glass','Coat'),('Rope','Coat'),('Hand','Glass'),('Hand','Rope'),('Jersey','Coat'),('Cuff','Coat'),('Leg','Tail'),('Tail','Coat'),('Glass','Jersey'),('Buttons','Rope')]
counts=defaultdict(list)
for t in range(33):
    if t==32:rig.data.pose_position='REST'
    scene.frame_set(t+(0 if 'reimport' in args else 1))
    o=ob.evaluated_get(bpy.context.evaluated_depsgraph_get())
    V=[p.co.copy() for p in o.data.vertices]
    BV={}
    for k in regions:
        if any(k in pair for pair in pairs):
            BV[k]=BVHTree.FromPolygons(V,regions[k])
    for i,k in pairs:
        overlaps=BV[i].overlap(BV[k])
        if overlaps and i in ("Hand","Cuff"):
            p=V[regions[i][overlaps[0][0]][0]];print("QA impact",i,k,t,tuple(round(x/SCALE,2) for x in p))
        counts[i,k].append(len(overlaps))
for (i,k),L in counts.items():print('QA cross',i,k,max(L),sum(q>0 for q in L),L[-1],L[:32:4])
for a in [0,-69]:
    still('kit'+str(a),a,(0,520,350),191,623,501,samples=6)
rig.data.pose_position='POSE'
