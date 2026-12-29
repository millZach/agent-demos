if 'reimport' in args:
    exec(open('motion.py').read().split('for frame in range(1,34):')[0])
    rig.animation_data_clear()
    for b in pb:b.matrix_basis=Matrix.Identity(4)
def poseleg(D,n,s,H,target):
    global frame
    frame=-1
    solveleg(D,n,s,H,target)
def stress(name,qa):
    if name=='sprint':
        D,h=actionPose(.31)
        h.z=-47
        D['Chest']=rx(17)@rz(-8)
        D['Neck']=rx(13)
        D['Head']=rx(2)
        for s in [1,-1]:
            n='.L' if s==1 else '.R'
            H=O['Hips']+h+D['Hips']@(O['Thigh'+n]-O['Hips'])
            G=Vector((s*33,164,70) if s==1 else (s*34,-65,151))
            poseleg(D,n,s,H,G)
            D['Foot'+n]=rx(25 if s==1 else 16)
            D['Toe'+n]=rx(0 if s==1 else 12)
            D['UpperArm'+n]=rx(-28*s)@ry(5*s)
            D['Forearm'+n]=rx(-54-29*s)@ry(14*s)
            D['Hand'+n]=D['Forearm'+n]@rz(-60*s)
            D['Skirt'+n]=rx(5 if s==1 else -42)@ry(-7*s)
            D['Tail'+n]=rx(32 if s==1 else 14)
            D['Vent']=rx(25)
            D['Hawser']=rx(-47)@ry(10);D['Glass']=rx(-12)
    else:
        h=Vector((0,0,0));D={}
        if name=='bend':
            h=Vector((0,83,-149))
            D['Chest']=rx(32);D['Spine']=rx(21);D['Neck']=rx(9);D['Head']=rx(-3)
            D['Hips']=rx(8)
            for s in [1,-1]:
                n='.L' if s==1 else '.R'
                H=O['Hips']+h+D['Hips']@(O['Thigh'+n]-O['Hips'])
                poseleg(D,n,s,H,Vector((s*79,18,57.4)))
                D['Foot'+n]=ident();D['Toe'+n]=ident()
                D['UpperArm'+n]=rx(-35)@ry(6*s)
                D['Forearm'+n]=rx(-68)@ry(12*s)
                D['Hand'+n]=D['Forearm'+n]@rz(-68*s)
                D['Skirt'+n]=rx(-43)@ry(-s*18)
                D['Tail'+n]=rx(22)@ry(-s*7)
            D['Vent']=rx(20)
            D['Glass']=rx(-49);D['Hawser']=rx(-49)
        if name=='reach':
            for s in [1,-1]:
                n='.L' if s==1 else '.R'
                D['Clavicle'+n]=ry(-24*s)
                D['UpperArm'+n]=ry(-137*s)
                D['Forearm'+n]=ry(-152*s)
                D['Hand'+n]=D['Forearm'+n]@rz(-31*s)
        if name=='twist':
            D['Spine']=rz(-22)
            D['Chest']=rz(-44)
            D['Neck']=rz(-64);D['Head']=rz(-79)
        if name=='turn':
            D['Neck']=rz(21);D['Head']=rz(58)
        if name=='grip':
            for digit in ['Pinky','Ring','Middle','Index','Thumb']:
                for i in range(1,4):
                    sgn=-1 if digit!='Thumb' else -.54
                    D[digit+str(i)+'.L']=rx(sgn*[0,49,120,157][i])
    applyPose(D,h)
    bpy.context.view_layer.update()
    for a in qa:
        if name=='reach':still(name+str(a),a,(0,559,149),554,619,721,samples=5)
        elif name=='turn':still(name+str(a),a,(0,557,106),176,524,623,samples=7)
        elif name=='grip':still(name+str(a),a,(151,564,365),113,407,427,samples=6)
        else:still(name+str(a),a,(0,571,422),846,582,851,samples=4)
for k,Q in [('sprint',[90,-30]),('bend',[88,2]),('reach',[14,193]),('twist',[24,148]),('turn',[32,97]),('grip',[8,-55])]:
    stress(k,Q)
applyPose({},Vector((0,0,0)))
sk=next(o.data.shape_keys for o in objs if o.data.shape_keys)
for k in sk.key_blocks[1:]:k.value=1.
bpy.context.view_layer.update()
for a in [0,42,84]:still('face'+str(a),a,(0,553,73),119,474,519,samples=5)
