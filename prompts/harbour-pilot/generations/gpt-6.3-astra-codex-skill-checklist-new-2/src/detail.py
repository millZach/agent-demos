from PIL import Image,ImageDraw
im=Image.open('reference.png')
for n,x0,y0,w,h,k,step in [('profile',500,10,128,117,8,5),('face',1356,48,260,310,4,10),('hands',0,314,120,135,7,5),('feet',480,634,158,196,6,10),('backhand',675,310,132,144,6,5)]:
 out=im.crop((x0,y0,x0+w,y0+h)).resize((w*k,h*k))
 d=ImageDraw.Draw(out,'RGBA')
 for x in range(0,w,step):
  d.line((x*k,0,x*k,k*h),fill=(10,80,100,80));d.text((x*k+1,6),str(x if n=='profile' else x-130 if n=='face' else x+x0),fill='black')
 for y in range(0,h,step):
  d.line((0,y*k,w*k,y*k),fill=(10,80,100,80));d.text((2,y*k+1),str(y+y0),fill='black')
 out.save('checks/'+n+'.png')
