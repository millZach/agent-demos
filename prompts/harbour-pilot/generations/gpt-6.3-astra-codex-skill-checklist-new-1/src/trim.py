group='09 • Watch scarf'
# two layered folds falling around the throat
def scarfpt(i,t,x,y,h):
    return x*1.057+.65*sin(7*t),y+1.3*cos(t*4+i*.35)-10.6*sm(cos(t),-.28,1)+5.1*max(-cos(t),0)+1.52*ga(cos(t)+.66,.29),h+12.25*cos(t)+2.65*max(-cos(t),0)-5.7*abs(sin(t))-3.7*max(-cos(t),0)-3.6*sm(i,5,1)*max(cos(t),0)+1.4*sin(3*t+.86*i)+2.2*sin(t)
lathe('Loop',[(121,0,562,24,22),(121,0,562,31,34),(123,0,562,32,36),(126,0,562,33,36),(128,0,562,32,35),(131,0,562,34,39),(136,0,561,34,40),(140,0,561,33,39),(143,0,561,31,38),(146,0,561,29,36),(147,0,561,23,27)],26,'scarf','Chest',fn=scarfpt,offset=pi,den=3.09,meta=0)
for s in (1,-1):
    side=LR(s);drop=0 if s>0 else 9
    def sw(x,y,h):return mix('Chest','Scarf'+side,sm(h,151,212))
    def endpt(i,t,x,y,h):
        return x+.76*sin(t*2+h*.061),y+2.6*sm(h,198,226)+.27*(x-(24+i*.7))+1.01*sin(3*t+h*.047),h-.23*(x-25)
    lathe('End'+side,[(128,25,543,6,6),(135,24,531,8,7),(143,24,521,9,7.6),(154,24,516,9,7.8),(169,25,511,10,8),(184,26,507,11,7),(204,27,503,11.8,6.7),(220,30,502,12.7,6),(225+drop,31,502,12.7,6),(227+drop,31,502,12.4,5.5),(228+drop,31,502,0,0)],14,'scarf',sw,s=s,offset=pi,expo=.7,fn=endpt,den=2.75,meta=s)
    for k in range(9):
        x=20+2.77*k;y=504+.19*(x-30);h=226+drop-.19*(x-25);dx=1.5*sin(k*.93)
        tube('Tassel',[(x,y,h-3),(x,y-1,h+5),(x+1.9,y+.73,h+16),(x+1.4+dx,y+dx+1.9,h+27+3.32*sin(k*2.68)),(x+2+dx,y+dx+2,h+29+3.32*sin(k*2.68))],[1.2,1.46,1.36,1.44,.33],5,'fringe','Scarf'+side,s=s,orient=(1,0,0),den=1.65)
group='10 • Fittings'
# leather suspension and cast brass frame
for s in (-1,1):
    tube('Cord',[(1.63*s+1,509,193),(7*s+1,511,182),(14*s+1,515,165),(19*s,518,147),(22*s,524,140)],1.12,6,'brown','Chest',orient=(1,0,0),den=2.1)
    tube('Belt loop',[(24,519,279),(26,515,283),(27,515,294),(29,516,305),(30,519,310),(30,526,310)],[3.8,4.1,4.4,4.2,4.2,3.5],8,'leather','Pelvis',s=s,ellip=.65,den=2.3)
    tube('Keeper piping',[(23,513,282),(24,512,289),(26.4,513,307)],.44,4,'seam','Pelvis',s=s,den=1.6)
def ringframe(name,x,y,h,rx,rz,rad,tn,tex,w):
    path=V([[x+rx*rnd(sin(t),tn),y,h-rz*rnd(cos(t),tn)] for t in angles(16)])
    tube(name,path,rad,6,tex,w,orient=(0,1,0),den=2.3)
ringframe('Belt clasp',2,512.4,295.5,10.2,11.6,2.06,.35,'brass','Pelvis')
tube('Tongue',[(-11,511,296),(-8,510,296),(-3,510,296)],1.18,6,'gold','Pelvis',orient=(0,1,0),den=2)
for x in [16,37,44]:
    oval('Rivet',[x,518+.12*x,295],[1.2,1.22,1.2],6,3,'eyelet','Pelvis',den=1.62)
ringframe('Lanyard ring',1.7,509,194,2.42,2.47,.67,1,'gold','Whistle')
def whistle(i,t,x,y,h):return x,y+.065*(h-197),h
lathe('Boatswain call',[(195.8,2,509,0,0),(196.4,2,509,3.12,2.9),(197,2,509,3.8,3),(200.4,2,509,3.5,3),(202.7,2,509,2.8,2.62),(212.5,2,509,2.89,2.8),(213,2,509,3.26,3),(214.6,2,509,3.28,3),(215.1,2,509,2.81,2.8),(215.1,2,509,0,0)],10,'brass','Whistle',fn=whistle,den=3.72)
oval('Fipple',[2,506.75,203],[2.45,.66,1.57],8,4,'matte','Whistle',den=3.4)
# instrument sleeve + keeper
tube('Suspension',[(39,521,290),(42,515,295),(44,510,306),(45,509,317),(48,509,329)],[5,5.5,5.2,5.36,5.9],8,'brown','Glass',ellip=.54,den=1.7)
def glass(i,t,x,y,h):
    return x+.135*(h-312),y+.012*(h-312),h-.146*(x-45)
for name,tex,pr in [
('Draw tube','brass',[(312,0),(312,7.7),(313,8.1),(315,8),(316,6.1),(318,6.1),(319,7.52),(320,6.7),(341,6.7),(342,8.4),(399,8.4),(400,9.79),(402,9.75),(403,8.94),(403,0)]),
('Barrel wrap','leather',[(338,8.1),(339,9.85),(342,10.26),(343,9.31),(348,9.3),(351,9.7),(376,9.7),(381,9.27),(382,10.1),(385,10.2),(387,8.09)]),
('Foot ring','brass',[(385,8.7),(386,9.65),(388,9.5),(390,8.71)]),
('Collar ring','eyelet',[(343,9.),(344,10.22),(346,10.4),(347,9.)])]:
    lathe(name,[(h,45,506,r,r) for h,r in pr],12,tex,'Glass',fn=glass,den=2.25,offset=pi)
# Rope: four differently hung bights and a short lashing
group='11 • Coiled line'
for k in range(4):
    rr=[]
    for t in angles(30):
        x=-(44+3.2*k+(14+1.17*k)*sin(t)-3.75*sin(2*t+.5*k)-4.52*cos(t))
        y=513-3.54*k-(3.23+.78*k)*sin(t+.22)+2.6*cos(t*2)
        h=348+k*4.9-(49+4.94*k)*cos(t+.19)
        rr.append([x,y,h])
    tube('Bight',rr,4.71,7,'hemp','Hawser',orient=(0,1,0),den=1.88,meta=k)
tube('Lashing',[(-41,518,287),(-41,506,293),(-44,492,294),(-46,486,302),(-49,488,312),(-52,509,318)],[3.7,3.74,4.2,4.4,4.6,4.2],7,'hemp','Hawser',orient=(1,0,0),den=2.1,meta=4)

