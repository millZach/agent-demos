from PIL import Image
import sys
from pathlib import Path
def sheet(files,n,w,name):
    h=w*5//4
    img=Image.new('RGB',(n*w,((len(files)+n-1)//n)*h))
    for i,p in enumerate(files):
        with Image.open(p) as frame:
            img.paste(frame.resize((w,h),Image.Resampling.LANCZOS),((i%n)*w,(i//n)*h))
    img.save(name)
if __name__=='__main__':
    folder,which,n,w,name=sys.argv[1:]
    files=sorted(Path(folder).glob('*.png')) if which=='all' else [Path(folder)/('%04d.png'%int(x)) for x in which.split(',')]
    sheet(files,int(n),int(w),name)

