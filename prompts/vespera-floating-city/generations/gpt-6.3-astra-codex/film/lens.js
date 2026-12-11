import * as T from './vendor/three.module.js';
import {u} from './light.js';
import {V} from './forms.js';

const quadVS=`varying vec2 v;
void main(){
    v=uv;gl_Position=vec4(position.xy,0.,1.);
}`;
const blur=`
varying vec2 v;
uniform sampler2D src;
uniform vec2 stepUV;
uniform float threshold;
vec3 tap(vec2 uv){
    vec3 c=clamp(texture2D(src,uv).rgb,0.,12.);
    float y=max(c.r,max(c.g,c.b));
    return c*mix(1.,smoothstep(.57,1.64,y),threshold);
}
void main(){
    vec3 c=tap(v)*.227027;
    c+=.316216*(tap(v+stepUV*1.384615)+tap(v-stepUV*1.384615));
    c+=.070270*(tap(v+stepUV*3.230769)+tap(v-stepUV*3.230769));
    gl_FragColor=vec4(c,1.);
}`;

const combine=`
varying vec2 v;
uniform sampler2D src,level0,level1,level2,level3,level4;
uniform vec2 pixel;
vec3 display(vec3 x){
    x=max(x,vec3(0.));
    vec3 s=(x*(2.51*x+.03))/(x*(2.43*x+.59)+.14);
    return pow(clamp(s,0.,1.),vec3(.45455));
}
void main(){
    vec2 p=v-.5;
    float r=dot(p,p);
    vec3 c=texture2D(src,v).rgb;
    vec3 glow=.24*texture2D(level0,v).rgb+.29*texture2D(level1,v).rgb+
        .35*texture2D(level2,v).rgb+.43*texture2D(level3,v).rgb+.4*texture2D(level4,v).rgb;
    c=c+glow*.77;
    c*=vec3(.98,.985,1.02)*(1.04-.58*r);
    c=display(c*.86);
    c=mix(vec3(dot(c,vec3(.23,.69,.08))),c,1.065);
    c+=vec3(.006,.007,.015);
    float grain=fract(52.982*fract(dot(gl_FragCoord.xy,vec2(.06711,.00584))))-.5;
    gl_FragColor=vec4(c+grain*.005,1.);
}`;

export class Lens{
    constructor(renderer,width,height,hq){
        this.ren=renderer;
        this.mirror=new T.PerspectiveCamera();
        this.screen=new T.Camera();
        this.blur=new T.ShaderMaterial({vertexShader:quadVS,fragmentShader:blur,
            uniforms:{src:{value:null},stepUV:{value:new T.Vector2()},threshold:{value:0}}});
        this.quad=new T.Mesh(new T.PlaneGeometry(2,2),this.blur);
        this.quad.frustumCulled=false;
        this.combine=new T.ShaderMaterial({vertexShader:quadVS,fragmentShader:combine,
            uniforms:{src:{value:null},pixel:{value:new T.Vector2()}}});
        this.hq=hq;
        this.resize(width,height);
    }
    resize(w,h){
        if(this.main)[this.main,this.ref,...this.chain.flat()].forEach(t=>t.dispose());
        this.ren.setSize(w,h,false);
        u.res.value.set(w,h);
        const make=(d,depth=false,aa=0)=>new T.WebGLRenderTarget(Math.max(1,Math.floor(w/d)),Math.max(1,Math.floor(h/d)),
            {type:T.HalfFloatType,depthBuffer:depth,samples:aa});
        this.main=make(1,true,this.hq?4:0);
        this.ref=make(this.hq?1.5:2.6,true);
        this.chain=[];
        for(let i=0;i<5;i++){
            const d=2**(i+1);
            const pair=[make(d),make(d)];
            this.chain.push(pair);
            this.combine.uniforms['level'+i]={value:pair[1].texture};
        }
        this.combine.uniforms.src.value=this.main.texture;
        this.combine.uniforms.pixel.value.set(1/w,1/h);
    }
    draw(world,cam,surface){
        const rc=this.mirror, r=this.ren;
        cam.updateMatrixWorld();
        rc.copy(cam);
        rc.position.y=-cam.position.y;
        const dir=cam.getWorldDirection(V());
        dir.y*=-1;
        rc.up.setFromMatrixColumn(cam.matrixWorld,1);rc.up.y*=-1;
        rc.lookAt(dir.add(rc.position));rc.updateMatrixWorld();
        u.mirrorVP.value.multiplyMatrices(rc.projectionMatrix,rc.matrixWorldInverse);
        u.reflected.value=1;surface.visible=false;
        r.setRenderTarget(this.ref);r.render(world,rc);
        u.mirror.value=this.ref.texture;
        u.reflected.value=0;surface.visible=true;
        r.setRenderTarget(this.main);r.render(world,cam);
        let input=this.main.texture;
        this.quad.material=this.blur;
        const b=this.blur.uniforms;
        for(let i=0;i<this.chain.length;i++){
            for(let j=0;j<2;j++){
                const rt=this.chain[i][j];
                b.src.value=input;
                b.stepUV.value.set(j?0:1/rt.width,j?1/rt.height:0);
                b.threshold.value=i===0&&j===0?1:0;
                r.setRenderTarget(rt);r.render(this.quad,this.screen);input=rt.texture;
            }
        }
        this.quad.material=this.combine;
        r.setRenderTarget(null);r.render(this.quad,this.screen);
    }
}
