from PIL import Image
im=Image.open('reference.png')
for nm,x,y,w,h,r in [('heads',210,0,953,144,2),('hand',365,198,152,238,4),('chest',135,110,242,315,3),('side',600,20,160,723,2),('back',980,10,250,736,2),('shoes',115,448,312,303,2),('face',1548,27,350,405,2)]:
 im.crop((x,y,x+w,y+h)).resize((w*r,h*r)).save('check/'+nm+'.png')
