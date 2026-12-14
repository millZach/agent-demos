"""Finish the 40 s short from PNG frames. Requires FFmpeg, ffprobe and Pillow."""
from pathlib import Path
import json, subprocess, argparse, shutil, math
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageStat
root=Path(__file__).resolve().parent
def run(*cmd):
    subprocess.run([str(k) for k in cmd],check=True)
def frameset(folder):
    fs=list(sorted(folder.glob('[0-9][0-9][0-9][0-9][0-9].png')))
    if len(fs) not in (1200,2400):raise SystemExit(f'Expected 1200 or 2400 frames. Found {len(fs)}')
    size=None
    for k,file in enumerate(fs,1):
        if int(file.stem)!=k:raise ValueError(f'Missing frame {k}')
        with Image.open(file) as im:
            if size is None:size=im.size
            if im.size!=size or im.size not in ((2560,1440),(1920,1080),(1080,1350)):raise ValueError(f'Bad frame size {file} {im.size}')
            im.verify()
    return fs,len(fs)//40
def inspect(files,fps):
    # Flag isolated image or shading failures before running the final encode.
    # A hit leaves its frame number in the log for visual inspection.
    previous=None
    levels=[];black=[];motion=[]
    for k,file in enumerate(files):
        with Image.open(file) as source:
            image=np.asarray(source.convert('RGB').resize((224,126),Image.Resampling.BOX),np.int16)
        levels.append(image.mean())
        black.append(np.mean(image.max(axis=2)<5))
        motion.append(0 if previous is None else np.mean(abs(image-previous)))
        if levels[-1]<8 or not np.isfinite(levels[-1]):raise ValueError('Bad exposure '+file.name)
        previous=image
    cues=np.asarray([3.2333,5.44,6.8,7.409,8.08333,8.52,10.683,11.5,12.6667,13.29,15.51,17.15,18.88,21.5,25,27.82,29.42,31.44,32.731,33.417,35.39,37.24,38.98])
    flagged=[]
    for k in range(1,len(files)-1):
        if min(abs(cues-k/fps))<1.6/fps:continue
        hood=black[max(0,k-5):k]+black[k+1:k+6]
        if black[k]-np.median(hood)>.022 or (motion[k]>18 and motion[k+1]>18) or min(motion[k:k+2])==0:flagged.append(k+1)
    print('Inspect frames',flagged,flush=True)
    print('Average luminance range',min(levels),max(levels))
    return flagged
def sheet(files,fps,path):
    times=[0,1.44,2.45,3.64,5.36,6.15,6.77,7.79,10.37,11.39,11.86,12.92,14.33,16.94,17.37,19.23,20.51,21.35,22.54,23.31,24.88,25.76,26.26,27.56,28.59,29.72,32.14,33.84,34.25,35.81,36.969,38.73,39.96]
    w=672;gap=8
    with Image.open(files[0]) as im:h=round(w*im.height/im.width)
    cols=3
    page=Image.new('RGB',(cols*w+(cols+1)*gap,math.ceil(len(times)/cols)*(h+gap)+gap),(14,16,19))
    for j,t in enumerate(times):
        index=round(t*fps)
        with Image.open(files[index]) as im:
            cell=im.convert('RGB').resize((w,h), Image.Resampling.LANCZOS)
            page.paste(cell,(gap+(w+gap)*(j%cols),gap+(h+gap)*(j//cols)))
    page.save(path,optimize=True)
def encode(folder,crf):
    frames,fps=frameset(folder)
    inspect(frames,fps)
    shutil.copyfile(frames[0],root/'target.png')
    sheet(frames,fps,root/'contact-sheet.png')
    work=root/'muxing.mp4'
    run('ffmpeg','-v','warning','-stats','-y','-framerate',fps,'-start_number',1,'-i',folder/'%05d.png','-i',root/'sound.wav','-map','0:v:0','-map','1:a:0','-t','40','-c:v','libx264','-preset','slow','-crf',crf,'-pix_fmt','yuv420p','-vf','scale=out_color_matrix=bt709:out_range=tv','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-c:a','aac','-b:a','256k','-ar',48000,'-metadata','title=The Living Blueprint | VELA VX-27','-movflags','+faststart',work)
    probe=json.loads(subprocess.check_output(['ffprobe','-v','error','-of','json','-show_streams',str(work)]))
    video,audio=probe['streams']
    assert (video['codec_name'],video['pix_fmt'],int(video['nb_frames']),video['r_frame_rate'])==('h264','yuv420p',40*fps,f'{fps}/1')
    assert (audio['codec_name'],audio['channels'],audio['sample_rate'])==('aac',2,'48000')
    for stream in (video,audio):assert abs(float(stream['duration'])-40)<.025
    run('ffmpeg','-hide_banner','-nostats','-i',work,'-af','ebur128=peak=true:framelog=verbose','-vf','blackdetect=d=0.033:pix_th=0.04','-f','null','-')
    work.replace(root/'final.mp4')
    print('Duration 40.0  fps',fps,'bytes',(root/'final.mp4').stat().st_size)
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--frames',type=Path,default=root/'frames');p.add_argument('--crf',type=float,default=16.0)
    args=p.parse_args();encode(args.frames,args.crf)
