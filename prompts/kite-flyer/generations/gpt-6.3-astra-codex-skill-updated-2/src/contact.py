from view import sheet
from PIL import Image
get=lambda n:Image.open('work/'+n+'.png').convert('RGB')
sheet('bHands',[get('b'+s+str(f)+'_'+str(y)) for f in [1,19,37,55] for s in 'LR' for y in [0,180]],4)
sheet('bAngles',[get('b'+str(y)).resize((460,724)) for y in [0,90,180,-90,37]]+[get('bGame').resize((474,724))],3)
