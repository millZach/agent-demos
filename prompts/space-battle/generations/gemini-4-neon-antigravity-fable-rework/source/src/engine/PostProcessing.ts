import * as THREE from 'three';
import { EffectComposer } from 'three/examples/jsm/postprocessing/EffectComposer.js';
import { RenderPass } from 'three/examples/jsm/postprocessing/RenderPass.js';
import { GTAOPass } from 'three/examples/jsm/postprocessing/GTAOPass.js';
import { UnrealBloomPass } from 'three/examples/jsm/postprocessing/UnrealBloomPass.js';
import { OutputPass } from 'three/examples/jsm/postprocessing/OutputPass.js';

/**
 * Selective HDR post-processing pipeline with hardware 4x MSAA + screen-space GTAO crevice AO:
 * - 4x MSAA HalfFloat render target eliminates jagged brick edges while keeping true HDR > 1.0.
 * - Custom filtered GTAOPass adds real crevice darkening on studs, brick seams,
 *   Dreadnought tiers, and Citadel greebles while excluding sky dome, stars, sprites,
 *   and transparent FX so dark space stays artifact-free!
 * - Restrained UnrealBloomPass (`0.35 / 0.25`, Hangar threshold `1.68`, pulse cap `0.35`).
 */
export class PostProcessing {
  private readonly renderer: THREE.WebGLRenderer;
  private readonly scene: THREE.Scene;
  private readonly camera: THREE.PerspectiveCamera;
  private composer: EffectComposer | null = null;
  private gtaoPass: GTAOPass | null = null;
  private bloomPass: UnrealBloomPass | null = null;
  private renderTarget: THREE.WebGLRenderTarget | null = null;

  private readonly flightBloomStrength = 0.34;
  private readonly flightBloomRadius = 0.24;
  // Round 13 P0: Paired with chroma-selective firefly suppression in materialHighPassFilter so
  // colored HDR emissives (lasers, engines, shields, explosions, Citadel core) bloom richly
  // while achromatic white/silver sun specular reflections NEVER bloom at any 360-deg angle!
  private readonly flightBloomThreshold = 1.85;

  private readonly hangarBloomStrength = 0.22;
  private readonly hangarBloomRadius = 0.2;
  private readonly hangarBloomThreshold = 1.68;

  private inHangar = true;
  private extraBloomPulse = 0;

  constructor(
    renderer: THREE.WebGLRenderer,
    scene: THREE.Scene,
    camera: THREE.PerspectiveCamera
  ) {
    this.renderer = renderer;
    this.scene = scene;
    this.camera = camera;

    this.renderer.toneMapping = THREE.ACESFilmicToneMapping;
    this.renderer.toneMappingExposure = 0.98;
    this.renderer.outputColorSpace = THREE.SRGBColorSpace;

    this.initComposer();
  }

  private initComposer(): void {
    try {
      const size = new THREE.Vector2();
      this.renderer.getSize(size);
      const pr = Math.min(window.devicePixelRatio || 1, 2);
      const width = Math.max(1, size.x);
      const height = Math.max(1, size.y);
      const rtW = Math.max(1, Math.floor(width * pr));
      const rtH = Math.max(1, Math.floor(height * pr));

      const isWebGL2 = this.renderer.capabilities.isWebGL2;
      const samples = isWebGL2 ? 4 : 0;

      // 4x MSAA HalfFloat HDR RenderTarget
      this.renderTarget = new THREE.WebGLRenderTarget(rtW, rtH, {
        type: THREE.HalfFloatType,
        minFilter: THREE.LinearFilter,
        magFilter: THREE.LinearFilter,
        samples,
      });

      const composer = new EffectComposer(this.renderer, this.renderTarget);
      composer.setPixelRatio(pr);
      composer.setSize(width, height);

      const renderPass = new RenderPass(this.scene, this.camera);
      composer.addPass(renderPass);

      // Screen-space Ground-Truth Ambient Occlusion (GTAO) at fast half-res for crisp brick crevices at 60 fps
      try {
        const aoW = Math.max(1, Math.floor(width * 0.5));
        const aoH = Math.max(1, Math.floor(height * 0.5));
        const gtao = new GTAOPass(this.scene, this.camera, aoW, aoH);
        gtao.output = GTAOPass.OUTPUT.Default;
        gtao.blendIntensity = 0.65;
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

        // Keep GTAO locked at fast half-resolution even when EffectComposer resizes on HiDPI screens
        const origSetSize = gtao.setSize.bind(gtao);
        gtao.setSize = (w: number, h: number) => {
          origSetSize(Math.max(1, Math.floor(w * 0.5)), Math.max(1, Math.floor(h * 0.5)));
        };

        // Patch overrideVisibility so sky dome, sprites, transparent particles, and contact shadow
        // NEVER write into the GTAO depth/normal buffer (keeps dark space 100% clean!).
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
              if (mat && (mat.depthWrite === false || mat.transparent === true)) {
                object.visible = false;
              }
            }
          });
        };

        composer.addPass(gtao);
        this.gtaoPass = gtao;
      } catch {
        this.gtaoPass = null;
      }

      const bloomPass = new UnrealBloomPass(
        new THREE.Vector2(width, height),
        this.hangarBloomStrength,
        this.hangarBloomRadius,
        this.hangarBloomThreshold
      );
      // Round 13 P0: Chroma-selective firefly suppression — gates out achromatic white/silver sun
      // specular reflection spikes (sat < 0.10) from glossy ABS/metallic collars and soft-clamps
      // HDR bloom input <= 2.4 so NO grazing 360-deg heading can create white bloom halos on hulls,
      // while chromatic HDR lasers, engines, shields, explosions & Citadel core bloom richly!
      bloomPass.materialHighPassFilter.fragmentShader = /* glsl */ `
        uniform sampler2D tDiffuse;
        uniform vec3 defaultColor;
        uniform float defaultOpacity;
        uniform float luminosityThreshold;
        uniform float smoothWidth;

        varying vec2 vUv;

        void main() {
          vec4 texel = texture2D( tDiffuse, vUv );
          float v = luminance( texel.xyz );
          float maxC = max( texel.r, max( texel.g, texel.b ) );
          float minC = min( texel.r, min( texel.g, texel.b ) );
          float sat = ( maxC - minC ) / max( maxC, 1e-4 );
          float chromaGate = smoothstep( 0.10, 0.24, sat );
          float alpha = smoothstep( luminosityThreshold, luminosityThreshold + smoothWidth, v ) * chromaGate;
          vec3 clamped = texel.xyz * min( 1.0, 2.4 / max( maxC, 1e-4 ) );
          vec4 outputColor = vec4( defaultColor.rgb, defaultOpacity );
          gl_FragColor = mix( outputColor, vec4( clamped, texel.a ), alpha );
        }
      `;
      bloomPass.materialHighPassFilter.needsUpdate = true;
      composer.addPass(bloomPass);

      const outputPass = new OutputPass();
      composer.addPass(outputPass);

      this.composer = composer;
      this.bloomPass = bloomPass;
      this.setHangarMode(true);
    } catch {
      this.composer = null;
      this.gtaoPass = null;
      this.bloomPass = null;
    }
  }

  public setHangarMode(hangar: boolean): void {
    this.inHangar = hangar;
    // Round 13 P0: Keep Hangar exposure identical (0.98); dial battle exposure slightly (0.89)
    // so even direct mirror-sunlit white Kestrel wings peak at crisp sRGB ~232-240 (< 245) with zero glare!
    this.renderer.toneMappingExposure = hangar ? 0.98 : 0.89;
    if (this.gtaoPass) {
      // Slightly richer AO in Hangar museum closeups; clean subtle AO in space flight
      this.gtaoPass.blendIntensity = hangar ? 0.68 : 0.52;
    }
    if (this.bloomPass) {
      this.bloomPass.threshold = hangar
        ? this.hangarBloomThreshold
        : this.flightBloomThreshold;
      this.bloomPass.radius = hangar ? this.hangarBloomRadius : this.flightBloomRadius;
      this.bloomPass.strength = hangar
        ? this.hangarBloomStrength
        : this.flightBloomStrength + this.extraBloomPulse;
    }
  }

  /** Capped at 0.35 so rift mines, siegeBeams, and explosions never whiteout. */
  public pulseBloom(amount: number): void {
    this.extraBloomPulse = Math.max(this.extraBloomPulse, Math.min(amount, 0.35));
  }

  public update(dt: number): void {
    if (this.extraBloomPulse > 0.001) {
      this.extraBloomPulse = Math.max(0, this.extraBloomPulse - dt * 1.9);
    }
    if (this.bloomPass) {
      const base = this.inHangar ? this.hangarBloomStrength : this.flightBloomStrength;
      this.bloomPass.strength = base + (this.inHangar ? 0 : this.extraBloomPulse);
    }
  }

  /** Pre-compiles scene shaders + composer passes (RenderPass, GTAO overrideMaterial, Bloom, Output) ahead of frame 1. */
  public prewarm(): void {
    try {
      this.renderer.compile(this.scene, this.camera);
      this.render();
    } catch {
      // Ignore safely on restricted WebGL contexts
    }
  }

  public render(): void {
    if (this.composer) {
      this.composer.render();
    } else {
      this.renderer.render(this.scene, this.camera);
    }
  }

  public resize(width: number, height: number): void {
    const w = Math.max(1, width);
    const h = Math.max(1, height);
    const pr = Math.min(window.devicePixelRatio || 1, 2);
    this.renderer.setPixelRatio(pr);
    this.renderer.setSize(w, h, false);

    if (this.composer) {
      this.composer.setPixelRatio(pr);
      this.composer.setSize(w, h);
    }
    if (this.gtaoPass) {
      this.gtaoPass.setSize(w, h);
    }
    if (this.bloomPass) {
      this.bloomPass.resolution.set(w, h);
    }
  }

  public dispose(): void {
    if (this.gtaoPass) {
      this.gtaoPass.dispose();
      this.gtaoPass = null;
    }
    if (this.composer) {
      this.composer.dispose();
      this.composer = null;
    }
    if (this.renderTarget) {
      this.renderTarget.dispose();
      this.renderTarget = null;
    }
    this.bloomPass = null;
  }
}
