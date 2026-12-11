import {V,Kit,random as rand,pick,rot,polar,color,Q,X,Y,Z,TAU,PI,sin,cos,max,min,abs,sqrt,ice,gold,coral,ivory,steel,night,brass,glass} from './forms.js';
import {material} from './light.js';
import {river,width} from './tide.js';

const stone=0x8496ab, pale=0xc0cfda, blue=0x31597c;
const facadeColors=[0x23486b,0x367594,0x467b8a,0x224766,0x695765,0x396988,0x1b4859];
const glow=[gold,gold,ice,0x83bfff,0xff8154,0x7cf3e2,0xeff7ff];
const origin=()=>V(0,0,0);
const outer=z=>65*sqrt(max(0,1-(z/94)**2));
const bank=(z,side)=>river(z)+side*width(z);
const point=(p,x,y=0,z=0)=>V(p.x+x,p.y+y,p.z+z);
const cycle=(n,fn)=>Array.from({length:n+1},(_,i)=>fn(TAU*i/n,i));
let k;

function tree(p,s=1,bloom=false){
    const blossom=pick([0xff7955,0xffae7b,0xe7748b,0xf4939a]);
    const leaf=bloom?blossom:pick([0x24785e,0x3a9281,0x286354,0x57a773,0x447957]);
    k.add('pipe',point(p,0,.6*s),V(.066*s,s*1.16,.066*s),0x463a3d);
    for(let i=0;i<4;i++){
        const r=rand(.28,.48)*s;
        const a=i*2.095;
        k.add('gem',point(p,cos(a)*.265*s,(i===3?1.55:rand(.95,1.3))*s,sin(a)*.265*s),
            V(r,r*rand(1.,1.52),r),color(leaf,rand(.73,1.32)),rot(a),6);
    }
}
function planter(p,len,angle=0){
    const dir=V(sin(angle),0,cos(angle));
    k.box(p,len*.0+.86,.31,len,steel,angle);
    k.box(point(p,0,.16),.75,.09,len-.1,0x326a58,angle);
    for(let t=-len/2+.56;t<len/2;t+=1.28){
        tree(point(p,0,.16).addScaledVector(dir,t),rand(.56,1.),rand()<.26);
    }
}
function lamp(p,scale=1){
    k.add('pipe',point(p,0,.57*scale),V(.032,1.14*scale,.032),steel);
    k.add('pipe',point(p,0,1.23*scale),V(.069,.31*scale,.069),gold,0,2,4.4);
    k.add('pipe',point(p,0,1.43*scale),V(.103,.06,.103),night);
}
function pedestrian(p,a){
    const s=rand(.82,1.07);
    const m=pick([0xf56342,0xffbd48,0x32659c,ivory,night,steel]);
    k.add('pipe',point(p,0,.243*s),V(.065,.23*s,.052),m,a);
    k.add('gem',point(p,0,.413*s),V(.049,.062,.049),0xd09d7a);
    for(const sign of [-1,1]){
        k.add('pipe',point(p,sign*.032,.075*s,sign*.022),V(.021,.16*s,.02),night);
    }
}
function land(){
    for(const side of [-1,1]){
        for(const outerBand of [false,true]){
            let bankA=[],bankB=[];
            for(let i=0;i<=154;i++){
                const z=-77+i;
                const lo=outerBand?outer(z)+6.85:side*bank(z,side);
                const hi=outerBand?sqrt(98**2-z*z):outer(z);
                const round=1-.68*max(0,(abs(z)-69)/8)**2;
                const t=side*(hi+lo)*.5, half=(hi-lo)*.5*round;
                bankA.push(V(t-half,1.14,z));
                bankB.push(V(t+half,1.14,z));
            }
            k.strip(bankA,bankB,outerBand?0x455970:0x597087,4,0,0,(_,__,p)=>[p.x*.47,p.z*.47]);
            const border=[...bankA,...bankB.slice().reverse(),bankA[0]];
            const contour=y=>border.map(p=>V(p.x,y,p.z));
            k.strip(contour(-.25),contour(1.12),night);
            for(const [h,r,c,mode] of [[.18,.09,steel,0],[.44,.045,ice,2],[.93,.14,stone,0],[1.10,.083,ivory,0]])
                k.rail(contour(h),r,c,mode,mode?1.56:0);
            for(let i=0;i<border.length-1;i+=2){
                const p=border[i];
                k.box(point(p,0,-.43),.28,.95,.34,steel);
                if(i%6===0)lamp(p,.91);
            }
        }
        for(let i=-74;i<75;i+=.88){
            const x=bank(i,side), z=i, d=bank(z+.15,side)-x;
            if(rand()<.43)pedestrian(V(x+side*rand(.51,1.7),1.18,z),rand(0,6.28));
            if(rand()<.22)pedestrian(V(x+side*rand(.46,1.68),1.18,z+.22),rand(0,6.28));
            if(rand()<.39){
                let p=V(x+side*2.04,1.22,z);
                tree(p,rand(.7,1.4),rand()<.18);
                k.box(p,.94,.19,.8,night,Math.atan(d/.15));
            }
        }
        for(const z of [-62,-31,-12,16,52,69]){
            const x=bank(z,side);
            const a=Math.atan((bank(z+2,side)-bank(z-2,side))/4);
            let at=(u,y,v)=>V(u*side,y,v).applyQuaternion(rot(a)).add(V(x,0,z));
            k.box(at(-1.45,.42,0),3,.36,7,stone,a);
            for(let j=0;j<16;j++)k.box(at(-1.45,.618,(j-7.5)*.42),2.91,.03,.38,brass,a);
            for(let j of [-3,0,3]){
                k.add('pipe',at(-2.9,.45,j),V(.108,1.44,.108),night);
                k.add('pipe',at(-2.9,1.15,j),V(.118,.13,.118),gold,0,2,2.85);
            }
            k.box(at(-1.14,1.52,-1.2),1.47,.12,3.24,ivory,a);
            for(const u of [-1.76,-.56])for(const v of [-2.6,.2])k.box(at(u,1.06,v),.065,.95,.065,steel,a);
        }
    }
    // Canal-end neighborhoods, with the inlet and outlet left clear.
    for(let s of [-1,1]){
        for(let side of [-1,1]){
            const c=V(side*26,1.15,s*82);
            k.cyl(point(c,0,-.64),10.8,1.29,steel);
            k.cyl(point(c,0,-.19),10.95,.12,ivory);
            k.loop(point(c,0,-.31),10.9,.063,ice,2,1.91);
            for(let i=0;i<29;i++){
                const p=c.clone().add(polar(i*TAU/29,9.72,0));
                tree(p,rand(.7,1.38),i%7===0);
            }
            if(side>0)resort(c,s>0?9:16);
            else if(s<0)resort(c,12);
            else beacon(c);
        }
    }
}
function beacon(p){
    k.cyl(point(p,0,.45),6.3,.9,pale);
    k.cyl(point(p,0,1),5.3,.37,night);
    k.loop(point(p,0,1.27),4.89,.09,gold,2,2.8);
    for(let i=0;i<15;i++){
        const a=TAU*i/15;
        k.beam(p.clone().add(polar(a,3.4,1.17)),p.clone().add(polar(a+.47,1.07,7.6)),.19,ivory);
    }
    const q=point(p,0,11.5);
    k.add('gem',q,V(1.47,2.78,1.47),gold,0,2,3.75);
    for(let i=0;i<3;i++){
        const axis=Q(Y,i*1.02).multiply(Q(X,1.34-i*.46));
        k.loop(q,5.3+i*.7,.21,brass,0,0,axis);
        k.loop(q,5.52+i*.7,.064,ice,2,2.25,axis);
    }
}
function resort(p,h){
    k.cyl(point(p,0,h*.5),6.4,h,blue,0,1,rand(0,900),.85);
    for(let j=0;j<=h;j+=1.48){
        k.cyl(point(p,.44*sin(.5*j),j),6.98,.18,ivory);
        k.loop(point(p,.44*sin(.5*j),j-.14),6.88,.053,gold,2,1.6,undefined,36);
    }
    k.cyl(point(p,0,h),6.65,.38,0x397d66);
    k.cyl(point(p,0,h+.23),3.4,.35,0x4cd9ed,0,5);
    for(let i=0;i<14;i++)tree(p.clone().add(polar(i*TAU/14,5.45,h+.18)),.69);
}

function rooftops(p,w,d,large){
    for(let i=0;i<(large?9:4);i++){
        let h=rand(.21,.89), pos=point(p,rand(-.31,.31)*w,h/2,rand(-.31,.31)*d);
        let size=rand(.43,1.19);
        k.box(pos,size,h,size*.73,pick([steel,night,stone]));
        k.add('pipe',point(pos,0,h*.52),V(.22*size,.07,.22*size),night);
    }
    if(large||rand()<.23){
        const a=point(p,w*.14,0,-d*.24), h=rand(1.3,5.7);
        k.beam(a,point(a,0,h),.042,steel);
        k.ball(point(a,0,h),.081,coral,2,5.);
    }
}
function block(p,w,d,h,high=false){
    const tone=pick(facadeColors),trim=pick([ivory,brass,stone,pale,steel]), light=pick(glow);
    const podium=min(h*.34,rand(1.3,2.35));
    const id=rand(1,1490);
    const mode=rand();
    k.box(point(p,0,podium/2),w+.39,podium,d+.42,glass,0,1,id,.72);
    k.box(point(p,0,podium),w+.63,.27,d+.62,trim);
    k.box(point(p,0,podium-.23),w+.47,.075,d+.48,light,0,2,1.36);
    k.box(point(p,0,h*.5),w,h,d,tone,0,1,id+144,.76+rand(0,.31));
    for(let s of [-1,1]){
        if(mode>.3){
            const offset=s*(w*.5+.096);
            k.box(point(p,offset,h*.5,0),.21,h+.35,d*.24,trim);
            k.box(point(p,offset+s*.12,h*.55,0),.041,h*.81,d*.14,steel);
            for(let j=0;j<3;j++)k.box(point(p,offset+s*.15,h*(.67-j*.08),d*(j-1)*.05),.066,h*(.56-.086*j),.056,light,0,2,1.51);
        }
        for(let t of [-1,1]){
            let x=s*w*.489,z=t*d*.49;
            k.box(point(p,x,h*.5,z),.18,h,.18,trim);
            if(high&&mode>.52)k.box(point(p,x,h*.69,z+t*.095),.067,h*.62,.055,light,0,2,1.72);
        }
    }
    const step=mode>.57?rand(2.64,4.96):rand(1.05,1.71);
    if(mode<.82)for(let j=podium+step;j<h-.18;j+=step)
        k.box(point(p,0,j),w+.19,.125,d+.19,trim);
    k.box(point(p,0,h),w+.28,.34,d+.28,trim);
    k.box(point(p,0,h+.19),w*.945,.1,d*.944,night);
    for(let sign of [-1,1]){
        k.box(point(p,sign*.478*w,h+.276,0),.108,.239,d*.96,steel);
        k.box(point(p,0,h+.276,sign*.478*d),w*.956,.239,.109,steel);
        if(h>12){
            k.box(point(p,0,h-.81,sign*(d/2+.1)),w*.934,.081,.25,steel);
            for(let i=-3;i<=3;i++)k.box(point(p,i*.128*w,h-.78,sign*(d/2+.234)),.097,.127,.075,light,0,2,2.17);
        }
    }
    if(mode>.46)k.box(point(p,0,h-.33),w+.1,.11,d+.11,light,0,2,1.87);
    rooftops(point(p,0,h+.21),w,d,high);
    if(h>6&&mode<.48){
        const side=p.x>0?-1:1;
        k.box(point(p,side*(w*.5+.09),h*.56,.13*d),.16,h*.43,d*.142,night);
        for(let j=0;j<5;j++)k.box(point(p,side*(w*.5+.186),h*(.41+j*.072),.13*d),.045,h*.032,d*.071,light,0,2,1.78);
    }
}

const reserved=[
    [-27,-5,13.7],[-18,48,13.6],[32,11,12.9],[21,-46,14.4],
    [-44,24,8.1],[-38,-42,9.7],[46,-26,9.6],[34,56,8.7],
    [-65,10,6.8],[70,-10,6.5]
];
function neighborhoods(){
    for(let side of [-1,1]){
        for(let z=-72;z<=73;z+=8.6){
            for(let x=6;x<94;x+=8.55){
                const px=x*side, pz=z+rand(-.47,.47);
                const edge=outer(pz);
                if(abs(pz-31)<4.35||abs(pz+22)<4.35)continue;
                const outerBand=x>edge;
                if(outerBand ? x<edge+10.21||x>sqrt(96**2-pz*pz)-3.9 :
                    x>edge-3.8 || x<side*bank(pz,side)+6.27)continue;
                if(reserved.some(([a,b,r])=>Math.hypot(px-a,pz-b)<r+3.25))continue;
                const p=V(px,1.16,pz);
                let dist=sqrt((px*.81)**2+(pz+9)**2);
                let high=max(0,1-dist/72);
                if(outerBand)high=0;
                const w=rand(4.96,7.12),d=rand(4.77,7.1);
                const h=rand(3.2,10.8)+high*rand(8,40);
                if(rand()<.14){
                    k.box(point(p,0,.1),7.12,.18,6.9,0x387568);
                    for(let j=0;j<14;j++)tree(point(p,rand(-3,3),.21,rand(-3,3)),rand(.9,2.2),j%6===0);
                    continue;
                }
                if(outerBand || rand()<.33){
                    for(let j of [-1,1]){
                        block(point(p,j*1.88,0,0),3.02,d,rand(.64,1.12)*h);
                    }
                }else block(p,w,d,h,h>14);
                for(let j=0;j<4;j++){
                    tree(point(p,rand(-3.41,3.41),0,3.98),rand(.55,1.3),rand()<.13);
                }
                if(rand()<.53)lamp(point(p,3.78,0,3.7));
            }
        }
    }
}

// Elliptical cross sections twist, taper and offset independently along the building.
function spire(p,h,r,twist,style=0){
    const count=style===0?48:26, n=style===0?28:18, id=rand(1,297);
    const tint=style===0?0x387495:pick(facadeColors), light=style===0?ice:pick(glow);
    const shell=(t,a,offset=0)=>{
        const taper=style===0?1-.70*t+.12*cos(t*PI*2):.98-.31*t+.14*sin(4.5*t);
        let f=(r*taper+offset)*(1+.068*cos(3*a));
        const v=V(sin(a)*f,t*h,cos(a)*f*(style===2?.71:.88)).applyQuaternion(rot(t*twist));
        return v.add(p).add(V(sin(t*PI)*r*.16,0,0));
    };
    let row=cycle(count,a=>shell(0,a)),last=0;
    for(let j=1;j<=n;j++){
        let t=j/n;
        const next=cycle(count,a=>shell(t,a));
        k.strip(row,next,tint,1,id,.844,(i,upper,p)=>[i/count*TAU*r*.84,p.y]);
        if(j%3===0||j===n){
            k.rail(cycle(count,a=>shell(t,a,.085)),style===0?.16:.122,ivory);
            k.rail(cycle(count,a=>shell(t-.0035,a,.064)),.042,light,2,1.77);
        }
        row=next;last=t;
    }
    k.strip(row,cycle(count,()=>point(p,0,h)),pale);
    const fins=style===0?12:8;
    for(let i=0;i<fins;i++){
        const a=TAU*i/fins;
        const ribbon=[],edge=[],lit=[];
        for(let j=0;j<=n;j++){
            const t=j/n;
            const off=(i%3===0?.64:.15)+.09*sin(t*PI);
            ribbon.push(shell(t,a,off));
            edge.push(shell(t,a+(i%3===0?.113:.044),off));
            lit.push(shell(t,a-.029,off+.066));
        }
        k.strip(ribbon,edge,i%3===0?ivory:pale);
        k.rail(ribbon,i%3===0?.16:.085,ivory);
        if(i%3===0)k.rail(lit,.065,light,2,2.34);
    }
    if(style===0){
        for(let j=0;j<3;j++){
            const a=TAU*j/3;
            const arm=[];
            for(let i=0;i<=36;i++){
                const f=i/36;
                const v=shell(.57+.43*f,a+f*.87,1.35+1.8*sin(PI*f));
                v.y+=f**5*7;
                arm.push(v);
            }
            k.rail(arm,.32,ivory);
            k.ball(arm.at(-1),.225,gold,2,6.4);
        }
        // The observatory is suspended between three white buttresses.
        for(let [j,rr] of [[.64,7.55],[.83,6.42],[.907,5.25]]){
            const c=point(p,0,h*j);
            k.cyl(c,rr,1.82,blue,0,1,18,.858);
            k.cyl(point(c,0,-.95),rr+.24,.36,ivory);
            k.cyl(point(c,0,1.01),rr+.19,.31,ivory);
            k.loop(point(c,0,.67),rr+.07,.113,gold,2,2.85);
        }
        const top=point(p,0,h+3.6);
        for(let i=0;i<2;i++){
            const axis=Q(X,.36+i*.13).multiply(Q(Z,.36-i*.79));
            const r=10.2+i*1.18;
            k.loop(top,r,.172,brass,0,0,axis,120);
            k.loop(top,r+.19,.087,gold,2,3.1,axis,120);
            for(let j=0;j<24;j++){
                const a=TAU*j/24;
                k.beam(polar(a,r-.48).applyQuaternion(axis).add(top),polar(a,r+.48).applyQuaternion(axis).add(top),.069,ivory);
            }
        }
        k.beam(point(p,0,h-.3),point(p,0,h+16),.22,ivory);
        k.beam(point(p,0,h+5),point(p,0,h+15),.25,ice,2,2.8);
        k.ball(point(p,0,h+16),.32,coral,2,6);
    }else{
        const top=point(p,0,h);
        rooftops(top,r*.81,r*.81,true);
        if(style===1)k.loop(point(top,0,.6),r*.73,.11,light,2,2.9);
    }
}

function gardens(p){
    k.cyl(point(p,0,18.15),5.95,36.3,glass,0,1,49,.86);
    for(let j=0;j<8;j++){
        const y=2.8+j*4.67, a=j*.84;
        const r=9.2-.38*j;
        let cen=p.clone().add(polar(a,2.0,y));
        k.cyl(cen,r,.57,ivory);
        k.cyl(point(cen,0,.28),r-.18,.23,0x327b63);
        k.loop(point(cen,0,-.38),r-.06,.073,gold,2,2.3);
        k.cyl(point(cen,0,-1.22),r*.81,1.79,blue,0,1,65+j,1.23);
        for(let i=0;i<26;i++){
            const pos=cen.clone().add(polar(i*TAU/26,r-.79,.35));
            if(Math.hypot(pos.x-p.x,pos.z-p.z)>6||j===7)tree(pos,rand(.5,1.27),rand()<.23);
        }
        for(let i=0;i<10;i++){
            let theta=i*TAU/10;
            k.beam(cen.clone().add(polar(theta,r-.5,-.21)),cen.clone().add(polar(theta,r*.62,-2.14)),.093,ivory);
        }
    }
    k.add('ball',point(p,0,36.4),V(4.8,3.36,4.8),0x63bcd1,0,5);
    for(let i=0;i<12;i++){
        const a=TAU*i/12;
        const arc=[];
        for(let j=0;j<=16;j++){
            const t=PI/2*j/16;
            arc.push(p.clone().add(polar(a,4.86*cos(t),36.41+3.39*sin(t))));
        }
        k.rail(arc,.075,ivory);
    }
}

function pavilion(p,dome){
    const r=dome?12.1:11.6;
    k.cyl(point(p,0,.48),r,1.,pale);
    k.cyl(point(p,0,1.94),r*.91,2.1,blue,0,1,355,.84);
    k.loop(point(p,0,2.91),r*.92,.11,gold,2,2.6);
    const center=point(p,0,3.04);
    if(dome){
        const node=(i,j)=>center.clone().add(polar((i+j*.5)*TAU/24,10.68*cos(PI*j/16),10.48*sin(PI*j/16)));
        for(let j=0;j<8;j++)for(let i=0;i<24;i++){
            let a=node(i,j);
            k.beam(a,node(i+1,j),.081,pale);
            k.beam(a,node(i,j+1),.08,pale);
            k.beam(a,node(i-1,j+1),.08,pale);
            k.ball(a,.125,ice,2,1.92);
        }
    }else{
        k.cyl(point(center,0,2.2),5.19,4.42,blue,0,1,64,1.49);
        k.add('ball',point(center,0,4.31),V(5.16,3.69,5.16),0xb28c62,0,5);
        // Folded porcelain roofs curl up like open sails.
        for(let j=0;j<11;j++){
            let a=j*TAU/11;
            const sail=(t,s)=>{
                const rad=2.1+9.52*t-1.5*s*s*t;
                const h=(.87+.20*cos(2*a))*(1.47+9.85*t*t+2.1*sin(PI*t))*(1-s*s*.52);
                return center.clone().add(polar(a+.35*s+.31*t,rad,h));
            };
            for(let m=-5;m<5;m++){
                const a=[],b=[];
                for(let i=0;i<=16;i++){
                    a.push(sail(i/16,m/5));b.push(sail(i/16,(m+1)/5));
                }
                k.strip(a,b,m===-5?brass:ivory);
                if(m===-5||m===0)k.rail(a,.079,m?gold:ivory,m?2:0,1.86);
            }
            const line=[];
            for(let u=-8;u<=8;u++)line.push(sail(1,u/8));
            k.rail(line,.126,pale);
        }
    }
    for(let i=0;i<28;i++){
        const a=i*TAU/28;
        const v=p.clone().add(polar(a,r-.49,1.02));
        if(i%4===0)lamp(v);else tree(v,.67,i%3===0);
    }
}
export function city(blocks){
    k=new Kit(material);
    land();neighborhoods();k.finish(blocks);
    k=new Kit(material);
    const base=(x,z)=>V(x,1.16,z);
    spire(base(-27,-5),71,8.32,1.73,0);
    spire(base(-44,24),38,5.14,-1.18,2);
    spire(base(-38,-42),51,6.13,-1.05,1);
    spire(base(46,-26),56,6.33,1.35,2);
    spire(base(34,56),32,5.69,-.94,1);
    gardens(base(32,11));
    pavilion(base(-18,48),false);
    pavilion(base(21,-46),true);
    for(const [x,z,r] of reserved){
        if(abs(x)>60)continue;
        for(let i=0;i<36;i++){
            const a=i*TAU/36, p=base(x,z).add(polar(a,r-.62,.09));
            const dist=(p.x-river(p.z))*Math.sign(x);
            if(dist<width(p.z)+.49||abs(p.x)>outer(p.z)-.5)continue;
            if(i%5===0)lamp(p);else tree(p,rand(.91,1.61),i%4===0);
        }
    }
    k.finish(blocks);
}
