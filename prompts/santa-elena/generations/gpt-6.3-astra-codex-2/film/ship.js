import {T,V,clamp,ease,mix,PI,cos,sin,pow,sqrt,max,exp,mat,group,mesh,surface,glowMap,canvas,attach} from './kit.js'
import {hands} from './hands.js'
const width=x=>5.35*(1-.32*pow(max(0,-x/19),3)-.96*pow(max(0,x/20),3.55))
const sheer=x=>1.4*pow(max(0,-x/19),2.4)+.98*pow(max(0,x/20),3)
const deck=x=>4.2+sheer(x)
const quarter=7.4
function beam(x,y){let t=clamp((y+4.1-.5*sheer(x))/8.3);return width(x)*(.045+.955*sqrt(max(0,1-pow(1-t,3.65)))-.07*ease(.63,1,t))}
function timberMat(map,col,roughness=.52){return mat(col,{map,bumpMap:map,bumpScale:.074,roughness})}
export function buildShip(scene,maps,asset){
  const red=timberMat(maps.oak,0xe54e37),rope=mat(0x4f4132),pale=mat(0x917a5d)
  const wick=mat(0xffffdd,{emissive:0xffbf63,emissiveIntensity:8})
  const glow=glowMap(), crewTicks=[], lamps=[], lanterns=[], sails=[], pennants=[], masts=[]
  const stern=group(scene), bow=group(scene)
  function lantern(d,x,y,z,size=1,power=0){
    const o=asset.add(d,'lamp');o.position.set(x,y,z);o.scale.setScalar(size)
    for(const part of o.children)if(part.material===asset.mats.candle)part.material=wick
    const fire=attach(d,new T.Sprite(new T.SpriteMaterial({map:glow,color:0xffac72,blending:T.AdditiveBlending,transparent:true,depthWrite:false})),x,y,z)
    fire.scale.setScalar(size*3.47);lanterns.push(fire)
    if(power){let l=attach(d,new T.PointLight(0xffc38e,power,7.66,1.91),x,y,z);l.userData.power=power; lamps.push(l)}
  }
  asset.add(stern,'stern')
  asset.add(bow,'bow')
  for(let s of [-1,1]){
    for(let x of [-18.95,-10.15])lantern(stern,x,9.12,s*beam(x,7.4),1.47,x>-11?28:0)
    lantern(stern,-9.12,6.31,s*1.19,.929,17)
  }
  const deckGlow=attach(stern,new T.PointLight(0xffdda8,29,8.6,1.75),.27,6.85,3.02)
  deckGlow.userData.power=34;lamps.push(deckGlow)
  const bouncedLight=attach(stern,new T.PointLight(0xffd6b4,2,5.83,1.76),-2.73,6.76,3.14)
  bouncedLight.userData.power=13;lamps.push(bouncedLight)
  const helmLight=attach(stern,new T.PointLight(0xffc690,20,7.2,1.65),-12.28,9.64,1.82)
  helmLight.userData.power=20;lamps.push(helmLight)
  const helm=asset.add(stern,'wheel')
  helm.position.set(-11.38,8.402,0);helm.scale.setScalar(.869)
  const cloth=mat(0xe8e2d2,{map:maps.linen,bumpMap:maps.linen,bumpScale:.065,roughness:.91})
  cloth.onBeforeCompile=s=>{
    s.uniforms.noiseTex={value:maps.noise}
    s.fragmentShader='uniform sampler2D noiseTex;\n'+s.fragmentShader.replace('#include <map_fragment>',`#include <map_fragment>
      vec2 q=vMapUv;
      float salt=texture2D(noiseTex,q*vec2(1.8,.81)).g;
      float edge=min(min(q.y,1.-q.y),min(q.x,1.-q.x));
      float seams=smoothstep(.005,.012,abs(fract(q.y*4.+.064)-.54));
      float stains=smoothstep(.3,.81,.24*(1.-q.y)+salt+.079*texture2D(noiseTex,q*5.).r);
      diffuseColor.rgb*=vec3(1.26,1.27,1.35)-vec3(.36,.37,.48)*stains-.19*(1.-seams);
      diffuseColor.rgb*=.74+.26*smoothstep(.008,.16,edge+.022*(salt-.5));`)
  }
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
  for(let [root,x,y,H,W,yaw,k] of [[stern,-13.9,quarter,16.8,10.4,-.696,0],[stern,-2.16,deck(-2),26.2,17.5,-.69,1],[bow,10.68,deck(10),22,14.1,-.65,2]]){
    let g=group(root,x,y,0),heel=k===0?-.052:-.026
    masts.push({g,k,heel})
    asset.add(g,'mast'+k)
    for(let j=0;j<3;j++){
      if(j===2&&k!==1)continue
      let w=W*[1,.825,.552][j],h=H*[.344,.255,.174][j],top=H*[.526,.807,.999][j]
      const frame=asset.add(g,'sail'+k+j)
      frame.position.set(.366,top,0)
      frame.rotation.y=yaw+j*.052
      const sail=frame.children[0]
      sail.material=cloth;sail.frustumCulled=false
      const geo=sail.geometry
      geo.deleteAttribute('normal')
      sails.push({sail,w,h,n:84,m:40,j,k})
    }
    flag(g,0,H+1.1,0,k===1?6:4.33,.54,red)
    if(k!==0)lantern(g,-.46,2.33,.33,1.17,38)
  }
  crewTicks.push(...hands(stern,asset,{rope,pale,deck}))
  const state={stern,bow}
  state.pose=t=>{
    const dark=ease(20.2,23,t), clothTime=t-0.863*max(0,t-20.65)
    const roll= .126*sin(1.14*t-.21)+.096*sin(1.34*t+.41)+.039*sin(2.42*t)
    const pitch=.114*cos(1.14*t-.3)+.028*cos(1.92*t+1.72)+.165*ease(15.84,18.26,t)-.303*ease(18.32,19.88,t)
    const lift=-1.28+1.117*sin(1.14*t-.3)+1.24*sin(1.34*t+.73)+.193*sin(1.92*t+1.72)+.84*ease(16,19.47,t)-2.41*ease(18.21,19.87,t)
    for(let [o,s] of [[stern,-1],[bow,1]]){
      let land=s<0?32.3:29.7,f=ease(20.12,land,t),split=.38*ease(19.12,22.32,t)+.62*ease(21.5,33,t),hit=t-land
      let heave=lift
      let sink=clamp((t-20.35)/(land-20.35))
      if(t>20.35)heave=mix(-2.5,-33.76,sink*(.73+.27*sink))+(hit>0?.7*sin(hit*4.85)*exp(-hit*2):0)
      let wreck=s<0?-.26:.37
      let lean=mix(roll+.886*ease(17.37,19.98,t),wreck+sin(t*1.17)*.11*(1-f),dark)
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
          let ripple=sin(phase)*.079+sin(phase*1.72+u*11)*.066+sin(u*109+v*2-clothTime)*.028
          let billow=h*(.093*v+.239*sw)*(.45+.55*c)*(1-.7*dark)+v*(ripple*(.56+v*1.68))-.34*v*dark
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
    helm.rotation.x=.271*sin(t*1.78)+.206*cos(2.85*t)
    for(let f of crewTicks)f(t,helm.rotation.x)
    asset.mats.glass.emissiveIntensity=(1-dark)*(1.14+sin(t*12)*.079); wick.emissiveIntensity=4.23*(1-dark)
    lamps.forEach((l,i)=>l.intensity=l.userData.power*.235*(1-dark)*(.95+.092*sin(t*13+i)+.084*cos(t*21+3*i)))
    lanterns.forEach((o,i)=>o.material.opacity=(1-dark)*(.208+.036*sin(i+t*9)))
  }
  return state
}
