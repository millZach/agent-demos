"""Check the projected wool, pad and peg against the current STEP3B bakes.

Run with python -B check_cloth.py from flow. Output only, no Blender. The
visibility test measures obstruction by the finger alone, ignoring the rest
of the set, garment self-occlusion and the gripper above the wooden peg.
"""
import numpy as np
from plan_camera2 import Curve, master, axes, norm
import clock
import heron_move as hm
import ox_move as om
import sock_move as sm
import line_move as line

def camera(q,p):
    xyz=(p-q[:3])@axes(q[None])[0].T
    return np.c_[xyz[:,:2]*np.array([1,-1])*2560*q[6]/36/xyz[:,2:3]+[1280,720],xyz[:,2]]

def edges(q,p):
    xy=camera(q,p)[:,:2]
    return np.r_[xy.min(0),[2560,1440]-xy.max(0)]

def sample_range(a,b):
    return np.arange(round(60*a),round(60*b)+1)/60

def crop(title,times,views,points):
    gaps=np.stack([edges(q,p) for q,p in zip(views,points)])
    print('%s margins L/T/R/B in px'%title,*['%.0f @ %.3f'%(v,times[i]) for i,v in zip(gaps.argmin(0),gaps.min(0))])
    clipped=times[gaps.min(1)<0]
    if len(clipped):
        print('  cut %d of %d pictures, first %.3f last %.3f'%(len(clipped),len(times),clipped[0],clipped[-1]))
    return gaps

def dusk(film):
    if not hasattr(sm,'insert') or 'insP' not in sm._d():
        print('No new dusk table here yet.')
        return
    u=sample_range(0,3.8)
    cloth=np.array([sm.insert(v)+[0,*clock.sway(v)] for v in u])
    views=film(u+14.2)
    gap=crop('insert',u,views,cloth)
    size=[2560,1440]-gap[:,:2]-gap[:,2:]
    print('  sock size %d to %d wide, %d to %d high'%(size[:,0].min(),size[:,0].max(),size[:,1].min(),size[:,1].max()))
    mid=cloth.mean(1)
    extrema(u,mid[:,1],'dusk side swing')
    extrema(u,norm(np.gradient(mid,axis=0)*60),'dusk speed',True)
    for v in (.9,1.7,2.6):
        q=film(14.2+v)
        yaw=np.radians(6)
        win=np.array([[10.6+x*np.cos(yaw)+2.7*np.sin(yaw),37.2+x*np.sin(yaw)-2.7*np.cos(yaw),z+.1]
                      for x,z in ((-.05,5.475),(-1.30,3.58),(1.1,3.58))])
        sock=camera(q,cloth[round(v*60)])
        print('  u %.2f closest wool to top/left/right windows (px)'%v,*[round(norm(sock[:,:2]-p[:2]).min()) for p in camera(q,win)])

def flight(film):
    t=sample_range(14.2,20.)
    sm.side='night'
    return crop('break and flight',t,film(t+3.8),map(sm.cloth,t))

def finger_mask(q,pts,mesh):
    # Project just once, intersect each probe ray with the candidate
    # triangles in screen space, and compare perspective-correct depth.
    v,faces=mesh
    tri=camera(q,v)[faces]
    tri=tri[tri[:,:,2].min(1)>.03]
    lo,hi=tri[:,:,:2].min(1),tri[:,:,:2].max(1)
    def behind(p):
        hit=(lo[:,0]<p[0]) & (hi[:,0]>p[0]) & (lo[:,1]<p[1]) & (hi[:,1]>p[1])
        if not hit.any():
            return False
        a,b,c=tri[hit].transpose(1,0,2)
        def area(u,v):
            return (u[:,0]-p[0])*(v[:,1]-p[1])-(u[:,1]-p[1])*(v[:,0]-p[0])
        x,y,z=area(b,c),area(c,a),area(a,b)
        inside=((x>=0)&(y>=0)&(z>=0))|((x<=0)&(y<=0)&(z<=0))
        return np.any(inside & (np.abs(x/a[:,2]+y/b[:,2]+z/c[:,2])*(p[2]-.002)>np.abs(x+y+z)))
    return np.array([behind(p) for p in camera(q,pts)])

def extrema(t,x,name,maxima=False):
    d=np.diff(x)
    j=np.flatnonzero((d[:-1]>0)&(d[1:]<=0) if maxima else d[:-1]*d[1:]<0)+1
    print(name,' '.join('%.3f/%.3f'%(t[i],x[i]) for i in j[:12]))

def place(film):
    ts=sample_range(42.7,48.2)
    wool=np.array([sm.cloth(t) for t in ts])
    # The pad enters frame from the left as the camera leaves the Ox tool.
    entered=ts>=43.2
    crop('drape',ts[entered],film(ts[entered]+3.8),wool[entered])
    rings=wool.reshape(len(ts),61,36,3)
    centre=rings.mean(2)
    top=centre[:,0]
    y,z=np.array([line.strand(np.array([-2.41]),-.6,t) for t in ts]).reshape(-1,2).T
    print('Cuff positions relative to the front rope in mm')
    print('t       x      y      z   toe_y  toe_z  fold row  cuff m/s')
    velocity=np.gradient(top,axis=0)*60
    V=norm(velocity)
    acceleration=norm(np.gradient(velocity,axis=0))*60
    times=np.flatnonzero((ts>=44.5)&(ts<=46.0))
    stop=times[acceleration[times].argmax()]
    print('Hardest cuff stop t %.5f, T %.5f at %.1f m/s^2'%(ts[stop],ts[stop]+3.8,acceleration[stop]))
    for k in range(78,271,6):
        side=centre[k,:,1]-y[k]
        fold=np.argmin(norm(centre[k,:,1:]-[y[k],z[k]]))
        print('%.2f %6.0f %6.0f %6.0f %6.0f %6.0f %7.0f %9.3f'%(ts[k],1000*(top[k,0]+2.41),
              side[0]*1000,1000*(top[k,2]-z[k]),side[-1]*1000,(centre[k,-1,2]-z[k])*1000,fold,V[k]))
    for a,b in ((44.,45.),(45.,46.1),(46.1,46.98),(47.,47.22)):
        j=np.where((ts>=a)&(ts<=b))[0]
        k=j[V[j].argmax()]
        print('cuff speed peak %.3f m/s at %.3f in %.2f..%.2f'%(V[k],ts[k],a,b))
    toe=centre[:,-6:].mean(1)
    j=ts>=47
    extrema(ts[j],toe[j,1],'toe swing (s / y)')
    extrema(ts[j],norm(np.gradient(toe,axis=0)[j])*60,'toe speed (s / m/s)',True)
    v,faces=hm.tip_mesh()
    print('t      contact pixel   cuff/toe separation px   % probes covered by pad for cuff, toe and peg')
    for t in (43.75,44.,44.25,44.50,44.75,45.,45.25,45.50,45.67,45.83,46.,46.33,46.7,47.):
        q=film(t+3.8)
        k=round((t-ts[0])*60)
        anchor=np.array([-2.41,y[k],z[k]])
        m=np.asarray(hm.tip(t))
        peg=np.asarray(om.grip(t))
        pts=np.vstack([rings[k,0,::3],rings[k,-6,::3],peg[:3,3]+np.arange(0,.081,.02)[:,None]*peg[:3,2]])
        mask=finger_mask(q,pts,(v@m[:3,:3].T+m[:3,3],faces))
        screen=camera(q,np.vstack([anchor,top[k],toe[k]]))
        print('%5.2f %4d %4d   %4d %4d    %3d%% %3d%% %3d%%'%(t,*screen[0,:2],*(screen[1,:2]-screen[2,:2]),
              *[100*x.mean() for x in np.split(mask,[12,24])]))

if __name__=='__main__':
    film=Curve(*master())
    dusk(film)
    flight(film)
    place(film)
