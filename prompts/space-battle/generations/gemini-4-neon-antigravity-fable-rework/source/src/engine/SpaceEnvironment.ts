import * as THREE from 'three';
import type { Faction } from '../types';

/**
 * Space Battle deep-space environment & museum-grade brick Hangar showcase:
 * - 2048x1024 dithered obsidian sky dome (eliminates 8-bit dark-sky dot grid & banding!)
 * - Crisp multi-layer starfield + distant ringed gas giant & forest moon positioned off default approach axis
 * - Raised shadow-side hemisphere fill (`0x2c3550`) + camera-relative soft rim light so distant Shrikes
 *   separate crisply from dark space
 * - Dark matte brick museum plinth (`0x16191e`, `roughness 0.55`, `clearcoat 0.15`), scaled dynamically
 *   to `~1.3x` ship radius with blue fill pulled off the pad so the ship is always the brightest hero!
 */
export class SpaceEnvironment {
  private readonly scene: THREE.Scene;
  private readonly renderer: THREE.WebGLRenderer;
  private readonly envGroup = new THREE.Group();
  private readonly spaceBackdropGroup = new THREE.Group();
  private readonly distantPlanetsGroup = new THREE.Group();
  private readonly hangarGroup = new THREE.Group();
  private readonly hangarPadScalable = new THREE.Group();

  private pmremRT: THREE.WebGLRenderTarget | null = null;
  private sunKeyLight: THREE.DirectionalLight | null = null;
  private coolFillLight: THREE.DirectionalLight | null = null;
  private rimBackLight: THREE.DirectionalLight | null = null;
  private cameraRimLight: THREE.DirectionalLight | null = null;
  private hemiLight: THREE.HemisphereLight | null = null;

  private hangarAccentMat: THREE.MeshStandardMaterial | null = null;
  private hangarRingMat: THREE.MeshStandardMaterial | null = null;
  private hangarSpotLight: THREE.SpotLight | null = null;
  private hangarBackRimLight: THREE.DirectionalLight | null = null;
  private hangarSideFillLight: THREE.DirectionalLight | null = null;
  private planetMesh: THREE.Mesh | null = null;
  private moonMesh: THREE.Mesh | null = null;
  private midStarMat: THREE.PointsMaterial | null = null;
  private brightStarMat: THREE.PointsMaterial | null = null;

  private readonly tmpCamRight = new THREE.Vector3();
  private readonly tmpCamUp = new THREE.Vector3();
  private readonly tmpCamBack = new THREE.Vector3();

  constructor(scene: THREE.Scene, renderer: THREE.WebGLRenderer) {
    this.scene = scene;
    this.renderer = renderer;
    this.envGroup.name = 'SpaceEnvironment';
    this.scene.add(this.envGroup);

    this.scene.background = new THREE.Color(0x02040a);

    this.renderer.shadowMap.enabled = true;
    this.renderer.shadowMap.type = THREE.PCFSoftShadowMap;

    this.setupLighting();
    this.setupEnvironmentMap(renderer);
    this.buildSkyDome();
    this.buildStarfield();
    this.buildDistantPlanets();
    this.buildHangarPad();

    this.envGroup.add(this.spaceBackdropGroup);
    this.envGroup.add(this.hangarGroup);
  }

  private setupLighting(): void {
    // Primary crisp starlight sun (neutral-warm key; calibrated in battle mode so grazing specular never clips >=245)
    this.sunKeyLight = new THREE.DirectionalLight(0xfff9f2, 1.12);
    this.sunKeyLight.position.set(540, 440, 520);
    this.envGroup.add(this.sunKeyLight);

    // Studio-neutral galactic fill (eliminates blue cast so neutral brick greys measure B - R <= 12)
    this.coolFillLight = new THREE.DirectionalLight(0xf1f3f6, 0.60);
    this.coolFillLight.position.set(-540, -120, -420);
    this.envGroup.add(this.coolFillLight);

    // Neutral crisp rim accent
    this.rimBackLight = new THREE.DirectionalLight(0xf5f6f9, 0.34);
    this.rimBackLight.position.set(-260, 320, -520);
    this.envGroup.add(this.rimBackLight);

    // Subtle neutral camera-relative rim light separating dark Shrike hulls without blowing out sunlit white Kestrels
    this.cameraRimLight = new THREE.DirectionalLight(0xf2f4f7, 0.18);
    this.cameraRimLight.position.set(-180, 140, 260);
    this.envGroup.add(this.cameraRimLight);

    // Neutral studio hemisphere fill so shadow sides read clean neutral ABS plastic
    this.hemiLight = new THREE.HemisphereLight(0xf0f1f4, 0x3b3d42, 0.56);
    this.envGroup.add(this.hemiLight);
  }

  private setupEnvironmentMap(renderer: THREE.WebGLRenderer): void {
    try {
      const pmrem = new THREE.PMREMGenerator(renderer);
      pmrem.compileEquirectangularShader();

      const envScene = new THREE.Scene();
      envScene.background = new THREE.Color(0x191a1d);

      const overheadBox = new THREE.Mesh(
        new THREE.PlaneGeometry(34, 24),
        new THREE.MeshBasicMaterial({ color: 0xfafafb, side: THREE.DoubleSide })
      );
      overheadBox.position.set(0, 14, 0);
      overheadBox.rotation.x = Math.PI / 2;
      envScene.add(overheadBox);

      const frontRightBox = new THREE.Mesh(
        new THREE.PlaneGeometry(24, 18),
        new THREE.MeshBasicMaterial({ color: 0xfffaf3, side: THREE.DoubleSide })
      );
      frontRightBox.position.set(14, 6, -14);
      frontRightBox.lookAt(0, 0, 0);
      envScene.add(frontRightBox);

      const frontLeftBox = new THREE.Mesh(
        new THREE.PlaneGeometry(24, 16),
        new THREE.MeshBasicMaterial({ color: 0xeeeff3, side: THREE.DoubleSide })
      );
      frontLeftBox.position.set(-16, 5, -12);
      frontLeftBox.lookAt(0, 0, 0);
      envScene.add(frontLeftBox);

      const backRimBox = new THREE.Mesh(
        new THREE.PlaneGeometry(28, 16),
        new THREE.MeshBasicMaterial({ color: 0xf3f4f7, side: THREE.DoubleSide })
      );
      backRimBox.position.set(0, 8, 16);
      backRimBox.lookAt(0, 0, 0);
      envScene.add(backRimBox);

      const lowerBounce = new THREE.Mesh(
        new THREE.PlaneGeometry(30, 30),
        new THREE.MeshBasicMaterial({ color: 0x383a3e, side: THREE.DoubleSide })
      );
      lowerBounce.position.set(0, -14, 0);
      lowerBounce.rotation.x = -Math.PI / 2;
      envScene.add(lowerBounce);

      this.pmremRT = pmrem.fromScene(envScene, 0.04);
      this.scene.environment = this.pmremRT.texture;
      this.scene.environmentIntensity = 0.85;

      pmrem.dispose();
    } catch {
      // Fallback safely if software WebGL lacks PMREM extension
    }
  }

  /**
   * High-resolution 2048x1024 dithered obsidian deep-space sky dome (#52 #4):
   * Eliminates 8-bit dark banding and dot-grid artifacts completely.
   */
  private buildSkyDome(): void {
    const W = 2048;
    const H = 1024;
    const canvas = document.createElement('canvas');
    canvas.width = W;
    canvas.height = H;
    const ctx = canvas.getContext('2d');
    if (ctx) {
      const bg = ctx.createLinearGradient(0, 0, 0, H);
      bg.addColorStop(0.0, '#02040a');
      bg.addColorStop(0.38, '#030711');
      bg.addColorStop(0.52, '#060c1a');
      bg.addColorStop(0.68, '#03060f');
      bg.addColorStop(1.0, '#010308');
      ctx.fillStyle = bg;
      ctx.fillRect(0, 0, W, H);

      // Faint monochrome star-dust wisps
      const bands: Array<[number, number, number, string]> = [
        [560, 500, 480, 'rgba(72, 108, 165, 0.05)'],
        [1080, 520, 580, 'rgba(64, 96, 148, 0.045)'],
        [1580, 470, 440, 'rgba(84, 110, 152, 0.04)'],
      ];
      for (const [x, y, r, color] of bands) {
        const g = ctx.createRadialGradient(x, y, 20, x, y, r);
        g.addColorStop(0, color);
        g.addColorStop(1, 'rgba(0, 0, 0, 0)');
        ctx.fillStyle = g;
        ctx.fillRect(x - r, y - r, r * 2, r * 2);
      }

      // Triangular PDF per-pixel dither (±1.5/255) kills dark 8-bit banding/dot artifacts cleanly
      const img = ctx.getImageData(0, 0, W, H);
      const data = img.data;
      let s = 918273645;
      for (let i = 0; i < data.length; i += 4) {
        s = (s * 1664525 + 1013904223) >>> 0;
        const r1 = (s & 0xff) / 255;
        const r2 = ((s >>> 8) & 0xff) / 255;
        const dither = (r1 - r2) * 2.2;
        data[i] = Math.max(0, Math.min(255, Math.round(data[i] + dither)));
        data[i + 1] = Math.max(0, Math.min(255, Math.round(data[i + 1] + dither)));
        data[i + 2] = Math.max(0, Math.min(255, Math.round(data[i + 2] + dither)));
      }
      ctx.putImageData(img, 0, 0);
    }

    const tex = new THREE.CanvasTexture(canvas);
    tex.colorSpace = THREE.SRGBColorSpace;
    tex.generateMipmaps = false;
    tex.minFilter = THREE.LinearFilter;
    tex.magFilter = THREE.LinearFilter;

    const skyGeo = new THREE.SphereGeometry(4200, 32, 20);
    const skyMat = new THREE.MeshBasicMaterial({
      map: tex,
      side: THREE.BackSide,
      depthWrite: false,
      fog: false,
    });
    const skyMesh = new THREE.Mesh(skyGeo, skyMat);
    skyMesh.renderOrder = -100;
    skyMesh.userData.noAO = true;
    this.spaceBackdropGroup.add(skyMesh);
  }

  private createStarSpriteTexture(): THREE.CanvasTexture {
    const canvas = document.createElement('canvas');
    canvas.width = 64;
    canvas.height = 64;
    const ctx = canvas.getContext('2d')!;
    const grad = ctx.createRadialGradient(32, 32, 0, 32, 32, 32);
    grad.addColorStop(0.0, 'rgba(255,255,255,1)');
    grad.addColorStop(0.2, 'rgba(255,255,255,0.92)');
    grad.addColorStop(0.5, 'rgba(210,230,255,0.22)');
    grad.addColorStop(1.0, 'rgba(0,0,0,0)');
    ctx.fillStyle = grad;
    ctx.fillRect(0, 0, 64, 64);

    const tex = new THREE.CanvasTexture(canvas);
    tex.colorSpace = THREE.SRGBColorSpace;
    return tex;
  }

  private buildStarfield(): void {
    const starTex = this.createStarSpriteTexture();

    let seed = 421977;
    const rand = () => {
      seed = (seed * 1664525 + 1013904223) >>> 0;
      return seed / 4294967296;
    };

    const makeStarLayer = (
      count: number,
      radiusMin: number,
      radiusMax: number,
      size: number,
      opacity: number
    ) => {
      const positions = new Float32Array(count * 3);
      const colors = new Float32Array(count * 3);
      const color = new THREE.Color();

      for (let i = 0; i < count; i++) {
        const u = rand();
        const v = rand();
        const theta = u * Math.PI * 2;
        const phi = Math.acos(2 * v - 1);
        const r = radiusMin + rand() * (radiusMax - radiusMin);

        positions[i * 3] = r * Math.sin(phi) * Math.cos(theta);
        positions[i * 3 + 1] = r * Math.cos(phi);
        positions[i * 3 + 2] = r * Math.sin(phi) * Math.sin(theta);

        const tint = rand();
        if (tint < 0.62) {
          color.setRGB(0.92, 0.95, 1.0);
        } else if (tint < 0.84) {
          color.setRGB(0.76, 0.88, 1.0);
        } else if (tint < 0.95) {
          color.setRGB(1.0, 0.94, 0.84);
        } else {
          color.setRGB(1.0, 0.84, 0.72);
        }
        const brightness = 0.5 + rand() * 0.5;
        colors[i * 3] = color.r * brightness;
        colors[i * 3 + 1] = color.g * brightness;
        colors[i * 3 + 2] = color.b * brightness;
      }

      const geo = new THREE.BufferGeometry();
      geo.setAttribute('position', new THREE.BufferAttribute(positions, 3));
      geo.setAttribute('color', new THREE.BufferAttribute(colors, 3));

      const mat = new THREE.PointsMaterial({
        size,
        map: starTex,
        vertexColors: true,
        transparent: true,
        opacity,
        depthWrite: false,
        blending: THREE.AdditiveBlending,
        sizeAttenuation: true,
      });

      return new THREE.Points(geo, mat);
    };

    this.spaceBackdropGroup.add(makeStarLayer(4200, 2900, 3900, 12, 0.76));
    const midStars = makeStarLayer(1150, 2600, 3500, 22, 0.86);
    this.midStarMat = midStars.material as THREE.PointsMaterial;
    this.spaceBackdropGroup.add(midStars);
    const brightStars = makeStarLayer(200, 2500, 3200, 34, 0.92);
    this.brightStarMat = brightStars.material as THREE.PointsMaterial;
    this.spaceBackdropGroup.add(brightStars);
  }

  private buildDistantPlanets(): void {
    // Move both planets well OFF the default combat/cockpit approach axis into wide upper flanks (#52 #5)
    const pCanvas = document.createElement('canvas');
    pCanvas.width = 512;
    pCanvas.height = 256;
    const pCtx = pCanvas.getContext('2d')!;
    const bands = [
      '#c69d72',
      '#a87952',
      '#d8b68c',
      '#8d5f42',
      '#c18d5f',
      '#dfc59d',
      '#7f533c',
      '#b7865a',
    ];
    for (let y = 0; y < 256; y++) {
      const idx = Math.floor((y / 256) * bands.length);
      pCtx.fillStyle = bands[Math.min(idx, bands.length - 1)];
      pCtx.fillRect(0, y, 512, 1);
    }
    for (let i = 0; i < 42; i++) {
      const y = (i / 42) * 256;
      pCtx.fillStyle = i % 2 === 0 ? 'rgba(255,244,220,0.12)' : 'rgba(62,32,18,0.14)';
      pCtx.fillRect(0, y, 512, 3 + (i % 5));
    }

    const planetTex = new THREE.CanvasTexture(pCanvas);
    planetTex.colorSpace = THREE.SRGBColorSpace;

    const planetGeo = new THREE.SphereGeometry(240, 44, 28);
    const planetMat = new THREE.MeshStandardMaterial({
      map: planetTex,
      roughness: 0.9,
      metalness: 0.04,
    });
    this.planetMesh = new THREE.Mesh(planetGeo, planetMat);
    // Wide upper-left celestial flank (well outside cockpit center crosshair)
    this.planetMesh.position.set(-2280, 1420, -1620);
    this.planetMesh.userData.noAO = true;
    this.distantPlanetsGroup.add(this.planetMesh);

    const ringGeo = new THREE.RingGeometry(300, 430, 128);
    const ringMat = new THREE.MeshBasicMaterial({
      color: 0xd8c4a4,
      side: THREE.DoubleSide,
      transparent: true,
      opacity: 0.18,
      depthWrite: false,
    });
    const ringMesh = new THREE.Mesh(ringGeo, ringMat);
    ringMesh.position.copy(this.planetMesh.position);
    ringMesh.rotation.set(1.18, -0.32, 0.22);
    ringMesh.userData.noAO = true;
    this.distantPlanetsGroup.add(ringMesh);

    // Green moon on the wide upper-right flank
    const mCanvas = document.createElement('canvas');
    mCanvas.width = 256;
    mCanvas.height = 128;
    const mCtx = mCanvas.getContext('2d')!;
    mCtx.fillStyle = '#2d5c40';
    mCtx.fillRect(0, 0, 256, 128);
    mCtx.fillStyle = '#1e4266';
    mCtx.fillRect(0, 0, 256, 36);
    mCtx.fillRect(30, 82, 95, 42);
    mCtx.fillStyle = '#417a4d';
    mCtx.fillRect(45, 28, 120, 54);
    mCtx.fillStyle = 'rgba(240,250,255,0.22)';
    for (let i = 0; i < 16; i++) {
      mCtx.fillRect((i * 31) % 240, (i * 17) % 116, 42, 6);
    }
    const moonTex = new THREE.CanvasTexture(mCanvas);
    moonTex.colorSpace = THREE.SRGBColorSpace;

    this.moonMesh = new THREE.Mesh(
      new THREE.SphereGeometry(95, 32, 22),
      new THREE.MeshStandardMaterial({
        map: moonTex,
        roughness: 0.85,
        metalness: 0.04,
      })
    );
    this.moonMesh.position.set(2220, 1240, -1480);
    this.moonMesh.userData.noAO = true;
    this.distantPlanetsGroup.add(this.moonMesh);
    this.spaceBackdropGroup.add(this.distantPlanetsGroup);
  }

  public setDistantPlanetsVisible(visible: boolean): void {
    this.distantPlanetsGroup.visible = Boolean(visible);
  }

  private createContactShadowTexture(): THREE.CanvasTexture {
    const canvas = document.createElement('canvas');
    canvas.width = 256;
    canvas.height = 256;
    const ctx = canvas.getContext('2d')!;
    const grad = ctx.createRadialGradient(128, 128, 8, 128, 128, 124);
    grad.addColorStop(0.0, 'rgba(0, 0, 0, 0.78)');
    grad.addColorStop(0.45, 'rgba(0, 0, 0, 0.48)');
    grad.addColorStop(0.8, 'rgba(0, 0, 0, 0.14)');
    grad.addColorStop(1.0, 'rgba(0, 0, 0, 0)');
    ctx.fillStyle = grad;
    ctx.fillRect(0, 0, 256, 256);
    return new THREE.CanvasTexture(canvas);
  }

  /**
   * Dark matte architectural brick display plinth (#52 #1):
   * - Top deck `0x16191e`, roughness `0.55`, clearcoat `0.15` (so the ship is the brightest hero!)
   * - Normalized base radius `10.0`, dynamically scaled to `~1.3 * shipRadius` per ship.
   */
  private buildHangarPad(): void {
    this.hangarGroup.name = 'HangarTurntablePad';
    this.hangarGroup.add(this.hangarPadScalable);

    const padTopMat = new THREE.MeshPhysicalMaterial({
      color: 0x18191c,
      roughness: 0.55,
      metalness: 0.08,
      clearcoat: 0.15,
      clearcoatRoughness: 0.45,
      envMapIntensity: 0.35,
    });

    const padRimMat = new THREE.MeshPhysicalMaterial({
      color: 0x26282d,
      roughness: 0.52,
      metalness: 0.1,
      clearcoat: 0.18,
      clearcoatRoughness: 0.42,
      envMapIntensity: 0.4,
    });

    this.hangarAccentMat = new THREE.MeshStandardMaterial({
      color: 0x38bdf8,
      emissive: 0x1a88d4,
      emissiveIntensity: 0.65,
      roughness: 0.35,
    });

    this.hangarRingMat = new THREE.MeshStandardMaterial({
      color: 0x4ca8d8,
      emissive: 0x1272b8,
      emissiveIntensity: 0.52,
      roughness: 0.4,
    });

    // Sleek compact plinth (normalized radius = 10.0, scaled to 1.07x ship horiz radius; bottom at -0.46)
    const basePlate = new THREE.Mesh(
      new THREE.CylinderGeometry(9.7, 10.0, 0.36, 64),
      padRimMat
    );
    basePlate.position.y = -0.28;
    basePlate.receiveShadow = true;
    this.hangarPadScalable.add(basePlate);

    const upperDeck = new THREE.Mesh(
      new THREE.CylinderGeometry(9.1, 9.4, 0.2, 64),
      padTopMat
    );
    upperDeck.position.y = -0.1;
    upperDeck.receiveShadow = true;
    this.hangarPadScalable.add(upperDeck);

    // Grounded soft contact shadow right on the plinth top
    const shadowTex = this.createContactShadowTexture();
    const contactShadow = new THREE.Mesh(
      new THREE.PlaneGeometry(14.0, 14.0),
      new THREE.MeshBasicMaterial({
        map: shadowTex,
        transparent: true,
        depthWrite: false,
        opacity: 0.88,
      })
    );
    contactShadow.rotation.x = -Math.PI / 2;
    contactShadow.position.y = 0.012;
    contactShadow.userData.noAO = true;
    this.hangarPadScalable.add(contactShadow);

    // Subtle hairline glowing perimeter ring (recessed & understated)
    const glowRing = new THREE.Mesh(
      new THREE.TorusGeometry(9.0, 0.055, 10, 72),
      this.hangarRingMat
    );
    glowRing.rotation.x = Math.PI / 2;
    glowRing.position.y = 0.0;
    this.hangarPadScalable.add(glowRing);

    // Subtle dark brick perimeter studs around plinth lip
    const studGeo = new THREE.CylinderGeometry(0.2, 0.2, 0.12, 14);
    const studCount = 28;
    const studsInstanced = new THREE.InstancedMesh(studGeo, padRimMat, studCount);
    const dummy = new THREE.Object3D();
    for (let i = 0; i < studCount; i++) {
      const a = (i / studCount) * Math.PI * 2;
      dummy.position.set(Math.cos(a) * 9.36, -0.02, Math.sin(a) * 9.36);
      dummy.rotation.set(0, 0, 0);
      dummy.updateMatrix();
      studsInstanced.setMatrixAt(i, dummy.matrix);
    }
    studsInstanced.instanceMatrix.needsUpdate = true;
    this.hangarPadScalable.add(studsInstanced);

    // 8 subtle radial rim markers
    const beaconGeo = new THREE.BoxGeometry(0.42, 0.09, 1.0);
    for (let i = 0; i < 8; i++) {
      const a = (i / 8) * Math.PI * 2;
      const beacon = new THREE.Mesh(beaconGeo, this.hangarAccentMat);
      beacon.position.set(Math.cos(a) * 9.52, -0.14, Math.sin(a) * 9.52);
      beacon.rotation.y = -a + Math.PI / 2;
      this.hangarPadScalable.add(beacon);
    }

    // Restrained studio key spotlight aimed at ship (clean neutral-warm for crisp ABS colors & rich reds!)
    this.hangarSpotLight = new THREE.SpotLight(0xfffaf2, 33, 95, Math.PI / 3.4, 0.92, 1.0);
    this.hangarSpotLight.position.set(16, 20, -21);
    this.hangarSpotLight.target.position.set(0, 0.6, 0);
    this.hangarSpotLight.castShadow = true;
    this.hangarSpotLight.shadow.mapSize.set(1024, 1024);
    this.hangarSpotLight.shadow.bias = -0.0004;
    this.hangarSpotLight.shadow.camera.near = 6;
    this.hangarSpotLight.shadow.camera.far = 65;
    this.hangarGroup.add(this.hangarSpotLight);
    this.hangarGroup.add(this.hangarSpotLight.target);

    // Studio-neutral back-rim light separating dark Shrike wings & Stinger with ZERO blue cast (B - R <= 12)
    this.hangarBackRimLight = new THREE.DirectionalLight(0xf3f4f7, 1.12);
    this.hangarBackRimLight.position.set(-14, 14, 24);
    this.hangarGroup.add(this.hangarBackRimLight);

    // Gentle high horizontal studio-neutral fill targeting ship shadow side
    this.hangarSideFillLight = new THREE.DirectionalLight(0xf3f4f5, 0.68);
    this.hangarSideFillLight.position.set(-22, 6, -12);
    this.hangarGroup.add(this.hangarSideFillLight);

    // Studio-neutral front-lower floor bounce so curved underbellies (e.g. Stinger crimson apron) read rich & crisp
    const hangarFloorBounce = new THREE.DirectionalLight(0xf5f5f5, 0.92);
    hangarFloorBounce.position.set(-4, -22, -16);
    this.hangarGroup.add(hangarFloorBounce);
  }

  public setHangarMode(enabled: boolean, faction: Faction): void {
    this.hangarGroup.visible = enabled;

    this.scene.environmentIntensity = enabled ? 0.86 : 0.40;
    if (this.sunKeyLight) {
      // Round 13 P0: Keep Hangar identical (0.88), dial battle sun (1.12) so NO 360-deg grazing angle clips >=245
      this.sunKeyLight.intensity = enabled ? 0.88 : 1.12;
    }
    if (this.coolFillLight) {
      this.coolFillLight.intensity = enabled ? 0.56 : 0.60;
    }
    if (this.rimBackLight) {
      this.rimBackLight.intensity = enabled ? 0.48 : 0.34;
    }
    if (this.hemiLight) {
      this.hemiLight.intensity = enabled ? 0.56 : 0.42;
    }
    if (this.cameraRimLight) {
      this.cameraRimLight.visible = !enabled;
      this.cameraRimLight.intensity = 0.18;
    }
    if (this.hangarSpotLight) {
      this.hangarSpotLight.castShadow = enabled;
    }
    // Keep Hangar starfield refined & crisp (no oversized bright star blobs competing with the ship)
    if (this.midStarMat) {
      this.midStarMat.opacity = enabled ? 0.34 : 0.86;
      this.midStarMat.size = enabled ? 14 : 22;
    }
    if (this.brightStarMat) {
      this.brightStarMat.opacity = enabled ? 0.24 : 0.92;
      this.brightStarMat.size = enabled ? 16 : 34;
    }

    if (this.hangarAccentMat && this.hangarRingMat) {
      if (faction === 'light') {
        this.hangarAccentMat.color.setHex(0x45c8ff);
        this.hangarAccentMat.emissive.setHex(0x1680cc);
        this.hangarRingMat.color.setHex(0x52bce8);
        this.hangarRingMat.emissive.setHex(0x126ab0);
      } else {
        this.hangarAccentMat.color.setHex(0xe84848);
        this.hangarAccentMat.emissive.setHex(0xb81a24);
        this.hangarRingMat.color.setHex(0xd85252);
        this.hangarRingMat.emissive.setHex(0x98161e);
      }
    }
  }

  public setHangarPedestalVisible(visible: boolean): void {
    this.hangarPadScalable.visible = Boolean(visible);
  }

  /**
   * Positions the compact matte plinth centered directly beneath the ship's horizontal geometric
   * center `(centerX, centerZ)` and lowest brick, sized to `1.05 * shipHorizontalRadius` so the
   * pedestal stays symmetric under long ships (e.g. Anvil) and strictly inside safe bounds!
   */
  public fitHangarPadToShip(
    lowestY: number,
    shipHorizRadius: number,
    centerX = 0,
    centerZ = 0
  ): { padRadius: number; padBottomY: number; padCenterX: number; padCenterZ: number } {
    const padTopY = lowestY - 0.26;
    this.hangarPadScalable.position.set(centerX, padTopY, centerZ);
    const targetPadRadius = THREE.MathUtils.clamp(shipHorizRadius * 1.05, 3.4, 10.6);
    const scaleXZ = targetPadRadius / 10.0;
    this.hangarPadScalable.scale.set(scaleXZ, 1, scaleXZ);
    return {
      padRadius: targetPadRadius,
      padBottomY: padTopY - 0.46,
      padCenterX: centerX,
      padCenterZ: centerZ,
    };
  }

  public update(dt: number, camera: THREE.Camera): void {
    this.spaceBackdropGroup.position.copy(camera.position);

    // Keep camera-relative rim light angled cleanly from behind-upper-left of view in battle
    if (this.cameraRimLight && this.cameraRimLight.visible) {
      this.tmpCamRight.set(1, 0, 0).applyQuaternion(camera.quaternion);
      this.tmpCamUp.set(0, 1, 0).applyQuaternion(camera.quaternion);
      this.tmpCamBack.set(0, 0, 1).applyQuaternion(camera.quaternion);
      this.cameraRimLight.position
        .copy(this.tmpCamRight)
        .multiplyScalar(-160)
        .addScaledVector(this.tmpCamUp, 140)
        .addScaledVector(this.tmpCamBack, 240);
    }

    if (this.planetMesh) {
      this.planetMesh.rotation.y += dt * 0.004;
    }
    if (this.moonMesh) {
      this.moonMesh.rotation.y += dt * 0.008;
    }
  }

  public dispose(): void {
    if (this.pmremRT) {
      this.pmremRT.dispose();
      this.pmremRT = null;
    }
    this.scene.remove(this.envGroup);
  }
}
