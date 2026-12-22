// Optional depth of field: half-resolution bokeh gather with foreground spill. Off unless a focus is set.
import * as THREE from 'three';

const VERT = 'varying vec2 vUv; void main(){ vUv=uv; gl_Position=vec4(position.xy,0.0,1.0); }';
const make = (frag, uniforms) => new THREE.ShaderMaterial({ vertexShader: VERT, fragmentShader: `varying vec2 vUv;\n${frag}`, uniforms, depthTest: false, depthWrite: false });

// signed blur diameter in full-resolution pixels: negative in front of the focus plane
const COC = /* glsl */ `
uniform sampler2D tDepth; uniform mat4 uProjInv; uniform float uFocus, uAperture, uMax;
float cocAt(vec2 uv){
  ivec2 size=textureSize(tDepth,0);
  float d=texelFetch(tDepth, clamp(ivec2(uv*vec2(size)), ivec2(0), size-1), 0).x;
  vec4 p=uProjInv*vec4(uv*2.0-1.0, d*2.0-1.0, 1.0);
  float z=d<0.99999 ? -p.z/p.w : 1e5;
  return clamp(uAperture*(1.0-uFocus/max(z,0.1)), -1.0, 1.0)*uMax;
}`;
const PREP = /* glsl */ `
uniform sampler2D tColor; uniform vec2 uTexel;
${COC}
void main(){
  vec3 col=vec3(0.0); float weight=0.0, coc=1e5;
  for(int y=0;y<2;y++) for(int x=0;x<2;x++){
    vec2 uv=vUv+(vec2(x,y)-0.5)*uTexel;
    vec3 c=min(texture2D(tColor,uv).rgb, vec3(30.0));
    float k=1.0/(1.0+0.15*max(c.r,max(c.g,c.b)));
    col+=c*k; weight+=k;
    coc=min(coc,cocAt(uv));
  }
  gl_FragColor=vec4(col/weight, coc);
}`;
const GATHER = /* glsl */ `
uniform sampler2D tSrc; uniform vec2 uTexel; uniform float uMax;
float ign(vec2 p){ return fract(52.9829189*fract(dot(p,vec2(0.06711056,0.00583715)))); }
void main(){
  vec4 centre=textureLod(tSrc,vUv,0.0);
  float own=abs(centre.a)*0.25, R=uMax*0.25; // radii in half-resolution pixels
  // every sample is spread over the area of its own blur disc, so both sides of an edge agree
  float total=1.0/max(own*own,1.0), near=0.0;
  vec3 col=centre.rgb*total;
  float rot=ign(gl_FragCoord.xy)*0.9;
  for(int i=0;i<72;i++){
    float r=sqrt((float(i)+0.5)/72.0)*R, a=float(i)*2.399963+rot;
    vec4 s=textureLod(tSrc, vUv+vec2(cos(a),sin(a))*r*uTexel, 0.0);
    float size=abs(s.a)*0.25;
    if(s.a>centre.a) size=min(size, max(own,0.5)*1.25); // blurred background must not wrap over a sharp subject
    float m=smoothstep(r-0.7, r+0.7, size), k=m/max(size*size,1.0);
    col+=s.rgb*k; total+=k;
    if(s.a<0.0) near=max(near, m*-s.a);
  }
  gl_FragColor=vec4(col/total, near);
}`;
const APPLY = /* glsl */ `
uniform sampler2D tColor, tBlur;
${COC}
void main(){
  vec3 sharp=texture2D(tColor,vUv).rgb; vec4 blur=texture2D(tBlur,vUv);
  float k=smoothstep(0.8, 2.6, max(abs(cocAt(vUv))*0.5, blur.a*0.5));
  gl_FragColor=vec4(mix(sharp, blur.rgb, k), 1.0);
}`;

export function createDof() {
  const u = (value = null) => ({ value });
  const shared = { tDepth: u(), uProjInv: u(new THREE.Matrix4()), uFocus: u(20), uAperture: u(0.6), uMax: u(24) };
  const prep = make(PREP, { ...shared, tColor: u(), uTexel: u(new THREE.Vector2()) });
  const gather = make(GATHER, { tSrc: u(), uTexel: u(new THREE.Vector2()), uMax: shared.uMax });
  const apply = make(APPLY, { ...shared, tColor: u(), tBlur: u() });
  let targets = null;

  return {
    /** Blur `source` by depth and return the texture to use instead of it. focus = {distance, aperture, maxBlur}. */
    render(pass, source, depth, camera, focus, width, height) {
      if (!targets || targets[2].width !== width || targets[2].height !== height) {
        targets?.forEach((t) => t.dispose());
        const rt = (w, h) => new THREE.WebGLRenderTarget(Math.max(1, w), Math.max(1, h), { type: THREE.HalfFloatType, depthBuffer: false });
        targets = [rt(width >> 1, height >> 1), rt(width >> 1, height >> 1), rt(width, height)];
      }
      const [half, blurred, out] = targets;
      shared.tDepth.value = depth;
      shared.uProjInv.value.copy(camera.projectionMatrixInverse);
      shared.uFocus.value = focus.distance;
      shared.uAperture.value = focus.aperture;
      shared.uMax.value = (focus.maxBlur * height) / 1080;
      prep.uniforms.tColor.value = source;
      prep.uniforms.uTexel.value.set(1 / width, 1 / height);
      pass(prep, half);
      gather.uniforms.tSrc.value = half.texture;
      gather.uniforms.uTexel.value.set(1 / half.width, 1 / half.height);
      pass(gather, blurred);
      apply.uniforms.tColor.value = source;
      apply.uniforms.tBlur.value = blurred.texture;
      pass(apply, out);
      return out.texture;
    },
  };
}
