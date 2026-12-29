from beside import *
for key,count,f in [('F',12,3),('S',12,3),('B',6,6)]:
    imgs=[render('walk'+key+'%02d'%(i*f)) for i in range(count)]
    w,h=imgs[0].size;cols=4 if count==12 else 3
    strip=Image.new('RGB',(cols*w,h*count//cols),(229,228,228))
    for i,pic in enumerate(imgs):
        strip.paste(pic,(i%cols*w,i//cols*h))
    strip.save('checks/walk'+key+'.jpg',quality=96)
