"""Assemble, inspect and measure a twenty second portrait cut."""
import argparse,subprocess,json,time,sys
from pathlib import Path
import cv2,numpy as np
from PIL import Image
cv2.setNumThreads(2)
p=argparse.ArgumentParser()
p.add_argument('frames')
p.add_argument('output')
p.add_argument('--preview',action='store_true')
p.add_argument('--audit-only',action='store_true')
args=p.parse_args()
folder=Path(args.frames)
dest=Path(args.output)
stem=dest.stem
if not args.audit_only:
    for frame in range(1,601):
        src=folder/('%04d.png'%frame)
        assert src.exists(),src
    cmd=['ffmpeg','-hide_banner','-loglevel','error','-nostdin','-y','-threads','3','-framerate','30','-start_number','1','-i',str(folder/'%04d.png'),
        '-i','sound.wav','-map','0:v','-map','1:a','-t','20','-vf','scale=1080:1350:flags=lanczos:out_color_matrix=bt709,setsar=1,format=yuv420p',
        '-c:v','libx264','-threads','4','-preset','veryfast' if args.preview else 'medium','-crf','23' if args.preview else '15',
        '-maxrate','14M','-bufsize','20M','-g','60','-colorspace','bt709','-color_trc','bt709','-color_primaries','bt709',
        '-profile:v','high','-level','4.1','-pix_fmt','yuv420p','-r','30','-c:a','aac','-b:a','224k','-af','volume=0.34dB',
        '-ar','48000','-movflags','+faststart',str(dest)]
    subprocess.run(cmd,check=True)
print('ASSEMBLED',dest,dest.stat().st_size,flush=True)
# Probe the actual file, checking stream metadata as well as decoded picture count.
probe=subprocess.check_output(['ffprobe','-v','error','-show_entries','stream=index,codec_name,codec_type,width,height,pix_fmt,r_frame_rate,nb_frames,duration,sample_rate,channels:format=size,duration,bit_rate','-of','json',str(dest)])
report=json.loads(probe)
v,a=report['streams']
assert (v['width'],v['height'],v['r_frame_rate'],int(v['nb_frames']),v['pix_fmt'],v['codec_name'])==(1080,1350,'30/1',600,'yuv420p','h264')
assert a['codec_name']=='aac' and a['channels']==2
assert abs(float(report['format']['duration'])-20)<.001
data=dest.read_bytes()
report['faststart']=0<data.index(b'moov')<data.index(b'mdat')
assert report['faststart']
loud=subprocess.run(['ffmpeg','-nostats','-hide_banner','-i',str(dest),'-vn','-af','loudnorm=I=-16:TP=-1.5:LRA=15:print_format=json','-f','null','-'],text=True,capture_output=True,check=True)
report['loudness']=json.loads(loud.stderr[loud.stderr.rfind('{'):loud.stderr.rfind('}')+1])
print(json.dumps(report,indent=2),flush=True)
capture=cv2.VideoCapture(str(dest))
pics=[1,72,107,137,166,228,332,357,416,430,444,579]
w=360
h=450
sheet=Image.new('RGB',(w*4,h*3))
check=Path(stem+'-checks')
check.mkdir(exist_ok=True)
prev=None; motion=[];brightness=[]
frames=[]
f=0
while True:
    ok,bgr=capture.read()
    if not ok:break
    f+=1
    if f in pics:
        im=Image.fromarray(cv2.cvtColor(bgr,cv2.COLOR_BGR2RGB))
        k=pics.index(f)
        sheet.paste(im.resize((w,h),Image.Resampling.LANCZOS),((k%4)*w,(k//4)*h))
    small=cv2.resize(bgr,(184,230),interpolation=cv2.INTER_AREA)
    if f in pics or f in [85,91,120,169,175,179,187,206,266,284,298,339,350,353,354,368,388,402,410,416,420,425,428,434,437,448,451,457,462,470,489,500,550,600]:
        cv2.imwrite(str(check/('%04d.png'%f)),bgr,[cv2.IMWRITE_PNG_COMPRESSION,3])
    if prev is not None:
        motion.append(float(cv2.absdiff(small,prev).mean()))
    brightness.append(float(small.mean()))
    prev=small
    if args.preview:frames.append(small)
capture.release()
assert f==600 and min(brightness)>3
sheet.save('proxy-contact.png' if args.preview else 'contact-sheet.png')
report.update(decoded_frames=f,first_frame_mean=brightness[0],min_frame_mean=min(brightness),
              most_movement=[[int(i+2),float(motion[i])] for i in np.argsort(motion)[::-1][:24]],
              least_movement=[[int(i+2),float(motion[i])] for i in np.argsort(motion)[:16]])
Path(stem+'-verify.json').write_text(json.dumps(report,indent=2))
np.savetxt(stem+'-motion.csv',np.asarray([range(1,601),brightness,[0]+motion]).T,header='frame,mean_rgb,mean_abs_delta',fmt=['%d','%.4f','%.4f'],delimiter=',')
print('brightness',min(brightness),max(brightness),'peak movement',report['most_movement'][:10],flush=True)
if args.preview:
    for i in range(10):
        samples=frames[60*i:60*(i+1):3]
        grid=np.concatenate([np.concatenate(samples[k:k+5],axis=1) for k in range(0,len(samples),5)],axis=0)
        cv2.imwrite(str(check/('seconds%02d.png'%(2*i))),grid)
print('VERIFIED',flush=True)

