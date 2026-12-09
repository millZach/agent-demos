const canvas = document.getElementById('game-canvas') as HTMLCanvasElement | null;
const uiRoot = document.getElementById('ui-root') as HTMLElement | null;

if (!canvas || !uiRoot) {
  throw new Error('Missing #game-canvas or #ui-root elements in index.html');
}

if (new URLSearchParams(window.location.search).has('film')) {
  // Film mode renders the highlight video offline; the game itself never starts.
  void import('./film/index').then(({ bootFilm }) =>
    bootFilm(canvas, uiRoot).catch((err: unknown) => {
      console.error(err);
      (window as unknown as { __FILM_ERROR__?: string }).__FILM_ERROR__ = String((err as Error)?.stack ?? err);
    })
  );
} else {
  void import('./engine/GameApp').then(({ GameApp }) => {
    const app = new GameApp(canvas, uiRoot);
    window.addEventListener('beforeunload', () => {
      app.dispose();
    });
  });
}
