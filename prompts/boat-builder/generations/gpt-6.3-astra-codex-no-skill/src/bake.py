import numpy as np
from PIL import Image
from scipy import ndimage
raw=np.load('work/occlusion.npy')
valid=raw>0
D,I=ndimage.distance_transform_edt(~valid,return_indices=True)
field=ndimage.gaussian_filter(raw[tuple(I)],.56)
field[D>2.74]=0
N=2048
ao=np.array(Image.fromarray(field).resize((N,N),Image.Resampling.BICUBIC))
ao=np.clip(ao,0,.96)
print('ambient fraction',valid.mean(),np.percentile(ao[ao>0],[25,50,90,95,99]))
for name in ['Finish','Albedo']:
 fn='work/'+name+'.png'
 img=np.array(Image.open(fn))
 if name=='Finish':img[:,:,0]=np.clip(255*(1-.669*ao)+.5,0,255)
 else:
  src=img.astype(np.float32)
  sharpen=src-ndimage.gaussian_filter(src,(1.7,1.7,0))
  img=np.uint8(np.clip((src+.225*sharpen)*(1-.217*ao[:,:,None]),0,255))
 Image.fromarray(img).save(fn,compress_level=4)

