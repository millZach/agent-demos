from math import *
def basis(yaw=15,el=20,roll=11):
    a,b,c=map(radians,(yaw,el,roll))
    r=(cos(a),sin(a),0)
    u=(-sin(a)*sin(b),cos(a)*sin(b),cos(b))
    v=(sin(a)*cos(b),-cos(a)*cos(b),sin(b))
    return [tuple(x*cos(c)+y*sin(c) for x,y in zip(r,u)),tuple(x*sin(c)-y*cos(c) for x,y in zip(r,u)),v]
if __name__=='__main__':
 import numpy as np
 def test(yaw,el,roll,dist,zoom,cy):
    b=np.array(basis(yaw,el,roll))
    print(b[:2]*zoom)
    def project(x,y,z):
        u,v,w=b@(x,y,z)
        return np.round([852+zoom*u/(1-w/dist),cy+zoom*v/(1-w/dist)]).astype(int)
    for x in [-105,-70,-50,-30,-10,10,30,50,70,90,105]:
        print(x,*[tuple(map(int,project(x,y,z))) for y,z in [(0,0),(0,10),(-20,10),(-20,-10),(-34,10),(34,10)]])
 test(15,21,11,695,7.43,426)
 def unproj(U,V,Y):
    b=np.array(basis(15,21,11))
    v=np.array([U-852,V-426])
    m=b[:2]*7.43+v[:,None]*b[2]/695
    x,z=np.linalg.solve(m[:,[0,2]],v-m[:,1]*Y)
    return (round(float(x),1),Y,round(float(z),1))
 for row in [
 [(44,244,-42),(96,194,-30),(81,316,-40),(110,355,-37),(241,86,39),(284,71,35)],
 [(181,307,-44),(279,343,-44),(394,302,-37),(373,236,-20),(390,380,-40),(523,330,-31),(469,474,-28),(250,399,-36)],
 [(458,294,-27),(521,211,-7),(807,240,9),(930,294,8),(740,430,-26),(879,344,-14),(922,465,-24),(790,509,-23),(1004,454,-24),(1062,429,-14),(1033,533,-24),(1093,375,1)],
 [(1155,459,-10),(1310,512,0),(1385,603,-16),(1564,652,-2),(1611,711,-1),(1603,729,-1),(1163,603,-19),(856,604,-15),(566,486,-19),(743,547,-21)]]:
    print([unproj(*p) for p in row])
