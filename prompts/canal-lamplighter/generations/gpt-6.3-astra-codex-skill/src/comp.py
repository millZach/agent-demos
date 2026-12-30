from PIL import Image,ImageFont,ImageDraw
import sys
def sheet(files,name,size=None,cols=4,bg=(228,228,230)):
 ims=[Image.open(f'check/{n}.png').convert('RGBA') for n in files]
 w,h=size or ims[0].size;can=Image.new('RGB',(min(cols,len(ims))*w,((len(ims)+cols-1)//cols)*h),bg)
 for i,im in enumerate(ims):
  im=im.resize((w,h),Image.Resampling.LANCZOS);can.paste(im,(i%cols*w,i//cols*h),im)
 can.save('check/'+name+'.png')
def match():
 a=Image.open('reference.png').convert('RGB');out=Image.new('RGB',(1510,1618),(229,229,231));out.paste(a.crop((0,0,1510,809)))
 for n,x in [('front',237),('side',610),('back',1035),('left',1370)]:
  im=Image.open(f'check/{n}.png').convert('RGBA').resize((504,822),Image.Resampling.LANCZOS)
  out.paste(im,(x-252,797),im)
 out.save('check/match.png')
if __name__=='__main__':match()
