/**
 * Voxel New York — Golden Sunrise Ultra
 * Cinema-grade glassmorphic HUD, collapsible shader drawer, hotbar & world pins.
 */

import { CAMERA_PRESETS, getDistrictName, BLOCK_PROPS } from '../core/contracts.js';

const PRESET_SHORT_LABELS = Object.freeze({
  'minecraft-reveal': 'MC Overworld',
  'minecraft-village': 'MC Village',
  'sunrise-bridge': 'Bridge Sunrise',
  'central-park': 'Central Park',
  'brooklyn-mugging': 'Brooklyn Mugging',
  'manhattanhenge': 'Manhattanhenge',
  'times-square': 'Times Square',
  'downtown-wtc': 'One WTC',
  'statue-liberty': 'Liberty',
  'bethesda': 'Bethesda',
  'dumbo-frame': 'DUMBO',
  'empire-panorama': 'Empire State',
  'night-skyline': 'Night City',
});

const TIME_PRESETS = Object.freeze([
  { id: 'sunrise', label: 'Sunrise', hours: 6.15 },
  { id: 'morning', label: 'Morning', hours: 9.5 },
  { id: 'sunset', label: 'Sunset', hours: 18.4 },
  { id: 'night', label: 'Night', hours: 22.5 },
]);

const MODES = Object.freeze([
  { id: 'fly', label: 'Fly' },
  { id: 'walk', label: 'Walk' },
  { id: 'tour', label: 'Cinema Tour' },
]);

const DEFAULT_SETTINGS = Object.freeze({
  timeOfDay: 6.15,
  autoCycle: false,
  godRays: 1.0,
  bloom: 0.65,
  fogDensity: 1.0,
  cloudDensity: 1.0,
  waterQuality: 1.0,
});

const SLIDER_SPECS = Object.freeze([
  { key: 'timeOfDay', label: 'Time of Day', min: 0, max: 24, step: 0.05, isTime: true },
  { key: 'godRays', label: 'God Rays', min: 0, max: 2.0, step: 0.05 },
  { key: 'bloom', label: 'HDR Bloom', min: 0, max: 1.5, step: 0.05 },
  { key: 'fogDensity', label: 'Sunrise Mist / Fog', min: 0, max: 2.0, step: 0.05 },
  { key: 'cloudDensity', label: 'Cloud Density', min: 0, max: 1.5, step: 0.05 },
  { key: 'waterQuality', label: 'Water Quality', min: 0.5, max: 1.5, step: 0.05 },
]);

const ICONS = Object.freeze({
  pin: `<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 21s-6-5.3-6-10a6 6 0 1 1 12 0c0 4.7-6 10-6 10Z"/><circle cx="12" cy="11" r="2.2"/></svg>`,
  soundOn: `<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M11 5 6 9H3v6h3l5 4V5Z"/><path d="M15.5 8.5a5 5 0 0 1 0 7"/><path d="M18.6 5.4a9.2 9.2 0 0 1 0 13.2"/></svg>`,
  soundOff: `<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M11 5 6 9H3v6h3l5 4V5Z"/><path d="m16 9 5 6"/><path d="m21 9-5 6"/></svg>`,
  shaders: `<svg viewBox="0 0 24 24" aria-hidden="true"><line x1="4" y1="7" x2="20" y2="7"/><line x1="4" y1="12" x2="20" y2="12"/><line x1="4" y1="17" x2="20" y2="17"/><circle cx="9" cy="7" r="2" fill="currentColor"/><circle cx="15" cy="12" r="2" fill="currentColor"/><circle cx="11" cy="17" r="2" fill="currentColor"/></svg>`,
  eyeOff: `<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M17.9 17.9A10.1 10.1 0 0 1 12 20c-5 0-9.3-3.1-11-8a16.5 16.5 0 0 1 5.1-6.1"/><path d="M9.9 4.2A9.9 9.9 0 0 1 12 4c5 0 9.3 3.1 11 8a16.7 16.7 0 0 1-2.2 3.2"/><line x1="3" y1="3" x2="21" y2="21"/></svg>`,
});

const ALERT_PIN_RE = /mug|hold[- ]?up|purse|snatch|chase|siren|police|nypd|robber|heist|alert|crime/i;
const MAX_PIN_DISTANCE = 120;

function formatClock(hoursRaw) {
  const hNorm = ((Number(hoursRaw) || 0) % 24 + 24) % 24;
  const totalMinutes = Math.round(hNorm * 60) % 1440;
  const h24 = Math.floor(totalMinutes / 60);
  const m = totalMinutes % 60;
  const suffix = h24 >= 12 ? 'PM' : 'AM';
  const h12 = h24 % 12 === 0 ? 12 : h24 % 12;
  return `${String(h12).padStart(2, '0')}:${String(m).padStart(2, '0')} ${suffix}`;
}

function getTimePhase(hoursRaw) {
  const h = ((Number(hoursRaw) || 0) % 24 + 24) % 24;
  if (h >= 5.2 && h < 7.6) return { label: 'SUNRISE', cls: 'phase-sunrise' };
  if (h >= 7.6 && h < 11.5) return { label: 'MORNING', cls: 'phase-day' };
  if (h >= 11.5 && h < 16.5) return { label: 'MIDDAY', cls: 'phase-day' };
  if (h >= 16.5 && h < 18.0) return { label: 'GOLDEN HOUR', cls: 'phase-sunset' };
  if (h >= 18.0 && h < 19.6) return { label: 'SUNSET', cls: 'phase-sunset' };
  if (h >= 19.6 && h < 20.8) return { label: 'DUSK', cls: 'phase-sunset' };
  return { label: 'NIGHT', cls: 'phase-night' };
}

function normalizeMode(mode) {
  if (!mode) return 'fly';
  const m = String(mode).toLowerCase();
  if (m === 'walk' || m === 'fps' || m === 'play') return 'walk';
  if (m === 'tour' || m === 'cinema' || m === 'cinema-tour' || m === 'orbit') return 'tour';
  return 'fly';
}

function colorToRgbCss(color) {
  if (!Array.isArray(color) || color.length < 3) return 'rgb(180, 180, 180)';
  const isFloat = color[0] <= 1.001 && color[1] <= 1.001 && color[2] <= 1.001;
  const r = Math.max(0, Math.min(255, Math.round(isFloat ? color[0] * 255 : color[0])));
  const g = Math.max(0, Math.min(255, Math.round(isFloat ? color[1] * 255 : color[1])));
  const b = Math.max(0, Math.min(255, Math.round(isFloat ? color[2] * 255 : color[2])));
  return `rgb(${r}, ${g}, ${b})`;
}

function el(tag, className, text) {
  const node = document.createElement(tag);
  if (className) node.className = className;
  if (text !== undefined) node.textContent = text;
  return node;
}

function extractMat16(mat) {
  if (!mat) return null;
  if (mat.length === 16) return mat;
  if (mat.elements && mat.elements.length === 16) return mat.elements;
  return null;
}

export class HudUI {
  constructor(callbacks = {}) {
    this.callbacks = callbacks || {};
    this.settings = { ...DEFAULT_SETTINGS };
    this.hudVisible = true;
    this.pinsVisible = false; // Default OFF for ultra-clean hero sunrise view
    this.drawerOpen = false;
    this.muted = false;
    this.pointerLocked = false;
    this.mode = 'fly';
    this.activePresetId = CAMERA_PRESETS?.[0]?.id ?? 'sunrise-bridge';
    this.hotbarBlocks = [];
    this.selectedSlot = 0;

    this._fpsSmoothed = 60;
    this._lastTelemetryDistrict = '';
    this._lastTelemetryPhase = '';
    this._lastTelemetryClock = '';
    this._lastTelemetryFps = '';
    this._toastTimer = null;
    this._pinPool = [];

    this._root = document.getElementById('hud-root');
    this._pinsRoot = document.getElementById('world-pins');
    this._crosshair = document.getElementById('crosshair');
    this._canvas = document.getElementById('gl-canvas');
    this._toast = document.getElementById('hud-toast');
    this._loader = document.getElementById('loading-screen');
    this._loaderFill = document.getElementById('loader-bar-fill');
    this._loaderStatus = document.getElementById('loader-status');
    this._loaderPct = document.getElementById('loader-pct');

    this._buildDom();
    this._bindEvents();
    this._syncModeUi();
    this._syncPresetUi();
    this._syncDrawerInputs();
  }

  _buildDom() {
    if (!this._root) return;
    this._root.textContent = '';

    // 1. Top-Left Compact GPS & Telemetry Pill
    const gps = el('div', 'hud-gps glass');
    this._gpsDot = el('span', 'gps-dot');
    this._gpsLocation = el('span', 'gps-location', 'BROOKLYN BRIDGE');
    this._gpsPhase = el('span', 'gps-phase', 'SUNRISE');
    this._gpsClock = el('span', 'gps-clock', formatClock(this.settings.timeOfDay));
    this._gpsFps = el('span', 'gps-fps', '-- FPS');
    const hint = el('span', 'gps-hint');
    hint.appendChild(el('span', 'kbd', 'H'));
    hint.appendChild(document.createTextNode('Hide'));

    gps.append(
      this._gpsDot,
      this._gpsLocation,
      this._gpsPhase,
      el('span', 'hud-divider'),
      this._gpsClock,
      el('span', 'hud-divider'),
      this._gpsFps,
      el('span', 'hud-divider'),
      hint,
    );

    // 2. Top-Right Compact Action Strip
    const actions = el('div', 'hud-actions glass');

    // Mode pills
    const modeGroup = el('div', 'action-group');
    this._modeBtns = new Map();
    for (const m of MODES) {
      const btn = el('button', 'hud-btn', m.label);
      btn.type = 'button';
      btn.dataset.mode = m.id;
      btn.addEventListener('click', () => this._handleModeClick(m.id));
      modeGroup.appendChild(btn);
      this._modeBtns.set(m.id, btn);
    }

    // Quick time presets
    const timeGroup = el('div', 'action-group');
    this._timeBtns = new Map();
    for (const t of TIME_PRESETS) {
      const btn = el('button', 'hud-btn', t.label);
      btn.type = 'button';
      btn.dataset.timePreset = t.id;
      btn.addEventListener('click', () => this._handleTimePreset(t.hours));
      timeGroup.appendChild(btn);
      this._timeBtns.set(t.id, btn);
    }

    // Icon toggles
    const iconGroup = el('div', 'action-group');

    this._pinsBtn = el('button', 'hud-btn is-icon has-label');
    this._pinsBtn.type = 'button';
    this._pinsBtn.title = 'Toggle landmark & Brooklyn event pins';
    this._pinsBtn.setAttribute('aria-label', 'Toggle event pins');
    this._pinsBtn.innerHTML = `${ICONS.pin}<span>Pins</span>`;
    this._pinsBtn.addEventListener('click', () => this.setPinsVisible(!this.pinsVisible));

    this._soundBtn = el('button', 'hud-btn is-icon');
    this._soundBtn.type = 'button';
    this._soundBtn.title = 'Mute / Unmute NYC soundscape';
    this._soundBtn.setAttribute('aria-label', 'Toggle audio');
    this._soundBtn.innerHTML = ICONS.soundOn;
    this._soundBtn.addEventListener('click', () => {
      if (typeof this.callbacks.onToggleMute === 'function') {
        const result = this.callbacks.onToggleMute();
        if (typeof result === 'boolean') this.setMuted(result);
        else this.setMuted(!this.muted);
      } else {
        this.setMuted(!this.muted);
      }
    });

    this._shadersBtn = el('button', 'hud-btn is-icon has-label');
    this._shadersBtn.type = 'button';
    this._shadersBtn.title = 'Shader & sunrise lighting controls';
    this._shadersBtn.setAttribute('aria-label', 'Toggle shader controls');
    this._shadersBtn.setAttribute('aria-expanded', 'false');
    this._shadersBtn.innerHTML = `${ICONS.shaders}<span>Shaders</span>`;
    this._shadersBtn.addEventListener('click', () => this._toggleDrawer());

    this._hideBtn = el('button', 'hud-btn is-icon');
    this._hideBtn.type = 'button';
    this._hideBtn.title = 'Hide HUD for pure cinema view (H)';
    this._hideBtn.setAttribute('aria-label', 'Hide HUD');
    this._hideBtn.innerHTML = ICONS.eyeOff;
    this._hideBtn.addEventListener('click', () => {
      this.setHudVisible(false);
      this._showToast('HUD hidden — press H to restore');
    });

    iconGroup.append(this._pinsBtn, this._soundBtn, this._shadersBtn, this._hideBtn);

    actions.append(
      modeGroup,
      el('span', 'hud-divider'),
      timeGroup,
      el('span', 'hud-divider'),
      iconGroup,
    );

    // 3. Collapsible Shader & Lighting Drawer (collapsed by default)
    this._drawer = el('aside', 'shader-drawer glass');
    this._drawer.setAttribute('aria-label', 'Shader and lighting settings');

    const drawerHeader = el('div', 'drawer-header');
    drawerHeader.appendChild(el('span', 'drawer-title', 'Sunrise Shaders'));
    const resetBtn = el('button', 'drawer-reset', 'Reset');
    resetBtn.type = 'button';
    resetBtn.addEventListener('click', () => {
      this.settings = { ...DEFAULT_SETTINGS };
      this._syncDrawerInputs();
      this._emitSettings();
    });
    drawerHeader.appendChild(resetBtn);
    this._drawer.appendChild(drawerHeader);

    // Sliders
    this._sliders = new Map();
    for (const spec of SLIDER_SPECS) {
      const row = el('div', 'control-row');
      const labelRow = el('div', 'control-label-row');
      const nameEl = el('span', 'control-name', spec.label);
      const valEl = el('span', 'control-value', this._formatSettingValue(spec.key, this.settings[spec.key]));
      labelRow.append(nameEl, valEl);

      const input = document.createElement('input');
      input.type = 'range';
      input.className = spec.isTime ? 'hud-slider is-time' : 'hud-slider';
      input.min = String(spec.min);
      input.max = String(spec.max);
      input.step = String(spec.step);
      input.value = String(this.settings[spec.key]);
      input.setAttribute('aria-label', spec.label);
      input.addEventListener('input', () => {
        const val = parseFloat(input.value);
        this.settings[spec.key] = val;
        if (spec.key === 'timeOfDay') {
          this.settings.autoCycle = false;
          this._autoCycleBtn.classList.remove('is-on');
          this._autoCycleBtn.setAttribute('aria-pressed', 'false');
          this._updateTimePresetHighlight(val);
        }
        valEl.textContent = this._formatSettingValue(spec.key, val);
        this._emitSettings({ [spec.key]: val, ...(spec.key === 'timeOfDay' ? { autoCycle: false } : {}) });
      });

      row.append(labelRow, input);
      this._drawer.appendChild(row);
      this._sliders.set(spec.key, { input, valEl });

      // Put Auto Sun Cycle toggle directly under the Time of Day slider
      if (spec.key === 'timeOfDay') {
        const toggleRow = el('div', 'toggle-row');
        toggleRow.appendChild(el('span', '', 'Auto Sun Cycle'));
        this._autoCycleBtn = el('button', 'switch-btn');
        this._autoCycleBtn.type = 'button';
        this._autoCycleBtn.setAttribute('aria-label', 'Toggle auto sun cycle');
        this._autoCycleBtn.setAttribute('aria-pressed', 'false');
        this._autoCycleBtn.addEventListener('click', () => {
          this.settings.autoCycle = !this.settings.autoCycle;
          this._autoCycleBtn.classList.toggle('is-on', this.settings.autoCycle);
          this._autoCycleBtn.setAttribute('aria-pressed', String(this.settings.autoCycle));
          this._emitSettings({ autoCycle: this.settings.autoCycle });
        });
        toggleRow.appendChild(this._autoCycleBtn);
        this._drawer.appendChild(toggleRow);
      }
    }

    // 4. Minecraft Block Hotbar (Walk mode)
    this._hotbarWrap = el('div', 'hotbar-wrap');
    this._hotbarLabel = el('div', 'hotbar-label', '');
    this._hotbarEl = el('div', 'hotbar glass');
    this._hotbarWrap.append(this._hotbarLabel, this._hotbarEl);

    // 5. Bottom Compact Teleport Vista Bar
    const vistaDock = el('nav', 'vista-dock glass');
    vistaDock.setAttribute('aria-label', 'Camera vista presets');
    this._vistaBtns = new Map();

    const presets = Array.isArray(CAMERA_PRESETS) ? CAMERA_PRESETS : [];
    for (const preset of presets) {
      const label = PRESET_SHORT_LABELS[preset.id] || preset.name || preset.id;
      const btn = el('button', 'vista-btn', label);
      btn.type = 'button';
      btn.dataset.preset = preset.id;
      if (preset.description) btn.title = preset.description;
      btn.addEventListener('click', () => {
        this.activePresetId = preset.id;
        this._syncPresetUi();
        if (typeof preset.timeOfDay === 'number') {
          this.settings.timeOfDay = preset.timeOfDay;
          this._syncDrawerInputs();
        }
        if (typeof this.callbacks.onPresetSelect === 'function') {
          this.callbacks.onPresetSelect(preset.id);
        }
      });
      vistaDock.appendChild(btn);
      this._vistaBtns.set(preset.id, btn);
    }

    this._root.append(gps, actions, this._drawer, this._hotbarWrap, vistaDock);
  }

  _bindEvents() {
    this._onKeyDown = (e) => {
      if (e.ctrlKey || e.metaKey || e.altKey) return;
      const tag = e.target && e.target.tagName ? e.target.tagName.toLowerCase() : '';
      if (tag === 'textarea' || (tag === 'input' && e.target.type !== 'range' && e.target.type !== 'checkbox')) {
        return;
      }
      if (e.key === 'h' || e.key === 'H') {
        e.preventDefault();
        const next = !this.hudVisible;
        this.setHudVisible(next);
        this._showToast(next ? 'HUD visible' : 'HUD hidden — press H to restore');
      }
    };
    window.addEventListener('keydown', this._onKeyDown);
  }

  _handleModeClick(modeId) {
    this.mode = modeId;
    this._syncModeUi();
    if (typeof this.callbacks.onModeChange === 'function') {
      this.callbacks.onModeChange(modeId);
    }
  }

  _handleTimePreset(hours) {
    this.settings.timeOfDay = hours;
    this.settings.autoCycle = false;
    this._syncDrawerInputs();
    this._emitSettings({ timeOfDay: hours, autoCycle: false });
  }

  _toggleDrawer(force) {
    this.drawerOpen = typeof force === 'boolean' ? force : !this.drawerOpen;
    this._drawer?.classList.toggle('is-open', this.drawerOpen);
    this._shadersBtn?.classList.toggle('is-active', this.drawerOpen);
    this._shadersBtn?.setAttribute('aria-expanded', String(this.drawerOpen));
  }

  _emitSettings(partial) {
    if (typeof this.callbacks.onSettingsChange === 'function') {
      this.callbacks.onSettingsChange({ ...this.settings, ...(partial || {}) });
    }
  }

  _formatSettingValue(key, val) {
    if (key === 'timeOfDay') return formatClock(val);
    return Number(val).toFixed(2);
  }

  _updateTimePresetHighlight(hours) {
    if (!this._timeBtns) return;
    const h = ((Number(hours) || 0) % 24 + 24) % 24;
    for (const preset of TIME_PRESETS) {
      const btn = this._timeBtns.get(preset.id);
      if (!btn) continue;
      let diff = Math.abs(h - preset.hours);
      if (diff > 12) diff = 24 - diff;
      btn.classList.toggle('is-active', diff < 0.75);
    }
  }

  _syncModeUi() {
    if (this._modeBtns) {
      for (const [id, btn] of this._modeBtns.entries()) {
        btn.classList.toggle('is-active', id === this.mode);
      }
    }
    const showHotbar = this.mode === 'walk' && this.hotbarBlocks.length > 0;
    this._hotbarWrap?.classList.toggle('is-visible', showHotbar);
  }

  _syncPresetUi() {
    if (!this._vistaBtns) return;
    for (const [id, btn] of this._vistaBtns.entries()) {
      btn.classList.toggle('is-active', id === this.activePresetId);
    }
  }

  _syncDrawerInputs() {
    if (!this._sliders) return;
    for (const [key, { input, valEl }] of this._sliders.entries()) {
      const val = this.settings[key];
      if (document.activeElement !== input) {
        input.value = String(val);
      }
      valEl.textContent = this._formatSettingValue(key, val);
    }
    if (this._autoCycleBtn) {
      this._autoCycleBtn.classList.toggle('is-on', Boolean(this.settings.autoCycle));
      this._autoCycleBtn.setAttribute('aria-pressed', String(Boolean(this.settings.autoCycle)));
    }
    this._updateTimePresetHighlight(this.settings.timeOfDay);
  }

  _showToast(message) {
    if (!this._toast) return;
    this._toast.textContent = message;
    this._toast.classList.add('is-visible');
    if (this._toastTimer) clearTimeout(this._toastTimer);
    this._toastTimer = setTimeout(() => {
      this._toast?.classList.remove('is-visible');
    }, 1800);
  }

  /* ------------------------------------------------------------------------
     Public API
     ------------------------------------------------------------------------ */

  setProgress(pct, label = '') {
    const clamped = Math.max(0, Math.min(100, Math.round(Number(pct) || 0)));
    if (this._loaderFill) this._loaderFill.style.width = `${clamped}%`;
    if (this._loaderPct) this._loaderPct.textContent = `${clamped}%`;
    if (this._loaderStatus && label) this._loaderStatus.textContent = label;
    if (this._loader) this._loader.setAttribute('aria-valuenow', String(clamped));
  }

  hideLoader() {
    if (!this._loader) return;
    this.setProgress(100, 'Welcome to New York');
    this._loader.classList.add('is-hidden');
  }

  updateTelemetry({ fps, camPos, timeOfDay, mode, presetId } = {}) {
    if (Array.isArray(camPos) && camPos.length >= 3 && typeof getDistrictName === 'function') {
      const district = getDistrictName(camPos[0], camPos[2]) || 'NEW YORK CITY';
      if (district !== this._lastTelemetryDistrict) {
        this._lastTelemetryDistrict = district;
        if (this._gpsLocation) this._gpsLocation.textContent = district;
      }
    }

    if (typeof timeOfDay === 'number' && Number.isFinite(timeOfDay)) {
      const phase = getTimePhase(timeOfDay);
      if (phase.label !== this._lastTelemetryPhase) {
        this._lastTelemetryPhase = phase.label;
        if (this._gpsPhase) this._gpsPhase.textContent = phase.label;
        if (this._gpsDot) this._gpsDot.className = `gps-dot ${phase.cls}`;
      }
      const clockStr = formatClock(timeOfDay);
      if (clockStr !== this._lastTelemetryClock) {
        this._lastTelemetryClock = clockStr;
        if (this._gpsClock) this._gpsClock.textContent = clockStr;
      }
      // Keep time slider in sync when autoCycle or presets change time externally
      if (Math.abs(timeOfDay - this.settings.timeOfDay) > 0.02) {
        this.settings.timeOfDay = timeOfDay;
        const timeCtrl = this._sliders?.get('timeOfDay');
        if (timeCtrl && document.activeElement !== timeCtrl.input) {
          timeCtrl.input.value = String(((timeOfDay % 24) + 24) % 24);
          timeCtrl.valEl.textContent = clockStr;
        }
        this._updateTimePresetHighlight(timeOfDay);
      }
    }

    if (typeof fps === 'number' && Number.isFinite(fps) && fps > 0) {
      this._fpsSmoothed = this._fpsSmoothed * 0.85 + fps * 0.15;
      const fpsStr = `${Math.round(this._fpsSmoothed)} FPS`;
      if (fpsStr !== this._lastTelemetryFps) {
        this._lastTelemetryFps = fpsStr;
        if (this._gpsFps) this._gpsFps.textContent = fpsStr;
      }
    }

    if (mode !== undefined) {
      const norm = normalizeMode(mode);
      if (norm !== this.mode) {
        this.mode = norm;
        this._syncModeUi();
      }
    }

    if (presetId !== undefined && presetId !== this.activePresetId) {
      this.activePresetId = presetId;
      this._syncPresetUi();
    }
  }

  updateWorldPins(annotations, viewProjMatrix, width, height, camPos) {
    if (!this._pinsRoot) return;
    const mat = extractMat16(viewProjMatrix);
    const list = this.pinsVisible && this.hudVisible && mat && Array.isArray(annotations) ? annotations : [];
    const w = width || window.innerWidth;
    const h = height || window.innerHeight;

    let visibleCount = 0;
    for (let i = 0; i < list.length; i++) {
      const item = list[i];
      if (!item) continue;
      const px = Array.isArray(item.pos) ? item.pos[0] : item.x;
      const py = Array.isArray(item.pos) ? item.pos[1] : item.y;
      const pz = Array.isArray(item.pos) ? item.pos[2] : item.z;
      if (typeof px !== 'number' || typeof py !== 'number' || typeof pz !== 'number') continue;

      let dist = 0;
      if (Array.isArray(camPos) && camPos.length >= 3) {
        const dx = px - camPos[0];
        const dy = py - camPos[1];
        const dz = pz - camPos[2];
        dist = Math.sqrt(dx * dx + dy * dy + dz * dz);
        if (dist > (item.maxDist ?? MAX_PIN_DISTANCE)) continue;
      }

      // Column-major 4x4 projection (WebGL standard)
      const cx = mat[0] * px + mat[4] * py + mat[8] * pz + mat[12];
      const cy = mat[1] * px + mat[5] * py + mat[9] * pz + mat[13];
      const cw = mat[3] * px + mat[7] * py + mat[11] * pz + mat[15];
      if (cw <= 0.1) continue;

      const ndcX = cx / cw;
      const ndcY = cy / cw;
      if (ndcX < -1.08 || ndcX > 1.08 || ndcY < -1.08 || ndcY > 1.08) continue;

      const sx = (ndcX * 0.5 + 0.5) * w;
      const sy = (-ndcY * 0.5 + 0.5) * h;

      let entry = this._pinPool[visibleCount];
      if (!entry) {
        const node = el('div', 'world-pin');
        const tag = el('div', 'world-pin-tag');
        const dot = el('span', 'world-pin-dot');
        const labelEl = el('span', 'world-pin-text');
        const distEl = el('span', 'world-pin-dist');
        tag.append(dot, labelEl, distEl);
        node.append(tag, el('div', 'world-pin-stem'));
        this._pinsRoot.appendChild(node);
        entry = { node, labelEl, distEl };
        this._pinPool.push(entry);
      }

      const text = item.label || item.text || item.title || 'EVENT';
      const isAlert = item.type === 'alert' || item.type === 'crime' || item.alert === true || ALERT_PIN_RE.test(text);
      entry.node.classList.toggle('is-alert', isAlert);
      if (entry.labelEl.textContent !== text) entry.labelEl.textContent = text;
      const distStr = dist > 0 ? `${Math.round(dist)}m` : '';
      if (entry.distEl.textContent !== distStr) entry.distEl.textContent = distStr;

      const fade = dist > 90 ? Math.max(0.25, 1 - (dist - 90) / 30) : 1;
      entry.node.style.display = 'inline-flex';
      entry.node.style.opacity = fade.toFixed(2);
      entry.node.style.transform = `translate3d(${sx.toFixed(1)}px, ${sy.toFixed(1)}px, 0) translate(-50%, -100%)`;
      visibleCount++;
    }

    for (let i = visibleCount; i < this._pinPool.length; i++) {
      this._pinPool[i].node.style.display = 'none';
    }
  }

  setHotbar(blocks, selectedIndex = 0) {
    this.hotbarBlocks = Array.isArray(blocks) ? blocks : [];
    this.selectedSlot = Math.max(0, Math.min(Math.max(0, this.hotbarBlocks.length - 1), selectedIndex));
    if (!this._hotbarEl) return;

    this._hotbarEl.textContent = '';
    this._hotbarSlots = [];

    for (let i = 0; i < this.hotbarBlocks.length; i++) {
      const entry = this.hotbarBlocks[i];
      const blockId = typeof entry === 'number' ? entry : entry?.id;
      const props = (typeof blockId === 'number' && BLOCK_PROPS?.[blockId]) || {};
      const name = (typeof entry === 'object' && entry?.name) || props.name || `Block ${blockId ?? i + 1}`;
      const colorCss = colorToRgbCss((typeof entry === 'object' && entry?.color) || props.color);

      const slotBtn = el('button', 'hotbar-slot');
      slotBtn.type = 'button';
      slotBtn.title = name;
      slotBtn.setAttribute('aria-label', `${i + 1}: ${name}`);
      if (i === this.selectedSlot) slotBtn.classList.add('is-selected');

      const key = el('span', 'slot-key', String(i + 1));
      const swatch = el('span', 'voxel-swatch');
      swatch.style.background = colorCss;
      if (props.emissive) {
        swatch.classList.add('is-emissive');
        swatch.style.setProperty('--swatch-glow', colorCss);
      }

      slotBtn.append(key, swatch);
      slotBtn.addEventListener('click', () => {
        this.selectedSlot = i;
        this._updateHotbarSelection();
        if (typeof this.callbacks.onSlotSelect === 'function') {
          this.callbacks.onSlotSelect(i);
        }
      });

      this._hotbarEl.appendChild(slotBtn);
      this._hotbarSlots.push({ btn: slotBtn, name });
    }

    this._updateHotbarSelection();
    this._syncModeUi();
  }

  _updateHotbarSelection() {
    if (!this._hotbarSlots) return;
    let activeName = '';
    for (let i = 0; i < this._hotbarSlots.length; i++) {
      const active = i === this.selectedSlot;
      this._hotbarSlots[i].btn.classList.toggle('is-selected', active);
      if (active) activeName = this._hotbarSlots[i].name;
    }
    if (this._hotbarLabel) {
      this._hotbarLabel.textContent = activeName ? activeName.replace(/_/g, ' ') : '';
    }
  }

  setHudVisible(visible) {
    this.hudVisible = Boolean(visible);
    this._root?.classList.toggle('hud-hidden', !this.hudVisible);
    this._pinsRoot?.classList.toggle('hud-hidden', !this.hudVisible);
    this._crosshair?.classList.toggle('hud-hidden', !this.hudVisible);
  }

  setPinsVisible(visible) {
    this.pinsVisible = Boolean(visible);
    this._pinsBtn?.classList.toggle('is-active', this.pinsVisible);
    this._pinsBtn?.setAttribute('aria-pressed', String(this.pinsVisible));
    if (!this.pinsVisible) {
      for (const entry of this._pinPool) {
        entry.node.style.display = 'none';
      }
    }
  }

  setPointerLocked(locked) {
    this.pointerLocked = Boolean(locked);
    this._crosshair?.classList.toggle('is-active', this.pointerLocked);
    this._canvas?.classList.toggle('is-locked', this.pointerLocked);
  }

  setMuted(muted) {
    this.muted = Boolean(muted);
    if (!this._soundBtn) return;
    this._soundBtn.classList.toggle('is-muted', this.muted);
    this._soundBtn.innerHTML = this.muted ? ICONS.soundOff : ICONS.soundOn;
    this._soundBtn.setAttribute('aria-label', this.muted ? 'Unmute audio' : 'Mute audio');
  }

  syncSettings(settings) {
    if (!settings || typeof settings !== 'object') return;
    const map = [
      ['timeOfDay', ['timeOfDay', 'time']],
      ['autoCycle', ['autoCycle', 'autoSunCycle', 'autoTime']],
      ['godRays', ['godRays', 'godRaysIntensity']],
      ['bloom', ['bloom', 'bloomStrength', 'bloomIntensity']],
      ['fogDensity', ['fogDensity', 'fog', 'mist']],
      ['cloudDensity', ['cloudDensity', 'clouds']],
      ['waterQuality', ['waterQuality', 'water']],
    ];
    for (const [target, keys] of map) {
      for (const k of keys) {
        if (settings[k] !== undefined && settings[k] !== null) {
          this.settings[target] = target === 'autoCycle' ? Boolean(settings[k]) : Number(settings[k]);
          break;
        }
      }
    }
    this._syncDrawerInputs();
  }

  dispose() {
    if (this._onKeyDown) {
      window.removeEventListener('keydown', this._onKeyDown);
      this._onKeyDown = null;
    }
    if (this._toastTimer) {
      clearTimeout(this._toastTimer);
      this._toastTimer = null;
    }
  }
}
