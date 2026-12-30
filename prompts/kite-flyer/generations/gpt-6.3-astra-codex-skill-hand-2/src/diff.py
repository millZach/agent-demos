from PIL import Image
import glob,os,numpy as np
for path in sorted(glob.glob('check/untrimmed/*.png')):
 f=os.path.basename(path);d=np.abs(np.asarray(Image.open('check/'+f),dtype='int16')-np.asarray(Image.open(path),dtype='int16')).max(-1)
 if d.max()>10:print(f,d.max(),(d>10).sum(),(d>35).sum())
 t=(d>35).astype('uint8')*255;Image.fromarray(t).save('check/untrimmed/diff'+f[:-4]+'.bmp')
