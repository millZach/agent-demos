"""Picture-led edit decisions. Source times are relative to the raw Sound WAVs."""
import numpy as np
import soundfile as sf
import subprocess
from times import T
R=48000

def score(w,y,env,fade):
    # Place whole phrases at picture markers, crossfade only in decays.
    def phrase(src,first,last,cue,offset=0,gain=0,fi=.04,fo=.07,tempo=1):
        n=round((T[cue]+offset)*R)
        with sf.SoundFile('music_'+src+'.wav') as f:
            f.seek(round(first*R))
            x=f.read(min(round((last-first)*R),len(y)-n),dtype='float32')
        if tempo!=1:
            cmd=['ffmpeg','-v','error','-threads','1','-f','f32le','-ar','48000','-ac','2','-i','-','-af',f'atempo={tempo}','-f','f32le','-']
            x=np.frombuffer(subprocess.run(cmd,input=x.tobytes(),capture_output=True,check=True).stdout,'f').reshape(-1,2).copy()
        fade(x,fi,fo)
        y[n:n+len(x)]+=x*(10**(gain/20))
    if w=='B':
        phrase('B',0,5.86,'start',gain=5)
        phrase('B',5.86,9.30,'back',-.44,3)
        phrase('B',9.3,15.61,'caught',.09,2)
        phrase('B',15.61,19.72,'skip2',-1.15,6)
        phrase('B',19.72,24.61,'light',-.12,0,tempo=.858)
        phrase('B',25.22,32.21,'clash',-.28,-1)
        phrase('B',33,41,'mask',-.12,-6)
        # Briefly let the hand close in the foreground and the downstroke cross the handpan.
        t=T['grip']
        env(y,[(t-.11,0),(t-.01,-3.5),(t+.14,-3.5),(t+.34,0)])
        t=T['beat']
        env(y,[(t-.08,0),(t,-8),(T['beatend']-.16,-11),(T['beatend']-.015,-10),(T['toe2']+.06,-5.5),(T['torn']+.01,0)])
        env(y,[(T['smile'],0),(T['horn'],0),(T['bow1'],1),(T['bow2']+.7,5),(T['end'],5)])
    else:
        phrase('A2',.64,9.27,'start',gain=5)
        env(y,[(0,9),(T['stance'],7),(T['close'],0)])
        phrase('A2',9.27,15.4,'caught',.06,1)
        phrase('A2',15.4,19.62,'skip2',-1.36,1.5)
        phrase('A2',19.62,25.52,'light',-.06)
        phrase('A2',25.52,32.36,'clash',.02)
        phrase('A2',33,41,'mask',-.12,1)
    for cue,cut,lead,tail in [
        ('leap',4,.09,.19),('caught',13,.15,.20),('blow1',3,.055,.15),('blow2',3,.055,.15),
        ('forearm',5,.1,.16),('push',13,.18,.29),('skip2',3,.08,.17),('fists',7,.12,.13),
        ('light',3,.02,.14),('launch',3,.08,.16),('clash',15,.15,.22),('apart',4,.07,.19),
        ('sky1',5,.065,.17),('sky2',5,.07,.17),('down',9,.1,.29),('lake',6,.09,.28),
        ('upper',14,.16,.35),('mask',8,.12,.25),('horn',4,.08,.24)]:
        t=T[cue]
        env(y,[(t-lead,0),(t-.012,-cut),(t+.055,-cut),(t+tail,0)])

def effects(f,env,y):
    place=f
    # Distance and perspective trims, dB.
    trim=dict(slide=-6,stance=-7,close=-6,fist=-10,whip=-4,hand=-9,beckon1=-7,beckon2=-7,
              back=-7,crouch=-3,leap=-2,shove=-3,land=-3,sweep=-3,kick=-2,plant=-4,
              near=-4,fly=-4,skip2=-2,up=-7,mouth=-4,hands=-7,glidemid=-4,
              launch=-2,wings=-2,dive=-4,low=-3,jump2=-4,falls=-8,horn=-5,
              salute=-3,bow1=-1,bow2=-10)
    def f(c,src,at,g,dur,*a,**k):
        place(c,src,at,g+trim.get(c,0),dur,*a,**k)
    # Leave room for the smallest ripples, trim stray bubbles in the sky.
    f('start','lake',0,-20,41,fi=.15,fo=.7,hp=85,lp=9500)
    env(y,[(0,1),(T['back'],1),(T['leap'],-6),(T['caught'],-7),(T['push'],-7),
           (T['stopped'],-2),(T['up'],-5),(T['light'],-11),(T['launch'],-14),
           (T['lake'],-14),(T['rise'],-6),(T['upper'],-12),(T['mask'],-18),
           (T['smile'],0),(T['calm'],3),(T['last'],0),(T['end'],-9)])

    def strike(c,level,rate=1,pan=0,edge='smack',balance=0,big=False):
        # The skin or glove lands first, then the mass of the body.
        scale=1 if big else .42
        f(c,edge,.235 if edge=='smack' else .06,level+balance-2.4,.26,rate=rate,pan=pan,space=scale,hp=140,lp=10200)
        f(c,'body',.361,level-2,.37,.009,rate*.96,pan,space=scale,hp=50,lp=6200)
        if big:
            f(c,'mass',.447,level-2,.47,.020,rate*.80,pan,space=.6,hp=32,lp=550)
    def flick(c,level,offset=0,rate=1,pan=0):
        f(c,'sleeve',.42,level,.23,offset,rate,pan,.16,.04,.08,hp=130)
    def spray(c,level,offset=0,rate=1,pan=0,dur=.6):
        f(c,'spritz2',.031,level,dur,offset,rate,pan,.012,.006,.09,hp=200)
    def plume(c,level,offset=0,rate=1,pan=0,dur=1):
        f(c,'jet',.27,level,dur,offset,rate,pan,.035,.018,.18,hp=80,space=.45)
    def gust(c,level,offset=0,rate=1,pan=0,pre=.45,dur=.6):
        if c in ('close','fly','jump2','lake','clash','ready','falls'):
            f(c,'air2',4.3,level-2,dur,offset,rate*1.2,pan,pre,pre*.86,dur*.94,hp=95,lp=5300)
        elif c not in ('flash','near','shove'):
            f(c,'pass',.71,level,dur,offset,rate,pan,pre,.08,.1,hp=65,lp=5400 if c=='kick' else 2500)
    def cloth(c,level,offset=0,rate=1,pan=0):
        f(c,'robe2',.93,level,.84,offset,rate,pan,.1,.08,.19,hp=230,lp=9000)
    def ring(c,level,rate=1,dur=1.2):
        f(c,'echo',1.33,level,dur,.055,rate,0,.03,.09,.38,hp=39,lp=1500)

    # The wide shot approaches the red scarf. Introduce the two costumes separately.
    f('slide','skate',.66,-17,1.12,0,.76,(-.65,-.27),.022,.014,.37,hp=165,lp=6600)
    f('slide','spritz2',.15,-24,.74,0,.89,(-.6,-.31),.015,.008,.24,hp=280,lp=6900)
    spray('stance',-20,-.07,.73,-.28)
    f('stance','scarf',.39,-24,1.08,-.19,.87,-.33,.06,.04,.36,hp=300)
    gust('close',-19,0,1.1,(.35,-.44))
    f('close','scarf',1.03,-27,.71,.27,.85,-.19,hp=320)
    # The glove drops during the push in. Only the eyes move in the close-up.
    f('fist','glove2',.38,-17,.236,-.039,.87,-.13,.062,.04,.089,hp=210,lp=4200)
    f('fist','plate',.132,-25,.117,.036,1.17,-.17,fo=.08,hp=540,lp=3900)
    gust('whip',-12,0,1.53,(-.5,.53),.29,.29)
    cloth('hand',-22,0,.82,.28)
    f('beckon1','beads2',1.6,-24,.32,-.08,.74,.26,.06,.047,.126,hp=165,lp=3750)
    f('beckon1','robe2',1.05,-22,.31,-.117,1.35,.19,.039,.075,.104,hp=210,lp=4250)
    f('beckon2','beads',.393,-28,.21,-.033,.70,.31,lp=3700)
    f('beckon2','robe',1.924,-22,.21,-.081,1.03,.24,.031,.062,.09,hp=180,lp=4900)
    cloth('back',-18,-.08,1.2,.4)
    f('back','skate',.55,-14,.695,.07,1.29,(.08,.50),.07,.13,.32,hp=160,lp=5300)
    spray('back',-18,.18,1.18,.43,.44)
    f('crouch','scarf',2.31,-22,.37,-.14,.94,-.29,hp=340)
    # Launch, six short alternating splashes and one instant stop.
    plume('leap',-9,0,1.21,-.21,.52)
    f('leap','body',.36,-15,.26,.008,1.22,-.22)
    f('leap','air2',.52,-23,1.85,.05,1,(-.26,.17),fi=.1,fo=.23,hp=115)
    f('step1','scarf',.35,-25,1.41,-.04,1.33,-.23,hp=270)
    for i,(rate,pan,level) in enumerate([(1.12,-.21,-12),(.99,-.08,-13),(1.20,-.24,-11),(.92,-.18,-12),(1.1,-.19,-12),(.86,-.09,-10)]):
        c='step'+str(i+1)
        f(c,'boot2',[.51,.37,.46,.53,.355,.48][i],level-[4,6,8,5,4,3][i],.19 if i<5 else .15,0,rate,pan,.007,.004,.061,hp=175,lp=7100)
        if i in (1,4): f(c,'skate',.77,level-4,.21,0,1.58,pan,.009,.008,.07,hp=220)
        if i in (2,5): f(c,'jet',.284,level-4,.18,0,1.39,pan,.012,.006,.076,hp=260)
        spray(c,level-4,.001,1.39/rate,pan,.29 if i<5 else .19)
        f(c,'boot',.315,level-6,.15,0,.90*rate,pan,hp=115,lp=2700)
    flick('caught',-16,-.11,1.23,(-.29,.1))
    strike('caught',-2,.96,.06,'catch',0,True)
    f('caught','smack',.234,-8,.2,0,.89,.07)
    ring('caught',-14,1.25,.88)
    spray('caught',-13,.083,.82,(.07,.55))
    f('caught','skate',.57,-15,.63,.10,1.33,(-.02,-.52),fo=.29,hp=120)
    # Sustained pressure while the glove is moving into the palm, then fingers close.
    f('caught','air2',.31,-23,T['shove']-T['caught']-.10,.08,1.2,(.02,.13),fi=.16,fo=.25,hp=100,lp=2500)
    f('grip','glove2',.31,-15.5,.41,0,.66,.115,.065,.053,.15,hp=160,lp=4200)
    f('grip','glove',.43,-22,.25,.008,.91,.12,.04,.025,.11,hp=95,lp=2000)
    f('grip','robe',1.9,-26,.51,.026,.89,.15,fi=.05,fo=.14,hp=165)
    # Throw, loop, recovery. No phantom strike on the low sweep or the high miss.
    flick('shove',-12,0,.72,(.1,-.48))
    gust('shove',-14,.16,1.31,(.06,-.48),.27,.34)
    f('land','boot2',.37,-10,.59,0,1.06,-.37,hp=120)
    spray('land',-14,.03,.98,-.23)
    plume('lunge',-18,0,1.47,-.18,.285)
    # Brushing parries. Carry the forearm and sleeve past each dry slap.
    def brush(c,rate,level,p0,p1):
        flick(c,level-8,-.084,rate*1.24,(-.20,p0))
        f(c,'smack',.235,level,.15,0,rate,(p0,p1),hp=205,lp=8900,space=.22)
        f(c,'catch',.063,level-5,.108,.001,rate*1.10,(p0,p1),hp=155,lp=4200,fo=.038)
        f(c,'glove2',.44,level-11,.172,.021,rate*1.15,(p0,p1),.013,.009,.054,hp=290,lp=4700)
        f(c,'robe',1.93,level-12,.215,.016,rate*1.35,(p0,p1),fi=.036,fo=.093,hp=260,lp=5400)
    # The rear boot throws up a fan under the first parry.
    f('blow1','rain',.55,-20,.382,-.036,1.29,(-.22,-.31),.034,.044,.12,hp=325,lp=7800)
    brush('blow1',1.08,-6,.12,-.20)
    brush('blow2',.92,-6.3,.06,.32)
    spray('pivot',-18,-.11,1.08,-.12)
    flick('sweep',-15,-.05,.84,(-.33,.22))
    f('sweep','skate',.58,-12,.48,0,1.6,(-.32,.26),.07,.04,.14,hp=135)
    spray('sweep',-15,.04,1.15,.13,.41)
    gust('kick',-10,0,1.68,(-.18,.31),.22,.25)
    flick('kick',-13,.035,1.04,.12)
    flick('forearm',-13,-.09,.96,-.10)
    # Palm closes over the shin. Keep the load short, with leather at release.
    f('forearm','catch',.061,-7,.139,0,.9,.08,.006,.003,.057,hp=125,lp=7300,space=.26)
    f('forearm','body',.361,-12,.173,.011,1.04,.06,fo=.072,hp=72,lp=2450)
    f('forearm','glove',.438,-16,.133,.024,1.19,.09,.024,.017,.05,hp=145,lp=3250)
    f('release','glove2',.481,-20,.133,-.011,1.03,(.10,-.08),.05,.042,.052,hp=230,lp=4650)
    spray('forearm',-20,-.095,1.24,-.13,.29)
    f('plant','boot2',.48,-15,.39,0,1.28,-.13)
    gust('near',-18,.004,1.55,-.18,.21,.21)
    # Sleeve first at 14.38, then the hand meets the descending bracer.
    f('parry','robe',1.915,-19,.155,0,1.16,(.12,-.06),.043,.032,.077,hp=200,lp=5200)
    brush('deflect',.87,-7,.06,-.24)
    f('deflect','body',.36,-14,.15,.007,1.18,.04,hp=90,lp=2350,fo=.035)
    f('frontfoot','boot2',.594,-14,.155,0,1.35,.22,.005,.004,.081,hp=115,lp=7200)
    spray('frontfoot',-18,0,1.48,.21,.143)
    f('frontfoot','boot',.314,-16,.118,.004,.75,.20,lp=1400)
    # The pause in build.py clears the air on the open hand at 14.71.
    strike('push',-2,.78,.02,'smack',-1,True)
    f('push','flare',.24,-12,.81,.027,1.22,(-.02,-.33),fo=.3,hp=55,lp=1400)
    ring('push',-12,1.03,1.37)
    plume('push',-13,.091,.86,.02,.91)
    f('push','scarf',.46,-18,.84,.22,1.07,-.27,hp=270)
    gust('fly',-11,-.12,.96,(.32,-.47),.64,.4)
    f('fly','scarf',1.84,-20,.52,-.255,.74,(.15,-.4),fi=.045,fo=.15,hp=300)
    spray('skip1',-12,0,1.3,-.3,.35)
    f('skip1','rain',.35,-19,.57,.03,1.51,-.14,fi=.02,fo=.21)
    f('skip1','boot2',.50,-10,.28,0,1.09,-.23)
    flick('flip',-16,0,.68,-.30)
    # Boot, knuckles, then the thin line of spray dragged out to screen right.
    f('skip2','body',.36,-11,.301,0,.85,-.25,lp=2500)
    f('skip2','skate',.58,-14,.52,.016,1.12,(-.19,.24),.023,.021,.26,hp=150,lp=6200)
    skid=T['sprayend']-T['skid']
    f('skid','v2_glide',.183,-13,.279,0,.93,-.14,.008,.004,.09,hp=120,lp=5800)
    f('skid','rain',.39,-17,skid,.022,1.31,(-.19,.39),.023,.074,.15,hp=270,lp=7800)
    f('skid','spritz2',.121,-16,skid-.118,.118,.91,(-.15,.45),.047,.067,.119,hp=365,lp=8250)
    f('skid','v2_glide',.362,-22,.209,.30,1.13,(.015,.32),fi=.03,fo=.09,hp=315)
    # Breath peaks follow the shoulder drops either side of the short hand slide.
    f('breath1','v2_heave',.155,-21,.26,0,.81,-.08,.193,.069,.088,hp=115,lp=4500)
    f('breath1','robe',1.99,-25,.23,-.035,1.15,-.13,.135,.09,.1,hp=170)
    f('slip','v2_glide',.34,-26,T['slipend']-T['slip']+.028,0,1.14,(-.19,.06),.008,.02,.053,hp=245,lp=8400)
    # No second impact. The fist stays down and a ripple passes its edge.
    f('brace','rain',2.53,-32,.175,-.025,.88,.02,.053,.067,.093,hp=255,lp=4250)
    f('breath2','v2_heave',2.295,-23,.39,.003,.78,-.03,.19,.071,.15,hp=135,lp=4800)
    f('breath2','robe2',1.21,-27,.39,.028,.88,-.06,.101,.068,.102,hp=185,lp=5100)
    cloth('up',-23,-.02,1.17,-.16)
    f('up','spritz',.407,-22,.271,.026,1.11,-.19,hp=190,lp=6100)
    f('up','glove2',.25,-19,.46,.11,.79,-.11,lp=4900)
    # A gloved wipe across the lips, then the two arms open away from the face.
    f('mouth','glove2',.37,-15,.17,.007,1.11,(.13,.013),.015,.018,.045,hp=270,lp=6150)
    f('mouth','plate',.137,-24,.115,.019,1.28,.105,.004,.01,.063,hp=630,lp=5000)
    f('mouth','glove',.467,-20,.105,.049,.99,.08,.029,.019,.049,hp=120,lp=2600)
    f('openarms','sleeve',.347,-21,.175,-.06,1.29,(-.07,-.51),.117,.094,.089,hp=160,lp=3200)
    f('openarms','robe',1.9,-20,.194,.014,1.23,(.09,.5),.043,.027,.091,hp=220,lp=5400)

    # Separate the glove lock from the much wider release 180 ms later.
    flick('fists',-13,-.085,1.13)
    f('fists','plate',.129,-5,.31,.017,1.08,0,space=.55)
    f('fists','catch',.06,-10,.16,.004,1.15)
    f('light','mass',.446,-3,.5,0,.79,hp=30,space=.8)
    f('light','flare',.238,-7,1.62,.002,1.19,0,fo=.47,hp=42,space=.8)
    plume('light',-10,.039,.9,-.22)
    spray('light',-13,.09,.76,.35,.83)
    f('light','rain',.27,-17,1.21,.23,1.37,.08,fi=.12,fo=.32)
    f('light','air2',3.49,-20,1.47,.27,.97,.04,fi=.28,fo=.31,hp=110)
    gust('flash',-17,0,1.43,.12,.23,.29)
    cloth('hands',-17,.02,.83,.16)
    f('hands','beads2',.82,-22,.58,.14,.75,.19,.05,.025,.12,lp=5300)
    gust('glidemid',-11,0,1.16,(.65,-.55),.32,.38)
    f('glideend','air2',3.39,-20,.42,-.18,1.19,-.29,fi=.09,fo=.13,hp=105)
    plume('launch',-8,0,.94,-.22,.87)
    f('launch','mass',.446,-10,.35,0,1.03,-.15)
    gust('launch',-12,.14,1.15,(-.16,0),.21,.4)
    # One long feather spread, suspended. Then two distinct perspectives on the dive.
    f('wings','v2_downstroke',.331,-12,.64,.008,.77,0,.15,.052,.14,hp=62,lp=3600)
    f('wings','v2_shear',.24,-17,1.14,0,1.49,(-.05,-.68),.093,.08,.41,hp=145,lp=5100)
    f('wings','v2_shear',.36,-18,1.08,.028,1.61,(.06,.66),.11,.104,.38,hp=155,lp=5600)
    f('wings','wings2',.49,-24,.71,.014,.68,0,.07,.058,.23,hp=260,lp=3600)
    f('wings','air2',.59,-23,1.45,.03,1.25,0,fi=.23,fo=.29,hp=100)
    # The scarf folds over twice against the spread wings, then streams upward.
    f('flutter','scarf',1.881,-18,.78,-.085,.96,(-.21,-.08),.04,.087,.17,hp=260,lp=6200)
    f('dive','scarf',.441,-17,.278,.049,1.25,(-.09,.07),.076,.065,.127,hp=235,lp=5400)
    f('dive','wings',.416,-15,.398,.073,1.08,(-.13,.20),.091,.085,.171,hp=87,lp=2350)
    f('dive','v2_shear',1.13,-18,.57,.095,1.55,(-.47,.36),.14,.105,.21,hp=165,lp=5600)
    gust('low',-8,-.074,.91,(-.32,.28),.43,.24)
    f('low','air2',3.46,-17,.80,.065,1.13,(.34,.01),fi=.32,fo=.09,hp=87)
    # Far wing slices the lake on the approach, before the lateral blur.
    f('skim','spritz2',.086,-24,.345,0,1.08,(-.32,-.10),.024,.05,.106,hp=260,lp=6500)
    f('skim','skate',.67,-26,.318,.058,1.3,(-.30,-.075),.028,.061,.127,hp=230,lp=3700)
    gust('clash',-11,-.126,1.18,(.36,.03),.41,.124)
    strike('clash',-2,.83,0,'catch',0,True)
    f('clash','smack',.234,-7,.25,0,1.13,hp=170)
    ring('clash',-12,.97,1.54)
    f('stream','wall2',.265,-14,.36,.01,1.29,(-.08,.29),fo=.24,hp=106,lp=6400)
    f('stream','air2',3.21,-18,1.60,.01,.96,(.08,.52),fi=.56,fo=.21,hp=90)
    spray('stream',-21,.06,1.12,.19,.25)
    # A single downstroke. The tips let go at the edges and the sound contracts.
    beat=T['beatend']-T['beat']
    f('beat','v2_downstroke',.286,-7,beat,.0,.70,-.16,.04,.034,.133,hp=52,lp=3400)
    f('beat','wings',.475,-17,beat,.037,1.08,-.1,.059,.037,.14,hp=130,lp=2000)
    # A faint upper edge keeps the feather stroke legible on a small speaker.
    f('beat','v2_shear',.49,-20,beat-.015,.025,1.78,(-.16,-.42),.052,.117,.20,hp=510,lp=3300)
    tear=T['torn']-T['tear']
    f('tear','v2_shear',.44,-17.5,tear+.14,0,1.63,(-.85,-.08),.076,.082,.163,hp=250,lp=6500)
    f('tear','v2_shear',.74,-18.5,tear+.08,.036,1.23,(.82,.12),.07,.071,.14,hp=230,lp=5500)
    # Quills pull away to the left in small groups while the remaining light streams right.
    f('tear','wings2',.56,-21,tear,.008,.77,(-.48,.01),.032,.03,.127,hp=260,lp=2950)
    for delay,src,level,rate,dur,p in [(.102,.82,-20,1.24,.131,-.57),(.216,.612,-16,.93,.159,-.39),(.327,1.03,-16,1.07,.176,-.16)]:
        f('tear','wings2',src,level,dur,delay,rate,(p,p-.26),.018,.021,.055,hp=565,lp=5300)
    f('torn','v2_shear',1.52,-18,T['gone']-T['torn']+.10,-.10,1.03,(.09,.58),.04,.083,.28,hp=215,lp=5400)
    f('stream','rain',.25,-22,1.12,.45,1.26,(.11,.48),fi=.21,fo=.21,lp=4700)
    # Five uneven toe contacts under the pressure wash. Only the third finds a firm hold.
    f('toe1','boot2',.555,-18,.115,0,1.47,-.38,.006,.004,.043,hp=290,lp=8800)
    f('toe1','spritz2',.072,-23,.126,.004,1.62,-.40,hp=440,fo=.059)
    f('toe2','v2_glide',.365,-20,.155,0,1.31,-.28,.009,.006,.071,hp=250)
    f('toe2','skate',.696,-22,.114,.002,1.42,-.30,hp=380,fo=.05)
    f('toe3','boot2',.607,-16,.185,0,1.14,-.42,.008,.005,.086,hp=195,lp=8850)
    spray('toe3',-20,.006,1.33,-.41,.209)
    f('toe4','spritz2',.159,-24,.15,0,1.24,(-.29,-.41),.012,.014,.067,hp=760,lp=9200)
    f('toe5','skate',.911,-23,.183,0,1.53,-.41,.009,.006,.088,hp=235)
    f('toe5','rain',2.297,-23,.168,.008,1.34,-.34,hp=385,fo=.07)
    f('apart','flare',.41,-16,1.05,-.07,1.09,(.05,.38),.11,.14,.37,lp=4800)
    plume('jump1',-11,0,1.15,-.12,.72)
    f('jump1','rain',.15,-17,.80,.06,1.39,0,fi=.075,fo=.23)
    flick('jump2',-15,0,.68,.25)
    gust('jump2',-16,.025,1.14,.21,.26,.56)
    # Airborne fight. Hold water out of the impacts until re-entry.
    f('jump2','air2',.1,-22,2.23,.03,1.25,0,fi=.2,fo=.17,hp=100)
    flick('sky1',-16,-.095,.94,-.11)
    strike('sky1',-4,.94,.10,'smack',-.5)
    flick('sky2',-19,-.079,1.18,-.04)
    strike('sky2',-4,.73,.15,'catch',-1.6)
    f('sky2','mass',.446,-7,.32,.01,.84,.08)
    gust('down',-11,-.118,1.52,(.32,-.18),.23,.116)
    strike('down',-1,.72,0,'smack',.4,True)
    ring('down',-12,1.54,.77)
    f('down','flare',.26,-11,.5,.017,1.67,-.08,fo=.23,hp=52,lp=2500)
    gust('lake',-13,-.069,1.04,(.14,0),.38,.16)
    f('lake','wall2',.246,-8,1.41,0,1.16,0,.01,.005,.43,hp=57,space=.46)
    f('lake','wall',.034,-11,.69,.008,1.17,.02,fo=.38,hp=98,lp=5400)
    spray('lake',-12,.016,.77,-.32)
    f('lake','rain',.28,-14,1.19,.24,1.29,(-.23,.24),fi=.11,fo=.17,hp=155)
    # The falling sheets separate into drops. The last spare flecks clear by 31.2.
    f('rise','rain',2.22,-18,.473,.16,1.26,.21,hp=170,fo=.122)
    f('rise','v2_glide',.82,-20,.345,.064,.94,-.25,.048,.032,.136,hp=390,lp=8000)
    f('rise','rain',2.53,-22,.29,.331,1.16,.36,.03,.033,.13,hp=645,lp=8500)
    cloth('ready',-19,-.23,1.33,.34)
    gust('ready',-13,-.02,1.27,(.41,.02),.26,.15)
    # The leading toe peels off before the uppercut. The trailing one follows the punch.
    front=T['upper']-T['frontlift']
    back=T['backclear']-T['backlift']
    f('frontlift','boot2',.54,-21,front,0,1.54,-.05,.004,.007,.022,hp=265)
    f('frontlift','spritz2',.08,-21,front-.002,0,1.42,-.06,.004,.009,.024,hp=480)
    f('backlift','skate',.793,-19,back,0,1.52,-.31,.007,.005,.046,hp=260,lp=8400)
    f('backlift','v2_glide',.368,-20,back,.004,1.25,-.29,.008,.008,.046,hp=340)
    # The uppercut has a hard shell edge. Let only the fissures approach the listener.
    strike('upper',-1,.89,0,'catch',.2,True)
    f('upper','split',.298,-5,.35,.005,.75,0,space=.7)
    f('upper','flare',.24,-15,.48,.037,1.44,.02,fo=.24,hp=64,lp=2200)
    ring('upper',-13,1.36,.75)
    plume('upper',-15,.102,1.12,-.13,.70)
    spray('upper',-17,.195,1.06,-.23,.49)
    f('hang','robe',1.88,-21,.3,-.12,1.13,.21,fi=.05,fo=.11,hp=200)
    # Start with tension inside the shell. Three different portions of the bending lacquer.
    f('crack1','v2_lacquer',1.03,-25,.66,-.078,.60,(-.13,.08),.07,.11,.24,hp=150,lp=3800)
    for c,at,g,d,r,p in [('crack1',2.375,-13,.205,.72,-.16),('crack2',1.828,-10,.19,.77,.14),('crack3',2.163,-9,.155,.81,-.06)]:
        f(c,'v2_lacquer',at,g,d,0,r,p,.011,.006,.047,hp=103,lp=7200,space=.19)
    f('crack1','v2_lacquer',3.012,-19,.197,.002,.81,(-.14,.035),fo=.069,hp=390,lp=5700)
    f('crack2','v2_lacquer',2.574,-16,.171,.004,.47,.07,fo=.055,lp=2750)
    f('crack3','break',.166,-14,.143,0,.43,-.09,fo=.04,lp=2150)
    f('mask','break',.165,-5,.64,0,.79,(0,-.24),fo=.105,hp=90,space=.72)
    f('mask','split',.29,-8,.38,.006,.51,.12,hp=73)
    f('mask','body',.362,-10,.34,.005,1.19,0,lp=1550)
    f('mask','break',.29,-16,.5,.095,.66,(0,.42),fi=.025,fo=.13,hp=750)
    # No Foley on the actual smile. One falling horn, splash crown, then exchanged bows.
    # Two quiet turns from the narrow upper band of the existing wind take.
    f('falls','air2',.64,-30,.48,0,1.93,(-.38,-.21),.014,.195,.197,hp=1320,lp=2180)
    f('falls','air2',1.91,-26,T['horn']-T['falls']-.328,.304,1.57,(-.21,.055),.059,.24,.196,hp=930,lp=1690)
    f('horn','skate',.77,-13,.54,0,.95,-.03,.008,.003,.15,hp=95)
    f('horn','horn',.373,-13,.29,0,.61,0,lp=1350)
    spray('horn',-15,.025,1.12,.08,.53)
    f('calm','rain',2.23,-23,.5,-.1,1.1,.06,hp=240)
    cloth('salute',-23,-.08,1.23,-.27)
    # One soft contact at the greeting. The hands stay together through the bow.
    f('greeting','glove',.435,-27,.128,0,.95,-.32,.009,.007,.06,hp=150,lp=3200)
    f('greeting','glove2',.301,-26,.104,.002,.91,-.31,.011,.009,.052,hp=250,lp=4300)
    f('greeting','plate',.128,-32,.097,.003,1.12,-.32,.004,.005,.066,hp=450,lp=3750)
    f('bow1','scarf',1.01,-19,.83,-.04,.78,-.37,.09,.06,.3,hp=235)
    # Hands meet on the right before the wide sleeve settles into the bow.
    f('palm_bow','glove',.432,-25,.205,0,.96,.29,.049,.036,.08,hp=170,lp=2750)
    f('palm_bow','glove2',.452,-27,.193,.005,.75,.32,.023,.019,.083,hp=250,lp=3300)
    cloth('bow2',-22,.02,.77,.33)
    f('bow2','beads2',1.6,-20,.43,.21,.75,.34,lp=4300)
    f('bow1','robe',1.92,-26,.58,.03,.94,-.33,fi=.10,fo=.15,hp=230)
    f('bow2','air2',.31,-34,2.52,.14,1,0,fi=.49,fo=.61,hp=130)
