from loom import *
from trousers import pouch
def details():
    t=Tile('Belt',360,28,'583629',1.8)
    t.box(0,0,360,28,t.grad(['2c1a16','6d4331','583327','593426','35221b']))
    t.line('M0 3 L360 3','a17356',1.1);t.line('M0 24 L360 24','281712',1.4)
    for k in range(360//30):
        x=k*30
        t.oval(x+6,14,2.2,2.5,'241614');t.oval(x+6,15,1.6,1.2,'815943')
    t=Tile('String',190,44,'d7c6b2',2.25)
    t.box(0,0,190,44,t.grad(['d9b997','e6d4bb','fff1d7','e9d6ba','be9c79','997451']))
    for k in np.arange(0,45,.9):
        dx=random.uniform(-2,2)
        t.line([(0,k),(96,k+dx),(190,k)],random.choice(['faead5','f8e4c8','ae8c6a','c5a580']),.48)
    for k in [12,28,53,89,117,130,145]:
        t.line([(k,0),(k+14,44)],'fcecd2',1.1)
    t.box(0,0,190,2,'997558');t.box(0,42,190,2,'976957')
    t=Tile('Walnut',90,90,'79442a',2)
    t.box(0,0,90,90,t.grad(['a66240','81482c','723d28','613422']))
    for i in range(28):
        x=random.randrange(90)
        t.line([(x,0),(x+random.randint(-2,2),43),(x,90)],'7f482a',.7)
    for r,c,l in [(44,'38221b',1.8),(42,'ac6a49',1.6),(39,'60341e',1.1),(11,'66351f',1.5),(8,'5c301c',1.5)]:
        t.oval(45,45,r,r,None,c,l)
    t.oval(45,45,6,6,'925638','4c2818',1.5);t.oval(44,43,3,1.6,'bb8258')
    m=Chunk('07   Belt  /  kite reel & satchel')
    m.loft([(0,-.5,286,54,44),(0,-1,288,55,46),(0,-1,304,56.5,47),(0,-.5,307,56,46)],'Hips',wrap('Belt',28,[0,3,25,28]),n=28,ex=.81,ink=1,inkcol='2b1b17',capcol='3e261c')
    for ang in [-151,-122,-70,-49,-29,29,49,70,122,151]:
        t=rad(ang);x=56*sp(sin(t),.81);y=46*-sp(cos(t),.81)-1
        c='b39a79' if abs(ang) in (151,29,122) else '855239'
        n=A([sin(t),-cos(t),0]);u=A([cos(t),sin(t),0])
        m.tube([A([x,y,h])+n*z for h,z in [(284,0),(287,1.8),(302,2.7),(309,1.3)]],(2.8,1.7),'Hips',c,axis=u,n=6,ex=.45,ink=.66,inkcol='42281a')
    # forged belt buckle
    def bar(k,l,r,c,dark='2b1c19'):
        m.tube([k,l],r,'Hips',c,n=6,ink=.8,inkcol=dark)
    for i in [-1,1]:
        bar((12*i,-49,287),(12*i,-49.8,305),1.8,'9a8982')
        bar((-12,-49.7,296+9*i),(12,-49.7,296+9*i),1.85,'c9bfb1' if i<0 else '9d9188')
    bar((-12,-51,296),(-4,-51,296),1.5,'cbb8a3')
    bag=bone('Pouch',(53,-35,294),(65,-36,350),'Hips')
    reel=bone('Reel',(-51,-34,294),(-70,-34,351),'Hips')
    pouch(m,'Belt bag',(50,-32,302),(unit([.86,.51,0]),unit([.51,-.86,-.13]),unit([.19,-.05,1])),38,58,17,bag,'Hide')
    for q in [-1,1]:
        m.tube([(q*45,-28,290),(q*51,-34,298),(q*53,-37,312)],(7,4),reel if q==-1 else bag,['69442a','75422c'],axis=(1,0,0),n=8,ex=.66,ink=.78,inkcol='38211a')
    org=A([-70,-40,331])
    ax=unit([1,-.37,.11]);v=unit(cross(ax,[0,0,1]));b=unit(cross(ax,v))
    def tr(z,x,y):return org+z*ax+x*v+y*b
    def cr(z,r,n=22):return [tr(z,r*cos(t),r*sin(t)) for t in np.arange(n)*pi*2/n]
    m.strip([cr(z,r) for z,r in [(-16,26),(-12,28),(0,27),(12,28),(16,26)]],reel,wrap('String',22,[0,4,22,40,44]),capcol='ac825d')
    for q in [-1,1]:
        start=m.start()
        rows=[cr(z*q,r) for z,r in [(14.5,32),(16,34),(20,34),(21,32.8)]]
        ii=m.strip(rows,reel,['4b2819','9e6243','b7764f'],cap=(True,False),capcol='623620')
        m.face(ii[-1],[uv('Walnut',45+45*cos(t),45+45*sin(t)) for t in np.arange(22)*pi*2/22],q<0)
        m.ink(start,.87,'331e16')
    # winding knob, offset on the forward rim
    def knob(a,b0,r,p,col):
        m.tube([tr(z,p,0) for z in [a,a+(b0-a)*.15,a+(b0-a)*.9,b0]],[r*.84,r,r,r*.86],reel,col,n=10,axis=v,ink=.71,inkcol='3c2119',capcol='8e5033')
    knob(-21,-27,5.2,0,['542c1b','804425','9b5635'])
    # stub on exposed tangent and grip
    m.tube([tr(-13,22,0),tr(-12,30,0),tr(-13,36,0)],4,reel,'57321e',n=8)
    knob(-21,2.8,5.6,34,['6a3a25','965638','ab6943'])

