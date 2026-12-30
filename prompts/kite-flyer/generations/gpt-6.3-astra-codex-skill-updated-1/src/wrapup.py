from review import *
for i,files in enumerate([['pair_front','pair_back','pair_profile'],['pair_head','pair_headside','pair_chest','pair_collar','pair_reel','pair_pouch','pair_cargo','pair_boots','pair_bootside','pair_palmL','pair_backR','pair_palmR','pair_backL'],['game','handsL','handsR','walk']]):
 dest=Image.new('RGB',[(1350,480),(1320,1330),(1230,1320)][i],(214,214,214))
 if i==0:
  for x,name in zip([0,551,1102],files):
   im=Image.open('checks/'+name+'.png');im.thumbnail((546,480));dest.paste(im,(x,0))
 elif i==1:
  for j,name in enumerate(files):
   im=Image.open('checks/'+name+'.png')
   if j<4:im.thumbnail((630,329));x=j%2*660;y=j//2*336
   else:im.thumbnail((419,212));x=(j-4)%3*440;y=672+(j-4)//3*218
   dest.paste(im,(x,y))
 else:
  for x,y,name,w in [(0,0,'game',554),(0,380,'handsL',554),(0,670,'handsR',554),(567,0,'walk',660)]:
   im=Image.open('checks/'+name+'.png');im.thumbnail((w,680));dest.paste(im,(x,y))
  dest=dest.crop((0,0,1230,967))
 dest.save('checks/set%d.png'%i)
