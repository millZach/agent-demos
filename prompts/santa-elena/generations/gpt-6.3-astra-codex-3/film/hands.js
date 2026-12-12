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
    [0xcab994,0xba8561,0x63432b,0x49382b,0x5c2821],
    [0x81372c,0xa87252,0x31251e,0x213744,0x681b12],
  ]
  function pose(o,start,end,len){
    let dir=end.clone().sub(start)
    o.position.copy(start);o.scale.y=dir.length()/len;o.quaternion.setFromUnitVectors(axis,dir.normalize())
  }
  const cy=x=>5.191+(x+3.6)*.023
  const centre=2.17,pressurePads=[]
  function person(x,z,id){
    const [cloth,skin,hair,coat,sash]=looks[id]
    let m={cloth,skin,hair,coat,sash,brow:hair,cuff:id%2?0xa59479:0xd8ceb5,lip:0x925040,hose:[0x403434,0x404747,0x67513b,0x575140,0x685744,0x26343e][id]}
    let captain=id===0,h=captain?7.4:deck(x),side=z>centre?1:-1
    let root=group(stern,x,h,z),body=asset.add(root,'body',m)
    if([0,1,3,4].includes(id))asset.add(body,'vest',m)
    if([0,1,2,3,4,5].includes(id))asset.add(body,'kerchief',m)
    let head=asset.add(body,id===5?'head5':id>=1?'head4':'head',m);head.position.set(.028,.635,0)
    if(id!==3&&id!==5)asset.add(head,[0,2].includes(id)?'hat':'scarf',id===4?{...m,sash:0x334259}:m)
    if(id===0)asset.add(head,'moustache',m)
    if([0,3,5].includes(id))asset.add(head,'queue',m)
    if(id===0)asset.add(head,'beard',m)
    head.scale.set(id===5?1.014:.983,id===4?.977:id===5?1.04:1.01,id===1?1.07:id===4?1.026:id===5?1.086:.963)
    if(id===2)head.scale.set(.941,1.071,1.03)
    if(id===3)head.scale.set(1.054,.981,1.085)
    const hairpiece=head.children.find(o=>o.userData.finish==='hair')
    if(id>0&&id<5){
      const g=hairpiece.geometry=hairpiece.geometry.clone(),v=g.attributes.position
      for(let i=0;i<v.count;i++){
        let x=v.getX(i),y=v.getY(i),z=v.getZ(i)
        v.setXYZ(i,x-(id===3?.012:.027)*ease(.039,.108,x)*ease(.007,.065,y),y-.02*ease(.059,.146,y)+.08*ease(.025,.193,-y),z*.96)
      }
    }
    const expressions=[]
    head.traverse(o=>{if(o.morphTargetInfluences)expressions.push(o.morphTargetInfluences)})
    // Facial variants are authored in Blender so their normals, eyes and lids follow the sculpt.
    let sides=[]
    shade(root,.01,0,1.52,.91,.023,.54)
    for(let s of [-1,1]){
      const foot=asset.add(root,'foot',m),calf=asset.add(root,'calf',m),thigh=asset.add(root,'thigh',m)
      let lead=id===5||id===4||id===2?-1:1
      let fx=captain?s*.194:.031+lead*s*(.336+.045*cos(id*2)),fz=s*(captain?.284:.201+.029*cos(id*1.8))
      foot.scale.set(.877,.964,.864);foot.position.set(fx,.095+(captain?0:deck(x+fx)-h),fz);foot.rotation.y=-s*.21
      shade(root,fx+.041,fz,.52,.256,foot.position.y-.08,.96)
      let upper=asset.add(root,'upper',m),lower=asset.add(root,'lower',m),grip=asset.add(root,'grip',m)
      if(s<0)grip.scale.z=-1
      // Flex each gripping digit around the rope axis. Keep the inner
      // contact pads at the diameter of the three-strand lay.
      const fingers=id===5||id===4?grip.children.filter(o=>o.userData.finish==='skin'||o.userData.finish==='nail').map(o=>{
        o.geometry=o.geometry.clone()
        const pos=o.geometry.attributes.position
        // Sort the bind vertices by digit once. Every vertex on a finger
        // shares the same load, angular offsets and phase during a given pull.
        const digits=[[],[],[],[]]
        for(let i=0;i<pos.count;i++){
          const x=pos.getX(i),y=pos.getY(i),z=pos.getZ(i)
          let a=Math.atan2(z,y),r=Math.sqrt(y*y+z*z)
          if(a>.77||x<-.047||x>.05)continue
          const index=Math.max(0,Math.min(3,Math.round(x/.0235+1.5)))
          const knuckle=ease(.81,.017,a)*ease(.027,.052,r)
          const bend=ease(.36,-1.96,a)
          const tilt=index===3?.29:index===1?.21:.145
          a-=tilt*bend
          r=Math.max(.0317,r-(.0027+.00144*bend)*ease(.052,.032,r))
          digits[index].push(i*3,x,r,a,knuckle,ease(.72,-.207,a),ease(-.1,-1.52,a),ease(-1.39,-2.74,a),ease(.048,.031,r))
        }
        return {pos,digits:digits.map(values=>new Float64Array(values))}
      }):[]
      const moving=lower.children.find(o=>o.userData.finish==='skin')
      moving.geometry=moving.geometry.clone()
      const forearm=moving.geometry.attributes.position,bind=forearm.array.slice()
      const elbow=upper.children.find(o=>o.userData.finish==='cloth')
      elbow.geometry=elbow.geometry.clone()
      const linen=elbow.geometry.attributes.position,restArm=linen.array.slice()
      let shirt=body.children.find(o=>o.userData.finish==='cloth')
      if(!shirt.userData.rest){
        shirt.geometry=shirt.geometry.clone()
        shirt.userData.rest=shirt.geometry.attributes.position.array.slice()
      }
      const pad={x:0,force:0}
      if(!captain)pressurePads.push(pad)
      sides.push((t,heave,spin)=>{
        let hip=V(0,-.025,.104*s).applyQuaternion(body.quaternion).add(body.position)
        let kn=hip.clone().lerp(foot.position,.51),leg=foot.position.clone().sub(hip)
        let flex=sqrt(max(.001,.402**2-leg.lengthSq()*.25))
        let bendDir=V(1,0,s*(.32+.18*sin(id+t*.63)))
        leg.normalize()
        kn.addScaledVector(bendDir.addScaledVector(leg,-leg.dot(bendDir)).normalize(),flex)
        pose(thigh,hip,kn,.409);pose(calf,kn,foot.position,.412)
        const strain=heave*heave*(id===5?1:.61)
        let a=V(.041+.035*heave-.044*strain,.416+.063*heave+.032*s*sin(2.6*t+id)+.037*strain,.181*s).applyQuaternion(body.quaternion).add(body.position),p
        if(captain){
          let angle=2*s*PI/5+spin
          p=V(-11.4737-x,1.016+.666*cos(angle),.666*sin(angle)-z)
          grip.rotation.set(angle,0,1.57,'XYZ')
        }else{
          const X=.427+s*side*.149-.27*heave+.011*cos(id)+.015*s*sin(2.384*t+id)
          p=V(X,cy(x+X)-h,centre-z)
          pad.x=x+X;pad.force=heave
          grip.rotation.set(s*((id===5&&s===1?.937:id===5?.716:.714)-.29*heave+.137*cos(id+2.65*t)),0,.023)
          grip.scale.x=id===5?1.043:1.005
          if(t>=5.84&&t<10.15)for(const {pos,digits} of fingers){
            const p=pos.array
            for(let index=0;index<4;index++){
              const verts=digits[index]
              const tension=Math.max(.0,Math.min(1.,.652*heave+.231+.147*sin(t*3.17+index*1.453+s)))
              const open=1.-tension, lag=sin(index*1.91+2.41*s+.72*t)
              const base=.08*open+.041*lag, middle=.16*open+.086*lag, tip=.273*open-.031*lag
              const pressure=.0319-tension*.00454, spread=.0025*open+.0012*lag
              for(let i=0;i<verts.length;i+=9){
                const j=verts[i],x=verts[i+1],r=verts[i+2],a=verts[i+3],knuckle=verts[i+4]
                const mcp=verts[i+5],pip=verts[i+6],dip=verts[i+7],inner=verts[i+8]
                const bend=a+base*mcp+middle*pip+tip*dip
                const scale=1.-inner*.125*tension
                const size=Math.max(pressure,r*scale+.0026*(1.-inner)*tension*knuckle+.0013*lag*pip+.0023*open*dip)
                p[j]=x+(index-1.5)*spread*mcp+.0012*lag*dip
                p[j+1]=size*cos(bend)
                p[j+2]=size*sin(bend)
              }
            }
            pos.needsUpdate=true
          }
        }
        const wrist=V(-.055,.021,.047*s).applyQuaternion(grip.quaternion).add(p)
        const reach=wrist.clone().sub(a)
        const excess=Math.max(0,reach.length()-.564)
        if(excess>0)a.addScaledVector(reach.normalize(),excess)
        // Each shoulder carries the part of the shirt that lies over the deltoid.
        const local=a.clone().sub(body.position).applyQuaternion(body.quaternion.clone().invert())
        if(t>=5.8&&t<=14.1){
          const arr=shirt.geometry.attributes.position,rest=shirt.userData.rest
          for(let i=0;i<arr.count;i++){
            let v=i*3,z=rest[v+2]
            if(z*s<0)continue
            let y=rest[v+1],weight=ease(.211,.448,y)*ease(.039,.173,z*s)
            arr.setXYZ(i,rest[v]+weight*(local.x-.021),y+weight*(local.y-.4),z+weight*(local.z-.176*s))
          }
          arr.needsUpdate=true
        }
        // Two-link IK with a moving shoulder and a pole vector biased away from the ribs.
        const arm=wrist.clone().sub(a),d=Math.max(.082,arm.length())
        const upperLen=.311,lowerLen=.269
        const along=(upperLen*upperLen-lowerLen*lowerLen+d*d)/(2*d)
        const bend=sqrt(max(.0,upperLen*upperLen-along*along))
        arm.normalize()
        const dir=V(-.82,-1.21,s*(.771+.187*cos(1.21*id+t)))
        const b=a.clone().addScaledVector(arm,along)
        b.addScaledVector(dir.addScaledVector(arm,-arm.dot(dir)).normalize(),bend)
        pose(upper,a,b,.335);pose(lower,b,wrist,.344);grip.position.copy(p)
        if(t>5.82&&t<14.04){
          // Correctives displace the wrist into the heel of the hand and gather
          // linen on the inside of the elbow. Rest coordinates avoid drift on seeks.
          const inv=lower.quaternion.clone().invert()
          const hand=p.clone().sub(wrist).applyQuaternion(inv).normalize()
          let axis=V(.0,-1.,0.).applyQuaternion(lower.quaternion).applyQuaternion(upper.quaternion.clone().invert())
          let flex=(1.+axis.y)*.5
          for(let i=0;i<forearm.count;i++){
            const j=i*3,x=bind[j],y=bind[j+1],z=bind[j+2]
            const f=ease(.235,.379,y)
            forearm.setXYZ(i,x+f*.022*hand.x,y-f*.017*(1.-hand.y),z+f*.022*hand.z)
          }
          forearm.needsUpdate=true
          for(let i=0;i<linen.count;i++){
            const j=i*3,x=restArm[j],y=restArm[j+1],z=restArm[j+2]
            const f=ease(.124,.344,y)
            const push=(x*axis.x+z*axis.z)*f
            const fold=(1+.041*flex*f*sin(y*128+23*z))
            linen.setXYZ(i,x*fold+.009*f*axis.x,y+.28*push,z*fold+.009*f*axis.z)
          }
          linen.needsUpdate=true
        }
      })
    }
    ticks.push((t,spin)=>{
      root.visible=t<20.3
      if(!root.visible)return
      const surge=t*2.91-.67+.36*sin(t*2.89-.28)
      const hauling=sin(surge+.106*(4-id)+.081*sin(2*id+3.4*t))
      const lean=.5+.5*sin(surge-.35+.334*sin(1.97*id)+.128*(5-id)+.129*sin(1.83*t+id))
      let pull=.501+.493*hauling
      let y=.822-lean*(.135+.037*sin(id*2.19))+.031*sin(t*2.26+id*2.75)
      if(captain)y=.802+.027*cos(t*2.7)
      body.position.set(captain?-.068:.017-.113*lean+.017*sin(id),y,.044*sin(1.98*t+id))
      body.rotation.set(.167*sin(t*1.43+id*.87),captain?.12*cos(t*1.24):.434*side+.081*sin(surge+id*.54),captain?-.164+.081*sin(t*2.2):-.202+.693*lean+.097*sin(id*2.25))
      head.position.x=.026+.042*lean;head.rotation.y=(captain?.49:.277)*sin(t*1.83+id*2.39)+(captain?0:-.372*side)+.124*cos(t*3.12+id)+ease(9.2,11.9,t)*.62
      head.rotation.z=-body.rotation.z*.746-(captain?0:.246)+.151*sin(surge-.69+.17*id)+ease(9.2,12.15,t)*.29
      const blink=Math.pow(Math.max(0,cos(2.5*t+id*2.23)),176)
      const grit=.029+.499*lean+.71*blink+.075*sin(t*3.96+id)
      const cue=[-.21,.28,-.24,.18,.063,0][id]
      let gasp=ease(8.65+cue,9.27+cue,t)*ease(0,1,10.51-t)
      head.rotation.y+=gasp*(id===4?-.17:id===5?.704:id===3?.193:.51)-.074*sin(t+id*2)+.026*pull
      head.rotation.z+=gasp*(id===5?.344:id===4?.174:.127)+.09*cos(3*t+id)-(id===5?.047*lean:0)
      head.rotation.x=-body.rotation.x*.873+.064*sin(3.1*t+id)
      for(let a of expressions){
        a[0]=id===5?.187+.308*lean+.059*sin(5.29*t)+.397*gasp:.154+.421*lean+.151*sin(4.76*t+id*2)+(.423+.286*cos(4.1*id))*gasp
        a[1]=Math.min(.958,id===5?Math.max(0,.427*grit+.67*blink-.133*gasp):grit)
        if(a.length>2){
          const tighten=ease(.17,.88,lean)
          a[2]=id<5?.36+.318*pull+.217*sin(t*2.48+.913*id):.161+.371*tighten+.299*gasp+.092*sin(4.16*t+.31)+.041*cos(12.6*t)
          const set=ease(.18,.86,lean), breath=gasp*ease(.06,.74,pull+.28)
          if(id===5){
            a[3]=.098+.549*set+.115*pull+.087*sin(t*5.17+.941)+.123*gasp
            a[4]=.076+.116*set+gasp*(.459+.227*pull+.098*cos(9.*t-.1))
          }else if(id===4){
            a[3]=.164+.687*set+.071*sin(t*4.67)
            a[4]=.161+.141*pull+.379*breath
          }else{
            a[3]=.116+.363*set
            a[4]=.051+.2*pull+.164*gasp
          }
        }
      }
      for(let f of sides)f(t,pull,spin)
    })
  }
  person(-11.823,0,0)
  for(let i=1;i<=5;i++)person(-7.956+i*1.403,centre+[-.1,-.256,-.23,.256,.248,-.241][i],i)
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
  const strands=cable.children.filter((_,i)=>i!==1).map(o=>{
    const v=o.geometry.attributes.position
    const shade=new T.Float32BufferAttribute(new Float32Array(v.count*3).fill(1),3)
    o.geometry.setAttribute('color',shade)
    o.material=o.material.clone();o.material.vertexColors=true
    o.material.onBeforeCompile=rope.onBeforeCompile
    return {v,shade,rest:v.array.slice()}
  })
  ticks.push(t=>{
    cable.visible=t<20.4
    cable.position.x=-.139-.14*sin(t*2.91-.67+.36*sin(t*2.89-.28))
    cable.position.y=.023*cable.position.x
    if(t<5.84||t>=10.15)return
    for(const {v,rest,shade} of strands){
      for(let i=0;i<v.count;i++){
        const j=i*3,x=rest[j],y=rest[j+1],z=rest[j+2],s=x+cable.position.x
        let indent=0
        for(const hand of pressurePads){
          const d=s-hand.x
          if(d<-.103||d>.103)continue
          indent=Math.max(indent,(.084+.063*hand.force)*ease(.097,.043,Math.abs(d)))
        }
        const shadow=1.-4.47*indent
        shade.setXYZ(i,shadow,shadow,shadow)
        v.setXYZ(i,x,y+indent*(cy(x)-y),z+indent*(centre-z))
      }
      v.needsUpdate=shade.needsUpdate=true
    }
  })
  return ticks
}
