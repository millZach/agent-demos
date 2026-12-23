from PIL import Image, ImageOps
import sys
a=Image.open('ref/hands/big1.jpg').convert('RGB').crop((430,150,1010,760)).rotate(12); S=Image.new('RGB',(2200,1500))
for im,w,p in ((a,700,(0,0)),(Image.open('out/hands/review_open.png'),1200,(700,0)),(Image.open('out/hands/%s.png'%sys.argv[1]),1100,(0,770)),(Image.open('out/hands/%s.png'%sys.argv[2]),1100,(1100,770))): S.paste(ImageOps.contain(im.convert('RGB'),(w,750)),p)
S.save('out/hands/h_cmp.png')
