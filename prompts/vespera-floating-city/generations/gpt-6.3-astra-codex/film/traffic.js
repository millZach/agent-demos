import * as T from './vendor/three.module.js';
import {Kit,V,X,Y,Z,Q,ice,gold,coral,ivory,steel,glass,night,brass,PI,TAU,cos,sin,abs,sqrt,polar,rot,color,random as rand} from './forms.js';
import {material,math,u} from './light.js';
import {details} from './details.js';
import {railways} from './transit.js';
import {river} from './tide.js';

function boat(col,large){
    const k=new Kit(material);
    const hull=(v,r,z,clr)=>{
        const line=(radius,y)=>{
            const points=[];
            for(let i=0;i<=36;i++){
                const a=TAU*i/36;
                points.push(V(radius*sin(a)*(1-.36*cos(a)),y,z*cos(a)));
            }
            return points;
        };
        const upper=line(r,v);
        k.strip(line(.71*r,-.136),upper,clr);
        k.strip(upper,upper.map(p=>V(0,v,0)),ivory);
        k.rail(upper,.035,col,2,1.69);
    };
    hull(.379,.78,2.13,col);
    k.box(V(0,.52,-.234),1.29,.29,2.29,ivory);
    k.box(V(0,.81,-.26),1.22,.44,2.21,night);
    k.box(V(0,1.035,-.26),1.36,.11,2.34,col);
    k.box(V(0,1.14,-.27),.87,.099,1.47,steel);
    k.beam(V(0,1.12,-.54),V(0,1.74,-.67),.042,ivory);
    k.ball(V(0,1.75,-.67),.088,white,2,5.);
    k.box(V(0,.81,.854),1.11,.29,.033,0x53788a,0,5);
    for(let s of [-1,1]){
        k.add('ball',V(s*.64,.16,-.45),V(.234,.126,1.82),ivory);
        for(let i=0;i<5;i++)k.box(V(s*.617,.826,-1.13+.432*i),.031,.26,.336,i===0?ice:gold,0,2,.87);
        k.ball(V(s*.64,.76,.74),.061,s>0?coral:0x54ff8f,2,4.6);
        k.beam(V(s*.34,.42,1.66),V(s*.52,.42,1.05),.05,white,2,4.1);
    }
    const obj=k.finish();
    if(!large)obj.scale.setScalar(.71);
    return obj;
}
const white=0xffffff;
function wake(world){
    const n=37, g=new T.BufferGeometry();
    const pos=new T.BufferAttribute(new Float32Array(n*2*3),3);
    const tex=[],ix=[];
    for(let j=0;j<n;j++){
        const i=j*2;
        tex.push(0,j/(n-1),1,j/(n-1));
        if(j)ix.push(i-2,i-1,i,i,i-1,i+1);
    }
    g.setAttribute('position',pos);g.setAttribute('uv',new T.Float32BufferAttribute(tex,2));g.setIndex(ix);
    const m=new T.ShaderMaterial({uniforms:u,transparent:true,side:T.DoubleSide,depthWrite:false,
        vertexShader:`varying vec2 v;
        void main(){v=uv;gl_Position=projectionMatrix*viewMatrix*vec4(position,1.);}`,
        fragmentShader:math+`
        varying vec2 v;
        void main(){
            if(reflected>.5)discard;
            float x=sat(abs(v.x-.5)*2.);
            float t=v.y;
            float f=noise(vec2(v.x*23.,t*64.-clock*6.));
            float edge=1.-smoothstep(.027,.18,abs(x-.74+.083*sin(t*22.-clock*2.4)+.19*(f-.5)));
            float foam=exp(-5.*x)*.86+edge*.94+.12*(1.-x);
            gl_FragColor=vec4(.53,.97,1.13,foam*(.48+.46*f)*pow(sat(1.-t),1.26)*smoothstep(.0,.065,t));
        }`});
    const ribbon=new T.Mesh(g,m);
    ribbon.frustumCulled=false;ribbon.renderOrder=1;world.add(ribbon);
    return (sample,f,scale)=>{
        let prev=sample(f+.0008);
        for(let j=0;j<n;j++){
            const p=sample(f-.038*j/(n-1)*scale);
            const right=prev.clone().sub(p).cross(Y).normalize().multiplyScalar((.65+j*.081)*scale);
            pos.setXYZ(2*j,p.x+right.x,.055,p.z+right.z);
            pos.setXYZ(2*j+1,p.x-right.x,.055,p.z-right.z);
            prev=p;
        }
        pos.needsUpdate=true;
    };
}
function taxis(world,updates){
    const path=[];
    for(let z=-73;z<=73;z+=4)path.push(V(river(z)+4.4,0,z));
    path.push(V(4,0,83),V(6,0,91),V(1,0,95),V(-8,0,93),V(-9,0,86));
    for(let z=73;z>=-73;z-=4)path.push(V(river(z)-4.4,0,z));
    path.push(V(-4,0,-84),V(-6,0,-92),V(0,0,-95),V(8,0,-90),V(9,0,-84));
    const riverRun=new T.CatmullRomCurve3(path,true);
    riverRun.arcLengthDivisions=900;
    const sample=f=>riverRun.getPointAt(((f%1)+1)%1);
    for(let i=0;i<9;i++){
        const group=boat([0xff6a29,0x26c6cf,0xe64220,0xffa825][i%4],i%3!==0);
        world.add(group);
        const follow=wake(world);
        updates.push(t=>{
            const f=(t*.0112+i/9+.049)%1,p=sample(f);
            group.position.copy(p);group.lookAt(sample(f+.0021));
            group.position.y=.036+.034*sin(3.85*t+i*6.82);
            group.rotateZ(.026*sin(t*2.+i));
            follow(sample,f,group.scale.x);
        });
    }
}
function flyer(c){
    const k=new Kit(material);
    // Twin nacelles with swept canards, navigation lamps and a wraparound cabin.
    k.add('ball',V(0,0,0),V(.525,.422,1.82),ivory);
    k.add('ball',V(0,.215,.178),V(.474,.31,1.281),glass,0,5);
    k.add('ball',V(0,.318,-.419),V(.38,.231,.86),c);
    for(let s of [-1,1]){
        k.box(V(.89*s,.084,-.29),1.2,.137,.48,ivory,rot(s*.48));
        k.add('ball',V(1.35*s,.11,-.57),V(.231,.219,.93),c);
        k.cyl(V(1.35*s,.11,-1.37),.156,.198,steel,Q(X,PI/2));
        k.cyl(V(1.35*s,.11,-1.491),.136,.078,ice,Q(X,PI/2),2,6.21);
        k.box(V(1.56*s,.12,-.64),.041,.062,.84,ice,0,2,3.);
        k.beam(V(.35*s,.14,-.81),V(.64*s,.73,-1.49),.093,ivory);
        k.beam(V(.32*s,.017,1.28),V(.77*s,.011,1.064),.056,ivory);
        k.ball(V(1.41*s,.167,.191),.078,s===1?coral:0x37ff9e,2,6.7);
        k.ball(V(.277*s,-.082,1.46),.102,gold,2,6.8);
    }
    k.add('ball',V(0,-.17,-1.48),V(.216,.16,.38),ice,0,2,3.);
    return k.finish();
}
function air(world,updates){
    const amber=flyer(0xdd531f),pearl=flyer(0xe9dcbc);
    function squad(lane,count,speed,offset,size){
        const path=new T.CatmullRomCurve3(lane.map(p=>V(...p)),true);
        path.arcLengthDivisions=640;
        const sample=t=>path.getPointAt(((t%1)+1)%1);
        for(let i=0;i<count;i++){
            const group=(i%2?pearl:amber).clone();
            group.scale.setScalar(size*(1-(i%3)*.11));world.add(group);
            updates.push(t=>{
                const f=i/count+speed*t+offset;
                const p=sample(f),front=sample(f+.0014),back=sample(f-.0014);
                const turn=front.clone().sub(p).normalize().cross(p.clone().sub(back).normalize());
                group.position.copy(p);group.lookAt(front);
                group.rotateZ(T.MathUtils.clamp(turn.y*9,-.43,.43));
            });
        }
    }
    squad([[4,20,96],[10,23,51],[7,26,30],[4,14,11],[-5,15,-12],[-10,19,-36],
        [-6,24,-78],[34,24,-97],[81,32,-45],[88,27,35],[64,21,79]],6,.026,.301,.82);
    squad([[-19,38,84],[-64,32,44],[-88,22,10],[-78,24,-54],[-31,30,-94],
        [63,26,-80],[91,24,-12],[75,28,73]],8,.022,.04,.96);
    squad([[-27,53,-28],[-6,53,-22],[-4,49,6],[-30,52,17],[-51,58,-1],[-45,57,-21]],3,.058,.16,.68);
}
export function traffic(blocks,world){
    const updates=[];
    railways(blocks,world,updates);
    details(blocks,world,updates);
    taxis(world,updates);
    air(world,updates);
    return t=>updates.forEach(f=>f(t));
}
