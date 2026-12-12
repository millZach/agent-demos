import * as T from './vendor/three.module.js'
export { T }
export const V=(x=0,y=0,z=0)=>new T.Vector3(x,y,z)
export const {sin,cos,abs,pow,sqrt,PI,max,min,exp,atan2}=Math, tau=PI*2
export const clamp=(x,a=0,b=1)=>min(b,max(a,x)), mix=(a,b,t)=>a+(b-a)*t
export function ease(a,b,x){const f=clamp((x-a)/(b-a));return f*f*(3-2*f)}
export function rng(seed=12345){return ()=>{ seed=(Math.imul(1664525,seed)+1013904223)>>>0; return seed/4294967296 }}
export const mat=(color,opts={})=>new T.MeshStandardMaterial({color,roughness:.76,side:T.DoubleSide,...opts})
export function attach(p,m,x=0,y=0,z=0){p.add(m); m.position.set(x,y,z);return m}
export const group=(p,...xyz)=>attach(p,new T.Group(),...xyz)
export function mesh(p,g,m,...xyz){let o=attach(p,new T.Mesh(g,m),...xyz);o.receiveShadow=o.castShadow=true;return o}
const cube=new T.BoxGeometry(), sphere=new T.SphereGeometry(1,12,9), up=V(0,1)
export function box(p,m,x,y,z,w,h,d){let o=mesh(p,cube,m,x,y,z);o.scale.set(w,h,d);return o}
export function ball(p,m,x,y,z,w,h=w,d=w){let o=mesh(p,sphere,m,x,y,z);o.scale.set(w,h,d);return o}
export function pole(p,m,a,b,r,r2=r,n=8){
  let v=b.clone().sub(a), c=a.clone().lerp(b,.5)
  let o=mesh(p,new T.CylinderGeometry(r2,r,v.length(),n),m,c.x,c.y,c.z)
  o.quaternion.setFromUnitVectors(up,v.normalize());return o
}
export function line(p,m,pts,r=.04,n=5,segs=pts.length*2){
  return mesh(p,new T.TubeGeometry(new T.CatmullRomCurve3(pts),segs,r,n,false),m)
}
export function geom(positions,uv,idx){
  let g=new T.BufferGeometry()
  g.setAttribute('position',new T.Float32BufferAttribute(positions,3))
  g.setAttribute('uv',new T.Float32BufferAttribute(uv,2))
  g.setIndex(idx);g.computeVertexNormals();return g
}
export function surface(n,m,fn,valid=()=>true){
  const pts=[],uv=[],idx=[]
  for(let j=0;j<=m;j++)for(let i=0;i<=n;i++){
    const u=i/n,v=j/m,[x,y,z,s=u,t=v]=fn(u,v,i,j)
    pts.push(x,y,z);uv.push(s,t)
    if(i<n&&j<m&&valid(i,j)){
      const a=i+j*(n+1), b=a+n+1;idx.push(a,a+1,b,a+1,b+1,b)
    }
  }
  return geom(pts,uv,idx)
}
// Merge static details in each moving assembly, preserving UVs and hard normals.
export function bake(root){
  root.updateWorldMatrix(true,true)
  const inv=root.matrixWorld.clone().invert(), batches=new Map()
  root.traverse(o=>{
    if(!o.isMesh)return
    if(!batches.has(o.material))batches.set(o.material,[])
    batches.get(o.material).push(o)
  })
  root.clear()
  for(let [m,parts] of batches){
    let count=0, ni=0
    for(let {geometry:g} of parts){count+=g.attributes.position.count;ni+=g.index?g.index.count:g.attributes.position.count}
    let pos=new Float32Array(count*3),norm=new Float32Array(count*3),uv=new Float32Array(count*2),idx=new Uint32Array(ni)
    let ix=0,at=0
    for(let o of parts){
      let g=o.geometry.clone().applyMatrix4(new T.Matrix4().multiplyMatrices(inv,o.matrixWorld))
      let a=g.attributes; pos.set(a.position.array,at*3);norm.set(a.normal.array,at*3);if(a.uv)uv.set(a.uv.array,at*2)
      if(g.index){for(let i of g.index.array) idx[ix++]=at+i}
      else{for(let k=0;k<a.position.count;k++)idx[ix++]=at+k}
      at+=a.position.count;g.dispose()
    }
    let g=new T.BufferGeometry()
    for(let [key,arr,d] of [['position',pos,3],['normal',norm,3],['uv',uv,2]])g.setAttribute(key,new T.BufferAttribute(arr,d))
    g.setIndex(new T.BufferAttribute(idx,1));mesh(root,g,m)
  }
  return root
}
export function canvas(w,h,draw,srgb=true){
  let c=document.createElement('canvas');c.width=w;c.height=h;draw(c.getContext('2d'),w,h)
  let t=new T.CanvasTexture(c);t.wrapS=t.wrapT=T.RepeatWrapping;t.anisotropy=8
  if(srgb)t.colorSpace=T.SRGBColorSpace;return t
}
export function glowMap(){
  return canvas(128,128,c=>{let g=c.createRadialGradient(64,64,0,64,64,64)
    for(let [n,a] of [[0,1],[.055,.86],[.18,.32],[.4,.105],[.75,.025],[1,0]])g.addColorStop(n,'rgba(255,255,255,'+a+')')
    c.fillStyle=g;c.fillRect(0,0,128,128)
  },false)
}
