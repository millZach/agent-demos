from math import radians,cos,sin,sqrt
sl=radians(28.5); sn,cs=sin(sl),cos(sl)
wrist=(150.,-12.,311.)
def local(x,y,z):return (wrist[0]+cs*x+sn*z,wrist[1]+y,wrist[2]-sn*x+cs*z)
finger_data=[('Little',-12.45,1.1,38.0,3.44,15.,9.5,8.7,-.193),('Ring',-4.55,.35,40.,3.92,17.7,11.5,10.1,-.071),('Middle',4.05,0,40.5,4.04,18.7,12.4,10.7,.046),('Index',12.87,-.38,39.,3.87,17.5,11.1,10.25,.183)]
def finger_axis(q):
 a=q[-1]
 return sin(a),0,cos(a)
thumb_base=(8.,-3.,12.)
thumb_mcp=(17.,-8.,24.)
thumb_ip=(22.,-9.4,35.)
thumb_tip=(26.,-9.3,44.8)
