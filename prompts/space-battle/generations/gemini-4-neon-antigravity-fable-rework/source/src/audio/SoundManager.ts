import type {
  ExplosionScale,
  Faction,
  SecondaryWeaponType,
  ShipId,
  SoundController,
} from '../types';
import {
  ALL_AUDIO_CLIP_IDS,
  AUDIO_MANIFEST,
  type AudioClipId,
} from './audioManifest';

type MusicMode = 'hangar' | 'battle' | 'victory' | 'defeat' | 'silent';

interface MusicChannel {
  clipId: AudioClipId;
  source: AudioBufferSourceNode;
  gain: GainNode;
}

const MAX_ACTIVE_SFX = 24;
const OBSIDIAN_FIGHTERS = new Set<ShipId>([
  'shrike',
  'talon',
  'revenant',
  'breaker',
]);

function clamp(v: number, min: number, max: number): number {
  return Math.max(min, Math.min(max, v));
}

function jitter(min = 0.92, max = 1.08): number {
  return min + Math.random() * (max - min);
}

export class SoundManager implements SoundController {
  private ctx: AudioContext | null = null;
  private masterGain: GainNode | null = null;
  private musicGain: GainNode | null = null;
  private sfxGain: GainNode | null = null;
  private ambienceGain: GainNode | null = null;
  private compressor: DynamicsCompressorNode | null = null;

  private rawBuffers = new Map<AudioClipId, ArrayBuffer>();
  private decodedBuffers = new Map<AudioClipId, AudioBuffer>();
  private loadingRaw = new Set<AudioClipId>();
  private decoding = new Set<AudioClipId>();
  private abortController = new AbortController();

  private muted = false;
  private musicVolume = 0.55;
  private sfxVolume = 0.8;

  private currentMusicMode: MusicMode = 'silent';
  private activeMusic: MusicChannel | null = null;
  private spaceAmbSource: AudioBufferSourceNode | null = null;
  private spaceAmbGain: GainNode | null = null;
  private capitalDroneSource: AudioBufferSourceNode | null = null;
  private capitalDroneGain: GainNode | null = null;

  // Dynamic player engine nodes
  private engineSampleSource: AudioBufferSourceNode | null = null;
  private engineSampleGain: GainNode | null = null;
  private engineSynthOsc1: OscillatorNode | null = null;
  private engineSynthOsc2: OscillatorNode | null = null;
  private engineSynthFilter: BiquadFilterNode | null = null;
  private engineSynthGain: GainNode | null = null;
  private wasBoosting = false;
  private lastEngineState: {
    faction: Faction;
    shipId: ShipId;
    throttle: number;
    boosting: boolean;
    active: boolean;
  } = {
    faction: 'light',
    shipId: 'marlin',
    throttle: 0,
    boosting: false,
    active: false,
  };

  private lastPlayedMs = new Map<string, number>();
  private activeSfxCount = 0;
  private disposed = false;
  private gestureBound = false;

  private readonly handleUserGesture = (): void => {
    this.unlock();
  };

  constructor() {
    this.bindGestureUnlock();
    // Quietly fetch core audio files into raw ArrayBuffers (no AudioContext created yet -> zero autoplay warnings).
    this.prefetchStaggered();
  }

  private bindGestureUnlock(): void {
    if (this.gestureBound || typeof window === 'undefined') return;
    this.gestureBound = true;
    window.addEventListener('pointerdown', this.handleUserGesture, { passive: true });
    window.addEventListener('keydown', this.handleUserGesture, { passive: true });
  }

  private unbindGestureUnlock(): void {
    if (!this.gestureBound || typeof window === 'undefined') return;
    this.gestureBound = false;
    window.removeEventListener('pointerdown', this.handleUserGesture);
    window.removeEventListener('keydown', this.handleUserGesture);
  }

  public unlock(): void {
    if (this.disposed || typeof window === 'undefined') return;

    if (!this.ctx) {
      try {
        const AudioCtx =
          window.AudioContext ||
          (window as unknown as { webkitAudioContext?: typeof AudioContext })
            .webkitAudioContext;
        if (!AudioCtx) return;

        const ctx = new AudioCtx();
        this.ctx = ctx;

        const compressor = ctx.createDynamicsCompressor();
        compressor.threshold.value = -10;
        compressor.knee.value = 18;
        compressor.ratio.value = 6;
        compressor.attack.value = 0.004;
        compressor.release.value = 0.14;
        compressor.connect(ctx.destination);
        this.compressor = compressor;

        const master = ctx.createGain();
        master.gain.value = this.muted ? 0 : 1;
        master.connect(compressor);
        this.masterGain = master;

        const music = ctx.createGain();
        music.gain.value = this.musicVolume;
        music.connect(master);
        this.musicGain = music;

        const sfx = ctx.createGain();
        sfx.gain.value = this.sfxVolume;
        sfx.connect(master);
        this.sfxGain = sfx;

        const amb = ctx.createGain();
        amb.gain.value = this.sfxVolume * 0.85;
        amb.connect(master);
        this.ambienceGain = amb;

        this.setupEngineRig();
        this.applyMusicMode();
        this.decodeCachedBuffers();
      } catch {
        // Ignore gracefully if Web Audio is unavailable (e.g. restricted headless mode).
        return;
      }
    }

    if (this.ctx && this.ctx.state === 'suspended') {
      this.ctx.resume().catch(() => {
        // Autoplay policy blocked — silently stay suspended until next gesture.
      });
    }

    if (this.ctx && this.ctx.state === 'running') {
      this.unbindGestureUnlock();
      this.applyMusicMode();
      this.applyEngineState();
    }
  }

  private prefetchStaggered(): void {
    if (typeof fetch === 'undefined') return;

    const priority: AudioClipId[] = ALL_AUDIO_CLIP_IDS.filter(
      (id) => AUDIO_MANIFEST[id].preload
    );
    const secondary: AudioClipId[] = ALL_AUDIO_CLIP_IDS.filter(
      (id) => !AUDIO_MANIFEST[id].preload
    );
    const ordered = [...priority, ...secondary];

    let index = 0;
    const batchSize = 4;

    const loadNextBatch = (): void => {
      if (this.disposed) return;
      const slice = ordered.slice(index, index + batchSize);
      index += batchSize;
      if (slice.length === 0) return;

      Promise.all(slice.map((id) => this.fetchRawClip(id)))
        .then(() => {
          if (!this.disposed && index < ordered.length) {
            setTimeout(loadNextBatch, 60);
          }
        })
        .catch(() => {
          // Never reject unhandled
        });
    };

    loadNextBatch();
  }

  private async fetchRawClip(id: AudioClipId): Promise<ArrayBuffer | null> {
    if (this.disposed) return null;
    const cached = this.rawBuffers.get(id);
    if (cached) return cached;
    if (this.loadingRaw.has(id)) return null;

    this.loadingRaw.add(id);
    try {
      const spec = AUDIO_MANIFEST[id];
      const resp = await fetch(spec.url, { signal: this.abortController.signal });
      if (!resp.ok) return null;
      const arr = await resp.arrayBuffer();
      if (this.disposed) return null;
      this.rawBuffers.set(id, arr);
      if (this.ctx) {
        void this.decodeClip(id);
      }
      return arr;
    } catch {
      return null;
    } finally {
      this.loadingRaw.delete(id);
    }
  }

  private decodeCachedBuffers(): void {
    for (const id of this.rawBuffers.keys()) {
      void this.decodeClip(id);
    }
  }

  private async decodeClip(id: AudioClipId): Promise<AudioBuffer | null> {
    if (this.disposed || !this.ctx) return null;
    const existing = this.decodedBuffers.get(id);
    if (existing) return existing;
    if (this.decoding.has(id)) return null;

    let raw = this.rawBuffers.get(id);
    if (!raw) {
      raw = (await this.fetchRawClip(id)) ?? undefined;
    }
    if (!raw || this.disposed || !this.ctx) return null;

    this.decoding.add(id);
    try {
      // Slice a fresh copy because decodeAudioData detaches the passed ArrayBuffer.
      const copy = raw.slice(0);
      const decoded = await this.ctx.decodeAudioData(copy);
      if (this.disposed) return null;
      this.decodedBuffers.set(id, decoded);

      // If this clip is needed for active music/ambience/engine, start it seamlessly!
      if (
        (id === 'score_hangar' &&
          (this.currentMusicMode === 'hangar' || this.currentMusicMode === 'victory')) ||
        (id === 'score_battle' && this.currentMusicMode === 'battle')
      ) {
        this.applyMusicMode();
      } else if (id === 'amb_space' || id === 'capital_drone') {
        this.ensureAmbienceLoops();
      } else if (id === 'engine_hover') {
        this.ensureEngineSampleLoop();
      }

      return decoded;
    } catch {
      return null;
    } finally {
      this.decoding.delete(id);
    }
  }

  private canTrigger(key: string, minIntervalMs: number): boolean {
    const now = performance.now();
    const prev = this.lastPlayedMs.get(key) ?? -Infinity;
    if (now - prev < minIntervalMs) return false;
    this.lastPlayedMs.set(key, now);
    return true;
  }

  private playClip(
    id: AudioClipId,
    opts?: {
      volume?: number;
      rate?: number;
      pan?: number;
      minIntervalMs?: number;
      key?: string;
    }
  ): boolean {
    if (this.disposed || !this.ctx || !this.sfxGain) return false;
    if (this.ctx.state !== 'running') return false;

    const spec = AUDIO_MANIFEST[id];
    const interval = opts?.minIntervalMs ?? spec.minIntervalMs ?? 45;
    if (interval > 0 && !this.canTrigger(opts?.key ?? id, interval)) {
      return false;
    }

    if (this.activeSfxCount >= MAX_ACTIVE_SFX) return false;

    const buffer = this.decodedBuffers.get(id);
    if (!buffer) {
      void this.decodeClip(id);
      return false;
    }

    try {
      const src = this.ctx.createBufferSource();
      src.buffer = buffer;
      src.playbackRate.value = opts?.rate ?? jitter(0.93, 1.07);

      const gain = this.ctx.createGain();
      gain.gain.value = clamp(
        (opts?.volume ?? 1) * spec.defaultVolume,
        0,
        1.5
      );

      if (typeof opts?.pan === 'number' && typeof this.ctx.createStereoPanner === 'function') {
        const panner = this.ctx.createStereoPanner();
        panner.pan.value = clamp(opts.pan, -1, 1);
        src.connect(gain);
        gain.connect(panner);
        panner.connect(this.sfxGain);
      } else {
        src.connect(gain);
        gain.connect(this.sfxGain);
      }

      this.activeSfxCount++;
      src.onended = () => {
        this.activeSfxCount = Math.max(0, this.activeSfxCount - 1);
        try {
          src.disconnect();
          gain.disconnect();
        } catch {
          // Ignore disconnect cleanup errors
        }
      };

      src.start();
      return true;
    } catch {
      return false;
    }
  }

  public setMusicMode(mode: MusicMode): void {
    if (this.currentMusicMode === mode && this.activeMusic) return;
    const prevMode = this.currentMusicMode;
    this.currentMusicMode = mode;

    this.applyMusicMode();

    if (this.ctx && this.ctx.state === 'running' && prevMode !== mode) {
      if (mode === 'victory') {
        this.playVictoryStinger();
      } else if (mode === 'defeat') {
        this.playDefeatStinger();
      }
    }
  }

  private applyMusicMode(): void {
    if (this.disposed || !this.ctx || !this.musicGain) return;

    const targetClip: AudioClipId | null =
      this.currentMusicMode === 'battle'
        ? 'score_battle'
        : this.currentMusicMode === 'hangar' || this.currentMusicMode === 'victory'
          ? 'score_hangar'
          : null;

    this.ensureAmbienceLoops();

    const now = this.ctx.currentTime;

    if (!targetClip) {
      if (this.activeMusic) {
        const old = this.activeMusic;
        this.activeMusic = null;
        try {
          old.gain.gain.cancelScheduledValues(now);
          old.gain.gain.setTargetAtTime(0.0001, now, 0.25);
          old.source.stop(now + 1.0);
        } catch {
          // ignore
        }
      }
      return;
    }

    if (this.activeMusic && this.activeMusic.clipId === targetClip) {
      const targetVol =
        this.currentMusicMode === 'victory'
          ? AUDIO_MANIFEST[targetClip].defaultVolume * 1.08
          : AUDIO_MANIFEST[targetClip].defaultVolume;
      this.activeMusic.gain.gain.setTargetAtTime(targetVol, now, 0.3);
      return;
    }

    const buffer = this.decodedBuffers.get(targetClip);
    if (!buffer) {
      void this.decodeClip(targetClip);
      return;
    }

    // Fade out previous track cleanly
    if (this.activeMusic) {
      const old = this.activeMusic;
      try {
        old.gain.gain.cancelScheduledValues(now);
        old.gain.gain.setTargetAtTime(0.0001, now, 0.28);
        old.source.stop(now + 1.1);
      } catch {
        // ignore
      }
    }

    try {
      const src = this.ctx.createBufferSource();
      src.buffer = buffer;
      src.loop = true;

      const gain = this.ctx.createGain();
      const targetVol = AUDIO_MANIFEST[targetClip].defaultVolume;
      gain.gain.setValueAtTime(0.0001, now);
      gain.gain.linearRampToValueAtTime(targetVol, now + 0.85);

      src.connect(gain);
      gain.connect(this.musicGain);
      src.start();

      this.activeMusic = { clipId: targetClip, source: src, gain };
    } catch {
      this.activeMusic = null;
    }
  }

  private ensureAmbienceLoops(): void {
    if (this.disposed || !this.ctx || !this.ambienceGain) return;
    const now = this.ctx.currentTime;

    // Deep Space Ambience
    if (!this.spaceAmbSource) {
      const buf = this.decodedBuffers.get('amb_space');
      if (buf) {
        try {
          const src = this.ctx.createBufferSource();
          src.buffer = buf;
          src.loop = true;
          const gain = this.ctx.createGain();
          gain.gain.value = 0.0001;
          src.connect(gain);
          gain.connect(this.ambienceGain);
          src.start();
          this.spaceAmbSource = src;
          this.spaceAmbGain = gain;
        } catch {
          // ignore
        }
      } else {
        void this.decodeClip('amb_space');
      }
    }

    if (this.spaceAmbGain) {
      const ambLevel =
        this.currentMusicMode === 'battle'
          ? 0.24
          : this.currentMusicMode === 'hangar'
            ? 0.13
            : this.currentMusicMode === 'defeat'
              ? 0.18
              : 0.0001;
      this.spaceAmbGain.gain.setTargetAtTime(ambLevel, now, 0.35);
    }

    // Capital Ship Low Rumble Drone in Battle
    if (!this.capitalDroneSource && this.currentMusicMode === 'battle') {
      const buf = this.decodedBuffers.get('capital_drone');
      if (buf) {
        try {
          const src = this.ctx.createBufferSource();
          src.buffer = buf;
          src.loop = true;
          const gain = this.ctx.createGain();
          gain.gain.value = 0.0001;
          src.connect(gain);
          gain.connect(this.ambienceGain);
          src.start();
          this.capitalDroneSource = src;
          this.capitalDroneGain = gain;
        } catch {
          // ignore
        }
      } else {
        void this.decodeClip('capital_drone');
      }
    }

    if (this.capitalDroneGain) {
      const droneLevel = this.currentMusicMode === 'battle' ? 0.12 : 0.0001;
      this.capitalDroneGain.gain.setTargetAtTime(droneLevel, now, 0.45);
    }
  }

  private setupEngineRig(): void {
    if (!this.ctx || !this.ambienceGain || this.engineSynthGain) return;
    try {
      const filter = this.ctx.createBiquadFilter();
      filter.type = 'bandpass';
      filter.frequency.value = 180;
      filter.Q.value = 2.4;

      const gain = this.ctx.createGain();
      gain.gain.value = 0.0001;

      const osc1 = this.ctx.createOscillator();
      osc1.type = 'sawtooth';
      osc1.frequency.value = 92;

      const osc2 = this.ctx.createOscillator();
      osc2.type = 'triangle';
      osc2.frequency.value = 138;

      osc1.connect(filter);
      osc2.connect(filter);
      filter.connect(gain);
      gain.connect(this.ambienceGain);

      osc1.start();
      osc2.start();

      this.engineSynthOsc1 = osc1;
      this.engineSynthOsc2 = osc2;
      this.engineSynthFilter = filter;
      this.engineSynthGain = gain;

      this.ensureEngineSampleLoop();
    } catch {
      // ignore
    }
  }

  private ensureEngineSampleLoop(): void {
    if (!this.ctx || !this.ambienceGain || this.engineSampleSource) return;
    const buf = this.decodedBuffers.get('engine_hover');
    if (!buf) {
      void this.decodeClip('engine_hover');
      return;
    }

    try {
      const src = this.ctx.createBufferSource();
      src.buffer = buf;
      src.loop = true;
      src.playbackRate.value = 0.9;

      const gain = this.ctx.createGain();
      gain.gain.value = 0.0001;

      src.connect(gain);
      gain.connect(this.ambienceGain);
      src.start();

      this.engineSampleSource = src;
      this.engineSampleGain = gain;
      this.applyEngineState();
    } catch {
      // ignore
    }
  }

  public setEngineState(
    faction: Faction,
    shipId: ShipId,
    throttle: number,
    boosting: boolean,
    active: boolean
  ): void {
    const t = clamp(throttle, 0, 1);
    const boostEdge = active && boosting && !this.wasBoosting;
    this.wasBoosting = active && boosting;

    this.lastEngineState = { faction, shipId, throttle: t, boosting, active };
    this.applyEngineState();

    if (boostEdge) {
      this.playBoost();
    }
  }

  private applyEngineState(): void {
    if (this.disposed || !this.ctx || this.ctx.state !== 'running') return;
    const { shipId, throttle, boosting, active } = this.lastEngineState;
    const now = this.ctx.currentTime;

    if (!active) {
      this.engineSampleGain?.gain.setTargetAtTime(0.0001, now, 0.12);
      this.engineSynthGain?.gain.setTargetAtTime(0.0001, now, 0.12);
      return;
    }

    const isObsidian = OBSIDIAN_FIGHTERS.has(shipId);
    const isStinger = shipId === 'stinger';

    if (this.engineSampleGain && this.engineSampleSource) {
      const sampleVol = 0.08 + throttle * 0.14 + (boosting ? 0.08 : 0);
      const rate = 0.78 + throttle * 0.44 + (boosting ? 0.26 : 0);
      this.engineSampleGain.gain.setTargetAtTime(sampleVol, now, 0.08);
      this.engineSampleSource.playbackRate.setTargetAtTime(rate, now, 0.08);
    }

    if (
      this.engineSynthGain &&
      this.engineSynthOsc1 &&
      this.engineSynthOsc2 &&
      this.engineSynthFilter
    ) {
      if (isObsidian) {
        // Obsidian engines: a tight two-tone whine
        const baseFreq = 220 + throttle * 180 + (boosting ? 115 : 0);
        this.engineSynthOsc1.frequency.setTargetAtTime(baseFreq, now, 0.07);
        this.engineSynthOsc2.frequency.setTargetAtTime(baseFreq * 1.495, now, 0.07);
        this.engineSynthFilter.frequency.setTargetAtTime(baseFreq * 2.1, now, 0.08);
        this.engineSynthFilter.Q.setTargetAtTime(4.2, now, 0.1);
        this.engineSynthGain.gain.setTargetAtTime(
          0.028 + throttle * 0.036 + (boosting ? 0.025 : 0),
          now,
          0.08
        );
      } else if (isStinger) {
        // Deep gunboat throb
        const baseFreq = 62 + throttle * 42 + (boosting ? 28 : 0);
        this.engineSynthOsc1.frequency.setTargetAtTime(baseFreq, now, 0.08);
        this.engineSynthOsc2.frequency.setTargetAtTime(baseFreq * 1.5, now, 0.08);
        this.engineSynthFilter.frequency.setTargetAtTime(160 + throttle * 160, now, 0.09);
        this.engineSynthFilter.Q.setTargetAtTime(2.0, now, 0.1);
        this.engineSynthGain.gain.setTargetAtTime(
          0.035 + throttle * 0.04 + (boosting ? 0.024 : 0),
          now,
          0.08
        );
      } else {
        // Aurora turbine hum
        const baseFreq = 88 + throttle * 64 + (boosting ? 46 : 0);
        this.engineSynthOsc1.frequency.setTargetAtTime(baseFreq, now, 0.08);
        this.engineSynthOsc2.frequency.setTargetAtTime(baseFreq * 2.01, now, 0.08);
        this.engineSynthFilter.frequency.setTargetAtTime(240 + throttle * 280, now, 0.08);
        this.engineSynthFilter.Q.setTargetAtTime(1.8, now, 0.1);
        this.engineSynthGain.gain.setTargetAtTime(
          0.022 + throttle * 0.032 + (boosting ? 0.02 : 0),
          now,
          0.08
        );
      }
    }
  }

  public playLaser(faction: Faction, heavy = false, volume = 1): void {
    if (this.disposed || !this.ctx || this.ctx.state !== 'running') return;
    const vol = clamp(volume, 0.05, 1.2);

    if (heavy) {
      const played = this.playClip('laser_heavy', {
        volume: vol,
        rate: jitter(0.88, 1.04),
        key: `laser_heavy_${faction}`,
      });
      if (!played) this.synthLaserFallback(faction, true, vol);
      return;
    }

    const pool: AudioClipId[] =
      faction === 'light'
        ? ['laser_aurora_1', 'laser_aurora_2']
        : ['laser_obsidian_1', 'laser_obsidian_2'];
    const clip = pool[Math.floor(Math.random() * pool.length)];

    const played = this.playClip(clip, {
      volume: vol,
      rate: jitter(0.92, 1.08),
      key: `laser_${faction}`,
      minIntervalMs: 55,
    });

    if (!played && this.canTrigger(`laser_synth_${faction}`, 75)) {
      this.synthLaserFallback(faction, false, vol * 0.65);
    }
  }

  private synthLaserFallback(faction: Faction, heavy: boolean, volume: number): void {
    if (!this.ctx || !this.sfxGain) return;
    const now = this.ctx.currentTime;
    try {
      const osc = this.ctx.createOscillator();
      const gain = this.ctx.createGain();
      osc.type = faction === 'dark' ? 'sawtooth' : 'square';

      const startHz = faction === 'dark' ? (heavy ? 1100 : 1550) : heavy ? 860 : 1220;
      const endHz = heavy ? 110 : 190;
      const dur = heavy ? 0.2 : 0.12;

      osc.frequency.setValueAtTime(startHz * jitter(0.95, 1.05), now);
      osc.frequency.exponentialRampToValueAtTime(endHz, now + dur);

      gain.gain.setValueAtTime(0.14 * volume, now);
      gain.gain.exponentialRampToValueAtTime(0.001, now + dur);

      osc.connect(gain);
      gain.connect(this.sfxGain);
      osc.start(now);
      osc.stop(now + dur + 0.02);
    } catch {
      // ignore
    }
  }

  public playSecondaryFire(type: SecondaryWeaponType): void {
    if (this.disposed || !this.ctx || this.ctx.state !== 'running') return;

    switch (type) {
      case 'lance_torpedo':
        this.playClip('warp_charge', {
          volume: 0.65,
          rate: 1.55,
          key: 'sec_torpedo',
          minIntervalMs: 220,
        });
        this.synthTorpedoWhoosh(620, 180, 0.38);
        break;
      case 'hornet_missile':
        this.playClip('boost_whoosh', {
          volume: 0.72,
          rate: 1.38,
          key: 'sec_missile',
          minIntervalMs: 180,
        });
        this.synthTorpedoWhoosh(940, 260, 0.28);
        break;
      case 'mag_bomb':
        this.playClip('bolt_whiz', {
          volume: 0.85,
          rate: 0.68,
          key: 'sec_bomb',
          minIntervalMs: 250,
        });
        this.synthTorpedoWhoosh(240, 62, 0.42);
        break;
      case 'rift_mine':
        this.playClip('ricochet', {
          volume: 0.7,
          rate: 0.65,
          key: 'sec_rift_drop',
          minIntervalMs: 300,
        });
        this.synthTorpedoWhoosh(480, 120, 0.3);
        break;
    }
  }

  private synthTorpedoWhoosh(startHz: number, endHz: number, dur: number): void {
    if (!this.ctx || !this.sfxGain) return;
    const now = this.ctx.currentTime;
    try {
      const osc = this.ctx.createOscillator();
      const gain = this.ctx.createGain();
      osc.type = 'triangle';
      osc.frequency.setValueAtTime(startHz, now);
      osc.frequency.exponentialRampToValueAtTime(endHz, now + dur);

      gain.gain.setValueAtTime(0.001, now);
      gain.gain.linearRampToValueAtTime(0.2, now + 0.03);
      gain.gain.exponentialRampToValueAtTime(0.001, now + dur);

      osc.connect(gain);
      gain.connect(this.sfxGain);
      osc.start(now);
      osc.stop(now + dur + 0.02);
    } catch {
      // ignore
    }
  }

  /**
   * Iconic Stinger Rift Mine: brief eerie silence vacuum -> colossal metallic BWAAANG sub-bass drop!
   */
  public playRiftDetonation(): void {
    if (this.disposed || !this.ctx || !this.sfxGain || this.ctx.state !== 'running') {
      return;
    }
    if (!this.canTrigger('rift_detonation', 500)) return;

    const now = this.ctx.currentTime;
    const dropStart = now + 0.18;

    try {
      // Momentary eerie audio vacuum duck on music + ambience
      if (this.musicGain) {
        this.musicGain.gain.cancelScheduledValues(now);
        this.musicGain.gain.setValueAtTime(this.musicVolume, now);
        this.musicGain.gain.linearRampToValueAtTime(this.musicVolume * 0.08, now + 0.06);
        this.musicGain.gain.setValueAtTime(this.musicVolume * 0.08, dropStart);
        this.musicGain.gain.linearRampToValueAtTime(this.musicVolume, dropStart + 1.25);
      }

      // Pre-detonation vacuum suck-in
      const vacOsc = this.ctx.createOscillator();
      const vacGain = this.ctx.createGain();
      vacOsc.type = 'sine';
      vacOsc.frequency.setValueAtTime(340, now);
      vacOsc.frequency.exponentialRampToValueAtTime(54, dropStart);
      vacGain.gain.setValueAtTime(0.06, now);
      vacGain.gain.exponentialRampToValueAtTime(0.001, dropStart);
      vacOsc.connect(vacGain);
      vacGain.connect(this.sfxGain);
      vacOsc.start(now);
      vacOsc.stop(dropStart + 0.01);

      // Massive sub-bass core BWAAANG
      const subOsc = this.ctx.createOscillator();
      const subGain = this.ctx.createGain();
      subOsc.type = 'sine';
      subOsc.frequency.setValueAtTime(118, dropStart);
      subOsc.frequency.exponentialRampToValueAtTime(34, dropStart + 1.35);
      subGain.gain.setValueAtTime(0.001, dropStart);
      subGain.gain.linearRampToValueAtTime(0.68, dropStart + 0.025);
      subGain.gain.exponentialRampToValueAtTime(0.001, dropStart + 1.55);
      subOsc.connect(subGain);
      subGain.connect(this.sfxGain);
      subOsc.start(dropStart);
      subOsc.stop(dropStart + 1.6);

      // Metallic FM brass ring overtone
      const carrier = this.ctx.createOscillator();
      const mod = this.ctx.createOscillator();
      const modGain = this.ctx.createGain();
      const ringFilter = this.ctx.createBiquadFilter();
      const ringGain = this.ctx.createGain();

      carrier.type = 'sawtooth';
      carrier.frequency.setValueAtTime(165, dropStart);
      carrier.frequency.exponentialRampToValueAtTime(62, dropStart + 1.2);

      mod.type = 'sine';
      mod.frequency.setValueAtTime(248, dropStart);
      modGain.gain.setValueAtTime(290, dropStart);
      modGain.gain.exponentialRampToValueAtTime(18, dropStart + 1.15);

      ringFilter.type = 'bandpass';
      ringFilter.frequency.setValueAtTime(980, dropStart);
      ringFilter.frequency.exponentialRampToValueAtTime(180, dropStart + 1.25);
      ringFilter.Q.value = 3.2;

      ringGain.gain.setValueAtTime(0.001, dropStart);
      ringGain.gain.linearRampToValueAtTime(0.45, dropStart + 0.02);
      ringGain.gain.exponentialRampToValueAtTime(0.001, dropStart + 1.4);

      mod.connect(modGain);
      modGain.connect(carrier.frequency);
      carrier.connect(ringFilter);
      ringFilter.connect(ringGain);
      ringGain.connect(this.sfxGain);

      carrier.start(dropStart);
      mod.start(dropStart);
      carrier.stop(dropStart + 1.45);
      mod.stop(dropStart + 1.45);

      // Layer sampled forcefield burst & brick shatter right on the drop
      setTimeout(() => {
        if (this.disposed) return;
        this.playClip('shield_burst', { volume: 1.0, rate: 0.62, minIntervalMs: 0 });
        this.playClip('brick_shatter_1', { volume: 0.85, rate: 0.86, minIntervalMs: 0 });
      }, 180);
    } catch {
      // ignore
    }
  }

  public playExplosion(scale: ExplosionScale, distance = 0): void {
    if (this.disposed || !this.ctx || this.ctx.state !== 'running') return;

    if (scale === 'rift') {
      this.playRiftDetonation();
      return;
    }

    const atten =
      scale === 'citadel' || scale === 'capital'
        ? clamp(1 / (1 + distance / 1600), 0.45, 1.0)
        : clamp(1 / (1 + distance / 420), 0.14, 1.0);

    switch (scale) {
      case 'hit':
        this.playClip('ricochet', { volume: 0.6 * atten, rate: jitter(0.95, 1.15) });
        this.playClip('brick_clatter', { volume: 0.5 * atten, rate: jitter(0.95, 1.12) });
        break;

      case 'fighter': {
        const expPool: AudioClipId[] = [
          'explosion_1',
          'explosion_2',
          'fighter_explosion_bricks',
        ];
        const expClip = expPool[Math.floor(Math.random() * expPool.length)];
        this.playClip(expClip, { volume: 0.92 * atten, rate: jitter(0.9, 1.08) });
        this.playBrickShatter(0.85 * atten);
        break;
      }

      case 'subsystem':
        this.playClip('explosion_1', { volume: 1.05 * atten, rate: jitter(0.82, 0.94) });
        this.playBrickShatter(1.0 * atten);
        this.synthLowBoom(95, 32, 0.7, 0.35 * atten);
        break;

      case 'capital':
        this.playClip('explosion_2', { volume: 1.15 * atten, rate: 0.78, minIntervalMs: 0 });
        this.playClip('capital_braam', { volume: 0.85 * atten, rate: 0.92, minIntervalMs: 0 });
        this.playBrickShatter(1.15 * atten);
        this.synthLowBoom(80, 26, 1.4, 0.55 * atten);
        break;

      case 'citadel':
        this.playClip('capital_braam', { volume: 1.2, rate: 0.82, minIntervalMs: 0 });
        this.playClip('explosion_1', { volume: 1.2, rate: 0.72, minIntervalMs: 0 });
        this.playClip('explosion_2', { volume: 1.15, rate: 0.64, minIntervalMs: 0 });
        this.playClip('fighter_explosion_bricks', { volume: 1.1, rate: 0.85, minIntervalMs: 0 });
        this.playClip('brick_shatter_1', { volume: 1.05, rate: 0.88, minIntervalMs: 0 });
        this.playClip('brick_shatter_2', { volume: 1.05, rate: 0.76, minIntervalMs: 0 });
        this.synthLowBoom(110, 22, 2.4, 0.72);
        break;
    }
  }

  private synthLowBoom(
    startHz: number,
    endHz: number,
    dur: number,
    volume: number
  ): void {
    if (!this.ctx || !this.sfxGain) return;
    const now = this.ctx.currentTime;
    try {
      const osc = this.ctx.createOscillator();
      const gain = this.ctx.createGain();
      osc.type = 'sine';
      osc.frequency.setValueAtTime(startHz, now);
      osc.frequency.exponentialRampToValueAtTime(endHz, now + dur);

      gain.gain.setValueAtTime(clamp(volume, 0.01, 0.8), now);
      gain.gain.exponentialRampToValueAtTime(0.001, now + dur);

      osc.connect(gain);
      gain.connect(this.sfxGain);
      osc.start(now);
      osc.stop(now + dur + 0.03);
    } catch {
      // ignore
    }
  }

  public playBrickShatter(intensity = 1): void {
    if (this.disposed || !this.ctx || this.ctx.state !== 'running') return;
    const vol = clamp(intensity, 0.15, 1.25);
    const clip: AudioClipId =
      vol < 0.45
        ? 'brick_clatter'
        : Math.random() < 0.5
          ? 'brick_shatter_1'
          : 'brick_shatter_2';
    this.playClip(clip, {
      volume: vol,
      rate: jitter(0.9, 1.12),
      key: 'brick_shatter',
      minIntervalMs: 75,
    });
  }

  public playHit(shielded = false): void {
    if (this.disposed || !this.ctx || this.ctx.state !== 'running') return;
    if (shielded) {
      this.playClip('shield_burst', {
        volume: 0.75,
        rate: jitter(1.05, 1.22),
        key: 'hit_shield',
        minIntervalMs: 110,
      });
    } else {
      this.playClip('ricochet', {
        volume: 0.82,
        rate: jitter(0.88, 1.08),
        key: 'hit_hull',
        minIntervalMs: 90,
      });
      this.playClip('brick_clatter', {
        volume: 0.55,
        rate: jitter(0.94, 1.12),
        key: 'hit_bricks',
        minIntervalMs: 130,
      });
    }
  }

  /**
   * Crisp arcade hit-confirm tick on every landed player shot, plus rewarding two-tone kill chime.
   */
  public playHitTick(killed = false): void {
    if (this.disposed || !this.ctx || !this.sfxGain || this.ctx.state !== 'running') {
      return;
    }
    const key = killed ? 'kill_tick' : 'hit_tick';
    if (!this.canTrigger(key, killed ? 90 : 42)) return;

    const now = this.ctx.currentTime;
    try {
      if (killed) {
        // Crisp two-tone kill confirmation chime
        const freqs = [1046.5, 1567.98];
        freqs.forEach((hz, idx) => {
          if (!this.ctx || !this.sfxGain) return;
          const t = now + idx * 0.055;
          const osc = this.ctx.createOscillator();
          const gain = this.ctx.createGain();
          osc.type = 'triangle';
          osc.frequency.setValueAtTime(hz, t);
          osc.frequency.exponentialRampToValueAtTime(hz * 1.06, t + 0.14);
          gain.gain.setValueAtTime(0.001, t);
          gain.gain.linearRampToValueAtTime(0.16, t + 0.01);
          gain.gain.exponentialRampToValueAtTime(0.001, t + 0.19);
          osc.connect(gain);
          gain.connect(this.sfxGain);
          osc.start(t);
          osc.stop(t + 0.21);
        });
      } else {
        // Snappy high-clarity hit tick
        const osc = this.ctx.createOscillator();
        const gain = this.ctx.createGain();
        osc.type = 'triangle';
        osc.frequency.setValueAtTime(1480 * jitter(0.96, 1.04), now);
        osc.frequency.exponentialRampToValueAtTime(2150, now + 0.032);
        gain.gain.setValueAtTime(0.11, now);
        gain.gain.exponentialRampToValueAtTime(0.001, now + 0.042);
        osc.connect(gain);
        gain.connect(this.sfxGain);
        osc.start(now);
        osc.stop(now + 0.05);
      }
    } catch {
      // ignore
    }
  }

  /**
   * Unmistakable target shield-break collapse cue (bright burst + descending discharge sweep).
   */
  public playShieldBreak(): void {
    if (this.disposed || !this.ctx || !this.sfxGain || this.ctx.state !== 'running') {
      return;
    }
    if (!this.canTrigger('shield_break', 240)) return;

    this.playClip('shield_burst', {
      volume: 0.9,
      rate: 1.18,
      key: 'shield_break_clip',
      minIntervalMs: 220,
    });

    const now = this.ctx.currentTime;
    try {
      const osc = this.ctx.createOscillator();
      const filter = this.ctx.createBiquadFilter();
      const gain = this.ctx.createGain();

      osc.type = 'sawtooth';
      osc.frequency.setValueAtTime(1760, now);
      osc.frequency.exponentialRampToValueAtTime(220, now + 0.28);

      filter.type = 'bandpass';
      filter.frequency.setValueAtTime(2200, now);
      filter.frequency.exponentialRampToValueAtTime(360, now + 0.28);
      filter.Q.value = 3.0;

      gain.gain.setValueAtTime(0.001, now);
      gain.gain.linearRampToValueAtTime(0.16, now + 0.02);
      gain.gain.exponentialRampToValueAtTime(0.001, now + 0.3);

      osc.connect(filter);
      filter.connect(gain);
      gain.connect(this.sfxGain);
      osc.start(now);
      osc.stop(now + 0.32);
    } catch {
      // ignore
    }
  }

  public playLockTick(locked: boolean): void {
    if (this.disposed || !this.ctx || !this.sfxGain || this.ctx.state !== 'running') {
      return;
    }
    const key = locked ? 'lock_solid' : 'lock_tick';
    if (!this.canTrigger(key, locked ? 260 : 155)) return;

    const now = this.ctx.currentTime;
    try {
      const osc = this.ctx.createOscillator();
      const gain = this.ctx.createGain();
      osc.type = locked ? 'triangle' : 'square';

      if (locked) {
        osc.frequency.setValueAtTime(1320, now);
        osc.frequency.setValueAtTime(1760, now + 0.065);
        gain.gain.setValueAtTime(0.11, now);
        gain.gain.exponentialRampToValueAtTime(0.001, now + 0.16);
        osc.connect(gain);
        gain.connect(this.sfxGain);
        osc.start(now);
        osc.stop(now + 0.17);
      } else {
        osc.frequency.setValueAtTime(840, now);
        osc.frequency.linearRampToValueAtTime(1020, now + 0.045);
        gain.gain.setValueAtTime(0.06, now);
        gain.gain.exponentialRampToValueAtTime(0.001, now + 0.055);
        osc.connect(gain);
        gain.connect(this.sfxGain);
        osc.start(now);
        osc.stop(now + 0.065);
      }
    } catch {
      // ignore
    }
  }

  public playBoost(): void {
    if (this.disposed || !this.ctx || this.ctx.state !== 'running') return;
    this.playClip('boost_whoosh', { volume: 0.9, rate: jitter(0.95, 1.06) });
    this.playClip('engine_ignite', { volume: 0.52, rate: jitter(1.02, 1.14) });
  }

  public playWarp(): void {
    if (this.disposed || !this.ctx || this.ctx.state !== 'running') return;
    this.playClip('warp', { volume: 1.0, rate: 1.0, minIntervalMs: 600 });
  }

  public playEnemyFlyby(): void {
    if (this.disposed || !this.ctx || this.ctx.state !== 'running') return;
    const clip: AudioClipId = Math.random() < 0.5 ? 'flyby_pass_1' : 'flyby_pass_2';
    const pan = (Math.random() - 0.5) * 1.4;
    this.playClip(clip, {
      volume: 0.72,
      rate: jitter(0.93, 1.08),
      pan,
      key: 'enemy_flyby',
      minIntervalMs: 750,
    });
  }

  public playSiegeBeamCharge(): void {
    if (this.disposed || !this.ctx || !this.sfxGain || this.ctx.state !== 'running') {
      return;
    }
    this.playClip('warp_charge', {
      volume: 1.0,
      rate: 0.82,
      key: 'citadel_charge',
      minIntervalMs: 1200,
    });

    const now = this.ctx.currentTime;
    try {
      const osc = this.ctx.createOscillator();
      const gain = this.ctx.createGain();
      osc.type = 'sawtooth';
      osc.frequency.setValueAtTime(140, now);
      osc.frequency.exponentialRampToValueAtTime(920, now + 1.8);

      const filter = this.ctx.createBiquadFilter();
      filter.type = 'bandpass';
      filter.frequency.setValueAtTime(320, now);
      filter.frequency.exponentialRampToValueAtTime(1900, now + 1.8);
      filter.Q.value = 4;

      gain.gain.setValueAtTime(0.001, now);
      gain.gain.linearRampToValueAtTime(0.18, now + 1.65);
      gain.gain.exponentialRampToValueAtTime(0.001, now + 1.9);

      osc.connect(filter);
      filter.connect(gain);
      gain.connect(this.sfxGain);
      osc.start(now);
      osc.stop(now + 1.95);
    } catch {
      // ignore
    }
  }

  public playSiegeBeamFire(): void {
    if (this.disposed || !this.ctx || this.ctx.state !== 'running') return;
    this.playClip('capital_braam', { volume: 1.1, rate: 0.88, minIntervalMs: 600 });
    this.playClip('explosion_2', { volume: 0.95, rate: 0.76, minIntervalMs: 400 });
    this.synthLowBoom(140, 38, 1.5, 0.55);
  }

  public playUiClick(): void {
    if (this.disposed || !this.ctx || !this.sfxGain || this.ctx.state !== 'running') {
      return;
    }
    if (!this.canTrigger('ui_click', 40)) return;
    const now = this.ctx.currentTime;
    try {
      const osc = this.ctx.createOscillator();
      const gain = this.ctx.createGain();
      osc.type = 'triangle';
      osc.frequency.setValueAtTime(760, now);
      osc.frequency.exponentialRampToValueAtTime(1180, now + 0.045);
      gain.gain.setValueAtTime(0.09, now);
      gain.gain.exponentialRampToValueAtTime(0.001, now + 0.055);
      osc.connect(gain);
      gain.connect(this.sfxGain);
      osc.start(now);
      osc.stop(now + 0.06);
    } catch {
      // ignore
    }
  }

  public playUiHover(): void {
    if (this.disposed || !this.ctx || !this.sfxGain || this.ctx.state !== 'running') {
      return;
    }
    if (!this.canTrigger('ui_hover', 55)) return;
    const now = this.ctx.currentTime;
    try {
      const osc = this.ctx.createOscillator();
      const gain = this.ctx.createGain();
      osc.type = 'sine';
      osc.frequency.setValueAtTime(520, now);
      osc.frequency.exponentialRampToValueAtTime(640, now + 0.025);
      gain.gain.setValueAtTime(0.035, now);
      gain.gain.exponentialRampToValueAtTime(0.001, now + 0.032);
      osc.connect(gain);
      gain.connect(this.sfxGain);
      osc.start(now);
      osc.stop(now + 0.04);
    } catch {
      // ignore
    }
  }

  private playVictoryStinger(): void {
    if (!this.ctx || !this.sfxGain) return;
    const now = this.ctx.currentTime;
    const notes = [392.0, 523.25, 659.25, 783.99];
    notes.forEach((freq, i) => {
      if (!this.ctx || !this.sfxGain) return;
      try {
        const osc = this.ctx.createOscillator();
        const gain = this.ctx.createGain();
        osc.type = 'triangle';
        const t = now + i * 0.11;
        osc.frequency.setValueAtTime(freq, t);
        gain.gain.setValueAtTime(0.001, t);
        gain.gain.linearRampToValueAtTime(0.12, t + 0.03);
        gain.gain.exponentialRampToValueAtTime(0.001, t + 0.75);
        osc.connect(gain);
        gain.connect(this.sfxGain);
        osc.start(t);
        osc.stop(t + 0.8);
      } catch {
        // ignore
      }
    });
  }

  private playDefeatStinger(): void {
    this.playClip('capital_braam', { volume: 0.9, rate: 0.84, minIntervalMs: 0 });
  }

  public setMuted(muted: boolean): void {
    this.muted = muted;
    if (this.ctx && this.masterGain) {
      this.masterGain.gain.setTargetAtTime(
        muted ? 0 : 1,
        this.ctx.currentTime,
        0.03
      );
    }
  }

  public isMuted(): boolean {
    return this.muted;
  }

  public setMusicVolume(v: number): void {
    this.musicVolume = clamp(v, 0, 1);
    if (this.ctx && this.musicGain) {
      this.musicGain.gain.setTargetAtTime(
        this.musicVolume,
        this.ctx.currentTime,
        0.04
      );
    }
  }

  public setSfxVolume(v: number): void {
    this.sfxVolume = clamp(v, 0, 1);
    if (this.ctx) {
      const now = this.ctx.currentTime;
      this.sfxGain?.gain.setTargetAtTime(this.sfxVolume, now, 0.04);
      this.ambienceGain?.gain.setTargetAtTime(this.sfxVolume * 0.85, now, 0.04);
    }
  }

  public getVolumes(): { muted: boolean; music: number; sfx: number } {
    return {
      muted: this.muted,
      music: this.musicVolume,
      sfx: this.sfxVolume,
    };
  }

  public dispose(): void {
    if (this.disposed) return;
    this.disposed = true;
    this.unbindGestureUnlock();
    this.abortController.abort();

    const stopSafe = (node: { stop: () => void; disconnect: () => void } | null) => {
      if (!node) return;
      try {
        node.stop();
      } catch {
        // ignore
      }
      try {
        node.disconnect();
      } catch {
        // ignore
      }
    };

    stopSafe(this.activeMusic?.source ?? null);
    stopSafe(this.spaceAmbSource);
    stopSafe(this.capitalDroneSource);
    stopSafe(this.engineSampleSource);
    stopSafe(this.engineSynthOsc1);
    stopSafe(this.engineSynthOsc2);

    this.activeMusic = null;
    this.spaceAmbSource = null;
    this.capitalDroneSource = null;
    this.engineSampleSource = null;
    this.engineSynthOsc1 = null;
    this.engineSynthOsc2 = null;
    this.compressor?.disconnect();

    if (this.ctx) {
      this.ctx.close().catch(() => {});
      this.ctx = null;
    }

    this.rawBuffers.clear();
    this.decodedBuffers.clear();
  }
}
