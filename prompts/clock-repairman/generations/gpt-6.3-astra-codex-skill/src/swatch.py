# Named pigments and atlas tiles. V runs down the page.
colors=dict(sclera='c7b8aa',ink='211a18',line='302320',soft='674336', crease='9e6550',skin='f6c7a2', skinHi='ffdbb4',tan='df9e76',shade='b68161',deep='80513e',ear='c78d69', mouth='6c312b',tongue='c96d5f',tooth='fff6e7',white='fffcf6',
lacquer='212020',tire='302b26',leash='443730',jet='16161a',glass='3f4043',shine='787675',
hair='dfc7aa',root='94816b',root2='776859',hmid='b19a80',hlite='edd4b4',hshade='c2a78c',hdeep='59483a',ash='d2b697',brow='81735e',
green='404938',grhi='48523f',grmid='394232',grsh='2a3125',grlo='20261b',grseam='303327',
linen='eddac3',lit='f8e6d0',fold='b49e86',fold2='d5c0a8',seam='7f6a54',ivory='f2e0ca',
hide='ac774a',belt='a67040',hidehi='cb9159',hideedge='815732',hidedk='633e24',hideink='422c1f',stitch='e0ab68',
brass='c69b57',gold='e1bb77',flash='f6d993',glow='fff0c6',metal='9a703d',ochre='815427',bronze='624524',
tool='a8a5a2',steel='767573',silver='d6d5d3',bright='eceae2',iron='575554',rope='e9d4b0',ropesh='b0906d',
umber='533e33',cloth='564034',knee='604536',clfold='403027',cldeep='372820',clseam='402e26',clhi='67493a',
boot='3c3834',bootlo='2c2825',boothi='4a4540',rubber='433d37',sole='413b34', welt='575047',bootstitch='726553',laces='4e4840')
tiles={'hand':(0,0,512,512),'arm':(512,0,256,256),'hair':(512,256,256,512),
'face':(768,0,640,640),'ear':(1408,0,192,320),'iris':(1600,0,128,128),'lens':(1728,0,320,320),
'under':(1408,320,640,320),'neck':(0,512,512,384),'lid':(1600,128,128,192),
'sleeve':(512,768,512,512),'vest':(1024,640,1024,512),'brown':(0,896,512,896),
'pad':(512,1280,256,384),'pouch':(768,1280,256,256),'flap':(768,1536,256,256),
'leather':(1024,1152,512,512),'coil':(1536,1152,256,256),'stud':(1792,1152,128,128),'toe':(1536,1408,512,256),'wrench':(1920,1152,128,256),
'strap':(768,640,256,128),'cuff':(0,1792,512,256),'shirt':(1024,1664,512,384),'belt':(1536,1664,512,256)}
pig={k:((528+i%15*32)/2048,1-(1810+i//15*32)/2048) for i,k in enumerate(colors)}
def uv(k,u,v):
 x,y,w,h=tiles[k]
 return ((x+4+(w-8)*u)/2048,1-(y+4+(h-8)*v)/2048)
