"""Cut the effects from local Sound takes. Run here with python -B effects.py."""
from edit import *
import csv

D=[0,60,0.48,2.16,0.92,0.61,1.04,0.82,0.95,4.43,12.25,2.78,4.78,5.61,1.42,3.29,1.15,0.22,0.86,0.19,0.68,0.32,0.64,0.12,7.4,0.79,1.48,1.24,34.4,3.7,33.58,0.44,0.38,0.26,4.35,0.66,0.62,0.42,0.68,1.59,2.6,0.48,0.24,0.75,0.42,5.52,1.93,1.2,0.17,1.93,1.09,1.04,1.24,0.8,0.69,2.92,0.5,0.85,0.32,0.49,4.24,2.38,1.51,2.97,0.73,1.54,0.34,0.78,0.23,2.85,0.88,0.37,4.05,0.63,0.095,0.56,2.06,5.37,1.03,1.37,1.13,8.08,0.26,0.39,1.84,0.48,1.87,0.25,0.51,0.82,2.55,0.77,1.32,0.22]
# Ranges in source seconds. Speeds below unity lower the weight of the contact.
B=ROOT/'b'
B.mkdir(exist_ok=True)
def name(n):
    if isinstance(n,str):return n
    return ids[abs(n)]+('_r' if n<0 else '')
def cut(n,a=0,b=100,r=1,h=13200,l=38,at=.008,tail=.05):
    return take(name(n),a,b,r,l,h,at,tail)
def blend(n,*layers):
    y=np.zeros((sample(D[n]),2))
    for x,start,level in layers:add(y,x,start,level)
    return y
def drift(x,rate0,rate1,d):
    u=np.arange(sample(d))/sample(d)
    src=(rate0*u+(rate1-rate0)*u**2/2)*len(x)/((rate0+rate1)/2)
    return np.column_stack([np.interp(src,np.arange(len(x)),v) for v in x.T])

def effect(k):
    # A tuple supplies the contact time in the edit before alignment.
    if k==1:return read(name(k))
    if k==2:return blend(k,(cut(-2,.255,.70,1.12,10400,120,.002),0,0),
                                (cut(2,.332,.645,.86,7850,180,.002),0,-6))
    if k==3:return cut(3,.21,2.78,1.1,9800,100,.1,.15)
    if k==4:return cut(-4,.183,.86,.75,4350)
    if k==5:return cut(-5,.185,.94,1.13,8500,140,.05)
    if k==6:return cut(6,.72,1.6,.85,9500,105,.035)
    if k==7:return cut(7,.34,1.26,1.08,5000),.055
    if k==8:return cut(-8,.15,1.23,1.15,10400,520,.08)
    if k==9:return cut(9,.61,5.04,1,5400,210,.24,.25)
    if k==10:return read(name(k))
    if k==11:return cut(-11,0,2.9,1,9500,100,.25,.33)
    if k==12:
        # Short squeak leads into a longer run of line. Separate rolling details.
        return blend(k,(cut(-12,.04,1.84,.71,3850),0,0),
          (cut(7,.5,1.38,.54,3400),.51,-7),
          (cut(15,.18,3.54,.79,3800,220,.3,.25),.45,-6),
          (cut(4,.295,.8,.86,2600),3.26,-10))
    if k==13:return cut(13,.285,6.03,1,8000,46,.22,.32)
    if k==14:return cut(14,.30,1.82,1,8100,110,.045)
    if k==15:return cut(15,.2,3.63,1,8200,90,.045,.1)
    if k==16:return cut(16,.085,1.26,1,6700)
    if k==17:return cut(17,.1,.48,1,7000),.055
    if k==18:return cut(18,.48,1.52,1.14,7900)
    if k==19:return cut(19,.18,.58,1,7500),.06
    if k==20:return cut(20,.094,.94,1,6800),.076
    if k==21:return cut(21,.32,.77,1.12,6200),.031
    if k==22:return cut(22,.52,1.24,1,8800)
    if k==23:return cut(23,.035,.41,.96,11400,100,.004),.0625
    if k==24:return drift(cut(24,0,7.2,1,7350,150,.07,.28),1.18,.74,D[k])
    if k==25:return cut(-29,.19,1.12,.98,9000,130)
    if k==26:return cut(26,.32,1.88,1.04,5600,65,.015,.17),.072
    if k==27:return cut(27,0,1.385,1.08,5400,110,.006,.13),.037
    if k==28:return read(name(-28))
    if k==29:return cut(-29,1.07,4.8,1,8200,135,.06,.18)
    if k==30:return read(name(k))
    if k==31:return cut(31,.415,1.03,1,5300),.08
    if k==32:return cut(31,.4,.98,1.22,2600,95),.078
    if k==33:return cut(33,.238,.72,1,3500),.077
    if k==34:return cut(34,.58,5.26,1,5200,50,.18,.24)
    if k==35:return cut(-65,.36,.795,.61,6300,280,.04,.08)
    if k==36:return cut('a07_nod_r',1.02,1.60,.85,1150,50,.12,.12)
    if k==43:return cut(43,.12,1.035,1.13,9500,160,.04)
    if k==44:return cut(-44,.78,1.30,.93,8400,190),.075
    if k==45:
        # Keep the pre-load, avoid the regular ending and the large final clank.
        return blend(k,(cut(-45,.42,1.59,.45,690,37,.22,.48),.53,-14),
          (cut(-60,.08,2.48,.46,3300,44,.53,.66),.18,-1),
          (cut(-69,.57,1.74,.49,900,35,.32,.51),2.88,-4))
    if k==46:return cut(-46,.27,1.72,.76,5400,90,.1,.2)
    if k==47:return blend(k,(cut(-47,.16,1.05,.74,2300,80,.045,.11),0,-7), (cut(-65,.55,1.39,.68,4900,130,.10,.18),0,0))
    if k==48:return cut(-48,.097,.43,.94,3700),.062
    if k==49:return blend(k,(cut(-49,.52,1.30,.56,510,35,.12,.21),.11,-9),(cut(-60,.39,1.12,.39,1700,43,.15,.17),0,0))
    if k==50:return blend(k,(cut(-50,.715,1.26,.53,1100,35,.09,.16),.03,-3),(cut(-60,1.0,1.71,.66,2200,46,.12,.14),0,0))
    if k==51:return blend(k,(cut(-51,.055,.65,.59,2600,48,.14,.14),0,-2),
                              (cut(-69,1.89,2.56,.68,1900,44,.1,.19),.06,0))
    if k==52:return cut(52,.21,1.49,1,9500,105,.08,.11)
    if k==53:return cut(53,.28,1.19,1.1,10500,140)
    if k==55:return cut(55,.395,3.44,1,9800,270,.19,.16)
    if k==56:return cut(-50,1.88,2.215,.69,1270,40,.1,.14)
    if k==57:return blend(k,(cut(-47,.2,.95,.89,2100,63,.05,.13)[::-1],0,-7),(cut(-65,1.02,1.54,.6,4700,135,.08,.12)[::-1],0,0))
    if k==58:return cut(44,.229,.66,1.08,6600,230),.043
    if k==59:return cut(59,.12,.51,.8,5800,290,.04,.045)
    if k==60:return blend(k,(cut(-69,1.14,3.34,.52,1210,39,.3,.5),0,0),
                              (cut(-60,.25,2.28,.56,1780,42,.21,.44)[::-1],.34,-2))
    if k==61:return blend(k,(cut(-61,.65,1.48,.45,940,47,.24,.35),.3,-10),(cut(-46,.38,1.34,.4,2800,52,.17,.19),0,0))
    if k==62:return cut('a05_water_r',.09,1.99,1.24,9300,170,.04,.24)
    if k==63:return blend(k,(cut(77,3.04,4.38,.56,860,38,.23,.32),.23,0),
                              (cut(-46,1.43,2.89,.49,1300,47,.26,.42),0,-5))
    if k==64:return cut(64,.12,.93,.99,6800)
    if k==65:return cut(-65,.29,1.83,1,6900,120,.08,.17)
    if k==66:return cut(66,.145,.55,1,5000,140),.17
    if k==67:return cut(67,.175,.97,1,4600,80,.025,.11)
    if k==68:return cut(-44,.784,1.21,1.15,10600,225),.057
    if k==69:return blend(k,(cut(-69,.52,3.41,1.02,1900,38,.28,.26),0,0),
                              (cut(-45,.16,1.36,.46,1300,39,.18,.26)[::-1],.16,-6))
    if k==70:return cut(-70,.08,1.16,1.21,8700,130,.038,.1)
    if k==71:return cut(71,.163,.539,1.02,7100,145,.03,.035)
    if k==72:return blend(k,(cut(77,3.25,6.35,.79,1450,42,.28,.48)[::-1],.05,-5),
                              (cut(-72,.05,1.10,.39,1600,48,.25,.4),.54,-9),(cut(-60,.31,2.11,.45,2500,56,.31,.41),0,-1))
    if k==73:return cut(-75,.12,.493,.6,6400,180,.055,.085)
    if k==75:return cut(-75,.12,.56,.78,8000,200,.056,.083)[::-1]
    if k==76:return blend(k,(cut(-76,.24,.88,.52,4700,110,.06,.16),0,0),
                                (cut(69,1.78,2.77,.79,3600,150,.08,.14),.76,-4),
                                (cut(76,.424,.58,.65,2600,66,.02,.05),1.79,-4))
    if k==77:return blend(k,(cut(77,1.27,6.37,.95,1610,40,.23,.37),0,-5),(cut(-46,.32,2.55,.42,2300,65,.29,.4)[::-1],0,-2))
    if k==78:return blend(k,(cut(-50,.715,1.26,.55,1240,36,.11,.16)[::-1],0,-2),(cut(-60,1.53,2.13,.58,1950,45,.10,.18)[::-1],0,0))
    if k==79:return cut(-79,.13,1.67,1.11,7600,135,.09,.17)
    if k==80:return cut(-51,.095,.605,.452,1690,39,.17,.13)[::-1]
    if k==81:return cut(-81,0,8.37,1.03,8600,140,.13,.29)
    if k==82:return cut(44,.194,.54,.78,8400,165),.104
    if k==83:return cut(-83,.132,.55,.68,1450,38),.078
    if k==84:return cut(26,1.89,4.16,1.16,6100,95,.09,.08)
    if k==85:return cut(85,.084,.71,1.07,8300,160)
    if k==86:return cut(27,1.68,3.89,1.17,7000,118,.07,.1)
    if k==87:return cut(-87,.202,.46,.82,4800,134),.052
    if k==88:return cut(-88,.18,.78,1,6100,136,.035,.065)
    if k==89:return cut(16,1.48,2.57,1.18,6300,73)
    if k==90:return cut(9,5.09,7.93,1,5700,178,.17,.23)
    if k==91:return cut(91,.024,.804,1.01,7200,170,.06,.07)
    if k==92:return cut(-81,7.45,8.99,1.14,6200,380,.09,.22)
    if k==93:return cut(93,.262,.66,.69,10400,103,.005),.041
    raise ValueError(k)

def click(id):
    c=int(id.split('_')[2][1])
    speed,h={1:(.96,12800),2:(.8,5400),3:(.68,5700),4:(.87,9250),5:(1,11800)}[c]
    x=cut(id+('_r' if c==2 else ''),0,.66,speed,h,126,.003,.015)
    # Index of first primary contact. Keep small preparatory rubbing at its own level.
    edge=np.flatnonzero(np.max(abs(x),axis=1)>=abs(x).max()*.18)[0]
    y=x[edge-sample(.12):edge+sample(.24)].copy()
    y=fades(y,.06,.09)
    return y,.12

# Two wet sheets come off the far strand. Keep individual files so picture
# can move any of the four pin contacts independently of the cloth or landings.
def sheet_take(stem):
    def piece(name, a, b, speed, lo, hi, attack=.005, tail=.045):
        return take(name,a,b,speed,lo,hi,attack,tail)

    def stack(seconds,*layers):
        y=np.zeros((sample(seconds),2))
        for x,start,d in layers:
            add(y,x,start,d)
        return y

    snaps={
        'b54_corner1':('c3_pine',1.035,5500),
        'b54_free1':('c4_oak',.895,4750),
        'b54_corner2':('c5_cedar',.92,6100),
        'b54_free2':('c2_ash',1.16,4700)}
    if stem in snaps:
        alt,speed,top=snaps[stem]
        raw,mark=click('b74_click_'+alt)
        # Keep a trace of spring. Omit the long clasp on the ash take.
        x=scale(fs(raw,mark-.013,mark+(.048 if alt=='c2_ash' else .106)),speed)
        x=tone(fades(x,.004,.021),310,top)
        attack=np.flatnonzero(np.max(abs(x),axis=1)>=abs(x).max()*.18)[0]
        i=sample(.01)
        return fades(pad(x[attack-i:],.105),.002,.015),.01
    if stem in ('b54_recoil1','b54_recoil2'):
        first=stem.endswith('1')
        # Keep the rope's first vibration and damp the pitched ring.
        speed=.79 if first else .68
        twang=piece('b54_recoil_r',.126,.3,speed,94,1880,.006,.132)
        fibre=piece('b52_rope',.46 if first else .86,.82 if first else 1.22,
                    1.17 if first else 1.1,240,3700,.015,.135)
        return stack(.34,(twang,0,-1.5),(fibre,.006,0)),.015 if first else .018
    if stem=='b54_slip':
        return stack(1.52,
            (piece('b71_peel',.17,.51,.98,240,5300,.025,.13),0,-2),
            (piece('b06_sheet',1.08,1.575,.93,155,4200,.04,.19),.156,0),
            (piece('b24_flutter',2.71,3.65,.855,170,3300,.113,.38),.41,-5)),.105
    if stem=='b54_slip2':
        return stack(1.59,
            (piece('b70_cuff_r',.24,.825,1.06,260,5200,.038,.18),0,-4),
            (piece('b14_cracks',.99,1.45,.66,125,3800,.07,.235),.135,0),
            (piece('b06_sheet',.72,1.397,.665,120,3200,.2,.22)[::-1],.55,-4)),.049
    if stem=='b54_yard1':
        return stack(.41,
            (piece('b54_slip',.435,.80,.95,100,2150,.006,.13),0,0),
            (piece('b87_pat_r',.224,.46,.82,150,3200,.005,.116),.014,-3),
            (piece('b53_squeeze',.62,.96,1.03,350,2900,.017,.18),.043,-13)),.028
    if stem=='b54_yard2':
        return stack(.44,
            (piece('b20_bundle',.121,.48,.84,92,1950,.009,.13),0,0),
            (piece('b02_snap_r',.258,.533,.83,165,2750,.008,.15),.038,-4),
            (piece('b53_squeeze',.42,.77,1.10,450,2700,.018,.14),.075,-13)),.060
    raise ValueError(stem)

if __name__=='__main__':
    path=ROOT/'cues.csv'
    with path.open(encoding='utf-8') as f: header,*rows=csv.reader(f)
    ids={int(r[0][3:5]):Path(r[0]).stem for r in rows if r[0].startswith('b/')}
    for row in rows:
        if not row[0].startswith('b/'):continue
        id=Path(row[0]).stem
        k=int(id[1:3])
        t=round(float(row[1])+float(row[2]),3)
        if k==54:
            y,sync=sheet_take(id)
        elif k==74:
            y,sync=click(id)
        else:
            obj=effect(k)
            y,sync=obj if isinstance(obj,tuple) else (obj,0.)
            sync=round(sync,3)
            y=pad(y,sync+D[k])
            attack,release=(.002,.015) if sync or D[k]<.4 else (.009,.038)
            if k in (1,10,28,30):attack,release=.13,.19
            if k==93:release=.002
            y=fades(y,attack,release)
        if k in (26,27,45,72,77,81):y=env(y,[(0,0),(D[k]*.42,-1),(D[k],-9)])
        if k in (84,86):y=env(y,[(0,-7),(D[k]*.7,-1),(D[k],0)])
        assert abs(y).max()>1.e-6
        y=pk(y,-11 if k in (1,10,28,30) else -8)
        save(ROOT/row[0],y)
        row[1:3]=[f'{t-sync:.3f}',f'{sync:.3f}']
    with path.open('w',newline='',encoding='utf-8') as f:
        w=csv.writer(f,lineterminator='\n'); w.writerow(header);w.writerows(sorted(rows,key=lambda r:float(r[1])))
    print(sum(r[0].startswith('b/') for r in rows),'effects including five aligned alternatives')
