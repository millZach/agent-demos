import {loadVessel} from './atelier.js'
import {T,V,PI,ease,sin,cos,clamp} from './kit.js'
import {buildShip} from './ship.js'
import {storm} from './storm.js'
import {deep} from './deep.js'
import {particles} from './particles.js'
import {lens} from './lens.js'
import {frame} from './director.js'
export async function create(canvas){
  const engine=new T.WebGLRenderer({canvas,alpha:false,antialias:false,powerPreference:'high-performance',preserveDrawingBuffer:true})
  const scene=new T.Scene(),cam=new T.PerspectiveCamera(35,16/9,.12,540)
  scene.background=new T.Color(.001,.028,.043)
  const loader=new T.TextureLoader()
  const [oak,linen,noise,caustic,ripple,dome]=await Promise.all(['./oak.jpg','./linen.jpg','./ocean.png','./caustic.jpg','./ripples.jpg','./sky.jpg'].map(path=>loader.loadAsync(new URL(path,import.meta.url).href)))
  for(let tex of [oak,linen,noise,caustic,ripple,dome]){
    tex.wrapS=tex.wrapT=T.RepeatWrapping
    if(tex===oak||tex===linen){tex.colorSpace=T.SRGBColorSpace;tex.anisotropy=8}
  }
  const U={domeTex:{value:dome},rippleTex:{value:ripple},noiseTex:{value:noise},shafts:{value:caustic},time:{value:0},sea:{value:1},night:{value:0},lightning:{value:0},blow:{value:0}}
  const asset=await loadVessel({oak,linen,noise})
  const ship=buildShip(scene,{oak,linen,noise},asset),weather=storm(scene,U),fx=particles(scene,U),under=deep(scene,U,oak,asset)
  const sky=new T.HemisphereLight(0xa9cdee,0x384657,1.14)
  const key=new T.DirectionalLight(0xc4e5ff,2.5),fill=new T.DirectionalLight(0x91b5e3,.53)
  scene.add(sky,key,fill,key.target)
  fill.position.set(27,24,35)
  key.position.set(-18,46,-42)
  key.castShadow=true
  engine.shadowMap.enabled=true;engine.shadowMap.type=T.PCFShadowMap
  key.shadow.mapSize.set(2048,2048)
  Object.assign(key.shadow.camera,{left:-34,right:34,top:34,bottom:-34,near:4,far:128})
  key.shadow.camera.updateProjectionMatrix();key.shadow.bias=-.00038;key.shadow.normalBias=.04;key.shadow.radius=2
  const screen=lens(engine,U,cam)
  function resize(w,h,aa=0){
    cam.aspect=w/h;engine.setSize(w,h,false);screen.resize(w,h,aa)
  }
  function draw(t){
    let submerged=t>=20.76
    U.night.value=+submerged;U.time.value=t;U.sea.value=1-U.night.value
    U.blow.value=ease(19.93,20.68,t)*(1-ease(20.8,21.77,t))
    ship.pose(t);under(t);frame(cam,ship,t);weather(t);fx(t,ship.stern.position.y,canvas.height)
    const fl=U.lightning.value
    key.position.y=submerged?21:46;key.target.position.y=submerged?-29:5
    key.color.setHex(submerged?0x8bddf3:0xc4e5ff);key.intensity=submerged?3.79:2.13+fl*5.1
    sky.color.setHex(submerged?0x6bc6d7:0xa9cdee);sky.intensity=submerged?.92:.835+fl*1.71
    fill.position.set(submerged?3:27,submerged?17:24,submerged?24:35)
    fill.color.setHex(submerged?0x82c0df:0x91b5e3)
    fill.intensity=submerged?2.47:(t>5.8&&t<14?1.033:.487)+fl*1.28
    screen.draw(scene)
  }
  return {engine,scene,cam,draw,resize}
}
