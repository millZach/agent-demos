import * as T from './vendor/three.module.js';
import {Kit,V,ice,ivory,gold,steel,glass,night,coral,brass,PI,TAU,cos,sin,abs,sqrt,polar,rot,color,random as rand} from './forms.js';
import {material} from './light.js';
import {river} from './tide.js';

const white=0xf1f6fc;
const pos=(p,x,y,z)=>V(x,y,z).add(p);
const up=V(0,1,0);

function viaduct(k,z,y,L,high){
    const o=river(z);
    // Cross braces and paired guideways over the central channel.
    k.box(V(0,y-.41,z),2*L,.57,3.24,steel);
    k.box(V(0,y-.76,z),2*L,.22,2.6,night);
    for(let sign of [-1,1]){
        const rail=z+sign*1.58;
        k.box(V(0,y-.14,rail),L*2,.39,.27,ivory);
        k.box(V(0,y-.26,rail+sign*.151),L*2,.076,.043,ice,0,2,3.45);
        k.box(V(0,y-.045,z+sign*.694),L*2,.26,.34,night);
        k.box(V(0,y+.096,z+sign*.693),L*2,.032,.24,gold,0,2,1.98);
        for(let x=-L;x<=L;x+=1.4){
            k.box(V(x,y-.12,rail+sign*.18),.044,.47,.054,steel);
            k.box(V(x,y-.83,z+sign*.89),1.02,.08,.098,x%4<2?ivory:ice,0,2,1.3);
        }
        for(let i=0;i<6;i++){
            const x=o+sign*((high?14:15)+i*13);
            if(abs(x)>L-2)continue;
            const p=V(x,0,z);
            k.cyl(pos(p,0,.76,0),1.24,1.52,steel);
            k.cyl(pos(p,0,1.56,0),1.06,.12,ice,0,2,2.3);
            k.cyl(pos(p,0,y*.44,0),.64,y*.86,ivory);
            for(let s of [-1,1]){
                k.beam(pos(p,0,y*.5,0),pos(p,2.39*s,y-.79,0),.29,ivory);
                k.beam(pos(p,0,y*.61,0),pos(p,0,y-.69,s*1.34),.196,steel);
                k.box(pos(p,.62*s,y*.38,0),.07,y*.28,.12,ice,0,2,2.4);
            }
        }
        if(high){
            const arch=(t,b=0)=>V(o+16.7*cos(t),y-.62+11.52*sin(t)+b,z+sign*(1.69+2.69*sin(t)**2));
            let a=[],b=[],c=[];
            for(let i=0;i<=64;i++){
                const t=PI*i/64;
                a.push(arch(t));b.push(arch(t,.34));c.push(arch(t,.59));
                if(i>2&&i<62&&i%2===0){
                    let v=arch(t);
                    k.beam(v,V(v.x*.91+o*.09,y+.02,rail),.037,ivory);
                    k.ball(v,.093,gold,2,2.89);
                }
            }
            k.rail(a,.245,ivory);k.rail(b,.084,gold,2,2.52);k.rail(c,.125,ivory);
            for(let t=.34;t<PI-.33;t+=.12){
                const p=arch(t);
                k.beam(p,V(p.x,p.y,z),.087,steel);
            }
            const bottom=[];
            for(let i=0;i<=48;i++){
                const t=PI*i/48;
                bottom.push(V(o+14*cos(t),1+(y-2)*sin(t)**.65,rail));
            }
            k.rail(bottom,.31,ivory);
            k.rail(bottom.map(p=>pos(p,0,-.31,0)),.054,ice,2,2.5);
        }
        for(const x of [sign*(L-5.1),sign*49]){
            const v=V(x,y,z);
            k.box(pos(v,0,-.57,0),9.13,.64,5.83,ivory);
            for(let s of [-1,1]){
                k.box(pos(v,0,.23,s*2.22),8.83,.21,1.46,steel);
                for(let j=-3;j<=3;j+=1.5)k.box(pos(v,j,1.19,s*2.68),.11,2.47,.12,ivory);
                k.box(pos(v,0,2.38,s*2.73),8.8,.096,.1,gold,0,2,2.28);
            }
            k.box(pos(v,0,2.66,0),9.1,.32,5.98,pale);
            k.box(pos(v,0,2.91,0),8.65,.21,3.14,glass);
            for(let j=-3.9;j<=4;j+=.53)k.box(pos(v,j,3,0),.068,.093,3.6,steel);
        }
    }
}
const pale=0xb5c9d9;
function trainModel(c){
    const k=new Kit(material);
    for(let j=-2;j<=2;j++){
        const x=4.22*j;
        k.box(V(x,.74,0),4.11,.96,1.16,ivory);
        k.box(V(x,1.04,0),4.03,.53,1.197,night);
        k.box(V(x,1.41,0),4.03,.21,1.09,white);
        k.box(V(x,1.53,0),2.19,.095,.72,steel);
        for(let s of [-1,1]){
            k.box(V(x,.58,s*.591),4.1,.161,.055,c,0,2,2.71);
            for(let i=-3;i<=3;i++){
                k.box(V(x+i*.537,1.04,s*.607),.47,.33,.058,i===-3||i===3?gold:0x9de7fb,0,2,1.09);
            }
            k.box(V(x-1.41,.93,s*.637),.085,1.06,.039,c);
        }
        if(abs(j)===2){
            const d=j/2;
            k.add('ball',V(x+d*1.94,.83,0),V(1.39,.66,.584),ivory);
            k.add('ball',V(x+d*2.21,.97,0),V(1.08,.45,.571),night);
            for(let s of [-1,1])k.ball(V(x+d*3.12,.74,s*.227),.106,s>0?white:c,2,4);
        }
    }
    return k.finish();
}
export function railways(blocks,world,updates){
    const k=new Kit(material);
    for(const [z,y,l,high] of [[31,10.55,88,true],[-22,7.2,91,false]]){
        viaduct(k,z,y,l,high);
        for(let s of [-1,1]){
            const train=trainModel(s>0?ice:coral);
            world.add(train);
            const phase=(high?20.94:30.1)+(s===1?0:5.27);
            updates.push(t=>train.position.set(s*(l-13)*sin((t-phase)*.117)+s*3.2,y,z+s*.694));
        }
    }
    // Longitudinal light rail follows the two outer waterways.
    for(let s of [-1,1]){
        const at=(z,y=4.71)=>V(s*(65*sqrt(1-(z/94)**2)+3.45),y,z);
        const arc=[];
        for(let z=-74;z<=74;z++){
            const p=at(z);
            arc.push(p);
            if(z%9===0&&abs(z-31)>3){
                k.cyl(at(z,2.26),.37,4.51,steel);
                k.cyl(at(z,.58),.68,1.16,ivory);
                k.cyl(at(z,4.05),.62,.26,gold,0,2,1.9);
            }
        }
        k.rail(arc,.36,steel);
        for(let m of [-1,1])k.rail(arc.map(p=>pos(p,m*.32,0,0)),.071,ice,2,2.84);
        for(let j=-2;j<=2;j++){
            const pod=new Kit(material);
            pod.add('ball',V(0,.87,0),V(.68,.68,2.36),ivory);
            pod.add('ball',V(0,1.03,0),V(.698,.42,2.09),glass);
            for(let e of [-1,1])pod.box(V(e*.675,1.04,0),.04,.106,2.27,gold,0,2,2.3);
            const mesh=pod.finish(world);
            updates.push(t=>{
                const z=64*sin(t*.086+1.36*s)+j*3.98;
                mesh.position.copy(at(z));mesh.lookAt(at(z+.42));
            });
        }
    }
    k.finish(blocks);
}
