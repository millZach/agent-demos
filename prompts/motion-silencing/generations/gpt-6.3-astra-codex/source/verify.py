"""Measure the encoded film, including all 100 dot centers and the fixed cross."""
import json
from pathlib import Path
import subprocess
import sys

import cv2
import numpy as np

from illusion import FPS, SECONDS, hues, motion, positions


def check(path, scale, center):
    data = json.loads(subprocess.check_output([
        'ffprobe','-v','error','-show_streams','-show_format','-of','json',str(path)]))
    stream = next(s for s in data['streams'] if s['codec_type']=='video')
    w, h = stream['width'], stream['height']
    assert stream['avg_frame_rate']==f'{FPS}/1'
    assert int(stream['nb_frames'])==FPS*SECONDS
    assert float(stream['duration'])==SECONDS
    print(w,h,stream['codec_name'],stream['pix_fmt'],stream['avg_frame_rate'],
          stream['nb_frames'],stream['duration'],Path(path).stat().st_size,'bytes')
    raw = ['ffmpeg','-v','error','-i',str(path),'-an','-vf',
           'scale=in_color_matrix=bt709:in_range=tv,format=rgb24','-f','rawvideo','pipe:1']
    samples, fixation, marker = [],[],[]
    with subprocess.Popen(raw,stdout=subprocess.PIPE) as pipe:
        for i in range(FPS*SECONDS):
            t = i/FPS
            img = np.frombuffer(pipe.stdout.read(w*h*3),np.uint8).reshape(h,w,3)
            angle, outline = motion(t)
            xy = positions(angle,scale,center)
            x,y = np.rint(xy).astype(int).T
            samples.append(img[y,x])
            fixation.append(img[center[1],center[0]].mean())
            if outline==1:
                marker.append(img[y[0],x[0]+round(.424*scale*1.49)].mean())
        assert pipe.stdout.read(1)==b'' and pipe.wait()==0
    samples = np.array(samples)
    decoded = cv2.cvtColor(samples.astype(np.float32)/255,cv2.COLOR_RGB2HSV)
    actual = decoded[:,:,0]
    expected = np.array([hues(i/FPS) for i in range(len(samples))])
    err = abs((actual-expected+180)%360-180)
    # A half-second interval is long enough to distinguish change from codec noise.
    step = (np.roll(actual,-FPS//2,axis=0)-actual+180)%360-180
    print('Hue error in degrees (median, p99, max)', np.percentile(err,[50,99,100]))
    print('Half-second hue change (min, median, max)',np.percentile(step,[0,50,100]))
    print('Minimum cross and outline brightness',min(fixation),min(marker))
    assert min(fixation)>230 and min(marker)>175
    assert decoded[:,:,1].min()>.45 and decoded[:,:,2].min()>.70
    assert np.percentile(err,99)<9 and step.min()>18 and step.max()<54


if __name__=='__main__':
    from film import SCALE, CENTER
    check(sys.argv[1],SCALE,CENTER)
