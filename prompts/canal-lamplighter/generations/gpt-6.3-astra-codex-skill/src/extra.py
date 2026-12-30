for k,a in [('pside',90),('prear',180),('pother',-90),('popp',-39)]:render(k,V(0,26,114),239,a,0,(720,720))
for k in range(5):
 for name in ['Blink.L','Blink.R','Talk']:obs[1].data.shape_keys.key_blocks[name].value=k*.25
 render('facepose'+str(k),V(0,0,104),102,11,0,(510,470))
