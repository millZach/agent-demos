// Three sun cascades on top of three's SunLight: two follow the view, the third is fixed over the whole island.
// Filtering is a noise-free 5x5 (nine hardware taps), so grazing light leaves no grain.
import * as THREE from 'three';
import { SUN_DIR } from './atmosphere.js';

const COUNT = 3;
const _orient = new THREE.Matrix4(), _viewToLight = new THREE.Matrix4(), _dir = new THREE.Vector3(), _up = new THREE.Vector3(), _zero = new THREE.Vector3(), _c = new THREE.Vector3();
const _near = [0, 1, 2, 3].map(() => new THREE.Vector3()), _far = [0, 1, 2, 3].map(() => new THREE.Vector3()), _corners = [...Array(8)].map(() => new THREE.Vector3());

// the whole-island pass skips anything marked userData.farShadow = false
class FarFrustum extends THREE.Frustum {
  intersectsObject(object) { return this.skip || object.userData.farShadow === false ? false : super.intersectsObject(object); }
}

const FILTER = /* glsl */ `
#if defined( SHADOWMAP_TYPE_PCF )
float sakuraSunShadow( sampler2DShadow map, vec2 mapSize, float intensity, float bias, float radius, vec4 coord ) {
  coord.xyz /= coord.w;
  coord.z += bias;
  if ( coord.x < 0.0 || coord.x > 1.0 || coord.y < 0.0 || coord.y > 1.0 || coord.z > 1.0 ) return 1.0;
  vec2 size = vec2( textureSize( map, 0 ) ), texel = 1.0 / size;
  vec2 uv = coord.xy * size;
  vec2 base = floor( uv + 0.5 );
  float s = uv.x + 0.5 - base.x, t = uv.y + 0.5 - base.y;
  base = ( base - 0.5 ) * texel;
  vec3 uw = vec3( 4.0 - 3.0 * s, 7.0, 1.0 + 3.0 * s ), vw = vec3( 4.0 - 3.0 * t, 7.0, 1.0 + 3.0 * t );
  vec3 u = vec3( ( 3.0 - 2.0 * s ) / uw.x - 2.0, ( 3.0 + s ) / uw.y, s / uw.z + 2.0 );
  vec3 v = vec3( ( 3.0 - 2.0 * t ) / vw.x - 2.0, ( 3.0 + t ) / vw.y, t / vw.z + 2.0 );
  float sum = 0.0;
  for ( int j = 0; j < 3; j ++ ) for ( int i = 0; i < 3; i ++ )
    sum += uw[ i ] * vw[ j ] * texture( map, vec3( base + vec2( u[ i ], v[ j ] ) * texel, coord.z ) );
  return mix( 1.0, sum / 144.0, intensity );
}
#else
#define sakuraSunShadow getShadow
#endif
`;

export function patchShadowChunk() {
  let c = THREE.ShaderChunk.shadowmap_pars_fragment;
  if (c.includes('#define SUN_LIGHT_CASCADES 3')) return;
  const swap = (a, b) => { if (!c.includes(a)) throw new Error(`shadow patch: missing "${a}"`); c = c.replace(a, b); };
  swap('#define SUN_LIGHT_CASCADES 2', '#define SUN_LIGHT_CASCADES 3');
  // offset along the triangle's own normal (smoothed vertex normals push the lookup sideways and band grazing faces)
  swap('vec4 shadowWorldPosition = vec4( vSunShadowWorldPosition.xyz + vSunShadowWorldNormal * sunLightShadow.shadowNormalBias, 1.0 );', `vec3 faceN = cross( dFdx( vSunShadowWorldPosition.xyz ), dFdy( vSunShadowWorldPosition.xyz ) );
			faceN = dot( faceN, faceN ) > 0.0 ? normalize( faceN ) : normalize( vSunShadowWorldNormal );
			faceN *= dot( faceN, vec3(${SUN_DIR.x.toFixed(4)},${SUN_DIR.y.toFixed(4)},${SUN_DIR.z.toFixed(4)}) ) < 0.0 ? -1.0 : 1.0;`);
  // thin materials (petals, leaves, cloth) look past 0.7 m of their own canopy, which also removes grazing-angle noise
  const push = `vec3(${(SUN_DIR.x * 0.7).toFixed(3)},${(SUN_DIR.y * 0.7).toFixed(3)},${(SUN_DIR.z * 0.7).toFixed(3)})`;
  swap('sunShadowMatrix[ cascadeOffset + i ] * shadowWorldPosition', `sunShadowMatrix[ cascadeOffset + i ] * vec4( vSunShadowWorldPosition.xyz + faceN * ( cascade.w * 1.3 )\n#ifdef TRANSLUCENCY\n + ${push}\n#endif\n , 1.0 )`);
  swap('float cascadeShadow = getShadow(', 'float cascadeShadow = sakuraSunShadow(');
  swap('float getSunShadow(', `${FILTER}\n\t\tfloat getSunShadow(`);
  THREE.ShaderChunk.shadowmap_pars_fragment = c;
}

export class IslandSunShadow extends THREE.LightShadow {
  constructor() {
    super(new THREE.OrthographicCamera());
    this.focus = 60;
    this.boundsMin = new THREE.Vector3(-440, -200, -390);
    this.boundsMax = new THREE.Vector3(440, 210, 440);
    this._cameras = [];
    this._matrices = [];
    this._frustums = [];
    this._cascadeData = [];
    this._viewportCount = COUNT;
    this._frameExtents.set(2, 2);
    for (let i = 0; i < COUNT; i++) {
      this._cameras.push(new THREE.OrthographicCamera());
      this._matrices.push(new THREE.Matrix4());
      this._frustums.push(i === 2 ? new FarFrustum() : new THREE.Frustum());
      this._cascadeData.push(new THREE.Vector4());
    }
    while (this._viewports.length < COUNT) this._viewports.push(new THREE.Vector4());
  }
  /**
   * The third cascade covers the whole island and never follows the view, and the things that move in it are too
   * far off to be seen stepping. So it is redrawn 15 times a second (and after a jump of the camera or the clock),
   * not every frame: its part of the map is left as it was and nothing is submitted to it.
   * A captured frame must not depend on which frames were drawn before it, so there `everyFrame` is set.
   */
  refreshFar(t, eye) {
    const due = this.everyFrame || !this.map || this.map !== this._farMap || !(t >= this._farTime && t - this._farTime < 1 / 15) || eye.distanceToSquared(this._farEye) > 36;
    this._frustums[2].skip = !due;
    if (due) { this._farMap = this.map; this._farTime = t; (this._farEye ??= new THREE.Vector3()).copy(eye); }
    if (!this.map) return;
    // the two near cascades share the lower half of the map
    this.map.scissorTest = !due;
    if (!due) this.map.scissor.set(0, 0, this.map.width, this.map.height / 2);
  }
  getCamera(i = 0) { return this._cameras[i]; }
  getMatrix(i = 0) { return this._matrices[i]; }
  getFrustum(i = 0) { return this._frustums[i]; }

  updateMatrices(light, view) {
    if (!view) return;
    const inset = 4 / this.mapSize.x;
    // viewports in tile units: two square cascades on top, one double-width cascade below
    this._viewports[0].set(inset, inset, 1 - 2 * inset, 1 - 2 * inset);
    this._viewports[1].set(1 + inset, inset, 1 - 2 * inset, 1 - 2 * inset);
    this._viewports[2].set(inset, 1 + inset, 2 - 2 * inset, 1 - 2 * inset);

    _dir.setFromMatrixPosition(light.matrixWorld).negate().normalize();
    _orient.lookAt(_zero.set(0, 0, 0), _dir, _up.set(0, 1, 0));
    const toLight = _orient.clone().transpose();

    // island bounds in light space
    const min = new THREE.Vector3(Infinity, Infinity, Infinity), max = min.clone().negate();
    for (let i = 0; i < 8; i++) {
      _c.set(i & 1 ? this.boundsMax.x : this.boundsMin.x, i & 2 ? this.boundsMax.y : this.boundsMin.y, i & 4 ? this.boundsMax.z : this.boundsMin.z).applyMatrix4(toLight);
      min.min(_c); max.max(_c);
    }
    const ceiling = max.z + 5;

    const near = view.near;
    const s1 = THREE.MathUtils.clamp(this.focus * 1.25 + 12, 26, 100);
    const s2 = THREE.MathUtils.clamp(this.focus * 1.6 + 100, 140, 300);
    const fade0 = s1 - 0.15 * (s1 - near), fade1 = s2 - 0.15 * (s2 - s1);
    const slices = [[near, s1], [fade0, s2]];

    _viewToLight.copy(toLight).multiply(view.matrixWorld);
    const inv = view.projectionMatrixInverse;
    for (let i = 0; i < 4; i++) {
      _near[i].set(i < 2 ? 1 : -1, i === 0 || i === 3 ? 1 : -1, -1).applyMatrix4(inv);
      _far[i].copy(_near[i]).multiplyScalar(s2 / near);
      _near[i].applyMatrix4(_viewToLight);
      _far[i].applyMatrix4(_viewToLight);
    }

    for (let c = 0; c < COUNT; c++) {
      let left, right, top, bottom, z;
      let texel;
      const vp = this._viewports[c];
      const rx = this.mapSize.x * vp.z, ry = this.mapSize.y * vp.w;
      if (c < 2) {
        const [a, b] = slices[c];
        _c.set(0, 0, 0);
        let lowest = Infinity;
        for (let j = 0; j < 4; j++) {
          _corners[j * 2].lerpVectors(_near[j], _far[j], (a - near) / (s2 - near));
          _corners[j * 2 + 1].lerpVectors(_near[j], _far[j], (b - near) / (s2 - near));
          _c.add(_corners[j * 2]).add(_corners[j * 2 + 1]);
        }
        _c.multiplyScalar(1 / 8);
        let r2 = 0;
        for (let j = 0; j < 8; j++) { r2 = Math.max(r2, _corners[j].distanceToSquared(_c)); lowest = Math.min(lowest, _corners[j].z); }
        const r = Math.ceil(Math.sqrt(r2) * 1.02);
        texel = (2 * r) / rx;
        const cx = Math.round(_c.x / texel) * texel, cy = Math.round(_c.y / texel) * texel;
        left = cx - r; right = cx + r; bottom = cy - r; top = cy + r;
        z = lowest - 5;
      } else {
        left = min.x; right = max.x; bottom = min.y; top = max.y; z = min.z - 5;
        texel = Math.max((right - left) / rx, (top - bottom) / ry);
      }
      const cam = this._cameras[c];
      cam.position.set(0, 0, ceiling).applyMatrix4(_orient);
      cam.quaternion.setFromRotationMatrix(_orient);
      cam.left = left; cam.right = right; cam.top = top; cam.bottom = bottom;
      cam.near = 0.5;
      cam.far = Math.max(10, ceiling - z);
      cam.updateProjectionMatrix();
      cam.updateMatrixWorld();
      this._updateMatrix(cam, this._matrices[c], this._frustums[c], vp);
      const data = this._cascadeData[c];
      if (c === 0) data.set(-1e10, s1, fade0, 0);
      else if (c === 1) data.set(fade0, s2, fade1, 0);
      else data.set(fade1, 2e10, 1.9e10, 0);
      data.w = texel * 2.1 + 0.018; // normal offset in metres for this cascade
    }
  }
}
