import {T,V,group,mesh,line,PI,sin,cos,ease,max,sqrt,canvas} from './kit.js'
export function hands(stern,asset,{rope,pale,deck}){
  const ticks=[],axis=V(0,1)
  const blot=canvas(128,128,c=>{
    let g=c.createRadialGradient(64,64,6,64,64,64);g.addColorStop(0,'#000');g.addColorStop(.46,'#0009');g.addColorStop(1,'#0000')
    c.fillStyle=g;c.fillRect(0,0,128,128)
  })
  function shade(p,x,z,w,d,y,opacity){
    const material=new T.MeshBasicMaterial({color:0x0a0301,map:blot,transparent:true,opacity,depthWrite:false})
    let o=mesh(p,new T.PlaneGeometry(w,d),material,x,y,z)
    o.rotation.x=-PI/2;o.castShadow=false
  }
  const looks=[
    [0x4e6274,0xc19370,0x534030,0x161f26,0x7b2420],
    [0xc4a27a,0x9d5432,0x211a16,0x2d3439,0x434b63],
    [0x6a8194,0xd49367,0x3d2112,0x713226,0x532223],
    [0xe5dabe,0xb26f46,0x21120c,0x35383a,0x983726],
    [0xebe8db,0xbd875e,0x533322,0x38211a,0x183541],
    [0xa13829,0xcb8c6b,0x40261d,0x222e39,0x292d3f],
  ]
  function pose(o,start,end,len){
    let dir=end.clone().sub(start)
    o.position.copy(start);o.scale.y=dir.length()/len;o.quaternion.setFromUnitVectors(axis,dir.normalize())
  }
  const cy=x=>5.348+(x+3.6)*.023
  const centre=2.17
  function person(x,z,id){
    const [cloth,skin,hair,coat,sash]=looks[id]
    let m={cloth,skin,hair,coat,sash,brow:hair,lip:0x8e4937,hose:id%2?0x343640:0x604335}
    let captain=id===0,h=captain?7.4:deck(x)
    let root=group(stern,x,h,z),body=asset.add(root,'body',m)
    if([0,1,3].includes(id))asset.add(body,'vest',m)
    let head=asset.add(body,'head',m);head.position.set(.028,.679,0)
    if(id!==3&&id!==5)asset.add(head,[0,2].includes(id)?'hat':'scarf',m)
    if([0,1,4,5].includes(id))asset.add(head,'moustache',m)
    if([0,1,4].includes(id))asset.add(head,'beard',m)
    head.scale.set(id===5?1.056:.99,id===4?1.03:.98,id===1?1.07:1)
    let sides=[]
    shade(root,.01,0,1.52,.91,.023,.54)
    for(let s of [-1,1]){
      const foot=asset.add(root,'foot',m),calf=asset.add(root,'calf',m),thigh=asset.add(root,'thigh',m)
      let lead=id===5||id%2===0?-1:1
      let fx=captain?s*.13:-.007+lead*s*(.284+.039*cos(id*2)),fz=s*(captain?.284:.201+.029*cos(id*1.8))
      foot.scale.set(.877,.964,.864);foot.position.set(fx,.095+(captain?0:deck(x+fx)-h),fz);foot.rotation.y=-s*.21
      shade(root,fx+.041,fz,.52,.256,foot.position.y-.08,.96)
      let upper=asset.add(root,'upper',m),lower=asset.add(root,'lower',m),grip=asset.add(root,'grip',m)
      if(s<0)grip.scale.z=-1
      sides.push((t,heave,spin)=>{
        let hip=V(0,-.025,.104*s).applyQuaternion(body.quaternion).add(body.position)
        let kn=hip.clone().lerp(foot.position,.51),leg=foot.position.clone().sub(hip)
        let flex=sqrt(max(.001,.402**2-leg.lengthSq()*.25))
        let bendDir=V(1,0,s*(.32+.18*sin(id+t*.63)))
        leg.normalize()
        kn.addScaledVector(bendDir.addScaledVector(leg,-leg.dot(bendDir)).normalize(),flex)
        pose(thigh,hip,kn,.409);pose(calf,kn,foot.position,.412)
        let a=V(.028+.058*heave,.424+.022*heave+.024*s*sin(2.6*t+id),.176*s).applyQuaternion(body.quaternion).add(body.position),p
        if(captain){
          let angle=s*PI/5+spin
          p=V(-11.507-x,1.002+.889*cos(angle),.889*sin(angle)-z)
          grip.rotation.set(angle,0,1.57,'XYZ')
        }else{
          const X=.383-s*.172-.253*heave+.016*cos(id)
          p=V(X,cy(x+X)-h,centre-z)
          grip.rotation.set(s*.32,0,.039)
        }
        const wrist=V(-.025,.026,.041*s).applyQuaternion(grip.quaternion).add(p)
        const b=a.clone().lerp(wrist,.508)
        let arm=wrist.clone().sub(a),bend=sqrt(max(.0004,.335**2-arm.lengthSq()*.25))
        arm.normalize()
        let dir=V(-.37,-.97,s*(.67+.25*cos(id*2.43+t)))
        b.addScaledVector(dir.addScaledVector(arm,-arm.dot(dir)).normalize(),bend)
        pose(upper,a,b,.335);pose(lower,b,wrist,.344);grip.position.copy(p)
      })
    }
    ticks.push((t,spin)=>{
      root.visible=t<20.3
      if(!root.visible)return
      let pull=.55+.411*sin(t*2.85-id*.133+.32*sin(t*2.61)+.27*sin(id+t*3.5)),y=.843-pull*.096+.022*sin(t*2.2+id*2.75)
      if(captain)y=.822+.043*cos(t*2.7)
      body.position.set(captain?-.093:-.024-.14*pull+.045*sin(id),y,.064*sin(1.98*t+id))
      body.rotation.set(.114*sin(t*1.43+id*.62),captain?.09*cos(t*1.24):-.375-.159*cos(t*2.57+id),captain?-.232+.126*sin(t*2.2):.108+.436*pull+.054*sin(id*2.25))
      head.position.x=.018+.046*pull;head.rotation.y=(captain?.49:.234)*sin(t*1.83+id*2.39)+(captain?0:-.033)+.124*cos(t*3.12+id)+ease(9.2,11.9,t)*.62
      head.rotation.z=-body.rotation.z*.864-(captain?0:.205)+.145*sin(t*2.78+id)+ease(9.2,12.15,t)*.29
      for(let f of sides)f(t,pull,spin)
    })
  }
  person(-11.938,0,0)
  for(let i=1;i<=5;i++)person(-7.22+i*1.27,centre+[-.1,-.27,.25,-.29,.184,-.131][i],i)
  let cable=group(stern)
  line(cable,rope,[V(-8.35,cy(-8.35),centre),V(-1.3,cy(-1.3),centre),V(3.87,cy(3.87),centre)],.029,9,48)
  line(cable,pale,[V(3.87,cy(3.87),centre),V(5.8,8.67,centre-.35),V(10.68,16.62,.6)],.033,9)
  for(let i=0;i<3;i++){
    let pts=[]
    for(let j=0;j<=580;j++){
      let x=-8.51+j*.0218,a=j*.76+i*PI*2/3
      pts.push(V(x,cy(x)+.019*sin(a),centre+.019*cos(a)))
    }
    line(cable,i===1?rope:pale,pts,.014,6,720)
  }
  ticks.push(t=>{cable.visible=t<20.4;cable.position.x=-.154-.146*sin(t*2.85-.71+.32*sin(t*2.61))})
  return ticks
}
