from PIL import Image, ImageDraw
im=Image.open('reference.png')
for name,bounds,size,grid in [('head',(490,10,631,130),9,5),('face',(1280,0,1690,400),3,20),('front',(0,0,460,835),2,20),('side',(470,0,670,835),2,20),('back',(680,0,1130,835),2,20),('hand',(350,310,455,440),8,5)]:
 r=im.crop(bounds);r=r.resize((r.width*size,r.height*size));d=ImageDraw.Draw(r,'RGBA')
 for axis in [0,1]:
  for j in range(bounds[axis],bounds[axis+2]):
   if j%grid==0:
    v=(j-bounds[axis])*size
    if axis==0:d.line((v,0,v,r.height),fill=(32,150,250,75));d.text((v,0),str(j),'black');d.text((v,r.height-15),str(j),'black')
    else:d.line((0,v,r.width,v),fill=(32,150,250,75));d.text((0,v),str(j),'black');d.text((r.width-22,v),str(j),'black')
 r.save('checks/'+name+'.jpg',quality=96)
