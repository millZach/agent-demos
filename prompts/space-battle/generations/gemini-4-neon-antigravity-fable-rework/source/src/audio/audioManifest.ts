export type AudioClipId =
  | 'score_battle'
  | 'score_hangar'
  | 'amb_space'
  | 'engine_hover'
  | 'engine_ignite'
  | 'boost_whoosh'
  | 'flyby_pass_1'
  | 'flyby_pass_2'
  | 'warp'
  | 'capital_drone'
  | 'capital_braam'
  | 'laser_aurora_1'
  | 'laser_aurora_2'
  | 'laser_obsidian_1'
  | 'laser_obsidian_2'
  | 'laser_heavy'
  | 'bolt_whiz'
  | 'ricochet'
  | 'shield_burst'
  | 'brick_shatter_1'
  | 'brick_shatter_2'
  | 'brick_clatter'
  | 'explosion_1'
  | 'explosion_2'
  | 'fighter_explosion_bricks'
  | 'warp_charge';

export type AudioBus = 'music' | 'sfx' | 'ambience';

export interface AudioClipSpec {
  id: AudioClipId;
  /** Always relative so both localhost and Tailnet subpath hosting work cleanly. */
  url: string;
  bus: AudioBus;
  loop?: boolean;
  defaultVolume: number;
  /** Minimum interval between triggers in ms to prevent clipping on rapid fire. */
  minIntervalMs?: number;
  /** Priority load group: core clips are fetched first on unlock. */
  preload?: boolean;
}

export const AUDIO_MANIFEST: Record<AudioClipId, AudioClipSpec> = {
  score_battle: {
    id: 'score_battle',
    url: './audio/score_battle.mp3',
    bus: 'music',
    loop: true,
    defaultVolume: 0.42,
    preload: true,
  },
  score_hangar: {
    id: 'score_hangar',
    url: './audio/score_hangar.mp3',
    bus: 'music',
    loop: true,
    defaultVolume: 0.4,
    preload: true,
  },
  amb_space: {
    id: 'amb_space',
    url: './audio/amb_space.mp3',
    bus: 'ambience',
    loop: true,
    defaultVolume: 0.24,
    preload: true,
  },
  engine_hover: {
    id: 'engine_hover',
    url: './audio/engine_hover.mp3',
    bus: 'ambience',
    loop: true,
    defaultVolume: 0.22,
    preload: true,
  },
  engine_ignite: {
    id: 'engine_ignite',
    url: './audio/engine_ignite.mp3',
    bus: 'sfx',
    defaultVolume: 0.55,
    minIntervalMs: 350,
    preload: true,
  },
  boost_whoosh: {
    id: 'boost_whoosh',
    url: './audio/boost_whoosh.mp3',
    bus: 'sfx',
    defaultVolume: 0.6,
    minIntervalMs: 450,
    preload: true,
  },
  flyby_pass_1: {
    id: 'flyby_pass_1',
    url: './audio/flyby_pass_1.mp3',
    bus: 'sfx',
    defaultVolume: 0.45,
    minIntervalMs: 600,
    preload: true,
  },
  flyby_pass_2: {
    id: 'flyby_pass_2',
    url: './audio/flyby_pass_2.mp3',
    bus: 'sfx',
    defaultVolume: 0.45,
    minIntervalMs: 600,
    preload: true,
  },
  warp: {
    id: 'warp',
    url: './audio/warp.mp3',
    bus: 'sfx',
    defaultVolume: 0.72,
    minIntervalMs: 800,
    preload: true,
  },
  capital_drone: {
    id: 'capital_drone',
    url: './audio/capital_drone.mp3',
    bus: 'ambience',
    loop: true,
    defaultVolume: 0.2,
    preload: true,
  },
  capital_braam: {
    id: 'capital_braam',
    url: './audio/capital_braam.mp3',
    bus: 'sfx',
    defaultVolume: 0.7,
    minIntervalMs: 1200,
    preload: true,
  },
  laser_aurora_1: {
    id: 'laser_aurora_1',
    url: './audio/laser_aurora_1.mp3',
    bus: 'sfx',
    defaultVolume: 0.5,
    minIntervalMs: 60,
    preload: true,
  },
  laser_aurora_2: {
    id: 'laser_aurora_2',
    url: './audio/laser_aurora_2.mp3',
    bus: 'sfx',
    defaultVolume: 0.48,
    minIntervalMs: 65,
    preload: true,
  },
  laser_obsidian_1: {
    id: 'laser_obsidian_1',
    url: './audio/laser_obsidian_1.mp3',
    bus: 'sfx',
    defaultVolume: 0.5,
    minIntervalMs: 55,
    preload: true,
  },
  laser_obsidian_2: {
    id: 'laser_obsidian_2',
    url: './audio/laser_obsidian_2.mp3',
    bus: 'sfx',
    defaultVolume: 0.5,
    minIntervalMs: 55,
    preload: true,
  },
  laser_heavy: {
    id: 'laser_heavy',
    url: './audio/laser_heavy.mp3',
    bus: 'sfx',
    defaultVolume: 0.56,
    minIntervalMs: 90,
    preload: true,
  },
  bolt_whiz: {
    id: 'bolt_whiz',
    url: './audio/bolt_whiz.mp3',
    bus: 'sfx',
    defaultVolume: 0.42,
    minIntervalMs: 110,
    preload: true,
  },
  ricochet: {
    id: 'ricochet',
    url: './audio/ricochet.mp3',
    bus: 'sfx',
    defaultVolume: 0.45,
    minIntervalMs: 90,
    preload: true,
  },
  shield_burst: {
    id: 'shield_burst',
    url: './audio/shield_burst.mp3',
    bus: 'sfx',
    defaultVolume: 0.55,
    minIntervalMs: 120,
    preload: true,
  },
  brick_shatter_1: {
    id: 'brick_shatter_1',
    url: './audio/brick_shatter_1.mp3',
    bus: 'sfx',
    defaultVolume: 0.65,
    minIntervalMs: 85,
    preload: true,
  },
  brick_shatter_2: {
    id: 'brick_shatter_2',
    url: './audio/brick_shatter_2.mp3',
    bus: 'sfx',
    defaultVolume: 0.65,
    minIntervalMs: 85,
    preload: true,
  },
  brick_clatter: {
    id: 'brick_clatter',
    url: './audio/brick_clatter.mp3',
    bus: 'sfx',
    defaultVolume: 0.5,
    minIntervalMs: 100,
    preload: true,
  },
  explosion_1: {
    id: 'explosion_1',
    url: './audio/explosion_1.mp3',
    bus: 'sfx',
    defaultVolume: 0.72,
    minIntervalMs: 100,
    preload: true,
  },
  explosion_2: {
    id: 'explosion_2',
    url: './audio/explosion_2.mp3',
    bus: 'sfx',
    defaultVolume: 0.72,
    minIntervalMs: 100,
    preload: true,
  },
  fighter_explosion_bricks: {
    id: 'fighter_explosion_bricks',
    url: './audio/fighter_explosion_bricks.mp3',
    bus: 'sfx',
    defaultVolume: 0.76,
    minIntervalMs: 120,
    preload: true,
  },
  warp_charge: {
    id: 'warp_charge',
    url: './audio/warp_charge.mp3',
    bus: 'sfx',
    defaultVolume: 0.68,
    minIntervalMs: 400,
    preload: true,
  },
};

export const ALL_AUDIO_CLIP_IDS: readonly AudioClipId[] = Object.keys(
  AUDIO_MANIFEST
) as AudioClipId[];
