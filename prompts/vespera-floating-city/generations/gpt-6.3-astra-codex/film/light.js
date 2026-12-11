import * as T from './vendor/three.module.js';
import {V} from './forms.js';

export const sun=V(-.72,.46,-.54).normalize();
export const u = {
    clock:{value:0}, sundir:{value:sun}, lightCam:{value:new T.Matrix4()},
    shade:{value:null}, mirror:{value:null}, res:{value:new T.Vector2()},
    reflected:{value:0}
};
export const math=`
uniform float clock;
uniform vec3 sundir;
uniform float reflected;
float sat(float x){return clamp(x,0.,1.);}
float hash(vec2 p){
    vec3 p3=fract(vec3(p.xyx)*vec3(.1031,.103,.0973));
    p3+=dot(p3,p3.yzx+33.33);
    return fract((p3.x+p3.y)*p3.z);
}
float noise(vec2 p){
    vec2 i=floor(p), f=fract(p);
    f=f*f*(3.-2.*f);
    return mix(mix(hash(i),hash(i+vec2(1,0)),f.x),
               mix(hash(i+vec2(0,1)),hash(i+1.),f.x),f.y);
}
float fbm(vec2 p){
    float a=.5,s=0.;
    for(int i=0;i<5;i++){
        s+=a*noise(p);
        p=mat2(1.66,-1.18,1.18,1.66)*p+8.1;
        a*=.5;
    }
    return s;
}
vec3 mist(vec3 col,vec3 pt,float density){
    float dist=length(cameraPosition-pt);
    float fall=1.-smoothstep(-72.,-5.,pt.y);
    vec3 fog=mix(vec3(.069,.127,.291),vec3(.18,.158,.33),fall);
    float amt=1.-exp(-density*max(0.,dist-9.)-fall*fall*1.15);
    return mix(col,fog,amt);
}
`;

export function sky(){
    const m=new T.ShaderMaterial({
        side:T.BackSide, depthWrite:false, uniforms:u,
        vertexShader:`varying vec3 dir;
        void main(){
            dir=position;
            gl_Position=projectionMatrix*vec4(mat3(viewMatrix)*position,1.);
            gl_Position.z=gl_Position.w;
        }`,
        fragmentShader:math+`
        varying vec3 dir;
        void main(){
            vec3 d=normalize(dir);
            float bend=smoothstep(0.,195.,abs(cameraPosition.y));
            float h=d.y+.53*bend;
            vec3 dusk=normalize(vec3(-.72,.043,-.57));
            float s=sat(dot(d,dusk));
            float pink=pow(s,4.);
            vec3 horizon=mix(vec3(.29,.265,.453),vec3(.92,.361,.206),pink);
            vec3 c=mix(horizon, vec3(.022,.066,.219), smoothstep(-.03,.193,h));
            c=mix(c,vec3(.006,.018,.089),smoothstep(.08,.43,h));
            c=mix(c,vec3(.002,.006,.031),smoothstep(.59,1.,h));
            c+=vec3(1.,.47,.23)*(.48*pow(s,12.)+1.15*pow(s,145.)+6.*smoothstep(.99984,.99991,s));
            // Distant oblate moon with a softly lit night side.
            vec3 moon=normalize(vec3(.47,.315,-1.));
            vec3 off=(d-moon)*9.0;
            float r=length(off);
            c+=vec3(.1,.2,.46)*exp(-1.9*r);
            if(r<1.01){
                vec3 n=normalize(off-moon*sqrt(max(0.,1.-r*r)));
                float f=sat(dot(n,normalize(vec3(-1.,.4,-.35))));
                float veins=fbm(vec2(n.x*3.,n.y*29.+n.x*5.)+fbm(n.xy*5.)*2.);
                vec3 p=mix(c*.63+vec3(.014,.032,.089),vec3(1.1,.81,.66)*(.67+.44*veins),pow(f,1.5));
                c=mix(c,p+vec3(.15,.24,.31)*pow(r,12.),1.-smoothstep(.992,1.,r));
            }
            vec2 uv=d.xz/(.45+abs(d.y))*205.;
            vec2 st=fract(uv)-.5;
            float spark=hash(floor(uv));
            c+=smoothstep(.2,.54,h)*step(.991,spark)*exp(-dot(st,st)*44.)*(spark-.99)*82.;
            // Cloud deck underneath the island and sunlit distant cirrus.
            vec2 p=d.xz/(abs(h)+.11)+cameraPosition.xz/(h<0.?285.:900.);
            p.x+=clock*.0016;
            float a=fbm(p*1.5+12.3);
            float b=fbm(p*4.+a*3.5);
            if(h>.01){
                float wisps=smoothstep(.46,.78,.6*a+.4*b)*smoothstep(.02,.09,h)*(1.-smoothstep(.22,.64,h));
                c=mix(c,mix(vec3(.31,.35,.61),vec3(1.,.59,.39),pink),wisps*.65);
            }else{
                float wave=smoothstep(.29,.8,a*.56+.44*b);
                vec3 clouds=mix(vec3(.016,.023,.079),vec3(.205,.198,.32),wave);
                clouds+=vec3(.51,.232,.136)*pow(wave,3.)*(.2+pink);
                clouds+=vec3(.153,.058,.045)*pow(1.-abs(h),3.);
                c=mix(c,clouds,smoothstep(.00,.25,-h));
                c=mix(c,vec3(.024,.05,.142),smoothstep(.36,.98,-h)*.62);
            }
            gl_FragColor=vec4(c,1.);
        }`
    });
    const bg=new T.Mesh(new T.SphereGeometry(8,36,24),m);
    bg.frustumCulled=false;bg.renderOrder=900;
    return bg;
}

const vs=`
attribute vec3 info;
#ifndef USE_INSTANCING
    attribute vec3 tint;
#endif
varying vec3 wp,wn,base,prop;
varying vec2 tex;
void main(){
    mat4 M=modelMatrix;
    base=vec3(1.);
    #ifdef USE_INSTANCING
        M*=instanceMatrix;
        base=instanceColor;
    #else
        base=tint;
    #endif
    wp=(M*vec4(position,1.)).xyz;
    mat3 tr=mat3(M);
    vec3 scale2=vec3(dot(tr[0],tr[0]),dot(tr[1],tr[1]),dot(tr[2],tr[2]));
    wn=normalize(tr*(normal/max(scale2,vec3(.0000001))));
    prop=info;
    tex=uv;
    #ifdef USE_INSTANCING
        vec3 sz=sqrt(scale2);
        tex*=vec2(abs(normal.x)>.98?sz.z:sz.x,sz.y);
        if(info.x>6.5){ tex.x*=6.283185;prop.x=1.; }
    #endif
    gl_Position=projectionMatrix*viewMatrix*vec4(wp,1.);
}`;

const fs=math+`
varying vec3 wp,wn,base,prop;
varying vec2 tex;
uniform sampler2D shade;
uniform mat4 lightCam;
float shadeAt(vec3 p){
    vec3 uvw=(lightCam*vec4(p,1.)).xyz*.5+.5;
    vec2 dx=vec2(1./float(textureSize(shade,0).x),0.);
    vec4 sd=vec4(texture2D(shade,uvw.xy+dx.xy).x,texture2D(shade,uvw.xy-dx.xy).x,
                 texture2D(shade,uvw.xy+dx.yx).x,texture2D(shade,uvw.xy-dx.yx).x);
    return dot(smoothstep(vec4(uvw.z-.00074),vec4(uvw.z-.00030),sd),vec4(.25));
}
vec3 env(vec3 r){
    float s=pow(max(0.,dot(normalize(vec3(-.72,.075,-.57)),r)),5.);
    vec3 t=mix(vec3(.34,.38,.61),vec3(.025,.082,.21),smoothstep(.04,.65,r.y));
    t+=vec3(.96,.32,.096)*s*exp(-3.*abs(r.y));
    return mix(vec3(.013,.042,.091),t,smoothstep(-.24,.065,r.y));
}
float aaBox(float pos,float width,float pixel){
    return 1.-smoothstep(width-pixel*.52,width+pixel*.52+.0001,abs(pos-.5));
}
vec3 facade(vec3 col,vec3 N,vec3 V,vec3 R,float lit){
    float id=floor(prop.y+.5);
    float fl=max(.2,prop.z);
    vec2 uv=tex*vec2(1.85,1.)/fl+vec2(id,0.);
    vec2 dp=fwidth(uv);
    vec2 i=floor(uv), f=fract(uv);
    float room=hash(floor(i/vec2(3.,1.))+id);
    float suite=hash(i+id);
    float floorId=hash(vec2(id,i.y));
    float panes=aaBox(f.x,.447,dp.x)*aaBox(f.y,.36,dp.y);
    float fine=1.-smoothstep(.68,1.75,max(dp.x,dp.y));
    float blind=smoothstep(.14,.24,abs(f.y-.5));
    float lamp=smoothstep(.891,.956,room*.79+suite*.24+floorId*.23);
    float warm=hash(floor(i/vec2(3.,1.))+id*4.1);
    vec3 interior=mix(vec3(.32,.81,1.34),vec3(1.57,.834,.32),smoothstep(.25,.47,warm));
    interior=mix(interior,vec3(1.6,1.45,1.),smoothstep(.84,.92,warm));
    interior*=.24+1.32*hash(i+id*7.);
    float shine=pow(sat(1.-abs(dot(N,V))),3.);
    float h=clamp(.26+wp.y*.014,.22,1.);
    vec3 sky=env(R);
    // Architectural reflections, with a different offset on each pane.
    vec2 cityUv=vec2(atan(R.x,R.z)*18.+id,R.y*5.+suite*.038);
    float silhouette=hash(vec2(floor(cityUv.x),id))*.97-.02;
    float other=1.-smoothstep(silhouette-.01,silhouette+.01,cityUv.y+wp.y*.017);
    float bar=step(.927,hash(floor(cityUv*vec2(8.,18.))));
    sky=mix(sky,vec3(.015,.04,.072)+bar*vec3(.17,.146,.089)*fine,.78*other);
    float frame=aaBox(f.y,.46,dp.y);
    vec3 win=sky*(.27+.69*shine)*(.48+.52*h)+base*(.22+suite*.21)*h;
    win+=vec3(.18,.58,.93)*.063*step(.976,floorId);
    vec3 concrete=col*(.29+frame*.18);
    vec3 skin=mix(concrete,win,panes);
    skin+=interior*lamp*panes*(.96-.50*blind)*(.73+.51*floorId)
      *(.43+.57*step(.18+.26*hash(i+92.),f.y))
      *(1.-.55*step(.49,suite)*step(.86,fract(f.x*4.)));
    skin+=vec3(1.,.84,.66)*lamp*panes*smoothstep(.72,.79,f.y)*.33;
    skin+=base*max(0.,.09-abs(f.y-.89))*2.5*lit;
    float macro=hash(floor(i/vec2(7.,3.))+id);
    return mix((concrete*.26+win*.74)+vec3(.99,.79,.58)*(.029+.087*macro),skin,fine);
}
void main(){
    if(reflected>.5 && wp.y<-.006)discard;
    vec3 N=normalize(wn);
    vec3 V=normalize(cameraPosition-wp);
    if(dot(V,N)<0.)N=-N;
    vec3 R=reflect(-V,N);
    float ndl=max(dot(N,sundir),0.);
    float lit=shadeAt(wp+.044*N);
    float h=smoothstep(-1.,17.,wp.y);
    float ao=.61+.39*h;
    float hemi=sat(N.y*.5+.5);
    float fres=pow(sat(1.-abs(dot(N,V))),4.);
    vec3 amb=mix(vec3(.093,.111,.19),vec3(.31,.414,.64),hemi)*ao;
    vec3 key=vec3(1.29,.69,.395)*ndl*lit;
    vec3 c=base*(amb+key);
    float kind=prop.x;
    if(kind<.5){
        c+=env(R)*(.026+.13*fres)*ao;
        c+=vec3(1.,.76,.53)*pow(sat(dot(R,sundir)),42.)*.82*lit;
    }else if(kind<1.5){
        c=facade(c,N,V,R,lit);
    }else if(kind<2.5){
        c=base*prop.y*(1.+prop.z*sin(clock*3.6+wp.y*.8));
    }else if(kind<3.5){
        float n=noise(wp.xz*1.15+wp.y*4.);
        float geode=wp.y*.174+.38*noise(wp.xz*.088);
        float seam=smoothstep(.66,.84,fract(geode));
        c*=.52+.67*n;
        c+=vec3(.061,.049,.059)*seam*(.56+.44*noise(wp.xz*1.7));
        c*=.84+.43*step(.49,noise(vec2(floor(geode),3.7)));
        c+=vec3(.002,.061,.113)*exp(-abs(wp.y+7.)*1.4);
        c+=vec3(.016,.03,.069)*smoothstep(-63.,-8.,wp.y);
    }else if(kind<4.5){
        vec2 lane=tex*vec2(1.,1.);
        c+=.038*noise(lane*22.);
        c*=.79+.21*smoothstep(.0,.04,min(fract(lane.x),fract(lane.y)));
    }else if(kind<5.5){
        c=mix(c,env(R)*base,.58)+base*fres*.4;
        c+=vec3(1.3,.81,.46)*pow(sat(dot(R,sundir)),130.)*lit;
    }else if(kind<6.5){
        c*=.76+.38*noise(wp.xz*9.+wp.y*13.);
        c+=base*(.25+.29*max(0.,dot(-N,sundir)))*(.6+hemi);
    }
    gl_FragColor=vec4(mist(c,wp,.00036),1.);
}
`;
export const material=new T.ShaderMaterial({uniforms:u,vertexShader:vs,fragmentShader:fs,side:T.DoubleSide});
export function shadows(renderer,blocks,quality){
    const n=quality?4096:2048;
    const target=new T.WebGLRenderTarget(n,n,{depthTexture:new T.DepthTexture(n,n)});
    const light=new T.OrthographicCamera(-121,121,121,-121,1,480);
    light.position.copy(sun).multiplyScalar(218);
    light.lookAt(0,0,0);light.updateMatrixWorld();
    const depth=new T.MeshBasicMaterial({side:T.DoubleSide});
    const s=new T.Scene();
    s.overrideMaterial=depth;s.add(blocks);
    renderer.setRenderTarget(target);renderer.render(s,light);renderer.setRenderTarget(null);
    u.lightCam.value.multiplyMatrices(light.projectionMatrix,light.matrixWorldInverse);
    u.shade.value=target.depthTexture;
    return target;
}
