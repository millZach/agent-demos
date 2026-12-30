from PIL import Image,ImageDraw
im=Image.open('reference.png')
for name,cx,W in [('front',267,514),('rside',680,300),('back',1111,514)]:
 a=Image.new('RGB',(2*W,774),'#e3e2e2');a.paste(im.crop((cx-W//2,0,cx+W//2,761)),(0,7))
 b=Image.open('check/'+name+'.png').resize((W,774),Image.Resampling.LANCZOS)
 a.paste(b,(W,0))
 a.save('check/'+name+'2.png')
