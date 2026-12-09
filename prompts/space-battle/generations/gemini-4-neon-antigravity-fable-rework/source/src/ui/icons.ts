/**
 * Crisp inline SVG crests, starfighter silhouettes, and HUD icons.
 */

export const AURORA_CREST_SVG = `<svg viewBox="0 0 64 64" fill="currentColor" aria-hidden="true">
  <path d="M32 6c-3.8 7.4-5.4 13.3-5.4 18.8 0 3.7 1.3 6.9 3.6 9.3-6.6-1.8-11.2-7.8-11.2-15.4 0-3.3 1-6.5 2.7-9.2C12.3 14.3 6.5 23.6 6.5 34.1 6.5 48 17.8 58 32 58s25.5-10 25.5-23.9c0-10.5-5.8-19.8-15.2-24.6 1.7 2.7 2.7 5.9 2.7 9.2 0 7.6-4.6 13.6-11.2 15.4 2.3-2.4 3.6-5.6 3.6-9.3C37.4 19.3 35.8 13.4 32 6zm0 35.2c4.4 0 8.5-1.5 11.8-4.1-1.9 6.6-6.2 11.4-11.8 12.9-5.6-1.5-9.9-6.3-11.8-12.9 3.3 2.6 7.4 4.1 11.8 4.1z"/>
</svg>`;

export const OBSIDIAN_CREST_SVG = `<svg viewBox="0 0 64 64" fill="currentColor" aria-hidden="true">
  <path fill-rule="evenodd" d="M32 6a26 26 0 1 0 0 52 26 26 0 0 0 0-52zm0 5.5a20.5 20.5 0 0 1 4.2.43l-1.5 7.9a12.5 12.5 0 0 0-5.4 0l-1.5-7.9A20.5 20.5 0 0 1 32 11.5zm12.8 4.6a20.5 20.5 0 0 1 5.6 7.6l-7.5 3.1a12.5 12.5 0 0 0-3.4-4.7l5.3-6zm7.3 14a20.5 20.5 0 0 1-1.7 10.2l-7-4a12.5 12.5 0 0 0 1-5.8l7.7-.4zm-5.1 15.6a20.5 20.5 0 0 1-8.8 6l-2.6-7.6a12.5 12.5 0 0 0 5.1-3.5l6.3 5.1zm-15 6.8a20.5 20.5 0 0 1-10.2-1.8l4-7a12.5 12.5 0 0 0 5.8 1l.4 7.8zm-15.6-5.2a20.5 20.5 0 0 1-6-8.8l7.6-2.6a12.5 12.5 0 0 0 3.5 5.1l-5.1 6.3zm-6.8-15a20.5 20.5 0 0 1 1.8-10.2l7 4a12.5 12.5 0 0 0-1 5.8l-7.8.4zm5.2-15.6a20.5 20.5 0 0 1 8.8-6l2.6 7.6a12.5 12.5 0 0 0-5.1 3.5l-6.3-5.1zM32 24.5a7.5 7.5 0 1 0 0 15 7.5 7.5 0 0 0 0-15z"/>
</svg>`;

export const AUDIO_ON_SVG = `<svg viewBox="0 0 24 24" width="15" height="15" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
  <polygon points="11 5 6 9 2 9 2 15 6 15 11 19 11 5" fill="currentColor" stroke="none"/>
  <path d="M15.5 8.5a5 5 0 0 1 0 7"/>
  <path d="M19 5a9.5 9.5 0 0 1 0 14"/>
</svg>`;

export const AUDIO_OFF_SVG = `<svg viewBox="0 0 24 24" width="15" height="15" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
  <polygon points="11 5 6 9 2 9 2 15 6 15 11 19 11 5" fill="currentColor" stroke="none"/>
  <line x1="22" y1="9" x2="16" y2="15"/>
  <line x1="16" y1="9" x2="22" y2="15"/>
</svg>`;

export const EDGE_ARROW_SVG = `<svg viewBox="0 0 24 24" fill="currentColor" aria-hidden="true">
  <polygon points="12 2 21 20 12 15 3 20"/>
</svg>`;

export const CROSSHAIR_SVG = `<svg viewBox="0 0 64 64" width="64" height="64" fill="none" aria-hidden="true">
  <circle cx="32" cy="32" r="18" stroke="rgba(200,232,255,0.42)" stroke-width="1.2" stroke-dasharray="6 6"/>
  <path d="M32 8v9M32 47v9M8 32h9M47 32h9" stroke="rgba(240,248,255,0.85)" stroke-width="1.6" stroke-linecap="round"/>
  <circle cx="32" cy="32" r="2.2" fill="#facc15"/>
</svg>`;

export const HITMARKER_SVG = `<svg viewBox="0 0 36 36" width="36" height="36" fill="none" stroke="#facc15" stroke-width="2.4" stroke-linecap="round" aria-hidden="true">
  <line x1="5" y1="5" x2="13" y2="13"/>
  <line x1="31" y1="5" x2="23" y2="13"/>
  <line x1="5" y1="31" x2="13" y2="23"/>
  <line x1="31" y1="31" x2="23" y2="23"/>
</svg>`;

export const GAMEPAD_SVG = `<svg viewBox="0 0 24 24" width="15" height="15" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
  <rect x="2" y="6" width="20" height="12" rx="5"/>
  <path d="M6 12h4M8 10v4"/>
  <circle cx="15.5" cy="11" r="0.9" fill="currentColor" stroke="none"/>
  <circle cx="17.8" cy="13" r="0.9" fill="currentColor" stroke="none"/>
</svg>`;

const SHIP_ICONS: Record<string, string> = {
  marlin: `<svg viewBox="0 0 40 40" fill="currentColor" aria-hidden="true">
    <path d="M16 4l-3 11a14 14 0 1 0 14 0L24 4h-2.2l-.8 9.2h-2L18.2 4H16zm14.5 14.5l4.2-2.2 1.3 2.5-3.4 4.2-2.1-4.5zM20 18a4 4 0 1 1 0 8 4 4 0 0 1 0-8z"/>
  </svg>`,
  kestrel: `<svg viewBox="0 0 40 40" fill="currentColor" aria-hidden="true">
    <path d="M19 3h2l1.4 14 13.6 7v3.5l-13.8-3.2L21.5 34h-3l-.7-9.7L4 27.5V24l13.6-7L19 3zM5 17h2v12H5zm28 0h2v12h-2z"/>
  </svg>`,
  dart: `<svg viewBox="0 0 40 40" fill="currentColor" aria-hidden="true">
    <path d="M20 4l13 28-5 2-4-5h-8l-4 5-5-2L20 4zm0 10l-3.5 9h7L20 14z"/>
  </svg>`,
  anvil: `<svg viewBox="0 0 40 40" fill="currentColor" aria-hidden="true">
    <path d="M17 4h6l2 8h-2v6h6v-3h4v20h-4V22h-6v4h-6v-4h-6v13H7V15h4v3h6v-6h-2l2-8z"/>
  </svg>`,
  halberd: `<svg viewBox="0 0 40 40" fill="currentColor" aria-hidden="true">
    <path d="M18.5 4h3v10h13v3.5h-13V35h-3V17.5h-13V14h13V4zm-1.5 28h6v5h-6z"/>
  </svg>`,
  shrike: `<svg viewBox="0 0 40 40" fill="currentColor" aria-hidden="true">
    <path d="M5 7h4v26H5zm26 0h4v26h-4zM9 18h6.2a5.5 5.5 0 0 1 9.6 0H31v4h-6.2a5.5 5.5 0 0 1-9.6 0H9v-4z"/>
  </svg>`,
  talon: `<svg viewBox="0 0 40 40" fill="currentColor" aria-hidden="true">
    <path d="M4 6l7 8v12l-7 8 3-14L4 6zm32 0l-3 14 3 14-7-8V14l7-8zM11 18h4.4a5.2 5.2 0 0 1 9.2 0H29v4h-4.4a5.2 5.2 0 0 1-9.2 0H11v-4z"/>
  </svg>`,
  revenant: `<svg viewBox="0 0 40 40" fill="currentColor" aria-hidden="true">
    <path d="M8 6l4 2-3 12 3 12-4 2-4-14 4-14zm24 0l4 14-4 14-4-2 3-12-3-12 4-2zM11 18h4.5a5.2 5.2 0 0 1 9 0H29v4h-4.5a5.2 5.2 0 0 1-9 0H11v-4z"/>
  </svg>`,
  breaker: `<svg viewBox="0 0 40 40" fill="currentColor" aria-hidden="true">
    <path d="M5 8h3.5l-1.5 12 1.5 12H5L3 20 5 8zm30 0l2 12-2 12h-3.5l1.5-12-1.5-12H35zM13.5 13.5a4.5 4.5 0 0 1 4.5 4.5v4a4.5 4.5 0 0 1-9 0v-4a4.5 4.5 0 0 1 4.5-4.5zm13 0a4.5 4.5 0 0 1 4.5 4.5v4a4.5 4.5 0 0 1-9 0v-4a4.5 4.5 0 0 1 4.5-4.5zM17 18h6v4h-6z"/>
  </svg>`,
  stinger: `<svg viewBox="0 0 40 40" fill="currentColor" aria-hidden="true">
    <path d="M17.5 4h5L25 18l9 2.5v3L25.5 25c-.5 6.8-2.6 11-5.5 11s-5-4.2-5.5-11L6 23.5v-3L15 18l2.5-14zm2.5 8a2.5 2.5 0 1 0 0 5 2.5 2.5 0 0 0 0-5z"/>
  </svg>`,
};

export function getShipIconSvg(shipId: string): string {
  return SHIP_ICONS[shipId] ?? SHIP_ICONS.kestrel;
}
