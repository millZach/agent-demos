// Joins src/*.js into one self-contained, self-animating SVG.
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const dir = path.dirname(fileURLToPath(import.meta.url));

export function build() {
  const read = (n) => fs.readFileSync(path.join(dir, 'src', n + '.js'), 'utf8');
  /* the world has its own helpers, so it lives in its own scope */
  const world = `const World = (() => {\n${['wcore', 'wbits', 'world', 'wapi'].map(read).join('\n')}\n})();`;
  const js = [world, ...['lib', 'bike', 'bird', 'main'].map(read)].join('\n');
  if (js.includes(']]>')) throw new Error('script contains the CDATA terminator');
  const svg = `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1920 1080" width="100%" height="100%" preserveAspectRatio="xMidYMid meet" style="display:block">
<title>A pelican riding a bicycle</title>
<script type="text/ecmascript"><![CDATA[
(() => {
'use strict';
${js}
})();
]]></script>
</svg>
`;
  fs.writeFileSync(path.join(dir, 'pelican.svg'), svg);
  return svg.length;
}

if (process.argv[1] && path.resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  console.log('pelican.svg', build(), 'bytes');
}
