// npm run preview: serves dist/ the way GitHub Pages and Cloudflare Pages do (addresses without .html, 404.html, the headers in _headers, compression).
import { createServer } from 'node:http'; import { readFileSync, existsSync, statSync } from 'node:fs'; import { brotliCompressSync, constants } from 'node:zlib'; import { join, normalize } from 'node:path'; import { fileURLToPath } from 'node:url';
const dist = fileURLToPath(new URL('../dist', import.meta.url)), port = +(process.env.PORT || 4173), T: Record<string, string> = { html: 'text/html; charset=utf-8', js: 'text/javascript', json: 'application/json', css: 'text/css', svg: 'image/svg+xml', png: 'image/png', woff2: 'font/woff2', txt: 'text/plain', xml: 'application/xml' };
const rules: [RegExp, [string, string][]][] = []; for (const l of readFileSync(join(dist, '_headers'), 'utf8').split('\n')) if (/^\//.test(l)) rules.push([new RegExp('^' + l.trim().replace('*', '.*') + '$'), []]); else if (l.trim()) { if (l.trim().startsWith('! ')) { rules.at(-1)![1].push([l.trim().slice(2), '']); continue; } const [k, ...v] = l.trim().split(':'); rules.at(-1)![1].push([k, v.join(':').trim()]); }
const base = new URL(/rel="canonical" href="([^"]+)"/.exec(readFileSync(join(dist, 'index.html'), 'utf8'))?.[1] ?? 'http://x/').pathname.replace(/\/$/, ''); // the folder the site is built for
createServer((q, r) => {
  const full = decodeURIComponent(new URL(q.url!, 'http://x').pathname); if (!full.startsWith(base + '/')) { r.writeHead(302, { location: base + '/' }); return r.end(); }
  const p = full.slice(base.length), safe = normalize(p).replace(/^(\.\.[/\\])+/, ''), isFile = (f: string) => existsSync(f) && statSync(f).isFile();
  if (safe.endsWith('.html')) { r.writeHead(308, { location: base + (safe.replace(/(index)?\.html$/, '') || '/') }); return r.end(); }
  const hit = [join(dist, safe), join(dist, safe + '.html'), join(dist, safe, 'index.html')].find(isFile), f = hit ?? join(dist, '404.html'), ext = f.split('.').pop()!; let body = readFileSync(f);
  for (const [re, h] of rules) if (re.test(p)) for (const [k, v] of h) if (v) r.setHeader(k, v); else r.removeHeader(k); if (!r.hasHeader('cache-control')) r.setHeader('cache-control', 'public, max-age=0, must-revalidate'); r.setHeader('content-type', T[ext] ?? 'application/octet-stream');
  if (/html|js|json|css|svg|txt|xml/.test(ext) && /\bbr\b/.test(String(q.headers['accept-encoding']))) { body = brotliCompressSync(body, { params: { [constants.BROTLI_PARAM_QUALITY]: 5 } }); r.setHeader('content-encoding', 'br'); }
  r.setHeader('content-length', body.length); r.writeHead(hit ? 200 : 404); r.end(q.method === 'HEAD' ? undefined : body);
}).listen(port, () => console.log(`http://localhost:${port}${base}/`));
