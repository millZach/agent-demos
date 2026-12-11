import * as T from './vendor/three.module.js';
import {V,Kit,polar,random as ran,pick,TAU,cos,sin,sqrt,max,min,color,night,steel,ice,gold,brass,rot,Y} from './forms.js';
import {u,math,material} from './light.js';

const R=104;
export const river=z=>9*sin((z+2)*.049);
export const width=z=>10.8+1.9*cos(.095*z)+.005*max(0,Math.abs(z)-47)**2;
const falls=[[-.33,12,54],[.09,7,42],[.22,16,56],[.42,4,38],[.95,8,48],[1.24,3,33],
    [1.8,13,56],[2.59,4,39],[2.96,18,64],[3.19,6,51],[3.3,3,42],[3.72,7,40],
    [4.49,11,43],[4.69,5,32],[5.15,5,45],[5.52,15,53],[5.8,3,34]];
export function foundation(blocks){
    const k=new Kit(material);
    // Staggered prisms reveal consecutive strata, with a service gallery between them.
    for(let j=0;j<5;j++){
        const n=[318,255,193,145,83][j], r=[102,96,82,62,38][j];
        const y=[-.17,-5,-12,-21,-31][j], depth=[5,10,14,17,20][j];
        for(let i=0;i<n;i++){
            const a=TAU*(i+ran(-.12,.12))/n;
            const rad=r+ran(-1.4,.25)-(j>1?sin(a*13+j)*3.8:0);
            const tail=depth*ran(.75,1.44)+ran(0,j*3.8)+j*j*.65;
            const c=color(pick([0x364058,0x252d43,0x3b4156,0x4e5264,0x232a42,0x495469]),ran(.68,1.1));
            const w=ran(1.6,2.6);
            k.add('basalt',polar(a,rad,y-tail/2),V(w,tail,j?ran(3.9,8.4):1.7),c,rot(a),3);
            if(i%5===0 || (j===0&&i%3===0)){
                const h=tail*ran(.3,.95);
                k.add('basalt',polar(a,rad+1,y-h/2),V(.64,h,j?6.1:1.32),color(c,1.36),rot(a),3);
            }
            if(ran()<.18 && j>0){
                const h=ran(.38,1.95);
                k.add('stone',polar(a,rad+ran(3,10),y-tail-ran(2,9)),V(h,h*1.4,h),c,rot(a),3);
            }
        }
        k.cyl(V(0,y-depth*.47,0),r-.4,depth,0x24283c,0,3);
    }
    k.cyl(V(0,-.65,0),103.82,.98,0x1c3e4c);
    k.cyl(V(0,-6.45,0),101.1,2.15,night);
    k.cyl(V(0,-16,0),90,3,night);
    for(let j=0;j<48;j++){
        const a=TAU*j/48;
        for(let [r,y] of [[101.4,-6.9],[90.3,-16.5]]){
            k.loop(V(0,y,0),r,.29,steel,0,0,undefined,7,r,a,a+.126);
            k.loop(V(0,y+.33,0),r,.081,j%3?ice:gold,2,2.2,undefined,7,r,a,a+.104);
            for(let t=0;t<8;t++)k.box(polar(a+t*.014,r+.08,y-.48),.43,.22,.18,t%5?steel:gold,rot(a+t*.014),t%5?0:2,2);
        }
    }
    // A recessed levitation hub and six outriggers under the rock.
    for(let j=0;j<7;j++){
        const p=polar(TAU*j/6, j===6?0:55,j===6?-57:-42);
        let r=j===6?16:6.8;
        for(const [y,scale,h,c] of [[6,.92,14,steel],[0,1.04,2.4,night],[-1.3,.93,1.1,ice],[-2.4,1,1.3,steel],[-3.4,.8,1.05,night],[-4.1,.64,.63,ice]]){
            k.cyl(p.clone().add(V(0,y,0)),r*scale,h,c,0,c===ice?2:0,3.5);
        }
        for(let t=0;t<30;t++){
            const a=TAU*t/30;
            k.box(p.clone().add(polar(a,r,1)),r*.109,ran(1,4),1.38,t%3?steel:brass,rot(a));
        }
    }
    k.finish(blocks);
}
const worldVS=`
varying vec3 wp;
varying vec2 tex;
void main(){
    wp=(modelMatrix*vec4(position,1.)).xyz;
    tex=uv;
    gl_Position=projectionMatrix*viewMatrix*vec4(wp,1.);
}`;

export function ocean(scene){
    u.mirrorVP={value:new T.Matrix4()};
    const water=new T.Mesh(new T.CircleGeometry(R,392),new T.ShaderMaterial({
        uniforms:u,vertexShader:worldVS,fragmentShader:math+`
        varying vec3 wp;
        uniform sampler2D mirror;
        uniform mat4 mirrorVP;
        uniform vec2 res;
        vec2 ripple(vec2 p){
            float t=clock;
            float a=noise(p*vec2(.77,2.4)-vec2(t*.65,t*.87));
            float b=noise(p*vec2(2.4,6.)+vec2(-t*1.02,t*1.24));
            return vec2(a*.73+b*.27,noise(p*vec2(1.2,3.5)+vec2(t*.98,a*2.+t*.58)))-.5;
        }
        void main(){
            vec3 view=normalize(cameraPosition-wp);
            float dist=length(cameraPosition-wp);
            vec4 clip=mirrorVP*vec4(wp,1.);
            vec2 coord=.5+.5*clip.xy/clip.w;
            vec2 p=wp.xz;
            vec2 d=ripple(p)+.21*ripple(p*2.4);
            float far=1.-smoothstep(52.,370.,dist);
            float edge=104.-length(p);
            float ripples=smoothstep(.03,.9,edge);
            vec2 uv=coord+d*vec2(.006,.052)*(.22+.78*far);
            vec2 offset=vec2(.001,.002)*(.58+.42*far);
            vec3 reflection=texture2D(mirror,uv).rgb*.52+
                .24*(texture2D(mirror,uv+offset).rgb+texture2D(mirror,uv-offset).rgb);
            vec3 N=normalize(vec3(d.x*.19,1.,d.y*.21));
            float fres=pow(1.-sat(dot(N,view)),3.);
            vec3 deep=vec3(.006,.049,.098);
            vec3 sea=deep+vec3(.003,.075,.103)*(d.x+.35)*(.4+.6*far);
            sea+=vec3(.001,.2,.23)*exp(-edge*.38);
            vec3 c=mix(sea,reflection*vec3(.68,.89,1.),.28+.58*fres);
            c+=vec3(.13,.45,.51)*(1.-ripples)*(.55+d.y);
            c+=vec3(1.5,.94,.59)*pow(sat(dot(reflect(-view,N),normalize(vec3(-.72,.06,-.57)))),550.);
            gl_FragColor=vec4(mist(c,wp,.0006),1.);
        }`
    }));
    water.rotation.x=-Math.PI/2;
    scene.add(water);
    return water;
}
export function cascades(scene){
    const waterfall=new T.ShaderMaterial({uniforms:u,transparent:true,side:T.DoubleSide,depthWrite:false,
        vertexShader:worldVS,fragmentShader:math+`
        varying vec2 tex;
        varying vec3 wp;
        void main(){
            float y=tex.y;
            float x=tex.x;
            float flow=sqrt(y+.15)*10.-clock*2.05;
            float distort=(.025+.13*y)*noise(vec2(x*4.,flow*.33));
            float a=noise(vec2(x*53.+distort,flow*.34));
            float b=noise(vec2(x*128.+distort,flow*.78));
            float f=noise(vec2(x*28.,flow*1.44));
            float silk=.48*a+.26*b+.26*f;
            float foam=smoothstep(.31,.89,silk);
            vec3 c=mix(vec3(.035,.293,.421),vec3(.68,1.11,1.33),foam);
            c+=vec3(.26,.51,.56)*exp(-y*18.);
            float edge=smoothstep(.0,.064,min(1.-x,x)-.02*(1.-f));
            float alpha=edge*(.49+.61*foam)*(1.-smoothstep(.28+.28*a,.98,y));
            gl_FragColor=vec4(mist(c,wp,.00135),alpha);
        }`
    });
    const sprayPos=[],sprayData=[];
    for(const [a,w,h] of falls){
        const positions=[],uv=[],ix=[];
        const W=34,H=32;
        for(let j=0;j<=H;j++){
            let v=j/H;
            for(let i=0;i<=W;i++){
                const x=i/W;
                const angle=a+(x-.5)*w/R*(1+v*v*.19);
                const r=103.6+(1-Math.exp(-j*1.6))*1.56+sqrt(v)*4.92+(.07+.65*v)*sin(21*x);
                const p=polar(angle,r,.06-v**1.55*h);
                positions.push(...p.toArray());uv.push(x,v**1.55);
                if(i<W&&j<H){
                    const k=j*(W+1)+i;
                    ix.push(k,k+1,k+W+1,k+1,k+W+2,k+W+1);
                }
            }
        }
        const g=new T.BufferGeometry();
        g.setAttribute('position',new T.Float32BufferAttribute(positions,3));
        g.setAttribute('uv',new T.Float32BufferAttribute(uv,2));g.setIndex(ix);
        const mesh=new T.Mesh(g,waterfall);mesh.renderOrder=3;scene.add(mesh);
        for(let i=0;i<w*21;i++){
            sprayPos.push(a+ran(-.56,.56)*w/R,h,ran(0,1));
            sprayData.push(ran(.5,1.5),ran(-1.,1.),ran(0,1));
        }
    }
    const g=new T.BufferGeometry();
    g.setAttribute('position',new T.Float32BufferAttribute(sprayPos,3));
    g.setAttribute('info',new T.Float32BufferAttribute(sprayData,3));
    const spray=new T.Points(g,new T.ShaderMaterial({
        transparent:true,depthWrite:false,uniforms:u,blending:T.AdditiveBlending,
        vertexShader:math+`
        attribute vec3 info;
        varying float fade;
        uniform vec2 res;
        void main(){
            float t=fract(position.z+clock*.18*info.x);
            float a=position.x+info.y*t*t*.059;
            vec3 p=vec3(sin(a)*(105.+t*7.),.23-t*t*position.y,cos(a)*(105.+t*7.));
            vec4 pos=viewMatrix*vec4(p,1.);
            gl_Position=projectionMatrix*pos;
            float wisps=step(.73,info.z);
            gl_PointSize=clamp(res.y*projectionMatrix[1][1]*(.085+t*t*.24+wisps*t*t*13.)/(-pos.z),1.,240.);
            fade=(1.-smoothstep(.73,1.,t))*mix(.44,.056,wisps)*smoothstep(.0,.32,t);
        }`,
        fragmentShader:`varying float fade;
        void main(){
            float r=distance(gl_PointCoord,vec2(.5));
            gl_FragColor=vec4(.43,.83,1.,fade*(1.-smoothstep(.02,.48,r)));
        }`
    }));
    spray.frustumCulled=false;spray.renderOrder=4;scene.add(spray);
}
