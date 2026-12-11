import {T,V,mix,ease,cos,sin,exp,PI,max,abs} from './kit.js'
const blend=(a,b,u)=>V(...a).lerp(V(...b),u)
export function frame(cam,ship,t){
  let eye,at,fov,bank=0,local=false
  if(t<5.84){
    let f=t/5.84
    eye=blend([50,7.88,64],[15,6.13,57],f);at=blend([-.2,13.83,0],[2,13.67,0],f)
    eye.y+=sin(t*1.23)*1.33
    fov=mix(31,36.3,f);bank=.019*sin(t*1.63)
  }else if(t<10.15){
    local=true
    let f=(t-5.84)/4.31
    eye=blend([3.34,5.36,3.77],[-.58,5.94,4.56],f)
    at=blend([-5,6.27,1.1],[-6.86,5.83,1.16],f)
    fov=58;bank=-.059+.046*sin(t*2)
  }else if(t<14.03){
    local=true
    let f=(t-10.15)/3.88
    eye=blend([-15.68,9.18,2.49],[-13.18,9.47,2.36],f)
    at=blend([-9.31,9.04,-.91],[1.1,12.93,-12],ease(0,1,f))
    fov=63.5;bank=-.03
  }else if(t<18.57){
    let f=(t-14.03)/4.54
    eye=blend([-16,6.73,73],[9,6.25,58.7],f)
    eye.y+=1.01*sin(2.62*t)
    at=blend([5,12.64,0],[1.86,14.82,0],f);fov=35.85
    bank=.031*cos(1.3*t)
  }else if(t<20.76){
    let f=(t-18.57)/2.19
    eye=blend([-33.8,24.5,41.1],[-19.36,16.46,29.8],f)
    at=blend([1.37,11,0],[-.5,8,0],f);fov=46.37;bank=-.12*f
  }else if(t<26.05){
    let f=(t-20.76)/5.29
    eye=blend([17.5,-14.6,17.6],[-4,-20.4,31],f)
    at=blend([6,1.25,0],[0,-10.72,0],f)
    fov=59;bank=.115*(1-f)
  }else if(t<30.86){
    let f=(t-26.05)/4.81
    eye=blend([31,-33.33,25],[12,-34.3,27],f)
    at=blend([7,-20.76,0],[8,-29.13,2],f)
    fov=54;bank=-.055*(1-f)
  }else if(t<36.54){
    let f=(t-30.86)/5.68
    eye=blend([-38,-33.6,6],[-26,-33,18.6],f)
    at=blend([-15,-26,0],[-12,-27.83,0],f);fov=52
    let hit=max(0,t-32.3)
    bank=.033*exp(-2*hit)*sin(hit*15)
  }else{
    let f=(t-36.54)/8.46
    eye=blend([-10,-23.56,30.6],[1.4,-5.23,57.5],f)
    at=blend([-4.06,-28.28,1.23],[.42,-30.42,0],f)
    fov=39.24+f*1.6;bank=.039*(1-f)
  }
  if(local){ship.stern.updateMatrixWorld();eye.applyMatrix4(ship.stern.matrixWorld);at.applyMatrix4(ship.stern.matrixWorld)}
  let h=t-19.54,shake=.35*exp(-h*h*2.71)+(local?.023:.007)
  eye.x+=shake*sin(t*19.7);eye.y+=shake*cos(t*28.6);eye.z+=shake*cos(t*12.9)
  cam.position.copy(eye);cam.fov=fov;cam.updateProjectionMatrix();cam.up.set(0,1,0)
  cam.lookAt(at);cam.rotateZ(bank+shake*.014*sin(t*24.8))
  cam.updateMatrixWorld()
}
