"""Matched spot medians in CIE Lab on the front character portrait."""
from pathlib import Path
import argparse,json
import numpy as np
from PIL import Image
# Coordinates in the 941 by 1672 illustration and 720 by 1280 camera study.
SAMPLES={
    'complexion':[(470,331,354,283,9),(533,311,415,270,8),(519,378,379,320,7)],
    'skin':[(315,554,245,455,19),(340,1371,255,1032,24),(553,1363,429,1034,19),(41,541,56,451,9)],
    'silk':[(462,779,340,612,21),(434,920,314,710,25),(446,1038,310,780,21),(389,1124,268,866,19),(532,745,389,577,17)],
    'lining':[(420,1218,337,947,12),(410,1205,351,932,9)],
    'hair':[(342,111,217,158,10),(273,221,194,207,14),(269,315,173,250,14),(540,197,414,191,8),(108,874,105,689,13)],
    'ribbon':[(348,216,266,175,9),(310,269,246,248,8)],
    'feathers':[(829,509,633,380,23),(863,598,656,481,27),(845,300,650,222,24),(71,227,78,242,15)],
    'amethyst':[(575,568,436,479,4)],
    'index':[(89,327,82,301,3)],
    'middle':[(140,366,119,326,3)],
    'ring':[(155,406,129,348,3)],
    'little':[(143,441,126,374,3)],
}
def sample(a,x,y,size,original):
    rx,ry=a.shape[1]/original[0],a.shape[0]/original[1]
    x,y,r=round(x*rx),round(y*ry),round(size*ry)
    return a[y-r:y+r+1,x-r:x+r+1,:].reshape(-1,3)
def lab(rgb):
    s=rgb/255.
    x=np.where(s<=.04045,s/12.92,((s+.055)/1.055)**2.4)
    xyz=x@np.array([[.4124564,.3575761,.1804375],[.2126729,.7151522,.072175],[.0193339,.119192,.9503041]]).T
    xyz/=np.array([.95047,1.,1.08883])
    fx,fy,fz=np.where(xyz>.008856,np.cbrt(xyz),7.787*xyz+16/116)
    return np.array([116*fy-16,500*(fx-fy),200*(fy-fz)])
def main():
    p=argparse.ArgumentParser()
    p.add_argument('reference',type=Path)
    p.add_argument('portrait',type=Path)
    p.add_argument('out',type=Path)
    args=p.parse_args()
    ref,img=(np.array(Image.open(path).convert('RGB')) for path in (args.reference,args.portrait))
    rows=[]
    for name,points in SAMPLES.items():
        a=np.median(np.concatenate([sample(ref,x,y,r,(941,1672)) for x,y,_,_,r in points]),axis=0)
        b=np.median(np.concatenate([sample(img,x,y,r*.77,(720,1280)) for _,_,x,y,r in points]),axis=0)
        rows.append((name,a,b,lab(b)-lab(a)))
    shift=np.median([delta for _,_,_,delta in rows],axis=0)
    result={'shared_shift':shift.round(3).tolist(),'spot_medians':{}}
    for name,a,b,delta in rows:
        diff=delta-shift
        q=lambda c:''.join(f'{int(v):02x}' for v in c)
        print(f'{name:12s} {q(a)} {q(b)} {np.linalg.norm(diff):5.2f}',np.round(diff,1))
        result['spot_medians'][name]={'reference':q(a),'model':q(b),'dE76':round(float(np.linalg.norm(diff)),2)}
    args.out.write_text(json.dumps(result,indent=2)+'\n',encoding='utf8')
if __name__=='__main__': main()
