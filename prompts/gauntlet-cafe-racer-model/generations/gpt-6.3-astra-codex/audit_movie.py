"""Check the distribution file, including its loop seam and every decoded frame."""
from pathlib import Path
import sys, subprocess, statistics, struct, json
work=Path(__file__).resolve().parent
exe=sys.argv[1] if len(sys.argv)>1 else 'ffmpeg'
file=work/'turntable.mp4'
buf=file.read_bytes()
atoms=[]
i=0
while i+8<=len(buf):
    size,atom=struct.unpack_from('>I4s',buf,i)
    if size==1:size=struct.unpack_from('>Q',buf,i+8)[0]
    if size==0:size=len(buf)-i
    atoms.append(atom.decode('ascii'))
    i+=size
assert i==len(buf)
assert atoms.index('moov')<atoms.index('mdat')
print('Top-level MP4 atoms',atoms)
def read_track(args):
    return subprocess.check_output([exe,'-v','error','-i',str(file)]+args+['pipe:1'])
audio=read_track(['-vn','-ac','2','-ar','48000','-f','s16le'])
assert not any(audio)
print('Silent stereo samples',len(audio)//4)
w=180
h=225
frames=read_track(['-an','-vf',f'scale={w}:{h}:flags=area,format=gray','-f','rawvideo'])
assert len(frames)==360*w*h
frames=[frames[i*w*h:(i+1)*w*h] for i in range(360)]
diff=[]
delta=[]
background=[]
edges=[]
contrast=[]
for a,b in zip(frames,frames[1:]+frames[:1]):
    diff.append(sum(abs(x-y) for x,y in zip(a,b))/(w*h))
    delta.append(abs(sum(a)-sum(b))/(w*h))
    background.append(sum(a[:8*w])/(8*w))
    edges.append(min(min(a[:2*w]),min(a[-2*w:]),min(a[::w]),min(a[w-1::w])))
    contrast.append(max(a)-min(a))
assert min(edges)>80 and min(contrast)>110 and min(diff)>0
stats={'frames':len(frames),'min_edge_luma':min(edges),'min_range':min(contrast),'max_luma_step':max(delta),'max_background_step':max(abs(x-y) for x,y in zip(background,background[1:]+background[:1])),'mean_adjacent_MAD':statistics.mean(diff),'max_adjacent_MAD':max(diff),'loop_MAD':diff[-1],'first_MAD':diff[0]}
print(json.dumps(stats,indent=2))
(work/'motion-check.json').write_text(json.dumps(stats,indent=2),'utf8')

