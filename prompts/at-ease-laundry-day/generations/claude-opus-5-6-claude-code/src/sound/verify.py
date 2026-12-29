"""Check delivery and provide static gain estimates. No mixes written.
python -B verify.py [--levels]   with numpy only.
"""
from edit import *
import csv

def check_music():
    for p in sorted((ROOT/'music').glob('*_full.wav')):
        full=read(p)
        assert len(full)==sample(60)
        out=np.zeros_like(full)
        for label,a,d in [('one',2,18.75),('two',47,9),('radio',57.65,1.6)]:
            v=read(p.with_name(p.name.replace('full',label)))
            assert len(v)==sample(d)
            out[sample(a):sample(a+d)]=v
        assert np.array_equal(out,full)
        assert not np.any(fs(full,20.75,47)) and not np.any(fs(full,56,57.65))
        assert not np.any(full[sample(59.25):])
        assert np.max(np.abs(fs(full,47,47.12)))<.025
        hz=[spec(fs(full,t,t+.105),910,1600,1)[0][0] for t in [57.65,57.95,58.25,58.85]]
        assert max(abs(1200*np.log2(np.array(hz)/[1174.66,1318.51,987.77,1479.98])))<26
        print(p.name,'60.000 s, 3 parts identical to master, rests silent, radio Hz',hz)

def reference(y):
    if len(y)>sample(8):return db(np.mean(y*y)**.5)
    g=meter(y,.005)
    return db(np.convolve(g*g,np.ones(20)/20).max()**.5)

def trim(y,offset):
    return min(-35+float(offset)-reference(y),-4-db(np.max(abs(y))))

def verify():
    with (ROOT/'cues.csv').open(encoding='utf8') as f:header,*rows=csv.reader(f)
    manifest=set(r[0] for r in rows)
    files={p.relative_to(ROOT).as_posix() for k in ('a','b') for p in (ROOT/k).glob('*.wav')}
    assert len(rows)==110 and len(manifest)==len(rows) and files==manifest
    assert len([p for p in files if p.startswith('b/b54_')])==10
    levels=[]
    count=0
    for path,s,q,offset,dist,action in rows:
        y=read(ROOT/path)
        assert y.size>0 and 0<abs(y).max()<.99 and 0<=sample(float(q))<len(y)
        assert 0<=float(s) and sample(float(s))+len(y)<=sample(60)
        if '/b54_corner' in path or '/b54_free' in path:
            attack=np.flatnonzero(np.max(abs(y),axis=1)>=abs(y).max()*.18)[0]
            assert abs(attack-sample(float(q)))<=1
        if '/b74_' in path:
            attack=np.flatnonzero(np.max(abs(y),axis=1)>=abs(y).max()*.18)[0]
            assert attack==sample(float(q))==5760
            assert sample(float(s))+attack==2256000
            count+=1
        levels.append((path,f'{len(y)/RATE:.3f}',f'{float(s)+float(q):.3f}',f'{trim(y,offset):.2f}',f'{db(abs(y).max()):.2f}'))
    assert count==5
    if '--levels' in sys.argv:
        with (ROOT/'levels.csv').open('w',newline='',encoding='utf-8') as f:
            w=csv.writer(f,lineterminator='\n')
            w.writerow(['file','duration_s','film_sync_s','suggested_clip_gain_db','source_peak_dbfs'])
            w.writerows(levels)
    print(f'All {len(rows)} cues matched, stereo PCM16 at 48000 Hz, in bounds. Four sheet contacts and five peg alternatives aligned.')
    check_music()

if __name__=='__main__':verify()
