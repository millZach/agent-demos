from compare import *
def crop(im,box):
 return im.crop(box)
def pairs(n,rect,crop,fn,size):
 parts=[]
 for b,c in zip(rect,crop):
  a=sheet.crop(b);a=a.resize((c.width,round(a.height*c.width/a.width)),Image.Resampling.BICUBIC)
  parts.extend([a,c])
 grid(parts,*size,n,fn)
pairs(4,[(366,391,507,560),(1050,391,1190,560),(0,391,137,560),(1407,391,1547,560)],[white('palmL'),white('dorsalL'),white('palmR'),white('dorsalR')],'digits',(315,407))
grid(['innerL','outerL','innerR','outerR'],355,452,4,'knuckles')
pairs(4,[(241,520,468,690),(6,520,232,690),(522,451,776,694),(556,66,771,280)], [white('footL'),white('footR'),white('ankle'),white('mantle')],'details',(380,364))
pairs(2,[(1566,13,2153,501),(464,28,683,137)], [white('bust'),white('profile')],'portrait',(681,537))
grid(['front','side','right','back'],560,700,4,'all')
grid(['angle','game','top','rear'],668,688,2,'angles')
