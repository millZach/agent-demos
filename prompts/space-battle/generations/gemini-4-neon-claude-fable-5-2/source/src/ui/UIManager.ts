import './styles.css';
import type {
  Faction,
  HudSnapshot,
  MenuNavAction,
  UiCallbacks,
  UIManagerApi,
} from '../types';
import { HangarUI } from './HangarUI';
import { HudUI } from './HudUI';
import { ScreensUI } from './ScreensUI';

declare global {
  interface Window {
    __SPACE_BATTLE_UI__?: {
      setTrailerCaption: (text: string, alpha?: number) => void;
      setEndCardProgress: (t: number) => void;
    };
  }
}

export class UIManager implements UIManagerApi {
  private readonly rootEl: HTMLElement;
  private readonly hangarUI: HangarUI;
  private readonly hudUI: HudUI;
  private readonly screensUI: ScreensUI;
  private readonly captureCaptionEl: HTMLDivElement;
  private readonly captureCaptionTextEl: HTMLSpanElement;
  private readonly captureEndCardEl: HTMLDivElement;

  private lastFaction: Faction | null = null;
  private cursorHidden = false;
  private disposed = false;

  constructor(rootEl: HTMLElement, callbacks: UiCallbacks) {
    this.rootEl = rootEl;
    this.rootEl.innerHTML = '';

    this.hangarUI = new HangarUI(callbacks);
    this.hudUI = new HudUI(callbacks);
    this.screensUI = new ScreensUI(callbacks);

    // Bold X-feed top-third beat caption overlay (strictly capture-only; invisible unless populated + --caption-alpha > 0)
    this.captureCaptionEl = document.createElement('div');
    this.captureCaptionEl.className = 'capture-beat-caption';
    this.captureCaptionEl.dataset.el = 'trailer-caption';
    this.captureCaptionTextEl = document.createElement('span');
    this.captureCaptionTextEl.className = 'capture-beat-caption-text';
    this.captureCaptionTextEl.dataset.el = 'trailer-caption-text';
    this.captureCaptionEl.appendChild(this.captureCaptionTextEl);

    // Minimal cinematic end card overlay (hidden unless body.capture-end-card is toggled by capture script)
    this.captureEndCardEl = document.createElement('div');
    this.captureEndCardEl.className = 'capture-end-overlay';
    this.captureEndCardEl.dataset.uiSection = 'capture-end-card';
    this.captureEndCardEl.innerHTML = `
      <div class="capture-end-scrim"></div>
      <div class="capture-end-content">
        <h1 class="capture-end-title">SPACE BATTLE</h1>
        <div class="capture-end-divider"></div>
        <div class="capture-end-sub">10 PLAYABLE SHIPS · BUILT WITH THREE.JS</div>
      </div>
    `;

    this.rootEl.append(
      this.hangarUI.element,
      this.hudUI.element,
      this.screensUI.element,
      this.captureCaptionEl,
      this.captureEndCardEl
    );

    // Expose deterministic capture-only UI helpers (safe no-op in normal gameplay)
    window.__SPACE_BATTLE_UI__ = {
      setTrailerCaption: (text: string, alpha = 1) => {
        const clamped = Math.max(0, Math.min(1, Number.isFinite(alpha) ? alpha : 0));
        this.captureCaptionTextEl.textContent = text;
        document.documentElement.style.setProperty('--caption-alpha', clamped.toFixed(4));
        this.captureCaptionEl.classList.toggle('active', Boolean(text.trim()) && clamped > 0.001);
      },
      setEndCardProgress: (t: number) => {
        const clamped = Math.max(0, Math.min(1, Number.isFinite(t) ? t : 1));
        document.documentElement.style.setProperty('--endcard-t', clamped.toFixed(4));
      },
    };
  }

  public handleMenuNav(action: MenuNavAction): void {
    if (this.disposed) return;
    this.screensUI.handleMenuNav(action);
  }

  public render(snapshot: HudSnapshot): void {
    if (this.disposed) return;

    if (this.lastFaction !== snapshot.faction) {
      this.lastFaction = snapshot.faction;
      this.rootEl.classList.toggle('faction-light', snapshot.faction === 'light');
      this.rootEl.classList.toggle('faction-dark', snapshot.faction === 'dark');
    }

    const inHangar = snapshot.phase === 'hangar';
    const showHud = snapshot.phase === 'playing' || snapshot.phase === 'paused';

    // Hide OS cursor during active play so virtual flight cursor in ring owns aim (#32 U1)
    const shouldHideCursor = snapshot.phase === 'playing' && !snapshot.showHelp;
    if (this.cursorHidden !== shouldHideCursor) {
      this.cursorHidden = shouldHideCursor;
      document.body.classList.toggle('sb-cursor-hidden', shouldHideCursor);
    }

    this.hangarUI.setVisible(inHangar);
    this.hudUI.setVisible(showHud);

    if (inHangar) {
      this.hangarUI.update(snapshot);
    }
    if (showHud) {
      this.hudUI.update(snapshot);
    }

    this.screensUI.update(snapshot);
  }

  public dispose(): void {
    if (this.disposed) return;
    this.disposed = true;
    this.hangarUI.dispose();
    document.body.classList.remove('sb-cursor-hidden');
    document.documentElement.style.removeProperty('--caption-alpha');
    document.documentElement.style.removeProperty('--endcard-t');
    delete window.__SPACE_BATTLE_UI__;
    this.rootEl.innerHTML = '';
    this.rootEl.classList.remove('faction-light', 'faction-dark');
  }
}
