// Draws the preview images for a list of countries. Runs on every CPU core at once.
import { workerData, parentPort } from 'node:worker_threads'; import { readFileSync, writeFileSync, mkdirSync } from 'node:fs'; import { Resvg } from '@resvg/resvg-js';
import { setFlagsFromString } from 'node:v8'; import { runInNewContext } from 'node:vm';
import { makeReceipt } from '../src/lib/receipt.ts'; import { view } from '../src/lib/view.ts'; import { wide, svg } from '../src/lib/draw.ts'; import { png } from './png.ts';
const { codes, years, s, lang, checked, thisYear, host, out, root } = workerData as any;
setFlagsFromString('--expose-gc'); const gc = runInNewContext('gc') as () => void; // each picture holds 3 MB outside the JavaScript heap, so clear up often
const font = { fontFiles: ['mono', 'mono-bold', 'sign'].map((f) => `${root}/fonts/${f}.ttf`), loadSystemFonts: false }; let n = 0;
for (const cc of codes) {
  const c = JSON.parse(readFileSync(`${root}/data/countries/${cc.toLowerCase()}.json`, 'utf8')); mkdirSync(`${out}/og/${cc.toLowerCase()}`, { recursive: true });
  for (const y of years[cc]) { const img = new Resvg(svg(wide(view(makeReceipt(c, y, lang)!, s, lang, checked, thisYear), s, host, 630)), { font }).render(); writeFileSync(`${out}/og/${cc.toLowerCase()}/${y}.png`, png(img.pixels, img.width, img.height)); if (++n % 20 === 0) { gc(); await new Promise((ok) => setImmediate(ok)); } } // the pause lets the freed memory actually go
}
parentPort!.postMessage(n);
