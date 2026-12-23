"""How fast we turn and how hard that starts (degrees a second, degrees a second per second), every .2 s. Limits 45 and 60."""
import sys; sys.path[:0]=["src","space"]
import numpy as np, sppath as P
T=np.arange(28.35,37.36,1/60); M=np.array([P.eye(t)["m"][:3,:3] for t in T]); D=np.einsum("nji,njk->nik",M[:-1],M[1:]); w=np.degrees(np.arccos(np.clip((np.trace(D,axis1=1,axis2=2)-1)/2,-1,1)))*60; acc=np.gradient(w)*60
print("fastest %.0f at %.2f s, up turn %.0f degrees, hardest %.0f at %.2f s"%(w.max(),T[w.argmax()],P._hd["whole"],np.abs(acc).max(),T[np.abs(acc).argmax()]))
print("  ".join("%.2f: %.0f/%.0f"%(T[i],w[i:i+12].max(),np.abs(acc[i:i+12]).max()) for i in range(0,len(w),12)))
