"""python jumps.py <video>: finds sudden steps from one picture to the next (whole picture and per tile), and checks the sound track"""
import sys, subprocess, json, numpy as np
f=sys.argv[1]; W,H=240,200
raw=subprocess.run(['ffmpeg','-loglevel','error','-i',f,'-vf',f'scale={W}:{H}:flags=area','-f','rawvideo','-pix_fmt','gray','-'],capture_output=True).stdout
a=np.frombuffer(raw,'u1').reshape(-1,H,W).astype('f4'); d=np.abs(np.diff(a,axis=0)); m=d.mean((1,2))
t=d.reshape(len(d),10,H//10,12,W//12).mean((2,4)).reshape(len(d),-1).max(1)
def spikes(x,k,lo):
    med=np.array([np.median(x[max(0,i-6):i+7]) for i in range(len(x))]); return [(round((i+1)/60,2),round(float(x[i]),2),round(float(med[i]),2)) for i in range(len(x)) if x[i]>k*med[i]+lo]
print(f, len(a),'pictures; mean step',round(float(m.mean()),2),'largest',round(float(m.max()),2),'at',round((int(m.argmax())+1)/60,2),'s')
print('  whole-picture spikes',spikes(m,1.8,.35)); print('  tile spikes',spikes(t,2.0,3)[:12]); print('  still pictures (no movement)',int((m<.02).sum()))
p=json.loads(subprocess.run(['ffprobe','-v','error','-show_entries','stream=codec_type,codec_name,duration,width,height,r_frame_rate','-of','json',f],capture_output=True).stdout)
print('  ',[(s['codec_name'],s.get('width'),s.get('height'),s['duration']) for s in p['streams']])
