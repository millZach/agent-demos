import {T,group,mat,mesh} from './kit.js'

// Read the pivot groups exported from Blender. Only glTF-style indexed triangles travel.
export async function loadVessel(maps){
  const reply=await fetch(new URL('./vessel.bin',import.meta.url))
  if(!reply.ok)throw new Error('The ship mesh failed to load')
  const stream=reply.body.pipeThrough(new DecompressionStream('gzip'))
  const buf=await new Response(stream).arrayBuffer()
  const len=new DataView(buf).getUint32(0,true)
  const parts=JSON.parse(new TextDecoder().decode(new Uint8Array(buf,4,len)))
  let at=len+4
  function take(A,n){
    const a=new A(buf,at,n)
    at+=a.byteLength
    return a
  }
  const bank={},mats={}
  for(const [key,m,hex,n,count] of parts){
    const geo=new T.BufferGeometry()
    const pos=take(Float32Array,3*n),uv=take(Float32Array,2*n),packed=take(Int8Array,4*n)
    geo.setAttribute('position',new T.BufferAttribute(pos,3))
    geo.setAttribute('uv',new T.BufferAttribute(uv,2))
    let normal=new Int8Array(3*n),rgb=new Uint8Array(3*n)
    for(let k=0;k<n;k++){
      normal.set(packed.subarray(k*4,k*4+3),k*3)
      const v=packed[k*4+3]
      rgb.fill(Math.max(0,Math.round(255*v/127)),k*3,k*3+3)
    }
    geo.setAttribute('normal',new T.BufferAttribute(normal,3,true))
    geo.setAttribute('color',new T.BufferAttribute(rgb,3,true))
    geo.setIndex(new T.BufferAttribute(take(Uint32Array,count),1))
    const opts={vertexColors:true}
    if(['spar','planks','walnut','rail','oak','teak','mahogany','tar','blue'].includes(m)){
      Object.assign(opts,{map:maps.oak,bumpMap:maps.oak,bumpScale:.033,roughness:m==='planks'?.296:.426})
    }
    if(['cuff','cloth','sash','coat','hose'].includes(m)){
      Object.assign(opts,{map:maps.linen,bumpMap:maps.linen,bumpScale:.027,roughness:.81})
    }
    if(['gold','gilt','iron','copper'].includes(m))Object.assign(opts,{metalness:.31,roughness:.32})
    if(m==='skin')Object.assign(opts,{roughness:.59})
    if(m==='glass')Object.assign(opts,{emissive:0xff8428,emissiveIntensity:1.73})
    let material=mats[m]??=mat(parseInt(hex,16),opts)
    if(m==='spar'||m==='teak'||m==='planks'||m==='mahogany'||m==='oak'||m==='walnut')material.color.set('#'+hex).multiply(new T.Color(1.42,2.09,2.87))
    if(m==='spar')material.color.setRGB(1.25,1.39,1.41)
    if(m==='planks')material.color.setRGB(.596,.674,.694)
    if(m==='mahogany')material.color.setRGB(.44,.094,.068)
    if(m==='glass'){
      material.onBeforeCompile=s=>{
        s.fragmentShader=s.fragmentShader.replace('#include <emissivemap_fragment>',`#include <emissivemap_fragment>
          totalEmissiveRadiance*=mix(.12,1.31,pow(vColor.r,2.));`)
      }
    }
    if(opts.map===maps.oak||['gold','gilt','copper','iron'].includes(m)){
      material.onBeforeCompile=s=>{
        s.uniforms.grime={value:maps.noise}
        s.vertexShader='varying vec3 worn;\n'+s.vertexShader.replace('#include <begin_vertex>','#include <begin_vertex>\nworn=position;')
        s.fragmentShader='uniform sampler2D grime;varying vec3 worn;\n'+s.fragmentShader.replace('#include <map_fragment>',`#include <map_fragment>
          vec2 co=worn.xz+worn.y*vec2(.37,.6);
          vec3 patina=texture2D(grime,co*vec2(.056,.119)).rgb;
          float grit=texture2D(grime,co*vec2(.44,.89)).r;
          float wet=smoothstep(.33,.64,.73*patina.r+.27*grit);
          float moss=smoothstep(.48,.89,patina.r*.31+patina.g*.41+grit*.28);
          diffuseColor.rgb*=mix(vec3(.86,.91,.94),vec3(.34,.28,.26),wet)*(.95+.37*grit);
          diffuseColor.rgb=mix(diffuseColor.rgb,vec3(.077,.064,.037),.48*moss);`)
          .replace('#include <roughnessmap_fragment>',`#include <roughnessmap_fragment>
            roughnessFactor=clamp(roughnessFactor+.231*patina.g-.147*wet+.134*grit,.286,.72);`)
      }
    }
    const list=bank[key]??=[]
    list.push({geo,material,m})
  }
  if(at!==buf.byteLength)throw new Error('Unexpected mesh length')
  return {
    add(parent,name,overrides={}){
      let obj=group(parent)
      obj.name=name
      for(let {geo,material,m} of bank[name]){
        let use=material
        if(overrides[m]!==undefined){
          use=material.clone()
          use.color.set(overrides[m])
        }
        mesh(obj,geo,use)
      }
      return obj
    },
    mats
  }
}
