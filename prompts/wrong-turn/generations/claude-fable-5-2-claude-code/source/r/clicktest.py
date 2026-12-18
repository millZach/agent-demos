import sys; sys.path.insert(0, '.')
import numpy as np, subprocess, sound as S
def stem(n):
    if n=='music': return np.zeros((int(S.END*S.SR),2),np.float32)
    a=np.zeros((int(.08*S.SR),2),np.float32); a[200:260]=1; return a
y=S.mix('r/black.mp4','r/click.mp4',stem); e=np.abs(y).max(1)
bad=[(n,t) for s,t,n,g,p in S.CUES if e[(i:=int((S.START[s]+t)*S.SR)):i+600].max()<10**(g/20)*.3]
print('cues placed wrong:',bad,'| length',len(y)/S.SR,'| mixer peak',round(float(e.max()),2))
print(subprocess.run(['ffprobe','-v','error','-show_entries','stream=codec_name,duration','-of','csv=p=0','r/click.mp4'],capture_output=True,text=True).stdout)
