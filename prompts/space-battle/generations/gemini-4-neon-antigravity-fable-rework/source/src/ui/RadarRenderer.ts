import type { Faction, RadarBlip } from '../types';

/**
 * Compact 112px minimal tactical radar (bottom-left).
 * Restrained 3-color palette, no scanner sweep, no caption clutter.
 */
export class RadarRenderer {
  private readonly canvas: HTMLCanvasElement;
  private readonly ctx: CanvasRenderingContext2D | null;
  private readonly size = 112;

  constructor(canvas: HTMLCanvasElement) {
    this.canvas = canvas;
    this.ctx = canvas.getContext('2d');
    this.setupResolution();
  }

  private setupResolution(): void {
    const dpr = Math.min(window.devicePixelRatio || 1, 2);
    this.canvas.width = Math.round(this.size * dpr);
    this.canvas.height = Math.round(this.size * dpr);
    if (this.ctx) {
      this.ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    }
  }

  public draw(blips: readonly RadarBlip[], faction: Faction): void {
    const ctx = this.ctx;
    if (!ctx) return;

    const s = this.size;
    const cx = s / 2;
    const cy = s / 2;
    const r = s / 2 - 3;

    // 3-color palette: HUD pale amber (Aurora) or pale red (Obsidian), enemy red, objective amber
    const hudStroke =
      faction === 'light'
        ? 'rgba(236, 200, 122,'
        : 'rgba(242, 134, 142,';

    ctx.clearRect(0, 0, s, s);

    ctx.save();
    ctx.beginPath();
    ctx.arc(cx, cy, r, 0, Math.PI * 2);
    ctx.clip();

    // Dark translucent scope base
    ctx.fillStyle = 'rgba(5, 8, 14, 0.62)';
    ctx.fillRect(0, 0, s, s);

    // Subtle forward cone wedge (-Z = UP)
    ctx.beginPath();
    ctx.moveTo(cx, cy);
    ctx.arc(cx, cy, r, -Math.PI / 2 - 0.42, -Math.PI / 2 + 0.42);
    ctx.closePath();
    ctx.fillStyle = `${hudStroke} 0.08)`;
    ctx.fill();

    // Two thin range rings + outer rim
    ctx.strokeStyle = `${hudStroke} 0.2)`;
    ctx.lineWidth = 1;
    for (const frac of [0.5, 0.98]) {
      ctx.beginPath();
      ctx.arc(cx, cy, r * frac, 0, Math.PI * 2);
      ctx.stroke();
    }

    // Minimal crosshairs
    ctx.strokeStyle = `${hudStroke} 0.13)`;
    ctx.beginPath();
    ctx.moveTo(cx - r, cy);
    ctx.lineTo(cx + r, cy);
    ctx.moveTo(cx, cy - r);
    ctx.lineTo(cx, cy + r);
    ctx.stroke();

    // Citadel outline first
    for (const blip of blips) {
      if (blip.kind !== 'citadel') continue;
      const pos = this.projectBlip(blip.x, blip.z, cx, cy, r * 0.88);
      const dsR = Math.max(8, Math.min(24, (blip.radius ?? 0.22) * r));
      ctx.save();
      ctx.strokeStyle = `${hudStroke} 0.45)`;
      ctx.fillStyle = `${hudStroke} 0.1)`;
      ctx.lineWidth = 1;
      ctx.beginPath();
      ctx.arc(pos.x, pos.y, dsR, 0, Math.PI * 2);
      ctx.fill();
      ctx.stroke();
      ctx.restore();
    }

    // Blips (restrained 3-color palette)
    for (const blip of blips) {
      if (blip.kind === 'citadel') continue;
      const pos = this.projectBlip(blip.x, blip.z, cx, cy, r * 0.9);

      switch (blip.kind) {
        case 'enemy_capital':
          this.drawCapitalIcon(ctx, pos.x, pos.y, '#ff4558', 4.4);
          break;
        case 'ally_capital':
          this.drawCapitalIcon(ctx, pos.x, pos.y, 'rgba(220, 230, 242, 0.55)', 4.0);
          break;
        case 'enemy_fighter':
          ctx.fillStyle = '#ff4558';
          ctx.beginPath();
          ctx.arc(pos.x, pos.y, blip.isLocked ? 2.6 : 1.9, 0, Math.PI * 2);
          ctx.fill();
          break;
        case 'ally_fighter':
          ctx.fillStyle = 'rgba(218, 228, 240, 0.45)';
          ctx.beginPath();
          ctx.arc(pos.x, pos.y, 1.6, 0, Math.PI * 2);
          ctx.fill();
          break;
        case 'objective':
          ctx.save();
          ctx.translate(pos.x, pos.y);
          ctx.rotate(Math.PI / 4);
          ctx.fillStyle = '#f5b841';
          ctx.fillRect(-2.6, -2.6, 5.2, 5.2);
          ctx.restore();
          break;
      }

      if (blip.isLocked) {
        ctx.strokeStyle = '#f5b841';
        ctx.lineWidth = 1.2;
        ctx.strokeRect(pos.x - 4.4, pos.y - 4.4, 8.8, 8.8);
      }
    }

    // Center player chevron
    ctx.save();
    ctx.translate(cx, cy);
    ctx.fillStyle = faction === 'light' ? '#f5dca0' : '#f7b2b8';
    ctx.beginPath();
    ctx.moveTo(0, -4.4);
    ctx.lineTo(3.4, 3.4);
    ctx.lineTo(0, 1.5);
    ctx.lineTo(-3.4, 3.4);
    ctx.closePath();
    ctx.fill();
    ctx.restore();

    ctx.restore();
  }

  private projectBlip(
    nx: number,
    nz: number,
    cx: number,
    cy: number,
    maxR: number
  ): { x: number; y: number } {
    const len = Math.hypot(nx, nz);
    const scale = len > 1 ? 1 / len : 1;
    return {
      x: cx + nx * scale * maxR,
      y: cy + nz * scale * maxR,
    };
  }

  private drawCapitalIcon(
    ctx: CanvasRenderingContext2D,
    x: number,
    y: number,
    color: string,
    size: number
  ): void {
    ctx.save();
    ctx.translate(x, y);
    ctx.fillStyle = color;
    ctx.beginPath();
    ctx.moveTo(0, -size);
    ctx.lineTo(size * 0.8, size * 0.72);
    ctx.lineTo(-size * 0.8, size * 0.72);
    ctx.closePath();
    ctx.fill();
    ctx.restore();
  }
}
