from pathlib import Path
exec(open('gestures.py').read())
s=Path('motion.py').read_text().replace(" a=begin(arm,'Hands')"," a=begin(arm,'Hands');poses={}").replace("   insert(arm,f,True)","""     p=P['Middle2'+suf];p.rotation_quaternion=I.slerp(p.rotation_quaternion,.981)
   insert(arm,f,True)
   poses[n]={b.name:b.rotation_quaternion.copy()for b in arm.pose.bones if b.name.startswith(('Thumb','Index'))}
 # Lead the index with the thumb to give the tip clearance while uncurling.
 for f,alpha,h in [(32,.04,.7),(33,.23,1.),(34,.53,.76),(35,.8,.37),(36,.96,.11)]:
  for k,q in poses['fist'].items():
   val=q.slerp(poses['point'][k],alpha)
   if k.startswith('Thumb'):val=I.slerp(val,1-.404*h)
   P[k].rotation_quaternion=val;P[k].keyframe_insert('rotation_quaternion',frame=f)""")
Path('motion.py').write_text(s)
