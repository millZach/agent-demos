import {T,V,PI,tau,cos,sin,max,sqrt,mat,group,box,pole,ball,line,surface,bake,mesh,rng,ease,canvas as makeMap} from './kit.js'
// Joint targets live in ship coordinates. Hands stay on the moving wheel or the hauling line.
export function crew(stern,bow,{oak,black,red,brass,rope,pale,iron,deck,quarter,linen}){
  const ticks=[],wool=mat(0x252b34),sash=mat(0x881b16),canvas=mat(0xc4b395),leather=mat(0x362218)
  const rand=rng(304),yaxis=V(0,1),dark=mat(0x241712)
  let spot=makeMap(128,128,c=>{
    let g=c.createRadialGradient(64,64,8,64,64,64);g.addColorStop(0,'#000');g.addColorStop(.53,'#0007');g.addColorStop(1,'#0000')
    c.fillStyle=g;c.fillRect(0,0,128,128)
  })
  function shadow(parent,x,z,w,d,opacity,slope){
    let m=new T.MeshBasicMaterial({color:0x010000,map:spot,transparent:true,depthWrite:false,opacity})
    let o=mesh(parent,new T.PlaneGeometry(w,d),m,x,.022+x*slope,z)
    o.rotation.order='ZXY';o.rotation.z=slope;o.rotation.x=-PI/2;o.castShadow=false;o.renderOrder=1
  }
  function link(o,a,b){
    let v=b.clone().sub(a)
    o.position.copy(a).lerp(b,.5);o.scale.y=v.length()
    o.quaternion.setFromUnitVectors(yaxis,v.normalize())
  }
  function bone(g,m,r,R){return mesh(g,new T.CylinderGeometry(R,r,1,10),m)}
  function man(x,z,id,job){
    let atHelm=job==='helm',h=atHelm?quarter:deck(x), root=group(x<1.5?stern:bow,x,h,z)
    let shirt=mat([0x2b3d4a,0xb99a72,0xb5a997,0x832c1c,0x49545b,0xb19d80][id],{map:linen,bumpMap:linen,bumpScale:.018}),skin=mat(id%2?0x975132:0xbc7652)
    let waist=group(root),head=group(waist,0,.671),body=group(waist)
    // The clothing profile has a tucked waist, gathered cuffs and a turned collar.
    let profile=[[0,.158,.204],[.094,.151,.191],[.153,.17,.238],[.263,.152,.212],[.446,.143,.245],[.515,.137,.207],[.554,.094,.104]]
    mesh(body,surface(24,6,(u,v,i,j)=>{let [y,w,d]=profile[j],r=1+.042*cos(u*tau*11+2*v);return [w*sin(u*tau)*r,y,d*cos(u*tau)*r]}),shirt)
    ball(body,shirt,0,.443,0,.149,.094,.266)
    ball(body,wool,0,.015,0,.17,.13,.212)
    ball(body,id%2?sash:leather,0,.106,0,.169,.072,.213)
    box(body,brass,.166,.108,0,.022,.061,.086)
    ball(body,skin,.008,.574,0,.082,.105,.081)
    ball(body,id%2?canvas:sash,.003,.539,0,.135,.049,.161)
    for(let j of [-1,1])pole(body,canvas,V(.121,.54,j*.105),V(.159,.417,j*.012),.049,.01)
    ball(head,skin,.012,.041,0,.122,.156,.108)
    ball(head,skin,.039,-.025,0,.109,.096,.095)
    ball(head,skin,.144,.025,0,.034,.046,.024)
    for(let j of [-1,1]){
      ball(head,skin,-.012,.024,j*.105,.027,.041,.021)
      ball(head,dark,.123,.048,j*.05,.012,.009,.018)
      ball(head,dark,.12,.073,j*.051,.014,.009,.038)
    }
    let hair=id%3?dark:leather
    ball(head,hair,-.05,.064,0,.126,.168,.127)
    for(let k=0;k<26;k++){
      let a=rand()*4.17-2.08
      ball(head,hair,-.115*cos(a)-.027,-.056+rand()*.148,sin(a)*.103,.045,.064+rand()*.059,.036)
    }
    if(id%2)ball(head,dark,.079,-.069,0,.089,.071,.097)
    if(atHelm){
      pole(head,leather,V(0,.115),V(0,.291),.184,.139,18)
      mesh(head,surface(48,7,(u,v)=>{
        let a=u*tau,r=.157+.165*v,fold=cos(3*a)*.5+.5
        return [cos(a)*r*(1-.28*v*fold),.127+v*v*(fold*.165+.033),sin(a)*r*(1-.28*v*fold)]
      }),leather)
      line(head,pale,Array.from({length:49},(_,j)=>{let a=j*tau/48,f=.5+.5*cos(3*a);return V(.322*cos(a)*(1-.28*f),.16+.165*f,.322*sin(a)*(1-.28*f))}),.009)
      ball(head,hair,-.171,-.126,0,.062,.16,.064)
    }else{
      ball(head,id===2||id===4?wool:sash,-.022,.16,0,.172,.1,.137)
      ball(head,sash,-.179,.099,.026,.061,.048,.042)
      pole(head,sash,V(-.18,.103,.025),V(-.26,-.075,.093),.032,.017)
    }
    bake(head);bake(body)
    let arms=[],slope=atHelm?0:deck(x+.5)-deck(x-.5)
    shadow(root,.18,0,1.64,.96,.62,slope)
    for(let s of [-1,1]){
      let foot=V(s*.235,.082,s*.257)
      shadow(root,foot.x+.06,foot.z,.62,.282,.91,slope)
      ball(root,leather,foot.x+.04,.052+slope*foot.x,foot.z,.195,.078,.091)
      let thigh=bone(root,wool,.114,.093), shin=bone(root,leather,.086,.063), knee=ball(root,wool,0,0,0,.095,.122,.091)
      let shoulder=ball(root,shirt,0,0,0,.117,.117,.115), arm=bone(root,shirt,.099,.091),elbow=ball(root,shirt,0,0,0,.086,.095,.086)
      let sleeve=bone(root,shirt,.091,.072), cuff=ball(root,canvas,0,0,0,.071,.068,.072),lower=bone(root,skin,.069,.045),hand=ball(root,skin,0,0,0,.06,.074,.055)
      arms.push((t,pull,spin)=>{
        let hip=waist.position.clone().add(V(0,0,s*.123)),kn=hip.clone().lerp(foot,.49); kn.x+=.125+.084*pull; kn.z+=s*.043
        knee.position.copy(kn);link(thigh,hip,kn);link(shin,kn,foot)
        let a=V(0,.437,s*.215).applyQuaternion(waist.quaternion).add(waist.position)
        let grip
        if(atHelm){
          let angle=spin+s*1.03
          grip=V(-11.55-x,1.04+.86*cos(angle),.86*sin(angle)-z)
        }else grip=V(.49+s*.19-.225*pull,5.319+.041*(x+4.09+s*.19-.225*pull)-h,-z+1.78)
        let b=a.clone().lerp(grip,.492),bend=sqrt(max(.007,.38**2-a.distanceToSquared(grip)/4))
        b.y-=bend*.87;b.z+=s*bend*.53;b.x-=.066
        let wrist=b.clone().lerp(grip,.35)
        shoulder.position.copy(a);elbow.position.copy(b);cuff.position.copy(wrist);hand.position.copy(grip)
        link(arm,a,b);link(sleeve,b,wrist);link(lower,wrist,grip)
      })
    }
    ticks.push((t,spin)=>{
      root.visible=t<20.3
      if(!root.visible)return
      let pull=atHelm?.47+.37*sin(2.1*t):.5+.46*sin(3.82*t-id*.22)
      waist.position.set(-.106*pull,.841-.126*pull,.07*sin(1.9*t+id))
      waist.rotation.set(.11*sin(t*1.2),.075*cos(t+id),atHelm?-.29+.092*sin(3*t):-.24+.595*pull)
      head.rotation.y=(atHelm?.27:.34)*sin(t*1.61+id)+ease(10,11.65,t)*.39
      head.rotation.z=-waist.rotation.z*.65+.19*ease(10,12,t)
      for(let f of arms)f(t,pull,spin)
    })
  }
  man(-12.14,0,0,'helm')
  for(let j=0;j<5;j++)man(-6.07+1.34*j,1.78+(j%2?.21:-.18),j+1,'heave')
  let cable=group(stern)
  line(cable,pale,[V(-7.5,5.16,1.78),V(-3.6,5.32,1.78),V(.88,5.5,1.78),V(3.86,5.63,1.78),V(10.68,16.62,.6)],.049,7,35)
  for(let i=0;i<3;i++){
    let pts=[]
    for(let j=0;j<=350;j++){
      let x=-7.5+j*.031,y=5.319+(x+3.6)*.041,a=j*.92+i*tau/3
      pts.push(V(x,y+.044*sin(a),1.78+.044*cos(a)))
    }
    line(cable,i===1?rope:pale,pts,.026,5,470)
  }
  for(let i=0;i<2;i++)pole(cable,rope,V(-8.25,5.43+i*.064,2.48),V(-7.46,5.43,1.78),.04)
  ticks.push(t=>cable.visible=t<20.4)
  return ticks
}
