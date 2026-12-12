"""Check binary output sizes and correspondence to the evaluated mesh census."""
from pathlib import Path
import struct, json, hashlib, sys, math, statistics
here=Path(__file__).resolve().parent
def glb():
    data=(here/'bike.glb').read_bytes()
    magic,ver,size,n,typ=struct.unpack_from('<4sIII4s',data)
    assert magic==b'glTF' and ver==2 and size==len(data) and typ==b'JSON'
    g=json.loads(data[20:20+n])
    assert g['asset']['version']=='2.0'
    assert len(g['buffers'])==1 and 'uri' not in g['buffers'][0]
    assert all('uri' not in im for im in g.get('images',[]))
    print('GLB meshes',len(g['meshes']),'nodes',len(g['nodes']),'materials',len(g['materials']))
    ntri=0;lo=[999]*3;hi=[-999]*3
    for mesh in g['meshes']:
        for prim in mesh['primitives']:
            assert prim.get('mode',4)==4
            idx=g['accessors'][prim['indices']]
            assert idx['count']%3==0
            ntri+=idx['count']//3
            verts=g['accessors'][prim['attributes']['POSITION']]
            lo=[min(x,y) for x,y in zip(lo,verts['min'])]
            hi=[max(x,y) for x,y in zip(hi,verts['max'])]
    counts=json.loads((here/'parts.json').read_text('utf8'))
    n=tuple(map(sum,zip(*counts.values())))
    print('GLB triangles',ntri,'XYZ metres',lo,hi)
    print('Native objects, triangles',n)
    assert n[0]==len(g['meshes'])
    assert abs(ntri-n[1])<n[1]*.001
    assert .98<hi[0]<1.1 and -1.1<lo[0]<-.98 and -.0015<lo[1]<.0015 and 1.06<hi[1]<1.2
    assert (here/'bike.blend').stat().st_size>1e6
    if 'materials' in sys.argv:
        for m in g['materials']:
            print(m['name'],m.get('pbrMetallicRoughness'),', '.join(m.get('extensions',{})))
def png(path,size):
    with path.open('rb') as f:
        h=f.read(24)
        assert h[:8]==b'\x89PNG\r\n\x1a\n'
        assert struct.unpack('>2I',h[16:])==size
        f.seek(-12,2)
        assert f.read()[4:8]==b'IEND'
    return hashlib.sha256(path.read_bytes()).hexdigest()
def stills():
    for name in ['hero','closeup-1','closeup-2','closeup-3']:
        p=here/(name+'.png')
        print(name,'2160 x 2700',png(p,(2160,2700)))
def turn():
    hashes=[]
    for i in range(1,361):
        hashes.append(png(here/'frames'/('turn-%04d.png'%i),(1080,1350)))
    assert len(set(hashes))==360
    print('360 distinct complete PNGs at 1080 x 1350')
    poses=json.loads((here/'orbit.json').read_text())
    assert len(poses)==360
    Y=[math.degrees(math.atan2(-q['loc'][1],q['loc'][0])) for q in poses]
    steps=[(b-a)%360 for a,b in zip(Y,Y[1:]+Y[:1])]
    assert all(abs(s-1)<.00002 for s in steps)
    print('Degrees per step',min(steps),max(steps),'minimum margin',min(min(q['margins']) for q in poses))
    log=(here/'motion.log').read_text('utf8',errors='replace')
    times=[float(line.split()[3]) for line in log.splitlines() if line.startswith('FRAME ')]
    print('Frame seconds',len(times),min(times),statistics.mean(times),statistics.median(times),max(times),sum(times))
    stilltimes=[float(line.split()[-2]) for line in (here/'stills.log').read_text('utf8').splitlines() if line.startswith('RENDERED ')]
    print('Stills',stilltimes)
    assert len(times)==360 and len(stilltimes)==4
    print('Total render time in seconds',sum(times)+sum(stilltimes))
    assert sum(times)+sum(stilltimes)<5400
if __name__=='__main__':
    glb()
    if 'stills' in sys.argv:stills()
    if 'turn' in sys.argv:turn()

