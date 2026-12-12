"""Check the actual pitch, attacks and spectral content of every take."""
import json, numpy as np, soundfile as sf,subprocess as sp
from pathlib import Path
from PIL import Image,ImageDraw
from scipy.signal import find_peaks
samples=sorted(Path('sources').glob('*.wav'))
grid=Image.new('RGB',(1200,122*((len(samples)+3)//4)))
draw=ImageDraw.Draw(grid)
db={}
for i,f in enumerate(samples):
    a,s=sf.read(f,dtype='float32',always_2d=True);a=a.mean(axis=1)
    a/=abs(a).max()
    start=np.argmax(abs(a)>.045)
    x=a[start+int(.04*s):start+int(1.6*s)]
    energies=abs(np.fft.rfft((np.hanning(len(x))**.6)*x,n=262144))
    peaks=find_peaks(energies,distance=100,prominence=energies.max()*.035)[0]
    freqs=sorted(peaks,key=lambda k:-energies[k])[:6]
    print(f.stem,round(len(a)/s,2),round(start/s,3),[(round(k/262144*s,1),round(69+12*np.log2(k/262144*s/440),2)) for k in freqs])
    db[f.name]=dict(start=int(start),fundamentals=[round(float(k/262144*s),4) for k in freqs])
    out='checks/spectrum.png'
    sp.run(['ffmpeg','-loglevel','error','-y','-i',str(f),'-lavfi','showspectrumpic=s=300x102:legend=0:fscale=log:scale=log:color=viridis','-frames:v','1',out],check=True)
    xx=i%4*300;yy=i//4*122
    grid.paste(Image.open(out),(xx,yy+18));draw.text((xx+4,yy),f.stem)
grid.save('checks/spectra.jpg',quality=95)
Path('pitches.json').write_text(json.dumps(db,indent=2))
