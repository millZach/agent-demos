# Silent three-camera motion proof from the vertices of the reimported GLB
from replay import *
import subprocess
out='tests/walk.mp4'
p=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-s','1440x900','-pix_fmt','rgb24','-framerate','30','-i','-','-an','-vcodec','libx264','-threads','4','-crf','14','-pix_fmt','yuv420p','-movflags','+faststart',out],stdin=subprocess.PIPE)
seq=[]
for i in range(32):
 frame=np.hstack([shot(i,a,0,wide,900,(0,0,447),.95,res=3)for a,wide in [(0,420),(90,600),(180,420)]])
 seq.append(frame.tobytes())
for _ in range(4):
 for f in seq:p.stdin.write(f)
p.stdin.close()
assert p.wait()==0
