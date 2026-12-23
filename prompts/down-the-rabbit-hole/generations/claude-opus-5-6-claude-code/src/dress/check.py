import numpy as np, garment as G, common as C, time
t=time.time(); sh={k:C.start_shape(k).shape[:2] for k in C.LAYERS}; pa=G.skirt_patches(sh)
for k in pa:
    g=C.start_shape('skirt' if k=='apron' else k)
    for p in pa[k]:
        v=p.verts(g); a,b=p.loop_uv(); print(k,p.nu,p.nv,len(v),np.isnan(v).sum(),v.min(0).round(3),v.max(0).round(3),a.shape)
for n,d in [('bodice',G.bodice()),('bib',G.bib()),('sleeve',G.sleeve('L')),('shin',G.shin()),('boot',G.boot('L')),('bootR',G.boot('R'))]:
    print(n,len(d['V']),np.isnan(d['V']).sum(),d['V'].min(0).round(3),d['V'].max(0).round(3),d['F'].max()<len(d['V']),d['uv'].shape,len(d['mi']))
for s in 'LR':
    M=C.leg_frames(s,0)[1]; V=(M[:3,:3]@G.boot(s)['V'].T).T+M[:3,3]; a=np.degrees(np.arctan2(-V[:,1],-V[:,2])); print('boot',s,V.min(0).round(3),V.max(0).round(3),'angle from nadir %.1f..%.1f'%(a.min(),a.max()))
print(time.time()-t)
