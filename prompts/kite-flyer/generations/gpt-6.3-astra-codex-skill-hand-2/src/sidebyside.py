from PIL import Image
import os,sys
os.chdir('/path/to/kite')
ref=Image.open('reference.png')
def pair(name,points,files,sz):
 W,H=sz
 sheet=Image.new('RGB',(W*2,H*len(points)),(218,217,217))
 for i,(r,f) in enumerate(zip(points,files)):
  sheet.paste(ref.crop(r).resize(sz,Image.Resampling.LANCZOS),(0,i*H))
  sheet.paste((Image.open('check/'+f+'.png') if type(f)==str else f).convert('RGB').resize(sz,Image.Resampling.LANCZOS),(W,i*H))
 sheet.save('check/pair'+name+'.png')
def crop(name,x,y,w,h):
 img=Image.open('check/'+name+'.png');return img.crop((x-w/2,y-h/2,x+w/2,y+h/2))
pair('face',[(1385,6,1792,392),(560,16,665,116)],['face0',crop('face90',380,252,484,456)],(606,575)) if False else None
pair('portrait',[(1186,0,1994,765)],['face0'],(760,721))
pair('main',[(7,0,485,793),(760,0,1238,793)],['pose0','pose180'],(478,793))
pair('side',[(493,0,725,793)],[crop('pose90',239,396.5,232,793)],(232,793))
pair('boot',[(266,602,409,759)],[crop('pose0',334,687.5,143,157)],(286,314))
pair('kit',[(106,240,386,409)],['hip0'],(537,325))
pair('arms',[(291,91,484,411),(13,91,206,411)],[crop('pose0',381,256,193,320),crop('pose180',97,256,193,320)],(290,480))
pair('h',[(368,282,483,397),(769,282,884,397)],['fingers1_1_0','fingers1_1_180'],(310,310))
pair('hem',[(96,93,396,298),(849,93,1149,298)],['front','back'],(540,369))
