import {T,V,PI,tau,max,abs,ease,mix,clamp,sin,cos,pow,mat,rng,mesh,pole,group,box,surface,bake} from './kit.js'

function sandyBottom(x,z){
  return -36.72+.27*sin(x*.21+z*.16)+.23*sin(x*.49-z*.29)+.12*cos(z*.82-x*.25)+ease(15,45,abs(z))*(1.61+1.3*sin(x*.26+z*.21))+.05*sin(z*4+x*.96+sin(x*.65))
}
// The fish share a curved spine. The tail moves farther than the head.
function makeFish(asset,shark){
  const g=asset.add(new T.Group(),shark?'shark':'shoal')
  // Keep reusable rest coordinates for deterministic deformation at arbitrary times.
  for(let o of g.children){o.userData.rest=o.geometry.attributes.position.array.slice();o.geometry.deleteAttribute('normal')}
  return g
}
function swim(g,t,wave){
  for(let o of g.children){
    let a=o.geometry.attributes.position,rest=o.userData.rest
    for(let i=0;i<a.count;i++){
      let x=rest[i*3]
      a.setZ(i,rest[i*3+2]+(.009+.234*max(0.,.34-x)**1.57)*wave*sin(4.6*x+t))
    }
    a.needsUpdate=true;o.geometry.computeVertexNormals()
  }
}
export function deep(scene,U,oak,asset){
  let root=group(scene),bed=group(root),r=rng(713)
  const sand=mat(0xb2a8a5,{roughness:.94})
  sand.onBeforeCompile=s=>{
    s.uniforms.silt=U.noiseTex;s.uniforms.time=U.time
    s.vertexShader='varying vec3 bedPos;\n'+s.vertexShader.replace('#include <begin_vertex>','#include <begin_vertex>\nbedPos=position;')
    s.fragmentShader='varying vec3 bedPos;uniform sampler2D silt;uniform float time;\n'+s.fragmentShader.replace('#include <color_fragment>',`#include <color_fragment>
      vec2 pt=bedPos.xz;
      vec3 siltRGB=texture2D(silt,pt*.047).rgb;
      float phase=dot(pt,vec2(6.43,2.371))+sin(1.64*pt.y+.64*pt.x)+4.*siltRGB.r;
      float band=.5+.5*sin(phase+.54*sin(phase));
      float coarse=texture2D(silt,pt*.28).g,grain=texture2D(silt,pt*1.6).g;
      diffuseColor.rgb*=.353+.18*band+.366*siltRGB.r+.185*coarse+.239*grain;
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
  let rockGeo=new T.DodecahedronGeometry(1,1)
  let a=rockGeo.attributes.position
  for(let i=0;i<a.count;i++){
    const x=a.getX(i),y=a.getY(i),z=a.getZ(i),noise=1+.17*sin(x*4+y)*sin(z*4-y*2)+.13*cos(y*4+z*7)
    a.setXYZ(i,x*noise,y*noise,z*noise)
  }
  rockGeo.computeVertexNormals()
  for(let i=0;i<1580;i++){
    let x=r()*101-50,z=r()*85-42,y=sandyBottom(x,z)
    let w=.052+pow(r(),3.97)*(abs(z)<16?.743:1.31)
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
  let plank=mat(0xaf946e,{map:oak}),splinter=mat(0x956846,{map:oak}),tar=mat(0x312b25)
  let cargo=[]
  for(let i=0;i<111;i++){
    let x=(r()-.5)*49,z=(r()-.5)*35
    if(i%4===0)x*=.36
    const g=group(root)
    let rad=.092,shape=i%13
    if(shape===0){
      rad=.56
      asset.add(g,'crate')
    }else if(shape===1){
      rad=.43
      asset.add(g,'barrel').rotation.z=PI/2
    }else{
      let l=.36+r()**2*4.94
      box(g,i%3?splinter:plank,0,0,0,l,.072+r()*.111,.12+.22*r())
      if(i%5===0)pole(g,tar,V(-.5*l,0),V(.4*l,.26,.08),.056,.025)
    }
    if(shape>1)bake(g)
    cargo.push({g,x,z,rx:r()*PI,ry:r()*tau,rz:r()*PI,k:r(),rad})
  }
  let shark=makeFish(asset,true);root.add(shark)
  let fish=makeFish(asset,false)
  let schools=[]
  for(let [n,offset] of [[46,0],[62,1]]){
    let pieces=fish.children.map(o=>{
      let ins=new T.InstancedMesh(o.geometry,o.material,n);root.add(ins);ins.frustumCulled=false;return ins
    })
    let pts=Array.from({length:n},()=>[r()*15-7,(r()-.5)*5,(r()-.5)*6,r()*.237+.263,r()*6])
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
    shark.position.set(-f*5.87,-24.54+.68*sin(f*.96),18.74+sin(f*.6)*1.67)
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
