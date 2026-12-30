exec(open('contour.py').read().split("patch('head.py'")[0].replace('stage4','stage7'))
patch('delivery.py',
 ("(1.25,-4.6,1.3)","(-2.18,-4.35,1.36)"),
 ("arm.data.show_names=False","arm.data.show_names=False;arm.show_in_front=True"),
 ("view_rotation=Quaternion((1,0,0),pi/2)","view_rotation=Quaternion((0,0,1),radians(-17))@Quaternion((1,0,0),radians(87))"),
 ("view_distance=3.12","view_distance=2.55"),
 ("v.shading.background_type='WORLD'","v.shading.background_type='VIEWPORT';v.shading.background_color=(.33,.326,.33)"),
 ("screen.name=='Animation' and ar.height>80","screen.name=='Animation' and ar.ui_type!='TIMELINE'"))
patch('lower.py',(""" c=center-a*19+up*21-d*1.1
 g.tube([c,c-a*3,c-a*14,c-a*16],[4,5.3,5.3,4],'hide',10)
 g.tube([c-a*15,c-a*16.4],1.55,'bark',7)""",""" c=center-a*19+up*22-d*2.25
 k=center-a*21+up*37.5-d*1.3
 g.tube([c,c-a*3.4,k-a*1.65,k],[3.6,3.8,3.4,3.7],'belt',8)
 h=unit([.997,.025,.077])
 g.tube([k+h*10.8,k+h*8.7,k-h*9.2,k-h*10.75],[3.9,5.35,5.35,3.8],'hide',10)
 g.tube([k+h*9,k+h*11.23],1.7,'bark',7)
 g.tube([k-h*9,k-h*11.23],1.65,'bark',7)"""))
patch('head.py',("99-abs(i)*2-(i%3)*2","101.85-abs(i)*1.95-(i%3)*1.5"),("24-abs(i)*1.7,91-abs(i)*1.5,3","24-abs(i)*1.7,93.6-abs(i)*1.5,3.6"))
