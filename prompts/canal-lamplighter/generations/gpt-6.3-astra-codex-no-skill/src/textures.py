p='paint.py';s=open(p).read().replace("s.write_to_png('checks/paint.png')","exec(open('clothpaint.py').read())\ns.write_to_png('checks/paint.png')")
open(p,'w').write(s)
p='geom.py';s=open(p).read().replace("        colors=mesh.color_attributes.new",'''        if self.name.startswith("04"):
            # seam at the wearer's right underarm
            for poly in mesh.polygons:
                U=[self.uvs[i][0] for i in poly.vertices]
                if max(U)-min(U)>.25:
                    for li in poly.loop_indices:
                        if UV.data[li].uv.x<.05:UV.data[li].uv.x=668/2048
        colors=mesh.color_attributes.new''')
open(p,'w').write(s)
p='clothes.py';s=open(p).read().replace("stack(body,shirt,torsoW,32,fun=shape,shade=.25)","""def jacketUV(u,t,p):
    return uv((170+166*sin(t)) if cos(t)>-.001 else 502-166*sin(t),1607+2.43*(p.z-150))
stack(body,shirt,torsoW,32,fun=shape,style=jacketUV,shade=.25)""").replace('mix(c,navyd,.6*sstep','mix(c,navyd,.13*sstep')
s=s.replace("for back in [False,True]:\n    for pts in","for back in []:\n    for pts in")
open(p,'w').write(s)
p='arms.py';s=open(p).read().replace('shade=.26,callback=sleevefold','shade=.26,style=lambda u,t,p:uv(848.5+162.5*sin(t),1600+205*u),callback=sleevefold')
open(p,'w').write(s)
p='legs.py';s=open(p).read().replace('stack(pants,cloth,legW,20,fun=creases,shade=.29)','stack(pants,cloth,legW,18,fun=creases,style=lambda u,t,p:uv(848.5+162.5*sin(t),1822+1.37*max(0,p.z-530)),shade=.29)')
s=s[:s.index('# graphic knife folds')]+s[s.index('mirror(a)'):]
s=s.replace('(658.3,72,9,23.6,28.4),(661,72,9,23.4,28.4),(662,72,9,22.7,27.5)','(658.3,72,9,24.1,28.95),(661,72,9,24.05,28.85),(662,72,9,23.8,28.1)').replace('],hide,s,16)','],hide,s,18)')
open(p,'w').write(s)
p='head.py';s=open(p).read().replace('return portrait(p) if cos(t)>-.3 else uv(48,519)',"""return portrait(p) if cos(t)>-.3 else uv(89,900)""")
open(p,'w').write(s)
