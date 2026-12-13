"""Make the H.264 screening copy, stills and a timing report from the Cycles master."""
from pathlib import Path
import argparse, json, shutil, subprocess, re, hashlib, math
from PIL import Image,ImageDraw,ImageFont
import numpy as np
from performance import FRAMES as N, FILM_FPS as FPS, CUTS, HANDS, RATE
P=argparse.ArgumentParser()
P.add_argument('root',type=Path)
P.add_argument('--inspect',action='store_true')
P.add_argument('--short',type=int)
P.add_argument('--crf',type=int,default=15)
P.add_argument('--preset',default='medium')
a=P.parse_args()
root=a.root
src=root/'frames'
def png(f):return src/f'{f:04d}.png'
def command(*args):
    proc=subprocess.run(list(map(str,args)),capture_output=True,text=True,encoding='utf-8',errors='replace')
    if proc.returncode: raise RuntimeError(proc.stderr)
    return proc.stdout,proc.stderr
def sheet(frames,target,cols=5,w=320):
    h=w*5//4
    pad=10;foot=28
    img=Image.new('RGB',((w+pad)*cols+pad,(h+pad+foot)*math.ceil(len(frames)/cols)+pad),(12,13,16))
    fnt=ImageFont.load_default(size=14)
    draw=ImageDraw.Draw(img)
    for n,f in enumerate(frames):
        x=pad+n%cols*(w+pad);y=pad+n//cols*(h+pad+foot)
        with Image.open(png(f)) as srcim:img.paste(srcim.resize((w,h),Image.Resampling.LANCZOS),(x,y))
        draw.text((x+3,y+h+5),'%02d:%02d.%02d   /   %04d'%(f//(60*FPS),(f//FPS)%60,f%FPS,f),fill=(182,177,162),font=fnt)
    img.save(root/target)
if a.short:
    frames=list(map(int,np.linspace(0,a.short,15)))
    sheet(frames,'progress.jpg',5,236)
    raise SystemExit
for f in range(N):
    if not png(f).exists() or png(f).stat().st_size<1024:raise ValueError(f'Missing frame {f}')
if not a.inspect:
    command('ffmpeg','-loglevel','error','-y','-framerate',FPS,'-start_number',0,'-i',src/'%04d.png',
            '-i',root/'score.wav','-map','0:v:0','-map','1:a:0','-c:v','libx264','-threads','8',
            '-vf',"scale=in_range=pc:out_range=tv:out_color_matrix=bt709,format=yuv420p,drawbox=c=black:t=fill:enable='lt(n,20)'",
            '-crf',a.crf,'-preset',a.preset,'-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709',
            '-g',120,'-force_key_frames',','.join(str(f/FPS) for f in CUTS),
            '-c:a','aac','-b:a','256k','-ar','48000','-metadata','title=Prism Laser Harp',
            '-movflags','+faststart','-t',N/FPS,root/'final.mp4')
shutil.copyfile(png(120),root/'target.png')
shutil.copyfile(png(0),root/'frame-zero.png')
sheet([0,40,64,86,120,184,274,392,514,574,630,688,750,914,968,1106,1240,1322,1494,1652,1814,1914,2104,2160,2399],'contact-sheet.png',5,352)
sheet([0,18,38,52,62,72,82,96,110,120,128,156],'opening.png',4,288)
sheet([110,116,120,128,510,514,518,633,669,688,712,726,1300,1308,1316,1322,2092,2104,2128,2160],'motion.png',4,236)
probe=json.loads(command('ffprobe','-v','error','-show_entries','stream=codec_name,width,height,r_frame_rate,pix_fmt,sample_rate,channels,nb_frames,duration:format=duration,size','-of','json',root/'final.mp4')[0])
v,aud=probe['streams']
assert v['codec_name']=='h264' and v['pix_fmt']=='yuv420p' and int(v['nb_frames'])==N
assert v['r_frame_rate']==f'{FPS}/1' and v['width']*5==v['height']*4
assert aud['codec_name']=='aac' and aud['channels']==2 and abs(float(aud['duration'])-N/FPS)<.025
assert abs(float(v['duration'])-N/FPS)<.001
s=command('ffmpeg','-hide_banner','-nostats','-i',root/'final.mp4','-vn','-af','ebur128=peak=true','-f','null','-')[1].split('Summary:')[-1]
probe['LUFS']=float(re.search('I: +(-?[0-9.]+)',s).group(1))
probe['dBTP']=float(re.search('Peak: +(-?[0-9.]+)',s).group(1))
probe['sha256']=hashlib.sha256((root/'final.mp4').read_bytes()).hexdigest()
assert abs(probe['LUFS']+16)<.55 and probe['dBTP']<-1.
# Decode every frame. Diagnose dropped frames and unintended hard cuts.
raw=subprocess.check_output(['ffmpeg','-loglevel','error','-i',str(root/'final.mp4'),'-an','-vf','scale=128:160','-pix_fmt','gray','-f','rawvideo','-'])
y=np.frombuffer(raw,dtype='uint8').reshape(-1,160,128).astype('float32')
assert len(y)==N
mean=y.mean(axis=(1,2))
ed=np.abs(np.diff(y,axis=0)).mean(axis=(1,2))
probe['decoded']=len(y)
probe['black_frames']=np.flatnonzero(mean<1.).tolist()
probe['frozen_frames']=(np.flatnonzero(ed<.01)+1).tolist()
probe['largest_transitions']={str(i+1):float(round(float(ed[i]),2)) for i in np.argsort(ed)[-9:][::-1]}
probe['opening_brightness_peaks']=[int(np.argmax(mean[f-2:f+3])+f-2) for f in sorted(set(k*RATE for k,_ in HANDS))[:3]]
probe['first_note_s']=min(t for t,i in HANDS)*RATE/FPS
probe['first_frame_max']=int(y[0].max())
probe['first_twenty_max']=int(y[:20].max())
probe['poster_frame']=120
assert probe['first_twenty_max']<=1 and np.min(mean[56:])>1
assert np.min(ed[56:2160])>.01
assert probe['first_note_s']==2.0
print(json.dumps(probe,indent=2))
(root/'verification.json').write_text(json.dumps(probe,indent=2),encoding='utf-8')
