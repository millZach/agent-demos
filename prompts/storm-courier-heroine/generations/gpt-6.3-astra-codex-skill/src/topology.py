exec(open('modify.py').read().split("edit('gear")[0])
edit('anatomy.py',('  h=smooth(356,439,z+clip((x-34)*.24,-8,5))','''  h=smooth(376,448,z+clip((x-34)*.24,-8,5))
  h*=1-(1-smooth(418,465,z))*(1-smooth(.04,43,x))'''),("'Shin'+a,'Foot'+a],[h,smooth(540,600,z-y*.2),smooth(751,810,z)]","'Shin'+a,'Foot'+a,'Toe'+a],[h,smooth(548,610,z-y*.2),smooth(754,810,z),smooth(-34,-64,y)*smooth(808,838,z)]"),
 ('  return arr(x,y,zz)','''  inner=(t>=-2.445)&(t<=-.6975)
  x=np.where(inner&(z<=418.00001),0,x)
  return arr(x,y,zz)'''), ('for s in [1,-1]:pants(s)',''' # join left and right halves along seat, fly and saddle
 if not M.dense:
  g,name,xyz,F,uv,W,idx=M.g[-2]
  keep=(F[:,0]//18>=6) | (F[:,0]%18<2) | (F[:,0]%18>=7)
  # first vertex may be on either edge depending on winding
  keep=(F.min(axis=1)//18>=5) | (F[:,0]%18<2) | (F[:,0]%18>=7)
  M.g[-2]=(g,name,xyz,F[keep],uv[keep],W,idx)
for s in [1,-1]:pants(s)'''))
edit('metal.py',("simple('332420'),10,4","simple('332420'),8,3"),("clr,10,4","clr,8,3"))
edit('fittings.py',('ziptex,8,30','ziptex,6,24'))
