import sys; sys.path[:0]=["/root/work/wideopen/src"]
import look, numpy as np, parts, bpy
look.empty(); f=parts.get("face"); h=f.load("rough","us"); m=h["skin"].data; v=np.empty(len(m.vertices)*3); m.vertices.foreach_get("co",v); v=v.reshape(-1,3); v=v@np.array(h["skin"].matrix_local)[:3,:3].T+np.array(h["skin"].matrix_local)[:3,3]
print("rows", len(v))
for z in np.arange(-.10,-.225,-.008):
    q=v[abs(v[:,2]-z)<.003]
    if len(q): print(f"z {z:.3f} n {len(q)} x {q[:,0].min():.3f} {q[:,0].max():.3f} y {q[:,1].min():.3f} {q[:,1].max():.3f}  xmid-y {q[abs(q[:,0])<.01][:,1].min() if (abs(q[:,0])<.01).any() else 0:.3f} {q[abs(q[:,0])<.01][:,1].max() if (abs(q[:,0])<.01).any() else 0:.3f}")
