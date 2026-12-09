import * as THREE from 'three';
import { Rng } from './rng';

/**
 * Backdrop and lighting for the film: a procedural nebula with a hard sun, an HDR starfield, an
 * optional planet, and the key / fill / rim lights. The backdrop follows the camera, so it sits at
 * infinity and only rotates, which is what gives foreground ships their parallax against it.
 */

const SKY_VERT = /* glsl */ `
  varying vec3 vDir;
  void main() {
    vDir = position;
    vec4 mv = modelViewMatrix * vec4(position, 1.0);
    gl_Position = projectionMatrix * mv;
  }
`;

const SKY_FRAG = /* glsl */ `
  uniform vec3 uSunDir;
  uniform vec3 uSunColor;
  uniform vec3 uColA;
  uniform vec3 uColB;
  uniform vec3 uColC;
  uniform float uGain;
  uniform float uSunGain;
  varying vec3 vDir;

  float hash3(vec3 p) {
    p = fract(p * 0.3183099 + vec3(0.71, 0.113, 0.419));
    p *= 17.0;
    return fract(p.x * p.y * p.z * (p.x + p.y + p.z));
  }
  float noise(vec3 x) {
    vec3 i = floor(x);
    vec3 f = fract(x);
    f = f * f * (3.0 - 2.0 * f);
    return mix(
      mix(mix(hash3(i), hash3(i + vec3(1, 0, 0)), f.x), mix(hash3(i + vec3(0, 1, 0)), hash3(i + vec3(1, 1, 0)), f.x), f.y),
      mix(mix(hash3(i + vec3(0, 0, 1)), hash3(i + vec3(1, 0, 1)), f.x), mix(hash3(i + vec3(0, 1, 1)), hash3(i + vec3(1, 1, 1)), f.x), f.y),
      f.z);
  }
  float fbm(vec3 p) {
    float a = 0.5;
    float s = 0.0;
    for (int i = 0; i < 6; i++) {
      s += a * noise(p);
      p = p * 2.03 + vec3(11.7, 3.1, 7.3);
      a *= 0.5;
    }
    return s;
  }

  void main() {
    vec3 d = normalize(vDir);
    // Domain-warped cloud field gives filaments instead of blobs.
    vec3 q = d * 1.7;
    vec3 w = vec3(fbm(q + 3.1), fbm(q + vec3(5.2, 1.3, 9.4)), fbm(q + vec3(8.3, 2.8, 4.1)));
    float n = fbm(q * 1.2 + w * 1.6);
    float m = fbm(q * 2.6 - w * 1.1 + 14.0);

    // A broad band across the sky concentrates the nebula, leaving deep black elsewhere.
    vec3 bandN = normalize(vec3(0.32, 0.9, -0.28));
    float band = exp(-pow(dot(d, bandN) * 2.1, 2.0));
    float cloud = smoothstep(0.36, 0.84, n) * (0.4 + 0.6 * band);
    float wisps = smoothstep(0.5, 0.92, m) * band;

    vec3 base = vec3(0.0035, 0.0055, 0.012);
    vec3 col = base;
    col += uColA * cloud * 0.3;
    col += uColB * wisps * 0.16 * (0.4 + n);
    col += uColC * pow(cloud, 3.0) * 0.1;
    // Dark dust lanes cut into the brightest parts.
    float dust = smoothstep(0.55, 0.8, fbm(q * 3.4 + w * 2.0 + 31.0));
    col *= 1.0 - 0.6 * dust * cloud;

    float sd = max(dot(d, uSunDir), 0.0);
    // A crisp disc under a tight corona; bloom supplies the rest of the glare.
    float disc = smoothstep(0.99982, 0.99992, sd);
    vec3 sun = uSunColor * (disc * 11.0 + pow(sd, 1400.0) * 0.4 + pow(sd, 70.0) * 0.035 + pow(sd, 6.0) * 0.012);
    gl_FragColor = vec4(col * uGain + sun * uSunGain, 1.0);
  }
`;

const STAR_VERT = /* glsl */ `
  attribute float aSize;
  attribute vec3 aColor;
  varying vec3 vColor;
  void main() {
    vColor = aColor;
    vec4 mv = modelViewMatrix * vec4(position, 1.0);
    gl_Position = projectionMatrix * mv;
    gl_PointSize = aSize;
  }
`;

const STAR_FRAG = /* glsl */ `
  varying vec3 vColor;
  void main() {
    vec2 p = gl_PointCoord * 2.0 - 1.0;
    float r2 = dot(p, p);
    if (r2 > 1.0) discard;
    float a = exp(-r2 * 5.5);
    gl_FragColor = vec4(vColor * a, 1.0);
  }
`;

const PLANET_VERT = /* glsl */ `
  varying vec3 vN;
  varying vec3 vP;
  varying vec3 vView;
  void main() {
    vP = position;
    vN = normalize(mat3(modelMatrix) * normal);
    vec4 wp = modelMatrix * vec4(position, 1.0);
    vView = normalize(cameraPosition - wp.xyz);
    gl_Position = projectionMatrix * viewMatrix * wp;
  }
`;

const PLANET_FRAG = /* glsl */ `
  uniform vec3 uSunDir;
  uniform vec3 uTintA;
  uniform vec3 uTintB;
  uniform vec3 uAtmo;
  varying vec3 vN;
  varying vec3 vP;
  varying vec3 vView;
  float hash(vec2 p) { return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
  float vnoise(vec2 p) {
    vec2 i = floor(p);
    vec2 f = fract(p);
    f = f * f * (3.0 - 2.0 * f);
    return mix(mix(hash(i), hash(i + vec2(1, 0)), f.x), mix(hash(i + vec2(0, 1)), hash(i + vec2(1, 1)), f.x), f.y);
  }
  void main() {
    vec3 n = normalize(vN);
    vec3 p = normalize(vP);
    float lat = p.y * 9.0 + vnoise(vec2(p.x * 3.0, p.z * 3.0)) * 1.4;
    float bands = 0.5 + 0.5 * sin(lat * 2.2 + vnoise(vec2(lat * 0.7, p.x * 2.0)) * 3.0);
    float fine = vnoise(vec2(atan(p.z, p.x) * 6.0, lat * 3.0));
    vec3 albedo = mix(uTintA, uTintB, bands) * (0.8 + 0.4 * fine);
    float ndl = dot(n, uSunDir);
    float day = smoothstep(-0.08, 0.45, ndl);
    float rim = pow(1.0 - max(dot(n, normalize(vView)), 0.0), 2.6);
    vec3 col = albedo * day * 0.26;
    col += uAtmo * rim * smoothstep(-0.3, 0.35, ndl) * 0.55;
    gl_FragColor = vec4(col, 1.0);
  }
`;

const DUST_VERT = /* glsl */ `
  uniform vec3 uCam;
  uniform float uBox;
  uniform float uSize;
  uniform float uPx;
  attribute float aSeed;
  varying float vFade;
  void main() {
    // Wrap every mote into a cube centred on the camera: an endless field with no state, so the
    // same instant always draws the same motes.
    vec3 p = mod(position - uCam + uBox * 0.5, uBox) - uBox * 0.5 + uCam;
    vec4 mv = viewMatrix * vec4(p, 1.0);
    float d = -mv.z;
    float edge = 1.0 - smoothstep(uBox * 0.34, uBox * 0.5, length(p - uCam));
    vFade = edge * smoothstep(1.5, 9.0, d) * (0.35 + 0.65 * aSeed);
    gl_Position = projectionMatrix * mv;
    gl_PointSize = clamp(uSize * uPx * (0.5 + aSeed) / max(d, 0.1), 1.0, 9.0);
  }
`;

const DUST_FRAG = /* glsl */ `
  uniform vec3 uColor;
  varying float vFade;
  void main() {
    vec2 p = gl_PointCoord * 2.0 - 1.0;
    float r2 = dot(p, p);
    if (r2 > 1.0) discard;
    gl_FragColor = vec4(uColor * vFade * exp(-r2 * 3.0), 1.0);
  }
`;

export interface SkyOptions {
  seed?: number;
  sunDir?: THREE.Vector3;
}

export class FilmSky {
  /** Follows the camera: everything inside sits at infinity. */
  readonly backdrop = new THREE.Group();
  readonly lights = new THREE.Group();
  readonly sun: THREE.DirectionalLight;
  readonly fill: THREE.DirectionalLight;
  readonly rim: THREE.DirectionalLight;
  readonly hemi: THREE.HemisphereLight;
  readonly sunDir = new THREE.Vector3();
  readonly planet: THREE.Mesh;
  private readonly skyMat: THREE.ShaderMaterial;
  private readonly planetMat: THREE.ShaderMaterial;
  private readonly dust: THREE.Points;
  private readonly dustMat: THREE.ShaderMaterial;
  private envRT: THREE.WebGLRenderTarget | null = null;
  /** Output height in pixels, for sizing dust. */
  pixelHeight = 1350;

  constructor(private readonly scene: THREE.Scene, renderer: THREE.WebGLRenderer, opts: SkyOptions = {}) {
    const rng = new Rng(opts.seed ?? 20261207);
    this.sunDir.copy(opts.sunDir ?? new THREE.Vector3(0.55, 0.42, 0.72)).normalize();

    this.skyMat = new THREE.ShaderMaterial({
      uniforms: {
        uSunDir: { value: this.sunDir.clone() },
        uSunColor: { value: new THREE.Color(1.0, 0.9, 0.76) },
        uColA: { value: new THREE.Color(0.07, 0.42, 0.66) },
        uColB: { value: new THREE.Color(0.5, 0.22, 0.62) },
        uColC: { value: new THREE.Color(1.0, 0.62, 0.38) },
        uGain: { value: 1.0 },
        uSunGain: { value: 1.0 },
      },
      vertexShader: SKY_VERT,
      fragmentShader: SKY_FRAG,
      side: THREE.BackSide,
      depthWrite: false,
      depthTest: true,
      toneMapped: false,
    });
    const sky = new THREE.Mesh(new THREE.IcosahedronGeometry(110, 4), this.skyMat);
    sky.renderOrder = -100;
    sky.frustumCulled = false;
    sky.userData.noAO = true;
    sky.name = 'FilmSkyDome';
    this.backdrop.add(sky);

    // Stars: three magnitude classes; the brightest carry enough energy to bloom.
    const count = 7000;
    const pos = new Float32Array(count * 3);
    const col = new Float32Array(count * 3);
    const size = new Float32Array(count);
    const dir = { x: 0, y: 0, z: 0 };
    for (let i = 0; i < count; i++) {
      rng.unitVector(dir);
      pos[i * 3] = dir.x * 90;
      pos[i * 3 + 1] = dir.y * 90;
      pos[i * 3 + 2] = dir.z * 90;
      const mag = rng.next();
      const bright = mag > 0.985 ? 3.2 + rng.next() * 3.0 : mag > 0.9 ? 1.1 + rng.next() * 1.2 : 0.18 + rng.next() * 0.55;
      const tint = rng.next();
      const r = tint < 0.6 ? 0.9 : tint < 0.85 ? 0.72 : 1.0;
      const g = tint < 0.6 ? 0.94 : tint < 0.85 ? 0.86 : 0.86;
      const b = tint < 0.6 ? 1.0 : tint < 0.85 ? 1.0 : 0.68;
      col[i * 3] = r * bright;
      col[i * 3 + 1] = g * bright;
      col[i * 3 + 2] = b * bright;
      size[i] = mag > 0.985 ? 4.6 + rng.next() * 1.8 : mag > 0.9 ? 3.0 + rng.next() * 1.0 : 1.9 + rng.next() * 0.9;
    }
    const starGeo = new THREE.BufferGeometry();
    starGeo.setAttribute('position', new THREE.BufferAttribute(pos, 3));
    starGeo.setAttribute('aColor', new THREE.BufferAttribute(col, 3));
    starGeo.setAttribute('aSize', new THREE.BufferAttribute(size, 1));
    const stars = new THREE.Points(
      starGeo,
      new THREE.ShaderMaterial({
        vertexShader: STAR_VERT,
        fragmentShader: STAR_FRAG,
        blending: THREE.AdditiveBlending,
        depthWrite: false,
        depthTest: true,
        transparent: true,
        toneMapped: false,
      })
    );
    stars.frustumCulled = false;
    stars.renderOrder = -99;
    stars.name = 'FilmStars';
    this.backdrop.add(stars);

    this.planetMat = new THREE.ShaderMaterial({
      uniforms: {
        uSunDir: { value: this.sunDir.clone() },
        uTintA: { value: new THREE.Color(0.1, 0.32, 0.4) },
        uTintB: { value: new THREE.Color(0.62, 0.72, 0.7) },
        uAtmo: { value: new THREE.Color(0.25, 0.75, 1.0) },
      },
      vertexShader: PLANET_VERT,
      fragmentShader: PLANET_FRAG,
      depthWrite: false,
      depthTest: true,
      toneMapped: false,
    });
    this.planet = new THREE.Mesh(new THREE.SphereGeometry(1, 96, 64), this.planetMat);
    this.planet.renderOrder = -98;
    this.planet.frustumCulled = false;
    this.planet.userData.noAO = true;
    this.planet.name = 'FilmPlanet';
    this.planet.visible = false;
    this.backdrop.add(this.planet);

    this.backdrop.name = 'FilmBackdrop';
    scene.add(this.backdrop);

    // Sunlit dust motes: the cheapest strong cue for speed and depth there is.
    const dustCount = 2600;
    const dpos = new Float32Array(dustCount * 3);
    const dseed = new Float32Array(dustCount);
    for (let i = 0; i < dustCount; i++) {
      dpos[i * 3] = rng.next() * 400;
      dpos[i * 3 + 1] = rng.next() * 400;
      dpos[i * 3 + 2] = rng.next() * 400;
      dseed[i] = rng.next();
    }
    const dustGeo = new THREE.BufferGeometry();
    dustGeo.setAttribute('position', new THREE.BufferAttribute(dpos, 3));
    dustGeo.setAttribute('aSeed', new THREE.BufferAttribute(dseed, 1));
    this.dustMat = new THREE.ShaderMaterial({
      uniforms: {
        uCam: { value: new THREE.Vector3() },
        uBox: { value: 400 },
        uSize: { value: 0.5 },
        uPx: { value: 1200 },
        uColor: { value: new THREE.Color(0.55, 0.62, 0.7) },
      },
      vertexShader: DUST_VERT,
      fragmentShader: DUST_FRAG,
      blending: THREE.AdditiveBlending,
      depthWrite: false,
      depthTest: true,
      transparent: true,
      toneMapped: false,
    });
    this.dust = new THREE.Points(dustGeo, this.dustMat);
    this.dust.frustumCulled = false;
    this.dust.renderOrder = 5;
    this.dust.name = 'FilmDust';
    this.dust.visible = false;
    scene.add(this.dust);

    this.sun = new THREE.DirectionalLight(0xfff0dc, 2.05);
    this.sun.position.copy(this.sunDir).multiplyScalar(1000);
    this.fill = new THREE.DirectionalLight(0x6fb6ff, 0.42);
    this.fill.position.set(-0.7, -0.35, -0.5).multiplyScalar(1000);
    this.rim = new THREE.DirectionalLight(0xbfe4ff, 0.9);
    this.rim.position.set(-0.45, 0.5, -0.74).multiplyScalar(1000);
    this.hemi = new THREE.HemisphereLight(0x9fb8d8, 0x1a1420, 0.22);
    this.lights.add(this.sun, this.fill, this.rim, this.hemi);
    this.lights.name = 'FilmLights';
    scene.add(this.lights);

    this.buildEnvironment(renderer);
  }

  /** Place the planet on the sky. `radius` is angular size as a fraction of distance. */
  setPlanet(dir: THREE.Vector3 | null, radius = 0.5): void {
    if (!dir) {
      this.planet.visible = false;
      return;
    }
    this.planet.visible = true;
    this.planet.position.copy(dir).normalize().multiplyScalar(60);
    this.planet.scale.setScalar(60 * radius);
    this.planet.rotation.set(0.35, 0.6, 0.18);
  }

  /**
   * Turn the dust field on. `box` is the side of the wrapping cube around the camera (bigger for
   * faster shots), `size` the mote diameter in world units, `brightness` its HDR level.
   */
  setDust(brightness: number, box = 400, size = 0.5): void {
    this.dust.visible = brightness > 0;
    (this.dustMat.uniforms.uColor.value as THREE.Color).setRGB(0.55 * brightness, 0.62 * brightness, 0.7 * brightness);
    this.dustMat.uniforms.uBox.value = box;
    this.dustMat.uniforms.uSize.value = size;
    this.dust.scale.setScalar(box / 400);
  }

  /**
   * Scale the sun, fill, rim and sky light together: 1 in open space, toward 0 for craft flying
   * inside a structure that shades them.
   */
  setKey(k: number): void {
    this.sun.intensity = 2.05 * k;
    this.fill.intensity = 0.42 * k;
    this.rim.intensity = 0.9 * k;
    this.hemi.intensity = 0.22 * k;
    this.scene.environmentIntensity = 0.55 * (0.25 + 0.75 * k);
  }

  setNebula(a: number, b: number, c: number, gain = 1): void {
    (this.skyMat.uniforms.uColA.value as THREE.Color).setHex(a);
    (this.skyMat.uniforms.uColB.value as THREE.Color).setHex(b);
    (this.skyMat.uniforms.uColC.value as THREE.Color).setHex(c);
    this.skyMat.uniforms.uGain.value = gain;
  }

  /** Call before every render sample. */
  follow(camera: THREE.Camera): void {
    this.backdrop.position.copy(camera.position);
    // Scale the unit backdrop out toward the far plane so it never clips nearer geometry.
    const cam = camera as THREE.PerspectiveCamera;
    const far = cam.far ?? 9000;
    this.backdrop.scale.setScalar(far / 150);
    if (this.dust.visible) {
      (this.dustMat.uniforms.uCam.value as THREE.Vector3).copy(camera.position);
      // Pixels per world unit at one unit of depth, so motes keep their true size at any lens.
      this.dustMat.uniforms.uPx.value = this.pixelHeight / (2 * Math.tan(THREE.MathUtils.degToRad(cam.fov) / 2));
    }
  }

  /**
   * Reflection environment: the nebula and sun, plus broad soft cards so glossy plastic picks up
   * long clean highlights instead of only a pin-point sun.
   */
  private buildEnvironment(renderer: THREE.WebGLRenderer): void {
    try {
      const pmrem = new THREE.PMREMGenerator(renderer);
      const env = new THREE.Scene();
      const mat = this.skyMat.clone();
      mat.uniforms.uSunDir.value = this.sunDir.clone();
      mat.uniforms.uGain.value = 5.0;
      mat.uniforms.uSunGain.value = 0.06;
      env.add(new THREE.Mesh(new THREE.IcosahedronGeometry(50, 3), mat));
      const card = (color: number, intensity: number, w: number, h: number, dir: THREE.Vector3) => {
        const c = new THREE.Color(color).multiplyScalar(intensity);
        const m = new THREE.Mesh(
          new THREE.PlaneGeometry(w, h),
          new THREE.MeshBasicMaterial({ color: c, side: THREE.DoubleSide, toneMapped: false })
        );
        m.position.copy(dir).normalize().multiplyScalar(30);
        m.lookAt(0, 0, 0);
        env.add(m);
      };
      card(0xfff2e0, 5.5, 34, 20, this.sunDir);
      card(0xcfe6ff, 1.5, 40, 16, new THREE.Vector3(-0.4, 0.85, -0.3));
      card(0x5aa6ff, 0.75, 30, 22, new THREE.Vector3(-0.8, -0.1, -0.55));
      card(0xff7a4a, 0.35, 26, 14, new THREE.Vector3(0.3, -0.85, 0.4));
      this.envRT = pmrem.fromScene(env, 0.035);
      this.scene.environment = this.envRT.texture;
      this.scene.environmentIntensity = 0.55;
      pmrem.dispose();
      mat.dispose();
    } catch {
      // Software GL without float targets: direct lights still carry the look.
    }
  }

  dispose(): void {
    this.backdrop.removeFromParent();
    this.lights.removeFromParent();
    this.envRT?.dispose();
    this.dust.removeFromParent();
    this.dustMat.dispose();
    this.skyMat.dispose();
    this.planetMat.dispose();
  }
}
