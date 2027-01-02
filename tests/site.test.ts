// Checks every receipt's words and pictures, and the finished site in dist/ if it has been built.
import { test } from 'node:test'; import { fileURLToPath } from 'node:url'; import assert from 'node:assert/strict'; import { readFileSync, existsSync, readdirSync } from 'node:fs';
import { makeReceipt, hasYear } from '../src/lib/receipt.ts'; import { view, type View } from '../src/lib/view.ts'; import { basePath, receiptHtml } from '../src/lib/html.ts'; import { tall, wide, pair, type Pic } from '../src/lib/draw.ts'; import type { Country, IndexEntry } from '../src/lib/types.ts';
const R = fileURLToPath(new URL('..', import.meta.url)), J = (p: string) => JSON.parse(readFileSync(R + p, 'utf8')), s = J('src/i18n/en.json'), W: Record<string, number> = J('src/lib/sign-widths.json'), index: IndexEntry[] = J('data/countries/index.json');
const checked = Object.values<any>(J('data/config/sources.json')).map((x) => x.retrieved).sort().at(-1)!; // the same date the build uses
const views: View[] = []; for (const e of index) { const c: Country = J(`data/countries/${e.code.toLowerCase()}.json`); for (let y = e.years[0]; y <= e.years[1]; y++) if (hasYear(e, y)) views.push(view(makeReceipt(c, y)!, s, 'en', checked, +checked.slice(0, 4))); }
const SITE = J('site.config.json').url.replace(/\/$/, ''), HOST = [SITE.replace(/^https?:\/\/(www\.)?/, ''), 'a-fairly-long-domain-name.example'].sort((a, b) => b.length - a.length)[0];

/** Text that leaves the picture or sits on top of other text. */
function trouble(p: Pic, name: string): string[] {
  const out: string[] = [], box = p.ops.flatMap((o) => { if (o.k !== 't') return []; const w = o.o === 'sign' ? [...o.t].reduce((n, c) => n + (W[c] ?? 0.75), 0) * o.z : o.t.length * 0.6 * o.z, x = o.a === 'middle' ? o.x - w / 2 : o.a === 'end' ? o.x - w : o.x; return [{ t: o.t, a: x, b: x + w, c: o.y - o.z * 0.62, d: o.y + o.z * 0.02, z: o.z }]; });
  for (const q of box) { if (q.a < 8 || q.b > p.w - 8 || q.c < 0 || q.d > p.h) out.push(`${name}: "${q.t}" leaves the picture`); if (q.z < 11) out.push(`${name}: "${q.t}" is only ${q.z.toFixed(1)}px`); }
  for (let i = 0; i < box.length; i++) for (let j = i + 1; j < box.length; j++) { const a = box[i], b = box[j]; if (a.a < b.b - 1 && b.a < a.b - 1 && a.c < b.d - 1 && b.c < a.d - 1) out.push(`${name}: "${a.t}" on "${b.t}"`); }
  return out;
}
const report = (bad: string[]) => assert.equal(bad.length, 0, `${bad.length} problems, e.g.\n${bad.filter((_, i) => i % Math.ceil(bad.length / 12) === 0).join('\n')}`);
test(`tall pictures, all ${views.length}`, () => report(views.flatMap((v) => trouble(tall(v, s, HOST), `${v.cc} ${v.year}`))));
test('wide pictures for X', () => report(views.flatMap((v) => trouble(wide(v, s, HOST), `${v.cc} ${v.year}`))));
test('link preview pictures', () => report(views.flatMap((v) => trouble(wide(v, s, HOST, 630), `${v.cc} ${v.year}`))));
test('side-by-side pictures (each receipt next to another country)', () => report(views.flatMap((v, i) => trouble(pair(v, views[(i * 7919 + 13) % views.length], s, HOST), `${v.cc} ${v.year} pair`))));
test('posts for X fit in 280 characters and end with the question', () => report(views.filter((v) => [...v.post].length + 24 > 280 || !v.post.endsWith('What was yours?')).map((v) => v.post)));
test('no gaps or half-filled sentences in any receipt', () => report(views.flatMap((v) => { const h = receiptHtml(v, s).replace(/<[^>]+>/g, ' '); return /undefined|NaN|null|Infinity|[{}]/.test(h + v.post + v.description) ? [`${v.cc} ${v.year}: ${/.{20}(undefined|NaN|null|Infinity|[{}]).{20}/.exec(h)?.[0]}`] : []; })));
test('every receipt has the local currency in its post', () => report(views.filter((v) => !/\d/.test(v.post.replace(String(v.year), ''))).map((v) => v.post)));

const D = R + 'dist/', built = existsSync(D + 'us/1998.html') && existsSync(D + 'og/zm'), addressed = existsSync(D + 'sitemap.xml'), base = addressed ? basePath(/<loc>([^<]+)\/<\/loc>/.exec(readFileSync(D + 'sitemap.xml', 'utf8'))![1]) : ''; // a build without a site address has no link-preview tags
const meta = (h: string, p: string) => new RegExp(`<meta (?:property|name)="${p}" content="([^"]*)"`).exec(h)?.[1];
for (const [cc, name] of [['us', 'United States'], ['in', 'India'], ['de', 'Germany'], ['ng', 'Nigeria']]) test(`/${cc}/1998 has its own title and picture`, { skip: !built }, () => {
  const h = readFileSync(`${D}${cc}/1998.html`, 'utf8'); assert.equal(meta(h, 'og:title'), `What things cost in 1998: ${name}`); assert.doesNotMatch(h, /example\.com/);
  if (addressed) { assert.match(meta(h, 'og:image')!, new RegExp(`^https://[^/]+${base}/og/${cc}/1998\\.png$`)); assert.match(meta(h, 'og:url')!, new RegExp(`^https://[^/]+${base}/${cc}/1998$`)); assert.equal(meta(h, 'twitter:card'), 'summary_large_image'); }
  else for (const p of ['og:image', 'og:url', 'twitter:card']) assert.equal(meta(h, p), undefined, p);
  const png = readFileSync(`${D}og/${cc}/1998.png`); assert.deepEqual([png.readUInt32BE(16), png.readUInt32BE(20)], [1200, 630]);
});
test('a page and a picture for every receipt', { skip: !built }, () => report(views.flatMap((v) => { const p = `${v.cc.toLowerCase()}/${v.year}`; return existsSync(`${D}${p}.html`) && existsSync(`${D}og/${p}.png`) ? [] : [p]; })));
test('pages match what the browser would print', { skip: !built }, () => { for (const v of views.filter((_, i) => i % 97 === 0)) assert.ok(readFileSync(`${D}${v.cc.toLowerCase()}/${v.year}.html`, 'utf8').includes(receiptHtml(v, s, { printing: true, base })), `${v.cc} ${v.year}`); });
test('no cookies, storage or outside requests', { skip: !built }, () => {
  const js = readdirSync(D + 'a').map((f) => readFileSync(D + 'a/' + f, 'utf8')).join(''), counter: string = JSON.parse(readFileSync(new URL('../site.config.json', import.meta.url), 'utf8')).visitorCounter;
  // the visitor total may keep one note, "counted", so a browser is counted once. Nothing else may be saved, and without a counter not even that.
  const note = /localStorage\.(getItem\([`'"]counted[`'"]\)|setItem\([`'"]counted[`'"],[`'"]1[`'"]\))/g; assert.equal([...js.matchAll(note)].length, counter ? 2 : 0);
  assert.doesNotMatch(js.replace(note, ''), /document\.cookie|localStorage|sessionStorage|indexedDB|sendBeacon|XMLHttpRequest|WebSocket/);
  const connect = /connect-src ([^;"]+)/.exec(readFileSync(D + '_headers', 'utf8'))![1].trim().split(/\s+/).filter((x) => x !== "'self'"); assert.deepEqual(connect.map((x) => x.replace(/\/$/, '')), counter ? [counter.replace(/\/$/, '')] : []);
  if (counter) assert.match(readFileSync(D + 'sources.html', 'utf8'), /A one-word note saved in your browser stops us counting you twice/);
  const h = readFileSync(D + 'in/1998.html', 'utf8'); assert.doesNotMatch(h, /cloudflareinsights/); for (const m of h.matchAll(/(?:src|href)="(https?:\/\/[^/"]+)/g)) assert.ok(['https://x.com', 'https://wa.me'].includes(m[1]) || h.includes(`rel="canonical" href="${m[1]}`), m[1]);
});

