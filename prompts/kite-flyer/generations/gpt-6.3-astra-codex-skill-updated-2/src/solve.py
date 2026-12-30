from clearparams import *
import clearparams as cm
from scipy.optimize import least_squares
cm.setup()
def setpose(f,params):
 deltas={}
 for i,dig in enumerate(cm.hands[:4]):
  if dig=='Index' and f==37:continue
  D=[[15,15,5],[11,15,7],[15,17.5,9],[15,15.6,6]] if f==19 else [[0,0,0],[7,7.5,5],[17,19.7,8],[15,15.5,6]]
  for k,d in enumerate(D[i]):
   deltas[dig+str(k+1)]=[-d+params[i]*(1 if k<2 else .4),0,params[i+4] if k==0 else 0]
 for k in range(3):
  deltas['Thumb'+str(k+1)]=[params[8+k],0,params[11+k] if k<2 else 0]
 return deltas
for f in [19,37]:
 def calc(params):
  v=np.array(evaluate(f,setpose(f,params)))
  target=np.array([-.35,-.35,-.35,-.35,-.34,-.34,-.30,-.3,-.3])
  if f==37:v[[0,4,6]]=target[[0,4,6]]
  return np.r_[v-target,params/np.array([12]*4+[6]*4+[19]*5)]
 print('start',f,calc(np.zeros(13))[:9])
 p=least_squares(calc,np.ones(13)*0.01,bounds=(-20,20),diff_step=0.001,jac='2-point',max_nfev=20,ftol=.0001,verbose=1)
 print(p.x,calc(p.x)[:9])
 print({k:list(np.array(d,float).round(2).tolist()) for k,d in setpose(f,p.x).items()})
