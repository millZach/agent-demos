import sys,glob
from PIL import Image
pre=sys.argv[1];n=int(sys.argv[2]);f=sorted(glob.glob(pre+'_[0-9]*.png'),key=lambda p:int(p.split('_')[-1][:-4]))
for k in range(0,len(f),n):
    I=[Image.open(p).convert('RGB') for p in f[k:k+n]];w,h=I[0].size;c=2 if n>1 else 1;S=Image.new('RGB',(w*c,h*((len(I)+c-1)//c)))
    for i,m in enumerate(I): S.paste(m,(i%c*w,i//c*h))
    S.save(f'{pre}t{k//n}.jpg',quality=90);print(pre,k//n,S.size)
