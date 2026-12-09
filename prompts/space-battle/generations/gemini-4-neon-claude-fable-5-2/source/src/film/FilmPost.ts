import * as THREE from 'three';
import { EffectComposer } from 'three/examples/jsm/postprocessing/EffectComposer.js';
import { RenderPass } from 'three/examples/jsm/postprocessing/RenderPass.js';
import { GTAOPass } from 'three/examples/jsm/postprocessing/GTAOPass.js';
import { UnrealBloomPass } from 'three/examples/jsm/postprocessing/UnrealBloomPass.js';
import { OutputPass } from 'three/examples/jsm/postprocessing/OutputPass.js';
import { TexturePass } from 'three/examples/jsm/postprocessing/TexturePass.js';
import { ShaderPass } from 'three/examples/jsm/postprocessing/ShaderPass.js';
import { FullScreenQuad } from 'three/examples/jsm/postprocessing/Pass.js';

export interface PostLook {
  exposure: number;
  bloomStrength: number;
  bloomRadius: number;
  bloomThreshold: number;
  aoIntensity: number;
  vignette: number;
  grain: number;
  chroma: number;
  saturation: number;
  contrast: number;
}

export const DEFAULT_LOOK: PostLook = {
  exposure: 0.9,
  bloomStrength: 0.46,
  bloomRadius: 0.55,
  bloomThreshold: 2.1,
  aoIntensity: 0.6,
  vignette: 0.42,
  grain: 0.012,
  chroma: 0.0022,
  saturation: 1.08,
  contrast: 1.06,
};

/** Low-discrepancy sub-pixel offsets in [-0.5, 0.5). */
function halton(index: number, base: number): number {
  let f = 1;
  let r = 0;
  let i = index;
  while (i > 0) {
    f /= base;
    r += f * (i % base);
    i = Math.floor(i / base);
  }
  return r - 0.5;
}

const ACCUM_SHADER = {
  uniforms: { tDiffuse: { value: null as THREE.Texture | null }, uWeight: { value: 1 } },
  vertexShader: /* glsl */ `
    varying vec2 vUv;
    void main() { vUv = uv; gl_Position = vec4(position.xy, 0.0, 1.0); }
  `,
  fragmentShader: /* glsl */ `
    uniform sampler2D tDiffuse;
    uniform float uWeight;
    varying vec2 vUv;
    void main() {
      vec3 c = texture2D(tDiffuse, vUv).rgb;
      // A single runaway specular texel must not smear a white streak across the shutter.
      c = min(c, vec3(24.0));
      gl_FragColor = vec4(c * uWeight, uWeight);
    }
  `,
};

const FINAL_SHADER = {
  uniforms: {
    tDiffuse: { value: null as THREE.Texture | null },
    tOverlay: { value: null as THREE.Texture | null },
    uOverlay: { value: 0 },
    uVignette: { value: 0.4 },
    uGrain: { value: 0.012 },
    uChroma: { value: 0.002 },
    uSaturation: { value: 1.0 },
    uContrast: { value: 1.0 },
    uSeed: { value: 0 },
    uFade: { value: 0 },
    uFadeColor: { value: new THREE.Color(0, 0, 0) },
    uAspect: { value: 0.8 },
  },
  vertexShader: /* glsl */ `
    varying vec2 vUv;
    void main() { vUv = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }
  `,
  fragmentShader: /* glsl */ `
    uniform sampler2D tDiffuse;
    uniform sampler2D tOverlay;
    uniform float uOverlay;
    uniform float uVignette;
    uniform float uGrain;
    uniform float uChroma;
    uniform float uSaturation;
    uniform float uContrast;
    uniform float uSeed;
    uniform float uFade;
    uniform vec3 uFadeColor;
    uniform float uAspect;
    varying vec2 vUv;

    float hash(vec2 p) {
      vec3 p3 = fract(vec3(p.xyx) * 0.1031);
      p3 += dot(p3, p3.yzx + 33.33);
      return fract((p3.x + p3.y) * p3.z);
    }

    void main() {
      vec2 d = vUv - 0.5;
      vec2 dn = vec2(d.x * uAspect, d.y);
      float r2 = dot(dn, dn);
      vec3 c;
      c.g = texture2D(tDiffuse, vUv).g;
      c.r = texture2D(tDiffuse, vUv + d * uChroma * (0.35 + r2 * 4.0)).r;
      c.b = texture2D(tDiffuse, vUv - d * uChroma * (0.35 + r2 * 4.0)).b;

      float luma = dot(c, vec3(0.2126, 0.7152, 0.0722));
      c = mix(vec3(luma), c, uSaturation);
      c = (c - 0.5) * uContrast + 0.5;

      float vig = smoothstep(0.62, 0.08, r2);
      c *= mix(1.0, vig, uVignette);

      c = mix(c, uFadeColor, uFade);

      if (uOverlay > 0.5) {
        vec4 o = texture2D(tOverlay, vUv);
        c = mix(c, o.rgb, o.a);
      }

      // Triangular-distributed grain doubles as dither, so dark gradients never band in 8 bits.
      float n = hash(gl_FragCoord.xy + uSeed * 61.7) + hash(gl_FragCoord.yx * 1.31 + uSeed * 17.3) - 1.0;
      c += n * uGrain;
      gl_FragColor = vec4(clamp(c, 0.0, 1.0), 1.0);
    }
  `,
};

/**
 * Film renderer.
 *
 * Each output frame is the average of several scene renders taken at different instants inside
 * the shutter interval, each with a different sub-pixel jitter. Averaging happens in linear HDR
 * before bloom and tone mapping, so fast lasers and engines leave bright streaks (true motion
 * blur) and every edge is supersampled.
 */
export class FilmPost {
  readonly width: number;
  readonly height: number;
  look: PostLook = { ...DEFAULT_LOOK };

  private readonly sampleComposer: EffectComposer;
  private readonly gtao: GTAOPass | null;
  private readonly accumRT: THREE.WebGLRenderTarget;
  private readonly accumQuad: FullScreenQuad;
  private readonly accumMat: THREE.ShaderMaterial;
  private readonly finalComposer: EffectComposer;
  private readonly bloom: UnrealBloomPass;
  private readonly finalPass: ShaderPass;
  private sampleIndex = 0;
  private samplesThisFrame = 0;

  constructor(
    private readonly renderer: THREE.WebGLRenderer,
    private readonly scene: THREE.Scene,
    private readonly camera: THREE.PerspectiveCamera,
    width: number,
    height: number
  ) {
    this.width = width;
    this.height = height;
    renderer.toneMapping = THREE.ACESFilmicToneMapping;
    renderer.outputColorSpace = THREE.SRGBColorSpace;

    const sampleRT = new THREE.WebGLRenderTarget(width, height, {
      type: THREE.HalfFloatType,
      minFilter: THREE.LinearFilter,
      magFilter: THREE.LinearFilter,
      samples: 0,
    });
    this.sampleComposer = new EffectComposer(renderer, sampleRT);
    this.sampleComposer.setPixelRatio(1);
    this.sampleComposer.setSize(width, height);
    this.sampleComposer.renderToScreen = false;
    this.sampleComposer.addPass(new RenderPass(scene, camera));

    let gtao: GTAOPass | null = null;
    try {
      const aoW = Math.max(1, Math.floor(width * 0.5));
      const aoH = Math.max(1, Math.floor(height * 0.5));
      gtao = new GTAOPass(scene, camera, aoW, aoH);
      gtao.output = GTAOPass.OUTPUT.Default;
      gtao.blendIntensity = this.look.aoIntensity;
      gtao.updateGtaoMaterial({
        radius: 0.22,
        distanceExponent: 1.5,
        thickness: 1.25,
        distanceFallOff: 0.9,
        scale: 1.05,
        samples: 8,
        screenSpaceRadius: true,
      });
      gtao.updatePdMaterial({
        lumaPhi: 10,
        depthPhi: 2.2,
        normalPhi: 3.2,
        radius: 4,
        radiusExponent: 1.5,
        rings: 2,
        samples: 8,
      });
      const origSetSize = gtao.setSize.bind(gtao);
      gtao.setSize = (w: number, h: number) => {
        origSetSize(Math.max(1, Math.floor(w * 0.5)), Math.max(1, Math.floor(h * 0.5)));
      };
      // Sky, glow sprites, streaks and other transparent FX must never write AO depth.
      const gtaoAny = gtao as unknown as {
        _visibilityCache: Map<THREE.Object3D, boolean>;
        overrideVisibility: () => void;
      };
      gtaoAny.overrideVisibility = () => {
        const cache = gtaoAny._visibilityCache;
        this.scene.traverse((object) => {
          cache.set(object, object.visible);
          if (!object.visible) return;
          if (
            (object as THREE.Points).isPoints ||
            (object as THREE.Line).isLine ||
            (object as THREE.Sprite).isSprite ||
            object.userData?.noAO
          ) {
            object.visible = false;
            return;
          }
          const mesh = object as THREE.Mesh;
          if (mesh.isMesh && mesh.material) {
            const mat = Array.isArray(mesh.material) ? mesh.material[0] : mesh.material;
            if (mat && (mat.depthWrite === false || mat.transparent === true)) object.visible = false;
          }
        });
      };
      this.sampleComposer.addPass(gtao);
    } catch {
      gtao = null;
    }
    this.gtao = gtao;

    // Half float: additive blending into it needs no extra extension, and 8 to 16 samples of
    // weight 1/n keep ample precision.
    this.accumRT = new THREE.WebGLRenderTarget(width, height, {
      type: THREE.HalfFloatType,
      minFilter: THREE.LinearFilter,
      magFilter: THREE.LinearFilter,
      depthBuffer: false,
    });
    this.accumMat = new THREE.ShaderMaterial({
      uniforms: THREE.UniformsUtils.clone(ACCUM_SHADER.uniforms),
      vertexShader: ACCUM_SHADER.vertexShader,
      fragmentShader: ACCUM_SHADER.fragmentShader,
      blending: THREE.CustomBlending,
      blendEquation: THREE.AddEquation,
      blendSrc: THREE.OneFactor,
      blendDst: THREE.OneFactor,
      depthTest: false,
      depthWrite: false,
      toneMapped: false,
    });
    this.accumQuad = new FullScreenQuad(this.accumMat);

    const finalRT = new THREE.WebGLRenderTarget(width, height, {
      type: THREE.HalfFloatType,
      minFilter: THREE.LinearFilter,
      magFilter: THREE.LinearFilter,
      depthBuffer: false,
    });
    this.finalComposer = new EffectComposer(renderer, finalRT);
    this.finalComposer.setPixelRatio(1);
    this.finalComposer.setSize(width, height);
    this.finalComposer.addPass(new TexturePass(this.accumRT.texture));
    this.bloom = new UnrealBloomPass(
      new THREE.Vector2(width, height),
      this.look.bloomStrength,
      this.look.bloomRadius,
      this.look.bloomThreshold
    );
    this.finalComposer.addPass(this.bloom);
    this.finalComposer.addPass(new OutputPass());
    this.finalPass = new ShaderPass(FINAL_SHADER);
    this.finalPass.uniforms.uAspect.value = width / height;
    this.finalComposer.addPass(this.finalPass);
  }

  setOverlay(texture: THREE.Texture | null): void {
    this.finalPass.uniforms.tOverlay.value = texture;
    this.finalPass.uniforms.uOverlay.value = texture ? 1 : 0;
  }

  setFade(amount: number, color = 0x000000): void {
    this.finalPass.uniforms.uFade.value = amount;
    (this.finalPass.uniforms.uFadeColor.value as THREE.Color).setHex(color).convertLinearToSRGB();
  }

  /** Start a new output frame that will average `samples` scene renders. */
  beginFrame(samples: number): void {
    this.samplesThisFrame = samples;
    this.sampleIndex = 0;
    const prev = this.renderer.getRenderTarget();
    this.renderer.setRenderTarget(this.accumRT);
    this.renderer.setClearColor(0x000000, 0);
    this.renderer.clear(true, false, false);
    this.renderer.setRenderTarget(prev);
  }

  /** Render the scene as it is right now into the frame's accumulation, with sub-pixel jitter. */
  addSample(frameIndex: number): void {
    const n = this.samplesThisFrame;
    const k = this.sampleIndex++;
    // Offset the sequence per frame so residual jitter noise does not form a fixed pattern.
    const h = 1 + ((frameIndex * 7 + k) % 1021);
    const jx = n > 1 ? halton(h, 2) : 0;
    const jy = n > 1 ? halton(h, 3) : 0;
    this.camera.setViewOffset(this.width, this.height, jx, jy, this.width, this.height);
    if (this.gtao) this.gtao.blendIntensity = this.look.aoIntensity;
    this.sampleComposer.render();
    this.camera.clearViewOffset();

    const prev = this.renderer.getRenderTarget();
    const prevAuto = this.renderer.autoClear;
    this.renderer.autoClear = false;
    this.accumMat.uniforms.tDiffuse.value = this.sampleComposer.readBuffer.texture;
    this.accumMat.uniforms.uWeight.value = 1 / n;
    this.renderer.setRenderTarget(this.accumRT);
    this.accumQuad.render(this.renderer);
    this.renderer.setRenderTarget(prev);
    this.renderer.autoClear = prevAuto;
  }

  /** Bloom, tone map, grade, overlay and present the accumulated frame to the canvas. */
  endFrame(frameIndex: number): void {
    const l = this.look;
    this.renderer.toneMappingExposure = l.exposure;
    this.bloom.strength = l.bloomStrength;
    this.bloom.radius = l.bloomRadius;
    this.bloom.threshold = l.bloomThreshold;
    const u = this.finalPass.uniforms;
    u.uVignette.value = l.vignette;
    u.uGrain.value = l.grain;
    u.uChroma.value = l.chroma;
    u.uSaturation.value = l.saturation;
    u.uContrast.value = l.contrast;
    u.uSeed.value = (frameIndex % 4096) + 1;
    this.finalComposer.render();
  }

  /** Compile every program up front so no frame of the capture pays for a shader link. */
  prewarm(): void {
    try {
      this.renderer.compile(this.scene, this.camera);
    } catch {
      // Non-fatal: programs compile lazily on first use.
    }
    this.beginFrame(1);
    this.addSample(0);
    this.endFrame(0);
  }

  dispose(): void {
    this.sampleComposer.dispose();
    this.finalComposer.dispose();
    this.accumRT.dispose();
    this.accumMat.dispose();
    this.accumQuad.dispose();
    this.gtao?.dispose();
  }
}
