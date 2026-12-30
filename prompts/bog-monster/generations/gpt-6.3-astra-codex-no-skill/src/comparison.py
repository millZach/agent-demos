from PIL import Image
src=Image.open('reference.png')
out=Image.new('RGB',(2172,1448), (230,228,228))
out.paste(src,(0,0))
for src,x in [('front',250),('side',744),('back',1298),('face',1860)]:
 im=Image.open('check/'+src+'.png')
 if src=='face':
  im.thumbnail((640,724))
  out.paste(im,(1539,745),im)
 else:out.paste(im,(x-im.width//2,724),im)
out.save('check/compare.jpg',quality=94)
