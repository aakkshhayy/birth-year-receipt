// npm run build: turns data/countries and src into a finished static site in dist/.
//   npm run build -- --only in,us,ng   builds a few countries (quick, for working on the design)
import { build } from 'vite'; import { Worker } from 'node:worker_threads'; import { availableParallelism } from 'node:os'; import { createHash } from 'node:crypto';
import { readFileSync, writeFileSync, mkdirSync, rmSync, cpSync, readdirSync, statSync } from 'node:fs'; import { transform } from 'lightningcss'; import { Resvg } from '@resvg/resvg-js';
import { fileURLToPath } from 'node:url'; import type { Country, IndexEntry } from '../src/lib/types.ts'; import { makeReceipt, hasYear } from '../src/lib/receipt.ts'; import { view } from '../src/lib/view.ts'; import { homePage, lostPage, receiptPage, sourcesPage, basePath, type Site } from '../src/lib/html.ts'; import { homePic, svg } from '../src/lib/draw.ts'; import { fill, type Strings } from '../src/lib/text.ts'; import { png } from './png.ts';
const t0 = Date.now(), root = fileURLToPath(new URL('..', import.meta.url)).replace(/[\\/]$/, ''), out = `${root}/dist`, lang = 'en';
const J = (p: string) => JSON.parse(readFileSync(`${root}/${p}`, 'utf8')), put = (p: string, d: string | Buffer) => writeFileSync(`${out}/${p}`, d);
const cfg = J('site.config.json'), s: Strings = J(`src/i18n/${lang}.json`), sources = J('data/config/sources.json');
const only = process.argv.includes('--only') ? process.argv[process.argv.indexOf('--only') + 1].toUpperCase().split(',') : null;
const url = (process.env.SITE_URL || cfg.url || '').replace(/\/$/, ''), token = process.env.CF_ANALYTICS_TOKEN || cfg.cloudflareAnalyticsToken, maxFiles = +(process.env.MAX_FILES || cfg.maxFiles);
if (token && !/^[0-9a-f]{32}$/.test(token)) throw new Error('cloudflareAnalyticsToken should be the 32-letter token from the Cloudflare dashboard');
const counter: string = process.env.VISITOR_COUNTER ?? cfg.visitorCounter ?? ''; if (counter && !/^https:\/\/[^/]+\/?$|^http:\/\/localhost:\d+\/?$/.test(counter)) throw new Error('visitorCounter should be the https address of the counter Worker, with no path');
const base = basePath(url), host = url ? url.replace(/^https?:\/\/(www\.)?/, '') : s.site, checked = Object.values<any>(sources).map((x) => x.retrieved).sort().at(-1)!, thisYear = +checked.slice(0, 4);
const index: IndexEntry[] = J('data/countries/index.json'), dataV = createHash('sha256').update(index.map((c) => readFileSync(`${root}/data/countries/${c.code.toLowerCase()}.json`)).join('')).digest('hex').slice(0, 8);

rmSync(out, { recursive: true, force: true }); mkdirSync(`${out}/data`, { recursive: true }); mkdirSync(`${out}/og`);
await build({ root, base: `${base}/`, configFile: false, logLevel: 'warn', publicDir: `${root}/public`, define: { __URL__: JSON.stringify(url), __HOST__: JSON.stringify(url ? host : ''), __CHECKED__: JSON.stringify(checked), __V__: JSON.stringify(dataV), __COUNTER__: JSON.stringify(counter) },
  build: { outDir: out, emptyOutDir: false, target: 'es2022', modulePreload: false, rolldownOptions: { input: { app: `${root}/src/client/app.ts` }, output: { entryFileNames: 'a/[name]-[hash].js', chunkFileNames: 'a/[name]-[hash].js' } } } });
const js = `${base}/a/` + readdirSync(`${out}/a`).find((f) => f.startsWith('app-'))!, css = `<style>${transform({ filename: 'style.css', code: readFileSync(`${root}/src/style.css`), minify: true }).code.toString().replaceAll('url(/', `url(${base}/`)}</style>`;
const site: Site = { url, lang, s, css, js, count: !!token, total: !!counter, checked, index };

const years: Record<string, number[]> = {}; let receipts = 0; const all: Country[] = [];
for (const e of index) {
  const k = e.code.toLowerCase(), c: Country = J(`data/countries/${k}.json`); all.push(c); cpSync(`${root}/data/countries/${k}.json`, `${out}/data/${k}.json`);
  years[e.code] = []; for (let y = e.years[0]; y <= e.years[1]; y++) if (hasYear(e, y)) years[e.code].push(y); receipts += years[e.code].length;
  if (only && !only.includes(e.code)) { years[e.code] = []; continue; }
  mkdirSync(`${out}/${k}`); for (const y of years[e.code]) put(`${k}/${y}.html`, receiptPage(site, view(makeReceipt(c, y, lang)!, s, lang, checked, thisYear)));
}
put('data/index.json', JSON.stringify(index)); put('index.html', homePage(site)); put('404.html', lostPage(site)); put('sources.html', sourcesPage(site, all, sources, receipts));
const cover = new Resvg(svg(homePic(s, host, fill(s.homeLead, { n: index.length }).replace(/^.*?\. /, ''))), { font: { fontFiles: ['mono', 'mono-bold', 'sign'].map((f) => `${root}/fonts/${f}.ttf`), loadSystemFonts: false } }).render(); put('og/home.png', png(cover.pixels, cover.width, cover.height));
if (token) { mkdirSync(`${out}/count`); for (const w of ['home', 'receipt', 'other']) put(`count/${w}.html`, `<!doctype html><meta name="robots" content="noindex"><title>${w}</title><script defer src="https://static.cloudflareinsights.com/beacon.min.js" data-cf-beacon='{"token":"${token}","spa":false}'></script>`); }
const csp = `default-src 'none'; script-src 'self'; style-src 'unsafe-inline'; font-src 'self'; img-src 'self' data: blob:; connect-src 'self'${counter ? ' ' + new URL(counter).origin : ''}; frame-src 'self'; frame-ancestors 'self'; base-uri 'none'; form-action 'self'`;
put('_headers', `/*\n  Referrer-Policy: no-referrer\n  X-Content-Type-Options: nosniff\n  Permissions-Policy: camera=(), microphone=(), geolocation=()\n  Content-Security-Policy: ${csp}\n/a/*\n  Cache-Control: public, max-age=31536000, immutable\n/f/*\n  Cache-Control: public, max-age=31536000, immutable\n/data/*\n  Cache-Control: public, max-age=86400\n/og/*\n  Cache-Control: public, max-age=86400\n${token ? `/count/*\n  ! Content-Security-Policy\n  Content-Security-Policy: default-src 'none'; script-src https://static.cloudflareinsights.com; connect-src https://cloudflareinsights.com; frame-ancestors 'self'\n` : ''}`); // only the empty counter pages may run the analytics script
put('robots.txt', `User-agent: *\nAllow: /\n${url ? `Sitemap: ${url}/sitemap.xml\n` : ''}`);
if (url) put('sitemap.xml', `<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">${['/', '/sources', ...index.flatMap((e) => years[e.code].map((y) => `/${e.code.toLowerCase()}/${y}`))].map((p) => `<url><loc>${url}${p}</loc></url>`).join('')}</urlset>`);

// preview images: share the countries out so each core gets about the same number of years
const cores = Math.max(1, availableParallelism()), jobs: string[][] = Array.from({ length: cores }, () => []), load = jobs.map(() => 0);
for (const e of [...index].sort((a, b) => years[b.code].length - years[a.code].length)) if (years[e.code].length) { const i = load.indexOf(Math.min(...load)); jobs[i].push(e.code); load[i] += years[e.code].length; }
const made = (await Promise.all(jobs.filter((j) => j.length).map((codes) => new Promise<number>((ok, no) => { const w = new Worker(new URL('./og-worker.ts', import.meta.url), { workerData: { codes, years, s, lang, checked, thisYear, host, out, root } }); w.on('message', ok); w.on('error', no); })))).reduce((a, b) => a + b, 0);

let files = 0, bytes = 0; const walk = (d: string) => { for (const f of readdirSync(d, { withFileTypes: true })) { const p = `${d}/${f.name}`; if (f.isDirectory()) walk(p); else { files++; bytes += statSync(p).size; } } }; walk(out);
console.log(`dist/: ${made} receipts, ${files.toLocaleString('en')} files, ${Math.round(bytes / 1e6)} MB, ${Math.round((Date.now() - t0) / 1000)} s`);
if (!url) console.warn('\n!! No site address set, so the pages have no link previews and no address for search engines. Do not put this build online. First put your domain in site.config.json ("url": "https://your-domain.com") or run SITE_URL=https://your-domain.com npm run build\n');
if (files > maxFiles) { console.error(`\n!! ${files} files is over the limit of ${maxFiles}. Cloudflare Pages' Free plan takes 20,000 files per site. On a paid plan set PAGES_WRANGLER_MAJOR_VERSION=4 in the project and "maxFiles": 100000 in site.config.json.\n`); process.exit(1); }
if (files > maxFiles - 100) console.warn(`   Only ${maxFiles - files} files left before Cloudflare Pages' limit for this plan (${maxFiles}).`);
