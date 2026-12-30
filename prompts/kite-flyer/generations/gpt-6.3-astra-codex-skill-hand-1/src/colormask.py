from pathlib import Path
p=Path("feature_colors.py")
s=p.read_text().replace('shifts={}',"""def maskmed(arr,key):
 x0,y0,x1,y1={'thenar':(64,318,98,350),'laces':(118,651,157,713),'sole':(100,739,150,751)}[key]
 part=arr[y0:y1,x0-17:x1-17];r,g,b=np.moveaxis(part,-1,0)
 sel={'laces':(r>160)&(r>1.5*g)&(g>1.7*b),'thenar':(r>145)&(r>1.23*g)&(r<236),'sole':r<100}[key]
 return np.median(part[sel],axis=0)
shifts={}""").replace(" shifts[k]=lab(test)"," if k in ['thenar','laces','sole']:orig=maskmed(ref,k);test=maskmed(rnd,k)\n shifts[k]=lab(test)")
p.write_text(s)
