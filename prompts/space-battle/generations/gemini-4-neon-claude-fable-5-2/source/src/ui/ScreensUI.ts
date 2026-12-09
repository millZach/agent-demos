import type {
  GamepadPreset,
  HudSnapshot,
  MenuNavAction,
  UiCallbacks,
} from '../types';
import {
  AUDIO_OFF_SVG,
  AUDIO_ON_SVG,
  GAMEPAD_SVG,
  OBSIDIAN_CREST_SVG,
  AURORA_CREST_SVG,
} from './icons';

function clamp(v: number, min: number, max: number): number {
  return Math.max(min, Math.min(max, v));
}

function formatTime(totalSeconds: number): string {
  const s = Math.max(0, Math.floor(totalSeconds));
  const mins = Math.floor(s / 60);
  const secs = s % 60;
  return `${mins}:${secs.toString().padStart(2, '0')}`;
}

function setSliderTrackPct(slider: HTMLInputElement, val: number, min: number, max: number): void {
  const pct = clamp(((val - min) / (max - min)) * 100, 0, 100);
  slider.style.setProperty('--slider-pct', `${pct.toFixed(1)}%`);
}

function formatSens(val: number): string {
  return `${val.toFixed(2).replace(/0$/, '')}×`;
}

function buildControlsColumnsHtml(preset: GamepadPreset): string {
  const isModern = preset === 'modern';
  const steerStick = isModern ? 'R-STICK' : 'L-STICK';
  const throttleStick = isModern ? 'L-STICK' : 'R-STICK';
  const presetTag = isModern ? 'Modern' : 'Classic';

  return `
    <div class="controls-columns">
      <div class="controls-col">
        <div class="controls-col-title">Keyboard &amp; Mouse</div>
        <div class="control-item"><span>Steer in Flight Ring</span><span class="sb-kbd">MOUSE</span></div>
        <div class="control-item"><span>Keyboard Pitch / Yaw</span><span class="sb-kbd">ARROWS</span></div>
        <div class="control-item"><span>Throttle Up / Down</span><span><span class="sb-kbd">W</span> <span class="sb-kbd">S</span></span></div>
        <div class="control-item"><span>Roll / Bank</span><span><span class="sb-kbd">A</span> <span class="sb-kbd">D</span></span></div>
        <div class="control-item"><span>Afterburner Boost</span><span class="sb-kbd">SHIFT</span></div>
        <div class="control-item"><span>Primary Blasters</span><span><span class="sb-kbd">LMB</span> / <span class="sb-kbd">J</span></span></div>
        <div class="control-item"><span>Secondary Ordnance</span><span><span class="sb-kbd">RMB</span> / <span class="sb-kbd">SPACE</span></span></div>
        <div class="control-item"><span>Lock Target / Attacker</span><span><span class="sb-kbd">TAB</span> / <span class="sb-kbd">R</span></span></div>
        <div class="control-item"><span>Camera / Pause / Help</span><span><span class="sb-kbd">C</span> <span class="sb-kbd">ESC</span> <span class="sb-kbd">H</span></span></div>
      </div>
      <div class="controls-col">
        <div class="controls-col-title">${GAMEPAD_SVG} Gamepad (${presetTag})</div>
        <div class="control-item"><span>Pitch &amp; Turn</span><span class="sb-kbd">${steerStick}</span></div>
        <div class="control-item"><span>Throttle &amp; Roll</span><span class="sb-kbd">${throttleStick}</span></div>
        <div class="control-item"><span>Throttle Step</span><span class="sb-kbd">D-PAD ↑↓</span></div>
        <div class="control-item"><span>Afterburner Boost</span><span><span class="sb-kbd">LT</span> / <span class="sb-kbd">L3</span></span></div>
        <div class="control-item"><span>Primary Blasters</span><span class="sb-kbd">RT</span></div>
        <div class="control-item"><span>Secondary Ordnance</span><span class="sb-kbd">RB</span></div>
        <div class="control-item"><span>Lock Target</span><span><span class="sb-kbd">LB</span> / <span class="sb-kbd">X</span></span></div>
        <div class="control-item"><span>Target Attacker / Cam</span><span><span class="sb-kbd">D-PAD ◀</span> / <span class="sb-kbd">Y</span></span></div>
        <div class="control-item"><span>Pause / Controls</span><span><span class="sb-kbd">MENU</span> / <span class="sb-kbd">VIEW</span></span></div>
      </div>
    </div>
  `;
}

interface PauseNavItem {
  id: string;
  el: HTMLElement;
  kind: 'slider' | 'toggle' | 'action';
  onLeft?: () => void;
  onRight?: () => void;
  onConfirm?: () => void;
}

export class ScreensUI {
  public readonly element: HTMLDivElement;
  private readonly callbacks: UiCallbacks;

  // Pause Modal
  private readonly pauseBackdrop: HTMLDivElement;
  private readonly pauseSummaryEl: HTMLSpanElement;
  private readonly pauseMuteBtn: HTMLButtonElement;
  private readonly musicSlider: HTMLInputElement;
  private readonly musicValEl: HTMLSpanElement;
  private readonly sfxSlider: HTMLInputElement;
  private readonly sfxValEl: HTMLSpanElement;
  private readonly sensSlider: HTMLInputElement;
  private readonly sensValEl: HTMLSpanElement;
  private readonly gpSensSlider: HTMLInputElement;
  private readonly gpSensValEl: HTMLSpanElement;
  private readonly invertMouseYBtn: HTMLButtonElement;
  private readonly invertGamepadYBtn: HTMLButtonElement;
  private readonly autoCenterBtn: HTMLButtonElement;
  private readonly presetBtn: HTMLButtonElement;
  private readonly pauseControlsWrap: HTMLDivElement;
  private readonly pauseGamepadBadge: HTMLDivElement;
  private readonly pauseGamepadLabel: HTMLSpanElement;

  // Pause Gamepad Nav items & focus state (#85 P1)
  private readonly pauseNavItems: PauseNavItem[] = [];
  private pauseFocusIdx = 0;
  private pauseFocusVisible = false;
  private wasPaused = false;

  // Controls Help Modal
  private readonly helpBackdrop: HTMLDivElement;
  private readonly helpControlsWrap: HTMLDivElement;

  // Victory / Defeat Modal
  private readonly endBackdrop: HTMLDivElement;
  private readonly endCard: HTMLDivElement;
  private readonly endCrestEl: HTMLDivElement;
  private readonly endOutcomeEl: HTMLHeadingElement;
  private readonly endHeadlineEl: HTMLParagraphElement;
  private readonly endSubtextEl: HTMLParagraphElement;
  private readonly statScoreEl: HTMLSpanElement;
  private readonly statKillsEl: HTMLSpanElement;
  private readonly statNodesEl: HTMLSpanElement;
  private readonly statAccEl: HTMLSpanElement;
  private readonly statTimeEl: HTMLSpanElement;
  private readonly flyAgainBtn: HTMLButtonElement;
  private readonly switchSideBtn: HTMLButtonElement;
  private endFocusIdx = 0;

  private lastScreenKey = '';
  private currentPreset: GamepadPreset = 'modern';
  private lastSnapshot: HudSnapshot | null = null;

  constructor(callbacks: UiCallbacks) {
    this.callbacks = callbacks;

    this.element = document.createElement('div');
    this.element.className = 'ui-layer';
    this.element.dataset.uiSection = 'screens';

    // ------------------------------------------------------------------
    // PAUSE MODAL (Audio + Mouse/Gamepad Sens + Split Invert-Y + Gamepad Nav)
    // ------------------------------------------------------------------
    this.pauseBackdrop = document.createElement('div');
    this.pauseBackdrop.className = 'modal-backdrop ui-hidden';
    this.pauseBackdrop.dataset.modal = 'pause';

    const pauseCard = document.createElement('div');
    pauseCard.className = 'sb-panel-chamfer modal-card modal-wide';

    const pauseHeader = document.createElement('div');
    pauseHeader.className = 'modal-header';

    const titleGroup = document.createElement('div');
    titleGroup.className = 'modal-title-group';
    titleGroup.innerHTML = `<span class="modal-title">Battle Paused</span>`;
    this.pauseSummaryEl = document.createElement('span');
    this.pauseSummaryEl.className = 'pause-battle-summary';
    titleGroup.appendChild(this.pauseSummaryEl);

    const headerRight = document.createElement('div');
    headerRight.style.display = 'flex';
    headerRight.style.alignItems = 'center';
    headerRight.style.gap = '8px';

    this.pauseGamepadBadge = document.createElement('div');
    this.pauseGamepadBadge.className = 'gamepad-badge ui-hidden';
    this.pauseGamepadBadge.innerHTML = `<span class="gamepad-dot"></span>${GAMEPAD_SVG}<span>CONTROLLER</span>`;
    this.pauseGamepadLabel = this.pauseGamepadBadge.querySelector(
      'span:last-child'
    ) as HTMLSpanElement;

    this.pauseMuteBtn = document.createElement('button');
    this.pauseMuteBtn.type = 'button';
    this.pauseMuteBtn.className = 'sb-btn sb-btn-icon';
    this.pauseMuteBtn.dataset.action = 'toggle-mute';
    this.pauseMuteBtn.addEventListener('click', () => this.callbacks.onToggleMute());

    headerRight.append(this.pauseGamepadBadge, this.pauseMuteBtn);
    pauseHeader.append(titleGroup, headerRight);

    // Audio & Flight Settings Box
    const settingsBox = document.createElement('div');
    settingsBox.className = 'audio-sliders';

    const musicRow = document.createElement('label');
    musicRow.className = 'slider-row';
    musicRow.innerHTML = `<span>MUSIC VOL</span>`;
    this.musicSlider = document.createElement('input');
    this.musicSlider.type = 'range';
    this.musicSlider.min = '0';
    this.musicSlider.max = '100';
    this.musicSlider.addEventListener('input', () => {
      const v = Number(this.musicSlider.value);
      setSliderTrackPct(this.musicSlider, v, 0, 100);
      this.callbacks.onMusicVolumeChange(v / 100);
    });
    this.musicValEl = document.createElement('span');
    this.musicValEl.style.textAlign = 'right';
    musicRow.append(this.musicSlider, this.musicValEl);

    const sfxRow = document.createElement('label');
    sfxRow.className = 'slider-row';
    sfxRow.innerHTML = `<span>SFX VOL</span>`;
    this.sfxSlider = document.createElement('input');
    this.sfxSlider.type = 'range';
    this.sfxSlider.min = '0';
    this.sfxSlider.max = '100';
    this.sfxSlider.addEventListener('input', () => {
      const v = Number(this.sfxSlider.value);
      setSliderTrackPct(this.sfxSlider, v, 0, 100);
      this.callbacks.onSfxVolumeChange(v / 100);
    });
    this.sfxValEl = document.createElement('span');
    this.sfxValEl.style.textAlign = 'right';
    sfxRow.append(this.sfxSlider, this.sfxValEl);

    const sensRow = document.createElement('label');
    sensRow.className = 'slider-row';
    sensRow.innerHTML = `<span>MOUSE SENS</span>`;
    this.sensSlider = document.createElement('input');
    this.sensSlider.type = 'range';
    this.sensSlider.min = '40';
    this.sensSlider.max = '200';
    this.sensSlider.step = '5';
    this.sensSlider.dataset.action = 'mouse-sensitivity';
    this.sensSlider.addEventListener('input', () => {
      const v = Number(this.sensSlider.value);
      setSliderTrackPct(this.sensSlider, v, 40, 200);
      this.callbacks.onSetMouseSensitivity(v / 100);
    });
    this.sensValEl = document.createElement('span');
    this.sensValEl.style.textAlign = 'right';
    sensRow.append(this.sensSlider, this.sensValEl);

    const gpSensRow = document.createElement('label');
    gpSensRow.className = 'slider-row';
    gpSensRow.innerHTML = `<span>GAMEPAD SENS</span>`;
    this.gpSensSlider = document.createElement('input');
    this.gpSensSlider.type = 'range';
    this.gpSensSlider.min = '40';
    this.gpSensSlider.max = '200';
    this.gpSensSlider.step = '5';
    this.gpSensSlider.dataset.action = 'gamepad-sensitivity';
    this.gpSensSlider.addEventListener('input', () => {
      const v = Number(this.gpSensSlider.value);
      setSliderTrackPct(this.gpSensSlider, v, 40, 200);
      this.callbacks.onSetGamepadSensitivity(v / 100);
    });
    this.gpSensValEl = document.createElement('span');
    this.gpSensValEl.style.textAlign = 'right';
    gpSensRow.append(this.gpSensSlider, this.gpSensValEl);

    const toggleGrid = document.createElement('div');
    toggleGrid.className = 'settings-toggle-grid';

    const invertMouseRow = document.createElement('div');
    invertMouseRow.className = 'setting-toggle-row';
    invertMouseRow.innerHTML = `<span>INVERT MOUSE Y</span>`;
    this.invertMouseYBtn = document.createElement('button');
    this.invertMouseYBtn.type = 'button';
    this.invertMouseYBtn.className = 'setting-toggle-btn';
    this.invertMouseYBtn.dataset.action = 'toggle-invert-mouse-y';
    this.invertMouseYBtn.textContent = 'NORMAL';
    this.invertMouseYBtn.addEventListener('click', () =>
      this.callbacks.onToggleInvertMouseY()
    );
    invertMouseRow.appendChild(this.invertMouseYBtn);

    const invertGamepadRow = document.createElement('div');
    invertGamepadRow.className = 'setting-toggle-row';
    invertGamepadRow.innerHTML = `<span>INVERT GAMEPAD Y</span>`;
    this.invertGamepadYBtn = document.createElement('button');
    this.invertGamepadYBtn.type = 'button';
    this.invertGamepadYBtn.className = 'setting-toggle-btn';
    this.invertGamepadYBtn.dataset.action = 'toggle-invert-gamepad-y';
    this.invertGamepadYBtn.textContent = 'NORMAL';
    this.invertGamepadYBtn.addEventListener('click', () =>
      this.callbacks.onToggleInvertGamepadY()
    );
    invertGamepadRow.appendChild(this.invertGamepadYBtn);

    const autoCenterRow = document.createElement('div');
    autoCenterRow.className = 'setting-toggle-row';
    autoCenterRow.innerHTML = `<span>MOUSE AUTO-CENTER</span>`;
    this.autoCenterBtn = document.createElement('button');
    this.autoCenterBtn.type = 'button';
    this.autoCenterBtn.className = 'setting-toggle-btn';
    this.autoCenterBtn.dataset.action = 'toggle-auto-center';
    this.autoCenterBtn.textContent = 'OFF';
    this.autoCenterBtn.addEventListener('click', () =>
      this.callbacks.onToggleAutoCenter()
    );
    autoCenterRow.appendChild(this.autoCenterBtn);

    const presetRow = document.createElement('div');
    presetRow.className = 'setting-toggle-row';
    presetRow.innerHTML = `<span>CONTROLLER STICKS</span>`;
    this.presetBtn = document.createElement('button');
    this.presetBtn.type = 'button';
    this.presetBtn.className = 'setting-toggle-btn active';
    this.presetBtn.dataset.action = 'toggle-gamepad-preset';
    this.presetBtn.textContent = 'MODERN';
    this.presetBtn.addEventListener('click', () => {
      const next: GamepadPreset =
        this.currentPreset === 'modern' ? 'classic' : 'modern';
      this.callbacks.onSetGamepadPreset(next);
    });
    presetRow.appendChild(this.presetBtn);

    toggleGrid.append(invertMouseRow, invertGamepadRow, autoCenterRow, presetRow);
    settingsBox.append(musicRow, sfxRow, sensRow, gpSensRow, toggleGrid);

    this.pauseControlsWrap = document.createElement('div');
    this.pauseControlsWrap.innerHTML = buildControlsColumnsHtml('modern');

    const pauseActions = document.createElement('div');
    pauseActions.className = 'modal-actions';

    const switchShipBtn = document.createElement('button');
    switchShipBtn.type = 'button';
    switchShipBtn.className = 'sb-btn';
    switchShipBtn.dataset.action = 'switch-ship';
    switchShipBtn.textContent = 'Switch Ship / Side';
    switchShipBtn.addEventListener('click', () => this.callbacks.onReturnToHangar());

    const restartBtn = document.createElement('button');
    restartBtn.type = 'button';
    restartBtn.className = 'sb-btn';
    restartBtn.dataset.action = 'restart-battle';
    restartBtn.textContent = 'Restart Battle';
    restartBtn.addEventListener('click', () => this.callbacks.onRestartBattle());

    const resumeBtn = document.createElement('button');
    resumeBtn.type = 'button';
    resumeBtn.className = 'sb-btn sb-btn-primary';
    resumeBtn.dataset.action = 'resume-battle';
    resumeBtn.textContent = 'Resume Battle';
    resumeBtn.addEventListener('click', () => this.callbacks.onResume());

    pauseActions.append(switchShipBtn, restartBtn, resumeBtn);
    pauseCard.append(pauseHeader, settingsBox, this.pauseControlsWrap, pauseActions);
    this.pauseBackdrop.appendChild(pauseCard);

    // Register ordered Gamepad Pause Navigation list (12 items; default = Resume Battle!)
    this.pauseNavItems.push(
      {
        id: 'music-vol',
        el: musicRow,
        kind: 'slider',
        onLeft: () => this.adjustMusic(-0.05),
        onRight: () => this.adjustMusic(0.05),
      },
      {
        id: 'sfx-vol',
        el: sfxRow,
        kind: 'slider',
        onLeft: () => this.adjustSfx(-0.05),
        onRight: () => this.adjustSfx(0.05),
      },
      {
        id: 'mouse-sens',
        el: sensRow,
        kind: 'slider',
        onLeft: () => this.adjustMouseSens(-0.1),
        onRight: () => this.adjustMouseSens(0.1),
      },
      {
        id: 'gamepad-sens',
        el: gpSensRow,
        kind: 'slider',
        onLeft: () => this.adjustGamepadSens(-0.1),
        onRight: () => this.adjustGamepadSens(0.1),
      },
      {
        id: 'invert-mouse-y',
        el: invertMouseRow,
        kind: 'toggle',
        onLeft: () => this.callbacks.onToggleInvertMouseY(),
        onRight: () => this.callbacks.onToggleInvertMouseY(),
        onConfirm: () => this.callbacks.onToggleInvertMouseY(),
      },
      {
        id: 'invert-gamepad-y',
        el: invertGamepadRow,
        kind: 'toggle',
        onLeft: () => this.callbacks.onToggleInvertGamepadY(),
        onRight: () => this.callbacks.onToggleInvertGamepadY(),
        onConfirm: () => this.callbacks.onToggleInvertGamepadY(),
      },
      {
        id: 'auto-center',
        el: autoCenterRow,
        kind: 'toggle',
        onLeft: () => this.callbacks.onToggleAutoCenter(),
        onRight: () => this.callbacks.onToggleAutoCenter(),
        onConfirm: () => this.callbacks.onToggleAutoCenter(),
      },
      {
        id: 'gamepad-preset',
        el: presetRow,
        kind: 'toggle',
        onLeft: () => this.toggleGamepadPreset(),
        onRight: () => this.toggleGamepadPreset(),
        onConfirm: () => this.toggleGamepadPreset(),
      },
      {
        id: 'mute-audio',
        el: this.pauseMuteBtn,
        kind: 'toggle',
        onLeft: () => this.callbacks.onToggleMute(),
        onRight: () => this.callbacks.onToggleMute(),
        onConfirm: () => this.callbacks.onToggleMute(),
      },
      {
        id: 'switch-ship',
        el: switchShipBtn,
        kind: 'action',
        onConfirm: () => this.callbacks.onReturnToHangar(),
      },
      {
        id: 'restart-battle',
        el: restartBtn,
        kind: 'action',
        onConfirm: () => this.callbacks.onRestartBattle(),
      },
      {
        id: 'resume-battle',
        el: resumeBtn,
        kind: 'action',
        onConfirm: () => this.callbacks.onResume(),
      }
    );
    this.pauseFocusIdx = this.pauseNavItems.length - 1; // Default focus: Resume Battle

    // ------------------------------------------------------------------
    // CONTROLS HELP MODAL
    // ------------------------------------------------------------------
    this.helpBackdrop = document.createElement('div');
    this.helpBackdrop.className = 'modal-backdrop ui-hidden';
    this.helpBackdrop.dataset.modal = 'controls-help';

    const helpCard = document.createElement('div');
    helpCard.className = 'sb-panel-chamfer modal-card modal-wide';
    helpCard.innerHTML = `
      <div class="modal-header">
        <span class="modal-title">Starfighter Flight Controls</span>
        <button type="button" class="sb-btn sb-btn-icon" data-close-help>CLOSE <span class="sb-kbd">H</span></button>
      </div>
      <div data-help-controls></div>
      <div style="font-size:11.5px;color:#9ab0cb;line-height:1.4;">
        <b style="color:#f5c542;">Hangar Tip:</b> Use <span class="sb-kbd">D-PAD ◀▶</span> to browse ships,
        <span class="sb-kbd">LB</span>/<span class="sb-kbd">RB</span> to switch sides,
        <span class="sb-kbd">R-STICK</span> or Mouse Drag to inspect the brick ship, and
        <span class="sb-kbd">A</span> / Click to launch.
      </div>
    `;
    this.helpControlsWrap = helpCard.querySelector('[data-help-controls]') as HTMLDivElement;
    this.helpControlsWrap.innerHTML = buildControlsColumnsHtml('modern');

    const closeHelpBtn = helpCard.querySelector('[data-close-help]') as HTMLButtonElement;
    closeHelpBtn.addEventListener('click', () => this.callbacks.onToggleHelp());
    this.helpBackdrop.addEventListener('click', (e) => {
      if (e.target === this.helpBackdrop) this.callbacks.onToggleHelp();
    });
    this.helpBackdrop.appendChild(helpCard);

    // ------------------------------------------------------------------
    // VICTORY / DEFEAT OVERLAY (balanced subtext + single-line SUBSYSTEMS label)
    // ------------------------------------------------------------------
    this.endBackdrop = document.createElement('div');
    this.endBackdrop.className = 'modal-backdrop ui-hidden';
    this.endBackdrop.dataset.modal = 'endgame';

    this.endCard = document.createElement('div');
    this.endCard.className = 'sb-panel-chamfer endgame-card';

    this.endCrestEl = document.createElement('div');
    this.endCrestEl.className = 'endgame-crest';

    this.endOutcomeEl = document.createElement('h1');
    this.endOutcomeEl.className = 'endgame-outcome';

    this.endHeadlineEl = document.createElement('p');
    this.endHeadlineEl.className = 'endgame-summary';

    this.endSubtextEl = document.createElement('p');
    this.endSubtextEl.className = 'endgame-subtext';

    const statsGrid = document.createElement('div');
    statsGrid.className = 'endgame-stats-grid';
    statsGrid.innerHTML = `
      <div class="endgame-stat"><span class="endgame-stat-val" data-st="score">0</span><span class="endgame-stat-lbl">Score</span></div>
      <div class="endgame-stat"><span class="endgame-stat-val" data-st="kills">0</span><span class="endgame-stat-lbl">Kills</span></div>
      <div class="endgame-stat"><span class="endgame-stat-val" data-st="nodes">0</span><span class="endgame-stat-lbl">Subsystems</span></div>
      <div class="endgame-stat"><span class="endgame-stat-val" data-st="acc">0%</span><span class="endgame-stat-lbl">Accuracy</span></div>
      <div class="endgame-stat"><span class="endgame-stat-val" data-st="time">0:00</span><span class="endgame-stat-lbl">Battle Time</span></div>
    `;

    this.statScoreEl = statsGrid.querySelector('[data-st="score"]') as HTMLSpanElement;
    this.statKillsEl = statsGrid.querySelector('[data-st="kills"]') as HTMLSpanElement;
    this.statNodesEl = statsGrid.querySelector('[data-st="nodes"]') as HTMLSpanElement;
    this.statAccEl = statsGrid.querySelector('[data-st="acc"]') as HTMLSpanElement;
    this.statTimeEl = statsGrid.querySelector('[data-st="time"]') as HTMLSpanElement;

    const endActions = document.createElement('div');
    endActions.className = 'endgame-actions';

    this.flyAgainBtn = document.createElement('button');
    this.flyAgainBtn.type = 'button';
    this.flyAgainBtn.className = 'sb-btn sb-btn-primary';
    this.flyAgainBtn.textContent = 'FLY AGAIN';
    this.flyAgainBtn.addEventListener('click', () => this.callbacks.onRestartBattle());

    this.switchSideBtn = document.createElement('button');
    this.switchSideBtn.type = 'button';
    this.switchSideBtn.className = 'sb-btn';
    this.switchSideBtn.textContent = 'SWITCH SIDE / SHIP';
    this.switchSideBtn.addEventListener('click', () => this.callbacks.onReturnToHangar());

    endActions.append(this.flyAgainBtn, this.switchSideBtn);

    this.endCard.append(
      this.endCrestEl,
      this.endOutcomeEl,
      this.endHeadlineEl,
      this.endSubtextEl,
      statsGrid,
      endActions
    );
    this.endBackdrop.appendChild(this.endCard);

    this.element.append(this.pauseBackdrop, this.helpBackdrop, this.endBackdrop);
  }

  private adjustMusic(delta: number): void {
    const cur = this.lastSnapshot?.musicVolume ?? Number(this.musicSlider.value) / 100;
    const next = Math.round(clamp(cur + delta, 0, 1) * 100) / 100;
    this.callbacks.onMusicVolumeChange(next);
  }

  private adjustSfx(delta: number): void {
    const cur = this.lastSnapshot?.sfxVolume ?? Number(this.sfxSlider.value) / 100;
    const next = Math.round(clamp(cur + delta, 0, 1) * 100) / 100;
    this.callbacks.onSfxVolumeChange(next);
  }

  private adjustMouseSens(delta: number): void {
    const cur = this.lastSnapshot?.mouseSensitivity ?? Number(this.sensSlider.value) / 100;
    const next = Math.round(clamp(cur + delta, 0.4, 2.0) * 20) / 20;
    this.callbacks.onSetMouseSensitivity(next);
  }

  private adjustGamepadSens(delta: number): void {
    const cur =
      this.lastSnapshot?.gamepadSensitivity ?? Number(this.gpSensSlider.value) / 100;
    const next = Math.round(clamp(cur + delta, 0.4, 2.0) * 20) / 20;
    this.callbacks.onSetGamepadSensitivity(next);
  }

  private toggleGamepadPreset(): void {
    const next: GamepadPreset =
      this.currentPreset === 'modern' ? 'classic' : 'modern';
    this.callbacks.onSetGamepadPreset(next);
  }

  private applyPauseFocusHighlight(): void {
    for (let i = 0; i < this.pauseNavItems.length; i++) {
      const item = this.pauseNavItems[i];
      const active = this.pauseFocusVisible && i === this.pauseFocusIdx;
      item.el.classList.toggle('gp-focused', active);
      if (active) {
        item.el.dataset.gpFocused = 'true';
        item.el.scrollIntoView({ block: 'nearest' });
      } else {
        delete item.el.dataset.gpFocused;
      }
    }
  }

  private applyEndFocusHighlight(show: boolean): void {
    this.flyAgainBtn.classList.toggle('gp-focused', show && this.endFocusIdx === 0);
    this.switchSideBtn.classList.toggle('gp-focused', show && this.endFocusIdx === 1);
  }

  public handleMenuNav(action: MenuNavAction): void {
    const snap = this.lastSnapshot;
    if (!snap) return;

    // Help modal open
    if (snap.showHelp && snap.phase !== 'paused' && snap.phase !== 'victory' && snap.phase !== 'defeat') {
      if (action === 'back' || action === 'confirm') {
        this.callbacks.onToggleHelp();
      }
      return;
    }

    // Pause modal gamepad navigation (#85 P1)
    if (snap.phase === 'paused') {
      this.pauseFocusVisible = true;
      const total = this.pauseNavItems.length;
      const firstActionIdx = total - 3; // switch-ship, restart-battle, resume-battle
      const current = this.pauseNavItems[this.pauseFocusIdx];

      switch (action) {
        case 'up':
          if (this.pauseFocusIdx >= firstActionIdx) {
            this.pauseFocusIdx = firstActionIdx - 1;
          } else {
            this.pauseFocusIdx = (this.pauseFocusIdx - 1 + total) % total;
          }
          this.applyPauseFocusHighlight();
          break;
        case 'down':
          if (this.pauseFocusIdx === firstActionIdx - 1) {
            this.pauseFocusIdx = total - 1; // land cleanly on Resume Battle
          } else if (this.pauseFocusIdx >= firstActionIdx) {
            this.pauseFocusIdx = 0;
          } else {
            this.pauseFocusIdx = (this.pauseFocusIdx + 1) % total;
          }
          this.applyPauseFocusHighlight();
          break;
        case 'left':
          if (current.kind === 'action') {
            this.pauseFocusIdx =
              this.pauseFocusIdx > firstActionIdx ? this.pauseFocusIdx - 1 : total - 1;
            this.applyPauseFocusHighlight();
          } else {
            current.onLeft?.();
          }
          break;
        case 'right':
          if (current.kind === 'action') {
            this.pauseFocusIdx =
              this.pauseFocusIdx < total - 1 ? this.pauseFocusIdx + 1 : firstActionIdx;
            this.applyPauseFocusHighlight();
          } else {
            current.onRight?.();
          }
          break;
        case 'confirm':
          current.onConfirm?.();
          break;
        case 'back':
          this.callbacks.onResume();
          break;
      }
      return;
    }

    // Victory / Defeat modal gamepad navigation
    if (snap.phase === 'victory' || snap.phase === 'defeat') {
      switch (action) {
        case 'left':
        case 'right':
        case 'up':
        case 'down':
          this.endFocusIdx = this.endFocusIdx === 0 ? 1 : 0;
          this.applyEndFocusHighlight(true);
          break;
        case 'confirm':
          if (this.endFocusIdx === 0) {
            this.callbacks.onRestartBattle();
          } else {
            this.callbacks.onReturnToHangar();
          }
          break;
        case 'back':
          this.callbacks.onReturnToHangar();
          break;
      }
    }
  }

  public update(snapshot: HudSnapshot): void {
    this.lastSnapshot = snapshot;

    const isPaused = snapshot.phase === 'paused';
    const isEnd = snapshot.phase === 'victory' || snapshot.phase === 'defeat';
    const isHelp = snapshot.showHelp && !isPaused && !isEnd;

    this.pauseBackdrop.classList.toggle('ui-hidden', !isPaused);
    this.helpBackdrop.classList.toggle('ui-hidden', !isHelp);
    this.endBackdrop.classList.toggle('ui-hidden', !isEnd);

    if (isPaused && !this.wasPaused) {
      this.pauseFocusIdx = this.pauseNavItems.length - 1; // Resume Battle
      this.pauseFocusVisible = snapshot.gamepadConnected || snapshot.usingGamepad;
      this.applyPauseFocusHighlight();
    } else if (!isPaused && this.wasPaused) {
      this.pauseFocusVisible = false;
      this.applyPauseFocusHighlight();
    }
    this.wasPaused = isPaused;

    const preset = snapshot.gamepadPreset ?? 'modern';
    if (this.currentPreset !== preset) {
      this.currentPreset = preset;
      const html = buildControlsColumnsHtml(preset);
      this.pauseControlsWrap.innerHTML = html;
      this.helpControlsWrap.innerHTML = html;
    }

    if (isPaused) {
      const mPct = Math.round(snapshot.musicVolume * 100);
      const sPct = Math.round(snapshot.sfxVolume * 100);
      const sensVal = Math.round((snapshot.mouseSensitivity ?? 1.0) * 100);
      const gpSensVal = Math.round((snapshot.gamepadSensitivity ?? 1.0) * 100);
      const invertMouseY = snapshot.invertMouseY;
      const invertGamepadY = snapshot.invertGamepadY;
      const autoCenter = snapshot.autoCenter;
      const gpConnected = snapshot.gamepadConnected;
      const gpName = snapshot.gamepadName;
      const st = snapshot.stats;

      const pauseKey = `p:${snapshot.muted}:${mPct}:${sPct}:${sensVal}:${gpSensVal}:${invertMouseY}:${invertGamepadY}:${autoCenter}:${preset}:${gpConnected}:${gpName}:${st.score}:${st.kills}`;
      if (this.lastScreenKey !== pauseKey) {
        this.lastScreenKey = pauseKey;

        this.pauseSummaryEl.innerHTML = `SCORE <b>${st.score.toLocaleString()}</b> · KILLS <b>${st.kills}</b>`;

        this.pauseMuteBtn.innerHTML = snapshot.muted
          ? `${AUDIO_OFF_SVG} MUTED`
          : `${AUDIO_ON_SVG} AUDIO ON`;

        this.musicSlider.value = String(mPct);
        setSliderTrackPct(this.musicSlider, mPct, 0, 100);
        this.musicValEl.textContent = `${mPct}%`;

        this.sfxSlider.value = String(sPct);
        setSliderTrackPct(this.sfxSlider, sPct, 0, 100);
        this.sfxValEl.textContent = `${sPct}%`;

        this.sensSlider.value = String(sensVal);
        setSliderTrackPct(this.sensSlider, sensVal, 40, 200);
        this.sensValEl.textContent = formatSens(sensVal / 100);

        this.gpSensSlider.value = String(gpSensVal);
        setSliderTrackPct(this.gpSensSlider, gpSensVal, 40, 200);
        this.gpSensValEl.textContent = formatSens(gpSensVal / 100);

        this.invertMouseYBtn.textContent = invertMouseY ? 'INVERTED' : 'NORMAL';
        this.invertMouseYBtn.classList.toggle('active', invertMouseY);

        this.invertGamepadYBtn.textContent = invertGamepadY ? 'INVERTED' : 'NORMAL';
        this.invertGamepadYBtn.classList.toggle('active', invertGamepadY);

        this.autoCenterBtn.textContent = autoCenter ? 'GENTLE' : 'OFF';
        this.autoCenterBtn.classList.toggle('active', autoCenter);

        this.presetBtn.textContent =
          preset === 'modern' ? 'MODERN' : 'CLASSIC';
        this.presetBtn.classList.toggle('active', preset === 'modern');

        this.pauseGamepadBadge.classList.toggle('ui-hidden', !gpConnected);
        if (gpConnected) {
          const shortName = gpName
            ? gpName.replace(/\s*\(.*?\)\s*/g, '').trim().slice(0, 16) || 'CONTROLLER'
            : 'CONTROLLER';
          this.pauseGamepadLabel.textContent = shortName;
        }
      }
      return;
    }

    if (isEnd) {
      const st = snapshot.stats;
      const endKey = `e:${snapshot.phase}:${snapshot.faction}:${st.score}:${st.kills}:${st.subsystemsDestroyed}:${st.capitalShipsDestroyed}:${st.shotsFired}:${st.shotsHit}:${Math.floor(st.elapsedSeconds)}:${snapshot.gamepadConnected}`;
      if (this.lastScreenKey !== endKey) {
        this.lastScreenKey = endKey;
        const isVictory = snapshot.phase === 'victory';

        this.endCard.classList.toggle('victory', isVictory);
        this.endCard.classList.toggle('defeat', !isVictory);
        this.endCrestEl.innerHTML =
          snapshot.faction === 'light' ? AURORA_CREST_SVG : OBSIDIAN_CREST_SVG;
        this.endCrestEl.style.color = isVictory
          ? snapshot.faction === 'light'
            ? '#f5c542'
            : '#ff4558'
          : '#94a3b8';

        this.endOutcomeEl.textContent = isVictory ? 'VICTORY' : 'DEFEAT';

        const defaultHeadline = isVictory
          ? snapshot.faction === 'light'
            ? 'THE CITADEL HAS BEEN DESTROYED!'
            : 'THE AURORA ASSAULT HAS BEEN CRUSHED!'
          : snapshot.faction === 'light'
            ? 'THE AURORA FLEET HAS FALLEN!'
            : 'THE CITADEL HAS BEEN LOST!';

        const defaultSub = isVictory
          ? snapshot.faction === 'light'
            ? 'Millions of bricks scatter across space. The Aurora Fleet flies home.'
            : 'The Aurora strike is broken. The Citadel stands.'
          : snapshot.faction === 'light'
            ? 'Regroup in the hangar and launch another seam run.'
            : 'Scramble fresh squadrons and hold the perimeter.';

        this.endHeadlineEl.textContent = snapshot.victoryHeadline || defaultHeadline;
        this.endSubtextEl.textContent = snapshot.victorySubtext || defaultSub;

        const acc =
          st.shotsFired > 0
            ? `${Math.min(100, Math.round((st.shotsHit / st.shotsFired) * 100))}%`
            : '—';

        this.statScoreEl.textContent = st.score.toLocaleString();
        this.statKillsEl.textContent = String(st.kills);
        this.statNodesEl.textContent = String(
          st.subsystemsDestroyed + st.capitalShipsDestroyed
        );
        this.statAccEl.textContent = acc;
        this.statTimeEl.textContent = formatTime(st.elapsedSeconds);
        this.applyEndFocusHighlight(snapshot.gamepadConnected || snapshot.usingGamepad);
      }
      return;
    }

    if (isHelp) {
      this.lastScreenKey = `help:${preset}`;
    } else {
      this.lastScreenKey = '';
    }
  }
}
