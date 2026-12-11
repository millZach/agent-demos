import {T,V,clamp,ease,mix,PI,tau,cos,sin,pow,abs,sqrt,max,min,exp,rng,mat,group,mesh,box,pole,ball,line,surface,bake,glowMap,canvas,attach} from './kit.js'
import {crew} from './sailors.js'
const width=x=>5.35*(1-.32*pow(max(0,-x/19),3)-.96*pow(max(0,x/20),3.55))
const sheer=x=>1.4*pow(max(0,-x/19),2.4)+.98*pow(max(0,x/20),3)
const deck=x=>4.2+sheer(x)
const quarter=7.4, cut=1.5
function beam(x,y){let t=clamp((y+4.1-.5*sheer(x))/8.3);return width(x)*(.045+.955*sqrt(max(0,1-pow(1-t,3.65)))-.07*ease(.63,1,t))}
// Joints of the broken keel match until the ship is torn apart.
function seam(y,s){return cut+sin(y*19+s)*.45+sin(y*7.1)*.28}
function timberMat(map,col,roughness=.52){return mat(col,{map,bumpMap:map,bumpScale:.074,roughness})}
export function buildShip(scene,maps){
  const oak=timberMat(maps.oak,0xe6bc91), tar=timberMat(maps.oak,0x776057), deckMat=timberMat(maps.oak,0xffebce,.35)
  const cream=timberMat(maps.oak,0xffda88), red=timberMat(maps.oak,0xe54e37), blue=mat(0x0c2025), black=mat(0x170f0b)
  const gold=mat(0xd39137,{roughness:.31,metalness:.38}), brass=mat(0xffc96a,{roughness:.24,metalness:.36})
  const iron=mat(0x222526,{roughness:.32,metalness:.5}), rope=mat(0x483428), pale=mat(0xa27a4c)
  const windowM=mat(0xd88d47,{emissive:0xff8230,emissiveIntensity:3}), wick=mat(0xffffdd,{emissive:0xffbf63,emissiveIntensity:8})
  const glow=glowMap(), rand=rng(515), crewTicks=[], lamps=[], lanterns=[], sails=[], pennants=[], masts=[]
  const stern=group(scene), bow=group(scene), sternBody=group(stern), bowBody=group(bow)
  const mastBody=timberMat(maps.oak,0xe2af77)
  function lantern(p,d,x,y,z,size=1,power=0){
    const o=group(p,x,y,z);o.scale.setScalar(size)
    pole(o,wick,V(0,-.18),V(0,.18),.128,.16,6)
    for(let k of [-1,1])pole(o,brass,V(0,.18*k),V(0,.27*k),.2,.085,6)
    for(let j=0;j<6;j++)pole(o,iron,V(.13*sin(j*PI/3),-.19,.13*cos(j*PI/3)),V(.165*sin(j*PI/3),.19,.165*cos(j*PI/3)),.011)
    const fire=attach(d,new T.Sprite(new T.SpriteMaterial({map:glow,color:0xff8b34,blending:T.AdditiveBlending,transparent:true,depthWrite:false})),x,y,z)
    fire.scale.setScalar(size*4.5);lanterns.push(fire)
    if(power){let l=attach(d,new T.PointLight(0xff8f3c,power,9.5,1.75),x,y,z);l.userData.power=power; lamps.push(l)}
  }
  function pane(o,x,y,z,w,h,az=0){
    let g=group(o,x,y,z);g.rotation.y=az
    box(g,black,0,0,0,w+.13,h+.14,.09);box(g,windowM,0,0,.052,w,h,.025)
    for(let j=-1;j<=1;j++){
      box(g,brass,j*w/2,0,.087,j?.055:.032,h+.08,.04)
      box(g,j?gold:iron,0,j*h/2,.089,w+.07,j?.064:.026,.04)
    }
  }
  for(let s of [-1,1]){
    const p=s<0?sternBody:bowBody,end=s<0?-19:20
    const span=u=>s<0?mix(end,cut,u):mix(cut,end,u)
    for(let side of [-1,1]){
      // Long strakes along the tumblehome, with a separate coppered bottom.
      for(let [base,top,m] of [[-4.1,-.2,tar],[-.2,1.5,oak],[1.5,3.1,cream],[3.1,4.18,tar],[4.18,5.02,red]]){
        const rows=Math.ceil((top-base)*6)
        mesh(p,surface(34,rows,(u,v,i)=>{
          let x=span(u),h=mix(base,top,v)
          if((s<0&&i===34)||(s>0&&i===0))x=seam(h,side)
          let y=h+sheer(x)*(.5+.5*clamp((h+4)/6))
          return [x,y,side*beam(x,y),x/9,h/3.6]
        }),m)
      }
      for(let [h,r,m] of [[.23,.116,black],[1.38,.17,black],[1.56,.056,gold],[3.11,.17,black],[3.34,.055,gold],[4.18,.105,black],[5.03,.115,oak],[5.1,.048,brass]]){
        let pts=[]
        for(let j=0;j<=38;j++){
          let x=span(j/38),y=h+sheer(x)
          pts.push(V(x,y,side*(beam(x,y)+.028)))
        }
        line(p,m,pts,r,7,44)
      }
      for(let j=0;j<9;j++){
        let x=s<0?-16.7+j*2.06:2.95+j*1.85
        if(x>17.4)continue
        let y=2.34+sheer(x),z=beam(x,y)
        let g=group(p,x,y,(z+.045)*side)
        g.rotation.y=(side<0?PI:0)-Math.atan(side*(beam(x+.1,y)-beam(x-.1,y))*5)
        box(g,black,0,0,0,.98,.98,.085)
        for(let u of [-1,1]){
          box(g,red,.49*u,0,.05,.054,1,.07)
          box(g,red,0,.46*u,.05,1,.06,.07)
          ball(g,gold,.54*u,.59,.1,.044)
        }
        let lid=group(g,0,.49,.07);lid.rotation.x=-1.28
        box(lid,tar,0,-.42,0,.96,.83,.09)
        for(let u of [-1,1])box(lid,iron,u*.29,-.42,.05,.09,.77,.02)
      }
      for(let j=0;j<21;j++){
        let x=span((j+.12)/21),y=deck(x),z=side*beam(x,y)
        box(p,tar,x,y+.43,z-side*.093,.14,.94,.17)
        if(x< -10.1||x>14.4)continue
        pole(p,oak,V(x,y+.81,z),V(x,y+1.36,z),.072)
        let x2=span((j+1.12)/21)
        pole(p,oak,V(x,y+1.36,z),V(x2,deck(x2)+1.36,side*beam(x2,deck(x2))),.068)
      }
      for(let j=0;j<9;j++){
        let x=span((j+.36)/9),y=deck(x)
        line(p,tar,Array.from({length:12},(_,i)=>{let h=mix(-3.75,4.94,i/11)+sheer(x);return V(x,h,side*(beam(x,h)-.095))}),.128,5)
      }
      for(let i=0;i<28;i++){
        let y=-3.98+i*.31,x=seam(y,side)+s*.42
        let z=side*(beam(cut,y)-.11)
        pole(p,i%3?oak:cream,V(x+s*.74,y,z),V(x-s*rand()*1.45,y+.45*rand()-.2,z+rand()*.33),.16,.013,5)
      }
    }
    mesh(p,surface(42,12,(u,v,i,j)=>{
      let x=span(u);if((s<0&&i===42)||(s>0&&i===0))x=cut+.5*sin(j*18)
      let z=(v*2-1)*beam(x,deck(x));return [x,deck(x),z,x/10,z/3.8]
    }),deckMat)
    for(let h of [-2,1.15,3.55])mesh(p,surface(23,2,(u,v)=>{const x=span(u);return [x,h,beam(x,h)*(v*2-1)*.945,x/8,v]}),tar)
    for(let j=0;j<7;j++)box(p,oak,cut+s*2.85,4.02,j*1.3-3.9,5.97,.3,.19)
    pole(p,tar,V(cut,-4.01),V(end,-4.1+sheer(end)*.6),.33,.3)
    mesh(p,surface(18,30,(u,v)=>{
      let y=mix(-4.1,5.04,v)+sheer(end);return [end,y,(2*u-1)*beam(end,y),u,v*2]
    }),tar)
  }
  // Raised stern gallery and the transom.
  const a=sternBody
  for(let side of [-1,1]){
    mesh(a,surface(22,10,(u,v)=>{
      let x=mix(-19.18,-9.6,u),y=mix(deck(x)-.1,quarter+.2,v)
      return [x,y,side*(beam(x,y)+.12),x/8,y/4]
    }),red)
    for(let [h,m,r] of [[5.93,blue,.24],[6.03,brass,.052],[7.05,gold,.1],[7.42,tar,.18],[8.42,oak,.097],[8.5,gold,.042]]){
      let pts=Array.from({length:24},(_,i)=>{let x=mix(-19.34,-9.58,i/23);return V(x,h,side*(beam(x,quarter)+.24))})
      line(a,m,pts,r,8)
    }
    for(let j=0;j<18;j++){
      let x=-19.2+j*.55,z=side*(beam(x,quarter)+.24)
      pole(a,j%3?oak:gold,V(x,quarter,z),V(x,8.43,z),.083,.06)
      if(j%2===0&&j<15)pane(a,x,6.56,z,.66,.7,(side<0?PI:0)-side*.19)
      if(j%2===0)ball(a,brass,x,7.91,z,.091,.22,.091)
    }
    for(let x of [-18.95,-10.15]){
      let z=side*beam(x,quarter);pole(a,gold,V(x,8.4,z),V(x,8.97,z),.06)
      lantern(a,stern,x,9.12,z,1.4,x>-11?24:0)
    }
    for(let i=0;i<9;i++){
      let x=-9.37+i*.288,y=7.22-i*.317
      box(a,oak,x,y,side*3.55,.34,.149,1.42)
      for(let j of [-1,1]){
        let z=side*3.55+j*.69
        pole(a,tar,V(x,y,z),V(x,y+.86,z),.044)
        if(i===0)pole(a,gold,V(x-.2,y+1,z),V(x+2.53,y-1.93,z),.064)
      }
    }
  }
  mesh(a,surface(26,8,(u,v)=>{let x=mix(-19.38,-9.53,u),z=(2*v-1)*(beam(x,quarter)+.23);return [x,quarter,z,x/8,z/4]}),deckMat)
  box(a,red,-9.75,5.98,0,.36,2.82,8.9);box(a,tar,-9.51,7.32,0,.36,.21,9.3)
  for(let z of [-1.95,1.95]){pane(a,-9.51,5.99,z,1.1,1.15,PI/2);lantern(a,stern,-9.12,6.31,z*.61,1.1,38)}
  box(a,tar,-9.49,5.65,0,.12,2.35,1.77)
  for(let i=0;i<8;i++)box(a,oak,-9.38,5.65,-.74+i*.21,.1,2.26,.195)
  for(let j of [-1,1])box(a,iron,-9.3,5.65+j*.73,0,.073,.11,1.7)
  ball(a,gold,-9.21,5.67,-.45,.097)
  for(let i=-5;i<=5;i++){
    box(a,tar,-9.51,7.9,.52*i,.1,.98,.1)
    ball(a,gold,-9.51,8,.52*i,.083,.21,.083)
  }
  box(a,oak,-9.51,8.44,0,.21,.13,5.44)
  box(a,blue,-19.15,6.86,0,.57,3.82,7.22)
  for(let i=-3;i<=3;i++)pane(a,-19.47,6.66,i*.94,.71,.94,-PI/2)
  for(let h of [5.76,6,7.31,7.55,8.52]){
    box(a,gold,-19.55,h,0,.25,.1,7.6)
    for(let i=-11;i<=11;i++)ball(a,brass,-19.71,h,i*.325,.053)
  }
  for(let j of [-1,1]){
    for(let k=0;k<3;k++)pole(a,gold,V(-19.55,4.37,j*(2.8+k*.3)),V(-19.59,8.93,j*(2.8+k*.3)),.081,.06,9)
    for(let k=0;k<4;k++)line(a,gold,[V(-19.67,7.69,j*1.2),V(-19.71,8.58+k*.22,j*1.74),V(-19.68,8.25,j*2.48),V(-19.7,8.49,j*3.24)],.048)
  }
  ball(a,blue,-19.46,8.5,0,.3,1.36,1.65)
  for(let j=0;j<34;j++){
    const x=tau*j/34
    pole(a,brass,V(-19.83,8.51+sin(x)*.51,cos(x)*.51),V(-19.79,8.51+sin(x)*(j%2?.79:1.11),cos(x)*(j%2?.79:1.11)),.065,.015)
  }
  ball(a,gold,-19.83,8.51,0,.17,.52,.52)
  pole(a,oak,V(-18.41,7.37),V(-20.22,14.4),.14,.071)
  // Polished double helm with belaying pins.
  const helm=group(stern,-11.38,8.44,0)
  box(a,tar,-11.81,7.97,0,.49,1.36,.36)
  pole(a,gold,V(-12,8.44),V(-11.08,8.44),.17)
  for(let x of [-.14,.14]){
    for(let [rad,r,m] of [[.866,.069,oak],[.91,.023,brass],[.81,.019,gold]]){
      mesh(helm,new T.TorusGeometry(rad,r,8,48),m,x).rotation.y=PI/2
    }
    for(let j=0;j<10;j++){
      let o=group(helm,x);o.rotation.x=tau*j/10
      pole(o,oak,V(0,.156),V(0,1.117),.047,.037)
      for(let y of [.32,.72,.953,1.11])ball(o,gold,0,y,0,.058,.056,.058)
      ball(o,oak,0,1.036,0,.049,.094,.049)
    }
  }
  bake(helm)
  for(let [x,z] of [[-5.8,-3.9],[-6,-3.1],[-6.4,3.8],[-15,-2.76],[-16,-2.43],[5.1,-3.81],[7,-3.7],[7.86,3.46],[13.2,2.12]]){
    let p=x<cut?a:bowBody,g=group(p,x,x<-10?quarter:deck(x),z)
    g.rotation.y=rand()*2
    for(let i=0;i<12;i++){
      let o=group(g);o.rotation.y=tau*i/12
      line(o,oak,[V(0,0,.314),V(0,.474,.399),V(0,.948,.314)],.098,4,5)
    }
    for(let y of [.075,.268,.68,.865])pole(g,iron,V(0,y),V(0,y+.063),y<.18||y>.81?.446:.486,undefined,16)
    pole(g,tar,V(0,.86),V(0,.94),.36,.36,14)
  }
  for(let x of [-4.8,4.6]){
    let p=x<cut?a:bowBody,g=group(p,x,deck(x)+.11,0)
    box(g,black,0,0,0,3,.22,2.65)
    for(let i=-7;i<=7;i++){ box(g,oak,i*.205,.14,0,.085,.106,2.72);box(g,oak,0,.14,i*.182,3,.094,.078)}
    for(let j of [-1,1])box(g,cream,0,.13,1.378*j,3.24,.177,.129)
  }
  // Coils, pins, stave ends and sheet tackle.
  for(let j=0;j<9;j++){
    let x=-7+j*2.55,z=(j%2?-1:1)*(beam(x,deck(x))-1.03),p=x<cut?a:bowBody
    let g=group(p,x,deck(x),z)
    for(let i=0;i<6;i++)mesh(g,new T.TorusGeometry(.24+i*.047,.024,5,28),pale,0,.06+i*.006,0).rotation.x=PI/2
    for(let dz of [-.29,.29])pole(g,tar,V(dz,0,Math.sign(z)*.66),V(dz,1.04,Math.sign(z)*.66),.092)
  }
  // Beakhead, cutwater and gilded scrollwork.
  pole(bowBody,tar,V(18.5,-3.19),V(20.28,5.75),.32,.23)
  pole(bowBody,oak,V(13,4.17),V(30,10.42),.268,.094,15)
  for(let j=0;j<9;j++){
    let x=19+j*1.1,y=4.17+(x-13)*.3676
    pole(bowBody,black,V(x,y),V(x+.115,y+.042),.248-j*.016)
  }
  for(let s of [-1,1]){
    for(let j=0;j<4;j++)line(bowBody,j%2?gold:oak,[V(16,3.37+j*.37,s*2.57),V(19.9,3+j*.46,s*.59),V(22.63,5.88+j*.27,s*.21)],.089)
    for(let j=0;j<6;j++)ball(bowBody,brass,21.57+j*.23,5.3+j*.38,s*.23,.35,.22,.08).rotation.z=.67
    pole(bowBody,rope,V(18,4.6,1.38*s),V(29,10.05),.044)
  }
  pole(bowBody,rope,V(19,.58),V(28.17,9.77),.067)
  bake(sternBody);bake(bowBody)
  const cloth=mat(0xfff2d6,{map:maps.linen,bumpMap:maps.linen,bumpScale:.065,roughness:.91})
  const cross=canvas(1024,1024,(c,w,h)=>{
    c.fillStyle='#f7efdb';c.fillRect(0,0,w,h);c.fillStyle='#991d1a'
    for(let i of [1,-1]){
      c.save();c.translate(512,512);c.rotate(PI/4*i);c.fillRect(-640,-42,1280,84)
      for(let k=-570;k<630;k+=92)for(let j of [-1,1]){
        c.beginPath();c.moveTo(k,0);c.lineTo(k+65,105*j);c.lineTo(k+77,91*j);c.lineTo(k+61,0);c.fill()
      }
      c.restore()
    }
    c.globalCompositeOperation='multiply';c.drawImage(maps.linen.image,0,0,w,h)
  })
  const standard=mat(0xffffff,{map:cross,bumpMap:maps.linen,bumpScale:.043})
  function flag(p,x,y,z,w,h,m){
    let o=mesh(p,surface(32,8,(u,v)=>[-u*w,-v*h,0,u,v]),m,x,y,z);o.frustumCulled=false
    pennants.push({o,w,h})
  }
  flag(stern,-20.1,14.16,0,5.86,3.25,standard)
  for(let [root,x,y,H,W,yaw,k] of [[stern,-13.9,quarter,16.8,10.4,-.81,0],[stern,-2.16,deck(-2),26.2,17.5,-.87,1],[bow,10.68,deck(10),22,14.1,-.76,2]]){
    let g=group(root,x,y,0),b=group(g),heel=k===0?-.052:-.026
    masts.push({g,k,heel})
    pole(b,mastBody,V(),V(0,H+1.17),.339,.103,16)
    for(let j=0;j<H;j+=1.45){
      let r=.37-j/H*.24;pole(b,iron,V(0,j),V(0,j+.16),r,r,14)
    }
    for(let v of [.54,.84]){
      let h=H*v,r=v>.8?.79:1.37
      pole(b,tar,V(0,h-.47),V(0,h),r*.28,r,14)
      pole(b,oak,V(0,h),V(0,h+.133),r,r,16)
      for(let j=0;j<12;j++)pole(b,tar,V(sin(j*tau/12)*r,h,cos(j*tau/12)*r),V(sin(j*tau/12)*r,h+.56,cos(j*tau/12)*r),.025)
      mesh(b,new T.TorusGeometry(r,.039,5,24),rope,0,h+.56).rotation.x=PI/2
    }
    for(let side of [-1,1]){
      for(let i=0;i<7;i++){
        let dx=-2.62+i*.56,z=side*(width(x)*.96)
        let lower=V(dx,.36,z),upper=V(dx*.13,H*.54,.58*side)
        pole(b,rope,lower,upper,.044,.032,6)
        ball(b,tar,dx,.48,z,.123,.18,.123)
        if(i<6)for(let j=1;j<32;j++){
          let p=lower.clone().lerp(upper,j/32)
          pole(b,rope,p,p.clone().add(V(.56*(1-.87*j/32),0,0)),.021,.021,4)
        }
      }
      for(let i=0;i<4;i++)pole(b,rope,V(-1.36+i*.54,H*.54,side),V(0,H*.94,side*.19),.027)
      for(let i=0;i<3;i++)pole(b,rope,V(-4.54+i,0,side*(width(x)-.51)),V(0,H*(.79+i*.087)),.038)
    }
    if(k===2)for(let i=0;i<3;i++)pole(b,rope,V(0,H*(.73+.133*i)),V(14+i*2.24,4.02+i*.84),.047)
    if(k===1||!k)for(let i=0;i<2;i++)line(b,rope,[V(0,H*(.83+.15*i)),V(6,H*(.706+.11*i)),V(12,H*(.72+.1*i))],.032)
    for(let j=0;j<3;j++){
      let w=W*[1,.825,.552][j],h=H*[.344,.255,.174][j],top=H*[.526,.807,.999][j]
      let angle=yaw+j*.052, frame=group(b,.366,top)
      frame.rotation.y=angle
      pole(frame,tar,V(0,0,-w*.564),V(0,0,w*.564),.137-j*.024,.129-j*.025,10)
      for(let sign of [-1,1]){
        pole(frame,rope,V(0,0,w*.544*sign),V(0,Math.min(H*.115,H-top+1.14),0),.038)
        pole(frame,rope,V(0,0,w*.511*sign),V(.26,-h*.958,w*.432*sign),.036)
        pole(frame,rope,V(.26,-h*.958,w*.432*sign),V(-2,-top+.83,sign*(width(x)-1)),.039)
      }
      let n=56,m=28
      // Splits follow the warp. Missing quads reveal the rigging through the leeches.
      let cuts=Array.from({length:n},(_,q)=>j===0&&k===2&&q>30?Math.floor(rand()**3*9+max(0,5-abs(q-46))):rand()<.085?Math.floor(rand()*4):0)
      let sail=mesh(g,surface(n,m,(u,v)=>[0,-v*h,(u-.5)*w,u,1-v],(i,l)=>l<m-cuts[i]&&!(j===0&&k===2&&((i-39)**2*.6+(l-15)**2<6+rand()*7))),k===1&&j===0?standard:cloth,.366,top)
      sail.rotation.y=angle;sail.frustumCulled=false
      sails.push({sail,w,h,n,m,j,k})
    }
    flag(g,0,H+1.1,0,k===1?6:4.33,.54,red)
    if(k!==0)lantern(b,g,-.46,2.33,.33,1.24,56)
    bake(b)
  }
  crewTicks.push(...crew(stern,bow,{oak,black,red,brass,rope,pale,iron,deck,quarter,linen:maps.linen}))
  const state={stern,bow}
  state.pose=t=>{
    const dark=ease(20.2,23,t), clothTime=t-0.863*max(0,t-20.65),crush=ease(18.6,21.5,t)
    const roll=.112*sin(1.21*t-.7)+.079*sin(.73*t)+.039*sin(2.42*t)
    const pitch=.076*cos(1.23*t-.3)+.049*cos(2.11*t+1.72)+.23*ease(15.84,18.77,t)
    const lift=-.65+.82*sin(1.23*t-.3)+.65*sin(1.54*t+.73)+.38*sin(2.11*t+1.72)+3.4*ease(16,19.47,t)
    for(let [o,s] of [[stern,-1],[bow,1]]){
      let land=s<0?32.3:29.7,f=ease(20.12,land,t),split=.38*ease(19.12,22.32,t)+.62*ease(21.5,33,t),hit=t-land
      let heave=mix(lift,-32.85 + (s<0?.07:-.25),f)
      let sink=clamp((t-20.35)/(land-20.35))
      if(t>20.35)heave=mix(2.5,-33.76,sink*(.73+.27*sink))+(hit>0?.7*sin(hit*4.85)*exp(-hit*2):0)
      let wreck=s<0?-.26:.37
      let lean=mix(roll-.47*crush,wreck+sin(t*1.17)*.11*(1-f),dark)
      let rot=mix(pitch,s*(.31*(1-f)+.035)+.04*sin(t*1.47)*(1-f),ease(19.12,21.72,t))
      if(hit>0)lean+=s*.052*sin(hit*3)*exp(-hit)
      o.rotation.set(lean,s*(.18*split)+.035*sin(.49*t)*(1-dark),rot,'YXZ')
      o.position.set(s*split*4.55,heave,s*split*3.22)
    }
    for(let {g,k,heel} of masts){
      let fall=ease(18.69+k*.17,23.41+k*1.08,t)
      g.rotation.x=fall*[-1.27,1.337,-1.59][k]+ease(31.83,36.36,t)*[-.26,.54,-.21][k];g.rotation.z=heel+fall*[.21,-.24,-.55][k]
    }
    for(let {sail,w,h,n,m,j,k} of sails){
      let ga=sail.geometry,a=ga.attributes.position
      for(let i=0;i<=n;i++){
        let u=i/n,q=u*2-1,c=1-q*q
        for(let l=0;l<=m;l++){
          let v=l/m,sw=sin(v*PI),phase=u*14+v*6-5.2*clothTime+2*k
          let ripple=sin(phase)*.11+sin(phase*1.72+u*11)*.066+sin(u*109+v*2-clothTime)*.028
          let billow=h*(.085*v+.31*sw)*(.36+.64*c)*(1-.7*dark)+v*(ripple*(.56+v*1.68))-.34*v*dark
          let drop=-h*v+h*.097*c*v**4+v**6*(ripple+.25*sin(u*7-clothTime*3))+h*dark*.071*sin(u*5+t)*v
          a.setXYZ(l*(n+1)+i,billow,drop,w*(u-.5)*(1-.146*v+.062*sw))
        }
      }
      a.needsUpdate=true;ga.computeVertexNormals()
    }
    for(let {o,w,h} of pennants){
      let ga=o.geometry,a=ga.attributes.position
      for(let k=0;k<a.count;k++){
        let u=k%33/32,v=Math.floor(k/33)/8
        a.setXYZ(k,-w*u,-h*v+.59*u*sin(6*u-4*clothTime)+u*.26+.25*sin(13*u+v-8*clothTime)*u-u*dark*2,(.18+u)*(.67*sin(11*u-6*clothTime+v)+.23*sin(20*u-9*clothTime+v*2))+u*1.35)
      }
      a.needsUpdate=true;ga.computeVertexNormals()
    }
    helm.rotation.x=.46*sin(t*1.78)+.24*cos(2.85*t)
    for(let f of crewTicks)f(t,helm.rotation.x)
    windowM.emissiveIntensity=(1-dark)*(1.64+sin(t*12)*.16); wick.emissiveIntensity=4.23*(1-dark)
    lamps.forEach((l,i)=>l.intensity=l.userData.power*.355*(1-dark)*(.95+.092*sin(t*13+i)+.084*cos(t*21+3*i)))
    lanterns.forEach((o,i)=>o.material.opacity=(1-dark)*(.49+.065*sin(i+t*9)))
  }
  return state
}
