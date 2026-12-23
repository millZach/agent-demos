from PIL import Image,ImageDraw; import glob,os
R='/root/work/alice/tex/'
N=['natural_walnut_veneer','american_walnut_veneer','black_walnut_veneer_02','european_walnut_veneer_04','lacquered_cherry_wood','cherry_veneer','dark_wood','oak_veneer_01','oak_veneer_03','mocha_oak_veneer','kitchen_wood','coated_pine','coated_pine_02','fine_grained_wood','okoume_veneer','ash_veneer','Wood026','Wood049','Wood051','Wood066','Wood094','PaintedWood006A','PaintedWood008C','flamed_black_veneer']
im=Image.new('RGB',(8*240,3*255)); d=ImageDraw.Draw(im)
for i,n in enumerate(N):
    f=(glob.glob(R+n+'/*_diff_2k.jpg')+glob.glob(R+n+'/*Color.jpg'))
    if f:
        a=Image.open(f[0]).convert('RGB'); a.thumbnail((238,238)); im.paste(a,(i%8*240,i//8*255+13))
    d.text((i%8*240,i//8*255),n,fill='white')
im.save('/root/work/alice/out/joinery/tex.png')
