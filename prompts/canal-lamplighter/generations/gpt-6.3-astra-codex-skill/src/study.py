from PIL import Image,ImageDraw
im=Image.open('reference.png')
for k,b,s in [('side',(540,0,750,180),5),('front',(110,0,350,437),3),('back',(892,0,1160,438),3),('boots',(91,448,366,808),3),('head',(1350,0,1870,620),2),('body',(520,130,695,807),2)]:
 i=im.crop(b).resize(((b[2]-b[0])*s,(b[3]-b[1])*s),Image.Resampling.LANCZOS)
 i.save('check/ref'+k+'.png')
