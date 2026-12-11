"""Tileable micro-normal field, with the two channels advected separately at sea."""
from pathlib import Path
import numpy as np
N=1024
u,v=np.mgrid[:N,:N].astype('f')/N
k=np.fft.fftfreq(N,1/N).astype('f')
x,y=np.meshgrid(k,k);r=np.maximum(.1,np.sqrt(x*x+y*y))
rng=np.random.default_rng(1663)
a=rng.normal(size=(N,N))+1j*rng.normal(size=(N,N))
p=np.exp(-(12/r)**2)*np.exp(-(r/285)**2)*(.21+abs((x*.46-y*.89)/r)**3)/r**2.04
arr=[]
for i in (x,y):
    q=np.fft.ifft2(a*p*i).real
    arr.append(q*39/q.std()+128)
from PIL import Image
Image.fromarray(np.clip(np.stack([*arr,(arr[0]+arr[1])*.5],-1),0,255).astype('uint8')).save(Path(__file__).parent/'film'/'ripples.jpg',quality=95,subsampling=0)
