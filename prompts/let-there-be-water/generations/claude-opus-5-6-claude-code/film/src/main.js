import { handheld, recorded } from './recorded.js';
const q = new URLSearchParams(location.search);
// ?dev=1 only builds the engine, for test jobs; otherwise the film
if (q.has('dev')) { document.body.dataset.state = 'dev'; const { App } = await import('./app.js'), [w, h] = (q.get('size') ?? '1280x582').split('x').map(Number); window.App = App; window.appReady = new App().init({ canvas: document.getElementById('c'), width: w, height: h, scale: +(q.get('scale') ?? 1), maxN: +(q.get('n') ?? 1 << 20), maxB: +(q.get('b') ?? 6144), dev_: true }).then(a => window.app = a); }
else if (handheld()) recorded('The live version needs a computer', 'It simulates the water while you watch, in Chrome or Edge on a computer with a graphics card. This is the recorded film.');
else if (!navigator.gpu) recorded('This browser can’t play the live version', 'The water is simulated while you watch, and that needs WebGPU. Open this page in Chrome or Edge on a computer with a graphics card, or watch the recorded film here.');
else (await import('./player.js')).start();
