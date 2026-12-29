from portrait import *
face()
from hair import *
hair()
from garb import *
torso()
from oilskin import *
coat()
for s in [-1,1]:sleeve(s)
from hands import *
for s in (-1,1):hand(s)
from fittings import *
whistle()
belt()
from legs import *
for s in (-1,1):pants(s);boot(s)
from skeleton import *
skeleton()
for p in mesh:
    w,h=p.size
    f={'Lining':.52,'Serge':.745,'Aran jumper':.91,'Tarred boot':.835,'Boot turnback':.79,'Welt':.64,
       'Oilskin':.898,'Oilskin sleeve':.91,'Coiled hawser':.821,'Storm vent':.6,'Lug':.55,'Lens':.19,
       'Scarf wrap':.88,'Turnback':.87,'Swept lock':.895,'Twined lock':.78,'Silver sweep':.95,
       'Palm':.87,'Pine wool':.9,'Jaw • temple':.79,'Storm collar':.94,'Belt':.81}.get(p.name,.955)
    if p.name=='Weathered skin':f=1.065
    p.size=(w*f,h*f)
build(2048,2048,1.,pad=5)
