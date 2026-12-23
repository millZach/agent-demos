import { genesis } from './genesis.js'; import { face } from './face.js'; import { ocean } from './ocean.js'; import { wave } from './wave.js'; import { part } from './part.js'; import { cosmos } from './cosmos.js';
const list = [genesis, face, ocean, wave, part, cosmos]; let at = 0; for (const a of list) { a.at = at; at += a.len; }
export const ACTS = list;
