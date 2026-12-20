// Minimal static server. usage: node tools/serve.mjs [port] [folder=game]   (the review link serves release/ on 8072, work in progress is game/ on 8073)
import http from 'node:http';
import fs from 'node:fs';
import path from 'node:path';
import zlib from 'node:zlib';
import { fileURLToPath } from 'node:url';

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..', process.argv[3] || 'game');
const port = Number(process.argv[2] || 8377);
const types = {
  '.html': 'text/html; charset=utf-8', '.js': 'text/javascript; charset=utf-8', '.mjs': 'text/javascript; charset=utf-8',
  '.json': 'application/json', '.glb': 'model/gltf-binary', '.png': 'image/png', '.jpg': 'image/jpeg',
  '.webp': 'image/webp', '.hdr': 'application/octet-stream', '.mp3': 'audio/mpeg', '.ogg': 'audio/ogg',
  '.wav': 'audio/wav', '.css': 'text/css', '.wasm': 'application/wasm',
};
const packed = new Map(); // gzipped files by name and time
http.createServer((req, res) => {
  let p = decodeURIComponent(new URL(req.url, 'http://x').pathname);
  if (p.endsWith('/')) p += 'index.html';
  const file = path.normalize(path.join(root, p));
  if (!file.startsWith(root)) { res.writeHead(403).end(); return; }
  fs.readFile(file, (err, data) => {
    if (err) { res.writeHead(404).end('not found'); return; }
    const head = { 'Content-Type': types[path.extname(file)] || 'application/octet-stream', 'Cache-Control': 'no-cache' };
    // code, models and the height map shrink a lot; pictures and sound are already packed
    if (/\.(js|mjs|json|html|css|bin|glb|hdr)$/.test(file) && /gzip/.test(req.headers['accept-encoding'] || '')) {
      const key = file + fs.statSync(file).mtimeMs;
      if (!packed.has(key)) packed.set(key, zlib.gzipSync(data, { level: 6 }));
      head['Content-Encoding'] = 'gzip';
      res.writeHead(200, head).end(packed.get(key));
      return;
    }
    // an iPhone only plays songs from a server that hands out pieces of a file
    head['Accept-Ranges'] = 'bytes';
    const r = /^bytes=(\d*)-(\d*)$/.exec(req.headers.range || '');
    if (r && (r[1] || r[2])) {
      const from = r[1] ? +r[1] : Math.max(0, data.length - +r[2]), to = r[1] && r[2] ? Math.min(+r[2], data.length - 1) : data.length - 1;
      if (from > to) { res.writeHead(416, { 'Content-Range': `bytes */${data.length}` }).end(); return; }
      res.writeHead(206, { ...head, 'Content-Range': `bytes ${from}-${to}/${data.length}` }).end(data.subarray(from, to + 1));
      return;
    }
    res.writeHead(200, head).end(data);
  });
}).listen(port, '127.0.0.1', () => console.log('serving', root, 'on', port, 'pid', process.pid));
