from PIL import Image, ImageDraw
im=Image.open('reference.png')
for n,x,ctr in (('front',0,309),('side',630,772),('back',934,1250),('detail',1540,1840)):
 end={'front':630,'side':934,'back':1540,'detail':2172}[n]
 r=im.crop((x,0,end,724));r=r.resize((r.width*2,1448))
 dr=ImageDraw.Draw(r,'RGBA')
 for i in range(-300,321,20):
  k=(ctr-x+i)*2
  dr.line((k,0,k,1448),(0,250,255,45),1)
  for j in (10,362,704):dr.text((k,j*2),str(i),fill=(0,40,60,225),anchor='mm',font_size=14)
 for i in range(20,721,20):
  dr.line((0,i*2,r.width,i*2),(0,250,255,50),1)
  for j in (0,r.width-30):dr.text((j,i*2),str(i),fill=(5,40,50,210),font_size=14)
 r.save('work/'+n+'.png')
