"""Build portrait videos with FFmpeg. Silent exports use the same encoded frames."""
import argparse
from pathlib import Path
import subprocess as sp
import cv2
import numpy as np

import stimuli as art

ROOT=Path(__file__).resolve().parents[1]
EXPORT=ROOT/'export'
CHECKS=ROOT/'checks'
FILMS={
    'vanish':'Motion-Induced Blindness',
    'faces':'Flashed Face Distortion',
    'curveball':'Curveball Illusion'
}


def preview(slug):
    draw=getattr(art,slug)
    times={
        'vanish':[.8,4.8,15.7,18.6],
        'faces':[1.2,5.8,14.3,18.7],
        'curveball':[1.1,5.8,11.7,18.7]
    }[slug]
    samples=[]
    for t in times:
        frame=draw(round(t*art.FPS))
        samples.append(cv2.resize(frame,(306,544),interpolation=cv2.INTER_AREA))
    CHECKS.mkdir(exist_ok=True)
    cv2.imwrite(str(CHECKS/(slug+'-preview.png')),np.hstack(samples)[:,:,::-1])


def render(slug, silent_only):
    EXPORT.mkdir(exist_ok=True)
    draw=getattr(art,slug)
    silent=EXPORT/(slug+'-silent.mp4')
    voice=art.SOURCE/(slug+'.wav')
    cmd=['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24',
         '-s',f'{art.W}x{art.H}','-framerate',str(art.FPS),'-i','pipe:0',
         '-vf','scale=out_color_matrix=bt709:out_range=tv:flags=accurate_rnd+full_chroma_int,format=yuv420p',
         '-color_primaries','bt709','-color_trc','bt709','-colorspace','bt709',
         '-c:v','libx264','-threads','5','-preset','fast','-crf','15',
         '-maxrate','13M','-bufsize','18M','-g',str(art.FPS*2),
         '-metadata','title='+FILMS[slug],'-movflags','+faststart',str(silent)]
    with sp.Popen(cmd,stdin=sp.PIPE) as ff:
        for i in range(art.LENGTH):
            frame=draw(i)
            assert frame.shape==(art.H,art.W,3)
            ff.stdin.write(memoryview(frame))
            if i%300==0:
                print(slug,i//art.FPS,'seconds',flush=True)
        ff.stdin.close()
        assert ff.wait()==0
    if not silent_only:
        sp.run(['ffmpeg','-v','error','-y','-i',str(silent),'-i',str(voice),
                '-map','0:v','-map','1:a','-c:v','copy','-c:a','aac','-b:a','192k',
                '-ar','48000','-movflags','+faststart',str(EXPORT/(slug+'.mp4'))],check=True)


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--preview',action='store_true')
    parser.add_argument('--silent-only',action='store_true')
    parser.add_argument('films',nargs='*')
    args=parser.parse_args()
    for film in args.films or FILMS:
        if film not in FILMS:
            parser.error('Choose a film from '+', '.join(FILMS))
        if args.preview:
            preview(film)
        else:
            render(film,args.silent_only)
