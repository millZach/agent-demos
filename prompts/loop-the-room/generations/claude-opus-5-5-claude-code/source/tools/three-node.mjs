// Lets Node load the game's own three.js copy. Imported by the other tools.
import { registerHooks } from 'node:module';
registerHooks({ resolve: (s, c, n) => (s === 'three' ? { url: new URL('../game/lib/three.module.js', import.meta.url).href, shortCircuit: true } : n(s, c)) });
