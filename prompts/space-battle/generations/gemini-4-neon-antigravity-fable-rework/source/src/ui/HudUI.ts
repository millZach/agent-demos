import type {
  FeedMessage,
  HudSnapshot,
  SecondaryWeaponType,
  UiCallbacks,
} from '../types';
import { EDGE_ARROW_SVG, HITMARKER_SVG } from './icons';
import { RadarRenderer } from './RadarRenderer';

const HEAT_RING_R = 19;
const HEAT_RING_CIRC = 2 * Math.PI * HEAT_RING_R;
const THROTTLE_BAR_H = 58;
const MAX_AMMO_PIPS = 12;
const MAX_DMG_ARCS = 6;
const MAX_KILL_FLOATERS = 6;
const COMMS_FADE_MS = 4000;
const SVG_NS = 'http://www.w3.org/2000/svg';

interface ScreenRect {
  left: number;
  right: number;
  top: number;
  bottom: number;
}

function rectsOverlap(a: ScreenRect, b: ScreenRect, pad = 0): boolean {
  return (
    a.left <= b.right + pad &&
    a.right >= b.left - pad &&
    a.top <= b.bottom + pad &&
    a.bottom >= b.top - pad
  );
}

function rectEdgeDistance(a: ScreenRect, b: ScreenRect): number {
  const dx = Math.max(0, b.left - a.right, a.left - b.right);
  const dy = Math.max(0, b.top - a.bottom, a.top - b.bottom);
  return Math.hypot(dx, dy);
}

function clamp(v: number, min: number, max: number): number {
  return Math.max(min, Math.min(max, v));
}

function createSvgEl<K extends keyof SVGElementTagNameMap>(
  tag: K,
  attrs?: Record<string, string>
): SVGElementTagNameMap[K] {
  const el = document.createElementNS(SVG_NS, tag);
  if (attrs) {
    for (const [k, v] of Object.entries(attrs)) {
      el.setAttribute(k, v);
    }
  }
  return el;
}

/**
 * Circular SVG arc path where 0 deg = right (+X), +90 deg = down (+Y), 180 deg = left (-X).
 */
function describeArc(
  cx: number,
  cy: number,
  r: number,
  startDeg: number,
  endDeg: number
): string {
  const sRad = (startDeg * Math.PI) / 180;
  const eRad = (endDeg * Math.PI) / 180;
  const x1 = cx + r * Math.cos(sRad);
  const y1 = cy + r * Math.sin(sRad);
  const x2 = cx + r * Math.cos(eRad);
  const y2 = cy + r * Math.sin(eRad);
  const delta = endDeg - startDeg;
  const largeArc = Math.abs(delta) > 180 ? 1 : 0;
  const sweep = delta >= 0 ? 1 : 0;
  return `M ${x1.toFixed(1)} ${y1.toFixed(1)} A ${r} ${r} 0 ${largeArc} ${sweep} ${x2.toFixed(1)} ${y2.toFixed(1)}`;
}

/**
 * Strips trailing ship-type parentheses so target brackets show ONLY the crisp callsign
 * (e.g., "Scimitar 2 (Shrike/sa Bomber)" -> "SCIMITAR 2").
 */
function formatTargetCallsign(raw: string, invulnerable?: boolean): string {
  const callsign = raw.replace(/\s*\([^)]*\)\s*$/, '').trim().toUpperCase();
  return invulnerable ? `${callsign} · SHIELDED` : callsign;
}

function formatSecondaryHintName(type: SecondaryWeaponType): string {
  switch (type) {
    case 'lance_torpedo':
      return 'Lance Torpedo';
    case 'hornet_missile':
      return 'Hornet Missile';
    case 'mag_bomb':
      return 'Mag Bomb';
    case 'rift_mine':
      return 'Rift Mine';
  }
}

function toSentenceCaseComms(raw: string): string {
  const trimmed = raw.trim();
  if (!trimmed) return '';
  // Remove redundant parenthetical ship types & accidental doubled callsigns
  let cleaned = trimmed
    .replace(/\b([A-Za-z]+\s+\d+)\s+\1\b/gi, '$1')
    .replace(/\s{2,}/g, ' ')
    .trim();

  const upperCount = (cleaned.match(/[A-Z]/g) || []).length;
  const lowerCount = (cleaned.match(/[a-z]/g) || []).length;
  let out = cleaned;
  if (upperCount > 6 && lowerCount < 4) {
    out = cleaned
      .toLowerCase()
      .replace(/(^|[.!?:—–]\s+)([a-z])/g, (m) => m.toUpperCase())
      .replace(/\bcitadel\b/gi, 'Citadel')
      .replace(/\baurora\b/gi, 'Aurora')
      .replace(/\bobsidian\b/gi, 'Obsidian')
      .replace(/\bkestrel\b/gi, 'Kestrel')
      .replace(/\bmarlin\b/gi, 'Marlin')
      .replace(/\bdart\b/gi, 'Dart')
      .replace(/\banvil\b/gi, 'Anvil')
      .replace(/\bhalberd\b/gi, 'Halberd')
      .replace(/\bshrike\b/gi, 'Shrike')
      .replace(/\btalon\b/gi, 'Talon')
      .replace(/\brevenant\b/gi, 'Revenant')
      .replace(/\bbreaker\b/gi, 'Breaker')
      .replace(/\bstinger\b/gi, 'Stinger')
      .replace(/\barmada\b/gi, 'Armada')
      .replace(/\bfrigate\b/gi, 'Frigate')
      .replace(/\bcarrier\b/gi, 'Carrier')
      .replace(/\bdreadnoughts\b/gi, 'Dreadnoughts')
      .replace(/\bdreadnought\b/gi, 'Dreadnought')
      .replace(/\breactor core\b/gi, 'Reactor Core')
      .replace(/\bshield towers\b/gi, 'Shield Towers')
      .replace(/\bshield tower\b/gi, 'Shield Tower')
      .replace(/\bdefense towers\b/gi, 'Defense Towers')
      .replace(/\bdefense tower\b/gi, 'Defense Tower');
  }
  return out.replace(/!+$/, '.');
}

export class HudUI {
  public readonly element: HTMLDivElement;

  private readonly damageFlashEl: HTMLDivElement;

  // Fullscreen SVG Diegetic Reticle Elements
  private readonly reticleSvg: SVGSVGElement;
  private readonly mouseGroup: SVGGElement;
  private readonly flightRingEl: SVGCircleElement;
  private readonly deadzoneRingEl: SVGCircleElement;
  private readonly cursorTetherEl: SVGLineElement;
  private readonly cursorRingEl: SVGCircleElement;

  // Shot-point hierarchy (#53 U1 + #128 P1 high-contrast center crosshair backing):
  // - Primary Crosshair (brightest): where bolts go (reticleX/Y) with crisp dark outline backing
  // - Boresight Pip: faint 4px dot (hidden when < 8px from crosshair)
  // - Virtual Cursor: hollow 6px ring
  private readonly boresightDotEl: SVGCircleElement;
  private readonly crosshairGroup: SVGGElement;
  private readonly crosshairTicksEl: SVGPathElement;
  private readonly crosshairDotEl: SVGCircleElement;
  private readonly heatTrackEl: SVGCircleElement;
  private readonly heatFillEl: SVGCircleElement;

  private readonly shieldArcGroup: SVGGElement;
  private readonly shieldTrackEl: SVGPathElement;
  private readonly shieldFillEl: SVGPathElement;
  private readonly hullArcGroup: SVGGElement;
  private readonly hullTrackEl: SVGPathElement;
  private readonly hullFillEl: SVGPathElement;

  private readonly flightBarsGroup: SVGGElement;
  private readonly throttleTrackEl: SVGRectElement;
  private readonly throttleFillEl: SVGRectElement;
  private readonly sweetTickLowEl: SVGLineElement;
  private readonly sweetTickHighEl: SVGLineElement;
  private readonly boostTrackEl: SVGRectElement;
  private readonly boostFillEl: SVGRectElement;

  private readonly ammoGroup: SVGGElement;
  private readonly ammoBackingEl: SVGRectElement;
  private readonly ammoPips: SVGRectElement[] = [];
  private readonly ammoCooldownBarEl: SVGRectElement;

  private readonly dmgArcs: SVGPathElement[] = [];
  private readonly tailArcEl: SVGPathElement;
  private readonly tailChevronEl: SVGPolygonElement;
  private readonly tailAlertEl: HTMLDivElement;
  private readonly targetLeaderBackingEl: SVGLineElement;
  private readonly targetLeaderLineEl: SVGLineElement;
  private readonly targetLeaderDotEl: SVGCircleElement;

  // Hitmarker & Kill Floaters
  private readonly hitmarkerEl: HTMLDivElement;
  private readonly killFloaterEls: HTMLDivElement[] = [];

  // Target Bracket (with integrated scaled lock frame & per-corner lead suppression), Lead Pip & Ring Edge Arrows
  private readonly targetBracketEl: HTMLDivElement;
  private readonly bracketCorners: HTMLSpanElement[] = [];
  private readonly bracketLockFrameEl: HTMLDivElement;
  private readonly bracketLockTicks: HTMLSpanElement[] = [];
  private readonly targetMetaEl: HTMLDivElement;
  private readonly targetNameEl: HTMLSpanElement;
  private readonly targetHpFillEl: HTMLDivElement;
  private readonly targetDistEl: HTMLSpanElement;
  private readonly leadPipEl: HTMLDivElement;
  private readonly targetEdgeArrowEl: HTMLDivElement;
  private activeTargetLabelRect: ScreenRect | null = null;
  private activeBracketRect: ScreenRect | null = null;
  private activeAmmoPillRect: ScreenRect | null = null;
  private activeTailArcRect: ScreenRect | null = null;
  private activeTailPillRect: ScreenRect | null = null;
  private readonly objMarkerEl: HTMLDivElement;
  private readonly objMarkerLabelEl: HTMLSpanElement;
  private readonly objEdgeArrowEl: HTMLDivElement;

  // Unboxed Top-Center Mission Line + 1px Citadel Integrity Hairline + Active Core Instruction
  private readonly objTitleEl: HTMLSpanElement;
  private readonly objStatusEl: HTMLSpanElement;
  private readonly dsFillEl: HTMLDivElement;
  private readonly coreInstructionEl: HTMLDivElement;

  // Unboxed 1-Line Comms Feed (Top-Left, fades after 4s)
  private readonly commsEl: HTMLDivElement;

  // Bottom-Left Compact 112px Radar (hidden in cockpit view)
  private readonly radarWrapEl: HTMLDivElement;
  private readonly radar: RadarRenderer;

  // First-launch-only 4s Hint Chip & Respawn Banner
  private readonly launchHintEl: HTMLDivElement;
  private readonly respawnBannerEl: HTMLDivElement;
  private readonly respawnTimerEl: HTMLDivElement;

  // Dynamic brightness trackers for diegetic arcs
  private prevShields = -1;
  private prevHull = -1;
  private prevThrottle = -1;
  private shieldHighlightUntil = 0;
  private hullHighlightUntil = 0;
  private throttleHighlightUntil = 0;

  // First-launch-only hint tracking (#52 #9)
  private launchHintStarted = false;
  private launchHintConsumed = false;

  // Comms fade tracking
  private lastCommsId = -1;
  private commsShownAt = 0;
  private lastNodesKey = '';
  private lastViewportKey = '';

  constructor(_callbacks: UiCallbacks) {
    this.element = document.createElement('div');
    this.element.className = 'ui-layer hud-layer ui-hidden';
    this.element.dataset.uiSection = 'hud';

    this.damageFlashEl = document.createElement('div');
    this.damageFlashEl.className = 'hud-damage-flash';

    // ------------------------------------------------------------------
    // FULLSCREEN DIEGETIC SVG RETICLE LAYER
    // ------------------------------------------------------------------
    this.reticleSvg = createSvgEl('svg', { class: 'hud-reticle-svg' });

    // 1) Mouse Flight Ring + Hollow 6px Virtual Cursor Ring (#53 U1)
    this.mouseGroup = createSvgEl('g');
    this.flightRingEl = createSvgEl('circle', {
      fill: 'none',
      'stroke-width': '1',
      opacity: '0.12',
    });
    this.deadzoneRingEl = createSvgEl('circle', {
      fill: 'none',
      'stroke-width': '1',
      opacity: '0.1',
    });
    this.cursorTetherEl = createSvgEl('line', {
      'stroke-width': '1',
      opacity: '0.12',
    });
    this.cursorRingEl = createSvgEl('circle', {
      r: '3',
      fill: 'none',
      'stroke-width': '1.35',
      opacity: '0.68',
    });
    this.mouseGroup.append(
      this.flightRingEl,
      this.deadzoneRingEl,
      this.cursorTetherEl,
      this.cursorRingEl
    );

    // 2) Faint 4px Boresight Dot (hidden when within 8px of shot crosshair)
    this.boresightDotEl = createSvgEl('circle', {
      r: '2',
      opacity: '0.36',
      display: 'none',
    });

    // 3) Brightest Shot-Point Crosshair + Crisp Dark Outline Backing + Blaster Heat Ring (#128 P1)
    this.crosshairGroup = createSvgEl('g');
    this.heatTrackEl = createSvgEl('circle', {
      cx: '0',
      cy: '0',
      r: String(HEAT_RING_R),
      fill: 'none',
      'stroke-width': '1.6',
      opacity: '0',
    });
    this.heatFillEl = createSvgEl('circle', {
      cx: '0',
      cy: '0',
      r: String(HEAT_RING_R),
      fill: 'none',
      'stroke-width': '2',
      'stroke-linecap': 'round',
      'stroke-dasharray': HEAT_RING_CIRC.toFixed(2),
      'stroke-dashoffset': HEAT_RING_CIRC.toFixed(2),
      transform: 'rotate(-90)',
      opacity: '0',
    });
    const crosshairBackingTicks = createSvgEl('path', {
      d: 'M 0 -11 L 0 -5 M 0 5 L 0 11 M -11 0 L -5 0 M 5 0 L 11 0',
      fill: 'none',
      stroke: '#04070d',
      'stroke-width': '3.8',
      'stroke-linecap': 'round',
      opacity: '0.92',
    });
    const crosshairBackingDot = createSvgEl('circle', {
      cx: '0',
      cy: '0',
      r: '3.0',
      fill: '#04070d',
      opacity: '0.92',
    });
    this.crosshairTicksEl = createSvgEl('path', {
      d: 'M 0 -11 L 0 -5 M 0 5 L 0 11 M -11 0 L -5 0 M 5 0 L 11 0',
      fill: 'none',
      'stroke-width': '1.8',
      'stroke-linecap': 'round',
      opacity: '0.98',
    });
    this.crosshairDotEl = createSvgEl('circle', {
      cx: '0',
      cy: '0',
      r: '1.9',
      opacity: '1',
    });
    this.crosshairGroup.append(
      this.heatTrackEl,
      this.heatFillEl,
      crosshairBackingTicks,
      crosshairBackingDot,
      this.crosshairTicksEl,
      this.crosshairDotEl
    );

    // 4) Left Shield & Hull Thin 2px Arcs (~120px radius, 40% idle opacity)
    this.shieldArcGroup = createSvgEl('g', { opacity: '0.4' });
    this.shieldTrackEl = createSvgEl('path', {
      fill: 'none',
      'stroke-width': '2',
      opacity: '0.24',
    });
    this.shieldFillEl = createSvgEl('path', {
      fill: 'none',
      'stroke-width': '2',
      'stroke-linecap': 'round',
    });
    this.shieldArcGroup.append(this.shieldTrackEl, this.shieldFillEl);

    this.hullArcGroup = createSvgEl('g', { opacity: '0.4' });
    this.hullTrackEl = createSvgEl('path', {
      fill: 'none',
      'stroke-width': '2',
      opacity: '0.24',
    });
    this.hullFillEl = createSvgEl('path', {
      fill: 'none',
      'stroke-width': '2',
      'stroke-linecap': 'round',
    });
    this.hullArcGroup.append(this.hullTrackEl, this.hullFillEl);

    // 5) Right Compact ~58px Vertical Throttle & Boost Bars (0.35 idle opacity, #52 #8)
    this.flightBarsGroup = createSvgEl('g', { opacity: '0.35' });
    this.throttleTrackEl = createSvgEl('rect', {
      width: '3',
      height: String(THROTTLE_BAR_H),
      rx: '1.5',
      opacity: '0.22',
    });
    this.throttleFillEl = createSvgEl('rect', { width: '3', height: '0', rx: '1.5' });
    this.sweetTickLowEl = createSvgEl('line', { 'stroke-width': '1', opacity: '0.45' });
    this.sweetTickHighEl = createSvgEl('line', { 'stroke-width': '1', opacity: '0.45' });
    this.boostTrackEl = createSvgEl('rect', {
      width: '2',
      height: String(THROTTLE_BAR_H),
      rx: '1',
      opacity: '0.18',
    });
    this.boostFillEl = createSvgEl('rect', { width: '2', height: '0', rx: '1' });
    this.flightBarsGroup.append(
      this.throttleTrackEl,
      this.throttleFillEl,
      this.sweetTickLowEl,
      this.sweetTickHighEl,
      this.boostTrackEl,
      this.boostFillEl
    );

    // 6) Secondary Ordnance Ammo Pips under Shot Crosshair (sleek dark pill backing for crisp legibility over bright reactor/hulls!)
    this.ammoGroup = createSvgEl('g', { class: 'hud-ordnance' });
    this.ammoBackingEl = createSvgEl('rect', {
      class: 'hud-ordnance-backing',
      fill: 'rgba(4, 7, 13, 0.78)',
      stroke: 'rgba(235, 208, 140, 0.24)',
      'stroke-width': '0.75',
      rx: '4',
      display: 'none',
    });
    this.ammoGroup.appendChild(this.ammoBackingEl);
    for (let i = 0; i < MAX_AMMO_PIPS; i++) {
      const pip = createSvgEl('rect', {
        width: '5.5',
        height: '3',
        rx: '1',
        opacity: '0',
      });
      this.ammoPips.push(pip);
      this.ammoGroup.appendChild(pip);
    }
    this.ammoCooldownBarEl = createSvgEl('rect', {
      height: '1.6',
      rx: '0.8',
      opacity: '0',
    });
    this.ammoGroup.appendChild(this.ammoCooldownBarEl);

    // 7) Pooled Directional Damage Red Arcs (r = 94px)
    const dmgGroup = createSvgEl('g');
    for (let i = 0; i < MAX_DMG_ARCS; i++) {
      const arc = createSvgEl('path', {
        fill: 'none',
        'stroke-width': '3',
        'stroke-linecap': 'round',
        opacity: '0',
      });
      this.dmgArcs.push(arc);
      dmgGroup.appendChild(arc);
    }

    // 8) "ON YOUR TAIL" Pulsing Arc & Directional Chevron on the 94px ring (#53 U2)
    this.tailArcEl = createSvgEl('path', {
      fill: 'none',
      stroke: '#ff4558',
      'stroke-width': '3.2',
      'stroke-linecap': 'round',
      opacity: '0',
    });
    this.tailChevronEl = createSvgEl('polygon', {
      points: '0,-7 6,5 0,2 -6,5',
      fill: '#ff4558',
      opacity: '0',
    });

    // Crisp 1.5px SVG leader + bracket anchor dot connecting nudged .target-meta labels (>10px from bracket edge)
    this.targetLeaderBackingEl = createSvgEl('line', {
      stroke: '#04070d',
      'stroke-width': '3',
      'stroke-linecap': 'round',
      opacity: '0.78',
      display: 'none',
    });
    this.targetLeaderLineEl = createSvgEl('line', {
      class: 'hud-target-leader',
      'stroke-width': '1.5',
      'stroke-linecap': 'round',
      opacity: '0.92',
      display: 'none',
    });
    this.targetLeaderDotEl = createSvgEl('circle', {
      class: 'hud-target-leader-dot',
      r: '2.4',
      stroke: '#04070d',
      'stroke-width': '1.1',
      opacity: '0.96',
      display: 'none',
    });

    this.reticleSvg.append(
      this.mouseGroup,
      this.shieldArcGroup,
      this.hullArcGroup,
      this.flightBarsGroup,
      this.ammoGroup,
      dmgGroup,
      this.tailArcEl,
      this.tailChevronEl,
      this.targetLeaderBackingEl,
      this.targetLeaderLineEl,
      this.targetLeaderDotEl,
      this.boresightDotEl,
      this.crosshairGroup
    );

    // Hit / Kill X Marker
    this.hitmarkerEl = document.createElement('div');
    this.hitmarkerEl.className = 'hud-hitmarker';
    this.hitmarkerEl.innerHTML = HITMARKER_SVG;

    // "ON YOUR TAIL" directional micro-tag (anchored dynamically beside chevron)
    this.tailAlertEl = document.createElement('div');
    this.tailAlertEl.className = 'hud-tail-alert ui-hidden';
    this.tailAlertEl.textContent = 'ON YOUR TAIL';

    // Kill Floaters pool ("+125")
    for (let i = 0; i < MAX_KILL_FLOATERS; i++) {
      const el = document.createElement('div');
      el.className = 'hud-kill-floater';
      this.killFloaterEls.push(el);
    }

    // Dynamically Scaled Target Bracket with Integrated Lock State (NO center diamond over target!)
    this.targetBracketEl = document.createElement('div');
    this.targetBracketEl.className = 'hud-target-bracket';
    this.targetBracketEl.innerHTML = `
      <span class="bracket-corner tl"></span>
      <span class="bracket-corner tr"></span>
      <span class="bracket-corner bl"></span>
      <span class="bracket-corner br"></span>
      <div class="bracket-lock-frame">
        <span class="bracket-lock-tick tl"></span>
        <span class="bracket-lock-tick tr"></span>
        <span class="bracket-lock-tick bl"></span>
        <span class="bracket-lock-tick br"></span>
      </div>
      <div class="target-meta">
        <span class="target-name"></span>
        <div class="target-hp-bar"><div class="target-hp-fill"></div></div>
        <span class="target-dist"></span>
      </div>
    `;
    this.bracketCorners.push(
      this.targetBracketEl.querySelector('.bracket-corner.tl') as HTMLSpanElement,
      this.targetBracketEl.querySelector('.bracket-corner.tr') as HTMLSpanElement,
      this.targetBracketEl.querySelector('.bracket-corner.bl') as HTMLSpanElement,
      this.targetBracketEl.querySelector('.bracket-corner.br') as HTMLSpanElement
    );
    this.bracketLockFrameEl = this.targetBracketEl.querySelector(
      '.bracket-lock-frame'
    ) as HTMLDivElement;
    this.bracketLockTicks.push(
      this.targetBracketEl.querySelector('.bracket-lock-tick.tl') as HTMLSpanElement,
      this.targetBracketEl.querySelector('.bracket-lock-tick.tr') as HTMLSpanElement,
      this.targetBracketEl.querySelector('.bracket-lock-tick.bl') as HTMLSpanElement,
      this.targetBracketEl.querySelector('.bracket-lock-tick.br') as HTMLSpanElement
    );
    this.targetMetaEl = this.targetBracketEl.querySelector('.target-meta') as HTMLDivElement;
    this.targetNameEl = this.targetBracketEl.querySelector('.target-name') as HTMLSpanElement;
    this.targetHpFillEl = this.targetBracketEl.querySelector('.target-hp-fill') as HTMLDivElement;
    this.targetDistEl = this.targetBracketEl.querySelector('.target-dist') as HTMLSpanElement;

    // Minimal Lead Pip (NO dashed line!)
    this.leadPipEl = document.createElement('div');
    this.leadPipEl.className = 'hud-lead-pip';

    // Ring Edge Arrows (180px radius around reticle)
    this.targetEdgeArrowEl = document.createElement('div');
    this.targetEdgeArrowEl.className = 'hud-edge-arrow arrow-target';
    this.targetEdgeArrowEl.innerHTML = EDGE_ARROW_SVG;

    this.objEdgeArrowEl = document.createElement('div');
    this.objEdgeArrowEl.className = 'hud-edge-arrow arrow-objective';
    this.objEdgeArrowEl.innerHTML = EDGE_ARROW_SVG;

    // On-Screen Objective Marker
    this.objMarkerEl = document.createElement('div');
    this.objMarkerEl.className = 'hud-obj-marker';
    this.objMarkerEl.innerHTML = `
      <div class="obj-diamond-icon"></div>
      <span class="obj-marker-label"></span>
    `;
    this.objMarkerLabelEl = this.objMarkerEl.querySelector('.obj-marker-label') as HTMLSpanElement;

    // Top-Center Unboxed Single-Line Mission Tracker + 1px Citadel Integrity Line + Active Core Instruction
    const topMinimal = document.createElement('div');
    topMinimal.className = 'hud-top-minimal';
    topMinimal.innerHTML = `
      <div class="hud-obj-line">
        <span data-el="obj-title">DESTROY THE CITADEL</span>
        <span data-el="obj-status"></span>
      </div>
      <div class="hud-ds-hairline"><div class="hud-ds-hairline-fill" data-el="ds-fill" style="width:100%"></div></div>
      <div class="hud-core-instruction ui-hidden" data-el="core-instruction">FLY INTO THE SEAM (&lt;420M) · FIRE TORPEDOES INTO REACTOR CORE</div>
    `;
    this.objTitleEl = topMinimal.querySelector('[data-el="obj-title"]') as HTMLSpanElement;
    this.objStatusEl = topMinimal.querySelector('[data-el="obj-status"]') as HTMLSpanElement;
    this.dsFillEl = topMinimal.querySelector('[data-el="ds-fill"]') as HTMLDivElement;
    this.coreInstructionEl = topMinimal.querySelector(
      '[data-el="core-instruction"]'
    ) as HTMLDivElement;

    // Top-Left Unboxed 1-Line Comms Feed (fades after 4s)
    this.commsEl = document.createElement('div');
    this.commsEl.className = 'hud-comms-line ui-hidden';

    // Bottom-Left Compact 112px Radar (hidden in cockpit view)
    this.radarWrapEl = document.createElement('div');
    this.radarWrapEl.className = 'hud-radar-corner';
    const radarCanvas = document.createElement('canvas');
    radarCanvas.className = 'radar-canvas';
    this.radarWrapEl.appendChild(radarCanvas);
    this.radar = new RadarRenderer(radarCanvas);

    // First-Launch-Only 4s Hint Chip
    this.launchHintEl = document.createElement('div');
    this.launchHintEl.className = 'hud-launch-hint ui-hidden';

    // Respawn Banner (unboxed)
    this.respawnBannerEl = document.createElement('div');
    this.respawnBannerEl.className = 'hud-respawn-banner ui-hidden';
    this.respawnBannerEl.innerHTML = `
      <div class="hud-respawn-title">SHIP DESTROYED</div>
      <div class="hud-respawn-sub" data-el="respawn-timer">Redeploying...</div>
    `;
    this.respawnTimerEl = this.respawnBannerEl.querySelector(
      '[data-el="respawn-timer"]'
    ) as HTMLDivElement;

    this.element.append(
      this.damageFlashEl,
      this.reticleSvg,
      this.hitmarkerEl,
      this.tailAlertEl,
      ...this.killFloaterEls,
      this.targetBracketEl,
      this.leadPipEl,
      this.targetEdgeArrowEl,
      this.objMarkerEl,
      this.objEdgeArrowEl,
      topMinimal,
      this.commsEl,
      this.radarWrapEl,
      this.launchHintEl,
      this.respawnBannerEl
    );
  }

  public setVisible(visible: boolean): void {
    this.element.classList.toggle('ui-hidden', !visible);
    // Once the player leaves their first battle (returns to hangar), mark the first-launch hint consumed
    if (!visible && this.launchHintStarted) {
      this.launchHintConsumed = true;
    }
  }

  public update(snapshot: HudSnapshot): void {
    const now = performance.now();
    const vw = window.innerWidth || 1280;
    const vh = window.innerHeight || 720;
    const cx = vw * 0.5;
    const cy = vh * 0.5;

    // Strict 3-color HUD palette
    const hudInk = snapshot.faction === 'light' ? '#ebd08c' : '#f29aa2';
    const enemyRed = '#ff4558';
    const objAmber = '#f5b841';

    this.syncStaticSvgGeometry(vw, vh, cx, cy, hudInk);

    // Soft screen-edge damage vignette
    if (snapshot.damageFlash > 0.01) {
      this.damageFlashEl.classList.remove('shield-hit');
      this.damageFlashEl.style.opacity = clamp(snapshot.damageFlash, 0, 1).toFixed(2);
    } else if (snapshot.shieldHitFlash > 0.01) {
      this.damageFlashEl.classList.add('shield-hit');
      this.damageFlashEl.style.opacity = clamp(snapshot.shieldHitFlash, 0, 1).toFixed(2);
    } else {
      this.damageFlashEl.style.opacity = '0';
    }

    // ------------------------------------------------------------------
    // 1) FLIGHT RING + HOLLOW 6px VIRTUAL CURSOR RING (#53 U1)
    // ------------------------------------------------------------------
    const showMouseRing = !snapshot.usingGamepad && snapshot.phase === 'playing';
    this.mouseGroup.setAttribute('display', showMouseRing ? 'inline' : 'none');
    if (showMouseRing) {
      const ringR =
        snapshot.flightRingRadius > 10
          ? snapshot.flightRingRadius
          : Math.round(vh * 0.22);
      const dzR = Math.max(8, ringR * 0.1);
      const vx = snapshot.virtualCursorX * vw;
      const vy = snapshot.virtualCursorY * vh;

      this.flightRingEl.setAttribute('cx', cx.toFixed(1));
      this.flightRingEl.setAttribute('cy', cy.toFixed(1));
      this.flightRingEl.setAttribute('r', ringR.toFixed(1));
      this.flightRingEl.setAttribute('stroke', hudInk);

      this.deadzoneRingEl.setAttribute('cx', cx.toFixed(1));
      this.deadzoneRingEl.setAttribute('cy', cy.toFixed(1));
      this.deadzoneRingEl.setAttribute('r', dzR.toFixed(1));
      this.deadzoneRingEl.setAttribute('stroke', hudInk);

      const offsetDist = Math.hypot(vx - cx, vy - cy);
      if (offsetDist > dzR * 0.9) {
        this.cursorTetherEl.setAttribute('display', 'inline');
        this.cursorTetherEl.setAttribute('x1', cx.toFixed(1));
        this.cursorTetherEl.setAttribute('y1', cy.toFixed(1));
        this.cursorTetherEl.setAttribute('x2', vx.toFixed(1));
        this.cursorTetherEl.setAttribute('y2', vy.toFixed(1));
        this.cursorTetherEl.setAttribute('stroke', hudInk);
      } else {
        this.cursorTetherEl.setAttribute('display', 'none');
      }

      this.cursorRingEl.setAttribute('cx', vx.toFixed(1));
      this.cursorRingEl.setAttribute('cy', vy.toFixed(1));
      this.cursorRingEl.setAttribute('stroke', hudInk);
    }

    // ------------------------------------------------------------------
    // 2) UNMISTAKABLE SHOT POINT CROSSHAIR + FAINT BORESIGHT DOT (#53 U1)
    // ------------------------------------------------------------------
    const rx = snapshot.reticleX * vw;
    const ry = snapshot.reticleY * vh;
    const bx = snapshot.boresightX * vw;
    const by = snapshot.boresightY * vh;

    // Brightest marker = Crosshair (where bolts go!) with crisp dark backing stroke (#128 P1)
    this.crosshairGroup.setAttribute(
      'transform',
      `translate(${rx.toFixed(1)}, ${ry.toFixed(1)})`
    );
    this.crosshairTicksEl.setAttribute('stroke', hudInk);
    this.crosshairDotEl.setAttribute('fill', '#ffffff');

    // Faint 4px boresight dot — hidden when within 8px of the shot crosshair!
    if (Math.hypot(bx - rx, by - ry) >= 8) {
      this.boresightDotEl.setAttribute('display', 'inline');
      this.boresightDotEl.setAttribute('cx', bx.toFixed(1));
      this.boresightDotEl.setAttribute('cy', by.toFixed(1));
      this.boresightDotEl.setAttribute('fill', hudInk);
    } else {
      this.boresightDotEl.setAttribute('display', 'none');
    }

    // Blaster heat fills the crosshair ring
    const heat = clamp(snapshot.weaponHeat, 0, 1);
    if (heat > 0.02 || snapshot.weaponOverheated) {
      this.heatTrackEl.setAttribute('stroke', hudInk);
      this.heatTrackEl.setAttribute('opacity', '0.2');
      this.heatFillEl.setAttribute(
        'stroke',
        snapshot.weaponOverheated || heat > 0.8 ? enemyRed : objAmber
      );
      this.heatFillEl.setAttribute(
        'stroke-dashoffset',
        (HEAT_RING_CIRC * (1 - heat)).toFixed(2)
      );
      this.heatFillEl.setAttribute('opacity', snapshot.weaponOverheated ? '0.96' : '0.84');
    } else {
      this.heatTrackEl.setAttribute('opacity', '0');
      this.heatFillEl.setAttribute('opacity', '0');
    }

    // Hit / Kill X marker on shot crosshair
    const showKill = snapshot.killMarkerFlash > 0.02;
    const showHit = showKill || snapshot.hitMarkerFlash > 0.02;
    this.hitmarkerEl.classList.toggle('show', showHit);
    this.hitmarkerEl.classList.toggle('kill', showKill);
    if (showHit) {
      this.hitmarkerEl.style.left = `${rx.toFixed(1)}px`;
      this.hitmarkerEl.style.top = `${ry.toFixed(1)}px`;
      const svg = this.hitmarkerEl.firstElementChild as SVGElement | null;
      if (svg) {
        svg.setAttribute('stroke', showKill ? enemyRed : objAmber);
      }
    }

    // Precompute active on-screen target bracket rect & painted corner strokes so HUD gauges auto-fade cleanly (#104 P1, #190 P1)
    const ltNow = snapshot.lockedTarget;
    let activeBracketStrokes: ScreenRect[] | null = null;
    if (ltNow && ltNow.onScreen && ltNow.inFront) {
      const bSize = clamp((ltNow.projectedRadiusPx || 16) * 2.4, 28, 160);
      const halfB = bSize * 0.5;
      const halfBPad = halfB + 8;
      const bTx = ltNow.screenX * vw;
      const bTy = ltNow.screenY * vh;
      this.activeBracketRect = {
        left: bTx - halfBPad,
        right: bTx + halfBPad,
        top: bTy - halfBPad,
        bottom: bTy + halfBPad,
      };
      // Exact 8 painted corner L-strokes (0.5px tolerance — NEVER false-dim on hollow interior or adjacent clear gaps!) (#202 P0)
      const arm = clamp(bSize * 0.2, 7, 16);
      const bw = ltNow.locked ? 2.2 : 1.6;
      const st = 0.5;
      const bL = bTx - halfB;
      const bR = bTx + halfB;
      const bT = bTy - halfB;
      const bB = bTy + halfB;
      activeBracketStrokes = [
        { left: bL - st, right: bL + arm + st, top: bT - st, bottom: bT + bw + st },
        { left: bL - st, right: bL + bw + st, top: bT - st, bottom: bT + arm + st },
        { left: bR - arm - st, right: bR + st, top: bT - st, bottom: bT + bw + st },
        { left: bR - bw - st, right: bR + st, top: bT - st, bottom: bT + arm + st },
        { left: bL - st, right: bL + arm + st, top: bB - bw - st, bottom: bB + st },
        { left: bL - st, right: bL + bw + st, top: bB - arm - st, bottom: bB + st },
        { left: bR - arm - st, right: bR + st, top: bB - bw - st, bottom: bB + st },
        { left: bR - bw - st, right: bR + st, top: bB - arm - st, bottom: bB + st },
      ];
    } else {
      this.activeBracketRect = null;
    }

    const leftGaugeRect: ScreenRect = {
      left: cx - 128,
      right: cx - 102,
      top: cy - 72,
      bottom: cy + 72,
    };
    const rightThrottleRect: ScreenRect = {
      left: cx + 118,
      right: cx + 140,
      top: cy - THROTTLE_BAR_H * 0.5 - 6,
      bottom: cy + THROTTLE_BAR_H * 0.5 + 6,
    };

    const maxPipsForRect = Math.min(MAX_AMMO_PIPS, Math.max(0, snapshot.secondaryMaxAmmo));
    const ammoStripHalfW =
      maxPipsForRect > 0 ? (maxPipsForRect * 5.5 + (maxPipsForRect - 1) * 3.5) * 0.5 : 24;
    const ammoCoolingForRect = snapshot.secondaryCooldownRatio > 0.02 && snapshot.secondaryAmmo > 0;
    // Shift .hud-ordnance down +24px (ry + 54 -> ry + 78) cleanly below central targets/rims,
    // and clear close-range enemy fighter pods/vanes (e.g. 40m Shrike in ai-02) while staying above player chase nose (#212 #4b)
    let ammoPipY = ry + 78;
    if (
      !snapshot.citadelCoreExposed &&
      ltNow &&
      ltNow.onScreen &&
      ltNow.inFront &&
      ltNow.kind === 'fighter'
    ) {
      const fTx = ltNow.screenX * vw;
      const fTy = ltNow.screenY * vh;
      const fighterBodyHalf = clamp((ltNow.projectedRadiusPx || 16) * 0.85, 18, 62);
      const fighterBodyRect: ScreenRect = {
        left: fTx - fighterBodyHalf,
        right: fTx + fighterBodyHalf,
        top: fTy - fighterBodyHalf,
        bottom: fTy + fighterBodyHalf,
      };
      const defaultPillRect: ScreenRect = {
        left: rx - ammoStripHalfW - 6,
        right: rx + ammoStripHalfW + 6,
        top: ammoPipY - 4,
        bottom: ammoPipY + (ammoCoolingForRect ? 10 : 7),
      };
      if (rectsOverlap(fighterBodyRect, defaultPillRect)) {
        ammoPipY = clamp(fTy + fighterBodyHalf + 4, ry + 78, vh * 0.678);
      }
    }
    const ammoPipsRect: ScreenRect = {
      left: rx - ammoStripHalfW,
      right: rx + ammoStripHalfW,
      top: ammoPipY - 0.35,
      bottom: ammoPipY + (ammoCoolingForRect ? 7.5 : 3.5),
    };
    this.activeAmmoPillRect = {
      left: rx - ammoStripHalfW - 8,
      right: rx + ammoStripHalfW + 8,
      top: ammoPipY - 6,
      bottom: ammoPipY + (ammoCoolingForRect ? 12 : 9),
    };

    const bracketCrossesLeftGauge =
      this.activeBracketRect !== null &&
      rectsOverlap(this.activeBracketRect, leftGaugeRect);
    const bracketCrossesRightThrottle =
      this.activeBracketRect !== null &&
      rectsOverlap(this.activeBracketRect, rightThrottleRect);
    const bracketStrokeCrossesAmmoPips =
      activeBracketStrokes !== null &&
      activeBracketStrokes.some((strokeRect) => rectsOverlap(strokeRect, ammoPipsRect));

    // ------------------------------------------------------------------
    // 3) LEFT SHIELD & HULL THIN 2px ARCS (40% idle -> brighten on change, fade 0.15 if crossed!)
    // ------------------------------------------------------------------
    const shieldRatio =
      snapshot.maxShields > 0 ? clamp(snapshot.shields / snapshot.maxShields, 0, 1) : 0;
    const hullRatio =
      snapshot.maxHull > 0 ? clamp(snapshot.hull / snapshot.maxHull, 0, 1) : 0;

    if (this.prevShields >= 0 && Math.abs(snapshot.shields - this.prevShields) > 0.5) {
      this.shieldHighlightUntil = now + 1500;
    }
    if (this.prevHull >= 0 && Math.abs(snapshot.hull - this.prevHull) > 0.5) {
      this.hullHighlightUntil = now + 1800;
    }
    this.prevShields = snapshot.shields;
    this.prevHull = snapshot.hull;

    if (snapshot.maxShields > 0) {
      this.shieldArcGroup.setAttribute('display', 'inline');
      const sBright =
        now < this.shieldHighlightUntil ||
        snapshot.shieldHitFlash > 0.05 ||
        shieldRatio < 0.25;
      const sOpacity = bracketCrossesLeftGauge ? 0.15 : sBright ? 0.92 : 0.4;
      this.shieldArcGroup.setAttribute('opacity', sOpacity.toFixed(2));
      this.shieldFillEl.setAttribute(
        'stroke',
        shieldRatio < 0.2 ? objAmber : hudInk
      );
      if (shieldRatio > 0.01) {
        this.shieldFillEl.setAttribute(
          'd',
          describeArc(cx, cy, 122, 146, 146 + 68 * shieldRatio)
        );
        this.shieldFillEl.setAttribute('display', 'inline');
      } else {
        this.shieldFillEl.setAttribute('display', 'none');
      }
    } else {
      this.shieldArcGroup.setAttribute('display', 'none');
    }

    const hBright =
      now < this.hullHighlightUntil ||
      snapshot.damageFlash > 0.05 ||
      hullRatio < 0.35;
    const hOpacity = bracketCrossesLeftGauge ? 0.15 : hBright ? 0.95 : 0.4;
    this.hullArcGroup.setAttribute('opacity', hOpacity.toFixed(2));
    this.hullFillEl.setAttribute(
      'stroke',
      hullRatio < 0.32 ? enemyRed : hullRatio < 0.6 ? objAmber : hudInk
    );
    if (hullRatio > 0.01) {
      this.hullFillEl.setAttribute(
        'd',
        describeArc(cx, cy, 114, 146, 146 + 68 * hullRatio)
      );
      this.hullFillEl.setAttribute('display', 'inline');
    } else {
      this.hullFillEl.setAttribute('display', 'none');
    }

    // ------------------------------------------------------------------
    // 4) RIGHT COMPACT ~58px THROTTLE & BOOST BARS (0.35 idle, fade 0.15 if crossed!)
    // ------------------------------------------------------------------
    const throttle = clamp(snapshot.throttle, 0, 1);
    const boost = clamp(snapshot.boost, 0, 1);
    if (this.prevThrottle >= 0 && Math.abs(throttle - this.prevThrottle) > 0.015) {
      this.throttleHighlightUntil = now + 1200;
    }
    this.prevThrottle = throttle;

    const barBright = now < this.throttleHighlightUntil || snapshot.boosting;
    const barOpacity = bracketCrossesRightThrottle ? 0.15 : barBright ? 0.78 : 0.35;
    this.flightBarsGroup.setAttribute('opacity', barOpacity.toFixed(2));

    const barBottom = cy + THROTTLE_BAR_H * 0.5;
    const tH = THROTTLE_BAR_H * throttle;
    this.throttleFillEl.setAttribute('x', (cx + 126).toFixed(1));
    this.throttleFillEl.setAttribute('y', (barBottom - tH).toFixed(1));
    this.throttleFillEl.setAttribute('height', tH.toFixed(1));
    this.throttleFillEl.setAttribute('fill', snapshot.boosting ? objAmber : hudInk);

    const bH = THROTTLE_BAR_H * boost;
    this.boostFillEl.setAttribute('x', (cx + 132).toFixed(1));
    this.boostFillEl.setAttribute('y', (barBottom - bH).toFixed(1));
    this.boostFillEl.setAttribute('height', bH.toFixed(1));
    this.boostFillEl.setAttribute('fill', snapshot.boosting ? objAmber : hudInk);

    // ------------------------------------------------------------------
    // 5) SECONDARY ORDNANCE AMMO PIPS UNDER SHOT CROSSHAIR
    // Only dim when an actual painted bracket stroke crosses them; keep >=0.75 opacity when Citadel core is exposed! (#190 P1)
    // ------------------------------------------------------------------
    const coreExposed = snapshot.citadelCoreExposed;
    const ammoGroupOpacity = coreExposed
      ? bracketStrokeCrossesAmmoPips
        ? 0.8
        : 1
      : bracketStrokeCrossesAmmoPips
        ? 0.15
        : 1;
    this.ammoGroup.setAttribute('opacity', ammoGroupOpacity.toFixed(2));
    const maxPips = Math.min(MAX_AMMO_PIPS, Math.max(0, snapshot.secondaryMaxAmmo));
    const ammo = Math.max(0, snapshot.secondaryAmmo);
    const cooling = snapshot.secondaryCooldownRatio > 0.02;
    const pipW = 5.5;
    const pipGap = 3.5;
    const totalW = maxPips > 0 ? maxPips * pipW + (maxPips - 1) * pipGap : 0;
    const startX = rx - totalW * 0.5;
    const pipY = ammoPipY;

    if (maxPips > 0 && totalW > 0) {
      const showCooldown = cooling && ammo > 0;
      const padX = 6;
      const padTop = 3.5;
      const padBottom = showCooldown ? 6.5 : 3.5;
      this.ammoBackingEl.setAttribute('display', 'inline');
      this.ammoBackingEl.setAttribute('x', (startX - padX).toFixed(1));
      this.ammoBackingEl.setAttribute('y', (pipY - padTop).toFixed(1));
      this.ammoBackingEl.setAttribute('width', (totalW + padX * 2).toFixed(1));
      this.ammoBackingEl.setAttribute('height', (3 + padTop + padBottom).toFixed(1));
      this.ammoBackingEl.setAttribute(
        'stroke',
        coreExposed ? 'rgba(245, 184, 65, 0.42)' : 'rgba(235, 208, 140, 0.22)'
      );
    } else {
      this.ammoBackingEl.setAttribute('display', 'none');
    }

    for (let i = 0; i < MAX_AMMO_PIPS; i++) {
      const pip = this.ammoPips[i];
      if (i >= maxPips) {
        pip.setAttribute('opacity', '0');
        continue;
      }
      pip.setAttribute('x', (startX + i * (pipW + pipGap)).toFixed(1));
      pip.setAttribute('y', pipY.toFixed(1));
      pip.setAttribute('fill', i < ammo ? (cooling ? hudInk : objAmber) : hudInk);
      const pipOp =
        i < ammo
          ? cooling
            ? coreExposed
              ? '0.78'
              : '0.48'
            : coreExposed
              ? '0.96'
              : '0.9'
          : coreExposed
            ? '0.32'
            : '0.18';
      pip.setAttribute('opacity', pipOp);
    }

    if (cooling && ammo > 0 && totalW > 0) {
      const readyFrac = clamp(1 - snapshot.secondaryCooldownRatio, 0, 1);
      const cw = totalW * readyFrac;
      this.ammoCooldownBarEl.setAttribute('x', (rx - cw * 0.5).toFixed(1));
      this.ammoCooldownBarEl.setAttribute('y', (pipY + 5.5).toFixed(1));
      this.ammoCooldownBarEl.setAttribute('width', cw.toFixed(1));
      this.ammoCooldownBarEl.setAttribute('fill', coreExposed ? objAmber : hudInk);
      this.ammoCooldownBarEl.setAttribute('opacity', coreExposed ? '0.92' : '0.82');
    } else {
      this.ammoCooldownBarEl.setAttribute('opacity', '0');
    }

    // ------------------------------------------------------------------
    // 6) DIRECTIONAL DAMAGE ARCS & "ON YOUR TAIL" ON 94px RING (#53 U2)
    // ------------------------------------------------------------------
    const indicators = snapshot.damageIndicators ?? [];
    for (let i = 0; i < MAX_DMG_ARCS; i++) {
      const arcEl = this.dmgArcs[i];
      const ind = indicators[i];
      if (!ind || ind.intensity <= 0.02) {
        arcEl.setAttribute('opacity', '0');
        continue;
      }
      const deg = (ind.angle * 180) / Math.PI;
      arcEl.setAttribute('d', describeArc(cx, cy, 94, deg - 22, deg + 22));
      arcEl.setAttribute('stroke', ind.isShield ? objAmber : enemyRed);
      arcEl.setAttribute('opacity', (clamp(ind.intensity, 0, 1) * 0.94).toFixed(2));
    }

    if (snapshot.attackerWarning && snapshot.playerAlive) {
      const a = snapshot.attackerAngle;
      const deg = (a * 180) / Math.PI;
      const pulse = 0.58 + 0.36 * Math.abs(Math.sin(now * 0.008));

      // Pulsing red arc on the 94px ring pointing directly at nearest attacker
      this.tailArcEl.setAttribute('d', describeArc(cx, cy, 94, deg - 24, deg + 24));
      this.tailArcEl.setAttribute('opacity', pulse.toFixed(2));

      // Directional chevron attached cleanly to the 94px ring
      const chevR = 104;
      const ax = cx + Math.cos(a) * chevR;
      const ay = cy + Math.sin(a) * chevR;
      const rotDeg = deg + 90;
      this.tailChevronEl.setAttribute(
        'transform',
        `translate(${ax.toFixed(1)}, ${ay.toFixed(1)}) rotate(${rotDeg.toFixed(1)})`
      );
      this.tailChevronEl.setAttribute('opacity', pulse.toFixed(2));

      // Record active 94px tail-warning arc bounding rect so target/range labels steer cleanly clear (#128 P1)
      const a1 = ((deg - 24) * Math.PI) / 180;
      const a2 = ((deg + 24) * Math.PI) / 180;
      const p1x = cx + Math.cos(a1) * 94;
      const p1y = cy + Math.sin(a1) * 94;
      const p2x = cx + Math.cos(a2) * 94;
      const p2y = cy + Math.sin(a2) * 94;
      this.activeTailArcRect = {
        left: Math.min(p1x, p2x, ax) - 10,
        right: Math.max(p1x, p2x, ax) + 10,
        top: Math.min(p1y, p2y, ay) - 10,
        bottom: Math.max(p1y, p2y, ay) + 10,
      };

      // Show "ON YOUR TAIL" pill ONLY on the first gated alert, positioned WELL CLEAR of the player ship silhouette (#104 P0)!
      // Subsequent gated alerts display ONLY the directional pulsing crimson chevron + arc on the 94px ring.
      if (snapshot.attackerWarningCount <= 1) {
        let lblX = cx;
        let lblY = cy - 118; // Default safely above reticle (never overlaps chase ship below!)
        if (Math.sin(a) <= 0.2 && Math.abs(Math.cos(a)) > 0.55) {
          lblX = cx + Math.sign(Math.cos(a)) * 174;
          lblY = cy - 36;
        }
        const pillCx = clamp(lblX, 96, vw - 96);
        const pillCy = clamp(lblY, vw < vh ? 210 : 82, cy - 60);
        this.tailAlertEl.style.left = `${pillCx.toFixed(1)}px`;
        this.tailAlertEl.style.top = `${pillCy.toFixed(1)}px`;
        this.tailAlertEl.classList.remove('ui-hidden');
        // Record exact visible pill rect (halfW ~68px + 10px margin, halfH ~14px + 10px margin) so NO label ever collides (#164 P0)
        this.activeTailPillRect = {
          left: pillCx - 78,
          right: pillCx + 78,
          top: pillCy - 24,
          bottom: pillCy + 24,
        };
      } else {
        this.activeTailPillRect = null;
        this.tailAlertEl.classList.add('ui-hidden');
      }
    } else {
      this.activeTailArcRect = null;
      this.activeTailPillRect = null;
      this.tailArcEl.setAttribute('opacity', '0');
      this.tailChevronEl.setAttribute('opacity', '0');
      this.tailAlertEl.classList.add('ui-hidden');
    }

    // ------------------------------------------------------------------
    // 7) KILL SCORE FLOATERS ("+125")
    // ------------------------------------------------------------------
    const floaters = snapshot.killFloaters ?? [];
    for (let i = 0; i < MAX_KILL_FLOATERS; i++) {
      const el = this.killFloaterEls[i];
      const f = floaters[i];
      if (!f || f.progress >= 1) {
        el.style.display = 'none';
        continue;
      }
      const fx = f.screenX * vw;
      const fy = f.screenY * vh - f.progress * 26;
      el.style.display = 'block';
      el.style.left = `${fx.toFixed(1)}px`;
      el.style.top = `${fy.toFixed(1)}px`;
      el.style.opacity = clamp(1 - f.progress * f.progress, 0, 1).toFixed(2);
      el.textContent = f.text;
    }

    // ------------------------------------------------------------------
    // 8) TARGET BRACKET, LEAD PIP, INTEGRATED LOCK & 180px RING ARROWS
    // ------------------------------------------------------------------
    this.updateLockedTarget(snapshot, vw, vh, cx, cy, rx, ry, hudInk, enemyRed, objAmber);
    this.updateObjectiveMarker(snapshot, vw, vh, cx, cy);

    // ------------------------------------------------------------------
    // 9) UNBOXED TOP MISSION LINE, 1-LINE COMMS, RADAR & FIRST-LAUNCH HINT
    // ------------------------------------------------------------------
    this.updateMissionLine(snapshot);
    this.updateCommsLine(snapshot.feed, now);

    // Hide bottom-left radar in cockpit view so 3D brick dashboard shines cleanly
    const showRadar = snapshot.cameraMode !== 'cockpit';
    this.radarWrapEl.classList.toggle('ui-hidden', !showRadar);
    if (showRadar) {
      this.radar.draw(snapshot.radarBlips, snapshot.faction);
    }

    // First-launch-only 4s control hint chip with ship's actual secondary weapon
    // Hidden immediately if exposed-core seam instruction banner is active so they never collide!
    const coreBannerActive =
      snapshot.faction === 'light' && snapshot.citadelCoreExposed;
    if (snapshot.phase === 'playing' && !this.launchHintConsumed && !coreBannerActive) {
      if (snapshot.launchHintTimer > 0) {
        this.launchHintStarted = true;
        this.launchHintEl.classList.remove('ui-hidden');
        const secName = formatSecondaryHintName(snapshot.secondaryType);
        this.launchHintEl.textContent = snapshot.usingGamepad
          ? `R-Stick steers · L-Stick throttle/roll · RT fire · RB ${secName}`
          : `Center cursor to fly straight · Tab target · RMB ${secName}`;
        const alpha = clamp(snapshot.launchHintTimer / 0.8, 0, 1) * 0.85;
        this.launchHintEl.style.opacity = alpha.toFixed(2);
      } else {
        if (this.launchHintStarted) {
          this.launchHintConsumed = true;
        }
        this.launchHintEl.classList.add('ui-hidden');
        this.launchHintEl.style.opacity = '0';
      }
    } else {
      this.launchHintEl.classList.add('ui-hidden');
      this.launchHintEl.style.opacity = '0';
    }

    // Respawn banner
    const showRespawn = !snapshot.playerAlive && snapshot.phase === 'playing';
    this.respawnBannerEl.classList.toggle('ui-hidden', !showRespawn);
    if (showRespawn) {
      this.respawnTimerEl.textContent = `Redeploying in ${Math.max(0.1, snapshot.respawnTimer).toFixed(1)}s`;
    }
  }

  private syncStaticSvgGeometry(
    vw: number,
    vh: number,
    cx: number,
    cy: number,
    hudInk: string
  ): void {
    const key = `${vw}x${vh}:${hudInk}`;
    if (this.lastViewportKey === key) return;
    this.lastViewportKey = key;

    this.reticleSvg.setAttribute('viewBox', `0 0 ${vw} ${vh}`);

    // Left Shield & Hull arc tracks (r = 122, r = 114, 146°..214°)
    this.shieldTrackEl.setAttribute('d', describeArc(cx, cy, 122, 146, 214));
    this.shieldTrackEl.setAttribute('stroke', hudInk);
    this.hullTrackEl.setAttribute('d', describeArc(cx, cy, 114, 146, 214));
    this.hullTrackEl.setAttribute('stroke', hudInk);

    // Right compact ~58px Throttle & Boost tracks (x = cx + 126, cx + 132)
    const barTop = cy - THROTTLE_BAR_H * 0.5;
    const barBottom = cy + THROTTLE_BAR_H * 0.5;
    this.throttleTrackEl.setAttribute('x', (cx + 126).toFixed(1));
    this.throttleTrackEl.setAttribute('y', barTop.toFixed(1));
    this.throttleTrackEl.setAttribute('fill', hudInk);

    this.boostTrackEl.setAttribute('x', (cx + 132).toFixed(1));
    this.boostTrackEl.setAttribute('y', barTop.toFixed(1));
    this.boostTrackEl.setAttribute('fill', hudInk);

    // Sweet-spot maneuverability ticks (35% and 70% throttle)
    const yLow = barBottom - THROTTLE_BAR_H * 0.35;
    const yHigh = barBottom - THROTTLE_BAR_H * 0.7;
    this.sweetTickLowEl.setAttribute('x1', (cx + 123).toFixed(1));
    this.sweetTickLowEl.setAttribute('x2', (cx + 130).toFixed(1));
    this.sweetTickLowEl.setAttribute('y1', yLow.toFixed(1));
    this.sweetTickLowEl.setAttribute('y2', yLow.toFixed(1));
    this.sweetTickLowEl.setAttribute('stroke', hudInk);

    this.sweetTickHighEl.setAttribute('x1', (cx + 123).toFixed(1));
    this.sweetTickHighEl.setAttribute('x2', (cx + 130).toFixed(1));
    this.sweetTickHighEl.setAttribute('y1', yHigh.toFixed(1));
    this.sweetTickHighEl.setAttribute('y2', yHigh.toFixed(1));
    this.sweetTickHighEl.setAttribute('stroke', hudInk);
  }

  private positionRingEdgeArrow(
    el: HTMLDivElement,
    angleRad: number,
    cx: number,
    cy: number,
    radius = 180
  ): void {
    const x = cx + Math.cos(angleRad) * radius;
    const y = cy + Math.sin(angleRad) * radius;
    const deg = (angleRad * 180) / Math.PI + 90;
    el.style.left = `${x.toFixed(1)}px`;
    el.style.top = `${y.toFixed(1)}px`;
    el.style.transform = `translate(-50%, -50%) rotate(${deg.toFixed(1)}deg)`;
  }

  private hideTargetLeaderLine(): void {
    this.targetLeaderBackingEl.setAttribute('display', 'none');
    this.targetLeaderLineEl.setAttribute('display', 'none');
    this.targetLeaderDotEl.setAttribute('display', 'none');
  }

  private updateLockedTarget(
    snapshot: HudSnapshot,
    vw: number,
    vh: number,
    cx: number,
    cy: number,
    rx: number,
    ry: number,
    hudInk: string,
    enemyRed: string,
    objAmber: string
  ): void {
    const t = snapshot.lockedTarget;
    this.activeTargetLabelRect = null;

    if (!t) {
      this.targetBracketEl.classList.remove(
        'visible',
        'lock-acquiring',
        'lock-locked',
        'target-enemy',
        'target-objective',
        'target-ally'
      );
      this.leadPipEl.classList.remove('visible');
      this.targetEdgeArrowEl.classList.remove('visible');
      this.hideTargetLeaderLine();
      return;
    }

    if (t.onScreen && t.inFront) {
      const tx = t.screenX * vw;
      const ty = t.screenY * vh;

      // Dynamic target bracket sizing: frames close targets cleanly without covering cockpit (#67 #2 / #69 G5)
      const bracketSize = clamp((t.projectedRadiusPx || 16) * 2.4, 28, 160);
      const halfB = bracketSize * 0.5;
      const bracketRect: ScreenRect = {
        left: tx - halfB,
        right: tx + halfB,
        top: ty - halfB,
        bottom: ty + halfB,
      };

      const isObjective =
        t.kind === 'citadel_node' || t.kind === 'citadel_core';
      const isAlly = t.faction === snapshot.faction;
      const isAcquiring = !t.locked && t.lockProgress > 0.04;

      this.targetBracketEl.classList.add('visible');
      this.targetBracketEl.classList.toggle('target-objective', isObjective);
      this.targetBracketEl.classList.toggle('target-ally', isAlly);
      this.targetBracketEl.classList.toggle('target-enemy', !isObjective && !isAlly);
      this.targetBracketEl.classList.toggle('lock-acquiring', isAcquiring);
      this.targetBracketEl.classList.toggle('lock-locked', t.locked);

      this.targetBracketEl.style.left = `${tx.toFixed(1)}px`;
      this.targetBracketEl.style.top = `${ty.toFixed(1)}px`;
      this.targetBracketEl.style.width = `${bracketSize.toFixed(1)}px`;
      this.targetBracketEl.style.height = `${bracketSize.toFixed(1)}px`;

      // Lock progress / locked state directly on the bracket's outer corner ticks (clear interior!)
      let lockExpandExtra = 4;
      if (t.locked) {
        this.bracketLockFrameEl.style.transform = 'scale(1)';
        lockExpandExtra = 6;
      } else if (isAcquiring) {
        const p = clamp(t.lockProgress, 0, 1);
        const scale = 1.34 - p * 0.34;
        this.bracketLockFrameEl.style.transform = `scale(${scale.toFixed(2)})`;
        lockExpandExtra = Math.ceil(halfB * (scale - 1)) + 6;
      } else {
        this.bracketLockFrameEl.style.transform = '';
      }

      // Uppercase callsign ONLY ("SCIMITAR 2") positioned tightly near the bracket (#85 P1, #179 P0)
      const labelText = formatTargetCallsign(t.name, t.invulnerable);
      this.targetNameEl.textContent = labelText;

      const combinedRatio =
        t.shieldRatio > 0.01
          ? clamp((t.hpRatio + t.shieldRatio) * 0.5, 0, 1)
          : clamp(t.hpRatio, 0, 1);
      this.targetHpFillEl.style.width = `${(combinedRatio * 100).toFixed(0)}%`;

      // Always display crisp target range readout (including close-range 40m dogfight engagements)
      const showDist = true;
      this.targetDistEl.textContent = `${Math.round(t.distance)}m`;
      this.targetDistEl.style.display = 'block';

      // Keep .target-meta tightly anchored strictly within <=18px DOM edge gap of its own bracket (#190 P1),
      // scoring against HUD obstacles, ON YOUR TAIL pill (weight 25), and chase ship silhouette (weight 25 + depth).
      const isPortrait = vw < vh;
      const g1 = Math.min(12, Math.max(10, lockExpandExtra + 4));
      const g2 = 16;
      const MAX_BRACKET_EDGE_GAP = 18;
      const portraitScale = isPortrait ? 1.22 : 1;
      const labelHalfH = (showDist ? 17.5 : 11) * portraitScale;
      const labelHalfW = Math.max(24, labelText.length * 3.8 + 5) * portraitScale;

      const makeRect = (centerX: number, centerY: number): ScreenRect => ({
        left: centerX - labelHalfW,
        right: centerX + labelHalfW,
        top: centerY - labelHalfH,
        bottom: centerY + labelHalfH,
      });

      const playerShipRect: ScreenRect | null =
        snapshot.cameraMode === 'chase'
          ? {
              left: cx - 158,
              right: cx + 158,
              top: vh * 0.52,
              bottom: vh * 0.84,
            }
          : null;

      const weightedObstacles: Array<{ rect: ScreenRect; weight: number }> = [
        { rect: { left: rx - 14, right: rx + 14, top: ry - 14, bottom: ry + 14 }, weight: 5 },
        {
          rect: this.activeAmmoPillRect ?? {
            left: rx - 56,
            right: rx + 56,
            top: ry + 70,
            bottom: ry + 90,
          },
          weight: 4,
        },
        // High-priority gauge exclusions (+14px padding) so .target-meta NEVER clips shield/hull or right throttle/boost gauges (#202 P0)
        {
          rect: {
            left: cx - 128 - 14,
            right: cx - 102 + 14,
            top: cy - 72 - 14,
            bottom: cy + 72 + 14,
          },
          weight: 14,
        },
        {
          rect: {
            left: cx + 118 - 14,
            right: cx + 140 + 14,
            top: cy - THROTTLE_BAR_H * 0.5 - 6 - 14,
            bottom: cy + THROTTLE_BAR_H * 0.5 + 6 + 14,
          },
          weight: 14,
        },
      ];
      if (t.leadVisible) {
        const lx = t.leadScreenX * vw;
        const ly = t.leadScreenY * vh;
        weightedObstacles.push({
          rect: { left: lx - 14, right: lx + 14, top: ly - 14, bottom: ly + 14 },
          weight: 4,
        });
      }
      if (this.activeTailArcRect) {
        weightedObstacles.push({ rect: this.activeTailArcRect, weight: 6 });
      }
      if (this.activeTailPillRect) {
        weightedObstacles.push({ rect: this.activeTailPillRect, weight: 25 });
      }
      const obj = snapshot.objectiveMarker;
      if (obj && obj.onScreen && obj.inFront) {
        const ox = obj.screenX * vw;
        const oy = obj.screenY * vh;
        weightedObstacles.push({
          rect: { left: ox - 24, right: ox + 24, top: oy - 14, bottom: oy + 24 },
          weight: 4,
        });
      }
      if (playerShipRect) {
        weightedObstacles.push({ rect: playerShipRect, weight: 25 });
      }

      const topSafe = isPortrait ? 200 : 58;
      const bottomSafe = isPortrait ? vh - 196 : vh - 22;
      const scoreCandidate = (r: ScreenRect, shrikeBias: number): number => {
        let score = shrikeBias;
        if (r.top < topSafe || r.bottom > bottomSafe || r.left < 16 || r.right > vw - 16) {
          score += 20;
        }
        for (const o of weightedObstacles) {
          if (rectsOverlap(r, o.rect, 4)) score += o.weight;
        }
        // When a target bracket itself sits inside the lower chase-ship box, strongly prefer staying
        // higher/clearer of the actual fighter fuselage & wings rather than dropping deeper onto it.
        if (playerShipRect && rectsOverlap(r, playerShipRect, 4)) {
          score += Math.max(0, r.bottom - playerShipRect.top) * 0.08;
        }
        return score;
      };

      const rawCandidates: Array<{ cx: number; cy: number; bias: number }> = [];
      const addCandidate = (candX: number, candY: number, bias: number, force = false): void => {
        if (force || rectEdgeDistance(bracketRect, makeRect(candX, candY)) <= MAX_BRACKET_EDGE_GAP) {
          rawCandidates.push({ cx: candX, cy: candY, bias });
        }
      };

      // Tier 1: Tight cardinal slots directly hugging the bracket (prefer above over below to stay clear of chase ship!)
      addCandidate(tx, ty - halfB - g1 - labelHalfH, 0.0, true); // above
      addCandidate(tx, ty + halfB + g1 + labelHalfH, 0.08, true); // below
      addCandidate(tx + halfB + g1 + labelHalfW, ty, 0.14, true); // right
      addCandidate(tx - halfB - g1 - labelHalfW, ty, 0.16, true); // left

      // Tier 2: Tight corner & nudged slots strictly <=18px from bracket (connected by 1.5px leader + anchor dot when >10px!)
      addCandidate(tx + halfB + 8 + labelHalfW, ty - halfB - 8 - labelHalfH, 0.24); // topRight
      addCandidate(tx - halfB - 8 - labelHalfW, ty - halfB - 8 - labelHalfH, 0.26); // topLeft
      addCandidate(tx + Math.min(20, halfB + 8), ty - halfB - 12 - labelHalfH, 0.28); // aboveRight
      addCandidate(tx - Math.min(20, halfB + 8), ty - halfB - 12 - labelHalfH, 0.3); // aboveLeft
      addCandidate(tx + halfB + 12 + labelHalfW, ty - halfB + labelHalfH * 0.25, 0.32); // upperRight
      addCandidate(tx - halfB - 12 - labelHalfW, ty - halfB + labelHalfH * 0.25, 0.34); // upperLeft
      addCandidate(tx + halfB + 8 + labelHalfW, ty + halfB + 8 + labelHalfH, 0.38); // bottomRight
      addCandidate(tx - halfB - 8 - labelHalfW, ty + halfB + 8 + labelHalfH, 0.4); // bottomLeft

      // Tier 3: Tight stepped escape slots strictly <=18px DOM gap from bracket (always draws 1.5px leader + anchor dot!)
      addCandidate(tx, ty - halfB - g2 - labelHalfH, 0.44); // aboveStep
      addCandidate(tx + halfB + 11 + labelHalfW, ty - halfB - 11 - labelHalfH, 0.46); // topRightStep (15.6px)
      addCandidate(tx - halfB - 11 - labelHalfW, ty - halfB - 11 - labelHalfH, 0.48); // topLeftStep (15.6px)
      addCandidate(tx + Math.min(26, halfB + 12), ty - halfB - g2 - labelHalfH, 0.5); // aboveRightStep
      addCandidate(tx - Math.min(26, halfB + 12), ty - halfB - g2 - labelHalfH, 0.52); // aboveLeftStep
      addCandidate(tx + halfB + g2 + labelHalfW, ty, 0.54); // rightStep
      addCandidate(tx - halfB - g2 - labelHalfW, ty, 0.56); // leftStep
      addCandidate(tx, ty + halfB + g2 + labelHalfH, 0.58); // belowStep

      let bestCenterX = rawCandidates[0].cx;
      let bestCenterY = rawCandidates[0].cy;
      let bestRect = makeRect(bestCenterX, bestCenterY);
      let bestScore = scoreCandidate(bestRect, rawCandidates[0].bias);

      for (let i = 1; i < rawCandidates.length; i++) {
        const c = rawCandidates[i];
        const r = makeRect(c.cx, c.cy);
        const s = scoreCandidate(r, c.bias);
        if (s < bestScore) {
          bestScore = s;
          bestCenterX = c.cx;
          bestCenterY = c.cy;
          bestRect = r;
        }
      }

      // Position .target-meta at the exact pixel-verified collision-free center relative to bracket top-left
      const localX = bestCenterX - (tx - halfB);
      const localY = bestCenterY - (ty - halfB);
      this.targetMetaEl.style.left = `${localX.toFixed(1)}px`;
      this.targetMetaEl.style.top = `${localY.toFixed(1)}px`;
      this.targetMetaEl.style.right = 'auto';
      this.targetMetaEl.style.bottom = 'auto';
      this.activeTargetLabelRect = bestRect;

      // Crisp 1.5px target-colored SVG leader + tiny bracket anchor dot whenever nudged >10px from bracket edge (#190 P1)
      const bxAnchor = clamp(bestCenterX, bracketRect.left, bracketRect.right);
      const byAnchor = clamp(bestCenterY, bracketRect.top, bracketRect.bottom);
      const lxAnchor = clamp(bxAnchor, bestRect.left, bestRect.right);
      const lyAnchor = clamp(byAnchor, bestRect.top, bestRect.bottom);
      const edgeGap = Math.hypot(lxAnchor - bxAnchor, lyAnchor - byAnchor);
      if (edgeGap > 10) {
        const inv = 1 / edgeGap;
        const nx = (lxAnchor - bxAnchor) * inv;
        const ny = (lyAnchor - byAnchor) * inv;
        const x1 = bxAnchor.toFixed(1);
        const y1 = byAnchor.toFixed(1);
        const x2 = (lxAnchor - nx * 1.5).toFixed(1);
        const y2 = (lyAnchor - ny * 1.5).toFixed(1);
        const leaderColor = isObjective
          ? objAmber
          : isAlly
            ? hudInk
            : isAcquiring
              ? objAmber
              : enemyRed;
        this.targetLeaderBackingEl.setAttribute('x1', x1);
        this.targetLeaderBackingEl.setAttribute('y1', y1);
        this.targetLeaderBackingEl.setAttribute('x2', x2);
        this.targetLeaderBackingEl.setAttribute('y2', y2);
        this.targetLeaderBackingEl.setAttribute('display', 'inline');
        this.targetLeaderLineEl.setAttribute('x1', x1);
        this.targetLeaderLineEl.setAttribute('y1', y1);
        this.targetLeaderLineEl.setAttribute('x2', x2);
        this.targetLeaderLineEl.setAttribute('y2', y2);
        this.targetLeaderLineEl.setAttribute('stroke', leaderColor);
        this.targetLeaderLineEl.setAttribute('display', 'inline');
        this.targetLeaderDotEl.setAttribute('cx', x1);
        this.targetLeaderDotEl.setAttribute('cy', y1);
        this.targetLeaderDotEl.setAttribute('fill', leaderColor);
        this.targetLeaderDotEl.setAttribute('display', 'inline');
      } else {
        this.hideTargetLeaderLine();
      }

      // Minimal 12px lead pip (NO dashed line!) + per-corner bracket suppression when lead pip lands <=16px of a corner (#128 P1)
      const cornerCoords: ReadonlyArray<[number, number]> = [
        [tx - halfB, ty - halfB], // tl
        [tx + halfB, ty - halfB], // tr
        [tx - halfB, ty + halfB], // bl
        [tx + halfB, ty + halfB], // br
      ];
      if (t.leadVisible) {
        const lx = t.leadScreenX * vw;
        const ly = t.leadScreenY * vh;
        this.leadPipEl.classList.add('visible');
        this.leadPipEl.style.left = `${lx.toFixed(1)}px`;
        this.leadPipEl.style.top = `${ly.toFixed(1)}px`;

        for (let ci = 0; ci < 4; ci++) {
          const [cornerX, cornerY] = cornerCoords[ci];
          const nearLead = Math.hypot(lx - cornerX, ly - cornerY) <= 16;
          const op = nearLead ? '0.12' : '1';
          if (this.bracketCorners[ci]) this.bracketCorners[ci].style.opacity = op;
          if (this.bracketLockTicks[ci]) this.bracketLockTicks[ci].style.opacity = op;
        }
      } else {
        this.leadPipEl.classList.remove('visible');
        for (let ci = 0; ci < 4; ci++) {
          if (this.bracketCorners[ci]) this.bracketCorners[ci].style.opacity = '1';
          if (this.bracketLockTicks[ci]) this.bracketLockTicks[ci].style.opacity = '1';
        }
      }

      this.targetEdgeArrowEl.classList.remove('visible');
    } else {
      this.targetBracketEl.classList.remove(
        'visible',
        'lock-acquiring',
        'lock-locked'
      );
      this.leadPipEl.classList.remove('visible');
      this.hideTargetLeaderLine();

      this.targetEdgeArrowEl.classList.add('visible');
      this.positionRingEdgeArrow(this.targetEdgeArrowEl, t.edgeAngle, cx, cy, 180);
    }
  }

  private updateObjectiveMarker(
    snapshot: HudSnapshot,
    vw: number,
    vh: number,
    cx: number,
    cy: number
  ): void {
    const obj = snapshot.objectiveMarker;
    if (!obj) {
      this.objMarkerEl.classList.remove('visible');
      this.objEdgeArrowEl.classList.remove('visible');
      return;
    }

    if (obj.onScreen && obj.inFront) {
      const ox = obj.screenX * vw;
      const oy = obj.screenY * vh;

      const lt = snapshot.lockedTarget;
      const distToBracket =
        lt !== null && lt.onScreen && lt.inFront
          ? Math.hypot(ox - lt.screenX * vw, oy - lt.screenY * vh)
          : Infinity;

      // Test objective marker & its label rect against target label, gauge arcs, throttle dashes & lead pip (#104 P1)
      const objHalfW = Math.max(46, obj.label.length * 4.2 + 18);
      const objRect: ScreenRect = {
        left: ox - objHalfW,
        right: ox + objHalfW,
        top: oy - 12,
        bottom: oy + 26,
      };
      let hidesObjLabel = distToBracket < 88;
      if (!hidesObjLabel && this.activeTargetLabelRect && rectsOverlap(objRect, this.activeTargetLabelRect, 8)) {
        hidesObjLabel = true;
      }
      if (!hidesObjLabel && this.activeBracketRect && rectsOverlap(objRect, this.activeBracketRect, 6)) {
        hidesObjLabel = true;
      }
      if (
        !hidesObjLabel &&
        lt &&
        lt.onScreen &&
        lt.inFront &&
        lt.leadVisible
      ) {
        const lx = lt.leadScreenX * vw;
        const ly = lt.leadScreenY * vh;
        if (rectsOverlap(objRect, { left: lx - 14, right: lx + 14, top: ly - 14, bottom: ly + 14 })) {
          hidesObjLabel = true;
        }
      }
      if (
        !hidesObjLabel &&
        this.activeTailArcRect &&
        rectsOverlap(objRect, this.activeTailArcRect, 6)
      ) {
        hidesObjLabel = true;
      }
      if (
        !hidesObjLabel &&
        this.activeTailPillRect &&
        rectsOverlap(objRect, this.activeTailPillRect, 6)
      ) {
        hidesObjLabel = true;
      }
      if (
        !hidesObjLabel &&
        (rectsOverlap(objRect, { left: cx - 128, right: cx - 102, top: cy - 72, bottom: cy + 72 }) ||
          rectsOverlap(objRect, {
            left: cx + 118,
            right: cx + 140,
            top: cy - THROTTLE_BAR_H * 0.5 - 6,
            bottom: cy + THROTTLE_BAR_H * 0.5 + 6,
          }))
      ) {
        hidesObjLabel = true;
      }

      const objDiamondRect: ScreenRect = {
        left: ox - 12,
        right: ox + 12,
        top: oy - 16,
        bottom: oy + 12,
      };
      // Hide the ENTIRE .hud-obj-marker (diamond + label) if the diamond intersects the active ON YOUR TAIL pill (+10px margin) (#179 P0)
      const diamondOverlapsTailPill =
        this.activeTailPillRect !== null &&
        rectsOverlap(objDiamondRect, this.activeTailPillRect, 4);

      if (distToBracket < 28 || diamondOverlapsTailPill) {
        this.objMarkerEl.classList.remove('visible');
      } else {
        this.objMarkerEl.classList.add('visible');
        this.objMarkerEl.style.left = `${ox.toFixed(1)}px`;
        this.objMarkerEl.style.top = `${oy.toFixed(1)}px`;
        if (hidesObjLabel) {
          this.objMarkerLabelEl.style.display = 'none';
        } else {
          this.objMarkerLabelEl.style.display = 'block';
          this.objMarkerLabelEl.textContent =
            obj.distance > 300
              ? `${obj.label} ${Math.round(obj.distance)}m`
              : obj.label;
        }
      }
      this.objEdgeArrowEl.classList.remove('visible');
    } else {
      this.objMarkerEl.classList.remove('visible');
      this.objEdgeArrowEl.classList.add('visible');
      this.positionRingEdgeArrow(this.objEdgeArrowEl, obj.edgeAngle, cx, cy, 188);
    }
  }

  private updateMissionLine(snapshot: HudSnapshot): void {
    this.objTitleEl.textContent = snapshot.objectiveTitle;
    const dsPct = Math.round(clamp(snapshot.citadelIntegrity, 0, 1) * 100);
    this.dsFillEl.style.width = `${dsPct}%`;

    const slKey = snapshot.siegeBeamFiring
      ? 'fire'
      : snapshot.siegeBeamCharging
        ? `chg:${Math.round(snapshot.siegeBeamChargeRatio * 20)}`
        : snapshot.siegeBeamCountdownSec > 0 && snapshot.siegeBeamCountdownSec <= 12
          ? `cd:${Math.ceil(snapshot.siegeBeamCountdownSec)}`
          : 'idle';

    const nodesKey = `${snapshot.faction}:${snapshot.citadelCoreExposed}:${snapshot.citadelDefenseNodesAlive}/${snapshot.citadelDefenseNodesTotal}:${snapshot.waveNumber}:${snapshot.auroraFlagshipsAlive}/${snapshot.auroraFlagshipsTotal}:${slKey}`;
    if (this.lastNodesKey !== nodesKey) {
      this.lastNodesKey = nodesKey;
      const flagTotal = Math.max(1, snapshot.auroraFlagshipsTotal);
      const flagAlive = clamp(snapshot.auroraFlagshipsAlive, 0, flagTotal);

      if (snapshot.faction === 'light') {
        let primaryHtml = '';
        if (snapshot.citadelCoreExposed) {
          primaryHtml = `<span class="obj-core-alert">CORE EXPOSED</span>`;
        } else {
          const total = Math.max(1, snapshot.citadelDefenseNodesTotal);
          const alive = Math.max(0, snapshot.citadelDefenseNodesAlive);
          let pips = '';
          for (let i = 0; i < total; i++) {
            pips += `<span class="node-pip${i >= alive ? ' destroyed' : ''}"></span>`;
          }
          primaryHtml = `<span class="node-pips">${pips}</span>`;
        }

        const fleetColor = flagAlive <= 1 ? 'color:#ff4558;' : '';
        const fleetHtml = `<span class="obj-fleet-status" style="${fleetColor}">| FLAGSHIPS ${flagAlive}/${flagTotal}</span>`;

        let slHtml = '';
        if (snapshot.siegeBeamFiring) {
          slHtml = `<span class="obj-siegeBeam-alert">SIEGE BEAM FIRING</span>`;
        } else if (snapshot.siegeBeamCharging) {
          const pct = Math.round(clamp(snapshot.siegeBeamChargeRatio, 0, 1) * 100);
          slHtml = `<span class="obj-siegeBeam-alert">SIEGE BEAM ${pct}%</span>`;
        } else if (
          snapshot.siegeBeamCountdownSec > 0 &&
          snapshot.siegeBeamCountdownSec <= 12
        ) {
          slHtml = `<span class="obj-siegeBeam-alert">SIEGE BEAM ${Math.ceil(snapshot.siegeBeamCountdownSec)}s</span>`;
        }

        this.objStatusEl.innerHTML = `${primaryHtml} ${fleetHtml}${slHtml ? ' ' + slHtml : ''}`;
      } else {
        const flagDestroyed = Math.max(0, flagTotal - flagAlive);
        this.objStatusEl.innerHTML = `<span class="obj-fleet-status">WAVE ${snapshot.waveNumber} | FLAGSHIPS ${flagDestroyed}/${flagTotal}</span>`;
      }
    }
    // Show active exposed-core torpedo instruction cleanly below top objective bar (#149 P0).
    // Always guarantees all 4 exact win rules: the seam, <420m range, torpedoes, reactor core!
    const showCoreInstr =
      snapshot.faction === 'light' &&
      snapshot.citadelCoreExposed &&
      snapshot.phase === 'playing';
    this.coreInstructionEl.classList.toggle('ui-hidden', !showCoreInstr);
    if (showCoreInstr) {
      const detail = snapshot.objectiveDetail?.trim() ?? '';
      const hasAllFour =
        /seam/i.test(detail) &&
        /420/.test(detail) &&
        /torpedo/i.test(detail) &&
        /reactor\s*core/i.test(detail);
      this.coreInstructionEl.textContent = hasAllFour
        ? detail.toUpperCase()
        : 'FLY INTO THE SEAM (<420M) · FIRE TORPEDOES INTO REACTOR CORE';
    }
  }

  private updateCommsLine(feed: readonly FeedMessage[], now: number): void {
    // Always pick the NEWEST message by id/timestamp (BattleDirector uses unshift so index 0 is newest!) (#128 P0)
    let latest: FeedMessage | null = null;
    for (const msg of feed) {
      if (
        !latest ||
        msg.id > latest.id ||
        (msg.id === latest.id && msg.timestamp > latest.timestamp)
      ) {
        latest = msg;
      }
    }
    if (!latest) {
      this.commsEl.classList.remove('visible');
      this.commsEl.classList.add('ui-hidden');
      return;
    }

    if (latest.id !== this.lastCommsId) {
      this.lastCommsId = latest.id;
      this.commsShownAt = now;
      this.commsEl.textContent = toSentenceCaseComms(latest.text);
      this.commsEl.classList.toggle('tone-warning', latest.tone === 'warning');
      this.commsEl.classList.toggle('tone-objective', latest.tone === 'objective');
    }

    const aliveMs = now - this.commsShownAt;
    const faded = aliveMs >= COMMS_FADE_MS;
    this.commsEl.classList.toggle('visible', !faded);
    this.commsEl.classList.toggle('ui-hidden', aliveMs >= COMMS_FADE_MS + 400);
  }
}
