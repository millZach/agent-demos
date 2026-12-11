import {T,V,PI,tau,max,min,abs,ease,mix,clamp,sin,cos,pow,exp,mat,rng,mesh,pole,group,box,line,surface,ball,bake} from './kit.js'

function sandyBottom(x,z){
  return -36.72+.27*sin(x*.21+z*.16)+.23*sin(x*.49-z*.29)+.12*cos(z*.82-x*.25)+ease(15,45,abs(z))*(1.61+1.3*sin(x*.26+z*.21))+.05*sin(z*4+x*.96+sin(x*.65))
}
// The fish share a curved spine. The tail moves farther than the head.
function makeFish(shark){
  let g=new T.Group()
  let dark=mat(shark?0x657988:0x396067,{roughness:.43}),white=mat(shark?0xd5ccae:0xbac8bd),eye=mat(0x0f191a),fin=mat(shark?0x556873:0x73969a)
  let coords=shark?[[1,0],[.951,.064],[.807,.112],[.563,.156],[.31,.183],[.07,.168],[-.23,.128],[-.52,.072],[-.73,.043],[-.84,.025]]:[[1,0],[.74,.114],[.56,.185],[.23,.223],[0,.218],[-.3,.17],[-.71,.056],[-.79,.04]]
  for(let top of [0,1]){
    mesh(g,surface(coords.length-1,14,(u,v,i)=>{
      let [x,r]=coords[i],a=top?mix(-.27,PI+.27,v):mix(PI+.27,tau-.27,v)
      return [x,sin(a)*r+(shark?-.038*x:0),cos(a)*r*(shark?.86:.53)]
    }),top?dark:white)
  }
  function finMesh(arr,m=fin){
    let pos=arr.flat(),faces=[]
    for(let j=2;j<arr.length;j++)faces.push(0,j-1,j)
    let geo=new T.BufferGeometry()
    geo.setAttribute('position',new T.Float32BufferAttribute(pos,3));geo.setIndex(faces);geo.computeVertexNormals();mesh(g,geo,m)
  }
  finMesh([[.29,.135,0],[.081,shark?.437:.294,0],[.054,.36,0],[.015,.23,0],[-.13,.118,0]])
  finMesh([[-.53,.054,0],[-.659,.136,0],[-.668,.071,0],[-.69,.045,0]])
  finMesh([[-.72,0,0],[-.82,.132,0],[-1.117,shark?.398:.22,0],[-1.027,.226,0],[-.901,.017,0],[-1.035,-.213,0],[-.86,-.115,0]])
  for(let s of [-1,1]){
    finMesh([[.45,-.08,s*.086],[.28,-.11,s*.27],[-.11,-.19,s*(shark?.64:.3)],[.038,-.123,s*.248],[.049,-.061,s*.083]])
    finMesh([[-.2,-.058,.044*s],[-.43,-.154,.21*s],[-.35,-.046,.036*s]])
    ball(g,eye,.798,.004,.094*s,.016)
    if(shark){
      for(let i=0;i<5;i++){
        let x=.477+i*.035
        line(g,eye,[V(x,-.098,.112*s),V(x-.012,-.033,.137*s),V(x,.013,.132*s)],.004,4)
      }
      line(g,eye,[V(.953,-.079,.04*s),V(.853,-.118,.067*s),V(.755,-.106,.092*s)],.006)
    }
  }
  bake(g)
  // Keep reusable rest coordinates for deterministic deformation at arbitrary times.
  for(let o of g.children)o.userData.rest=o.geometry.attributes.position.array.slice()
  return g
}
function swim(g,t,wave){
  for(let o of g.children){
    let a=o.geometry.attributes.position,rest=o.userData.rest
    for(let i=0;i<a.count;i++){
      let x=rest[i*3]
      a.setZ(i,rest[i*3+2]+(.012+.306*max(0.,.34-x)**1.6)*wave*sin(4.6*x+t))
    }
    a.needsUpdate=true
  }
}
export function deep(scene,U,oak){
  let root=group(scene),bed=group(root),r=rng(713)
  const sand=mat(0xd7cba6,{roughness:.94})
  sand.onBeforeCompile=s=>{
    s.uniforms.silt=U.noiseTex;s.uniforms.time=U.time
    s.vertexShader='varying vec3 bedPos;\n'+s.vertexShader.replace('#include <begin_vertex>','#include <begin_vertex>\nbedPos=position;')
    s.fragmentShader='varying vec3 bedPos;uniform sampler2D silt;uniform float time;\n'+s.fragmentShader.replace('#include <color_fragment>',`#include <color_fragment>
      vec2 pt=bedPos.xz;
      vec3 siltRGB=texture2D(silt,pt*.047).rgb;
      float phase=dot(pt,vec2(6.43,2.371))+sin(1.64*pt.y+.64*pt.x)+4.*siltRGB.r;
      float band=.5+.5*sin(phase+.54*sin(phase));
      float coarse=texture2D(silt,pt*.28).g,grain=texture2D(silt,pt*1.6).g;
      diffuseColor.rgb*=.48+.22*band+.376*siltRGB.r+.22*coarse+.31*grain;
      float aft=1.-smoothstep(-1.,2.,pt.x);
      float dz=pt.y-mix(4.48,-3.84,aft)+.181*(abs(pt.x)-4.55);
      float dx=max(0.,abs(pt.x-mix(14.54,-13.21,aft))-8.16);
      float settled=smoothstep(27.85+aft*2.5,30.04+aft*2.5,time);
      float contact=exp(-.053*dz*dz-.092*dx*dx);
      diffuseColor.rgb*=1.-settled*min(.94,1.15*contact);
    `)
  }
  let floor=mesh(root,surface(263,237,(u,v)=>{
    let x=(u-.5)*2,z=(v-.5)*2
    x=x*39+x**7*68;z=z*29+z**7*76
    return [x,sandyBottom(x,z),z]
  }),sand);floor.castShadow=false
  let rocks=[0x413e38,0x79756a,0x4e6153,0x958a69].map(c=>mat(c,{roughness:.91}))
  let rockGeo=new T.DodecahedronGeometry(1,0)
  for(let i=0;i<1580;i++){
    let x=r()*101-50,z=r()*85-42,y=sandyBottom(x,z)
    let w=.052+pow(r(),3.97)*(abs(z)<16?.85:1.48)
    let o=mesh(bed,rockGeo,rocks[i%4],x,y-w*.13,z);o.scale.set(w*(.8+r()),w*(.36+r()*.66),w*.9);o.rotation.set(r()*.4,r()*6,r()*.67)
  }
  let greens=[0x405a22,0x686429,0x3a5a37].map(c=>mat(c))
  for(let j=0;j<159;j++){
    let x=r()*89-44,z=r()*58-29
    for(let i=0;i<11;i++){
      let xx=x+r()-.5,zz=z+r()-.5,y=sandyBottom(xx,zz),a=r()*6.28,k=.21+r()*.97
      mesh(bed,surface(1,6,(u,v)=>{
        let q=(u-.5)*(1.-v)*.148
        return [xx+sin(a)*q+v*k*.42+.09*sin(4*v+a),y+v*k,zz+cos(a)*q+v*.23*cos(a)]
      }),greens[i%3])
    }
  }
  bake(bed)
  let plank=mat(0xaf946e,{map:oak}),tar=mat(0x2d2621),splinter=mat(0x956846,{map:oak}),iron=mat(0x1e2224)
  let cargo=[]
  for(let i=0;i<111;i++){
    let x=(r()-.5)*49,z=(r()-.5)*35
    if(i%4===0)x*=.36
    const g=group(root)
    let rad=.092,shape=i%13
    if(shape===0){
      rad=.56
      box(g,plank,0,0,0,.98,.95,.98)
      for(let q of [-1,1]){
        for(let w of [-1,1]){
          box(g,tar,0,.42*q,.49*w,1.05,.096,.067)
          box(g,tar,.474*w,0,.49*q,.09,1.01,.078)
          box(g,tar,.49*w,.42*q,0,.07,.093,1.05)
        }
        box(g,splinter,0,0,q*.51,.094,1.24,.05).rotation.z=.78
        box(g,splinter,q*.51,0,0,.05,1.24,.094).rotation.x=-.78
      }
    }else if(shape===1){
      rad=.43
      pole(g,plank,V(-.58,0),V(.58,0),.391,.38,12)
      for(let q of [-.475,-.33,.33,.475])pole(g,iron,V(q,0),V(q+.05,0),.402,.396,12)
    }else{
      let l=.36+r()**2*4.94
      box(g,i%3?splinter:plank,0,0,0,l,.072+r()*.111,.12+.22*r())
      if(i%5===0)pole(g,tar,V(-.5*l,0),V(.4*l,.26,.08),.056,.025)
    }
    bake(g)
    cargo.push({g,x,z,rx:r()*PI,ry:r()*tau,rz:r()*PI,k:r(),rad})
  }
  let shark=makeFish(true);root.add(shark)
  let fish=makeFish(false)
  let schools=[]
  for(let [n,offset] of [[46,0],[62,1]]){
    let pieces=fish.children.map(o=>{
      let ins=new T.InstancedMesh(o.geometry,o.material,n);root.add(ins);ins.frustumCulled=false;return ins
    })
    let pts=Array.from({length:n},()=>[r()*15-7,(r()-.5)*5,(r()-.5)*6,r()*.237+.218,r()*6])
    schools.push({pieces,pts,offset})
  }
  const temp=new T.Object3D()
  return t=>{
    root.visible=t>=20.76
    if(!root.visible)return
    for(let {g,x,z,rx,ry,rz,k,rad} of cargo){
      let u=clamp((t-20.43-k*2.3)/(9.6+6.9*k)), a=u*(.43+.57*u)
      let floorY=sandyBottom(x,z)
      g.position.set(x*(.24+.76*u)+1.37*sin(k*30+t)*(1-u),mix(-.68-k*2,floorY+rad,a),z*u+sin(k*17.+t*.82)*(1-u)*2.7)
      g.rotation.set((rx+u*5.73)*(1-u)+.045,ry+u*3.56,(rz+u*7)*(1-u)+.071)
    }
    let f=t-39.81
    shark.scale.setScalar(2.85)
    shark.position.set(-f*5.57,-23.78+.68*sin(f*.96),20.18+sin(f*.6)*1.87)
    shark.rotation.set(.076*sin(f*1.11),PI+.14*cos(f*.6),.043*cos(f*1.3));shark.visible=t>32
    swim(shark,t*3.56,.77);swim(fish,t*8.3,1.18)
    for(let {pieces,pts,offset} of schools){
      let delta=t-(offset?43.5:29.75)
      for(let j=0;j<pts.length;j++){
        let [x,y,z,k,q]=pts[j],h=sin(1.1*t+q)
        temp.position.set(x+delta*(offset?3.76:-3.41),y+(offset?-19.2:-29.26)+h*.44+.84*sin(t*.93+x*.22),z+(offset?15.74:12)+1.43*sin(t*.75+x*.28))
        temp.scale.setScalar(k);temp.rotation.set(0,(offset?0:PI)+.23*cos(.75*t+x*.28)+.11*h,.18*cos(t+q))
        temp.updateMatrix()
        for(let obj of pieces)obj.setMatrixAt(j,temp.matrix)
      }
      for(let obj of pieces)obj.instanceMatrix.needsUpdate=true
    }
  }
}
