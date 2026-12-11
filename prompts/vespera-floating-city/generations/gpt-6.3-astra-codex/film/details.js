import * as T from './vendor/three.module.js';
import {V,Kit,random as rand,pick,rot,polar,color,Q,X,Y,Z,TAU,PI,sin,cos,max,min,abs,sqrt,ice,gold,coral,ivory,steel,night,brass,glass} from './forms.js';
import {u,material,math} from './light.js';
import {river,width} from './tide.js';

const add=(p,x,y,z)=>V(x,y,z).add(p);
const pearl=0xbad5df;
function clockwork(k,world,updates){
    const center=V(-27,75.76,-5);
    for(let i=0;i<2;i++){
        const axis=Q(X,.36+i*.13).multiply(Q(Z,.36-i*.79));
        const orbit=new T.Group();
        orbit.position.copy(center);orbit.quaternion.copy(axis);world.add(orbit);
        const planets=new Kit(material);
        for(let j=0;j<3;j++){
            const r=10.2+i*1.18;
            const p=polar(TAU*j/3,r);
            planets.ball(p,j?.36:.64,brass);
            planets.loop(p,j?.4:.69,.059,j?ice:gold,2,4.1,Q(X,PI*.49),24);
            planets.ball(add(p,0,.04,j?.336:.585),.157,ice,2,3.6);
        }
        const arm=planets.finish(orbit);
        updates.push(t=>arm.rotation.y=t*(i?.311:-.193)+i*1.81);
    }
    for(const [h,r] of [[.64,7.55],[.83,6.42],[.907,5.25]]){
        const p=V(-27,1.16+71*h,-5);
        for(let i=0;i<48;i++){
            const a=TAU*i/48;
            k.box(p.clone().add(polar(a,r+.085,0)),.073,1.98,.16,pearl,rot(a));
            k.box(p.clone().add(polar(a,r-.17,1.41)),.045,.45,.047,steel,rot(a));
            if(i%3===0){
                k.box(p.clone().add(polar(a,r+.12,-.516)),.137,.58,.177,gold,rot(a),2,1.78);
                k.box(p.clone().add(polar(a,r-.76,1.295)),.52,.27,.48,night,rot(a));
                k.add('gem',p.clone().add(polar(a,r-.76,1.59)),V(.284,.283,.264),0x35867a,0,6);
            }
            if(i%4===0){
                k.beam(p.clone().add(polar(a,r-.62,-.99)),p.clone().add(polar(a+.27,r*.564,-2.5)),.081,brass);
            }
        }
        k.loop(add(p,0,1.194,0),r-.47,.151,steel,0,0,undefined,80);
        k.loop(add(p,0,1.642,0),r-.17,.047,pearl,0,0,undefined,80);
        k.loop(add(p,0,1.225,0),r-1.23,.035,gold,2,2.09,undefined,80);
    }
    for(let j=0;j<8;j++){
        const y=2.8+j*4.67,a=j*.84,r=9.2-.38*j;
        const p=V(32,1.16+y,11).add(polar(a,2.0));
        k.loop(add(p,0,.83,0),r-.27,.034,pearl,0,0,undefined,64);
        k.loop(add(p,0,.47,0),r-.215,.071,steel,0,0,undefined,64);
        for(let i=0;i<48;i++){
            k.box(p.clone().add(polar(TAU*i/48,r-.27,.641)),.058,.45,.061,steel);
            if(i%4===0)k.ball(p.clone().add(polar(TAU*i/48,r-.27,.85)),.066,gold,2,2.3);
        }
    }
}
function biosphere(k,world,updates){
    const hub=V(21,4.2,-46);
    // An optically thin shell lets the illuminated botanical canopy show through.
    const shell=new T.Mesh(new T.SphereGeometry(10.54,64,32,0,TAU,0,PI/2),new T.ShaderMaterial({
        transparent:true,depthWrite:false,uniforms:u,
        vertexShader:`
        varying vec3 n,p;
        void main(){n=normal;p=(modelMatrix*vec4(position,1.)).xyz;
            gl_Position=projectionMatrix*viewMatrix*vec4(p,1.);}`,
        fragmentShader:math+`
        varying vec3 n,p;
        void main(){
            vec3 N=normalize(n),v=normalize(cameraPosition-p);
            vec3 r=reflect(-v,N);
            float f=pow(1.-sat(dot(N,v)),2.6);
            vec3 c=mix(vec3(.018,.13,.234),vec3(.145,.421,.56),.5+.5*r.y);
            c+=vec3(.32,.14,.067)*pow(sat(dot(r,normalize(vec3(-.72,.06,-.57)))),6.);
            c+=vec3(.83,.74,.51)*pow(sat(dot(r,sundir)),79.);
            gl_FragColor=vec4(c,.21+.60*f);
        }`
    }));
    shell.position.copy(hub);shell.scale.y=.981;shell.renderOrder=2;world.add(shell);
    k.cyl(hub,10.47,.264,0x225458);
    for(let j=0;j<3;j++){
        const p=add(hub,0,j*.48+.19,0);
        k.cyl(p,8.48-j*1.96,.52,0x214d52);
        k.loop(p,8.49-j*1.96,.092,ice,2,1.97,undefined,72);
    }
    for(let i=0;i<96;i++){
        const a=TAU*i/96,r=rand(4.5,9.9);
        let p=hub.clone().add(polar(a,r,rand(.12,1.16)));
        for(let j=0;j<5;j++){
            const q=rot(TAU*j/5).multiply(Q(X,.72));
            k.add('gem',add(p,0,.33,0),V(.15,rand(.37,1.38),.3),pick([0x218060,0x47aa7b,0x518960,0x1b7753]),q,6);
        }
    }
    for(let i=0;i<11;i++){
        let a=TAU*i/11;
        let root=hub.clone().add(polar(a,.72,1));
        let fork=hub.clone().add(polar(a+.34,1.62,4.86));
        k.beam(root,fork,.28,brass);
        k.beam(add(root,.126,.1,.16),add(fork,0,.21,.15),.06,gold,2,2.53);
        for(let j=0;j<4;j++){
            let r=rand(1.51,6.13);
            let v=hub.clone().add(polar(a+rand(-.34,.34),r,8.47-r*.39+rand(-1.,.6)));
            k.beam(fork,v,.124,brass);
            k.add('leaf',v,V(1.17,1.01,1.37),pick([0xb93c3d,0xda633d,0xf2aa46,0xeb7484]),rot(a),6);
            for(let l=0;l<7;l++){
                let p=add(v,rand(-1,1),rand(-1.,.53),rand(-1,1));
                k.add('gem',p,V(.69,.61,.61),pick([0xe14757,0xffaa63,0xe97f49,0xdb5980]),rot(a),6);
                k.ball(add(p,0,-.63,0),.082,gold,2,4.1);
            }
        }
    }
    const lights=new Kit(material);
    for(let i=0;i<121;i++){
        const a=rand(0,TAU),r=rand(3.7,8.8);
        lights.ball(polar(a,r,rand(1.67,sqrt(96-r*r))),rand(.037,.099),i%3?gold:ice,2,3.8);
    }
    const dots=lights.finish(world);dots.position.copy(hub);
    updates.push(t=>dots.rotation.y=.116*t);
}
function outdoor(k){
    function parasol(p,col){
        k.beam(p,add(p,0,1.04,0),.025,ivory);
        k.cyl(add(p,0,.35,0),.33,.061,brass);
        for(let j=0;j<10;j++){
            const a=j*TAU/10;
            const v=add(p,0,1.28,0);
            const edge=[a,a+TAU/10].map(t=>p.clone().add(polar(t,.797,1.04)));
            k.strip(edge,[v,v],j%2?col:ivory);
            k.beam(edge[0],edge[1],.018,ivory);
        }
        for(let a=0;a<TAU;a+=TAU/4){
            const v=p.clone().add(polar(a,.52,.179));
            k.box(v,.29,.33,.25,steel,rot(a));
            k.box(add(v,0,.16,0),.32,.055,.297,col,rot(a));
        }
    }
    const fountain=(x,z,r)=>{
        const p=V(x,1.17,z);
        k.cyl(p,r+.51,.16,steel);
        k.cyl(add(p,0,.141,0),r+.28,.22,pearl);
        k.cyl(add(p,0,.282,0),r,.075,0x229dba,0,5);
        k.loop(add(p,0,.32,0),r,.056,ice,2,2.14);
        for(let i=0;i<14;i++){
            const a=TAU*i/14;
            const arc=[];
            for(let m=0;m<=12;m++){
                const t=m/12;
                arc.push(p.clone().add(polar(a+t*.3,r*(.83-.69*t),.34+(1.+.5*(i%2))*sin(t*PI))));
            }
            k.rail(arc,.028,0x77dff5,2,1.31);
            k.ball(arc[0],.102,ice,2,2.63);
        }
        k.cyl(add(p,0,.58,0),.51,1.03,steel);
        k.add('gem',add(p,0,1.63,0),V(.48,.89,.48),gold,0,2,1.51);
    };
    fountain(6,-35,3.48);fountain(17.25,-62.4,2.31);fountain(-10,33,2.55);
    for(let [x,z] of [[5.55,-45],[10,-29],[-8,44],[21,18],[-23,-24],[20,-69]]){
        for(let i=0;i<4;i++)parasol(V(x+(i%2)*2.11,1.16,z+Math.floor(i/2)*2.36),i%3?0xc05b43:0x148c96);
    }
    // Waterfront handrails and inlaid strips of light follow each bend of the promenade.
    for(let s of [-1,1]){
        const pts=[];
        for(let z=-71;z<=71;z++){
            const p=V(river(z)+s*(width(z)+.162),1.15,z);
            const top=add(p,0,.323,0);
            if([-62,-31,-12,16,52,69].some(j=>abs(j-z)<3.47)){pts.length=0;continue}
            k.beam(p,top,.023,steel);
            if(pts.length){
                k.beam(pts.at(-1),top,.027,pearl);
                k.beam(add(pts.at(-1),0,-.152,0),add(top,0,-.152,0),.014,brass);
            }
            pts.push(top);
            if(z%7===0){
                const q=add(p,s*1.26,.181,0);
                const a=Math.atan((river(z+.1)+s*width(z+.1)-river(z)-s*width(z))*10);
                k.box(q,.34,.102,1.3,brass,rot(a));
                for(let u of [-.5,.5])k.box(add(q,sin(a)*u,-.102,cos(a)*u),.28,.19,.104,steel,rot(a));
            }
        }
    }
    // Slender pedestrian crossings and mooring lights link the outlying platforms.
    for(const z of [-79,79]){
        for(const x of [-26,26]){
            k.box(V(x,1.29,z),2.31,.295,11,pearl);
            for(const s of [-1,1]){
                k.box(V(x+s*1.09,1.64,z),.074,.087,11,gold,0,2,1.68);
                for(let i=-5;i<=5;i++)k.box(V(x+s*1.09,1.5,z+i),.068,.32,.052,steel);
            }
        }
    }
    for(let s of [-1,1])for(const z of [-54,-5,53]){
        const r=65*sqrt(1-(z/94)**2)+3.4;
        for(let i=0;i<15;i++){
            let x=s*(r-5.3+.74*i), y=1.26+1.03*sin(PI*i/14);
            k.box(V(x,y,z),.766,.289,2.58,pearl);
            for(let side of [-1,1]){
                k.box(V(x,y+.31,z+side*1.21),.077,.58,.094,steel);
                k.box(V(x,y+.59,z+side*1.21),.754,.066,.08,gold,0,2,1.83);
            }
        }
    }
}
export function details(blocks,world,updates){
    const k=new Kit(material);
    clockwork(k,world,updates);
    biosphere(k,world,updates);
    outdoor(k);
    k.finish(blocks);
}
