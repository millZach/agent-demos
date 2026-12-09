import * as THREE from 'three';
import { SoundManager } from '../audio/SoundManager';
import { CombatManager } from '../combat/CombatManager';
import { buildPlayableShip } from '../ships/buildPlayableShip';
import {
  getDefaultShipForFaction,
  getShipsByFaction,
  SHIP_CATALOG,
} from '../ships/shipCatalog';
import { UIManager } from '../ui/UIManager';
import type {
  CameraMode,
  CapitalShipType,
  CaptureEvent,
  CaptureEventType,
  CaptureSimControls,
  CombatSystemApi,
  ExplosionScale,
  Faction,
  GamePhase,
  GamepadPreset,
  HudSnapshot,
  SpaceBattleDebugApi,
  SecondaryWeaponType,
  ShipId,
  ShipModelHandle,
  ShowcaseOptions,
  ShowcasePreset,
  SoundController,
} from '../types';
import { BattleDirector } from './BattleDirector';
import { CameraRig } from './CameraRig';
import { FlightController } from './FlightController';
import { InputManager } from './InputManager';
import type { FlightInputState, FrameInputActions } from './InputManager';
import { PostProcessing } from './PostProcessing';
import { SpaceEnvironment } from './SpaceEnvironment';

const DEFAULT_BRICK_COLORS = [0xa0a5a9, 0x6c6e68, 0xf2f3f2, 0xc91a09, 0xf2cd37, 0x1b2128];
const SETTINGS_STORAGE_KEY = 'space_battle_settings_v1';

interface PersistedSettings {
  mouseSensitivity: number;
  gamepadSensitivity: number;
  invertMouseY: boolean;
  invertGamepadY: boolean;
  autoCenter: boolean;
  gamepadPreset: GamepadPreset;
}

/**
 * Top-level game application wiring 4x MSAA + GTAO HDR Three.js rendering,
 * museum Hangar showcase (55-65% auto-fit framing on dark matte plinth),
 * horizon-locked loop-capable flight physics, virtual flight cursor w/ center detent,
 * W3C Gamepad presets, swarm AI & brick-shatter combat, audio, minimal HUD, and QA hooks.
 */
export class GameApp {
  private readonly canvas: HTMLCanvasElement;
  private readonly uiRoot: HTMLElement;
  private readonly renderer: THREE.WebGLRenderer;
  private readonly scene: THREE.Scene;
  private readonly camera: THREE.PerspectiveCamera;

  private readonly postProcessing: PostProcessing;
  private readonly environment: SpaceEnvironment;
  private readonly cameraRig: CameraRig;
  private readonly flight: FlightController;
  private readonly battle: BattleDirector;
  private readonly sound: SoundController;
  private readonly combat: CombatSystemApi;
  private readonly input: InputManager;
  private readonly ui: UIManager;

  private phase: GamePhase = 'hangar';
  private faction: Faction = 'light';
  private shipId: ShipId = 'marlin';
  private showHelp = false;
  private invertMouseY = false;
  private invertGamepadY = false;

  private victoryHeadline = '';
  private victorySubtext = '';

  private readonly hangarAnchor = new THREE.Group();
  private hangarModel: ShipModelHandle | null = null;
  private playerModel: ShipModelHandle | null = null;
  private readonly playerClonedMaterials: THREE.Material[] = [];

  private rafId = 0;
  private lastFrameMs = 0;
  private elapsedTime = 0;
  private fps = 60;
  private fpsFrames = 0;
  private fpsAccum = 0;
  private frozenForCapture = false;
  private captureSimControls: CaptureSimControls | null = null;
  private prevCaptureFireSecondary = false;
  private readonly captureEvents: CaptureEvent[] = [];
  private hideEndModalForCapture = false;
  private hideHudForCapture = false;
  private trailerPolishMode = false;
  private citadelOrbitPreviewActive = false;
  private disposed = false;

  private readonly tmpVec = new THREE.Vector3();
  private readonly tmpForward = new THREE.Vector3();
  private readonly handleResizeBound: () => void;

  constructor(canvas: HTMLCanvasElement, uiRoot: HTMLElement) {
    this.canvas = canvas;
    this.uiRoot = uiRoot;

    this.renderer = new THREE.WebGLRenderer({
      canvas,
      antialias: true,
      powerPreference: 'high-performance',
    });
    this.renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
    this.renderer.setSize(window.innerWidth, window.innerHeight, false);

    this.scene = new THREE.Scene();

    const aspect = Math.max(1, window.innerWidth) / Math.max(1, window.innerHeight);
    this.camera = new THREE.PerspectiveCamera(60, aspect, 0.4, 9000);

    this.postProcessing = new PostProcessing(this.renderer, this.scene, this.camera);
    this.environment = new SpaceEnvironment(this.scene, this.renderer);
    this.cameraRig = new CameraRig(this.camera, this.scene);
    this.flight = new FlightController();
    this.battle = new BattleDirector(this.scene);
    this.sound = this.createRecordingSoundProxy(new SoundManager());

    this.combat = new CombatManager(
      this.scene,
      this.sound,
      this.battle.createCombatCallbacks(() => this.combat, this.sound)
    );

    this.input = new InputManager(this.canvas, () => {
      this.sound.unlock();
    });
    this.loadPersistedSettings();

    this.ui = new UIManager(uiRoot, {
      onSelectFaction: (f) => this.selectFaction(f),
      onSelectShip: (id) => this.selectShip(id),
      onLaunchBattle: () => this.launchBattle(),
      onResume: () => this.resumeBattle(),
      onPause: () => this.pauseBattle(),
      onReturnToHangar: () => this.returnToHangar(),
      onRestartBattle: () => this.launchBattle(),
      onToggleCamera: () => this.toggleCameraMode(),
      onToggleHelp: () => {
        this.showHelp = !this.showHelp;
        this.sound.playUiClick();
      },
      onToggleMute: () => {
        this.sound.setMuted(!this.sound.isMuted());
      },
      onMusicVolumeChange: (v) => {
        this.sound.setMusicVolume(v);
      },
      onSfxVolumeChange: (v) => {
        this.sound.setSfxVolume(v);
      },
      onToggleInvertY: () => {
        this.invertGamepadY = !this.invertGamepadY;
        this.savePersistedSettings();
        this.sound.playUiClick();
      },
      onToggleInvertMouseY: () => {
        this.invertMouseY = !this.invertMouseY;
        this.savePersistedSettings();
        this.sound.playUiClick();
      },
      onToggleInvertGamepadY: () => {
        this.invertGamepadY = !this.invertGamepadY;
        this.savePersistedSettings();
        this.sound.playUiClick();
      },
      onSetMouseSensitivity: (v) => {
        this.input.setMouseSensitivity(v);
        this.savePersistedSettings();
      },
      onSetGamepadSensitivity: (v) => {
        this.input.setGamepadSensitivity(v);
        this.savePersistedSettings();
      },
      onToggleAutoCenter: () => {
        this.input.setAutoCenter(!this.input.getAutoCenter());
        this.savePersistedSettings();
        this.sound.playUiClick();
      },
      onSetGamepadPreset: (preset) => {
        this.input.setGamepadPreset(preset);
        this.savePersistedSettings();
        this.sound.playUiClick();
      },
    });

    this.hangarAnchor.name = 'HangarShipAnchor';
    this.scene.add(this.hangarAnchor);

    this.handleResizeBound = this.onResize.bind(this);
    window.addEventListener('resize', this.handleResizeBound);

    this.enterHangar();
    this.installDebugApi();

    this.lastFrameMs = performance.now();
    this.rafId = requestAnimationFrame(this.loop);
  }

  private loadPersistedSettings(): void {
    try {
      const raw = window.localStorage?.getItem(SETTINGS_STORAGE_KEY);
      if (!raw) return;
      const parsed = JSON.parse(raw) as Partial<PersistedSettings>;
      if (typeof parsed.mouseSensitivity === 'number') {
        this.input.setMouseSensitivity(parsed.mouseSensitivity);
      }
      if (typeof parsed.gamepadSensitivity === 'number') {
        this.input.setGamepadSensitivity(parsed.gamepadSensitivity);
      }
      if (typeof parsed.invertMouseY === 'boolean') {
        this.invertMouseY = parsed.invertMouseY;
      }
      if (typeof parsed.invertGamepadY === 'boolean') {
        this.invertGamepadY = parsed.invertGamepadY;
      }
      if (typeof parsed.autoCenter === 'boolean') {
        this.input.setAutoCenter(parsed.autoCenter);
      }
      if (parsed.gamepadPreset === 'modern' || parsed.gamepadPreset === 'classic') {
        this.input.setGamepadPreset(parsed.gamepadPreset);
      }
    } catch {
      // localStorage blocked or unavailable
    }
  }

  private savePersistedSettings(): void {
    try {
      const payload: PersistedSettings = {
        mouseSensitivity: this.input.getMouseSensitivity(),
        gamepadSensitivity: this.input.getGamepadSensitivity(),
        invertMouseY: this.invertMouseY,
        invertGamepadY: this.invertGamepadY,
        autoCenter: this.input.getAutoCenter(),
        gamepadPreset: this.input.getGamepadPreset(),
      };
      window.localStorage?.setItem(SETTINGS_STORAGE_KEY, JSON.stringify(payload));
    } catch {
      // localStorage blocked or unavailable
    }
  }

  private onResize(): void {
    const w = Math.max(1, window.innerWidth);
    const h = Math.max(1, window.innerHeight);
    this.camera.aspect = w / h;
    if (this.phase === 'hangar' && this.hangarModel) {
      const fit = this.cameraRig.fitHangarToObject(this.hangarModel.root, w, h);
      const pad = this.environment.fitHangarPadToShip(
        fit.lowestY,
        fit.horizRadius,
        fit.centerX,
        fit.centerZ
      );
      this.cameraRig.setHangarPadBounds(
        pad.padRadius,
        pad.padBottomY,
        pad.padCenterX,
        pad.padCenterZ
      );
    } else {
      this.cameraRig.clearHangarViewOffset();
      this.camera.updateProjectionMatrix();
    }
    this.postProcessing.resize(w, h);
  }

  private enterHangar(): void {
    this.frozenForCapture = false;
    this.citadelOrbitPreviewActive = false;
    this.phase = 'hangar';
    this.showHelp = false;
    this.input.setPhase('hangar');
    this.combat.reset();
    this.battle.clearArena();
    this.disposePlayerModel();

    this.postProcessing.setHangarMode(true);
    this.environment.setHangarMode(true, this.faction);
    this.cameraRig.setFactionTheme(this.faction);
    this.hangarAnchor.visible = true;
    this.rebuildHangarShip();
    this.syncTrailerPolishSceneVisibility();

    this.sound.setEngineState(this.faction, this.shipId, 0, false, false);
    this.sound.setMusicMode('hangar');
  }

  private rebuildHangarShip(): void {
    if (this.hangarModel) {
      this.hangarAnchor.remove(this.hangarModel.root);
      this.hangarModel.dispose?.();
      this.hangarModel = null;
    }

    const model = buildPlayableShip(this.shipId, { detail: 'hero' });
    this.hangarModel = model;

    model.root.traverse((obj) => {
      if ((obj as THREE.Mesh).isMesh) {
        obj.castShadow = true;
        obj.receiveShadow = true;
      }
    });

    this.hangarAnchor.add(model.root);
    model.root.position.set(0, 0, 0);
    model.root.rotation.set(0, 0, 0);
    model.updateAnimation?.(0.016, this.elapsedTime, {
      combatMode: true,
      throttle: 0.45,
      boosting: false,
    });

    // Fit camera to actual ship mesh vertices ONLY (55-65% W / 65-75% H of safe area) & compact plinth
    // Raise Marlin default pitch to 0.42 rad so its iconic circular top saucer shines instead of edge-on!
    this.cameraRig.setDefaultHangarPitch(this.shipId === 'marlin' ? 0.42 : 0.24);
    const fit = this.cameraRig.fitHangarToObject(
      model.root,
      Math.max(1, window.innerWidth),
      Math.max(1, window.innerHeight)
    );
    const pad = this.environment.fitHangarPadToShip(
      fit.lowestY,
      fit.horizRadius,
      fit.centerX,
      fit.centerZ
    );
    this.cameraRig.setHangarPadBounds(
      pad.padRadius,
      pad.padBottomY,
      pad.padCenterX,
      pad.padCenterZ
    );
  }

  private disposePlayerModel(): void {
    if (this.playerModel) {
      this.scene.remove(this.playerModel.root);
      this.playerModel.dispose?.();
      this.playerModel = null;
    }
    for (const mat of this.playerClonedMaterials) {
      mat.dispose();
    }
    this.playerClonedMaterials.length = 0;
  }

  /**
   * Round 13 P0: Clones non-emissive glossy/metallic hull materials strictly on the battle player ship
   * (never mutating shared BrickMaterials cache or Hangar models) with satin anti-glare roughness/clearcoat
   * so NO 360-deg grazing mirror reflection of the sun can clip white >= 245 on the chase-cam player hull!
   */
  private applyBattleAntiGlareToPlayerModel(model: ShipModelHandle): void {
    const engineSet = new Set<THREE.Object3D>(model.engineMeshes);
    const cloneMap = new Map<THREE.Material, THREE.Material>();

    const calmMaterial = (src: THREE.Material): THREE.Material => {
      const existing = cloneMap.get(src);
      if (existing) return existing;
      if (!(src instanceof THREE.MeshStandardMaterial)) return src;
      if (src.transparent || (src.emissiveIntensity ?? 0) > 0.05) return src;

      const phys = src as THREE.MeshPhysicalMaterial;
      const needsCalm =
        src.roughness < 0.48 ||
        (typeof phys.clearcoat === 'number' && phys.clearcoat > 0.04) ||
        src.envMapIntensity > 0.26;
      if (!needsCalm) return src;

      const cloned = src.clone();
      cloned.roughness = Math.max(cloned.roughness, 0.48);
      cloned.envMapIntensity = Math.min(cloned.envMapIntensity, 0.24);
      if (cloned instanceof THREE.MeshPhysicalMaterial) {
        cloned.clearcoat = Math.min(cloned.clearcoat, 0.04);
        cloned.clearcoatRoughness = Math.max(cloned.clearcoatRoughness, 0.48);
        cloned.specularIntensity = Math.min(cloned.specularIntensity, 0.36);
      }
      cloneMap.set(src, cloned);
      this.playerClonedMaterials.push(cloned);
      return cloned;
    };

    model.root.traverse((obj) => {
      if (engineSet.has(obj)) return;
      const mesh = obj as THREE.Mesh;
      if (!mesh.isMesh || !mesh.material) return;
      if (Array.isArray(mesh.material)) {
        mesh.material = mesh.material.map(calmMaterial);
      } else {
        mesh.material = calmMaterial(mesh.material);
      }
    });
  }

  public selectFaction(faction: Faction): void {
    if (this.phase !== 'hangar') {
      this.faction = faction;
      this.shipId = getDefaultShipForFaction(faction);
      this.enterHangar();
      return;
    }
    if (this.faction === faction) return;
    this.faction = faction;
    this.shipId = getDefaultShipForFaction(faction);
    this.environment.setHangarMode(true, this.faction);
    this.cameraRig.setFactionTheme(this.faction);
    this.rebuildHangarShip();
    this.sound.playUiClick();
  }

  public selectShip(id: ShipId): void {
    const spec = SHIP_CATALOG[id];
    if (!spec) return;
    this.faction = spec.faction;
    this.shipId = id;
    if (this.phase === 'hangar') {
      this.environment.setHangarMode(true, this.faction);
      this.cameraRig.setFactionTheme(this.faction);
      this.rebuildHangarShip();
    }
    this.sound.playUiClick();
  }

  public launchBattle(): void {
    this.frozenForCapture = false;
    this.citadelOrbitPreviewActive = false;
    this.sound.unlock();
    this.sound.playUiClick();

    this.hangarAnchor.visible = false;
    this.postProcessing.setHangarMode(false);
    this.environment.setHangarMode(false, this.faction);
    this.cameraRig.setFactionTheme(this.faction);

    this.disposePlayerModel();
    const playerModel = buildPlayableShip(this.shipId, { detail: 'hero' });
    this.applyBattleAntiGlareToPlayerModel(playerModel);
    this.playerModel = playerModel;
    this.scene.add(playerModel.root);

    this.phase = 'playing';
    this.showHelp = false;
    this.victoryHeadline = '';
    this.victorySubtext = '';
    this.input.setPhase('playing');
    this.input.recenterAim();

    this.battle.startBattle(
      this.faction,
      this.shipId,
      playerModel,
      this.flight,
      this.combat,
      this.sound
    );

    const spec = SHIP_CATALOG[this.shipId];
    playerModel.root.position.copy(this.flight.position);
    playerModel.root.quaternion.copy(this.flight.quaternion);
    this.cameraRig.setMode('chase');
    this.cameraRig.resetForLaunch(this.flight.position, this.flight.quaternion, spec);
    this.postProcessing.pulseBloom(0.24);
    this.syncTrailerPolishSceneVisibility();

    // Pre-compile ALL combat/FX/arena/GTAO/post-processing WebGL shaders with frustumCulled=false
    // BEFORE frame 1 so zero lazy `gl.linkProgram` stalls fire mid-combat!
    this.prewarmBattleShaders();

    // Refresh playEnteredAtMs & request lock AFTER arena build + shader prewarm so G3 async grace isn't eaten!
    this.input.markPlayStartNow();
    this.input.requestFlightPointerLock();

    this.sound.setMusicMode('battle');
    this.sound.setEngineState(this.faction, this.shipId, this.flight.throttle, false, true);
  }

  /**
   * Forces EVERY battle mesh, initially-hidden arena subsystem/core mesh, cockpit frame, AND
   * hidden combat InstancedMesh pool through BOTH `renderer.compile()` AND `postProcessing.prewarm()`
   * (`RenderPass` + `GTAOPass` overrideMaterial + `Bloom` + `OutputPass`) with `frustumCulled = false`
   * so WebGL compiles 100% of shader variants ahead of frame 1 (zero mid-combat `gl.linkProgram` stalls!).
   */
  private prewarmBattleShaders(): void {
    const savedFrustum: Array<[THREE.Object3D, boolean]> = [];
    const savedArenaVis: Array<[THREE.Object3D, boolean]> = [];
    const savedCockpitVis = this.cameraRig.getMode() === 'cockpit';

    const arenaRoot = this.battle.getArenaRoot();
    arenaRoot.traverse((obj) => {
      // Never toggle lights (preserves exact battle light-count shader defines!)
      if ((obj as THREE.Light).isLight) return;
      if (!obj.visible) {
        savedArenaVis.push([obj, false]);
        obj.visible = true;
      }
    });
    this.cameraRig.setCockpitFrameVisible(true);

    const runUnclippedComposerPrewarm = (): void => {
      // Disable frustum culling across the entire scene AFTER combat.setPrewarmState(true)
      // so off-camera prewarm pools at (0, -9999, 0) AND behind-camera capital ships submit to GTAOPass!
      savedFrustum.length = 0;
      this.scene.traverse((obj) => {
        if (obj.frustumCulled) {
          savedFrustum.push([obj, true]);
          obj.frustumCulled = false;
        }
      });
      this.postProcessing.prewarm();
    };

    try {
      let ranCallback = false;
      if (this.combat.prewarm) {
        this.combat.prewarm(this.renderer, this.camera, () => {
          ranCallback = true;
          runUnclippedComposerPrewarm();
        });
      }
      if (!ranCallback) {
        this.combat.setPrewarmState?.(true);
        try {
          runUnclippedComposerPrewarm();
        } finally {
          this.combat.setPrewarmState?.(false);
        }
      }
    } finally {
      for (let i = 0; i < savedFrustum.length; i++) {
        savedFrustum[i][0].frustumCulled = savedFrustum[i][1];
      }
      for (let i = 0; i < savedArenaVis.length; i++) {
        savedArenaVis[i][0].visible = savedArenaVis[i][1];
      }
      this.cameraRig.setCockpitFrameVisible(savedCockpitVis);
    }

    // Render one pristine launch frame after restoring visibility & frustum culling
    this.postProcessing.render();
  }

  public pauseBattle(): void {
    if (this.phase !== 'playing') return;
    this.phase = 'paused';
    this.input.setPhase('paused');
    this.sound.setEngineState(this.faction, this.shipId, 0, false, false);
    this.sound.playUiClick();
  }

  public resumeBattle(): void {
    if (this.phase !== 'paused') return;
    this.phase = 'playing';
    this.showHelp = false;
    this.input.setPhase('playing');
    this.input.requestFlightPointerLock();
    this.sound.setEngineState(
      this.faction,
      this.shipId,
      this.flight.throttle,
      this.flight.boosting,
      this.battle.playerAlive
    );
    this.sound.playUiClick();
  }

  public returnToHangar(): void {
    this.sound.playUiClick();
    this.enterHangar();
  }

  public toggleCameraMode(): void {
    const next: CameraMode = this.cameraRig.getMode() === 'chase' ? 'cockpit' : 'chase';
    this.cameraRig.setMode(next);
    this.sound.playUiClick();
  }

  private finishBattle(type: 'victory' | 'defeat', headline: string, subtext: string): void {
    this.phase = type;
    this.victoryHeadline = headline;
    this.victorySubtext = subtext;
    this.input.setPhase(type);
    this.sound.setEngineState(this.faction, this.shipId, 0, false, false);
    this.sound.setMusicMode(type);
  }

  private recordCaptureEvent(
    type: CaptureEventType,
    extra?: Omit<CaptureEvent, 'type' | 'elapsedTime' | 'battleTime'>
  ): void {
    if (this.captureEvents.length >= 2400) {
      this.captureEvents.shift();
    }
    this.captureEvents.push({
      type,
      elapsedTime: Number(this.elapsedTime.toFixed(4)),
      battleTime: Number(this.battle.stats.elapsedSeconds.toFixed(4)),
      ...extra,
    });
  }

  private createRecordingSoundProxy(base: SoundManager): SoundController {
    return {
      unlock: () => base.unlock(),
      setMusicMode: (mode) => base.setMusicMode(mode),
      setEngineState: (faction, shipId, throttle, boosting, active) =>
        base.setEngineState(faction, shipId, throttle, boosting, active),
      playLaser: (faction, heavy, volume) => {
        this.recordCaptureEvent(faction === 'light' ? 'laser_aurora' : 'laser_obsidian', {
          faction,
          heavy: Boolean(heavy),
          intensity: volume,
        });
        base.playLaser(faction, heavy, volume);
      },
      playSecondaryFire: (type: SecondaryWeaponType) => {
        const evtType: CaptureEventType =
          type === 'rift_mine'
            ? 'rift_launch'
            : type === 'mag_bomb'
              ? 'bomb_launch'
              : type === 'hornet_missile'
                ? 'missile_launch'
                : 'torpedo_launch';
        this.recordCaptureEvent(evtType, { faction: this.faction });
        base.playSecondaryFire(type);
      },
      playRiftDetonation: () => {
        this.recordCaptureEvent('rift_detonate', { faction: this.faction });
        base.playRiftDetonation();
      },
      playExplosion: (scale, distance) => {
        if (scale !== 'hit') {
          const evtType: CaptureEventType =
            scale === 'citadel'
              ? 'citadel_detonation'
              : scale === 'capital'
                ? 'capital_explosion'
                : scale === 'subsystem'
                  ? 'subsystem_explosion'
                  : scale === 'rift'
                    ? 'rift_detonate'
                    : 'fighter_explosion';
          this.recordCaptureEvent(evtType, {
            distance: typeof distance === 'number' ? Number(distance.toFixed(1)) : undefined,
          });
        }
        base.playExplosion(scale, distance);
      },
      playBrickShatter: (intensity) => {
        this.recordCaptureEvent('brick_shatter', { intensity });
        base.playBrickShatter(intensity);
      },
      playHit: (shielded) => base.playHit(shielded),
      playHitTick: (killed) => base.playHitTick?.(killed),
      playShieldBreak: () => {
        this.recordCaptureEvent('shield_break');
        base.playShieldBreak?.();
      },
      playLockTick: (locked) => base.playLockTick(locked),
      playBoost: () => {
        this.recordCaptureEvent('boost', { faction: this.faction });
        base.playBoost();
      },
      playWarp: () => {
        this.recordCaptureEvent('warp', { faction: this.faction });
        base.playWarp();
      },
      playEnemyFlyby: () => {
        this.recordCaptureEvent('enemy_flyby');
        base.playEnemyFlyby();
      },
      playSiegeBeamCharge: () => {
        this.recordCaptureEvent('siege_beam_charge');
        base.playSiegeBeamCharge();
      },
      playSiegeBeamFire: () => {
        this.recordCaptureEvent('siege_beam_fire');
        base.playSiegeBeamFire();
      },
      playUiClick: () => base.playUiClick(),
      playUiHover: () => base.playUiHover(),
      setMuted: (muted) => base.setMuted(muted),
      isMuted: () => base.isMuted(),
      setMusicVolume: (v) => base.setMusicVolume(v),
      setSfxVolume: (v) => base.setSfxVolume(v),
      getVolumes: () => base.getVolumes(),
      dispose: () => base.dispose(),
    };
  }

  private syncEndModalCaptureVisibility(): void {
    const endModal = this.uiRoot.querySelector<HTMLElement>('[data-modal="endgame"]');
    if (endModal) {
      endModal.style.display = this.hideEndModalForCapture ? 'none' : '';
    }
    const hudLayer = this.uiRoot.querySelector<HTMLElement>('.hud-root, .hud-layer');
    if (hudLayer) {
      hudLayer.style.display = this.hideHudForCapture ? 'none' : '';
    }
  }

  private syncTrailerPolishSceneVisibility(): void {
    this.environment.setDistantPlanetsVisible(!this.trailerPolishMode);
    const hideSpaceFx =
      this.trailerPolishMode &&
      (this.phase === 'victory' ||
        this.phase === 'defeat' ||
        this.battle.isDetonating() ||
        this.citadelOrbitPreviewActive);
    const fxObj = this.scene.getObjectByName('BRICK_SpaceFX');
    if (fxObj) {
      fxObj.visible = !hideSpaceFx;
    }
    const combatDustApi = this.combat as unknown as {
      setSpaceDustVisible?: (visible: boolean) => void;
    };
    if (hideSpaceFx) {
      combatDustApi.setSpaceDustVisible?.(false);
    } else if (!this.battle.citadel?.destroyed) {
      combatDustApi.setSpaceDustVisible?.(true);
    }
  }

  private readonly loop = (nowMs: number): void => {
    if (this.disposed) return;
    this.rafId = requestAnimationFrame(this.loop);

    if (this.frozenForCapture) {
      this.lastFrameMs = nowMs;
      this.postProcessing.render();
      this.ui.render(this.buildHudSnapshot());
      this.syncEndModalCaptureVisibility();
      return;
    }

    const rawDt = (nowMs - this.lastFrameMs) / 1000;
    this.lastFrameMs = nowMs;
    const dt = Math.min(0.05, Math.max(0.001, rawDt));

    this.fpsFrames += 1;
    this.fpsAccum += rawDt;
    if (this.fpsAccum >= 0.45) {
      this.fps = Math.round(this.fpsFrames / this.fpsAccum);
      this.fpsFrames = 0;
      this.fpsAccum = 0;
    }

    this.stepSimulationTick(dt, false);
  };

  private buildCaptureFlightInput(): FlightInputState {
    const base = this.input.getFlightState();
    const ctrl = this.captureSimControls;
    if (!ctrl) return base;

    const aimX = THREE.MathUtils.clamp(ctrl.aimX ?? 0, -1, 1);
    const aimY = THREE.MathUtils.clamp(ctrl.aimY ?? 0, -1, 1);
    const roll = THREE.MathUtils.clamp(ctrl.roll ?? 0, -1, 1);
    const w = Math.max(1, window.innerWidth);
    const h = Math.max(1, window.innerHeight);
    const ringR = base.flightRingRadius || Math.min(w, h) * 0.24;
    const vx = aimX * ringR;
    const vy = aimY * ringR;
    const virtualCursorX = THREE.MathUtils.clamp(0.5 + vx / w, 0.05, 0.95);
    const virtualCursorY = THREE.MathUtils.clamp(0.5 + vy / h, 0.05, 0.95);
    const reticleX = THREE.MathUtils.clamp(0.5 + (vx * 0.35) / w, 0.08, 0.92);
    const reticleY = THREE.MathUtils.clamp(0.5 + (vy * 0.35) / h, 0.08, 0.92);
    return {
      ...base,
      aimX,
      aimY,
      throttleUp: false,
      throttleDown: false,
      analogThrottleNudge: 0,
      rollLeft: roll < -0.25,
      rollRight: roll > 0.25,
      analogRoll: roll,
      boost: Boolean(ctrl.boost),
      firePrimary: Boolean(ctrl.firePrimary),
      fireSecondary: Boolean(ctrl.fireSecondary),
      usingGamepad: false,
      virtualCursorX,
      virtualCursorY,
      reticleX,
      reticleY,
    };
  }

  private stepSimulationTick(dt: number, captureStep: boolean): void {
    this.elapsedTime += dt;

    if (!captureStep) {
      this.input.pollGamepad(dt);
    }
    const actions: FrameInputActions = captureStep
      ? {
          togglePause: false,
          toggleCamera: false,
          toggleHelp: false,
          toggleMute: false,
          cycleTarget: false,
          targetAttacker: false,
          fireSecondaryPressed: false,
          pointerLockLostPause: false,
          hangarFactionToggle: false,
          hangarShipDelta: 0,
          menuNav: null,
          menuConfirm: false,
          menuBack: false,
        }
      : this.input.consumeActions();

    if (actions.toggleMute) {
      this.sound.setMuted(!this.sound.isMuted());
    }

    const spec = SHIP_CATALOG[this.shipId];

    if (this.phase === 'hangar') {
      if (!captureStep) {
        this.handleHangarInput(actions);
        const drag = this.input.consumeHangarOrbit();
        this.cameraRig.applyHangarDrag(drag.dx, drag.dy, drag.zoom, drag.dragging);
      }
      const orbitSpeed = captureStep ? this.captureSimControls?.hangarOrbitSpeed : undefined;
      this.cameraRig.updateHangar(dt, spec, orbitSpeed);

      if (this.hangarModel) {
        this.hangarModel.root.position.y = Math.sin(this.elapsedTime * 1.35) * 0.14;
        this.hangarModel.updateAnimation?.(dt, this.elapsedTime, {
          combatMode: true,
          throttle: 0.45,
          boosting: false,
        });
      }
    } else if (this.phase === 'playing') {
      // E3: Auto-pause cleanly when browser releases pointer lock (e.g. Esc)
      if (actions.togglePause || actions.pointerLockLostPause) {
        if (actions.togglePause && !actions.pointerLockLostPause && this.showHelp) {
          this.showHelp = false;
        } else {
          this.pauseBattle();
        }
      } else {
        if (actions.toggleHelp) {
          this.showHelp = !this.showHelp;
        }
        if (actions.menuBack && this.showHelp) {
          this.showHelp = false;
        }
        if (actions.toggleCamera) {
          this.toggleCameraMode();
        }
        if (actions.cycleTarget) {
          this.battle.cycleTarget(this.flight, this.combat, this.sound);
        }
        if (actions.targetAttacker) {
          this.battle.targetMyAttacker(this.flight, this.combat, this.sound);
        }

        const flightInput = captureStep
          ? this.buildCaptureFlightInput()
          : this.input.getFlightState();

        if (captureStep && this.captureSimControls) {
          if (typeof this.captureSimControls.throttle === 'number') {
            this.flight.throttle = THREE.MathUtils.clamp(this.captureSimControls.throttle, 0, 1);
          }
          const wantsSec = Boolean(this.captureSimControls.fireSecondary);
          if (wantsSec && !this.prevCaptureFireSecondary && this.playerModel) {
            this.battle.tryFireSecondary(
              this.flight,
              this.playerModel,
              this.combat,
              this.sound
            );
          }
          this.prevCaptureFireSecondary = wantsSec;
        } else if (actions.fireSecondaryPressed && this.playerModel) {
          this.battle.tryFireSecondary(
            this.flight,
            this.playerModel,
            this.combat,
            this.sound
          );
        }

        if (this.playerModel) {
          const activeInvertY = flightInput.usingGamepad
            ? this.invertGamepadY
            : this.invertMouseY;
          const battleClock = this.battle.stats.elapsedSeconds;
          const events = this.battle.update(
            dt,
            battleClock,
            flightInput,
            this.flight,
            this.camera,
            this.playerModel,
            this.combat,
            this.sound,
            activeInvertY
          );

          if (events.cameraShake > 0) {
            this.cameraRig.addShake(events.cameraShake);
          }
          if (events.bloomPulse > 0) {
            this.postProcessing.pulseBloom(events.bloomPulse);
          }
          if (!captureStep && events.rumbleMs > 0) {
            this.input.rumble(events.rumbleWeak, events.rumbleStrong, events.rumbleMs);
          }

          const keepVictoryOrbit =
            this.battle.isDetonating() ||
            this.citadelOrbitPreviewActive ||
            Boolean(events.outcome) ||
            Boolean(this.battle.citadel?.destroyed);

          if (keepVictoryOrbit) {
            const dsPos = this.battle.getCitadelWorldPosition(this.tmpVec);
            this.cameraRig.updateVictoryOrbit(dt, dsPos, this.camera.aspect < 1.0 ? 960 : 780);
          } else {
            const effectiveAimY = activeInvertY ? -flightInput.aimY : flightInput.aimY;
            this.cameraRig.updateFlight(
              dt,
              this.flight.position,
              this.flight.quaternion,
              this.flight.speed,
              this.flight.boosting,
              this.flight.visualBank,
              flightInput.aimX,
              effectiveAimY,
              spec,
              this.playerModel.cockpitOffset,
              this.battle.playerAlive
            );
          }

          if (this.battle.playerAlive) {
            this.playerModel.root.visible =
              this.cameraRig.getMode() !== 'cockpit' && !keepVictoryOrbit;
          }

          if (this.battle.citadel) {
            const battleSec = this.battle.stats.elapsedSeconds;
            this.combat.update(dt, {
              player: this.battle.playerAgent,
              capitalShips: this.battle.capitalShips,
              citadel: this.battle.citadel,
              camera: this.camera,
              cameraVelocity: this.cameraRig.velocity,
              playerBoosting: this.flight.boosting,
              waveNumber: this.battle.waveNumber,
              elapsedTime: battleSec,
              battleElapsedSec: battleSec,
              playerFaction: this.faction,
            });
          }

          this.sound.setEngineState(
            this.faction,
            this.shipId,
            this.flight.throttle,
            this.flight.boosting,
            this.battle.playerAlive
          );

          if (events.outcome) {
            this.finishBattle(
              events.outcome.type,
              events.outcome.headline,
              events.outcome.subtext
            );
          }
        }
      }
    } else if (this.phase === 'paused') {
      if (actions.togglePause) {
        this.resumeBattle();
      } else if (actions.menuNav) {
        if (this.ui.handleMenuNav) {
          this.ui.handleMenuNav(actions.menuNav);
        } else if (actions.menuNav === 'confirm' || actions.menuNav === 'back') {
          this.resumeBattle();
        }
      } else if (actions.menuBack) {
        this.resumeBattle();
      }
    } else if (this.phase === 'victory' || this.phase === 'defeat') {
      const dsPos = this.battle.getCitadelWorldPosition(this.tmpVec);
      this.cameraRig.updateVictoryOrbit(dt, dsPos, this.camera.aspect < 1.0 ? 960 : 840);
      if (this.playerModel && this.battle.citadel?.destroyed) {
        this.playerModel.root.visible = false;
      }
      if (this.battle.citadel) {
        const battleSec = this.battle.stats.elapsedSeconds;
        this.combat.update(dt * 0.45, {
          player: this.battle.playerAgent,
          capitalShips: this.battle.capitalShips,
          citadel: this.battle.citadel,
          camera: this.camera,
          cameraVelocity: this.cameraRig.velocity,
          playerBoosting: false,
          waveNumber: this.battle.waveNumber,
          elapsedTime: battleSec,
          battleElapsedSec: battleSec,
          playerFaction: this.faction,
        });
      }

      if (actions.menuNav && this.ui.handleMenuNav) {
        this.ui.handleMenuNav(actions.menuNav);
      } else if (actions.menuConfirm) {
        this.launchBattle();
      } else if (actions.menuBack) {
        this.returnToHangar();
      }
    }

    this.syncTrailerPolishSceneVisibility();
    this.environment.update(dt, this.camera);
    this.postProcessing.update(dt);
    this.postProcessing.render();

    this.ui.render(this.buildHudSnapshot());
    this.syncEndModalCaptureVisibility();
  }

  private handleHangarInput(actions: ReturnType<InputManager['consumeActions']>): void {
    if (actions.hangarFactionToggle) {
      this.selectFaction(this.faction === 'light' ? 'dark' : 'light');
    }
    if (actions.hangarShipDelta !== 0) {
      const list = getShipsByFaction(this.faction);
      const curIdx = Math.max(
        0,
        list.findIndex((s) => s.id === this.shipId)
      );
      const nextIdx = (curIdx + actions.hangarShipDelta + list.length) % list.length;
      this.selectShip(list[nextIdx].id);
    }
    if (actions.menuConfirm) {
      this.launchBattle();
    }
    if (actions.toggleHelp) {
      this.showHelp = !this.showHelp;
    }
  }

  private buildHudSnapshot(): HudSnapshot {
    const spec = SHIP_CATALOG[this.shipId];
    const flightInput =
      this.frozenForCapture && this.captureSimControls
        ? this.buildCaptureFlightInput()
        : this.input.getFlightState();
    const volumes = this.sound.getVolumes();
    const gp = this.input.getGamepadInfo();

    const inBattle = this.phase !== 'hangar' && Boolean(this.battle.citadel);
    const projections = inBattle
      ? this.battle.buildHudProjections(this.flight, this.camera, this.combat)
      : {
          boresightX: 0.5,
          boresightY: 0.5,
          lockedTarget: null,
          objectiveMarker: null,
          damageIndicators: [],
          attackerWarning: false,
          attackerAngle: Math.PI / 2,
          killFloaters: [],
          radarBlips: [],
          objectiveTitle:
            this.faction === 'light'
              ? 'DESTROY THE CITADEL'
              : 'DEFEND THE CITADEL',
          objectiveDetail:
            this.faction === 'light'
              ? 'Destroy the 4 Defense Towers to expose the Reactor Core.'
              : 'Intercept Aurora bombers and destroy the Aurora Flagships.',
          citadelIntegrity: 1,
          citadelDefenseNodesAlive: 4,
          citadelDefenseNodesTotal: 4,
          citadelCoreExposed: false,
          auroraCapitalAlive: 4,
          auroraCapitalTotal: 4,
          auroraFlagshipsAlive: 2,
          auroraFlagshipsTotal: 2,
          obsidianCapitalAlive: 3,
          obsidianCapitalTotal: 3,
          siegeBeamPhase: 'idle' as const,
          siegeBeamCharging: false,
          siegeBeamFiring: false,
          siegeBeamChargeRatio: 0,
          siegeBeamCountdownSec: 42,
          allyFightersAlive: 0,
          enemyFightersAlive: 0,
        };

    const cooldownRatio =
      spec.secondaryCooldown > 0
        ? THREE.MathUtils.clamp(
            this.battle.secondaryCooldown / spec.secondaryCooldown,
            0,
            1
          )
        : 0;

    return {
      phase: this.phase,
      faction: this.faction,
      shipId: this.shipId,
      shipSpec: spec,
      cameraMode: this.cameraRig.getMode(),

      playerAlive: inBattle ? this.battle.playerAlive : true,
      respawnTimer: inBattle ? Math.max(0, this.battle.respawnTimer) : 0,
      hull: inBattle ? this.battle.playerAgent.hp : spec.maxHull,
      maxHull: spec.maxHull,
      shields: inBattle ? this.battle.playerAgent.shields : spec.maxShields,
      maxShields: spec.maxShields,
      speed: inBattle ? this.flight.speed : 0,
      maxSpeed: spec.maxSpeed,
      throttle: inBattle ? this.flight.throttle : 0,
      boost: inBattle ? this.flight.boostEnergy : 1,
      boosting: inBattle ? this.flight.boosting : false,

      weaponHeat: inBattle ? this.battle.weaponHeat : 0,
      weaponOverheated: inBattle ? this.battle.weaponOverheated : false,
      secondaryName: spec.secondaryWeaponName,
      secondaryType: spec.secondaryWeapon,
      secondaryAmmo: inBattle ? this.battle.secondaryAmmo : spec.secondaryAmmo,
      secondaryMaxAmmo: spec.secondaryAmmo,
      secondaryCooldownRatio: inBattle ? cooldownRatio : 0,

      damageFlash: inBattle ? this.battle.damageFlash : 0,
      shieldHitFlash: inBattle ? this.battle.shieldHitFlash : 0,
      hitMarkerFlash: inBattle ? this.battle.hitMarkerFlash : 0,
      killMarkerFlash: inBattle ? this.battle.killMarkerFlash : 0,

      reticleX: flightInput.reticleX,
      reticleY: flightInput.reticleY,
      flightRingRadius: flightInput.flightRingRadius,
      virtualCursorX: flightInput.virtualCursorX,
      virtualCursorY: flightInput.virtualCursorY,
      boresightX: projections.boresightX,
      boresightY: projections.boresightY,
      pointerLocked: flightInput.pointerLocked,
      usingGamepad: flightInput.usingGamepad,
      gamepadPreset: this.input.getGamepadPreset(),
      damageIndicators: projections.damageIndicators,
      attackerWarning: projections.attackerWarning,
      attackerAngle: projections.attackerAngle,
      attackerWarningCount: inBattle ? this.battle.attackerWarningCount : 0,
      killFloaters: projections.killFloaters,
      launchHintTimer: inBattle ? this.battle.launchHintTimer : 0,
      spawnProtectionRatio: inBattle ? this.battle.getSpawnProtectionRatio() : 0,

      lockedTarget: projections.lockedTarget,
      objectiveMarker: projections.objectiveMarker,
      radarBlips: projections.radarBlips,

      objectiveTitle: projections.objectiveTitle,
      objectiveDetail: projections.objectiveDetail,
      citadelIntegrity: projections.citadelIntegrity,
      citadelDefenseNodesAlive: projections.citadelDefenseNodesAlive,
      citadelDefenseNodesTotal: projections.citadelDefenseNodesTotal,
      citadelCoreExposed: projections.citadelCoreExposed,
      auroraCapitalAlive: projections.auroraCapitalAlive,
      auroraCapitalTotal: projections.auroraCapitalTotal,
      auroraFlagshipsAlive: projections.auroraFlagshipsAlive,
      auroraFlagshipsTotal: projections.auroraFlagshipsTotal,
      obsidianCapitalAlive: projections.obsidianCapitalAlive,
      obsidianCapitalTotal: projections.obsidianCapitalTotal,
      siegeBeamPhase: projections.siegeBeamPhase,
      siegeBeamCharging: projections.siegeBeamCharging,
      siegeBeamFiring: projections.siegeBeamFiring,
      siegeBeamChargeRatio: projections.siegeBeamChargeRatio,
      siegeBeamCountdownSec: projections.siegeBeamCountdownSec,
      waveNumber: this.battle.waveNumber,
      allyFightersAlive: projections.allyFightersAlive,
      enemyFightersAlive: projections.enemyFightersAlive,

      stats: { ...this.battle.stats },
      feed: this.battle.feed,
      victoryHeadline: this.victoryHeadline || undefined,
      victorySubtext: this.victorySubtext || undefined,

      fps: this.fps,
      showHelp: this.showHelp,
      muted: volumes.muted,
      musicVolume: volumes.music,
      sfxVolume: volumes.sfx,
      gamepadConnected: gp.connected,
      gamepadName: gp.name,
      invertY: this.invertGamepadY,
      invertMouseY: this.invertMouseY,
      invertGamepadY: this.invertGamepadY,
      mouseSensitivity: this.input.getMouseSensitivity(),
      gamepadSensitivity: this.input.getGamepadSensitivity(),
      autoCenter: this.input.getAutoCenter(),
    };
  }

  private installDebugApi(): void {
    const api: SpaceBattleDebugApi = {
      getState: () => {
        const gp = this.input.getGamepadInfo();
        const ds = this.battle.citadel;
        const counts = this.combat.getActiveCounts();
        const auroraCapAlive = this.battle.capitalShips.filter(
          (c) => c.faction === 'light' && !c.destroyed
        ).length;
        const auroraFlagshipsAlive = this.battle.capitalShips.filter(
          (c) => c.faction === 'light' && c.type === 'carrier' && !c.destroyed
        ).length;
        const impCapAlive = this.battle.capitalShips.filter(
          (c) => c.faction === 'dark' && !c.destroyed
        ).length;
        return {
          phase: this.phase,
          faction: this.faction,
          shipId: this.shipId,
          cameraMode: this.cameraRig.getMode(),
          playerAlive: this.battle.playerAlive,
          citadelIntegrity: ds && ds.maxHp > 0 ? Math.max(0, ds.hp / ds.maxHp) : 0,
          citadelCoreExposed: Boolean(ds?.coreExposed),
          defenseNodesAlive: ds
            ? ds.defenseNodes.filter((n) => !n.destroyed).length
            : 0,
          auroraCapitalAlive: auroraCapAlive,
          auroraFlagshipsAlive,
          obsidianCapitalAlive: impCapAlive,
          siegeBeamPhase: this.battle.siegeBeamPhase,
          allyFightersAlive:
            this.faction === 'light'
              ? counts.lightFighters + (this.battle.playerAlive ? 1 : 0)
              : counts.darkFighters + (this.battle.playerAlive ? 1 : 0),
          enemyFightersAlive:
            this.faction === 'light' ? counts.darkFighters : counts.lightFighters,
          waveNumber: this.battle.waveNumber,
          fps: this.fps,
          gamepadConnected: gp.connected,
          gamepadName: gp.name,
          invertY: this.invertGamepadY,
          invertMouseY: this.invertMouseY,
          invertGamepadY: this.invertGamepadY,
          mouseSensitivity: this.input.getMouseSensitivity(),
          gamepadSensitivity: this.input.getGamepadSensitivity(),
          autoCenter: this.input.getAutoCenter(),
          gamepadPreset: this.input.getGamepadPreset(),
          activeLasers: counts.projectiles,
        };
      },
      selectFaction: (f) => this.selectFaction(f),
      selectShip: (id) => this.selectShip(id),
      launchBattle: () => this.launchBattle(),
      returnToHangar: () => this.returnToHangar(),
      setCameraMode: (mode) => {
        this.cameraRig.clearQaOverride();
        this.cameraRig.setMode(mode);
      },
      setInvertY: (invert) => {
        this.invertGamepadY = Boolean(invert);
        this.savePersistedSettings();
      },
      setInvertMouseY: (invert) => {
        this.invertMouseY = Boolean(invert);
        this.savePersistedSettings();
      },
      setInvertGamepadY: (invert) => {
        this.invertGamepadY = Boolean(invert);
        this.savePersistedSettings();
      },
      setMouseSensitivity: (v) => {
        this.input.setMouseSensitivity(v);
        this.savePersistedSettings();
      },
      setGamepadSensitivity: (v) => {
        this.input.setGamepadSensitivity(v);
        this.savePersistedSettings();
      },
      setAutoCenter: (enabled) => {
        this.input.setAutoCenter(Boolean(enabled));
        this.savePersistedSettings();
      },
      setGamepadPreset: (preset: GamepadPreset) => {
        this.input.setGamepadPreset(preset);
        this.savePersistedSettings();
      },
      setHangarAngle: (yaw, pitch = 0.24) => {
        this.cameraRig.setHangarAngle(yaw, pitch);
      },
      setHangarPedestalVisible: (visible: boolean) => {
        this.environment.setHangarPedestalVisible(visible);
      },
      setFrozenForCapture: (frozen: boolean) => {
        const next = Boolean(frozen);
        this.frozenForCapture = next;
        this.lastFrameMs = performance.now();
        if (next) {
          // Immediately sync canvas + DOM HUD to the exact frozen simulation tick!
          this.postProcessing.render();
          this.ui.render(this.buildHudSnapshot());
          this.syncEndModalCaptureVisibility();
        }
      },
      stepCaptureFrame: (dt = 1 / 60) => {
        const safeDt = THREE.MathUtils.clamp(Number.isFinite(dt) ? dt : 1 / 60, 0.001, 0.05);
        this.stepSimulationTick(safeDt, true);
        return {
          elapsedTime: Number(this.elapsedTime.toFixed(4)),
          battleTime: Number(this.battle.stats.elapsedSeconds.toFixed(4)),
          phase: this.phase,
        };
      },
      setCaptureSimControls: (controls: CaptureSimControls | null) => {
        this.captureSimControls = controls ? { ...controls } : null;
        if (!controls || !controls.fireSecondary) {
          this.prevCaptureFireSecondary = false;
        }
      },
      getCaptureEvents: () => this.captureEvents.map((e) => ({ ...e })),
      clearCaptureEvents: () => {
        this.captureEvents.length = 0;
      },
      setHideEndModalForCapture: (hide: boolean) => {
        this.hideEndModalForCapture = Boolean(hide);
        this.syncEndModalCaptureVisibility();
      },
      setHideHudForCapture: (hide: boolean) => {
        this.hideHudForCapture = Boolean(hide);
        this.syncEndModalCaptureVisibility();
      },
      setTrailerPolishMode: (enabled: boolean) => {
        this.trailerPolishMode = Boolean(enabled);
        this.syncTrailerPolishSceneVisibility();
        if (this.frozenForCapture) {
          this.postProcessing.render();
          this.ui.render(this.buildHudSnapshot());
          this.syncEndModalCaptureVisibility();
        }
      },
      triggerCitadelDetonationNow: () => {
        const wasFrozen = this.frozenForCapture;
        if (this.phase !== 'playing' || !this.battle.citadel || this.battle.citadel.destroyed) {
          this.faction = 'light';
          this.shipId = 'kestrel';
          this.launchBattle();
        }
        const dsPos = this.battle.getCitadelWorldPosition(new THREE.Vector3());
        if (!this.citadelOrbitPreviewActive && !this.battle.isDetonating()) {
          this.cameraRig.snapVictoryOrbit(dsPos, this.camera.aspect < 1.0 ? 960 : 780, 0.34);
        }
        this.citadelOrbitPreviewActive = false;

        const combatInternal = this.combat as unknown as {
          explosions?: { reset?: () => void };
          spaceFX?: { reset?: () => void };
        };
        combatInternal.explosions?.reset?.();
        if (this.trailerPolishMode) {
          combatInternal.spaceFX?.reset?.();
        }

        this.battle.triggerCitadelDestruction(this.combat, this.sound, true);
        this.cameraRig.addShake(0.6);
        this.postProcessing.pulseBloom(0.35);
        if (this.playerModel) {
          this.playerModel.root.visible = false;
        }
        this.syncTrailerPolishSceneVisibility();
        this.frozenForCapture = wasFrozen;
        if (wasFrozen) {
          this.postProcessing.render();
          this.ui.render(this.buildHudSnapshot());
          this.syncEndModalCaptureVisibility();
        }
      },
      positionPlayerForShowcase: (preset: ShowcasePreset, opts?: ShowcaseOptions) => {
        const wasFrozen = this.frozenForCapture;
        const desiredShip: ShipId =
          preset === 'marlin_flyby'
            ? 'marlin'
            : preset === 'stinger_rift'
              ? 'stinger'
              : 'kestrel';
        const desiredFaction: Faction = SHIP_CATALOG[desiredShip].faction;

        if (
          this.phase !== 'playing' ||
          this.shipId !== desiredShip ||
          this.faction !== desiredFaction ||
          (preset === 'citadel_detonation' && this.battle.citadel?.destroyed)
        ) {
          this.faction = desiredFaction;
          this.shipId = desiredShip;
          this.launchBattle();
        }

        this.citadelOrbitPreviewActive =
          preset === 'citadel_detonation' && opts?.detonate === false;

        // Clear stray bolts (and warp burst / stale explosion rings in trailer polish / detonation)
        const combatInternal = this.combat as unknown as {
          projectiles?: { reset?: () => void };
          explosions?: { reset?: () => void };
          spaceFX?: { reset?: () => void };
        };
        combatInternal.projectiles?.reset?.();
        if (this.trailerPolishMode) {
          combatInternal.spaceFX?.reset?.();
        }
        if (preset === 'citadel_detonation') {
          combatInternal.explosions?.reset?.();
        }
        this.cameraRig.clearQaOverride();

        const res = this.battle.positionPlayerForShowcase(
          preset,
          this.flight,
          this.combat,
          this.sound,
          opts
        );

        if (preset === 'citadel_detonation') {
          const dsPos = this.battle.getCitadelWorldPosition(new THREE.Vector3());
          this.cameraRig.snapVictoryOrbit(
            dsPos,
            this.camera.aspect < 1.0 ? 960 : 780,
            opts?.orbitAngle ?? 0.34
          );
          if (opts?.detonate !== false) {
            this.cameraRig.addShake(0.6);
            this.postProcessing.pulseBloom(0.35);
          }
        } else {
          this.cameraRig.setMode('chase');
          this.cameraRig.resetForLaunch(
            this.flight.position,
            this.flight.quaternion,
            SHIP_CATALOG[this.shipId]
          );
        }

        if (this.playerModel) {
          this.playerModel.root.position.copy(this.flight.position);
          this.playerModel.root.quaternion.copy(this.flight.quaternion);
          this.playerModel.root.visible = preset !== 'citadel_detonation';
        }

        this.syncTrailerPolishSceneVisibility();
        this.frozenForCapture = wasFrozen;
        if (wasFrozen) {
          this.postProcessing.render();
          this.ui.render(this.buildHudSnapshot());
          this.syncEndModalCaptureVisibility();
        }

        return {
          preset,
          shipId: this.shipId,
          faction: this.faction,
          targetId: res.targetId,
          distance: res.distance,
        };
      },
      triggerTestExplosion: (scale: ExplosionScale = 'fighter') => {
        this.cameraRig.getForward(this.tmpForward);
        const dist = scale === 'citadel' ? 240 : scale === 'capital' ? 110 : 48;
        const pos = this.camera.position.clone().addScaledVector(this.tmpForward, dist);
        const colors = this.playerModel?.brickColors ?? DEFAULT_BRICK_COLORS;
        if (scale === 'citadel') {
          this.combat.triggerCitadelDetonation(pos, 180, colors);
        } else {
          this.combat.spawnExplosion(pos, scale, colors);
        }
        this.sound.playExplosion(scale, 0);
        this.sound.playBrickShatter(1.0);
        this.postProcessing.pulseBloom(scale === 'citadel' ? 0.35 : 0.22);
        this.cameraRig.addShake(0.24);
      },
      focusCapitalShips: () => {
        if (this.phase !== 'playing') this.launchBattle();
        // Clear stray in-flight laser bolts on QA fleet overview snap so the Citadel limb reads cleanly
        const combatInternal = this.combat as unknown as {
          projectiles?: { reset?: () => void };
        };
        combatInternal.projectiles?.reset?.();
        this.cameraRig.setQaOverride(
          new THREE.Vector3(-420, 175, 195),
          new THREE.Vector3(60, 25, -240)
        );
      },
      focusCapitalShip: (
        typeOrId: CapitalShipType | string,
        view: 'front' | 'rear' | 'bow' | 'bow_under' = 'front'
      ) => {
        if (this.phase !== 'playing') this.launchBattle();
        const cap =
          this.battle.capitalShips.find((c) => c.id === typeOrId) ??
          this.battle.capitalShips.find((c) => c.type === typeOrId);
        if (!cap) return;

        cap.root.updateMatrixWorld(true);
        const pos = cap.root.getWorldPosition(new THREE.Vector3());
        const fwd = new THREE.Vector3(0, 0, -1).applyQuaternion(cap.root.quaternion).normalize();
        const right = new THREE.Vector3(1, 0, 0).applyQuaternion(cap.root.quaternion).normalize();
        const up = new THREE.Vector3(0, 1, 0).applyQuaternion(cap.root.quaternion).normalize();

        let lookCenter: THREE.Vector3;
        let camPos: THREE.Vector3;

        if (view === 'bow') {
          // Round 10 (#180): Crisp sunlit front-3/4 bow close-up aimed right at the Carrier vertical prow
          // nose cap, overlapping curved brick armor shells, and lower bow edge!
          const dist = Math.max(66, cap.boundingRadius * 0.62);
          lookCenter = pos
            .clone()
            .addScaledVector(fwd, cap.halfExtents.z * 0.66)
            .addScaledVector(up, cap.halfExtents.y * 0.04);
          camPos = lookCenter
            .clone()
            .addScaledVector(fwd, dist * 0.88)
            .addScaledVector(right, dist * 0.46)
            .addScaledVector(up, dist * 0.16);
        } else if (view === 'bow_under') {
          // Round 13 (#212 #2b): Low underside bow close-up angled upward at the Carrier lower 360-deg prow wrap
          // proving both full-360 bow collars & white polar nose cap close cleanly underneath!
          const dist = Math.max(68, cap.boundingRadius * 0.64);
          lookCenter = pos
            .clone()
            .addScaledVector(fwd, cap.halfExtents.z * 0.64)
            .addScaledVector(up, -cap.halfExtents.y * 0.14);
          camPos = lookCenter
            .clone()
            .addScaledVector(fwd, dist * 0.78)
            .addScaledVector(right, dist * 0.44)
            .addScaledVector(up, -dist * 0.44);
        } else if (cap.type === 'dreadnought' && view === 'front') {
          // Round 11 P1: Rotate hero Dreadnought camera further starboard (~15 deg more yaw) so pure black starfield
          // sits beyond BOTH geodesic globes AND the ENTIRE right bridge tip, with zero background globes
          // behind the top gold objective pips!
          const dist = Math.max(95, cap.boundingRadius * 1.54);
          lookCenter = pos.clone().addScaledVector(up, 22);
          camPos = lookCenter
            .clone()
            .addScaledVector(fwd, dist * 0.34)
            .addScaledVector(right, -dist * 0.92)
            .addScaledVector(up, dist * 0.22);
        } else if (cap.type === 'frigate' && view === 'rear') {
          // Round 12 P1: Raise Frigate rear camera +8 deg higher so the detailed upper engine deck
          // (stepped armor, center seam, heat-sink grille, pipes, shoulder louvers) reads crisply
          // alongside all 11 unobstructed exhaust nozzles!
          const dist = Math.max(95, cap.boundingRadius * 1.30);
          lookCenter = pos
            .clone()
            .addScaledVector(fwd, -cap.halfExtents.z * 0.34)
            .addScaledVector(up, 4);
          camPos = lookCenter
            .clone()
            .addScaledVector(fwd, -dist * 0.70)
            .addScaledVector(right, dist * 0.56)
            .addScaledVector(up, dist * 0.41);
        } else {
          const dist = Math.max(95, cap.boundingRadius * (view === 'rear' ? 1.32 : 1.48));
          const fwdSign = view === 'rear' ? -0.74 : 0.72;
          lookCenter =
            view === 'rear'
              ? pos.clone().addScaledVector(fwd, -cap.halfExtents.z * 0.35)
              : pos;
          camPos = lookCenter
            .clone()
            .addScaledVector(fwd, dist * fwdSign)
            .addScaledVector(right, dist * 0.58)
            .addScaledVector(up, dist * (view === 'rear' ? 0.26 : 0.34));
        }

        this.cameraRig.setQaOverride(camPos, lookCenter);
        if (this.frozenForCapture) {
          this.postProcessing.render();
          this.ui.render(this.buildHudSnapshot());
        }
      },
      focusAiFighter: (shipIdOrFaction: ShipId | Faction, lockTarget = false) => {
        if (this.phase !== 'playing') this.launchBattle();
        const fighters = this.combat.getFighters();
        let target = null;
        if (shipIdOrFaction === 'light' || shipIdOrFaction === 'dark') {
          const preferred: ShipId = shipIdOrFaction === 'light' ? 'kestrel' : 'shrike';
          target =
            fighters.find((f) => f.alive && !f.isPlayer && f.shipId === preferred) ??
            fighters.find((f) => f.alive && !f.isPlayer && f.faction === shipIdOrFaction) ??
            null;
        } else {
          target =
            fighters.find((f) => f.alive && !f.isPlayer && f.shipId === shipIdOrFaction) ??
            fighters.find(
              (f) =>
                f.alive &&
                !f.isPlayer &&
                f.faction === SHIP_CATALOG[shipIdOrFaction]?.faction
            ) ??
            null;
        }
        if (!target) return null;

        if (lockTarget) {
          this.battle.forceLockTarget(target.id);
        }

        const pos = target.position.clone();
        const fwd = new THREE.Vector3(0, 0, -1).applyQuaternion(target.quaternion).normalize();
        const right = new THREE.Vector3(1, 0, 0).applyQuaternion(target.quaternion).normalize();
        const up = new THREE.Vector3(0, 1, 0).applyQuaternion(target.quaternion).normalize();

        let camPos = pos
          .clone()
          .addScaledVector(fwd, -30)
          .addScaledVector(right, 22)
          .addScaledVector(up, 11);

        // Round 10/12 P0: For AI Light fighters (e.g. ai-01-kestrel-40m.png), score across ALL alive
        // AI Kestrels and 3/4 ~39m chase azimuths to pick ONE clean, isolated hero Kestrel with
        // ZERO overlapping wingman/fighter, ZERO Citadel, and ZERO capital ship behind its silhouette!
        if (target.faction === 'light') {
          const lightPool =
            shipIdOrFaction === 'light' || shipIdOrFaction === 'kestrel'
              ? fighters.filter((f) => f.alive && !f.isPlayer && f.shipId === 'kestrel')
              : fighters.filter((f) => f.alive && !f.isPlayer && f.shipId === shipIdOrFaction);
          const candidateFighters = lightPool.length > 0 ? lightPool : [target];

          const sunDir = new THREE.Vector3(540, 440, 520).normalize();
          const dsPos = this.battle.getCitadelWorldPosition(new THREE.Vector3());
          const dsRadius = (this.battle.citadel?.radius ?? 420) + 190;
          const capObstacles: Array<{ center: THREE.Vector3; radius: number }> = [
            { center: dsPos, radius: dsRadius },
          ];
          for (const cap of this.battle.capitalShips) {
            if (cap.destroyed) continue;
            capObstacles.push({
              center: cap.root.getWorldPosition(new THREE.Vector3()),
              radius: cap.boundingRadius + 130,
            });
          }

          // Round 13 (#212 #4a): +18 deg higher top-3/4 elevation (~34 deg) so ALL FOUR Kestrel wings
          // open cleanly with the far lower wing well separated from the 4 engine pods!
          const candidates: Array<[number, number, number]> = [
            [-21, 24, 21],
            [-21, -24, 21],
            [20, 24, 21],
            [20, -24, 21],
            [-16, 26, 22],
            [-16, -26, 22],
            [16, 26, 22],
            [16, -26, 22],
          ];

          let bestScore = -Infinity;
          let bestCam = camPos;
          let bestTarget = target;
          const tmpPos = new THREE.Vector3();
          const tmpFwd = new THREE.Vector3();
          const tmpRight = new THREE.Vector3();
          const tmpUp = new THREE.Vector3();
          const tmpCandidate = new THREE.Vector3();
          const tmpRay = new THREE.Vector3();
          const tmpToObs = new THREE.Vector3();
          const tmpToCam = new THREE.Vector3();

          for (const cand of candidateFighters) {
            tmpPos.copy(cand.position);
            tmpFwd.set(0, 0, -1).applyQuaternion(cand.quaternion).normalize();
            tmpRight.set(1, 0, 0).applyQuaternion(cand.quaternion).normalize();
            tmpUp.set(0, 1, 0).applyQuaternion(cand.quaternion).normalize();

            // Penalize wingmen bunched closely next to this fighter (cannot be cleanly separated from any angle)
            let proximityPenalty = 0;
            for (const other of fighters) {
              if (!other.alive || other.isPlayer || other.id === cand.id) continue;
              const d = tmpPos.distanceTo(other.position);
              if (d < 65) {
                proximityPenalty += (65 - d) * 8.0;
              }
            }

            for (const [cf, cr, cu] of candidates) {
              tmpCandidate
                .copy(tmpPos)
                .addScaledVector(tmpFwd, cf)
                .addScaledVector(tmpRight, cr)
                .addScaledVector(tmpUp, cu);
              tmpRay.copy(tmpPos).sub(tmpCandidate).normalize();
              tmpToCam.copy(tmpCandidate).sub(tmpPos).normalize();

              // Crisp 3/4 side-sunlit modeling (slight sweet spot around dot=0.55 avoids flat backlight or harsh glare)
              const sunDot = tmpToCam.dot(sunDir);
              let score = 2.6 - Math.abs(sunDot - 0.55) * 3.0 - proximityPenalty;
              if (cf < 0) score += 0.6;

              for (const obs of capObstacles) {
                tmpToObs.copy(obs.center).sub(tmpCandidate);
                const distToObs = tmpToObs.length();
                // Strictly reject camera positions parked close to or inside any capital ship's safety envelope!
                if (distToObs < obs.radius + 95) {
                  score -= (obs.radius + 95 - distToObs) * 10;
                }
                // Check clearance along BOTH the target ray AND the shifted right-of-target frame center ray
                const shiftedRay = tmpPos.clone().sub(tmpCandidate).normalize();
                const cRight = new THREE.Vector3().crossVectors(shiftedRay, new THREE.Vector3(0, 1, 0));
                if (cRight.lengthSq() > 0.001) {
                  cRight.normalize();
                  shiftedRay
                    .copy(tmpPos)
                    .addScaledVector(cRight, 16.5)
                    .sub(tmpCandidate)
                    .normalize();
                }
                for (const testRay of [tmpRay, shiftedRay]) {
                  const proj = tmpToObs.dot(testRay);
                  if (proj <= 0) continue;
                  const perpDist = Math.sqrt(Math.max(0, tmpToObs.lengthSq() - proj * proj));
                  const angularRadius = Math.atan2(obs.radius, Math.max(40, proj));
                  const angularSep = Math.atan2(perpDist, Math.max(40, proj));
                  const margin = angularSep - angularRadius;
                  if (margin < 0.42) {
                    score -= (0.42 - margin) * 90;
                  }
                }
              }

              // Strictly reject any second AI fighter (especially another Kestrel!) near the sightline
              for (const other of fighters) {
                if (!other.alive || other.isPlayer || other.id === cand.id) continue;
                tmpToObs.copy(other.position).sub(tmpCandidate);
                const proj = tmpToObs.dot(tmpRay);
                if (proj <= 4 || proj > 520) continue;
                const perpDist = Math.sqrt(Math.max(0, tmpToObs.lengthSq() - proj * proj));
                const angularRadius = Math.atan2(other.boundingRadius + 24, Math.max(20, proj));
                const angularSep = Math.atan2(perpDist, Math.max(20, proj));
                const margin = angularSep - angularRadius;
                if (margin < 0.44) {
                  score -= (0.44 - margin) * 240;
                }
              }

              if (score > bestScore) {
                bestScore = score;
                bestCam = tmpCandidate.clone();
                bestTarget = cand;
              }
            }
          }
          target = bestTarget;
          pos.copy(target.position);
          camPos = bestCam;
          if (lockTarget) {
            this.battle.forceLockTarget(target.id);
          }

          // Round 13 (#212 #4a): Shift lookCenter slightly right of the Kestrel so the entire hero fighter
          // sits cleanly in unobstructed dark space left of the center reticle, shield arcs & bottom ammo strip!
          const camFwd = pos.clone().sub(camPos).normalize();
          const camRight = new THREE.Vector3().crossVectors(camFwd, new THREE.Vector3(0, 1, 0));
          if (camRight.lengthSq() < 0.001) camRight.set(1, 0, 0);
          else camRight.normalize();
          pos.addScaledVector(camRight, 16.5);
        }

        this.cameraRig.setQaOverride(camPos, pos);
        if (this.frozenForCapture) {
          this.postProcessing.render();
          this.ui.render(this.buildHudSnapshot());
        }
        return target.id;
      },
      positionPlayerNearAiFighter: (dist = 40, lateralOffset = 0, verticalOffset = 0) => {
        if (this.phase !== 'playing') this.launchBattle();
        this.cameraRig.clearQaOverride();
        const res = this.battle.positionPlayerNearAiFighter(
          this.flight,
          this.combat,
          dist,
          lateralOffset,
          verticalOffset
        );
        if (res) {
          this.cameraRig.setMode('chase');
          this.cameraRig.resetForLaunch(
            this.flight.position,
            this.flight.quaternion,
            SHIP_CATALOG[this.shipId]
          );
          if (this.playerModel) {
            this.playerModel.root.position.copy(this.flight.position);
            this.playerModel.root.quaternion.copy(this.flight.quaternion);
          }
          if (this.frozenForCapture) {
            this.postProcessing.render();
            this.ui.render(this.buildHudSnapshot());
          }
        }
        return res;
      },
      focusCitadel: () => {
        if (this.phase !== 'playing') this.launchBattle();
        const dsPos = this.battle.getCitadelWorldPosition(new THREE.Vector3());
        this.cameraRig.setQaOverride(
          new THREE.Vector3(190, 140, dsPos.z + 690),
          dsPos
        );
      },
      focusCitadelSeamOblique: () => {
        if (this.phase !== 'playing') this.launchBattle();
        this.battle.exposeCitadelCore();
        const combatInternal = this.combat as unknown as {
          projectiles?: { reset?: () => void };
        };
        combatInternal.projectiles?.reset?.();
        if (this.battle.citadel) {
          const ep = this.battle.citadel.reactorCore.worldPosition.clone();
          // The core sits at the station's centre: look at it from inside the +Z seam lane.
          const dirOut = new THREE.Vector3(0, 0, 1);
          const worldUp = new THREE.Vector3(0, 1, 0);
          const right = new THREE.Vector3().crossVectors(worldUp, dirOut).normalize();
          // Oblique close-up from one side of the lane, kept inside the lane's width and under
          // the seam ceiling, with lookCenter shifted off-axis so the reticle sits clear of the core.
          const camPos = ep
            .clone()
            .addScaledVector(dirOut, 88)
            .addScaledVector(right, 22)
            .addScaledVector(worldUp, 8);
          const lookCenter = ep
            .clone()
            .addScaledVector(right, -10)
            .addScaledVector(worldUp, 4);
          this.cameraRig.setQaOverride(camPos, lookCenter);
          if (this.frozenForCapture) {
            this.postProcessing.render();
            this.ui.render(this.buildHudSnapshot());
          }
        }
      },
      exposeCore: () => {
        if (this.phase !== 'playing') this.launchBattle();
        this.battle.exposeCitadelCore();
        if (this.battle.citadel) {
          const ep = this.battle.citadel.reactorCore.worldPosition.clone();
          // The core sits at the station's centre: frame it down the +Z seam lane.
          const dirOut = new THREE.Vector3(0, 0, 1);
          this.cameraRig.setQaOverride(
            ep.clone().addScaledVector(dirOut, 165).add(new THREE.Vector3(14, 6, 0)),
            ep
          );
        }
      },
      triggerVictory: () => {
        if (this.phase === 'hangar') this.launchBattle();
        if (this.battle.citadel && !this.battle.citadel.destroyed) {
          const dsPos = this.battle.getCitadelWorldPosition(new THREE.Vector3());
          this.combat.triggerCitadelDetonation(
            dsPos,
            this.battle.citadel.radius,
            this.battle.citadel.brickColors
          );
          this.battle.citadel.destroyed = true;
          this.battle.citadel.hp = 0;
        }
        const headline =
          this.faction === 'light'
            ? 'THE CITADEL HAS BEEN DESTROYED!'
            : 'THE AURORA ASSAULT HAS BEEN CRUSHED!';
        const subtext =
          this.faction === 'light'
            ? 'A direct hit to the Reactor Core shattered the Obsidian battle station into millions of bricks.'
            : 'The Aurora fleet has been annihilated. The Citadel remains fully operational.';
        this.finishBattle('victory', headline, subtext);
      },
      triggerDefeat: () => {
        if (this.phase === 'hangar') this.launchBattle();
        const headline =
          this.faction === 'light'
            ? 'THE AURORA FLEET HAS FALLEN!'
            : 'THE CITADEL HAS BEEN LOST!';
        const subtext =
          this.faction === 'light'
            ? 'Obsidian Dreadnoughts and Shrike squadrons overwhelmed the Fleet strike force.'
            : 'Aurora bombers penetrated the seam and detonated the main reactor core.';
        this.finishBattle('defeat', headline, subtext);
      },
      firePrimaryBurst: () => {
        if (this.phase !== 'playing' || !this.playerModel) return;
        this.battle.tryFirePrimaryVolley(
          this.input.getFlightState(),
          this.flight,
          this.camera,
          this.playerModel,
          this.combat,
          this.sound
        );
      },
      fireSecondary: () => {
        if (this.phase !== 'playing' || !this.playerModel) return;
        this.battle.tryFireSecondary(
          this.flight,
          this.playerModel,
          this.combat,
          this.sound
        );
      },
      setSimulatedMouseAim: (normX: number, normY: number) => {
        this.input.setSimulatedMouseAim(normX, normY);
      },
      clearSimulatedMouseAim: () => {
        this.input.clearSimulatedMouseAim();
      },
      setSimulatedPointerLock: (locked: boolean) => {
        this.input.setSimulatedPointerLock(locked);
      },
      injectPointerLockDelta: (dx: number, dy: number) => {
        this.input.injectPointerLockDelta(dx, dy);
      },
      setPointerLockForTest: (locked: boolean) => {
        this.input.setSimulatedPointerLock(locked);
      },
      simulateLockedMouseDelta: (dx: number, dy: number) => {
        this.input.injectPointerLockDelta(dx, dy);
      },
      spawnCrossingFighter: () => {
        if (this.phase !== 'playing') this.launchBattle();
        const fighters = this.combat.getFighters();
        const enemy = fighters.find(
          (f) => f.alive && !f.isPlayer && f.faction !== this.faction
        );
        if (!enemy) return null;

        const fwd = this.flight.getForward(new THREE.Vector3());
        const right = this.flight.getRight(new THREE.Vector3());
        const up = this.flight.getUp(new THREE.Vector3());

        enemy.position
          .copy(this.flight.position)
          .addScaledVector(fwd, 205)
          .addScaledVector(right, -22)
          .addScaledVector(up, 5);
        enemy.velocity.copy(right).multiplyScalar(28).addScaledVector(fwd, 18);
        enemy.speed = enemy.velocity.length();
        enemy.hp = enemy.maxHp;
        enemy.shields = enemy.maxShields;
        if (enemy.model) {
          enemy.model.root.position.copy(enemy.position);
        }
        return enemy.id;
      },
      getFlightTelemetry: () => {
        const angles = this.flight.getTelemetryAngles();
        const counts = this.combat.getActiveCounts();
        const inBattle = this.phase !== 'hangar' && Boolean(this.battle.citadel);
        const projections = inBattle
          ? this.battle.buildHudProjections(this.flight, this.camera, this.combat)
          : null;
        const lt = projections?.lockedTarget ?? null;
        const vc = this.input.getVirtualCursorPx();

        return {
          headingDeg: Number(angles.headingDeg.toFixed(2)),
          pitchDeg: Number(angles.pitchDeg.toFixed(2)),
          rollDeg: Number(angles.rollDeg.toFixed(2)),
          speed: Number(this.flight.speed.toFixed(2)),
          throttle: Number(this.flight.throttle.toFixed(3)),
          pos: [
            Number(this.flight.position.x.toFixed(2)),
            Number(this.flight.position.y.toFixed(2)),
            Number(this.flight.position.z.toFixed(2)),
          ],
          hull: inBattle ? Number(this.battle.playerAgent.hp.toFixed(1)) : 0,
          shields: inBattle ? Number(this.battle.playerAgent.shields.toFixed(1)) : 0,
          playerAlive: inBattle ? this.battle.playerAlive : true,
          pointerLocked: this.input.isPointerLocked(),
          virtualCursor: vc,
          virtualCursorPx: vc,
          frictionEngaged: this.battle.gamepadFrictionEngaged,
          gamepadFrictionEngaged: this.battle.gamepadFrictionEngaged,
          allyFightersAlive:
            this.faction === 'light'
              ? counts.lightFighters + (this.battle.playerAlive ? 1 : 0)
              : counts.darkFighters + (this.battle.playerAlive ? 1 : 0),
          enemyFightersAlive:
            this.faction === 'light' ? counts.darkFighters : counts.lightFighters,
          activeProjectiles: counts.projectiles,
          activeLasers: counts.projectiles,
          lockedTarget: lt
            ? {
                id: lt.id,
                name: lt.name,
                kind: lt.kind,
                distance: Number(lt.distance.toFixed(1)),
                screenX: Number(lt.screenX.toFixed(4)),
                screenY: Number(lt.screenY.toFixed(4)),
                leadScreenX: Number(lt.leadScreenX.toFixed(4)),
                leadScreenY: Number(lt.leadScreenY.toFixed(4)),
                inFront: lt.inFront,
                onScreen: lt.onScreen,
              }
            : null,
          attackerCount: this.battle.getAttackerCount(),
          attackerWarning: this.battle.isAttackerWarningActive(),
          attackerWarningCount: this.battle.attackerWarningCount,
          spawnProtected: this.battle.getSpawnProtectionRatio() > 0,
        };
      },
      getMissionTargets: () => this.battle.getMissionTargets(this.flight, this.camera),
      triggerGatedTailAlertTest: () => this.battle.triggerGatedTailAlertTest(this.flight),
      applyTestDamage: (target, hpBefore, damage, fromPlayer) => {
        if (this.phase !== 'playing') this.launchBattle();
        return this.battle.applyTestDamage(
          target,
          hpBefore,
          damage,
          fromPlayer,
          this.combat,
          this.sound
        );
      },
      testNoHealFloors: () => {
        if (this.phase !== 'playing') this.launchBattle();
        return this.battle.testNoHealFloors(this.combat, this.sound);
      },
      alignPlayerToObjective: (dist?: number) => {
        if (this.phase !== 'playing') this.launchBattle();
        this.cameraRig.clearQaOverride();
        const res = this.battle.alignPlayerToObjective(this.flight, dist);
        if (res) {
          this.cameraRig.resetForLaunch(
            this.flight.position,
            this.flight.quaternion,
            SHIP_CATALOG[this.shipId]
          );
        }
        return res;
      },
      getStats: () => ({ ...this.battle.stats }),
    };

    window.__SPACE_BATTLE__ = api;
  }

  public dispose(): void {
    this.disposed = true;
    cancelAnimationFrame(this.rafId);
    window.removeEventListener('resize', this.handleResizeBound);
    this.disposePlayerModel();
    if (this.hangarModel) {
      this.hangarModel.dispose?.();
      this.hangarModel = null;
    }
    this.combat.dispose();
    this.battle.dispose();
    this.environment.dispose();
    this.postProcessing.dispose();
    this.input.dispose();
    this.sound.dispose();
    this.ui.dispose();
    this.renderer.dispose();
  }
}
