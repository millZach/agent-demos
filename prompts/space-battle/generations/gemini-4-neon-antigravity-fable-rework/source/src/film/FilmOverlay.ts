import * as THREE from 'three';
import fontUrl from '../ui/fonts/Oxanium.woff2?url';
import { clamp01, easeOutCubic, easeOutExpo, smoother } from './curves';

/**
 * Typography for the film, drawn on a 2D canvas and composited after tone mapping so text stays
 * pure white and razor sharp regardless of exposure, bloom or grain underneath.
 */

const FAMILY = 'FilmOxanium';

export async function loadFilmFont(): Promise<void> {
  const face = new FontFace(FAMILY, `url(${fontUrl})`, { weight: '200 800' });
  await face.load();
  document.fonts.add(face);
  await document.fonts.ready;
}

export interface CaptionStyle {
  /** Vertical centre as a fraction of frame height. */
  y?: number;
  size?: number;
  /** Small label above the line, e.g. "01". */
  kicker?: string;
  accent?: string;
}

export class FilmOverlay {
  readonly canvas: HTMLCanvasElement;
  readonly texture: THREE.CanvasTexture;
  private readonly ctx: CanvasRenderingContext2D;
  private drew = false;
  private wasEmpty = true;

  constructor(readonly width: number, readonly height: number) {
    this.canvas = document.createElement('canvas');
    this.canvas.width = width;
    this.canvas.height = height;
    const ctx = this.canvas.getContext('2d');
    if (!ctx) throw new Error('2D canvas unavailable');
    this.ctx = ctx;
    this.texture = new THREE.CanvasTexture(this.canvas);
    // Values are already display-referred: sample them untouched.
    this.texture.colorSpace = THREE.NoColorSpace;
    this.texture.generateMipmaps = false;
    this.texture.minFilter = THREE.LinearFilter;
    this.texture.magFilter = THREE.LinearFilter;
  }

  begin(): void {
    if (!this.wasEmpty) this.ctx.clearRect(0, 0, this.width, this.height);
    this.drew = false;
  }

  /** Returns true when the overlay has content this frame. */
  end(): boolean {
    if (this.drew || !this.wasEmpty) this.texture.needsUpdate = true;
    this.wasEmpty = !this.drew;
    return this.drew;
  }

  private spaced(text: string, x: number, y: number, spacing: number): void {
    const ctx = this.ctx as CanvasRenderingContext2D & { letterSpacing?: string };
    ctx.letterSpacing = `${spacing.toFixed(2)}px`;
    // Letter spacing adds a trailing gap after the last glyph: shift half of it to stay centred.
    ctx.fillText(text, x + spacing / 2, y);
  }

  /**
   * A one-line caption that tracks in (letter spacing settles while it fades up and rises) and
   * fades out. `t` is film time within the shot, in seconds.
   */
  caption(text: string, t: number, t0: number, t1: number, style: CaptionStyle = {}): void {
    const inDur = 0.42;
    const outDur = 0.26;
    if (t <= t0 || t >= t1) return;
    const a = Math.min(clamp01((t - t0) / inDur), clamp01((t1 - t) / outDur));
    const alpha = smoother(a);
    if (alpha <= 0.002) return;
    const e = easeOutExpo((t - t0) / 0.7);
    const ctx = this.ctx;
    const size = style.size ?? 54;
    const cx = this.width / 2;
    const cy = this.height * (style.y ?? 0.815) + (1 - e) * 16;
    const accent = style.accent ?? '#5fe0ff';
    this.drew = true;

    ctx.save();
    ctx.textAlign = 'center';
    ctx.textBaseline = 'middle';

    // Soft dark bed keeps the line legible over bright explosions without a hard box.
    const bed = ctx.createRadialGradient(cx, cy, 0, cx, cy, this.width * 0.56);
    bed.addColorStop(0, `rgba(2, 5, 12, ${0.5 * alpha})`);
    bed.addColorStop(1, 'rgba(2, 5, 12, 0)');
    ctx.save();
    ctx.translate(cx, cy);
    ctx.scale(1, 0.22);
    ctx.translate(-cx, -cy);
    ctx.fillStyle = bed;
    ctx.fillRect(0, cy - this.width, this.width, this.width * 2);
    ctx.restore();

    ctx.globalAlpha = alpha;
    ctx.font = `600 ${size}px ${FAMILY}`;
    const spacing = size * (0.13 + 0.3 * (1 - e));
    ctx.shadowColor = 'rgba(0, 8, 20, 0.85)';
    ctx.shadowBlur = 18;
    ctx.fillStyle = '#ffffff';
    this.spaced(text, cx, cy, spacing);
    ctx.shadowBlur = 0;

    // Accent rule that draws outward from the centre.
    const ruleW = 150 * easeOutCubic((t - t0) / 0.55);
    ctx.fillStyle = accent;
    ctx.fillRect(cx - ruleW / 2, cy + size * 0.78, ruleW, 3);

    if (style.kicker) {
      ctx.font = `500 ${Math.round(size * 0.36)}px ${FAMILY}`;
      ctx.fillStyle = accent;
      this.spaced(style.kicker, cx, cy - size * 0.92, size * 0.2);
    }
    ctx.restore();
  }

  /**
   * End card. `p` runs 0 to 1 as the title arrives; `out` runs 0 to 1 as it clears for the loop.
   */
  endCard(title: string, subtitle: string, p: number, out: number): void {
    const alpha = smoother(clamp01(p / 0.5)) * (1 - smoother(out));
    if (alpha <= 0.002) return;
    const ctx = this.ctx;
    const cx = this.width / 2;
    const cy = this.height * 0.46;
    const e = easeOutExpo(p);
    this.drew = true;

    ctx.save();
    ctx.textAlign = 'center';
    ctx.textBaseline = 'middle';

    const bed = ctx.createRadialGradient(cx, cy, 0, cx, cy, this.width * 0.75);
    bed.addColorStop(0, `rgba(1, 3, 9, ${0.62 * alpha})`);
    bed.addColorStop(1, 'rgba(1, 3, 9, 0)');
    ctx.fillStyle = bed;
    ctx.fillRect(0, 0, this.width, this.height);

    ctx.globalAlpha = alpha;
    const size = 132;
    ctx.font = `800 ${size}px ${FAMILY}`;
    const spacing = size * (0.085 + 0.2 * (1 - e));
    ctx.shadowColor = 'rgba(70, 210, 255, 0.55)';
    ctx.shadowBlur = 44;
    ctx.fillStyle = '#ffffff';
    const words = title.split(' ');
    if (words.length === 2) {
      this.spaced(words[0], cx, cy - size * 0.52, spacing);
      this.spaced(words[1], cx, cy + size * 0.52, spacing);
    } else {
      this.spaced(title, cx, cy, spacing);
    }
    ctx.shadowBlur = 0;

    // Twin accent rules: Aurora teal above, Obsidian ember below.
    const ruleW = 420 * easeOutCubic(p / 0.8);
    ctx.fillStyle = '#5fe0ff';
    ctx.fillRect(cx - ruleW / 2, cy - size * 1.2, ruleW, 4);
    ctx.fillStyle = '#ff5a2a';
    ctx.fillRect(cx - ruleW / 2, cy + size * 1.2 - 4, ruleW, 4);

    const subAlpha = smoother(clamp01((p - 0.25) / 0.5));
    ctx.globalAlpha = alpha * subAlpha;
    ctx.font = `500 34px ${FAMILY}`;
    ctx.fillStyle = '#dff6ff';
    ctx.shadowColor = 'rgba(0, 8, 20, 0.9)';
    ctx.shadowBlur = 14;
    this.spaced(subtitle, cx, cy + size * 1.2 + 62, 34 * 0.3);
    ctx.restore();
  }
}
