from loom import *
def boneset():
    bone('Root',(0,0,753),(0,-45,753))
    bone('Hips',(0,0,332),(0,0,286),'Root')
    bone('Spine',(0,0,286),(0,3,223),'Hips')
    bone('Chest',(0,3,223),(0,4,133),'Spine')
    bone('Neck',(0,4,133),(0,4,87),'Chest')
    bone('Head',(0,4,87),(0,4,31),'Neck')
    for s in [-1,1]:
        a=side(s)
        bone('Clavicle'+a,(9*s,4,134),(64*s,9,156),'Chest')
        bone('Arm'+a,(64*s,9,156),(105*s,12,230),'Clavicle'+a,(0,1,0))
        bone('Forearm'+a,(105*s,12,230),(154*s,-8,311),'Arm'+a,(0,1,0))
        bone('Thigh'+a,(32*s,0,332),(66*s,-6,509),'Hips',(0,1,0))
        bone('Shin'+a,(66*s,-6,509),(95*s,11,676),'Thigh'+a,(0,1,0))
        bone('Foot'+a,(95*s,11,676),(108*s,-40,742),'Shin'+a)
        bone('Toe'+a,(108*s,-40,742),(115*s,-70,742),'Foot'+a)
def spine(h):
    if h<210:return 'Chest'
    if h<260:return mix('Chest','Spine',(h-210)/50)
    return mix('Spine','Hips',min(1,(h-260)/33))
def coatpaint():
    t=Tile('Neck',160,75,'ffbe92',3)
    t.box(0,0,160,75,t.grad(['ac583c','ef9c6c','ffc094','ffcd9e']))
    def half():
        t.path('M81 0 L80 42 Q76 45 71 37 L50 13 L65 49 L33 12 L28 46 L0 56 L0 0','ba6749')
        t.path('M80 0 L80 35 L76 34 L57 18 L59 32 L42 12 L5 29 L0 34 L0 0','703421')
        t.path('M69 43 L79 66 Q74 65 70 61 L51 60 L69 60 L73 62','94442e')
        t.path('M58 44 L62 58 L55 60 Q61 57 58 44','c87353')
        t.path('M44 30 Q46 55 36 61 L25 72 L0 64 L0 18 L18 9','d27c57')
    t.both(half)
    t=Tile('Knit',320,180,'42393e',1.5)
    t.box(0,0,320,180,t.grad(['352c33','4b4146','42393f','3d353b']))
    t.path('M0 16 L114 12 L160 37 L203 18 L320 15 L320 0 L0 0','261f28')
    t.path('M112 5 Q160 32 214 5 L210 15 Q160 43 106 14','352e36','241923')
    t.path('M103 83 Q145 157 205 100 Q156 162 135 147 L112 176 L22 171 L0 159 L67 166 L80 137','2d252c')
    t.path('M124 131 L165 153 L193 142 L177 153 L154 156 M155 55 L172 96 Q160 77 155 55 M192 85 L176 138 L185 92','211a22')
    t.path('M0 174 Q123 133 183 170 L270 152 L320 159 L320 180 L0 180','302833')
    t=Tile('Canvas',220,162,'d76229',2)
    t.box(0,0,220,162,t.grad(['e87b36','dc6a2f','d4632c','db692e']))
    t.box(0,0,220,162,t.grad([(0,'d9622b'),(.19,'dc6a2e'),(.33,'d96126'),(.45,'ac421e'),(.57,'bd5024'),(.76,'d9682d'),(1,'dc6a30')],(0,0),(220,0)))
    # knife folds, blocked light, hems and top-stitching
    t.path('M4 0 L24 4 L23 24 L40 48 L19 31 L8 79 L0 47','9e3c19')
    t.path('M75 25 L64 58 L45 87 L60 69 L60 117 L41 95 L62 142 L84 142 L84 51','973818')
    t.path('M48 143 L67 111 L57 123 L42 94 L52 127 M48 78 L53 37 L46 55 L42 72 M17 11 L27 37 L19 20','8e3419')
    t.path('M135 12 L167 46 L166 82 L162 65 L166 100 L150 72 L156 109 L143 132 L118 138 L117 48','93361c')
    t.path('M169 140 L150 96 L171 119 L160 113 M191 146 L204 110 L173 145','903819')
    t.path('M0 0 L220 0 L220 48 Q175 47 148 53 L138 41 L85 38 L67 50 Q25 45 0 47',t.grad(['dd712f','da662a','d9662d']),'733016',1.15)
    t.path('M71 22 L53 49 L61 47 M149 19 L156 52 L160 29 M15 0 L22 29 L35 44 L22 6','8c3215')
    t.line('M0 44 Q25 42 67 47 L85 35 L138 38 L148 50 Q175 44 220 45','f68a42',1.05)
    t.line('M0 43 Q25 41 67 46 L85 34 L138 37 L148 49 Q175 43 220 44','a5411b',.75)
    t.path('M10 47 L14 47 L13 145 L9 145 M181 48 L184 48 L186 150 L182 150','ba4a1e')
    for x in (10,181):
        t.line([(x,48),(x+1,146)],'72351b',.88);t.line([(x+1,48),(x+2,146)],'ee8440',.78)
    t.path('M219 46 L220 48 L220 114 L218 63','903818')
    t.box(0,145,220,16,t.grad(['cd5924','e17031'],(0,145),(0,161)),'973715',.9)
    t.line([(0,147),(220,147)],'ed8139',1)
    t.box(0,0,8.8,162,'d9632a','842f17',1.1)
    t.box(0,0,3,162,'ac411e')
    t.line('M7 0 L7 162','fb9046',.85)
    t.line('M1 0 L1 162','59281a',1.8)
    t.line('M0 160 L220 160','f99046',1)
    t.line('M0 161 L220 161','702510',1.25)
    t=Tile('Stand',180,36,'d3632c',2)
    t.box(0,0,180,36,t.grad(['ed7c37','dc682c','c95423']))
    t.box(2,2,176,32,None,'953d1a',1.05)
    t.line('M2 3 L177 3','f9843d',.95)
    t.line('M0 0 L180 0','752b19',1.35)
    t.path('M1 29 L6 11 L11 33 L16 36 M179 29 L174 11 L169 33 L164 36','a43f1e')
    t=Tile('Sleeve',180,124,'d66128',2)
    t.box(0,0,180,124,t.grad(['d96a2e','e07132','de692b','a13e19']))
    def sleeve():
        t.path('M0 16 L16 25 L26 62 L21 38 L35 78 L31 85 L54 94 L43 93 L74 105 L79 125 L0 125','8c3111')
        t.path('M20 23 L34 56 L35 40 L43 76 L33 58','9c3916')
        t.path('M43 107 L64 86 L79 82 L64 89 L59 96 L75 92 L54 106','bf491c')
        t.path('M45 124 L50 107 L72 105 L92 91 L92 124','973812')
        t.path('M92 100 Q79 94 58 93 Q82 93 92 86','f7883f')
        t.path('M76 67 L87 54 L91 55 M49 98 L72 90 L57 97','9d3b17')
    t.both(sleeve)
    t.path('M51 78 Q61 69 74 69 L90 78 L85 74 Q66 62 51 78','973914')
    t.path('M108 70 Q124 75 143 67 Q130 65 108 70','9f3d1a')
    t.path('M90 45 L81 55 L92 49 L105 53','ac441d')
    t.line('M0 18 L180 18','853218',1.5)
    t.line('M0 20 L180 20','ff994e',1.2)
    t.line('M0 21 L180 21','bc501e',.75)
    t=Tile('Roll',176,34,'f68b43',2)
    t.box(0,0,176,34,t.grad(['df6326','ff9c55','fc974e','f48740','b74518']))
    def rol():
        t.path('M0 0 L29 0 L35 9 L52 14 L35 12 Q36 22 51 26 L74 27 L88 29 L88 35 L0 35','a8441b')
        t.path('M0 0 L52 0 Q31 2 29 7 Q20 7 27 25 L46 33 L0 32','cf5c22')
        t.path('M58 5 Q82 2 88 4 L88 6','ffb36a')
    t.both(rol)
    t.line('M0 1 L176 1','7c3016',1.6);t.line('M0 32 L176 32','762c11',1.25)
def jacket():
    coatpaint();m=Chunk('03   Neck  /  jersey')
    m.loft([(0,6,74,17,14),(0,5,87,17.3,15),(0,3,103,17.6,16.3),(0,3,115,18,17),(0,1,123,24,22),(0,-3,128,31,28),(0,-3,137,32,30)],['Head',mix('Head','Neck',.6),'Neck',mix('Neck','Chest',.3),'Chest','Chest','Chest'],wrap('Neck',20,[0,14,35,45,52,61,75]),n=20,ex=.88,ink=.55,inkcol='482021',capcol='bd684d')
    rings=[(0,0,126,24,34),(0,1,130,35,35),(0,0,133,53,36),(0,1,146,64,42),(0,1,175,65,44),(0,0,202,58,44),(0,0,242,47,43),(0,0,263,49,42),(0,0,275,48,41),(0,-1,280,52,46),(0,0,285,51,45),(0,0,296,49,42)]
    m.loft(rings,[spine(r[2]) for r in rings],wrap('Knit',20,[0,11,19,31,55,89,123,148,157,164,169,180]),n=20,ex=.85,
    fn=lambda i,j,p,t,x,y:p+[0,0,max(-y,0)**5*[9,10,11,6,1,0,0,0,0,0,0,0][i]+sin(t*3)*max(0,i-7)*.7],
    cap=(False,True),ink=.78,inkcol='24151a',capcol=['2a1b22','20161e'])
    # bind a narrow rolled edge to the inside of the collar
    returnpath=[]
    for j in range(20):
        t=-pi+2*pi*j/20;x=sp(sin(t),.85);y=-sp(cos(t),.85)
        returnpath.append([24*x,34*y,126+max(-y,0)**5*9])
    m.strip([returnpath,A(returnpath)*[.8,.8,1]+[0,0,-.75]],'Chest','2a1f25',cap=False,reverse=True)
    m=Chunk('04   Ember  /  cropped jacket')
    # Horizontal sections with continuous back, an open centre and returned edges.
    sec=[(27,27,2,115,19),(44,35,3,121,21),(65,42,4,128,22),(77,47,4,136.3,21),(79,51,3,148,20),(73,52,2,162,20.5),(66,52,1,190,20.8),(60,51,0,218,21),(58,50,0,240,21),(60,51,0,253,21),(62,52,0,265,21),(61,51,0,269,21)]
    us=[0,3,10,21,36,51,66,81,96,110,125,141,156,171,186,202,220]
    vs=[0,8,16,22,32,47,76,104,128,145,158,162]
    rows=[];ww=[]
    for i,(w,d,cy,h,gap) in enumerate(sec):
        row=[];ws=[];al=math.asin((gap/w)**(1/.83))
        for j in range(-16,17):
            s=1 if j>=0 else -1
            u=us[16-abs(j)];t=al+(pi-al)*u/220
            x=sp(sin(t),.83);y=-sp(cos(t),.86)
            z=h+max(-y,0)**2*[12,10,9,6,3,0,0,0,0,0,0,-1][i]+min(i,5)*.95*x**2
            if j==0:x=0
            p=[s*x*w,cy+d*y-(1.6 if u<7 else 0),z]
            wt=spine(h)
            if i<=6 and x*w>40:
                f=min(1,(x*w-40)/30)*[.1,.33,.55,.70,.82,.71,.4][i]
                wt={'Chest':1-f,'Clavicle'+side(s):f*.48,'Arm'+side(s):f*.52}
            row.append(p);ws.append(wt)
        rows.append(row);ww.append(ws)
    def tex(i,j,k,l):return uv('Canvas',us[16-abs(l-16)],vs[k])
    m.strip(rows,ww,tex,cap=False,closed=False,reverse=True,ink=1.05,inkcol='4a1c15')
    # folded inside facing, outline along hem / front
    for j in (0,32):
        path=A([r[j] for r in rows])
        wt=[w[j] for w in ww]
        m.tube(path,1.1,wt,'783116',n=5)
    path=A(rows[-1]);m.tube(path,1,[ww[-1]] if False else ww[-1],'632814',n=5)
    for i in [0,len(rows)-1]:
        inn=[]
        for p in rows[i]:inn.append(A(p)*[.83,.81,1]+[0,0,-1 if i else 1])
        m.strip([rows[i],inn],[ww[i]]*2,'6f2c18',cap=False,closed=False,reverse=i!=0)
    # facing along the vertical placket
    for j in [0,32]:
        outer=A([r[j] for r in rows]);inner=outer.copy()
        inner[:,1]+=np.array([5,6,6,7,7,8,8,9,11,10,9,8])
        inner[:,0]*=.957
        m.strip([outer,inner],[[w[j] for w in ww]]*2,'923513',closed=False,cap=False,reverse=j==32)
    # stood collar
    rr=[]
    for i,(w,d,cy,h) in enumerate([(30,33,2,104),(31,34,2,106),(30,39,-1,116),(31,43,-4,125),(31,52,-8,129)]):
        r=[]
        for j in range(-11,12):
            a=pi-abs(j)*(pi-[.57,.58,.63,.72,.75][i])/11
            r.append([np.sign(j)*w*sin(a),cy-d*cos(a),h+(1+cos(a))*[4.5,4.5,4.5,5,6][i]+max(0,abs(j)-9)*[2.3,2.3,3,3.7,4.7][i]])
        rr.append(r)
    m.strip(rr,'Chest',wrap('Stand',22,[0,3,16,31,36]),closed=False,cap=False,reverse=True,ink=.88,inkcol='451e16')
    inn=A(rr)*[.943,.93,1]+[0,0,.4]
    m.strip(inn,'Chest',['9b421e','a9411c','883619','73301b'],closed=False,cap=False,reverse=False)
    m.strip([rr[0],inn[0]],'Chest','f38841',closed=False,cap=False,reverse=False)
    for j in [0,-1]:
        m.tube([row[j] for row in rr],.74,'Chest','642618',n=5)
        # bias-cut insert anchors collar tip to the front placket
        c=A([row[j] for row in rr[1:]])
        d=A([row[j] for row in rows[1:5]])
        m.strip([c,d],'Chest','a8441b',cap=False,closed=False,reverse=j==0)
        m.strip([c,d],'Chest','a8441b',cap=False,closed=False,reverse=j!=0)
    for s in [-1,1]:sleeve(s)
def sleeve(s):
    a=side(s);m=meshes['04   Ember  /  cropped jacket']
    arm='Arm'+a;low='Forearm'+a;cl='Clavicle'+a
    # arm section oriented from inside armpit toward front, outside, back
    rr=[(58,8,145,13,21),(62,8,150,22,27),(67,8,153,25,31),(72,9,159,27,33),(78,10,174,27,32),(84,10,185,26,31),(88,10,189,29,33),(93,11,194,27,32),(94,11,200,25,30),(100,12,207,29,32),(102,12,215,28,31),(104,12,218,25,29),(104,12,229,22,26)]
    ws=[mix(cl,arm,.45),mix(cl,arm,.52),mix(cl,arm,.7),mix(cl,arm,.82),arm,arm,arm,arm,arm,arm,mix(arm,low,.13),mix(arm,low,.2),mix(arm,low,.42)]
    def pipe(rr,vs,ws,tex,n):
        rows=[]
        for i,(x,y,h,w,d) in enumerate(rr):
            row=[]
            for j in range(n):
                t=j*2*pi/n
                u=-cos(t);v=-sin(t)
                ang=rad(28 if tex=='Sleeve' else 32)
                r=1+.02*sin(t*3+i*.76)
                z=h-w*u*sin(ang)*r+(.8*sin(t*3+i*.6))
                row.append([s*(x+w*u*cos(ang)*r),y+d*v*r,z])
            rows.append(row)
        m.strip(rows,ws,wrap(tex,n,vs),ink=.88,inkcol='442017',capcol=['b3441d','893719'])
    pipe(rr,[0,10,16,24,44,56,61,68,76,86,95,105,124],ws,'Sleeve',16)
    rr=[(102,12,216,25,29),(104,12,218,28,31),(106,12,222,29,32),(108,11,228,27,30),(111,10,232,28,30),(113,9,236,27,28),(114,9,238,24,26)]
    pipe(rr,[0,3,8,16,23,30,34],[mix(arm,low,t) for t in [.2,.24,.3,.46,.63,.74,.8]],'Roll',16)

