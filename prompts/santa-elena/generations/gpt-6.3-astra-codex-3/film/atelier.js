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
  for(const [key,m,hex,n,count,hasExpressions] of parts){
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
    if(hasExpressions==='wind'){
      geo.userData.cloth=['close','gust','sunk'].map(()=>Float32Array.from(take(Int16Array,3*n),a=>a/1600))
      at=Math.ceil(at/4)*4
    }else if(hasExpressions){
      geo.morphTargetsRelative=true
      geo.morphAttributes.position=(hasExpressions==='acting'?['Heave','Squint','Exertion','Brace','Cry']:['Heave','Squint']).map(name=>{
        const delta=take(Int8Array,3*n),a=new T.BufferAttribute(Float32Array.from(delta,v=>v*.0002),3)
        a.name=name
        return a
      })
      if(m==='skin'){
        const tmp=new T.BufferGeometry()
        tmp.setIndex(geo.index)
        const norm=geo.attributes.normal
        geo.morphAttributes.normal=geo.morphAttributes.position.map(delta=>{
          const next=new T.BufferAttribute(Float32Array.from(pos,(v,i)=>v+delta.array[i]),3)
          tmp.setAttribute('position',next)
          tmp.computeVertexNormals()
          const diff=tmp.attributes.normal.clone()
          for(let i=0;i<diff.count;i++)diff.setXYZ(i,diff.getX(i)-norm.getX(i),diff.getY(i)-norm.getY(i),diff.getZ(i)-norm.getZ(i))
          return diff
        })
        tmp.dispose()
      }
      at=Math.ceil(at/4)*4
    }
    const opts={vertexColors:true}
    if(['spar','planks','walnut','rail','oak','teak','mahogany','tar','blue'].includes(m)){
      if(m==='spar')Object.assign(opts,{map:maps.spar,normalMap:maps.sparNormal,roughnessMap:maps.sparRough,normalScale:new T.Vector2(.92,.92),roughness:.85})
      else if(m==='planks')Object.assign(opts,{map:maps.boards,normalMap:maps.boardNormal,roughnessMap:maps.boardRough,normalScale:new T.Vector2(.81,.81),roughness:.779})
      else Object.assign(opts,{map:maps.oak,bumpMap:maps.oak,bumpScale:.045,roughness:.49})
    }
    if(['cuff','cloth','sash','coat','hose','indigo'].includes(m)){
      Object.assign(opts,{map:maps.flax,bumpMap:maps.flax,bumpScale:.014,roughness:.786})
    }
    if(['gold','gilt','iron','copper'].includes(m))Object.assign(opts,{metalness:.31,roughness:.32})
    if(m==='skin')Object.assign(opts,{roughness:.499})
    if(m==='eye')Object.assign(opts,{roughness:.183})
    if(m==='hair')Object.assign(opts,{roughness:.673})
    if(m==='glass')Object.assign(opts,{emissive:0xff8428,emissiveIntensity:1.73})
    let material=mats[m]??=mat(parseInt(hex,16),opts)
    if(m==='spar'||m==='teak'||m==='planks'||m==='mahogany'||m==='oak'||m==='walnut')material.color.set('#'+hex).multiply(new T.Color(1.42,2.09,2.87))
    if(m==='spar')material.color.setRGB(1.46,1.11,.815)
    if(m==='planks')material.color.setRGB(1.172,1.04,.939)
    if(m==='mahogany')material.color.setRGB(.44,.094,.068)
    if(m==='glass'){
      material.onBeforeCompile=s=>{
        s.fragmentShader=s.fragmentShader.replace('#include <emissivemap_fragment>',`#include <emissivemap_fragment>
          totalEmissiveRadiance*=mix(.12,1.31,pow(vColor.r,2.));`)
      }
    }
    if([maps.boards,maps.spar,maps.oak].includes(opts.map)||['gold','gilt','copper','iron'].includes(m)){
      material.onBeforeCompile=s=>{
        s.uniforms.grime={value:maps.noise}
        s.vertexShader='varying vec3 worn;\n'+s.vertexShader.replace('#include <begin_vertex>','#include <begin_vertex>\nworn=position;')
        s.fragmentShader='uniform sampler2D grime;varying vec3 worn;\n'+s.fragmentShader.replace('#include <map_fragment>',`#include <map_fragment>
          vec2 co=worn.xz+worn.y*vec2(.37,.6);
          vec3 patina=texture2D(grime,co*vec2(.056,.119)).rgb;
          float grit=texture2D(grime,co*vec2(.44,.89)).r;
          float wet=smoothstep(.33,.64,.73*patina.r+.27*grit);
          float moss=smoothstep(.48,.89,patina.r*.31+patina.g*.41+grit*.28);
          diffuseColor.rgb*=mix(vec3(.981,1.013,1.015),vec3(.43,.39,.33),wet)*(.95+.37*grit);
          diffuseColor.rgb=mix(diffuseColor.rgb,vec3(.077,.064,.037),.34*moss);`)
          .replace('#include <roughnessmap_fragment>',`#include <roughnessmap_fragment>
            roughnessFactor=clamp(roughnessFactor+.102*patina.g-.251*wet+.056*grit,.253,.867);`)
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
          if(use.map===maps.flax)use.color.multiply(new T.Color(2.23,1.78,1.44))
          use.onBeforeCompile=material.onBeforeCompile
        }
        if(m==='hair'){
          use.onBeforeCompile=s=>{
            s.vertexShader='varying vec3 fiber;\n'+s.vertexShader.replace('#include <begin_vertex>','#include <begin_vertex>\nfiber=position;')
            s.fragmentShader='varying vec3 fiber;\n'+s.fragmentShader.replace('#include <opaque_fragment>',`#include <opaque_fragment>
              vec3 d=fiber-vec3(-.009,.019,0.);
              vec3 arc=normalize(vec3(-d.y,d.x,.009+.45*d.z));
              vec3 v=normalize(vViewPosition);
              float shine=pow(max(0.,1.-pow(abs(dot(arc,vec3(.524,.83,.203))),2.)),10.);
              float tip=smoothstep(.008,.082,d.y);
              float band=.36+.64*pow(max(.0,sin(574.*fiber.z-36.*fiber.x+2.7*cos(81.*fiber.y))),2.);
              gl_FragColor.rgb=mix(gl_FragColor.rgb,diffuseColor.rgb*vec3(.281,.311,.36),.286);
              gl_FragColor.rgb+=vec3(.046,.052,.061)*(band*.59+.27)*shine*tip;
              gl_FragColor.a=.669;`)
          }
        }
        if(m==='brow'&&(name==='head5'||name==='head4')){
          use.onBeforeCompile=s=>{
            s.vertexShader='varying vec3 follicle;\n'+s.vertexShader.replace('#include <begin_vertex>','#include <begin_vertex>\nfollicle=position;')
            s.fragmentShader='varying vec3 follicle;\n'+s.fragmentShader.replace('#include <opaque_fragment>',`#include <opaque_fragment>
              if(follicle.y<-.006||follicle.y>.021){
                float bristle=.51+.22*cos(follicle.z*671.+167.*follicle.y)+.19*sin(follicle.z*237.3-187.*follicle.y);
                vec3 dark=mix(diffuseColor.rgb*vec3(.204,.151,.113),gl_FragColor.rgb,.473);
                gl_FragColor.rgb=dark*(.819+.65*bristle)/(1.+9.1*dark);
                if(follicle.y>.021)gl_FragColor.rgb+=vec3(.021,.013,.008)*bristle;
                else gl_FragColor.rgb+=vec3(.005,.003,.0016)*bristle;
                gl_FragColor.a=.669;
              }`)
          }
        }
        if(m==='eye'){
          use.onBeforeCompile=s=>{
            s.fragmentShader=s.fragmentShader.replace('#include <opaque_fragment>',`#include <opaque_fragment>
              float glint=pow(max(0.,dot(normal,normalize(normalize(vViewPosition)+vec3(.66,.71,-.029)))),81.);
              gl_FragColor.rgb+=glint*vec3(1.46,1.076,.739);`)
          }
        }
        if(m==='skin'){
          use.customProgramCacheKey=()=>(name==='head5'||name==='head4')?'portrait':'weathered'
          use.onBeforeCompile=s=>{
            // Wrap the diffuse lobe of each light by wavelength. The shader
            // keeps the sharp surface reflection of the wet stratum corneum.
            const skinModel=T.ShaderChunk.lights_physical_pars_fragment.replace(
              'reflectedLight.directSpecular += irradiance * specularBRDF * material.multiScatteringCompensation;',
              `reflectedLight.directSpecular += irradiance * specularBRDF * material.multiScatteringCompensation;
              float d=dot(geometryNormal,directLight.direction);
              float ear=smoothstep(.066,.086,abs(localSkin.z))*(1.-smoothstep(.0,.032,localSkin.x));
              float end=smoothstep(.082,.121,localSkin.x);
              float thinSpot=min(1.,facial*(ear+end*.69)+fingers*.84);
              vec3 radii=vec3(.299,.161,.092)*(.46+thinSpot);
              vec3 broaden=clamp((vec3(d)+radii)/(1.+radii),.0,1.);
              float passThrough=pow(max(0.,dot(-directLight.direction,geometryViewDir)),3.);
              irradiance=directLight.color*(broaden+vec3(.082,.015,.005)*thinSpot*passThrough*(1.-dotNL));`)
            s.fragmentShader=s.fragmentShader.replace('#include <lights_physical_pars_fragment>',skinModel)
            s.uniforms.poreshade={value:maps.noise}
            s.uniforms.facial={value:name.startsWith('head')?1:0}
            s.uniforms.fingers={value:name==='grip'?1:0}
            s.vertexShader='varying vec3 localSkin;\n'+s.vertexShader.replace('#include <begin_vertex>','#include <begin_vertex>\nlocalSkin=position;')
            s.fragmentShader='varying vec3 localSkin;uniform float facial,fingers;uniform sampler2D poreshade;\n'+s.fragmentShader.replace('#include <color_fragment>',`#include <color_fragment>
              vec3 r=localSkin;
              vec2 coords=r.zy+vec2(.87,.11)*r.x;
              vec3 fleck=texture2D(poreshade,coords*5.37).rgb;
              float pale=smoothstep(.51,.886,texture2D(poreshade,coords*2.42).g);
              float droplets=texture2D(poreshade,vec2(coords.x*3.5,coords.y*1.73)+.065*fleck.rg).r;
              float bead=smoothstep(.493,.698,droplets)*smoothstep(.265,.677,fleck.r);
              float flush=smoothstep(.39,.861,texture2D(poreshade,coords*.87+fleck.r*.011).r);
              diffuseColor.rgb*=mix(vec3(.97,.971,.982),vec3(1.227,1.223,1.23),pale)*vec3(1.+.08*flush,1.-.059*flush,1.-.053*flush);
              vec3 skinBase=diffuseColor.rgb;
              float blush=exp(-pow(abs(r.y+.023)/.027,2.))*smoothstep(.02,.054,abs(r.z));
              float stubble=(1.-smoothstep(-.056,-.032,r.y+.014*fleck.r-.6*abs(r.z)))*smoothstep(-.122,-.071,r.y)*smoothstep(.006,.056,r.x);
              float sockets=exp(-pow((abs(r.y-.012))/.017,2.)-pow(abs(abs(r.z)-.035)/.026,2.));
              float nose=exp(-pow(abs(r.y+.013)/.023,2.))*smoothstep(.105,.117,r.x);
              float cheek=exp(-pow((abs(r.y+.019))/.026,2.)-pow(abs(abs(r.z)-.048)/.021,2.));
              float brow=pow(max(0.,cos(1227.*r.y+2.3*cos(r.z*92.)+fleck.r)),6.)*exp(-pow(abs(r.y-.053)/.013,2.));
              float pinch=pow(max(0.,cos(1251.*abs(r.z)+2.3*cos(r.y*112.)+fleck.r)),4.)*exp(-pow(abs(r.y-.023)/.019,2.)-pow(abs(r.z)/.013,2.));
              float cracks=pow(max(0.,sin(1164.*r.z+617.*r.y+fleck.g*2.2)),4.)*cheek;
              float lip=exp(-pow(abs(r.y+.063)/.009,2.)-pow(abs(r.z)/.027,4.))*smoothstep(.093,.108,r.x);
              float eye=1.-.226*sockets-.138*brow-.152*pinch-.145*cracks;
              diffuseColor.rgb*=eye*vec3(1.+.071*cheek,1.-.19*nose-.24*lip,1.-.124*cheek-.203*nose);
              diffuseColor.rgb*=1.-.65*smoothstep(.092,.108,r.x)*(1.-smoothstep(.00048,.00198,abs(r.y+.063)))*(1.-smoothstep(.019,.03,abs(r.z)));
              float beardLine=-.068+.061*smoothstep(.013,.077,abs(r.z))-.019*(fleck.r-.5)-.007*(fleck.g-.5);
              float beard=(1.-smoothstep(-.028,.023,r.y-beardLine))*smoothstep(-.126,-.093,r.y)*smoothstep(-.015,.051,r.x);
              beard*=1.-.887*lip;
              float soot=smoothstep(.38,.814,texture2D(poreshade,coords*2.55).g);
              diffuseColor.rgb*=mix(vec3(1.11,1.04,.99),vec3(.473,.337,.284),soot*.677)*(.811+.376*fleck.g);
              diffuseColor.rgb*=vec3(1.,1.-.213*blush,1.-.217*blush);
              diffuseColor.rgb*=mix(vec3(1.),vec3(.121,.146,.162),max(beard*(.486+.394*fleck.g),stubble*(.258+fleck.g*.316)));
              float crease=smoothstep(.64,.83,fleck.g+.124*fleck.r);
              float vein=pow(max(0.,sin((r.x+.03*sin(r.y*14.)+.003*fleck.g)*132.+r.y*9.7)),6.);
              float capillary=smoothstep(.364,.725,.71*fleck.g+.26*flush+.129*pale);
              vec3 patina=mix(vec3(1.081,.977,.953),vec3(.852,.752,.669),capillary);
              skinBase*=patina*mix(vec3(1.),vec3(.726,.908,.975),vein*.436);
              float thin=1.-smoothstep(.031,.052,length(r.yz));
              float tendons=pow(max(0.,sin((r.x+.12*r.y)*289.+.28*fleck.g)),6.);
              vec3 knuckle=vec3(.993,.953,.943)*mix(vec3(1.),vec3(1.184,.779,.726),tendons);
              diffuseColor.rgb=mix(skinBase*mix(vec3(.959),knuckle*(1.-.634*thin),fingers),diffuseColor.rgb,facial);
              diffuseColor.rgb*=vec3(.991,.997,1.021)*(1.-.088*crease);
              totalEmissiveRadiance+=vec3(.034,.027,.023)*diffuseColor.rgb;
              totalEmissiveRadiance+=vec3(.0019,.001,.0007)*eye;
            `).replace('#include <roughnessmap_fragment>','#include <roughnessmap_fragment>\nroughnessFactor=clamp(.462+.237*fleck.g-.281*bead+.107*facial*cheek-.071*facial*nose-.074*tendons*fingers,.271,.728);')
            .replace('#include <opaque_fragment>',`
              vec3 coat=reflectedLight.directSpecular+reflectedLight.indirectSpecular;
              vec3 flesh=max(vec3(.0),outgoingLight-coat);
              vec3 portion=vec3(.085,.041,.032)*diffuseColor.rgb;
              float heat=.51+.18*fingers+.141*fleck.r;
              vec3 wetSheen=mix(.342*coat,coat,bead*.613);
              outgoingLight=flesh+portion*heat+wetSheen/(1.+4.6*wetSheen);
              #include <opaque_fragment>
              vec3 softSkin=diffuseColor.rgb*vec3(.208,.104,.052)*pow(max(0.,1.-abs(dot(normal,normalize(vViewPosition)))),2.);
              gl_FragColor.rgb+=softSkin*.39;
              vec3 scattered=vec3(.06,.034,.022)*diffuseColor.rgb/(.011+gl_FragColor.r);
              gl_FragColor.rgb+=scattered*.023*facial;
              vec3 sight=normalize(vViewPosition);
              float beads=pow(max(0.,dot(normal,normalize(sight+vec3(.582,.716,.264)))),13.);
              float glisten=pow(max(0.,dot(normal,normalize(sight+vec3(-.086,.479,.742)))),9.);
              gl_FragColor.rgb+=vec3(.096,.093,.083)*(beads+.49*glisten)*bead*bead*(.39+facial*(.21*cheek+.86*nose)+fingers*tendons*.581);
              gl_FragColor.rgb+=vec3(.008,.012,.019)*pow(max(0.,dot(normal,normalize(vec3(-.87,.47,.114)))),6.)*(.067+bead);
              gl_FragColor.rgb*=1.-.41*fingers*thin;
              gl_FragColor.a=.306;`)
            if((name==='head5'||name==='head4')){
              s.uniforms.strainMap={value:maps.strain}
              s.uniforms.weathered={value:maps.weathered}
              s.uniforms.ageing={value:name==='head5'?1:.925}
              const basis='varying vec3 faceY;varying vec4 faceZ;\n'
              s.vertexShader=basis+s.vertexShader.replace('#include <begin_vertex>',`#include <begin_vertex>
                faceY=normalize(normalMatrix[1]);
                faceZ=vec4(normalize(normalMatrix[2]),clamp(.776*morphTargetInfluences[2]+.521*morphTargetInfluences[3]+.18*morphTargetInfluences[4],0.,1.));`)
              s.fragmentShader=basis+'uniform float ageing;uniform sampler2D strainMap,weathered;\n'+s.fragmentShader
                .replace('#include <normal_fragment_maps>',`#include <normal_fragment_maps>
                  vec2 portrait=localSkin.zy*5.+vec2(.5,.62);
                  vec3 furrow=texture2D(strainMap,portrait).rgb;
                  vec3 stain=texture2D(weathered,portrait).rgb;
                  float faceMask=smoothstep(.034,.072,localSkin.x);
                  float shadow=smoothstep(.091,.758,stain.g);
                  vec3 detailSkin=stain*vec3(1.32,1.79,2.06);
                  detailSkin=pow(clamp(detailSkin,vec3(.32),vec3(1.43)),vec3(1.61));
                  diffuseColor.rgb*=mix(vec3(1.),detailSkin,.936*faceMask*ageing);
                  float aboveLip=(abs(localSkin.y+.048+.29*abs(localSkin.z))-.0021)/.00682;
                  float bristle=exp(-aboveLip*aboveLip)*smoothstep(.004,.017,abs(localSkin.z))*(1.-smoothstep(.022,.035,abs(localSkin.z)));
                  float hairs=smoothstep(.195,.827,texture2D(poreshade,vec2(localSkin.z*12.,localSkin.y*4.)+.13*fleck.rg).g);
                  diffuseColor.rgb*=1.-bristle*(.147+.227*hairs)*ageing;
                  diffuseColor.rgb*=1.-ageing*faceMask*(.136+.081*stubble);
                  roughnessFactor+=((stain.r-.63)*.33-.067*(shadow-.5))*faceMask;
                  float tighten=smoothstep(.012,.078,localSkin.x)*(.121+.862*faceZ.w);
                  vec2 grad=(furrow.rg-vec2(.502))*.859*tighten;
                  normal=normalize(normal+grad.x*faceZ.xyz+grad.y*faceY);
                  diffuseColor.rgb*=1.+.963*tighten*(furrow.b-.83);
                  roughnessFactor=clamp(roughnessFactor-.171*(furrow.b-.73)*tighten,.271,.698);`)
            }
          }
        }
        if(use.map===maps.flax){
          use.onBeforeCompile=s=>{
            s.uniforms.fabric={value:maps.noise}
            s.vertexShader='varying vec3 localLinen;\n'+s.vertexShader.replace('#include <begin_vertex>','#include <begin_vertex>\nlocalLinen=position;')
            s.fragmentShader='varying vec3 localLinen;uniform sampler2D fabric;\n'+s.fragmentShader.replace('#include <color_fragment>',`#include <color_fragment>
              vec2 q=localLinen.xy+vec2(.34,.61)*localLinen.z;
              float stain=texture2D(fabric,q*.96).r+.34*texture2D(fabric,q*3.8).g;
              diffuseColor.rgb*=mix(vec3(1.06,1.06,1.08),vec3(.337,.283,.239),smoothstep(.36,1.17,stain)*.76);`)
          }
        }
        let o=mesh(obj,geo,use)
        if(m==='brow'||m==='eye')o.castShadow=false
        o.userData.finish=m
      }
      return obj
    },
    mats
  }
}
