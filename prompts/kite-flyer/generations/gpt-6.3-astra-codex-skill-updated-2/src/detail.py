from PIL import Image
im=Image.open('reference.png')
for n,box,s in [('face',(1380,16,1814,530),2),('head',(550,14,661,145),8),('body',(110,95,389,387),4),('pants',(90,300,395,761),3),('back',(857,15,1138,380),3),('side',(530,99,668,762),2),('skull',(948,13,1048,110),7)]:
 i=im.crop(box)
 i.resize((i.width*s,i.height*s)).save('work/'+n+'.png')
