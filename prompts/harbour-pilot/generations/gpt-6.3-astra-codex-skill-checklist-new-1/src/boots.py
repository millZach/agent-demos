group='07 • Trousers'
legs=[(332,33,570,30,28),(347,35,571,33,34),(362,37,572,35,38),(376,37,572,37.5,43),(390,37,572,38,46),(414,39,572,37.7,45),(440,42,572,37,44),(470,46,571,35,43),(501,49,570,34,41),(532,53,568,33,39),(547,54,568,32,38),(560,55,568,32.5,38.5),(572,56,569,32,38),(584,57,570,33,40),(593,58,571,34,42),(601,59,571,31.5,39),(611,60,572,32,38),(619,61,573,34.6,41),(625,61.6,574,35,41.4),(631,62,574,34.7,40.8),(637,63,574,33,39),(642,63.4,575,30,36),(648,64,576,27,31),(654,65,577,25,29),(671,66,578,23,26)]
for s in (-1,1):
    side=LR(s)
    def legwt(x,y,h):
        return bind(h,(319,'Pelvis'),(343,mix('Pelvis','Thigh'+side,.23)),(398,'Thigh'+side),(524,'Thigh'+side),(565,mix('Thigh'+side,'Shin'+side,.48)),(601,'Shin'+side))
    def pants(i,t,x,y,h):
        g=.79*ga(h-614,48)
        displacement=g*(2.05*cos(.22*h+sin(t*3+.058*h)*1.34)+.79*sin(t*7-.07*h))
        displacement+=.86*sin(5*t+.028*h)+.65*cos(9*t+.041*h)
        return x+displacement*sin(t)-5*sm(h,425,343)*max(sin(t),0),y-displacement*cos(t)+5*sm(h,416,347)*cos(t),h+g*(4.7*sin(t*2+.073*h+s)+3*cos(t*4-.013*h))+1.4*cos(t*2+.057*h)
    lathe('Canvas'+side,legs,18,'pants',legwt,s=s,fn=pants,offset=pi/2,den=1.18,meta=s)
group='08 • Sea boots'
for s in (1,-1):
    side=LR(s)
    def footwt(x,y,h):return mix('Shin'+side,'Foot'+side,sm(h,732,778))
    def toewt(x,y,h):return mix(footwt(x,y,h),'Toe'+side,sm(y,539,515))
    shank=[(664,65,578,25,30),(685,66,578,27.3,33),(700,67,579,26,31.3),(716,68,580,24,29),(732,69,580,21,26),(740,70,580,20,24.5),(749,70,580,19.2,24.3),(758,71,580,19,25),(764,71.3,580,20,26.7),(771,72,578,19.5,29),(778,73,574,20.5,34),(786,74,572,20.5,37),(793,74,565,20,44.7),(798,75,557,19,52),(805,75,557,18,51)]
    def rumple(i,t,x,y,h):
        r=ga(h-765,12)*(.99*sin(t*3+.43*h)+.6*cos(6*t+.01*h))
        return x+sin(t)*r,y-cos(t)*r,h+ga(h-764,14)*sin(3*t+.05*h)*2
    lathe('Upper'+side,shank,20,'boot',footwt,s=s,fn=rumple,den=1.64,meta=s)
    sh=patches[-1]['v']
    tube('Backstay',sh[:,10],.82,4,'welt',footwt,orient=(1,0,0),den=1.31)
    # separately piped return at knee
    lathe('Boot top'+side,[(659,65,578,25,31),(652,65,578,27,33),(651,65,578,29.7,35),(653,65,578,31.2,37.5),(657,65,578,31.1,37.5),(680,66,578,31.2,37.5),(684,66,578,31.7,38),(687,66,578,31.2,37.2),(688,66,578,29.8,36),(687,66,578,26,31)],18,'bootcuff','Shin'+side,s=s,offset=pi,den=1.47)
    # vamp blends to heel through an ankle scoop
    vamp=[(739,556,2,1),(743,558,8,4),(749,559,12,6),(757,559,14,7),(767,560,16,15),(776,569,19,33),(783,566,21,44),(786,558,22.4,50.5),(788,553,23.9,52),(790,552,24.7,54),(793,552,25,56.6),(797,553,25.4,58.6),(803,553,25.1,59.1),(807,553,24,57.8)]
    def bootpoint(y,rx,t,h):
        a=sm(y,568,531)
        x=71+.102*(579-y)+rx*rnd(sin(t),.79)*(.83+.18*a-.10*ga(y-559,14))
        return [x,y,h]
    vr=[]
    for j,(h,y,rx,ry) in enumerate(vamp):
        r=[]
        for t in angles(24):
            q=y-ry*rnd(cos(t),.79)
            p=bootpoint(q,rx,t,h)
            p[2]+=sm(h,787,799)*(1.38*ga(q-533,12)-1.8*ga(q-499,19))
            r.append(p)
        vr.append(r)
    grid('Vamp'+side,reflect(vr,s),'foot',toewt,flip=s<0,den=1.69)
    for which in [-1,1]:
        tab=[[74+which*.43,555,739],[74+which*8,555,743],[74+which*11,555,753],[74+which*16,550,770],[75+which*17,548,778],[75+which*19,553,786],[74+which*18,563,796],[74+which*18,569,805]]
        tube('Quarter seam',tab,.94,5,'welt',toewt,orient=(0,1,0),s=s,den=1.49)
        heel=[(74+which*18,566,804),(74+which*18.5,570,794),(73+which*19.5,580,786),(72+which*17,591,779),(71+which*12.92,600,774)]
        tube('Heel seam',heel,.84,5,'welt',toewt,orient=(0,0,1),s=s,den=1.8)
        for j in range(2):
            oval('Press stud',[73+which*(19.4-j*.44),583+j*6,797-j*5],[1.27,1.12,1.12],6,3,'eyelet',toewt,s=s,den=1.8)
    sole=[]
    for (h,rx,ry) in [(804,24,58),(804,26,60),(806,27.5,60.9),(809,27,60.8),(812,26.5,60.4),(817,26,60),(819,24,58),(818,0,0)]:
        r=[]
        for t in angles(24):
            y=553-ry*rnd(cos(t),.77)
            r.append(bootpoint(y,rx,t,h-7.85*ga(y-565,19)-4.38*ga(y-493,13)))
        sole.append(r)
    grid('Sole'+side,reflect(sole,s),'sole',toewt,flip=s<0,den=1.46)
    for k,(a,b,w) in enumerate([(496,503,15.5),(505,515,21.6),(518,530,23),(533,547,20.25),(578,610,21)]):
        rr=[]
        for h,rd in [(810,.95),(819.5,1),(822,.955),(822,0)]:
            r=[]
            for t in angles(10):
                y=(a+b)*.5-(b-a)*.5*rd*rnd(cos(t),.46)
                r.append([71+.102*(579-y)+w*rnd(sin(t),.58)*rd,y,h-sm(y,512,493)*3.7])
            rr.append(r)
        grid('Lug'+side,reflect(rr,s),'tread',toewt,flip=s<0,den=.78)

