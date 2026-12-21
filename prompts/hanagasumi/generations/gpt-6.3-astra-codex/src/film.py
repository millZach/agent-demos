"""Hanagasumi | offline GL 4.3 renderer. Run from the project root."""
import moderngl as gl,numpy as np, math,cv2, sys,time,os,subprocess,argparse
from pathlib import Path
from math import cos,sin,pi
src=Path(__file__).parent
cv2.setNumThreads(3)
def norm(t):return t/np.linalg.norm(t)
def basis(p,t,up=(0,0,1)):
    f=norm(np.array(t)-p);r=norm(np.cross(f,up));u=np.cross(r,f)
    v=np.eye(4);v[:3,:3]=np.stack([r,u,-f]);v[:3,3]=-v[:3,:3]@p
    return v,r,u,f
def drawcam(p,t,fov,flip=False):
    p=np.array(p,dtype=float);t=np.array(t,dtype=float)
    if flip:p[2]*=-1;t[2]*=-1
    v,r,u,f=basis(p,t)
    k=math.tan(fov*pi/360)
    a,b=.15,1000.
    proj=np.array([[1/k/(16/9),0,0,0],[0,1/k,0,0],[0,0,(b+a)/(a-b),2*b*a/(a-b)],[0,0,-1,0.]])
    return dict(eye=p,R=r,U=u,F=f,tanF=k,aspect=16/9,VP=proj@v)
sun=norm(np.array([.658,.748,.156]))
def sunCam(t,w):
    p=np.array(t)+sun*320
    v,r,u,f=basis(p,t)
    proj=np.diag([2/w,2/w,-2/640.,1.]);proj[2,3]=-1.
    return dict(eye=p,VP=proj@v,R=r,U=u,F=f)
def blossom(n,mode):
    rng=np.random.default_rng(92+mode)
    img=np.zeros((n,n,4),np.uint8)
    a=rng.uniform
    def dot(x,y,r,c):
        cv2.circle(img,(round(x*n),round(y*n)),max(1,round(r*n)),c,-1,cv2.LINE_AA)
    for i in range([71,108,14][mode]):
        t=a(0,6.28);r=a(.0,.392)**.79*.8
        x,y=.5+cos(t)*r,.5+sin(t)*r
        s=a(.047,.126) if mode!=2 else a(.081,.153)
        b=a(.69,1.01)*(.84+.25*y)
        for j in range([62,52,13][mode]):
            angle=a(0,6.28);q=s*a(0,.98)**.63
            X,Y=x+cos(angle)*q,y+sin(angle)*q
            v=int(np.clip(a(175,295)*b+32*(1-q/s),90,255))
            size=a(.011,.027) if mode!=2 else a(.032,.057)
            if mode==1:
                cv2.ellipse(img,(round(X*n),round(Y*n)),(int(n*size*.49),int(n*size*1.32)),a(0,180),0,360,(v,v,v,255),-1,cv2.LINE_AA)
            else:
                for k in range(5):
                    f=angle+k*pi*.4;dot(X+cos(f)*size*.65,Y+sin(f)*size*.65,size*.58,(v,int(v*.97),int(v*.97),255))
                dot(X,Y,size*.32,(179,75,81,255))
                if mode==2:dot(X,Y,size*.139,(255,205,96,255))
    return img
def camera(t):
    def move(a,b,u):return np.array(a)+(np.array(b)-a)*u
    if t<4.375:
        k=t/4.375; a=-.439+k*.165;d=377-108*k
        return [sin(a)*d,-cos(a)*d,6+35*k],move([-1,0,-5],[-1,0,7],k),31+k*2.1
    if t<8.75:
        k=(t-4.375)/4.375
        return move([-17.2,-49.6,5.61],[-8.6,-49.61,4.28],k),move([-4.8,-32,2.32],[-3.6,-31,2.21],k),33
    if t<11.875:
        k=(t-8.75)/3.125
        return move([-19,-29,6.01],[-10.5,-24.8,6.22],k),move([2,-16.8,7.85],[5,-16.4,8.32],k),41
    if t<15.625:
        k=(t-11.875)/3.75
        a=-.448-.513*k
        return [-16+sin(a)*62,24-cos(a)*62,35+13*k],[-12.5,22,47.89+1.65*k],44.7
    k=(t-15.625)/4.375
    k=k+.62*(k*k-k*k*k)
    a=.86-.66*k;d=142+192*k-26*k*k
    return [sin(a)*d,-cos(a)*d,101-36*k],move([-8,8,22],[0,0,-1],k),38
full="""#version 430
out vec2 uv;
void main(){
 uv=vec2((gl_VertexID<<1)&2,gl_VertexID&2);
 gl_Position=vec4(uv*2.-1.,.9999999,1.);
}"""
def shader(f):return (src/f).read_text()
def setv(prog,**kw):
    for k,v in kw.items():
        if k not in prog:continue
        if isinstance(v,np.ndarray) and v.ndim==2:prog[k].write(v.T.astype('f4').tobytes())
        elif isinstance(v,(tuple,list,np.ndarray)):prog[k].value=tuple(v)
        else:prog[k].value=v
class Film:
    def __init__(self,W,H,hq):
        c=self.c=gl.create_standalone_context(require=430)
        print(c.info['GL_RENDERER'],W,H,flush=True)
        common='#version 430\n'+shader('common.glsl')
        self.sky=c.program(vertex_shader=full,fragment_shader=common+shader('sky.frag'))
        self.city=c.program(vertex_shader=shader('city.vert'),fragment_shader=common+shader('city.frag'))
        self.post=c.program(vertex_shader=full,fragment_shader=shader('post.frag'))
        self.tri=c.vertex_array(self.sky,[]);self.output=c.vertex_array(self.post,[])
        self.mem=[];self.vaos=[]
        with np.load('city.npz') as data:
            for key in data.files:
                if not key.startswith('v_'): continue
                q=key[2:];v=data[key];i=data['i_'+q]
                self.vaos.append((q,c.vertex_array(self.city,[(c.buffer(v),'3f 3f 1f','pos','nor','shade'),(c.buffer(i),'3f 3f 3f 3f 3f 1f 1f /i','ex','ey','ez','center','tint','mat','anim')]),len(i)))
        self.size=(W,H)
        def frame(size,depth=True,f='f2'):
            color=c.texture(size,4,dtype=f)
            color.repeat_x=color.repeat_y=False
            return c.framebuffer([color],c.depth_texture(size) if depth else None)
        self.view=frame(self.size);self.final=frame(self.size,False,'f1')
        self.reflect=frame((W//2,H//2))
        self.shadows=[]
        self.look=sunCam((0,0,0),338);self.near=sunCam((0,-17,6),94)
        rng=np.random.default_rng(23)
        tex=[c.texture((256,256),1,rng.bytes(256**2)),c.texture3d((128,)*3,1,rng.bytes(128**3))]
        for j in range(3):
            tex.append(c.texture((512,512),4,blossom(512,j)))
            tex[-1].build_mipmaps();tex[-1].repeat_x=tex[-1].repeat_y=False
        for s in ((6144,4096) if hq else (4096,3072)):
            d=c.depth_texture((s,s))
            d.repeat_x=d.repeat_y=False
            tex.append(d);self.shadows.append(c.framebuffer(depth_attachment=d))
        tex.extend([self.reflect.color_attachments[0],self.view.color_attachments[0],self.view.depth_attachment])
        tex[-1].compare_func='';tex[-1].repeat_x=tex[-1].repeat_y=False
        self.mem=tex
        for j,(k,o) in enumerate(zip('noiseTex volume blossom green flowers sunDepth nearDepth reflected scene depth'.split(),tex)):
            o.use(j)
            for pr in [self.city,self.sky,self.post]:setv(pr,**{k:j})
        setv(self.city,lightVP=self.look['VP'],detailVP=self.near['VP'],sun=sun)
        setv(self.sky,sun=sun);setv(self.post,res=self.size)
        c.enable(gl.DEPTH_TEST)
        for fbo,cam in zip(self.shadows,[self.look,self.near]):
            fbo.use();fbo.clear(depth=1.)
            setv(self.city,**cam,time=7.5,**{'pass':1})
            self.draw(1)
        c.finish()
    def draw(self,p):
        for name,m,count in self.vaos:
            if p in (1,2) and (name in ('water','petal','leaf') or name.startswith('falls')):continue
            m.render(instances=count)
    def render(self,t,override=None,jitter=0):
        c=self.c;cam=override or camera(t)
        mirror=drawcam(*cam,True);normal=drawcam(*cam)
        normal['VP'][0,:]+=normal['VP'][3,:]*(.56*jitter/self.size[0])
        normal['VP'][1,:]+=normal['VP'][3,:]*(.48*jitter/self.size[1])
        setv(self.city,time=t,mirror=mirror['VP'])
        setv(self.sky,time=t);setv(self.post,time=t)
        for p,fbo,cam in [(2,self.reflect,mirror),(0,self.view,normal)]:
            fbo.use();fbo.clear(depth=1.)
            setv(self.sky,**cam);setv(self.city,**cam,**{'pass':p})
            self.tri.render(vertices=3);self.draw(p)
        self.mem[-2].build_mipmaps()
        self.final.use();self.final.clear()
        self.output.render(vertices=3)
        return np.frombuffer(self.final.read(components=3),np.uint8).reshape(self.size[1],self.size[0],3)[::-1,:,::-1]
if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--width',type=int,default=1152)
    parser.add_argument('--frames',type=float,nargs='+',default=[.1,4.9,5.1,9.9,10.1,14.4,14.6,19.9])
    parser.add_argument('--hq',action='store_true')
    parser.add_argument('--movie',action='store_true')
    parser.add_argument('--fps',type=int,default=24)
    parser.add_argument('--dest',default='checks')
    opt=parser.parse_args()
    W=opt.width;H=W*9//16
    start=time.time();film=Film(W,H,opt.hq)
    print('Load',time.time()-start,flush=True)
    if not opt.movie:
        Path(opt.dest).mkdir(parents=True,exist_ok=True)
        for t in opt.frames:
            a=time.time();b=film.render(t)
            cv2.imwrite(str(Path(opt.dest)/('shot_%05.2f.png'%t)),b)
            print('Shot',t,'seconds',round(time.time()-a,3),flush=True)
    else:
        proc=subprocess.Popen(['ffmpeg','-hide_banner','-loglevel','error','-y','-f','rawvideo','-pix_fmt','bgr24','-s',f'{W}x{H}','-r',str(opt.fps),'-i','-','-vf','scale=out_color_matrix=bt709,format=yuv420p','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-c:v','h264_nvenc','-preset','p6','-cq','15','-b:v','0','-an','picture.mp4'],stdin=subprocess.PIPE)
        for i in range(20*opt.fps):
            t=i/opt.fps
            left=film.render(t+.09/opt.fps,jitter=-1.)
            right=film.render(t+.62/opt.fps,jitter=1.)
            img=cv2.addWeighted(np.ascontiguousarray(left),.5,np.ascontiguousarray(right),.5,0)
            proc.stdin.write(np.ascontiguousarray(img))
            if i%24==0:print(i,round(time.time()-start,1),flush=True)
        proc.stdin.close();sys.exit(proc.wait())
