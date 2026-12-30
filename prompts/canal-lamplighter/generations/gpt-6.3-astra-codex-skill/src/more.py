for k in range(5):
 for name in ['Blink.L','Blink.R','Talk']:obs[1].data.shape_keys.key_blocks[name].value=k*.25
 render('facepose'+str(k),V(0,0,104),102,11,0,(510,470))
