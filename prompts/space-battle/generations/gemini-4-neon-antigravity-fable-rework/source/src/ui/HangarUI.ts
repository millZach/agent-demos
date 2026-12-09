import { getShipsByFaction } from '../ships/shipCatalog';
import type { Faction, HudSnapshot, ShipId, ShipSpec, UiCallbacks } from '../types';
import {
  AUDIO_OFF_SVG,
  AUDIO_ON_SVG,
  GAMEPAD_SVG,
  getShipIconSvg,
  OBSIDIAN_CREST_SVG,
  AURORA_CREST_SVG,
} from './icons';

const STAT_KEYS: ReadonlyArray<{
  key: keyof ShipSpec['stats'];
  label: string;
}> = [
  { key: 'speed', label: 'SPEED' },
  { key: 'agility', label: 'AGILITY' },
  { key: 'hull', label: 'HULL' },
  { key: 'shields', label: 'SHIELDS' },
  { key: 'firepower', label: 'FIREPOWER' },
];

const SHIP_TAGLINES: Record<ShipId, string> = {
  marlin: 'Manta-winged gunship with heavy cannons.',
  kestrel: 'Swept-wing strike fighter built for seam runs.',
  dart: 'Twin-boom racer around one giant thruster.',
  anvil: 'Armored bomber packed with mag bombs.',
  halberd: 'Box-wing siege craft with heavy cannons.',
  shrike: 'Crescent-winged Obsidian swarm fighter.',
  talon: 'Twin-prong elite quad-cannon hunter.',
  revenant: 'Hoop-winged shielded command fighter.',
  breaker: 'Armoured bomber dropping Mag Bombs.',
  stinger: 'Tail-boom gunboat laying Rift Mines.',
};

/**
 * Clean iconic display names in Hangar (avoids "Shrike/ln" visually misreading as "Shrike/In").
 */
function displayHangarShipName(spec: ShipSpec): string {
  switch (spec.id) {
    case 'shrike':
      return 'Shrike';
    case 'talon':
      return 'Talon';
    case 'breaker':
      return 'Breaker';
    default:
      return spec.name;
  }
}

export class HangarUI {
  public readonly element: HTMLDivElement;
  private readonly callbacks: UiCallbacks;

  private readonly lightBtn: HTMLButtonElement;
  private readonly darkBtn: HTMLButtonElement;
  private readonly lightGpChip: HTMLSpanElement;
  private readonly darkGpChip: HTMLSpanElement;
  private readonly gamepadBadge: HTMLDivElement;
  private readonly gamepadLabel: HTMLSpanElement;
  private readonly muteBtn: HTMLButtonElement;
  private readonly helpBtn: HTMLButtonElement;

  private readonly orbitHintEl: HTMLDivElement;
  private readonly rosterEl: HTMLDivElement;
  private readonly shipCards = new Map<ShipId, HTMLButtonElement>();

  // Spec card cached refs
  private readonly specRoleEl: HTMLSpanElement;
  private readonly specNameEl: HTMLHeadingElement;
  private readonly specSubtitleEl: HTMLDivElement;
  private readonly specDescEl: HTMLDivElement;
  private readonly statFills = new Map<keyof ShipSpec['stats'], HTMLDivElement>();
  private readonly statValues = new Map<keyof ShipSpec['stats'], HTMLSpanElement>();
  private readonly primaryNameEl: HTMLDivElement;
  private readonly primaryDetailEl: HTMLDivElement;
  private readonly secondaryNameEl: HTMLDivElement;
  private readonly secondaryDetailEl: HTMLDivElement;
  private readonly launchBtn: HTMLButtonElement;
  private readonly launchGpChip: HTMLSpanElement;

  // Minimal 4:5 / trailer Hangar showcase badge (shown ONLY when body.capture-hangar-showcase is active)
  private readonly showcaseBadgeEl: HTMLDivElement;
  private readonly showcaseCrestEl: HTMLSpanElement;
  private readonly showcaseFactionEl: HTMLSpanElement;
  private readonly showcaseRoleEl: HTMLSpanElement;
  private readonly showcaseNameEl: HTMLDivElement;
  private readonly showcaseSubEl: HTMLDivElement;

  private lastFaction: Faction | null = null;
  private lastShipId: ShipId | null = null;
  private lastMuted: boolean | null = null;
  private lastGamepadConnected: boolean | null = null;
  private lastGamepadName = '';
  private visible = false;
  private orbitHintTimer: number | null = null;

  constructor(callbacks: UiCallbacks) {
    this.callbacks = callbacks;

    this.element = document.createElement('div');
    this.element.className = 'ui-layer hangar-layer';
    this.element.dataset.uiSection = 'hangar';

    // Subtle dark museum hangar-bay vignette & overhead spotlight cone
    const backdrop = document.createElement('div');
    backdrop.className = 'hangar-museum-backdrop';
    this.element.appendChild(backdrop);

    // Top Header Bar
    const topbar = document.createElement('div');
    topbar.className = 'hangar-topbar';

    const brand = document.createElement('div');
    brand.className = 'sb-panel hangar-brand';
    brand.innerHTML = `
      <span class="fleet-mark" aria-hidden="true"></span>
      <div class="hangar-title-group">
        <span class="hangar-title">SPACE BATTLE</span>
        <span class="hangar-subtitle">Aurora Fleet · Obsidian Armada</span>
      </div>
    `;

    // Faction Switcher Pills
    const switcher = document.createElement('div');
    switcher.className = 'faction-switcher';

    this.lightBtn = document.createElement('button');
    this.lightBtn.type = 'button';
    this.lightBtn.className = 'faction-pill';
    this.lightBtn.dataset.faction = 'light';
    this.lightBtn.innerHTML = `
      ${AURORA_CREST_SVG}
      <div class="faction-pill-text">
        <span class="faction-pill-name">AURORA FLEET <span class="hangar-gp-chip ui-hidden" data-gp="lb">LB</span></span>
        <span class="faction-pill-mission">Destroy the Citadel</span>
      </div>
    `;
    this.lightGpChip = this.lightBtn.querySelector('[data-gp="lb"]') as HTMLSpanElement;
    this.lightBtn.addEventListener('click', () => this.callbacks.onSelectFaction('light'));

    this.darkBtn = document.createElement('button');
    this.darkBtn.type = 'button';
    this.darkBtn.className = 'faction-pill';
    this.darkBtn.dataset.faction = 'dark';
    this.darkBtn.innerHTML = `
      ${OBSIDIAN_CREST_SVG}
      <div class="faction-pill-text">
        <span class="faction-pill-name">OBSIDIAN ARMADA <span class="hangar-gp-chip ui-hidden" data-gp="rb">RB</span></span>
        <span class="faction-pill-mission">Defend the Citadel</span>
      </div>
    `;
    this.darkGpChip = this.darkBtn.querySelector('[data-gp="rb"]') as HTMLSpanElement;
    this.darkBtn.addEventListener('click', () => this.callbacks.onSelectFaction('dark'));

    switcher.append(this.lightBtn, this.darkBtn);

    // Top-Right Quick Controls
    const topActions = document.createElement('div');
    topActions.className = 'hangar-top-actions';

    this.gamepadBadge = document.createElement('div');
    this.gamepadBadge.className = 'gamepad-badge ui-hidden';
    this.gamepadBadge.innerHTML = `<span class="gamepad-dot"></span>${GAMEPAD_SVG}<span>CONTROLLER</span>`;
    this.gamepadLabel = this.gamepadBadge.querySelector('span:last-child') as HTMLSpanElement;

    this.helpBtn = document.createElement('button');
    this.helpBtn.type = 'button';
    this.helpBtn.className = 'sb-btn sb-btn-icon';
    this.helpBtn.innerHTML = `<span class="sb-kbd">H</span> CONTROLS`;
    this.helpBtn.addEventListener('click', () => this.callbacks.onToggleHelp());

    this.muteBtn = document.createElement('button');
    this.muteBtn.type = 'button';
    this.muteBtn.className = 'sb-btn sb-btn-icon';
    this.muteBtn.addEventListener('click', () => this.callbacks.onToggleMute());

    topActions.append(this.gamepadBadge, this.helpBtn, this.muteBtn);
    topbar.append(brand, switcher, topActions);

    // Middle Area — Wide Open Center Turntable, Compact 280px Right Spec Card
    const mid = document.createElement('div');
    mid.className = 'hangar-mid';

    this.orbitHintEl = document.createElement('div');
    this.orbitHintEl.className = 'hangar-orbit-hint';
    this.orbitHintEl.textContent = 'Drag to orbit the model • Scroll to Zoom';

    const specCard = document.createElement('aside');
    specCard.className = 'sb-panel-chamfer hangar-spec-card';

    const specHeader = document.createElement('div');
    specHeader.className = 'spec-header';

    this.specRoleEl = document.createElement('span');
    this.specRoleEl.className = 'spec-role-badge';

    this.specNameEl = document.createElement('h2');
    this.specNameEl.className = 'spec-ship-name';

    this.specSubtitleEl = document.createElement('div');
    this.specSubtitleEl.className = 'spec-ship-subtitle';

    this.specDescEl = document.createElement('div');
    this.specDescEl.className = 'spec-ship-tagline';

    specHeader.append(
      this.specRoleEl,
      this.specNameEl,
      this.specSubtitleEl,
      this.specDescEl
    );

    // 5 Stat Bars
    const statsBox = document.createElement('div');
    statsBox.className = 'spec-stats';

    for (const { key, label } of STAT_KEYS) {
      const row = document.createElement('div');
      row.className = 'stat-row';

      const lbl = document.createElement('span');
      lbl.className = 'stat-label';
      lbl.textContent = label;

      const track = document.createElement('div');
      track.className = 'stat-track';

      const fill = document.createElement('div');
      fill.className = 'stat-fill';
      fill.style.width = '0%';
      track.appendChild(fill);

      const val = document.createElement('span');
      val.className = 'stat-value';
      val.textContent = '0';

      this.statFills.set(key, fill);
      this.statValues.set(key, val);

      row.append(lbl, track, val);
      statsBox.appendChild(row);
    }

    // Weapons Grid
    const weaponsBox = document.createElement('div');
    weaponsBox.className = 'spec-weapons';

    const primaryChip = document.createElement('div');
    primaryChip.className = 'weapon-chip';
    primaryChip.innerHTML = `<span class="weapon-chip-tag">Primary</span>`;
    this.primaryNameEl = document.createElement('div');
    this.primaryNameEl.className = 'weapon-chip-name';
    this.primaryDetailEl = document.createElement('div');
    this.primaryDetailEl.className = 'weapon-chip-detail';
    primaryChip.append(this.primaryNameEl, this.primaryDetailEl);

    const secondaryChip = document.createElement('div');
    secondaryChip.className = 'weapon-chip';
    secondaryChip.innerHTML = `<span class="weapon-chip-tag">Secondary</span>`;
    this.secondaryNameEl = document.createElement('div');
    this.secondaryNameEl.className = 'weapon-chip-name';
    this.secondaryDetailEl = document.createElement('div');
    this.secondaryDetailEl.className = 'weapon-chip-detail';
    secondaryChip.append(this.secondaryNameEl, this.secondaryDetailEl);

    weaponsBox.append(primaryChip, secondaryChip);

    // Launch CTA
    this.launchBtn = document.createElement('button');
    this.launchBtn.type = 'button';
    this.launchBtn.className = 'sb-btn sb-btn-primary hangar-launch-btn';
    this.launchBtn.dataset.action = 'launch-battle';
    this.launchBtn.innerHTML = `LAUNCH INTO BATTLE <span class="hangar-gp-chip ui-hidden" data-gp="a">A</span>`;
    this.launchGpChip = this.launchBtn.querySelector('[data-gp="a"]') as HTMLSpanElement;
    this.launchBtn.addEventListener('click', () => this.callbacks.onLaunchBattle());

    specCard.append(specHeader, statsBox, weaponsBox, this.launchBtn);
    mid.append(this.orbitHintEl, specCard);

    // Bottom 5-Ship Roster Strip (176px cards, no role line -> zero truncation!)
    const rosterWrap = document.createElement('div');
    rosterWrap.className = 'hangar-roster-wrap';

    this.rosterEl = document.createElement('div');
    this.rosterEl.className = 'hangar-roster';
    rosterWrap.appendChild(this.rosterEl);

    // Minimal Hangar showcase ship title badge (hidden unless body.capture-hangar-showcase is set)
    this.showcaseBadgeEl = document.createElement('div');
    this.showcaseBadgeEl.className = 'hangar-showcase-badge';
    this.showcaseBadgeEl.dataset.el = 'showcase-badge';
    this.showcaseBadgeEl.innerHTML = `
      <div class="showcase-accent-bar"></div>
      <div class="showcase-faction-line">
        <span class="showcase-faction-crest" data-el="showcase-crest"></span>
        <span class="showcase-faction-label" data-el="showcase-faction">AURORA FLEET</span>
        <span class="showcase-dot">·</span>
        <span class="showcase-role" data-el="showcase-role">STARFIGHTER</span>
      </div>
      <div class="showcase-ship-name" data-el="showcase-name"></div>
      <div class="showcase-ship-sub" data-el="showcase-sub"></div>
    `;
    this.showcaseCrestEl = this.showcaseBadgeEl.querySelector(
      '[data-el="showcase-crest"]'
    ) as HTMLSpanElement;
    this.showcaseFactionEl = this.showcaseBadgeEl.querySelector(
      '[data-el="showcase-faction"]'
    ) as HTMLSpanElement;
    this.showcaseRoleEl = this.showcaseBadgeEl.querySelector(
      '[data-el="showcase-role"]'
    ) as HTMLSpanElement;
    this.showcaseNameEl = this.showcaseBadgeEl.querySelector(
      '[data-el="showcase-name"]'
    ) as HTMLDivElement;
    this.showcaseSubEl = this.showcaseBadgeEl.querySelector(
      '[data-el="showcase-sub"]'
    ) as HTMLDivElement;

    this.element.append(topbar, mid, rosterWrap, this.showcaseBadgeEl);
  }

  public setVisible(visible: boolean): void {
    this.element.classList.toggle('ui-hidden', !visible);
    if (visible && !this.visible) {
      this.scheduleOrbitHintFade();
    } else if (!visible && this.orbitHintTimer !== null) {
      window.clearTimeout(this.orbitHintTimer);
      this.orbitHintTimer = null;
    }
    this.visible = visible;
  }

  private scheduleOrbitHintFade(): void {
    if (this.orbitHintTimer !== null) {
      window.clearTimeout(this.orbitHintTimer);
    }
    this.orbitHintEl.classList.remove('faded');
    this.orbitHintTimer = window.setTimeout(() => {
      this.orbitHintEl.classList.add('faded');
      this.orbitHintTimer = null;
    }, 4000);
  }

  public update(snapshot: HudSnapshot): void {
    const gpConnected = snapshot.gamepadConnected;
    const gpName = snapshot.gamepadName;

    if (this.lastFaction !== snapshot.faction) {
      this.lastFaction = snapshot.faction;
      this.lightBtn.classList.toggle('active-light', snapshot.faction === 'light');
      this.darkBtn.classList.toggle('active-dark', snapshot.faction === 'dark');
      this.rebuildRoster(snapshot.faction, snapshot.shipId);
    }

    if (this.lastShipId !== snapshot.shipId) {
      this.lastShipId = snapshot.shipId;
      this.updateSelectedShip(snapshot.shipSpec);
    }

    if (this.lastMuted !== snapshot.muted) {
      this.lastMuted = snapshot.muted;
      this.muteBtn.innerHTML = snapshot.muted
        ? `${AUDIO_OFF_SVG} MUTED`
        : `${AUDIO_ON_SVG} SOUND`;
    }

    if (
      this.lastGamepadConnected !== gpConnected ||
      this.lastGamepadName !== gpName
    ) {
      this.lastGamepadConnected = gpConnected;
      this.lastGamepadName = gpName;
      this.updateGamepadPrompts(gpConnected, gpName);
    }
  }

  private rebuildRoster(faction: Faction, selectedId: ShipId): void {
    this.rosterEl.innerHTML = '';
    this.shipCards.clear();

    const ships = getShipsByFaction(faction);
    for (const ship of ships) {
      const btn = document.createElement('button');
      btn.type = 'button';
      btn.className = `ship-card${ship.id === selectedId ? ' selected' : ''}`;
      btn.dataset.shipId = ship.id;
      btn.innerHTML = `
        <span class="ship-card-icon">${getShipIconSvg(ship.id)}</span>
        <span class="ship-card-name"></span>
      `;
      (btn.querySelector('.ship-card-name') as HTMLSpanElement).textContent =
        displayHangarShipName(ship);
      btn.addEventListener('click', () => this.callbacks.onSelectShip(ship.id));
      this.shipCards.set(ship.id, btn);
      this.rosterEl.appendChild(btn);
    }
  }

  private updateSelectedShip(spec: ShipSpec): void {
    for (const [id, card] of this.shipCards.entries()) {
      card.classList.toggle('selected', id === spec.id);
    }

    // Concise 1-line role badge (avoids wrapping "Heavy Gunship / Hero Freighter" onto 2 lines)
    const displayName = displayHangarShipName(spec);
    const shortRole = spec.role.split(' / ')[0];
    this.specRoleEl.textContent = shortRole;
    this.specNameEl.textContent = displayName;
    this.specSubtitleEl.textContent = spec.subtitle;
    this.specDescEl.textContent = SHIP_TAGLINES[spec.id] ?? spec.subtitle;

    // Keep minimal showcase title badge synced for body.capture-hangar-showcase
    this.showcaseCrestEl.innerHTML =
      spec.faction === 'light' ? AURORA_CREST_SVG : OBSIDIAN_CREST_SVG;
    this.showcaseFactionEl.textContent =
      spec.faction === 'light' ? 'AURORA FLEET' : 'OBSIDIAN ARMADA';
    this.showcaseRoleEl.textContent = shortRole;
    this.showcaseNameEl.textContent = displayName;
    this.showcaseSubEl.textContent = spec.subtitle;

    for (const { key } of STAT_KEYS) {
      const val = Math.max(0, Math.min(100, Math.round(spec.stats[key])));
      const fill = this.statFills.get(key);
      const text = this.statValues.get(key);
      if (fill) fill.style.width = `${val}%`;
      if (text) text.textContent = String(val);
    }

    this.primaryNameEl.textContent = spec.primaryWeaponName;
    this.primaryDetailEl.textContent = `${spec.primaryDamage} DMG • ${spec.primaryFireRate.toFixed(1)}/s`;

    this.secondaryNameEl.textContent = spec.secondaryWeaponName;
    this.secondaryDetailEl.textContent = `${spec.secondaryAmmo} Rounds • ${spec.secondaryDamage} DMG`;
  }

  private updateGamepadPrompts(connected: boolean, name: string): void {
    this.gamepadBadge.classList.toggle('ui-hidden', !connected);
    this.lightGpChip.classList.toggle('ui-hidden', !connected);
    this.darkGpChip.classList.toggle('ui-hidden', !connected);
    this.launchGpChip.classList.toggle('ui-hidden', !connected);

    if (connected) {
      const shortName = name
        ? name.replace(/\s*\(.*?\)\s*/g, '').trim().slice(0, 18) || 'CONTROLLER'
        : 'CONTROLLER';
      this.gamepadLabel.textContent = shortName;
      this.gamepadBadge.title = name || 'Gamepad Connected';
      this.orbitHintEl.textContent =
        'Drag / R-Stick Orbit • D-Pad Ships • LB/RB Side • A Launch';
    } else {
      this.orbitHintEl.textContent = 'Drag to orbit the model • Scroll to Zoom';
    }
  }

  public dispose(): void {
    if (this.orbitHintTimer !== null) {
      window.clearTimeout(this.orbitHintTimer);
      this.orbitHintTimer = null;
    }
  }
}
