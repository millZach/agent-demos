group='05 • Sleeves'
armrows=[ # centre of sections on the two arm axes
(146,59,573,4,7),(148,63,573,10,14),(152,66,574,14,20),(159,69,575,18,24),(169,71,576,21,26),(183,75,577,22,28),(198,80,578,23,28),(217,88,582,22.3,27),(231,94,584,22.5,26.2),(238,97,585,23,27),(243,99,585,22,26),(250,102,586,24,28),(256,105,587,23.6,28),(263,108,588,24.8,29),(269,112,588,23.2,29),(274,114,588,22.8,28),(282,119,588,23.9,28.3),(290,123,587,22.6,28),(299,127,587,23.3,27.5),(310,133,587,22,25.8),(322,139,586,22.7,26),(330,143,586,21.5,25),(337,145.5,586,20.7,23)]
cuffrows=[(318,17.5),(317,24),(318,26),(320,27),(323,27),(336,27.5),(342.3,28.27),(345.5,28.5),(347,27),(347,25),(345,22),(341,18),(338,11),(336,0)]
for s in (-1,1):
    side=LR(s)
    def armwt(x,y,h):
        t=h+.47*(abs(x)-106)
        return bind(t,(116,'Clavicle'+side),(158,'UpperArm'+side),(231,'UpperArm'+side),(258,mix('UpperArm'+side,'Forearm'+side,.45)),(284,'Forearm'+side))
    def sleevept(i,t,x,y,h):
        turn=sm(h,147,178)
        rnd=.72*sin(5*t+.033*h)+.57*cos(7*t-.047*h)
        fold=1.57*sin(.33*h+cos(3*t+.054*h)*1.9+sin(t))*ga(h-260,44)
        r=(rnd+fold+.9*ga(cos(t)+1,.01))*turn
        x+=sin(t)*r;y-=cos(t)*r
        dx=(x-armrows[i][1])*turn
        return x-.091*dx,y,h-.428*dx+turn*(2.9*sin(3*t+.047*h+s)+1.4*cos(t+.057*h))
    lathe('Weather sleeve',armrows,18,'sleeve',armwt,s=s,fn=sleevept,offset=pi,den=1.47,meta=s)
    sleeves=patches[-1]['v']
    tube('Flat felled seam',sleeves[3:,0],.59,4,'sleeveWelt',armwt,orient=(0,1,0),den=1.07)
    tube('Set-in seam',sleeves[4],.91,5,'sleeveWelt',armwt,orient=(0,0,1),den=1.21)
    cuff=[]
    for j,(h,r) in enumerate(cuffrows):
        er=[]
        for t in angles(18,pi):
            rad=r*(1+.017*sin(4*t)+.014*cos(3*t))
            er.append([151+.51*(h-349)+rad*.892*sin(t),586-rad*1.054*cos(t),h-rad*.452*sin(t)+.95*sin(t*3)])
        cuff.append(er)
    grid('Turned cuff',reflect(cuff[:10],s),'cuff','Forearm'+side,flip=s<0,den=1.65)
    grid('Turned cuff',reflect(cuff[9:],s),'liner','Forearm'+side,flip=s<0,den=.68)

