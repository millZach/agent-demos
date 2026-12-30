import os,sys,numpy as np
sys.path.append(os.path.abspath("mesh-wizard/head"))
import head
F={'pupil':[(1500.5,199),(1592.5,198)],'eye_in':[(1522,204),(1570,203.5)],'eye_out':[(1479,202.5),(1615,201)],'lid_top':[(1500,193.5),(1592,192)],'lid_low':[(1500,205.3),(1592,204.1)],'nostril':[(1517,253),(1578,252)],'mouth_corner':[(1505,292),(1593,291)],'iris':[(1492,199),(1509,199)],'ear_top':[(1427,196),(1667,194)],'ear_low':[(1448,282),(1650,281)],'cheek':[(1448.5,246),(1646,245)],'jaw':[(1453,292),(1642,291)],'chin_side':[(1462,328),(1632,327)],'neck':[(1469,399),(1626,398)],'nose_tip':(1547,242),'nose_base':(1547,265),'lip_top':(1549,282),'mouth':(1548,294),'lip_low':(1548,312),'chin':(1549,364)}
S={'pupil':(568.8,61.5),'forehead':(565.,48),'bridge':(563.5,61),'nose_tip':(553.5,76.5),'nose_base':(560,81),'lip_top':(559.5,86.5),'lip_low':(560.,92),'chin_dent':(563.,96.5),'chin_front':(561.5,102.),'chin':(567,108),'throat':(584.,108),'neck_front':(589.5,121),'jaw_corner':(600,88),'ear_top':(612,58.5),'ear_low':(604,83),'ear_front':(600,69),'ear_back':(619,67)}
def fit():
    H=head.fit(F,S,shape=.2)
    v=H['verts'];x,y,z=v.T; k=H['front']['k'];h=198.5-z/k; w=abs(x)/k
    # round the jaw at the turn, add a little lift to each lip corner
    v[:,0]*=1.-.058*np.exp(-((h-325)/12)**2)*head.ss(58,85,w)*head.ss(.065,.025,y)
    smile=np.exp(-((h-292)/17)**2)*head.ss(13,45,w)*head.ss(66,48,w)*head.ss(.019,-.002,y)
    v[:,2]+=k*smile*1.75
    v[:,1]+=k*smile*.8
    v[:,1]-=k*1.55*np.exp(-((h-243)/8)**2)*np.exp(-((w-8)/6)**2)*head.ss(0,-.02,y)
    # prevent the last neck ring flaring outside the stand collar
    v[:,0]=np.sign(x)*np.minimum(abs(x), k*(78+np.maximum(405-h,0)*.48))
    # Give the alae a fuller rim under the soft nose tip.
    v[:,0]*=1.+.058*np.exp(-((h-243)/20)**2)*head.ss(38,21,w)*head.ss(.001,-.014,y)
    v[:,2]-=k*1.12*np.exp(-((h-249)/17)**2)*head.ss(38,21,w)*head.ss(.001,-.014,y)
    return H
if __name__=='__main__':
    H=fit()
    head.check(H,'reference.png','reference.png','checks/fit.png',size=672)
    v=head.build(H,(0,568.8,720),44.6)['skin'][0];print(np.round(np.c_[v[:,0],v[:,1],784-v[:,2]][head.D['ring']],1))
    for i in range(14,143,4):
        a=v[np.abs(v[:,2]-784+i)<2]
        if len(a):print(i, np.round([a[:,0].max(),a[:,1].min(),a[:,1].max()],1))
    if 'paint' in sys.argv:
        head.paint(H,'reference.png','reference.png','tex/Face.png','tex/Face.n.png','tex/Face.r.png',size=1024,hair=(.18,.13,.11),delight=.44)
        head.paint_eyes(H,'reference.png','tex/Gaze.png',white=(.635,.56,.52))

        # Restore smile folds and freckles with a feathered mask, in the UVs of the finished relief.
        P,N,K=head._texels(H['verts'],1024)
        X,Y,Z=np.moveaxis(P,2,0)
        x=abs(X)/H['front']['k'];z=198.5-Z/H['front']['k']
        a=head._to_front(H,P);a[...,0]+=head.ss(207,275,z)*1.3
        val=head._take(head._open('reference.png'),a)
        mask=head.ss(.18,.58,-N[:,:,1])*(K==0)*head.ss(.028,.012,Y)*head.ss(82,124,z)*head.ss(369,330,z)*head.ss(99,82,x)
        orbit=np.hypot((x-46)/29,(z-199)/9)
        mask*=head.ss(1.,1.35,orbit)
        mask*=1.-head.ss(35,22,x)*head.ss(215,242,z)*head.ss(279,258,z)
        c=head._open('tex/Face.png')
        f=mask*(.7+.18*head.ss(240,282,z))
        c+=f[...,None]*(val-c)
        c=c*np.array([1.055,1.035,1.012])
        # Restore high spatial frequencies lost in fitting and filtering.
        extra=(c-head._blur(c,2))*.39
        c+=extra*(K==0)[...,None]
        # Ear folds seen at the side and below the escaping locks
        e=K==1
        base=np.array([.695,.451,.341])
        up=(head._to_side(H,P[e]))
        uu=up[:,0];vv=up[:,1]
        tone=-.13*np.exp(-((uu-605)/3.6)**2-((vv-70.)/4.5)**2)+.067*np.exp(-((uu-612.)/2.1)**2-((vv-70.)/4.)**2)
        # Inner Y of the pinna and helical rim in the profile sheet.
        zz=(vv-68.)+.28*(uu-609.5)
        xx=(uu-609.5)+.27*(vv-68.)
        rr=np.hypot(xx/6.1,zz/9.08)
        tone-=.176*np.exp(-((rr-.79)/.163)**2)*head.ss(2.,-4.,zz)
        tone+=.092*np.exp(-((rr-1.05)/.16)**2)
        tone-=.128*np.exp(-((zz+.7-.63*xx)/1.21)**2-(xx/5.3)**2)
        tone+=.115*np.exp(-((zz+2.25-.69*xx)/1.06)**2-(xx/4.1)**2)
        tone-=.127*np.exp(-((zz-5.27+.2*xx)/1.52)**2-(xx/3.73)**2)
        c[e]=.64*c[e]+.36*base+tone[:,None]
        # Freckles and smile lines from the sheet survive mip filtering.
        grain=val-head._blur(val,3.4)
        c+=np.minimum(grain,0.)*(mask*head.ss(200,228,z)*head.ss(321,283,z)*.57)[...,None]
        c+=np.array([.004,-.002,-.004])[None,None,:]*mask[...,None]
        c+=np.array([.077,.027,.025])*(K>2)[...,None]
        c+=.014*head.ss(1.6,.98,orbit)[...,None]
        philtrum=head.ss(282,287,z)*head.ss(294,291,z)*head.ss(46,26,x)*mask
        c-=philtrum[...,None]*[.019,.039,.029]
        wing=np.exp(-((z-254)/4.8)**2-((x-18)/8.25)**2)*head.ss(.003,-.01,Y)
        c+=wing[...,None]*[.04,.028,.019]
        c+=.009*np.exp(-((z-195)/14)**2-((x-46)/27)**2)[...,None]
        head._save(c,'tex/Face.png')
        c=head._open('tex/Gaze.png');j,i=np.mgrid[0:512,0:512]+.5
        q=np.hypot(i-256,j-257);d=np.exp(-((i-258)/6.)**2-((j-250)/3.3)**2)
        c=c*(.88+.12*head.ss(19,35,q))[...,None]+d[...,None]*[.66,.69,.71]
        c*=(1.-.12*head.ss(29,21,q))[...,None]
        c+=head.ss(28,20,q)[...,None]*head.ss(9,13,q)[...,None]*[.055,.007,-.011]
        head._save(c,'tex/Gaze.png')
