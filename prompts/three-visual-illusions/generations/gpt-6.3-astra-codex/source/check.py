"""Decode all frames and check the invariants of each illusion after compression."""
import hashlib
import json
import subprocess as sp
import sys
import cv2
import numpy as np
import stimuli as a
from render import EXPORT,FILMS


def inspect(path):
    d=json.loads(sp.check_output(['ffprobe','-v','error','-show_streams','-show_format','-of','json',str(path)]))
    v=d['streams'][0]
    assert [v['width'],v['height'],v['avg_frame_rate'],int(v['nb_frames'])]==[a.W,a.H,'60/1',a.LENGTH]
    assert float(v['duration'])==20 and v['pix_fmt']=='yuv420p' and v['codec_name']=='h264'
    if '-silent' in path.stem:
        assert len(d['streams'])==1
    else:
        audio=d['streams'][1]
        assert audio['codec_name']=='aac' and float(audio['duration'])==20
    print(path.name,path.stat().st_size,'bytes',flush=True)
    assert path.stat().st_size<40_000_000
    return sp.check_output(['ffmpeg','-v','error','-i',str(path),'-map','0:v','-c','copy','-f','hash','-hash','sha256','-'])


def verify(slug):
    silent=EXPORT/(slug+'-silent.mp4')
    narrated=EXPORT/(slug+'.mp4')
    target=silent if silent.exists() else narrated
    digest=inspect(target)
    if silent.exists() and narrated.exists():
        assert inspect(narrated)==digest
    v=cv2.VideoCapture(str(target),cv2.CAP_FFMPEG,[cv2.CAP_PROP_N_THREADS,3])
    count=0
    track=[]
    extrema=[]
    while True:
        ok,bgr=v.read()
        if not ok:
            break
        i=count
        count+=1
        if slug!='curveball':
            assert bgr[976,540].min()>225
        if slug=='vanish':
            for x,y in a.YELLOW:
                b,g,r=bgr[y-7:y+8,x-7:x+8].mean(axis=(0,1))
                assert r>210 and g>190 and b<65,(i,r,g,b)
            region=bgr[500:1440:6,40:1040:6]
            track.append(np.sum(region[:,:,0]>175))
        elif slug=='curveball':
            x,y=a.trajectory(i)
            patch=bgr[y-94:y+95,x-105:x+106,1]
            # Column edges come from the moving bar pattern inside the disk.
            row=np.abs(patch[94].astype(float)-136)
            active=np.flatnonzero(row>25)
            assert len(active)>110 and active[0]>=11 and active[-1]<=199
            track.append(x+(active[0]+active[-1])/2-105)
            assert np.ptp(patch)>180 and bgr[a.FIXATION[1],a.FIXATION[0],2]>170
            extrema.append(bgr[852,245].mean())
        else:
            panels,_=a.portraits()
            for x,k in zip(a.PANEL_X,a.face_pair(i)):
                roi=bgr[a.PANEL_Y:a.PANEL_Y+a.PANEL_H:5,x:x+a.PANEL_W:5,::-1]
                err=np.abs(roi.astype(float)-panels[k][::5,::5]).mean()
                assert err<13,(i,k,err)
                track.append(err)
    v.release()
    assert count==a.LENGTH,count
    print(slug,count,'frames, range',min(track),max(track),flush=True)
    if slug=='vanish':
        assert min(track[:980])>520 and max(track[1080:])<30
    elif slug=='curveball':
        assert np.max(abs(np.array(track)-a.BALL_X))<6
        assert np.median(extrema[950:])>230 and np.median(extrema[:880])<150
    else:
        seq=[a.face_pair(i) for i in range(count)]
        assert all(l!=r for l,r in seq)
        assert [i for i in range(1,count) if seq[i]!=seq[i-1]]==list(range(264,1008,24))


if __name__=='__main__':
    for slug in sys.argv[1:] or FILMS:
        verify(slug)
