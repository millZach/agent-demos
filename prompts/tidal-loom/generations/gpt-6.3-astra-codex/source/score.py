"""Undertow, 60 bars for the Tidal Loom. Time in beats unless explicitly seconds."""
import json, pathlib
beat=.625
events=[]
def note(time,pitch,v=.7,hold=1.75,voice='pluck',lane='',pan=0):
    events.append(dict(t=round(time*beat,6),pitch=pitch,velocity=round(v,5),length=round(hold*beat,6),voice=voice,lane=lane,pan=round(pan,3)))
def play(bar,s,amp=.85,voice='pluck',pan=.05):
    # beat.midi.duration.velocity (space separated using comma fields)
    for word in s.split():
        t,p,d,v=map(float,word.split(','))
        note(bar*4+t,int(p),amp*v/100,d,voice,pan=pan)
def bass(b,p,v=.83,d=3.8,t=0):
    note(b*4+t,p,v,d,'spine')
def long(b,p,d,v,t=0,pan=0):
    note(b*4+t,p,v,d,'bow','',pan)
# I. One voice. A wide rising fifth followed by a fall in two unequal steps.
verse=[
'0,62,3,97 1.5,69,3.5,85 3,65,2,92',
'.5,64,3,82 2.5,57,2,60 3.5,60,1.5,56',
'0,62,3,97 1.5,69,2,96 2.5,72,2,76 3.5,70,2,67',
'.5,67,2,78 1.5,64,3,84 3,60,2,59',
'0,62,3,97 1,65,3,59 1.5,69,3,87 3,65,2,86',
'.5,64,2,81 1.5,60,1,70 2,62,2,86 3,57,1,66 3.5,55,2,56',
'0,53,4,81 1.5,60,3,72 2,65,2.6,95 3.5,64,1.7,64',
'.5,60,2,77 1,57,2,62 2,62,3,87 3.5,64,1,51']
for b,line in enumerate(verse):
    play(b,line,.71+.022*b)
    if b:bass(b,[38,33,34,36,38,36,34,33][b],.54+.034*b,3.9)
    if b in (2,4,6):long(b,[50,53,57][b//2-1],5,.29,1,-.24)
# II. Countermelody. Low answering strings keep a 3+3+2 current.
tide=[
'0,65,2,92 .75,67,1,59 1.5,69,3,96 3,74,2,100',
'.5,72,2,80 1.5,69,1.8,86 2.5,65,1,70 3,64,1,74 3.5,62,1,65',
'0,60,2,91 1,62,2,80 1.5,65,2,84 2.5,69,2,93 3.5,67,1.5,58',
'.5,64,2.4,93 2,60,2,73 2.75,57,1,60 3.5,60,2,69',
'0,62,3,97 1.5,69,2,94 2.5,72,3,86 3,74,2,94',
'.5,76,2,100 1.5,72,2,76 2,69,2,82 3,67,1,68 3.5,65,1.2,60',
'0,67,2.5,96 1.5,70,2,79 2,69,2,82 3,65,2,71',
'.5,64,2.5,97 2,61,2,89 3,57,2,63 3.5,60,1.3,56']
roots=[38,36,34,33,38,41,31,33]
for b in range(8,24):
    j=b%8
    p=roots[j]
    play(b,tide[j] if b<16 else (verse[j] if j<4 else tide[(j+4)%8]),.87 if b<16 else .95,pan=.22)
    bass(b,p,.8 if b<16 else .9,2.93)
    if j%2==0:bass(b,p+7,.48,1.34,3)
    h=[53,52,50,52,53,57,53,52][j]
    for t,k,v in [(.5,p+12,.60),(1.25,h,.44),(2.25,p+19,.56),(3,h,.55)]:
        if j==7 and t>2:continue
        note(4*b+t,k,v,1.2,pan=-.38)
    if b>=15:long(b,[57,55,53,52,57,60,58,61][j],3.66,.41+(b-15)*.027,0,-.21)
# III. Suspension. Broad bowed phrases, then a lilting displaced metre above pedal tones.
for j,(p,chord,line) in enumerate([
 (34,[53,60,69],'1,74,3,70 3.5,72,2,62'),
 (41,[53,57,65],'2,69,2,76 3,65,1.5,60'),
 (36,[55,60,64],'1.5,67,3,86 3,72,2,65'),
 (38,[53,57,62],'1,69,3,67 2,64,2,73 3.5,65,1.6,49'),
 (31,[50,55,58],'0,62,2,68 1.5,70,3,80 3,69,1,56'),
 (34,[50,53,60],'0,65,2,69 1,60,1,48 2,62,2,71 3.5,69,1,61'),
 (33,[52,57,62],'0,67,3,78 2,64,3,73 3.5,62,1,58'),
 (33,[52,55,61],'0,61,3,83 1.5,57,1.5,60 2,52,2,65')]):
    b=j+24
    bass(b,p,.58+j*.025)
    for n,k in enumerate(chord):long(b,k,4.1-n*.17,.35+.016*j,n*.135,(n-1)*.38)
    play(b,line,.84)
for j,(p,notes) in enumerate([
 (38,[62,65,69,74,72,69]),(41,[65,69,72,76,74,69]),(34,[70,65,62,60,62,65]),(36,[67,64,60,55,60,64]),
 (31,[62,67,70,74,77,74]),(34,[72,70,65,62,65,69]),(33,[64,69,74,76,72,69]),(33,[67,64,61,57,52,49])]):
    b=j+32
    bass(b,p,.74+.022*j,2.52);bass(b,p+12,.5,1.23,8/3)
    for n,pitch in enumerate(notes):
        note(b*4+n*2/3,pitch,[.82,.56,.69,.93,.52,.72][n],1.86,pan=.31 if n%2 else -.21)
    long(b,notes[0]-12,3.66,.49,.1)
    if j in (2,4,6):note(b*4+7/3,notes[3]+5,.42,2.6,pan=-.38)
# IV. Return. The fourth beat gradually dissolves, leaving the mechanism exposed.
for j,line in enumerate(verse):
    b=40+j
    if j<7:
        play(b,line,1-.026*j,pan=-.17)
        bass(b,[38,33,34,36,38,36,34][j],.93-j*.038)
        long(b,[57,52,53,55,57,52,50][j],3.8,.57-j*.038,0,.25)
        if j<5:
            play(b,['.5,74,2,68 2,72,2,64','.5,69,3,65 2,64,3,57','1,65,2,55 3,62,2,65','.5,67,3,60 2.5,64,1.4,55','1,57,1.8,55 2.5,53,2,57'][j],.85,pan=.41)
    else:
        bass(47,33,.63,2.6)
        play(47,'0,61,2,70 1,57,2,52 1.5,52,1.5,61',.93)
# V. Film. Each tuple specifies a magnetic contact, indexed into its own wire bank.
def hit(t,lane,p,v,d=2.8,voice='pluck'):
    note(192+t,p,v,d,voice,lane,{'A':-.22,'B':.24,'C':-.34,'D':.28,'W':0}[lane])
for t,p,v in [(1.5,62,1.),(3,69,.94),(5,65,.99),(6.5,64,.87)]:hit(t,'A',p,v,3.85)
for t,l,p,v in [
 (8,'B',62,.99),(9,'A',57,.72),(9.5,'B',65,.9),(10.5,'A',69,.97),(11,'B',72,.82),
 (12,'A',70,.99),(12.5,'B',65,.65),(13.5,'A',62,.89),(14,'B',60,.68),(15,'A',65,.84),(15.5,'B',69,.75),
 (16,'A',67,.96),(17,'B',64,.87),(17.5,'A',60,.76),(18.5,'B',62,.82),(19,'A',64,.7),
 (20,'B',65,.98),(20.5,'A',69,.79),(21.5,'B',74,.98),(22,'A',72,.78),(23,'B',69,.91),
 (24,'A',65,.96),(25,'B',67,.77),(25.5,'A',69,.87),(26.5,'B',72,.87),(27,'A',70,.87),
 (28,'B',69,.97),(29,'A',64,.81),(29.5,'B',65,.77),
 (20,'C',50,.68),(21.5,'D',57,.64),(23,'C',60,.71),
 (24,'D',53,.71),(25.5,'C',60,.58),(27,'D',62,.66),
 (28,'C',57,.81),(29,'D',60,.65),(30,'C',62,.85),(30.5,'D',65,.9)]:
    hit(t,l,p,v,2.2 if t<30 else 2.8)
for j,p in enumerate([38,34,36,38,34,33]):bass(50+j,p,.90 if j!=5 else 1,3.86)
for t,p in [(32,62),(33,69),(34.5,65),(35.5,64)]:
    hit(t,'W',p,.82,44-t,'bow')
bass(56,34,.84,4.1);bass(57,36,.87,4.1);bass(58,38,1.,4.02)
long(58,50,4,.62);long(58,57,4,.48,0,.28)
events.sort(key=lambda a:a['t'])
if __name__=='__main__':
    pathlib.Path('score.json').write_text(json.dumps(events,indent=1))
    print(len(events),'total,',sum(bool(e['lane']) for e in events),'physical gestures')
