p='pattern.py'
s=open(p).read().replace('(165,586,351),(185,576,393)','(162,585,355),(179,575,399)')
open(p,'w').write(s)
p='make.py';s=open(p).read().replace('(.42*sg,-.20,-.9)','(.39*sg,-.208,-.912)').replace(',83*S,armature',',85.5*S,armature').replace('shape=.32,finger_length=1.018,finger_width=1.06','shape=.36,finger_length=1.019,finger_width=1.071')
open(p,'w').write(s)
p='relax.py'
s=open(p).read().replace("'relaxed',.18","'relaxed',.135").replace("'Thumb',-10","'Thumb',-9.6").replace("'Index',-12","'Index',-14").replace("'Middle',-8","'Middle',-10.5").replace("'Ring',-4","'Ring',-7.5").replace("'Little',4.","'Little',1.")
open(p,'w').write(s)
p='motion.py'
s=open(p).read().replace("sg*(14 if not point else -3)","sg*(11 if pose=='fist' else 13.5 if not point else -1)")
s=s.replace("if pose=='relaxed':","""if pose=='fist':
            hands.pose(arm,s,'fist',.967,frame=f)
        if pose=='relaxed':""")
open(p,'w').write(s)
p='paint.py';s=open(p).read().replace('fold*18+hollow*14+long*8','fold*26+hollow*18+long*10').replace('+.018)*fade','+.018)*fade').replace('mask[:,:,1]**2)*.009','mask[:,:,1]**2)*-.038').replace('val*.71','val*1.18').replace('crease*.57','crease*.79')
s=s.replace('(.044*noise(1.1)','(.048*noise(1.1)').replace('mask[:,:,2]+.34','mask[:,:,2]+.34')
open(p,'w').write(s)
p='inspect_glb.py'
s=open(p).read().replace("if name=='Hands' and f in (21,41):","if name=='Hands' and f in (1,21,41):").replace("*(7 if f==41 else 3)","*(7 if f==41 else 5.8 if f==1 else 3.3)").replace('134 if f==1 else 126','137 if f==1 else 127').replace(',465,554)',',455,554)')
open(p,'w').write(s)
p='toolbelt.py'
s=open(p).read().replace('(283,5,-2),(284,6,1),(287,6,3.8),(296,6,4),(306,6,4)','(287,5,-2.8),(288,6,1),(290,6,3.4),(296,6,3.86),(306,6,3.62)').replace('c=a([-79.7,555.6,322])','c=a([-81.1,557.4,322])').replace("46),4.4,'block'","46),5.1,'block'").replace('C=a([81.,556.,374.])','C=a([83.,557.5,374.])')
s=s.replace('1.09','1.09').replace('d=9.6-2.52*q**8','d=9.6-3.14*q**6').replace('17.9 if sg>0 else 14.3','17.2 if sg>0 else 14.5').replace('2.65+b*1.3','2.2+b*1.1')
open(p,'w').write(s)
p='shirt.py'
s=open(p).read().replace('12,27.5,4','12,26.5,4').replace('23,27.8,2.5','23,27.1,2.5').replace('35,28.4,1.4','35,27.7,1.4').replace('0,cos(t))*(1-ramp(2,27,q))*2.','0,cos(t))*(1-ramp(2,27,q))*1.5')
s=s.replace("G3[5]+=unit(C-G3[5])*1.76","""G3[5]+=unit(C-G3[5])*2.55
        G3[9]+=unit(C-G3[9])*.72
        G3[2:5,:]+=np.sin(3*ts+sg*.83)[None,:,None]*T*1.63
        G3[4,:,2]+=1.22;G3[6,:,2]-=.65""")
s=s.replace('pts.append(C+T*(d+fall*1.24)','pts.append(C+T*(d+fall*1.1)').replace('2.63,1.25','2.92,1.45')
open(p,'w').write(s)
