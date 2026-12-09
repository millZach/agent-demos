import { FilmApp, type FilmEvent } from './FilmApp';
import { buildTimeline } from './FilmScenes';

declare global {
  interface Window {
    __FILM__?: {
      ready: boolean;
      error: string | null;
      info: () => ReturnType<FilmApp['info']>;
      renderFrame: (i: number) => void;
      capture: (from: number, to: number, url: string) => Promise<number>;
      events: () => FilmEvent[];
      cameraTrack: () => ReturnType<FilmApp['cameraTrack']>;
      app: FilmApp;
    };
  }
}

/**
 * Film mode (`?film=1`): renders the highlight video frame by frame instead of running the game.
 * Query options: `samples` (motion-blur samples per frame), `scale` (resolution scale for drafts),
 * `seed`, `only` (comma-separated scene names to keep, for iterating on one shot), and
 * `cam=x,y,z&look=x,y,z&fov=n` (an inspection camera that overrides every shot's own).
 */
export async function bootFilm(canvas: HTMLCanvasElement, uiRoot: HTMLElement): Promise<void> {
  const q = new URLSearchParams(window.location.search);
  const scale = Number(q.get('scale') ?? 1);
  const width = Math.round((1080 * scale) / 2) * 2;
  const height = Math.round((1350 * scale) / 2) * 2;
  uiRoot.style.display = 'none';
  document.body.style.background = '#000';
  canvas.style.width = 'auto';
  canvas.style.height = '100vh';
  canvas.style.aspectRatio = `${width} / ${height}`;
  canvas.style.margin = '0 auto';

  const triple = (key: string): [number, number, number] | null => {
    const parts = q.get(key)?.split(',').map(Number);
    return parts && parts.length === 3 && parts.every(Number.isFinite) ? (parts as [number, number, number]) : null;
  };
  const camPos = triple('cam');
  const app = new FilmApp(canvas, {
    width,
    height,
    samples: Math.max(1, Number(q.get('samples') ?? 8)),
    shutter: Number(q.get('shutter') ?? 0.5),
    seed: Number(q.get('seed') ?? 20261207),
    debugCam: camPos ? { pos: camPos, look: triple('look') ?? [0, 0, 0], fov: Number(q.get('fov') ?? 50) } : null,
  });
  const only = q.get('only')?.split(',').filter(Boolean) ?? null;
  await app.init(buildTimeline(only));
  window.__FILM__ = {
    ready: true,
    error: null,
    info: () => app.info(),
    renderFrame: (i) => app.renderFrame(i),
    capture: (from, to, url) => app.capture(from, to, url),
    events: () => app.events,
    cameraTrack: () => app.cameraTrack(),
    app,
  };
  if (q.get('show')) app.renderFrame(Number(q.get('show')));
}
