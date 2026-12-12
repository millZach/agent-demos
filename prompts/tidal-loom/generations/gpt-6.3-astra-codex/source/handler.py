import bpy
from mathutils import Matrix
def animate(sc,graph=None):
    t=(sc.frame_current_final-1)/30
    eye,at,lens,stop,roll=camera(t)
    cam=sc.camera
    cam.location=eye
    axis=unit(eye-at)
    R=unit(np.cross(Y,axis))
    U=np.cross(axis,R)
    cam.rotation_euler=Matrix((R,U,axis)).transposed().to_euler()
    cam.rotation_euler.rotate_axis('Z',roll)
    cam.data.lens=lens;cam.data.dof.aperture_fstop=stop
    cam.data.dof.focus_distance=length(eye-at)
    for i,x in enumerate(liquid(t)):
        ob=bpy.data.objects['Silver '+str(i)]
        ob.hide_render=ob.hide_viewport=x is None
        if x is not None:
            ob.data.vertices.foreach_set('co',x.astype('f').ravel())
            ob.data.update()
    for b in (0,1):
        for i in range(12):
            ob=bpy.data.objects['Suspension %s %02d'%(b,i)]
            ob.data.vertices.foreach_set('co',wire_shape(t,b,i).astype('f').ravel())
            ob.data.update()
    race=bpy.data.objects['Liquid race']
    angles=np.linspace(0,tau,900,endpoint=False)
    c=edge(angles)
    d=unit(np.roll(c,-1,0)-np.roll(c,1,0))
    a=unit(np.cross(d,Z));b=np.cross(a,d)
    q=np.arange(24)*tau/24
    sizes=(.035+.0045*np.sin(22*angles-3.86*t)+.0025*np.sin(37*angles-6.72*t+.5)+.0014*np.cos(63*angles+7.61*t))
    # Moving shoulders collect at the two feed nozzles before the pinch.
    def front(a,w):
        diff=(angles-a+pi)%tau-pi
        return np.exp(-(diff/(w*(1+.35*np.tanh(diff/w))))**2)
    seed=S(t,0,.47)
    sizes*=1-.29*seed
    for j in range(9):
        sizes+=seed*(.034*front(.57+.69813*j-.63*t,.050)+.014*front(.66+.69813*j-.63*t,.086))
    sizes+=.047*S(t,2.81,3.9)*(1-S(t,4.02,4.67))*front(pi-.51+.89*(1-S(t,2.71,4.19)),.079)
    k=c[:,None,:]+sizes[:,None,None]*(a[:,None,:]*np.cos(q)[:,None]+b[:,None,:]*np.sin(q)[:,None])
    race.data.vertices.foreach_set('co',k.astype('f').ravel());race.data.update()
def register_motion():
    for h in list(bpy.app.handlers.frame_change_pre):
        if getattr(h,'__name__','')=='animate':bpy.app.handlers.frame_change_pre.remove(h)
    bpy.app.handlers.frame_change_pre.append(animate)
    animate(bpy.context.scene)
register_motion()
