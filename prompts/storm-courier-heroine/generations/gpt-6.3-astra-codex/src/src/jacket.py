from mesh import *
shirt='08  /  Base layer'
jacket='09  /  Windbreaker'
hood='10  /  Hood'
pull='11  /  Hardware'
def torso(x,y,t):
    if t<245:return 'Chest'
    if t<300:return bw('Chest','Spine',smooth((t-245)/55))
    return bw('Spine','Hips',smooth((t-295)/72))
def foldtex(p,fill,path,line=None,w=.65):
    p.draw(path,fill,line,w)
def fabric(y0,y1,scheme,xrange=(-180,180),res=(740,400)):
    a,b,c,d=scheme
    p=Paint(*res,*[xrange[0],y0,xrange[1],y1],grad(xrange[0],0,xrange[1],0,[(0,a),(.13,b),(.21,c),(.26,d),(.32,c),(.39,b),(.5,a),(.61,b),(.68,c),(.74,d),(.79,c),(.87,b),(1,a)]))
    return p
def lines(p,segments,c,w):
    for seg in segments:p.line(seg,c,w)
def sym(p,fn):
    for s in [-1,1]:
        p.c.save();p.c.scale(s,1);fn(p);p.c.restore()
def arcuv(p,n):return lambda i,j,v:p(j*360/n-180,v[2])
coal=('3b3a44','33343e','2b2b34','201f29')
sun=('ffca30','ffc22c','f5ae1e','cf7c10')
suede=('8b5940','764a35','603821','482815')
honey='b57815';umber='74401b';bronze='985612';noir='14131b';fog='655f64'
p=fabric(155,374,coal,res=(710,480));c=p.c
def paintunder(p):
    p.line('M40 302 Q41 326 47 361','171720',.95)
    p.draw('M18 318 Q52 337 75 309 Q52 331 18 318','1a1923')
    p.draw('M50 312 L84 302 L70 325 L42 337 L60 325','242431')
    p.draw('M104 308 Q154 330 177 329 Q129 327 104 308','181922')
    p.line('M134 306 L132 330 L125 369','1c1c25',1)
    p.line('M1 177 Q22 182 48 172','110f17',.95)
    p.draw('M1 168 L40 175 L12 178 L1 176','1f1e27')
    p.draw('M0 188 L22 180 L11 189 L0 191','16171e')
    p.rect(3,159,90,142,'0e0e1637')
    p.rect(1.45,157,2,143,'16141c')
sym(p,paintunder)
p.draw('M-180 237 L180 240 L180 303 Q137 307 91 304 L14 308 L9 295 L-10 298 L-11 312 L-79 308 L-128 306 L-180 303 Z','12121cc4')
p.draw('M-49 312 Q-24 328 19 325 Q-6 332 -49 312','14151d')
p.draw('M-24 327 Q-1 333 18 332 Q-7 337 -24 327','171823')
p.rect(-180,350,360,26,'3c3c46')
p.rect(-180,349,360,1.2,'16151b')
p.rect(-180,369,360,8,'17161c')
# central silver zipper
p.rect(-2.2,157,4.4,145,'121119')
p.rect(-1.12,157,2.24,142,'878387')
for k in range(158,297,2):p.rect(-1.06,k,1.64,1,'494651')
for k in [159,199]:
    p.draw([(0,k-1),(-2.9,k+3),(-3.6,k+12),(3.6,k+12),(2.9,k+3),(0,k-1)],'aaa3a0','121219',1)
    p.rect(-1.8,k+8,3.6,2.3,'282630')
    p.rect(-1,k,2,7,'524f55','241f1c',.55)
p.line('M-180 158 L180 158','18131e',1.3)
under=[(157.9,0,6,18.1,18.5),(163,0,6,18,18),(175,0,6,19,20),(183,0,6,30,25),(197,0,5,47,34),(216,0,4,54,43),(238,0,4,55,48),(260,0,4,52,45),(278,0,5,47,40),(301,0,4,46.5,39),(316,0,4,46,39),(322,0,5,49,40),(327,0,5,48,40),(336,0,6,55,44),(350,0,7,60,47),(355,0,7,62,48),(366,0,7,64,50)]
def umod(i,a,v):
    t=v[2];v[2]+= (5-8*abs(sin(a))**1.7)*smooth((t-326)/22)
    if i in [11,12]:v[2]+=sin(a*3)*2
    return v
loft(shirt,under,24,torso,lambda i,j,v:p(j*360/24-180,under[i][0]),.66,['15151b','181821'],umod,pi)
# shell with opening, lined edges and elastic waistband
p=fabric(176,307,sun,res=(780,322))
def paintshell(p):
    p.draw('M40 182 Q57 211 56 251 Q58 271 49 283 Q52 267 52 253 Q50 240 52 232 Q52 206 40 182','b87718')
    p.draw('M70 198 L65 215 Q43 246 69 273 L67 291 L107 294 L118 222 Z','94561584')
    p.draw('M117 202 L126 255 L144 281 L128 264 L122 285 L110 246 Z',honey)
    p.draw('M45 286 L39 271 L48 280 L52 255 L51 280 L57 266 L55 295 L26 292 L19 265 L33 289 Z','cb8514')
    p.draw('M42 216 Q28 233 35 267 Q30 244 42 216',honey)
    p.line('M2 217 Q20 215 39 217 L57 222',bronze,1.1)
    p.line('M45 194 L32 213 Q20 230 25 254 L36 286 M15 218 L15 249 L19 265 L25 287','ad7017',.77)
    p.draw('M18 265 Q37 264 52 261 L23 267',honey)
    p.line('M119 233 Q144 227 184 228',bronze,1.1)
    p.line('M132 193 L119 226 Q108 241 125 275',bronze,.89)
    p.draw('M129 191 Q124 216 127 245 Q123 223 122 209 Z','ae6618')
    p.draw('M135 264 L161 293 L151 292 Z M128 283 L144 295 L136 296 Z M164 289 L177 279 L171 293 Z',honey)
    p.line('M180 192 L180 298',bronze,.99)
    p.draw('M0 201 L14 205 L4 210 L0 209','b66e12')
    p.draw('M0 205 Q20 199 47 187 Q22 201 9 201 L0 208','c78619')
    p.draw('M0 178 L40 178 L19 193 L0 198','87450e75')
    p.rect(0,179,2,124,'e99b20')
    p.line('M3 179 L3 302',bronze,.9)
    p.line('M0 179 L0 302','512c13',2.2)
sym(p,paintshell)
p.rect(-180,286,360,20,'e7921077')
p.rect(-180,287,360,17,'ffca30cf')
p.rect(-180,286,360,1.1,'905711')
for a in range(-175,180,14):
    p.draw([(a,287),(a+.4,293),(a+2,302),(a-.2,302),(a-1,295)],'ce8d17')
    p.line([(a+2,288),(a+3.4,301)],'ffe16a',.88)
p.rect(-180,300,360,4,'eda21f')
p.rect(-180,302,360,3,'935619')
def split_shell(name,pr,n,w,tex,ink,back='92551b',mod=None):
    # rings with rolled-in cut edges on both sides of opening
    rows=[]
    for i,(t,cy,r,d,k,g) in enumerate(pr):
        row=[];a0=math.asin((g/r)**(1/k))
        for j in range(n+1):
            a=a0+(2*pi-2*a0)*j/n
            v=A([r*sp(sin(a),k),cy-d*sp(cos(a),k),float(t)])
            if mod is not None:v=mod(i,a,v)
            row.append(v)
        # narrow turnbacks to the inner lining
        for z,j in [(1,0),(-1,-1)]:
            q=row[j]
            row.insert(0 if z>0 else len(row),q+A([z*.9,4,0]))
        rows.append(row)
    def u(i,j,v):
        a=abs(180-clamp(j-1,0,n)*360/n)
        return tex(180-a,pr[i][0])
    grid(name,rows,w,u,ink,False,False)
    for j in [0,-1]:
        r=[[row[j],row[j]+A([1 if j==0 else -1,9,0])] for row in rows]
        grid(name,r,w,back,0,False,False)
    return rows
shell=[(178,5,35,29,1,12),(185,6,51,35,.92,10),(191,6,62,38,.9,8),(201,6,67,42,.86,5),(219,5,65,48,.87,5),(239,4,62,52,.91,6),(254,4,60,51,.88,7),(271,5,55,45.8,.87,8),(282,5,57,43,.84,8.6),(286,5,55,43,.86,8.7),(288,5,55,43,.85,8.7),(299,5,56,43.5,.87,9.2),(303,5,54,42,.88,9.5)]
def folds(i,a,v):
    if 4<=i<=9:
        v[0]+=sin(a*7)*smooth((i-4)/5)
        v[1]+=cos(a*6+.5*i)*smooth((i-4)/5)*1.6
        v[2]+=sin(3*a)*1.3
    return v
rows=split_shell(jacket,shell,32,torso,p,.72,mod=folds)
for i in [0,-1]:
    r=rows[i]
    inner=[v*A([.75,.74,1]) for v in r]
    if i==0:inner=[v+A([0,0,-8]) for v in inner]
    grid(jacket,[r,inner],torso,'995b14',.3,False,False)
# wind hood
p=fabric(153,206,sun,res=(650,176))
def hoodpaint(p):
    p.draw('M-2 195 L24 175 L5 193 Q54 176 79 185 L47 197 L0 201 Z','b06a10')
    p.draw('M0 189 Q28 175 74 183 Q42 184 0 202','fabb20')
    p.draw('M61 177 L84 167 L80 177 L114 169 L179 169 L147 171 L178 174 L130 174 L111 181','9e5a10')
    p.draw('M38 157 L42 168 L54 174 L42 171 M143 181 Q157 185 181 185 L180 187 Q161 187 143 181','b37117')
    p.line('M8 154 L6 171 L6 183 L4 197','ad7012',1.1)
    p.line('M37 158 L42 167 L47 171',bronze,.92)
    p.line('M179 175 Q122 171 90 183',bronze,.85)
    p.rect(0,153,2,53,'dd8a13')
    p.rect(0,153,.9,53,umber)
sym(p,hoodpaint)
p.rect(-180,153,360,3,'ffda57')
p.rect(-180,197,360,9,'ab6412')
pr=[(154,7,49,41,.91,15),(158,7,50,42,.91,14),(169,6,46.5,40,.93,12),(174,5,43.5,38,.92,11),(179,6,48,42,.95,10),(185,7,49,44,.93,8),(193,8,45,44,.94,6),(199,9,40,40,.91,4)]
def hoodmod(i,a,v):
    v[2]+=4.9*max(cos(a),0)**2*smooth(1-i/6)+max(0,-cos(a))**4*(5*smooth(i/6)-2.6)-smooth(i/6)*abs(sin(a))**2*12
    v[1]+=max(cos(a),0)**2*3
    return v
hoodrows=split_shell(hood,pr,28,torso,p,.78,mod=hoodmod)
ri=[v*A([.94,.94,1])+A([0,0,1]) for v in hoodrows[0]]
grid(hood,[hoodrows[0],ri],torso,lambda i,j,v:solid('ffce39' if i==0 else 'a7630e'),.36,False,False)
for s in [-1,1]:
    ball(pull,(20*s,-29.4,167.9),(2.38,1.63,3.4),'Chest','444148',.59,10,5)
    ball(pull,(20*s,-30.5,167.5),(1.7,1.2,2.18),'Chest','67656a',0,8,5)
    path(pull,[(20*s,-32,180,1.32),(23*s,-36,192,1.27),(26*s,-39.6,202,1.15),(27*s,-40.4,209,1.05)],'Chest','2d2c37',.48,n=7)
    path(pull,[(26*s,-40,201,1.9),(27*s,-41,208,2.32),(27*s,-41,209.8,1.87)],'Chest','393642',.52,n=8)
    path(pull,[(26*s,-42,202,.54),(27*s,-43,207,.55)],'Chest','6e6670',0,n=4)
# Inner hood facing
liner=[[v*A([f,f,1])+A([0,0,t]) for v in ri] for f,t in [(1,0),(.84,18),(.35,25)]]
grid(hood,liner,torso,'a66812',0,False,False)
ov,ob,of,ou=objs[hood]
for fi in range(len(of)-60,len(of)):
    of[fi].reverse();ou[fi].reverse()
