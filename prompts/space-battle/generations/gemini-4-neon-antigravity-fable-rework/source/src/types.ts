import type * as THREE from 'three';

/**
 * Coordinate Convention (STRICT across all modules):
 * Standard Three.js: Y-up, -Z forward (ship nose points -Z, engines face +Z), +X starboard/right.
 * World scale:
 * - Playable fighters: ~10–18 units wingspan/length
 * - Obsidian Dreadnoughts: ~300u long
 * - Carrier: ~260u long
 * - Frigate: ~135u long
 * - Colossal brick Citadel: radius ~420u
 */

export type Faction = 'light' | 'dark';

export type ShipId =
  | 'marlin'
  | 'kestrel'
  | 'dart'
  | 'anvil'
  | 'halberd'
  | 'shrike'
  | 'talon'
  | 'revenant'
  | 'breaker'
  | 'stinger';

export type SecondaryWeaponType =
  | 'lance_torpedo'
  | 'hornet_missile'
  | 'mag_bomb'
  | 'rift_mine';

export type CameraMode = 'chase' | 'cockpit';

export type GamepadPreset = 'modern' | 'classic';

export type MenuNavAction = 'up' | 'down' | 'left' | 'right' | 'confirm' | 'back';

export type GamePhase = 'hangar' | 'playing' | 'paused' | 'victory' | 'defeat';

export type SiegeBeamPhase = 'idle' | 'charging' | 'firing' | 'cooldown';

export type CapitalShipType = 'dreadnought' | 'carrier' | 'frigate';

export type ExplosionScale =
  | 'hit'
  | 'fighter'
  | 'subsystem'
  | 'capital'
  | 'citadel'
  | 'rift';

export type FighterRole = 'interceptor' | 'fighter' | 'bomber' | 'escort';

export type SubsystemKind =
  | 'turret'
  | 'shield_dome'
  | 'bridge'
  | 'defense_node'
  | 'reactor_core';

export interface ShipStatsNormalized {
  speed: number; // 0..100
  agility: number; // 0..100
  hull: number; // 0..100
  shields: number; // 0..100
  firepower: number; // 0..100
}

export interface ShipSpec {
  id: ShipId;
  name: string;
  subtitle: string;
  faction: Faction;
  role: string;
  aiRole: FighterRole;
  description: string;

  // Flight handling (world units/sec & rad/sec)
  minSpeed: number;
  maxSpeed: number;
  boostSpeed: number;
  acceleration: number;
  pitchRate: number;
  yawRate: number;
  rollRate: number;

  // Survivability
  maxHull: number;
  maxShields: number;
  shieldRegenRate: number; // per second
  shieldRegenDelay: number; // seconds after hit before regen

  // Primary blasters
  primaryWeaponName: string;
  primaryDamage: number;
  primaryFireRate: number; // volleys per second
  primaryBoltSpeed: number;
  primaryBoltColor: number; // 0xRRGGBB
  primaryHeatPerShot: number; // 0..1 fraction added per shot
  primaryBarrelsPerVolley: number; // 1 = alternating, 2 = paired, 4 = quad burst

  // Secondary ordnance
  secondaryWeapon: SecondaryWeaponType;
  secondaryWeaponName: string;
  secondaryDamage: number;
  secondaryAmmo: number;
  secondaryCooldown: number; // seconds
  secondarySpeed: number;
  lockTime: number; // seconds to lock on

  // Visual / framing metadata
  scale: number; // nominal wingspan/length in world units
  cameraDistance: number;
  cameraHeight: number;
  hangarDistance: number;
  accentColor: string;
  stats: ShipStatsNormalized;
}

export interface ShipBuildOptions {
  detail?: 'hero' | 'ai';
}

export interface ShipAnimationState {
  throttle?: number;
  boosting?: boolean;
  combatMode?: boolean;
  fireRecoil?: number;
  bankAngle?: number;
}

export interface ShipModelHandle {
  id: ShipId;
  root: THREE.Group;
  /** Local-space primary laser muzzle positions (firing toward -Z). */
  muzzles: THREE.Vector3[];
  /** Local-space secondary ordnance launch positions. */
  torpedoMuzzles: THREE.Vector3[];
  /** Glowing engine thruster meshes for boost flare modulation. */
  engineMeshes: THREE.Mesh[];
  /** Local-space camera mount point for cockpit view. */
  cockpitOffset: THREE.Vector3;
  /** Approximate bounding sphere radius in local units. */
  boundingRadius: number;
  /** Dominant ABS brick hex colors used when this ship shatters. */
  brickColors: number[];
  /** Optional per-frame animation hook (e.g., Kestrel wings, Marlin quad turret, Stinger wings). */
  updateAnimation?: (dt: number, time: number, state?: ShipAnimationState) => void;
  dispose?: () => void;
}

export interface SubsystemHandle {
  id: string;
  name: string;
  kind: SubsystemKind;
  faction: Faction;
  parentId: string;
  mesh: THREE.Object3D;
  localPosition: THREE.Vector3;
  worldPosition: THREE.Vector3;
  radius: number;
  hp: number;
  maxHp: number;
  destroyed: boolean;
  invulnerable?: boolean;
  brickColors: number[];
  muzzleOffset?: THREE.Vector3;
  beaconMaterial?: THREE.MeshStandardMaterial | THREE.MeshPhysicalMaterial;
}

export interface CapitalShipHandle {
  id: string;
  name: string;
  type: CapitalShipType;
  faction: Faction;
  root: THREE.Group;
  subsystems: SubsystemHandle[];
  turretMuzzles: THREE.Vector3[];
  engineMeshes: THREE.Mesh[];
  /** Local-space OBB half-extents for hull collision / grazing deflection. */
  halfExtents: THREE.Vector3;
  boundingRadius: number;
  hp: number;
  maxHp: number;
  shields: number;
  maxShields: number;
  destroyed: boolean;
  brickColors: number[];
  updateAnimation?: (dt: number, time: number) => void;
  dispose?: () => void;
}

/**
 * Geometry of the double-pyramid Citadel in station-local units. Y is the station axis; the two
 * stepped pyramids sit base to base either side of an open gap (the seam) that holds the reactor core.
 * Collision, AI avoidance and the seam run all read this instead of assuming a sphere.
 */
export interface CitadelShape {
  /** Half-width of the square footprint at the seam (the largest step). */
  baseHalfWidth: number;
  /** |y| of the tip of each pyramid. */
  apexHeight: number;
  /** The seam is the open gap |y| < seamHalfHeight between the two pyramids. */
  seamHalfHeight: number;
  /** Solid square steps of the UPPER pyramid, bottom to top. The lower pyramid mirrors them in Y. */
  steps: Array<{ yMin: number; yMax: number; halfWidth: number }>;
  /** Solid square pylons spanning the full seam height and joining the two pyramids. */
  pylons: Array<{ x: number; z: number; halfWidth: number }>;
  /** Four straight lanes run from each edge midpoint to the core along the X and Z axes; each is clear of pylons within this lateral half-width. */
  laneHalfWidth: number;
  /** Radius of the reactor core sphere at the station centre. */
  coreRadius: number;
}

export interface CitadelHandle {
  id: string;
  name: string;
  root: THREE.Group;
  /** Nominal bounding radius (apex height). */
  radius: number;
  /** Solid geometry description; present on the double-pyramid Citadel. */
  shape?: CitadelShape;
  hp: number;
  maxHp: number;
  destroyed: boolean;
  coreExposed: boolean;
  siegeBeamDishLocalPos: THREE.Vector3;
  /** 8 rim emitter positions around the concave siegeBeam dish for tributary beams. */
  siegeBeamRimLocalPoints: THREE.Vector3[];
  /** Convergence point in front of the dish where the main siegeBeam beam originates. */
  siegeBeamFocalLocalPos: THREE.Vector3;
  /** 4 destructible shield / defense towers protecting the reactor core. */
  defenseNodes: SubsystemHandle[];
  /** Thermal reactor core / reactor core target in the seam. */
  reactorCore: SubsystemHandle;
  /** Surface and seam defense heavy cannon towers. */
  turretSubsystems: SubsystemHandle[];
  brickColors: number[];
  setCoreExposed: (exposed: boolean) => void;
  updateAnimation?: (dt: number, time: number) => void;
  dispose?: () => void;
}

export interface FighterAgent {
  id: string;
  name: string;
  shipId: ShipId;
  faction: Faction;
  role: FighterRole;
  isPlayer: boolean;
  alive: boolean;
  position: THREE.Vector3;
  velocity: THREE.Vector3;
  quaternion: THREE.Quaternion;
  speed: number;
  hp: number;
  maxHp: number;
  shields: number;
  maxShields: number;
  boundingRadius: number;
  brickColors: number[];
  model?: ShipModelHandle;
  targetId?: string | null;
}

export interface TargetInfo {
  id: string;
  name: string;
  kind: 'fighter' | 'capital' | 'subsystem' | 'citadel_node' | 'citadel_core';
  faction: Faction;
  position: THREE.Vector3;
  velocity: THREE.Vector3;
  radius: number;
  hp: number;
  maxHp: number;
  shields?: number;
  maxShields?: number;
  invulnerable?: boolean;
  priority?: number;
}

export interface BattleStats {
  score: number;
  kills: number;
  subsystemsDestroyed: number;
  capitalShipsDestroyed: number;
  shotsFired: number;
  shotsHit: number;
  deaths: number;
  elapsedSeconds: number;
}

export type FeedTone = 'info' | 'aurora' | 'obsidian' | 'warning' | 'kill' | 'objective';

export interface FeedMessage {
  id: number;
  text: string;
  tone: FeedTone;
  timestamp: number;
}

export interface RadarBlip {
  id: string;
  /** Normalized -1..1 relative to player right (+X) */
  x: number;
  /** Normalized -1..1 relative to player forward (-Z is negative z = top of radar) */
  z: number;
  kind:
    | 'enemy_fighter'
    | 'ally_fighter'
    | 'enemy_capital'
    | 'ally_capital'
    | 'objective'
    | 'citadel';
  isLocked?: boolean;
  radius?: number;
}

export interface ProjectedTargetHud {
  id: string;
  name: string;
  kind: TargetInfo['kind'];
  faction: Faction;
  screenX: number;
  screenY: number;
  inFront: boolean;
  onScreen: boolean;
  edgeAngle: number;
  distance: number;
  /** Target bounding radius projected into CSS viewport pixels for dynamic bracket scaling */
  projectedRadiusPx: number;
  hpRatio: number;
  shieldRatio: number;
  leadScreenX: number;
  leadScreenY: number;
  leadVisible: boolean;
  lockProgress: number;
  locked: boolean;
  invulnerable?: boolean;
}

export interface ObjectiveMarkerHud {
  label: string;
  screenX: number;
  screenY: number;
  inFront: boolean;
  onScreen: boolean;
  edgeAngle: number;
  distance: number;
}

export interface DamageIndicatorHud {
  /** Screen-space angle around reticle center in radians (0 = right, +PI/2 = down, -PI/2 = up) */
  angle: number;
  /** Remaining visibility intensity 0..1 */
  intensity: number;
  /** True when absorbed by shields, false when hull damage */
  isShield: boolean;
}

export interface KillFloaterHud {
  id: number;
  text: string;
  screenX: number;
  screenY: number;
  /** Normalized lifetime 0..1 (0 = fresh, 1 = faded out) */
  progress: number;
}

export interface HudSnapshot {
  phase: GamePhase;
  faction: Faction;
  shipId: ShipId;
  shipSpec: ShipSpec;
  cameraMode: CameraMode;

  playerAlive: boolean;
  respawnTimer: number;
  hull: number;
  maxHull: number;
  shields: number;
  maxShields: number;
  speed: number;
  maxSpeed: number;
  throttle: number;
  boost: number;
  boosting: boolean;

  weaponHeat: number;
  weaponOverheated: boolean;
  secondaryName: string;
  secondaryType: SecondaryWeaponType;
  secondaryAmmo: number;
  secondaryMaxAmmo: number;
  secondaryCooldownRatio: number;

  damageFlash: number;
  shieldHitFlash: number;
  hitMarkerFlash: number;
  killMarkerFlash: number;

  reticleX: number;
  reticleY: number;
  /** Flight steering ring radius in CSS pixels (R = 0.22 * viewportH) */
  flightRingRadius: number;
  /** Virtual flight cursor position in normalized 0..1 viewport coords */
  virtualCursorX: number;
  virtualCursorY: number;
  /** Fixed ship boresight/nose pip in normalized 0..1 viewport coords */
  boresightX: number;
  boresightY: number;
  pointerLocked: boolean;
  usingGamepad: boolean;
  gamepadPreset: GamepadPreset;
  /** Active directional damage arcs pointing toward incoming fire sources */
  damageIndicators: DamageIndicatorHud[];
  /** True when a gated rear attacker alert is active (<=300m, 60 deg rear cone, fired <=1.5s, max 2.5s + 5s cd) */
  attackerWarning: boolean;
  /** Screen-space angle toward nearest active attacker on player's tail */
  attackerAngle: number;
  /** Number of gated rear-attacker warnings triggered this battle (UI shows text on #1 only) */
  attackerWarningCount: number;
  /** Brief "+125" / "+200" score popups near destroyed targets */
  killFloaters: KillFloaterHud[];
  /** Seconds remaining for the 4s launch control hint chip (0 = hidden) */
  launchHintTimer: number;
  /** 0..1 remaining spawn/respawn damage protection shimmer */
  spawnProtectionRatio: number;

  lockedTarget: ProjectedTargetHud | null;
  objectiveMarker: ObjectiveMarkerHud | null;
  radarBlips: RadarBlip[];

  objectiveTitle: string;
  objectiveDetail: string;
  citadelIntegrity: number;
  citadelDefenseNodesAlive: number;
  citadelDefenseNodesTotal: number;
  citadelCoreExposed: boolean;
  auroraCapitalAlive: number;
  auroraCapitalTotal: number;
  auroraFlagshipsAlive: number;
  auroraFlagshipsTotal: number;
  obsidianCapitalAlive: number;
  obsidianCapitalTotal: number;
  siegeBeamPhase: SiegeBeamPhase;
  siegeBeamCharging: boolean;
  siegeBeamFiring: boolean;
  siegeBeamChargeRatio: number;
  siegeBeamCountdownSec: number;
  waveNumber: number;
  allyFightersAlive: number;
  enemyFightersAlive: number;

  stats: BattleStats;
  feed: FeedMessage[];
  victoryHeadline?: string;
  victorySubtext?: string;

  fps: number;
  showHelp: boolean;
  muted: boolean;
  musicVolume: number;
  sfxVolume: number;
  gamepadConnected: boolean;
  gamepadName: string;
  invertY: boolean;
  invertMouseY: boolean;
  invertGamepadY: boolean;
  /** Mouse virtual-cursor sensitivity multiplier (0.4..2.0, default 1.0) */
  mouseSensitivity: number;
  /** Gamepad analog stick sensitivity multiplier (0.4..2.0, default 1.0) */
  gamepadSensitivity: number;
  /** Optional gentle virtual-cursor auto-centering (false = Off / center-detent only, true = Gentle 0.5/s after 0.8s idle) */
  autoCenter: boolean;
}

export type DamageWeaponType =
  | 'laser'
  | 'cannon'
  | 'siege_beam'
  | SecondaryWeaponType;

export interface CombatCallbacks {
  onDamagePlayer: (
    damage: number,
    hitPoint: THREE.Vector3,
    weaponType: DamageWeaponType,
    attackerOrigin?: THREE.Vector3 | null,
    attackerId?: string | null
  ) => void;
  onDamageCapital: (
    shipId: string,
    subsystemId: string | null,
    damage: number,
    hitPoint: THREE.Vector3,
    fromPlayer: boolean,
    weaponType: DamageWeaponType
  ) => void;
  onDamageCitadel: (
    subsystemId: string | null,
    damage: number,
    hitPoint: THREE.Vector3,
    fromPlayer: boolean,
    weaponType: DamageWeaponType,
    shotOrigin?: THREE.Vector3
  ) => void;
  onFighterDestroyed: (fighter: FighterAgent, byPlayer: boolean) => void;
  onPlayerHitConfirm: (killed: boolean) => void;
  onTargetShieldBreak?: (targetId: string, worldPos: THREE.Vector3) => void;
  onAttackerStatus?: (
    attackerCount: number,
    nearestAttackerPos: THREE.Vector3 | null,
    nearestAttackerId: string | null,
    attackerFiredRecently?: boolean,
    attackerDist?: number,
    inRearCone?: boolean
  ) => void;
  onFeedMessage: (text: string, tone: FeedTone) => void;
  onSiegeBeamFire?: (targetId: string | null) => void;
  onSiegeBeamStatus?: (
    phase: SiegeBeamPhase,
    chargeRatio: number,
    countdownSec: number,
    targetId: string | null
  ) => void;
}

export interface CombatBattleState {
  player: FighterAgent;
  capitalShips: CapitalShipHandle[];
  citadel: CitadelHandle;
  camera: THREE.Camera;
  cameraVelocity: THREE.Vector3;
  playerBoosting: boolean;
  waveNumber: number;
  elapsedTime: number;
  /** Strictly per-battle elapsed seconds (resets to 0 on every Launch / Restart — never global wall time!) */
  battleElapsedSec: number;
  playerFaction: Faction;
}

export interface CombatSystemApi {
  initBattle(
    playerFaction: Faction,
    capitalShips: CapitalShipHandle[],
    citadel: CitadelHandle
  ): void;
  /** Optional shader/pipeline pre-warm called during battle startup to eliminate mid-combat WebGL stalls. */
  prewarm?: (
    renderer: THREE.WebGLRenderer,
    camera: THREE.Camera,
    onRender?: () => void
  ) => void;
  setPrewarmState?: (enable: boolean) => void;
  reset(): void;
  update(dt: number, state: CombatBattleState): void;
  firePlayerPrimary(
    origin: THREE.Vector3,
    direction: THREE.Vector3,
    faction: Faction,
    damage: number,
    boltSpeed: number,
    boltColor: number,
    assistedTargetId?: string | null
  ): void;
  firePlayerSecondary(
    origin: THREE.Vector3,
    direction: THREE.Vector3,
    faction: Faction,
    weaponType: SecondaryWeaponType,
    damage: number,
    speed: number,
    targetId: string | null
  ): void;
  spawnExplosion(
    position: THREE.Vector3,
    scale: ExplosionScale,
    brickColors?: number[]
  ): void;
  triggerWarpFlash(duration?: number): void;
  triggerCitadelDetonation(
    position: THREE.Vector3,
    radius: number,
    brickColors?: number[]
  ): void;
  spawnWaveReinforcements(waveNumber: number, playerFaction: Faction): void;
  getFighters(): FighterAgent[];
  getActiveCounts(): {
    lightFighters: number;
    darkFighters: number;
    projectiles: number;
  };
  damageFighter(
    fighterId: string,
    damage: number,
    hitPoint: THREE.Vector3,
    fromPlayer: boolean
  ): boolean;
  dispose(): void;
}

export interface SoundController {
  unlock(): void;
  setMusicMode(mode: 'hangar' | 'battle' | 'victory' | 'defeat' | 'silent'): void;
  setEngineState(
    faction: Faction,
    shipId: ShipId,
    throttle: number,
    boosting: boolean,
    active: boolean
  ): void;
  playLaser(faction: Faction, heavy?: boolean, volume?: number): void;
  playSecondaryFire(type: SecondaryWeaponType): void;
  playRiftDetonation(): void;
  playExplosion(scale: ExplosionScale, distance?: number): void;
  playBrickShatter(intensity?: number): void;
  playHit(shielded?: boolean): void;
  playHitTick?: (killed?: boolean) => void;
  playShieldBreak?: () => void;
  playLockTick(locked: boolean): void;
  playBoost(): void;
  playWarp(): void;
  playEnemyFlyby(): void;
  playSiegeBeamCharge(): void;
  playSiegeBeamFire(): void;
  playUiClick(): void;
  playUiHover(): void;
  setMuted(muted: boolean): void;
  isMuted(): boolean;
  setMusicVolume(v: number): void;
  setSfxVolume(v: number): void;
  getVolumes(): { muted: boolean; music: number; sfx: number };
  dispose(): void;
}

export interface UiCallbacks {
  onSelectFaction: (faction: Faction) => void;
  onSelectShip: (shipId: ShipId) => void;
  onLaunchBattle: () => void;
  onResume: () => void;
  onPause: () => void;
  onReturnToHangar: () => void;
  onRestartBattle: () => void;
  onToggleCamera: () => void;
  onToggleHelp: () => void;
  onToggleMute: () => void;
  onMusicVolumeChange: (vol: number) => void;
  onSfxVolumeChange: (vol: number) => void;
  onToggleInvertY: () => void;
  onToggleInvertMouseY: () => void;
  onToggleInvertGamepadY: () => void;
  onSetMouseSensitivity: (v: number) => void;
  onSetGamepadSensitivity: (v: number) => void;
  onToggleAutoCenter: () => void;
  onSetGamepadPreset: (preset: GamepadPreset) => void;
}

export interface UIManagerApi {
  render(snapshot: HudSnapshot): void;
  handleMenuNav?: (action: MenuNavAction) => void;
  dispose(): void;
}

export interface CaptureSimControls {
  aimX?: number;
  aimY?: number;
  throttle?: number;
  boost?: boolean;
  firePrimary?: boolean;
  fireSecondary?: boolean;
  roll?: number;
  /** Optional Hangar turntable angular speed override (rad/s) during deterministic capture. */
  hangarOrbitSpeed?: number;
}

export type CaptureEventType =
  | 'laser_aurora'
  | 'laser_obsidian'
  | 'torpedo_launch'
  | 'missile_launch'
  | 'bomb_launch'
  | 'rift_launch'
  | 'rift_detonate'
  | 'fighter_explosion'
  | 'subsystem_explosion'
  | 'capital_explosion'
  | 'citadel_detonation'
  | 'brick_shatter'
  | 'boost'
  | 'warp'
  | 'enemy_flyby'
  | 'shield_break'
  | 'siege_beam_charge'
  | 'siege_beam_fire';

export interface CaptureEvent {
  type: CaptureEventType;
  elapsedTime: number;
  battleTime: number;
  faction?: Faction;
  heavy?: boolean;
  distance?: number;
  intensity?: number;
}

export type ShowcasePreset =
  | 'kestrel_dogfight'
  | 'marlin_flyby'
  | 'stinger_rift'
  | 'seam_run'
  | 'citadel_detonation';

export interface ShowcaseOptions {
  position?: [number, number, number];
  lookAt?: [number, number, number];
  speed?: number;
  targetHp?: number;
  orbitAngle?: number;
  /** For `citadel_detonation`: set `false` to stage the intact solid Citadel on orbit, then call `triggerCitadelDetonationNow()` on cue. Default `true`. */
  detonate?: boolean;
}

export interface SpaceBattleDebugApi {
  getState: () => {
    phase: GamePhase;
    faction: Faction;
    shipId: ShipId;
    cameraMode: CameraMode;
    playerAlive: boolean;
    citadelIntegrity: number;
    citadelCoreExposed: boolean;
    defenseNodesAlive: number;
    auroraCapitalAlive: number;
    auroraFlagshipsAlive: number;
    obsidianCapitalAlive: number;
    siegeBeamPhase: SiegeBeamPhase;
    allyFightersAlive: number;
    enemyFightersAlive: number;
    waveNumber: number;
    fps: number;
    gamepadConnected: boolean;
    gamepadName: string;
    invertY: boolean;
    invertMouseY: boolean;
    invertGamepadY: boolean;
    mouseSensitivity: number;
    gamepadSensitivity: number;
    autoCenter: boolean;
    gamepadPreset: GamepadPreset;
    activeLasers: number;
  };
  selectFaction: (faction: Faction) => void;
  selectShip: (id: ShipId) => void;
  launchBattle: () => void;
  returnToHangar: () => void;
  setCameraMode: (mode: CameraMode) => void;
  setInvertY: (invert: boolean) => void;
  setInvertMouseY: (invert: boolean) => void;
  setInvertGamepadY: (invert: boolean) => void;
  setMouseSensitivity: (v: number) => void;
  setGamepadSensitivity: (v: number) => void;
  setAutoCenter: (enabled: boolean) => void;
  setGamepadPreset: (preset: GamepadPreset) => void;
  setHangarAngle: (yaw: number, pitch?: number) => void;
  setHangarPedestalVisible: (visible: boolean) => void;
  /** Pauses simulation advancement while keeping canvas + HUD rendering synced to the exact frozen tick. */
  setFrozenForCapture: (frozen: boolean) => void;
  /** Deterministically advances ONE exact simulation + render tick of `dt` seconds while `frozenForCapture` is true. */
  stepCaptureFrame: (dt?: number) => {
    elapsedTime: number;
    battleTime: number;
    phase: GamePhase;
  };
  /** Sets deterministic flight/weapon/hangar inputs consumed by `stepCaptureFrame(dt)`. Pass `null` to clear. */
  setCaptureSimControls: (controls: CaptureSimControls | null) => void;
  /** Returns all recorded real gameplay/SFX events stamped with deterministic `elapsedTime` & `battleTime`. */
  getCaptureEvents: () => CaptureEvent[];
  /** Clears recorded capture events. */
  clearCaptureEvents: () => void;
  /** Hides or restores the victory/defeat endgame modal overlay card during capture without altering gameplay. */
  setHideEndModalForCapture: (hide: boolean) => void;
  /** Hides or restores the battle HUD layer during capture (e.g. for clean Citadel detonation climax). */
  setHideHudForCapture: (hide: boolean) => void;
  /** Capture-only polish mode: hides cropped background planets, stray victory-orbit speed streaks & stale wreck rings (100% off in normal play). */
  setTrailerPolishMode: (enabled: boolean) => void;
  /** Fires the zero-gap Citadel detonation flash + 600px+ brick burst + 0.35s camera shake on the exact current frame. */
  triggerCitadelDetonationNow: () => void;
  /** Stages real-physics showcase beats (dogfight, Marlin flyby, Stinger rift, seam run, Citadel detonation). */
  positionPlayerForShowcase: (
    preset: ShowcasePreset,
    opts?: ShowcaseOptions
  ) => {
    preset: ShowcasePreset;
    shipId: ShipId;
    faction: Faction;
    targetId: string | null;
    distance: number | null;
  };
  triggerTestExplosion: (scale?: ExplosionScale) => void;
  focusCapitalShips: () => void;
  focusCapitalShip: (
    typeOrId: CapitalShipType | string,
    view?: 'front' | 'rear' | 'bow' | 'bow_under'
  ) => void;
  focusAiFighter: (shipIdOrFaction: ShipId | Faction, lockTarget?: boolean) => string | null;
  positionPlayerNearAiFighter: (
    dist?: number,
    lateralOffset?: number,
    verticalOffset?: number
  ) => {
    id: string;
    name: string;
    distance: number;
  } | null;
  focusCitadel: () => void;
  focusCitadelSeamOblique: () => void;
  exposeCore: () => void;
  triggerVictory: () => void;
  triggerDefeat: () => void;
  firePrimaryBurst: () => void;
  fireSecondary: () => void;
  setSimulatedMouseAim: (normX: number, normY: number) => void;
  clearSimulatedMouseAim: () => void;
  setSimulatedPointerLock: (locked: boolean) => void;
  injectPointerLockDelta: (dx: number, dy: number) => void;
  setPointerLockForTest: (locked: boolean) => void;
  simulateLockedMouseDelta: (dx: number, dy: number) => void;
  spawnCrossingFighter: () => string | null;
  getFlightTelemetry: () => {
    headingDeg: number;
    pitchDeg: number;
    rollDeg: number;
    speed: number;
    throttle: number;
    pos: [number, number, number];
    hull: number;
    shields: number;
    playerAlive: boolean;
    pointerLocked: boolean;
    virtualCursor: [number, number];
    virtualCursorPx: [number, number];
    frictionEngaged: boolean;
    gamepadFrictionEngaged: boolean;
    allyFightersAlive: number;
    enemyFightersAlive: number;
    activeProjectiles: number;
    activeLasers: number;
    lockedTarget: {
      id: string;
      name: string;
      kind: TargetInfo['kind'];
      distance: number;
      screenX: number;
      screenY: number;
      leadScreenX: number;
      leadScreenY: number;
      inFront: boolean;
      onScreen: boolean;
    } | null;
    attackerCount: number;
    attackerWarning: boolean;
    attackerWarningCount: number;
    spawnProtected: boolean;
  };
  getMissionTargets: () => Array<{
    id: string;
    name: string;
    kind: TargetInfo['kind'];
    pos: [number, number, number];
    hp: number;
    maxHp: number;
    shields: number;
    maxShields: number;
    invulnerable: boolean;
    destroyed: boolean;
    distance: number;
    screenX: number;
    screenY: number;
    inFront: boolean;
  }>;
  triggerGatedTailAlertTest: () => { attackerWarning: boolean; attackerWarningCount: number };
  applyTestDamage: (
    target: 'carrier' | 'tower' | 'port' | 'citadel_hull',
    hpBefore: number,
    damage: number,
    fromPlayer: boolean
  ) => { before: number; after: number; healed: boolean } | null;
  testNoHealFloors: () => {
    carrierBefore: number;
    carrierAfter: number;
    towerBefore: number;
    towerAfter: number;
    portBefore: number;
    portAfter: number;
    dsHullBefore: number;
    dsHullAfter: number;
    passed: boolean;
  };
  alignPlayerToObjective: (dist?: number) => {
    id: string;
    name: string;
    kind: TargetInfo['kind'];
    distance: number;
  } | null;
  getStats: () => BattleStats;
}

declare global {
  interface Window {
    __SPACE_BATTLE__?: SpaceBattleDebugApi;
  }
}
