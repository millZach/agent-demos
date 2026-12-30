c.restore();c.save()
palette=dict(skin='f8c9a4',skinlit='ffdbb6',tawny='c28460',lip='d58867',shade='a3694b',bone='ead0ac',linen='efdbc0',cream='f7e7cd',cloth='d6bda0',crease='ac8e71',shadecloth='877157',hair='dfc5a4',hair2='bfa180',hair3='947655',brun='6e533e',forest='414a36',moss='515942',darkgreen='2a3325',seam='20251c',ink='241e1b',coal='292524',sole='332e2b',boot='423c37',welt='554942',charcoal='393431',pants='554034',pants2='674a3b',pants3='382920',patch='674636',hide='ae7448',light='c48a54',saddle='905732',edge='683e24',thread='dfae73',buckle='bd843a',brass='edb55f',gold='ffda81',gleam='fff0b2',bronze='845626',metal='aba8a2',steel='827e7b',silv='e4dfd6',iron='57504a',socket='3b3230',white='fff5dc')
for i,(k,h) in enumerate(palette.items()):
 x=12+28*(i%70);y=2018+28*(i//70)
 rect(x-4,y-4,28,28,h)
 atlas[k]=[x,y,20,20]
from PIL import Image
im.write_to_png('check/paint.png')
Image.open('check/paint.png').resize((size,size),Image.Resampling.LANCZOS).save('Journeyman.png')
json.dump(atlas,open('map.json','w'))
