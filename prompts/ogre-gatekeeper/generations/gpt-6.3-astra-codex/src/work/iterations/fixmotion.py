exec(open('fit.py').read().split("edit('anatomy'")[0])
edit('rig',
('t=sm((h-361)/105)','t=sm((h-357)/57)'),
('drop=10+5*cos(2*wave-.97)','drop=9+5*cos(2*wave-.97)'),
('26*sway','22*sway'),('pole=A([.22*s,-1,.0])','pole=A([.11*s,-1,.0])'),
('R(-7-13*sm((cos(a-.35)+.7)/1.55),-s*1.52,1.4*s*sin(a))','R(-7-15*sm((cos(a+.76)+.77)/1.46),-s*(2.1+10*sm((cos(a+1.57)+.37)/1.31)),1.4*s*sin(a))'),
('R(4+12*sm((.7-cos(a-.73))/1.58),-s*2.5,-2*s*sin(a))','R(2.8+8*sm((.7-cos(a-.73))/1.58),-s*(2.0+9*sm((cos(a+1.57)+.37)/1.31)),-2*s*sin(a))'),
('R(-9+9*cos(wave-.67)+3*sin(2*wave),3+5*sin(wave-.77)','R(-12+6*cos(wave+.61)+2*sin(2*wave),4+4*sin(wave-.77)'),
('R(-10-10*cos(wave-.72)+4*sin(2*wave-.21),-4+7*sin(wave-.8)','R(-8-7*cos(wave+.56)+2*sin(2*wave-.21),-3+5*sin(wave-.8)'),
('return pos,pitch','''# Resolve the rocker against the skinned sole. Keep the planted foot at ground height.
 toeangle=-.37*max(0,pitch)*sm((.65-f)/.08)
 sole=grounded(s,p,pitch,toeangle)
 pos[2]=p[2]+lift-sole+.08
 return pos,pitch'''),
('def footgoal(s,f):','''soles={}
def grounded(s,p,pitch,toeangle):
 if s not in soles:
  pts=[];wt=[]
  for a in parts:
   if a.mat not in ('toe','foot') or not a.bone.endswith(ids(s)):continue
   idx,val=weights(a)
   sel=a.p[:,2]>670
   pts.extend(world(a.p[sel]));wt.extend(np.sum(val[sel]*(idx[sel]==list(bones).index('Toes'+ids(s))),1))
  soles[s]=(A(pts),A(wt))
 ps,ws=soles[s];toe=loc('Toes'+ids(s))
 a=ps+broad(ws)*((ps-toe)@R(toeangle).T+toe-ps)
 z=(a-p)@R(pitch)[2]+p[2]
 return np.min(z)
def footgoal(s,f):'''))
edit('anatomy',
 (' [376,68,8,54,60],[408,76,6,67,80],[437,84,4,68,80],[468,92,1,64,75],[490,100,-3,57,66]',' [376,68,8,46,51],[408,76,6,50,55],[437,84,4,54,60],[468,92,1,55,64],[490,100,-3,55,62]'),
 ('d+=sm((187-h)/92)*(18*sm(c*4)+6*sm(-c*3))','d+=sm((187-h)/92)*(12+6*cos(t))'),
 ('8*gs(abs(x),h,60,68,20,52)*sm(c*6)','6*gs(abs(x),h,60,68,20,52)*sm(c*3)*sm((h-40)/21)'))
edit('build_ogre',('export_animation_mode=\'ACTIONS\',','export_animation_mode=\'ACTIONS\',export_anim_slide_to_zero=True,'))
