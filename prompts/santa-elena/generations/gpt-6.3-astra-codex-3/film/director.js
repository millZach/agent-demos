import {T,V,mix,ease,cos,sin,exp,PI,max,abs} from './kit.js'
const blend=(a,b,u)=>V(...a).lerp(V(...b),u)
export function frame(cam,ship,t){
  let eye,at,fov,bank=0,local=false
  if(t<5.84){
    let f=t/5.84
    eye=blend([55,11.08,49],[32,7.53,55],f);at=blend([1.54,12.5,0],[2.1,12.72,0],f)
    eye.y+=sin(t*1.23)*1.33
    fov=mix(31.3,34.1,f);bank=.019*sin(t*1.63)
  }else if(t<10.15){
    local=true
    let f=(t-5.84)/4.31
    eye=blend([3.61,6.321,4.74],[1.172,5.161,4.089],f)
    at=blend([-3.46,5.79,1.27],[-2.596,5.386,1.58],f)
    fov=mix(41.98,32.57,f);bank=-.086+.055*sin(t*1.42)
  }else if(t<14.03){
    local=true
    let f=(t-10.15)/3.88
    eye=blend([-14.67,9.3,1.61],[-12.86,9.27,1.64],f)
    at=blend([-9.31,9.04,-.91],[1.1,12.93,-12],ease(0,1,f))
    fov=63.5;bank=-.03
  }else if(t<18.57){
    let f=(t-14.03)/4.54
    eye=blend([-18.6,5.4,82],[-2.4,5.26,64.7],f)
    eye.y+=1.01*sin(2.62*t)
    at=blend([6.4,12.31,0],[3.26,13.73,0],f);fov=35.85
    bank=.031*cos(1.3*t)
  }else if(t<20.76){
    let f=(t-18.57)/2.19
    eye=blend([-17.61,13.56,48.72],[-28.31,10.53,37.37],f)
    at=blend([1.4,11.31,.16],[1.67,7.19,-.1],f);fov=44.81;bank=.027+.078*f
  }else if(t<26.05){
    let f=(t-20.76)/5.29
    eye=blend([17.5,-14.6,17.6],[-5.8,-11.7,28.3],f)
    at=blend([6,1.25,0],[0,-13.24,1],f)
    fov=59;bank=.115*(1-f)
  }else if(t<30.86){
    let f=(t-26.05)/4.81
    eye=blend([32.8,-32.83,22.83],[12,-33.81,25.5],f)
    at=blend([7,-17.95,0],[8,-29.13,2],f)
    fov=54;bank=-.055*(1-f)
  }else if(t<36.54){
    let f=(t-30.86)/5.68
    eye=blend([-38,-33.6,6],[-26,-33,18.6],f)
    at=blend([-15,-26,0],[-12,-27.83,0],f);fov=52
    let hit=max(0,t-32.3)
    bank=.033*exp(-2*hit)*sin(hit*15)
  }else{
    let f=(t-36.54)/8.46
    eye=blend([-23.96,-25.26,23.74],[2.71,-6.34,58.49],f)
    at=blend([-11.2,-28.57,1.11],[.42,-30.42,0],f)
    fov=39.24+f*1.6;bank=.039*(1-f)
  }
  if(local){ship.stern.updateMatrixWorld();eye.applyMatrix4(ship.stern.matrixWorld);at.applyMatrix4(ship.stern.matrixWorld)}
  let h=t-19.54,shake=.35*exp(-h*h*2.71)+(local?.023:.007)
  eye.x+=shake*sin(t*19.7);eye.y+=shake*cos(t*28.6);eye.z+=shake*cos(t*12.9)
  cam.position.copy(eye);cam.fov=fov;cam.updateProjectionMatrix();cam.up.set(0,1,0)
  cam.lookAt(at);cam.rotateZ(bank+shake*.014*sin(t*24.8))
  cam.updateMatrixWorld()
}
