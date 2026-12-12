import {T,V,clamp,ease,mix,PI,cos,sin,pow,sqrt,max,exp,mat,group,mesh,surface,glowMap,canvas,attach} from './kit.js'
import {hands} from './hands.js'
const width=x=>5.35*(1-.32*pow(max(0,-x/19),3)-.96*pow(max(0,x/20),3.55))
const sheer=x=>1.4*pow(max(0,-x/19),2.4)+.98*pow(max(0,x/20),3)
const deck=x=>4.2+sheer(x)
const quarter=7.4
function beam(x,y){let t=clamp((y+4.1-.5*sheer(x))/8.3);return width(x)*(.045+.955*sqrt(max(0,1-pow(1-t,3.65)))-.07*ease(.63,1,t))}
function timberMat(map,col,roughness=.52){return mat(col,{map,bumpMap:map,bumpScale:.074,roughness})}
export function buildShip(scene,maps,asset){
  const red=timberMat(maps.oak,0xe54e37),rope=mat(0x725b43),pale=mat(0x967e60)
  for(const lay of [rope,pale]){
    lay.onBeforeCompile=s=>{
      s.uniforms.hemp={value:maps.noise}
      s.vertexShader='varying vec3 lay;\n'+s.vertexShader.replace('#include <begin_vertex>','#include <begin_vertex>\nlay=position;')
      s.fragmentShader='varying vec3 lay;uniform sampler2D hemp;\n'+s.fragmentShader.replace('#include <color_fragment>',`#include <color_fragment>
        vec2 pos=vec2(lay.x,.641*lay.y-1.25*lay.z);
        float strand=.5+.5*sin(616.*pos.y-92.*pos.x+2.*cos(191.*pos.y));
        float tufts=texture2D(hemp,pos*vec2(2.42,7.24)).g;
        diffuseColor.rgb*=(.51+.382*strand+.64*tufts);`)
    }
  }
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
  const deckGlow=attach(stern,new T.PointLight(0xffc184,29,8.6,1.96),.09,6.57,.971)
  deckGlow.userData.power=31;lamps.push(deckGlow)
  const bouncedLight=attach(stern,new T.PointLight(0xffbc7a,2,5.83,1.76),-3.46,6.46,1.02)
  bouncedLight.userData.power=38;lamps.push(bouncedLight)
  const chase=attach(stern,new T.SpotLight(0xffc786,15.,12.,Math.PI*.273,.72,1.84),-.035,6.41,1.306)
  const railBounce=attach(stern,new T.PointLight(0x96c3fe,0,7.21,1.91),-2.68,6.285,2.958)
  chase.target=group(stern,-2.65,5.02,2.19)
  chase.castShadow=true
  chase.shadow.mapSize.set(1024,1024)
  chase.shadow.bias=-.00031;chase.shadow.normalBias=.0031;chase.shadow.radius=2.5
  chase.shadow.camera.near=.17;chase.shadow.camera.far=11.86;chase.shadow.camera.updateProjectionMatrix()
  const helmLight=attach(stern,new T.PointLight(0xffc690,20,7.2,1.65),-12.28,9.64,1.82)
  helmLight.userData.power=20;lamps.push(helmLight)
  const helm=asset.add(stern,'wheel')
  helm.position.set(-11.38,8.416,0);helm.scale.setScalar(.66)
  const cloth=mat(0xe8e2d2,{map:maps.linen,bumpMap:maps.linen,bumpScale:.065,roughness:.91})
  function puncture(s,torn){
    s.uniforms.noiseTex={value:maps.noise}
    s.uniforms.tear=torn
    s.fragmentShader='uniform sampler2D noiseTex;uniform vec2 tear;\n'+s.fragmentShader.replace('#include <map_fragment>',`#include <map_fragment>
      vec2 q=vMapUv;
      float salt=texture2D(noiseTex,q*vec2(1.37,.71)).g;
      float thread=texture2D(noiseTex,q*vec2(4.25,1.63)).r;
      float wet=smoothstep(.43,.916,salt*.41+thread*.29+texture2D(noiseTex,q*.57).r*.3);
      float fillet=abs(fract(q.x*18.)-.5)*2.;
      float shadow=.6+.4*smoothstep(0.,.116,1.-q.y);
      float knot=1.-smoothstep(.018,.07,length(vec2(fillet,(q.y-.628)*7.3)));
      diffuseColor.rgb*=vec3(.954,.937,.92)*(.87+.31*thread)*(1.-.41*wet-.61*knot)*shadow;
      float edge=min(min(q.y,1.-q.y),min(q.x,1.-q.x));
      if(tear.y>6.2&&tear.y<6.34){
        // The fore course unravels along the weave. The taper, loose threads
        // and smaller splits are evaluated at pixel resolution.
        float x=q.x+.012*(salt-.56)+.0043*(thread-.57);
        float ravel=texture2D(noiseTex,q*vec2(6.2,1.76)+.043*thread).g;
        float grain=texture2D(noiseTex,q*vec2(14.31,.83)+.039*salt).r;
        float depth=.034*salt+.085*ravel*ravel+.016*abs(sin(177.*x));
        depth+=.206*exp(-pow(abs(x-.589+.061*q.y)/.018,1.15));
        depth+=.13*exp(-pow(abs(x-.441-.121*q.y)/.009,1.21));
        depth+=.087*exp(-pow(abs(x-.247+.003*q.y)/.007,1.72));
        depth+=.156*exp(-pow(abs(x-.728+.078*q.y)/.018,1.39));
        depth+=.218*exp(-pow(abs(x-.877+.044*q.y)/.011,1.24));
        depth+=.09*exp(-pow(abs(x-.976-.069*q.y)/.022,1.47));
        float tearEdge=q.y-depth+.023*(grain-.58);
        if(tearEdge<-.006&&grain<.881||tearEdge<-.064)discard;
        float gouge=length(vec2((x-.517+.17*(q.y-.37))*28.,(q.y-.37)*14.));
        gouge=min(gouge,length(vec2((x-.811-.23*(q.y-.393))*63.,(q.y-.393)*9.)));
        gouge=min(gouge,length(vec2((x-.364+.08*(q.y-.218))*72.,(q.y-.218)*23.)));
        if(gouge<.26+.647*grain+.44*ravel)discard;
        diffuseColor.rgb*=.43+.57*smoothstep(-.009,.022,tearEdge);
        diffuseColor.rgb*=.76+.24*smoothstep(.84,1.11,gouge);
      }
      if(tear.x>0.){
        vec2 st=vec2(q.x*1.16+tear.y+.013*(salt-.51),q.y*.58);
        float warp=texture2D(noiseTex,st*vec2(2.48,.42)).r;
        float strain=texture2D(noiseTex,st*vec2(.8,.59)).g;
        float bite=(.71*warp+.44*strain+.147*thread+.074*salt)*tear.x;
        float rim=.583+.47*q.y+.072*cos(q.x*26.+tear.y);
        if(bite>rim)discard;
        if(bite>rim-.057)diffuseColor.rgb*=.43;
      }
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
  const yards=[]
  for(let [root,x,y,H,W,yaw,k] of [[stern,-13.9,quarter,16.8,10.4,-.696,0],[stern,-2.16,deck(-2),26.2,17.5,-.69,1],[bow,10.68,deck(10),22,14.1,-.65,2]]){
    let g=group(root,x,y,0),heel=k===0?-.052:-.026
    masts.push({g,k,heel})
    asset.add(g,'mast'+k)
    for(let j=0;j<3;j++){
      let w=W*[1,.825,.552][j],h=H*[.344,.255,.174][j],top=H*[.526,.807,.999][j]
      const axle=group(g,.366,top,0)
      const yard=asset.add(axle,'yard'+k+j)
      yard.position.set(-.366,-top,0)
      const ropes=yard.children.find(o=>o.userData.finish==='hemp')
      const a=ropes.geometry.attributes.position
      ropes.frustumCulled=false
      yards.push({k,j,w,h,top,yaw:yaw+j*.052,axle,a,uv:ropes.geometry.attributes.uv,bind:a.array.slice()})
      if(j===2&&k!==1)continue
      const frame=asset.add(axle,'sail'+k+j)
      frame.rotation.y=yaw+j*.052
      const sail=frame.children[0]
      const torn={value:new T.Vector2(0.,3.12*k+.271*j)}
      sail.material=cloth.clone()
      sail.material.onBeforeCompile=s=>puncture(s,torn)
      sail.frustumCulled=false
      const geo=sail.geometry
      geo.deleteAttribute('normal')
      sails.push({sail,w,h,n:84,m:40,j,k,torn,yaw:yaw+j*.052})
    }
    flag(g,0,H+1.1,0,k===1?6:4.33,.54,red)
    if(k!==0)lantern(g,-.46,2.33,.33,1.17,38)
  }
  crewTicks.push(...hands(stern,asset,{rope,pale,deck}))
  // Pinned shrouds and stays share coordinates with the Blender spars.
  const lines=[],stays=[],wreckage=[]
  for(const {g,k} of masts){
    const base=g.parent
    const shroud=asset.add(base,'lines'+k)
    shroud.position.copy(g.position)
    for(const o of shroud.children){
      o.frustumCulled=false
      const a=o.geometry.attributes.position
      lines.push({g,k,a,rest:a.array.slice()})
    }
    if(k<2){
      const stay=asset.add(base,'stay'+k)
      stay.position.copy(g.position)
      for(const o of stay.children){
        o.frustumCulled=false
        const a=o.geometry.attributes.position
        stays.push({g,k,base,a,other:masts[k+1].g,rest:a.array.slice()})
      }
    }
  }
  const stemLines=asset.add(bow,'stayStem')
  stemLines.position.copy(masts[2].g.position)
  const bound=stemLines.children[0].geometry.attributes.position
  stemLines.children[0].frustumCulled=false
  const restStem=bound.array.slice()
  for(const side of [-1,1]){
    const base=side===1?bow:stern
    for(let j=0;j<3;j++){
      const part=asset.add(base,(side===1?'crushBow':'crushStern')+j)
      const origin=V(1.5+side*(1.13+j*.38),3.46-j*2.22,(-2.92+j*2.46)*side)
      part.position.copy(origin)
      wreckage.push({part,origin,side,j})
    }
  }
  function destruction(t){
    const p=V(),q=V()
    for(const {part,origin,side,j} of wreckage){
      const t0=19.38+.263*j+.091*side
      const lift=ease(t0,t0+1.49,t)
      const spread=ease(t0+.71,t0+6.23,t)
      const drop=ease(28.+j,33.5+j,t)
      part.position.copy(origin)
      part.position.y+=lift*(.92+.731*cos(2.5*j+side))-spread*(.72+.52*j)
      part.position.z-=side*spread*(1.73+.91*j)
      part.rotation.set(side*lift*(.36+.41*sin(4*j+side))+drop*.218,spread*(.54*cos(2.34*j+side)+.348*side),side*(.82*spread-.318*lift+.294*sin(j+side)*drop),'YXZ')
    }
    // Lower ends of the forestays remain on the bowsprit. Anchor one end
    // before paying out the released section from the falling foremast.
    for(let i=0;i<bound.count;i++){
      const j=i*3,section=Math.floor(i/(49*6))
      const a=restStem[j],b=restStem[j+1],c=restStem[j+2]
      const f=Math.floor(i/6)%49/48, height=22*(.73+.133*section)
      const part=ease(18.46+.105*section,19.37+.11*section,t)
      const water=ease(19.19,20.63,t)
      p.set(0,height,0).applyQuaternion(masts[2].g.quaternion)
      const sag=sin(f*PI)*part
      bound.setXYZ(i,a+(1.-f)*p.x-sag*(1.09+water*.73),b+(1.-f)*(p.y-height)-sag*(4.67+1.72*section),
        c+(1.-f)*p.z+sag*(1.48+.33*sin(7.*f+t*4.-section)+water*2.2))
    }
    bound.needsUpdate=true
    for(let {g,k,a,rest} of lines){
      const shock=[19.12,18.659,18.245][k]
      const slack=.713*ease(shock,shock+.82,t)+.287*ease(shock+.79,24.,t)
      const h=[16.8,26.2,22][k]*.54
      for(let i=0;i<a.count;i++){
        const j=i*3,x=rest[j],y=rest[j+1],z=rest[j+2]
        p.set(x,y,z).applyQuaternion(g.quaternion)
        const u=clamp((y-.35)/(h-.35))
        const dz=p.z-z
        const sag=slack*sin(u*PI)
        const yieldTime=shock+.32+(z<0?.0:.26)
        const parted=ease(yieldTime,yieldTime+1.11,t)*(k===1&&z<0?.51:z<0?.39:.074)
        const sweep=parted*(1.-u)
        const drive=u+parted*(1-u)*.63
        a.setXYZ(i,mix(x,p.x,drive)-sag*(1.72+.61*cos(2.1*x+t))-.77*sweep,
          p.y*drive+y*(1.-drive)-sag*(2.5+.82*cos(x))-.6*sweep,
          z+dz*drive+sag*.73*sin(x*1.71+t*.63)+sweep*3.18)
      }
      a.needsUpdate=true
    }
    for(let {g,k,base,a,other,rest} of stays){
      const dx=other.position.x-g.position.x
      const dy=other.position.y-g.position.y
      const release=k?18.57:19.015
      const sag=ease(release,release+1.22,t)
      const free=ease(release+.211,release+1.54,t)
      for(let i=0;i<a.count;i++){
        const j=3*i,x=rest[j],y=rest[j+1],z=rest[j+2]
        const f=clamp(x/dx)
        p.set(0,y,z).applyQuaternion(g.quaternion)
        q.set(0,y-dy,z).applyQuaternion(other.quaternion).add(other.position).applyQuaternion(other.parent.quaternion)
        q.add(other.parent.position).sub(base.position).applyQuaternion(base.quaternion.clone().invert()).sub(g.position)
        p.lerp(q,f*(1.-.87*free))
        const drop=sag*sin(f*PI)
        const loose=free*f
        a.setXYZ(i,p.x-drop*1.021+loose*2.1,p.y-drop*2.19-loose*dx*.899,p.z+drop*(2.3+.99*cos(f*4.+k+t*1.94))+loose*3.08)
      }
      a.needsUpdate=true
    }
  }
  const state={stern,bow,impact:yards.filter(y=>y.k===1).map(y=>y.axle)}
  let rigAtRest=false
  state.pose=t=>{
    const deckShot=t>=5.84&&t<10.15
    railBounce.intensity=deckShot?3.98+.313*sin(t*2.81):0
    chase.intensity=deckShot?6.91+.97*sin(t*3.66)+.37*cos(t*7.71):0
    chase.shadow.autoUpdate=deckShot
    const dark=ease(20.2,23,t), clothTime=t-0.863*max(0,t-20.65)
    const roll= .126*sin(1.14*t-.21)+.096*sin(1.34*t+.41)+.039*sin(2.42*t)
    const pitch=.114*cos(1.14*t-.3)+.028*cos(1.92*t+1.72)+.165*ease(15.84,18.26,t)-.418*ease(18.03,19.86,t)-.075*ease(18.27,18.98,t)*(1.-ease(18.97,19.69,t))
    const lift=-1.28+1.117*sin(1.14*t-.3)+1.24*sin(1.34*t+.73)+.193*sin(1.92*t+1.72)+.84*ease(16,19.47,t)-2.41*ease(18.21,19.87,t)
    for(let [o,s] of [[stern,-1],[bow,1]]){
      let land=s<0?32.3:29.7,f=ease(20.12,land,t),split=.38*ease(19.12,22.32,t)+.62*ease(21.5,33,t),hit=t-land
      let heave=lift
      let sink=clamp((t-20.35)/(land-20.35))
      if(t>20.35)heave=mix(-2.5,-33.76,sink*(.73+.27*sink))+(hit>0?.7*sin(hit*4.85)*exp(-hit*2):0)
      let wreck=s<0?-.326:.524
      let lean=mix(roll+.741*ease(18.08,20.41,t),wreck+sin(t*1.17)*.11*(1-f),dark)
      let rot=mix(pitch,s*(.31*(1-f)+(s<0?.073:.048))+.04*sin(t*1.47)*(1-f),ease(19.12,21.72,t))
      if(hit>0)lean+=s*.052*sin(hit*3)*exp(-hit)
      o.rotation.set(lean,s*((s<0?.234:.373)*split)+.035*sin(.49*t)*(1-dark),rot,'YXZ')
      o.position.set(s*split*(s<0?3.57:4.67),heave,s*split*(s<0?2.48:3.85))
    }
    for(let {g,k,heel} of masts){
      let fall=k===2?.929*ease(18.36,19.62,t)+.071*ease(19.63,24.27,t):ease(19.46+k*.17,23.41+k*1.08,t)
      const impact=ease([19.063,18.845,18.31][k],[20.39,20.23,19.66][k],t)*(1.-ease(20.8,24.76,t))
      if(k<2)fall+=impact*(k?.498:.305)
      if(k===1)fall+=.236*ease(19.312,19.89,t)*(1.-ease(20.17,22.8,t))
      g.rotation.x=fall*[-1.27,1.337,-1.59][k]+ease(31.83,36.36,t)*[-.26,.54,-.21][k];g.rotation.z=heel+fall*[.21,-.24,-.55][k]
    }
    // Until the wave hits, both hull halves move together and all spars
    // hold their local transforms. Rebuild once after seeking back.
    if(!rigAtRest||t>=18)destruction(t)
    // The weather lifts part first, then the yards rotate on their slings
    // and descend with the released halyards. Cloth and spar share the pivot.
    if(!rigAtRest||t>=18)for(const {k,j,w,h,top,yaw,axle,a,uv,bind} of yards){
      const strike=[19.04,18.676,18.35][k]+[.109,.016,.241][j]
      const side=(k+j)%2?1:-1
      const snap=ease(strike,strike+.894-.058*j,t)
      const drop=ease(strike+.246,strike+1.76,t)
      const settled=ease(20.71,24.93,t)
      const kick=.087*snap*(1.-settled)*sin((t-strike)*6.76+.59*j)
      axle.rotation.set((.53+.077*j)*snap*side+kick,
        side*(.226+.161*(j===1))*snap+kick,
        .113*snap*side,'YXZ')
      axle.position.set(.366-.379*drop,top-(j===2?2.1*j:1.21+.68*j)*drop,.72*drop*side)
      const undo=axle.quaternion.clone().invert()
      const r=V()
      const toLocal=axle.parent.parent.quaternion.clone()
        .multiply(axle.parent.quaternion).multiply(axle.quaternion).invert()
      const down=V(0,-1,0).applyQuaternion(toLocal)
      const struck=k===1?ease(19.37+.062*j,19.824+.044*j,t)*(1.-ease(21.73,23.21,t)):0
      const wind=V(-.57,.013,.817).applyQuaternion(toLocal)
      const elapsed=Math.max(0,t-strike)
      for(let i=0;i<a.count;i++){
        let index=3*i,x=bind[index],y=bind[index+1],z=bind[index+2]
        let anchor=(1.-ease(.84,Math.max(1.34,top-h*.98),y))*(1.-.91*drop)
        r.set(x,y,z).sub(axle.position).applyQuaternion(undo)
        const part=Math.abs(uv.getY(i)),side=Math.sign(uv.getY(i)),u=uv.getX(i)
        const free=ease(.093+.076*side,.847+.133*side,elapsed)
        const yawLead=side*.54*w
        const lineX=.366+sin(yaw)*yawLead,lineZ=cos(yaw)*yawLead
        let ax=mix(x,r.x+.366,anchor),ay=mix(y,r.y+top,anchor),az=mix(z,r.z,anchor)
        // The freed end follows a curved catenary. Its vertical displacement
        // is limited by both the length paid out and elapsed free-fall time.
        const phase=j*.629+side*1.9+k+(elapsed-.86*max(0,elapsed-2.6))*(2.51+.441*side)
        if(part===3||part===4){
          const d=part===3?u*h:h+u*Math.max(.75,top-h)
          const v=d/top
          const extension=free*ease(.0,1.2+.476*v,elapsed+.48)
          const curve=sin(v*PI),lift=d*(.81+.173*ease(.42,1.72,elapsed))*(1.-.114*curve-.27*struck*v)
          let w=d*(.19+.146*sin(phase-v*2.66)+.38*struck*v)+.618*sin(7.*v+phase)*curve
          let dx=.224*d*cos(1.91*phase+.94*v)
          ax=mix(ax,lineX+down.x*lift+wind.x*w+dx,extension)
          ay=mix(ay,top+down.y*lift+wind.y*w,extension)
          az=mix(az,lineZ+down.z*lift+wind.z*w,extension)
          // Keep the rope's cross section as the centreline takes over.
          ax+=extension*.031*cos(i*PI/3)
          az+=extension*.031*sin(i*PI/3)
        }
        if(part===2){
          const s=sin(PI*u)
          const give=snap*s*(.153*w+.27*sin(phase+4*u))
          const flutter=snap*s*.711*cos(phase+u*3.41)
          ax+=down.x*give+wind.x*flutter
          ay+=down.y*give+wind.y*flutter
          az+=down.z*give+wind.z*flutter
        }
        a.setXYZ(i,ax,ay,az)
      }
      a.needsUpdate=true
    }
    rigAtRest=t<18
    for(let {sail,w,h,n,m,j,k,torn,yaw} of sails){
      let ga=sail.geometry,a=ga.attributes.position
      const [taut,gust,sunk]=ga.userData.cloth
      const strike=[19.044,18.713,18.364][k]+.107*j
      const gustFront=ease(strike-.228,strike+.621,t)
      const fail=ease(strike+.044,strike+.963,t)
      const loose=.801*gustFront+.199*ease(strike+.41,strike+2.41,t)
      const windAngle=Math.cos(masts[k].g.rotation.x+stern.rotation.x)
      const localWind=cos(clothTime*.68+k*2.195+j*.959)*.074+windAngle*.817
      torn.value.x=fail*(k===1?1.11:k===2?1.214:1.124)*(.99-.065*j)
      if(t<18){
        // The undamaged canvas only needs wind pressure and flutter.
        const pressure=clamp(1.+.23*localWind,.23,1.16)
        const p=a.array
        for(let l=0;l<=m;l++){
          const v=l/m,sw=sin(v*PI),hemScale=.376+.438*v,foot=v**6
          for(let i=0;i<=n;i++){
            const u=i/n,phase=u*14+v*6-5.2*clothTime+2*k
            const ripple=sin(phase)*.079+sin(phase*1.72+u*11)*.066+sin(u*109+v*2-clothTime)*.028
            const b=(l*(n+1)+i)*3
            const pulse=.48+.36*sin(2.61*clothTime+1.89*k+j*1.37+1.73*u-.89*v)+.145*sin(5.72*clothTime-3*u+v+j)
            const flutter=.57*(ripple*hemScale*v)+.039*sin(43*u+3*v-4*clothTime+k)*sw
            p[b]=mix(taut[b],gust[b],pulse)*pressure+flutter
            p[b+1]=mix(taut[b+1],gust[b+1],pulse)+foot*(.63*ripple+.14*sin(u*8-3*clothTime+k))
            p[b+2]=mix(taut[b+2],gust[b+2],pulse)
          }
        }
        a.needsUpdate=true;ga.computeVertexNormals()
        continue
      }
      const mast=masts[k].g
      let down=V(0,-1,0).applyQuaternion(mast.parent.quaternion.clone().invert())
        .applyQuaternion(mast.quaternion.clone().invert()).applyQuaternion(sail.parent.parent.quaternion.clone().invert()).applyQuaternion(sail.parent.quaternion.clone().invert())
      const soaked=k===1?ease(19.25+.082*j,19.819+.024*j,t):k===2?ease(18.62+.044*j,19.4,t):ease(19.59,20.61,t)
      for(let i=0;i<=n;i++){
        let u=i/n,q=u*2-1,c=1-q*q
        for(let l=0;l<=m;l++){
          let v=l/m,sw=sin(v*PI),phase=u*14+v*6-5.2*clothTime+2*k
          let ripple=sin(phase)*.079+sin(phase*1.72+u*11)*.066+sin(u*109+v*2-clothTime)*.028
          const r=l*(n+1)+i,b=r*3
          const pulse=.48+.36*sin(2.61*clothTime+1.89*k+j*1.37+1.73*u-.89*v)+.145*sin(5.72*clothTime-3*u+v+j)
          const hem=ripple*(.376+.438*v)*v
          const thrash=gustFront*(1.-.78*ease(strike+1.31,strike+3.84,t))
          const side=u-.5
          const flutter=(.57+.48*loose)*hem+.039*sin(43*u+3*v-4*clothTime+k)*sw
            +v*v*thrash*h*(.104*sin(26*u+.84*k+2.34*v-10.3*clothTime)+.038*sin(48*u+v*7+7*clothTime))
          const shredded=Math.max(0,sin(11.72*u+2.46*k+1.53*j)+.33*sin(34.3*u+v))*v*fail
          const drift=v*(.369*h+.118*h*c)
          const right=side*(k===2?-1:1)
          const contact=ease(strike-.181+.217*right+.29*(1-v),strike+.541+.518*right+.25*(1-v),t)
          const pressure=clamp(1.-.54*contact+.23*localWind,.23,1.16)
          const shock=contact*(1-ease(strike+1.16,strike+3.26,t))
          const release=ease(.17,.5,right)*shock
          const x=mix(mix(taut[b],gust[b],pulse)*pressure,sunk[b]+down.x*drift,loose)+flutter-h*thrash*v*.122-h*.09*shredded-h*shock*v*.227*right
          const y=mix(mix(taut[b+1],gust[b+1],pulse),sunk[b+1]+down.y*drift,loose)+v**6*(.63*ripple+.14*sin(u*8-3*clothTime+k))
          const z=mix(mix(taut[b+2],gust[b+2],pulse),sunk[b+2]+down.z*drift,loose)
          const suction=fail*v*ease(strike+.39,strike+1.33,t)
          const crease=.21*sin(11.2*q+3.17*v+1.94*k)+.066*sin(31*u+phase*.296)
          const drag=suction*h*(.201+.23*v+.216*right+.15*crease)
          const weight=fail*v*(.46+.24*cos(k+u*3.+2.68)*sw)
          const foldBack=soaked*ease(.23,.78,u+.159*sin(k+j+u*7))*v
          const wrap=.331+.169*cos(q*8.66+phase*.193)
          a.setXYZ(r,(x+drag*down.x+.227*h*crease*suction)*(1.-.817*foldBack)-.46*foldBack*cos(5.65*v),
            y+shredded*h*.123-.119*h*v*shock*side+.157*h*release*v+drag*down.y+.069*h*weight*cos(9*u+3*v)+h*wrap*foldBack,
            (z-v*v*fail*h*(.229+.12*sin(t*2.77+k))+.26*h*thrash*sw*side-h*v*release*.342)*(1.-.84*weight)+drag*down.z)
        }
      }
      a.needsUpdate=true;ga.computeVertexNormals()
    }
    for(let {o,w,h} of pennants){
      let ga=o.geometry,a=ga.attributes.position
      for(let k=0;k<a.count;k++){
        let u=k%33/32,v=Math.floor(k/33)/8
        let wet=ease(20.,24.7,t)
        a.setXYZ(k,-w*u*(1.-.57*wet),-h*v+.59*u*sin(6*u-4*clothTime)+u*.26+.25*sin(13*u+v-8*clothTime)*u-u*wet*w*.744,(.18+u)*(.67*sin(11*u-6*clothTime+v)+.23*sin(20*u-9*clothTime+v*2))+u*1.35)
      }
      a.needsUpdate=true;ga.computeVertexNormals()
    }
    helm.rotation.x=.235*sin(t*1.78)+.151*cos(2.85*t)
    for(let f of crewTicks)f(t,helm.rotation.x)
    asset.mats.glass.emissiveIntensity=(1-dark)*(1.14+sin(t*12)*.079); wick.emissiveIntensity=4.23*(1-dark)
    lamps.forEach((l,i)=>l.intensity=l.userData.power*.235*(1-dark)*(.95+.092*sin(t*13+i)+.084*cos(t*21+3*i)))
    lanterns.forEach((o,i)=>o.material.opacity=(1-dark)*(.208+.036*sin(i+t*9)))
  }
  return state
}
