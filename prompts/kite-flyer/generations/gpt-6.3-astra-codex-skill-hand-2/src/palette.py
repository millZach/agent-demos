import re,glob,json
from paint import *
from textile import *
cols=sorted(set(re.findall(r"['\"]([0-9a-f]{6})['\"]",''.join(open(q).read() for q in glob.glob('src/*.py') if os.path.basename(q) not in ['paint.py','textile.py']))))
assert len(cols)<=256
json.dump(cols,open('src/colors.json','w'))
tile=Tile('palette',320,320,'1b1218',f=1)
for i,c in enumerate(cols):
 x=i%16*20;y=i//16*20
 tile.d.rectangle((x,y,x+19,y+19),rgb(c))
for k,t in patches.items():
 if k not in ["eyes","palm","face","palette"]:t.w,t.h=int(t.w*.91),int(t.h*.91)
pack()
