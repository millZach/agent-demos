exec(open('contour.py').read().split("patch('head.py'")[0].replace('stage4','stage6'))
patch('head.py',(" .12 if abs(k)>=7 and 12<=j<=16 else .445"," 0 if abs(k)>=7 and 14<=j<=18 else .1 if abs(k)>=7 and 11<=j<14 else .445"),
 ("if j==0 else .29","if j==0 else .29"),
 (" .12 if j==0 else .29"," .12 if j==0 else .29"),
 ("w,.12 if j==0 else .29","w,(0. if cos(t)<.52 else .12) if j==0 else .29"))
patch('paint.py',("p('bb7152','-5 106 L0 117.9 5 106')\np('7e4434','-4 104 L0 110 4 104 -1 104')","p('bb7152','-1.1 108 L0 117.9 1.1 108')\np('7e4434','-4 101 L-3 108 0 110 3 108 4 101')"))
patch('top.py',("g.join([rings[0],inner],'rust',close=False,flip=s<0)","g.join([rings[0],inner],'rust',close=False,flip=s>0)"),
 ("(x*.69,y*.69,z-2.1)","(x*.62,y*.67,z-5.55)"),
 ("(19.5,-34.5),(17.75,-32.9)","(19.5,-34.5),(17.75,-32.9)"))
patch('make.py',('animate(arm)','animate(arm)\nfrom stance import stance\nstance(arm)'))
