// Pictures of a receipt as a list of simple shapes, so the same layout works in the browser (canvas) and at build time (SVG).
import type { View, Row } from './view.ts'; import { fill, type Strings } from './text.ts'; import { code128 } from './barcode.ts'; import W from './sign-widths.json' with { type: 'json' };
type Font = 'mono' | 'bold' | 'sign';
export type Op = { k: 'r'; x: number; y: number; w: number; h: number; f: string } | { k: 'p'; d: [number, number][]; f: string } | { k: 't'; x: number; y: number; t: string; z: number; f: string; o: Font; a: 'start' | 'middle' | 'end' };
export interface Pic { w: number; h: number; ops: Op[] }
const FIELD = '#ff6b2c', INK = '#17120f', PAPER = '#ffffff', SOFT = '#6a625c', MARK = '#ffe83d', CASE = '#24201e';
const signW = (t: string, z: number) => [...t].reduce((s, c) => s + ((W as Record<string, number>)[c] ?? 0.75), 0) * z;
const fit = (t: string, max: number, z: number, min = 18) => Math.max(min, Math.min(z, (z * max) / signW(t, z)));
const wrap = (t: string, n: number): string[] => { const out: string[] = []; for (const w of t.split(' ')) { const l = out.at(-1); if (l !== undefined && (l + ' ' + w).length <= n) out[out.length - 1] = l + ' ' + w; else out.push(w); } return out; };

class Pen {
  ops: Op[] = []; k: number; dx: number; dy: number;
  constructor(k = 1, dx = 0, dy = 0) { this.k = k; this.dx = dx; this.dy = dy; }
  r(x: number, y: number, w: number, h: number, f: string) { this.ops.push({ k: 'r', x: x * this.k + this.dx, y: y * this.k + this.dy, w: w * this.k, h: h * this.k, f }); }
  t(t: string, x: number, y: number, z: number, o: Font = 'mono', f = INK, a: 'start' | 'middle' | 'end' = 'start') { this.ops.push({ k: 't', t, x: x * this.k + this.dx, y: y * this.k + this.dy, z: z * this.k, o, f, a }); }
  poly(d: [number, number][], f: string) { this.ops.push({ k: 'p', d: d.map(([x, y]) => [x * this.k + this.dx, y * this.k + this.dy]), f }); }
  dash(x: number, y: number, w: number, z = 26) { this.t('-'.repeat(Math.floor(w / (z * 0.6))), x + w / 2, y, z, 'mono', SOFT, 'middle'); }
  /** white paper with a torn bottom edge */
  paper(x: number, y: number, w: number, h: number, tear = 16) {
    const n = Math.round(w / tear), s = w / n, d: [number, number][] = [[x, y], [x + w, y]];
    for (let i = n; i > 0; i--) d.push([x + i * s, y + h - tear / 2], [x + (i - 0.5) * s, y + h]); d.push([x, y + h - tear / 2]); this.poly(d, PAPER);
  }
  bars(text: string, x: number, y: number, w: number, h: number) { const b = code128(text), u = w / b.reduce((p, c) => p + c, 0); let at = x; b.forEach((n, i) => { if (!(i % 2)) this.r(at, y, n * u, h, INK); at += n * u; }); }
  /** one receipt line; returns the y below it */
  row(r: Row, x: number, y: number, w: number, z: number, o: { date?: boolean; mark?: boolean } = {}): number {
    const u = z * 0.6, m = /^(\S+) (\w+×)$/.exec(r.times), tz = m ? z * 1.15 : z * 1.45, tw = m ? Math.max(signW(m[1], tz), signW(m[2], z * 0.72)) : signW(r.times, tz);
    const names = wrap(r.peg ? r.name + ' †' : r.old ? `${r.name}, ${r.date}` : r.name, Math.floor((w - tw - u * 2) / u)), top = y, py = y + z * (names.length * 1.18 + 1.12), next = py + z * 0.86;
    if (o.mark !== false && r.top) this.r(x - z * 0.4, top - z * 0.12, w + z * 0.8, next - top - z * 0.24, MARK);
    names.forEach((n, i) => this.t(n, x, y + z * (0.95 + i * 1.18), z));
    const pz = Math.min(z, (w - tw - u) / ((r.then.length + r.now.length + 3) * 0.6)), pu = pz * 0.6; // very long prices get smaller type rather than running into the multiple
    this.t(r.then, x, py, pz); const at = x + (r.then.length + 1) * pu; this.t('→', at, py, pz, 'mono', SOFT); this.t(r.now, at + pu * 2, py, pz, 'bold');
    const end = at + pu * (3 + r.now.length); if (o.date !== false && !r.old && end + r.date.length * u * 0.72 < x + w - tw - u) this.t(r.date, end, py, z * 0.72, 'mono', SOFT);
    const mid = (top + next - z * 0.36) / 2;
    if (m) { this.t(m[1], x + w, mid + z * 0.1, tz, 'sign', INK, 'end'); this.t(m[2], x + w, mid + z * 0.95, z * 0.72, 'sign', INK, 'end'); } else this.t(r.times, x + w, mid + tz * 0.36, tz, 'sign', INK, 'end');
    return next;
  }
}
function tallBody(p: Pen, v: View, s: Strings): number {
  const X = 56, C = 470, WID = 828; let y = 150;
  p.t(v.shop, C, y, fit(v.shop, WID, 100), 'sign', INK, 'middle'); y += 54; p.t(v.branch, C, y, Math.min(36, WID / v.branch.length / 0.6), 'bold', INK, 'middle'); y += 42; p.t(fill(s.serial, { serial: v.serial }) + '  ' + v.checked, C, y, 23, 'mono', SOFT, 'middle');
  for (const l of v.currencies ? wrap(v.currencies, 52) : []) { y += 36; p.t(l, C, y, 25, 'bold', INK, 'middle'); }
  y += 42; p.dash(X, y, WID); y += 18;
  for (const r of v.rows) y = p.row(r, X, y, WID, 31);
  if (v.rows.some((r) => r.peg)) { y += 24; p.t('† ' + s.pegged, X, y, 22, 'mono', SOFT); }
  y += 26; p.dash(X, y, WID);
  if (v.basket) {
    y += 46; p.t(v.basket.label, X, y, 29, 'bold'); y += 48; p.t(String(v.year), X, y, 34); p.t(v.basket.then, X + WID, y, 34, 'mono', INK, 'end'); y += 58; p.t(s.now.toUpperCase(), X, y, 50, 'bold'); p.t(v.basket.now, X + WID, y, 50, 'bold', INK, 'end');
    y += 28; const z = fit(v.basket.times, 600, 96); p.r(X, y, WID, 122, INK); p.t(v.basket.times, C, y + 61 + z * 0.36, z, 'sign', PAPER, 'middle'); y += 122;
  }
  if (v.cpi) for (const l of wrap(v.cpi.text, v.basket ? 46 : 34)) { y += v.basket ? 40 : 54; p.t(l, C, y, v.basket ? 29 : 40, v.basket ? 'mono' : 'bold', INK, 'middle'); }
  y += 40; p.bars(v.cc + v.year, C - 230, y, 460, 84); y += 84 + 48; for (const l of wrap(v.joke, 48)) { p.t(l, C, y, 28, 'mono', INK, 'middle'); y += 36; }
  return y + 26;
}
export function tall(v: View, s: Strings, host: string): Pic {
  const w = 1080, h = 1920, room = h - 118 - 128, need = tallBody(new Pen(), v, s), k = Math.min(1, room / need), x = (w - 940 * k) / 2, bg = new Pen();
  bg.r(0, 0, w, h, FIELD); const top = need * k < room - 90 ? 118 + (room - need * k) * 0.3 : 118, p = new Pen(k, x, top);
  p.paper(0, 0, 940, need); tallBody(p, v, s); bg.r(0, 0, w, top - 34, CASE); bg.r(x - 26, top - 34, 940 * k + 52, 34, '#0b0908');
  const f = new Pen(); f.t(s.yours, w / 2, h - 66, 44, 'sign', INK, 'middle'); f.t(host, w / 2, h - 22, 30, 'bold', INK, 'middle');
  return { w, h, ops: [...bg.ops, ...p.ops, ...f.ops] };
}
/** The few lines worth showing when there is no room for all of them: the biggest jump of all, then everyday items by size of jump. */
const pick = (v: View, n: number) => { const by = (a: Row, b: Row) => b.n - a.n, top = v.rows.filter((r) => r.top).sort(by), ids = new Set([...new Set([...top.slice(0, 1), ...v.rows.filter((r) => r.retail && !r.hint).sort(by), ...top, ...v.rows])].slice(0, n).map((r) => r.id)); return v.rows.filter((r) => ids.has(r.id)); };
/** '(world price)' and the like move out of the way when space is tight */
const short = (r: Row): Row => ({ ...r, name: r.name.replace(/ \((world price|not a salary)\)$/, '') });
export function wide(v: View, s: Strings, host: string, h = 675, max = 4): Pic {
  const w = 1200, p = new Pen(), px = 60, pw = 640, X = px + 34, WID = pw - 68; p.r(0, 0, w, h, FIELD); p.r(px - 24, 0, pw + 48, 26, CASE); p.r(px - 10, 26, pw + 20, 10, '#0b0908');
  const long = v.rows.some((r) => r.times.length > 8 || r.then.length + r.now.length > 26), rows = pick(v, max), z = long ? 23 : 26; let y = 60; const body = new Pen();
  for (const r of rows) y = body.row(r, X, y, WID, z, { date: false }) + 7;
  const left = v.rows.length - rows.length; if (left > 0) { body.t(fill(s.more, { n: left }), X, y + 14, 19, 'mono', SOFT); y += 26; }
  if (rows.some((r) => r.peg)) { body.t('† ' + s.pegged, X, y + 14, 19, 'mono', SOFT); y += 26; }
  y += 14; body.dash(X, y, WID, 22); y += 16;
  if (v.basket) { body.r(X, y, WID, 92, INK); body.t(s.basketShort, X + 18, y + 34, 21, 'bold', PAPER); body.t(`${v.basket.then} → ${v.basket.now}`, X + 18, y + 68, Math.min(27, 370 / ((v.basket.then.length + v.basket.now.length + 3) * 0.6)), 'mono', PAPER); const tz = fit(v.basket.times, 150, 54); body.t(v.basket.times, X + WID - 16, y + 46 + tz * 0.36, tz, 'sign', MARK, 'end'); y += 92; }
  else if (v.cpi) for (const l of wrap(v.cpi.text, 37)) { y += 32; body.t(l, X, y, 25, 'bold'); }
  if (y > h - 46 && max > 2) return wide(v, s, host, h, max - 1);
  const ph = y - 36 + 38; p.paper(px, 36, pw, ph); p.ops.push(...body.ops);
  const cx = 958, cw = 420, mid = h / 2 - 12; p.t(String(v.year), cx, mid - 40, fit(String(v.year), cw, 190), 'sign', INK, 'middle');
  const words = signW(v.country, 60) > cw && v.country.includes(' ') ? balance(v.country) : [v.country], cz = Math.min(...words.map((l) => fit(l, cw, 60))); words.forEach((l, i) => p.t(l, cx, mid + 34 + i * cz * 1.08, cz, 'sign', INK, 'middle'));
  const by = mid + 34 + (words.length - 1) * cz * 1.08 + 44; p.r(cx - 190, by, 380, 66, INK); p.t(s.yours, cx, by + 45, fit(s.yours, 330, 34), 'sign', PAPER, 'middle'); p.t(host, cx, h - 30, Math.min(25, cw / host.length / 0.6), 'bold', INK, 'middle');
  return { w, h, ops: p.ops };
}
function balance(t: string): string[] { const a = t.split(' '); let best = [t], b = 1e9; for (let i = 1; i < a.length; i++) { const l = [a.slice(0, i).join(' '), a.slice(i).join(' ')], m = Math.max(...l.map((x) => signW(x, 1))); if (m < b) [best, b] = [l, m]; } return best; }
/** Two receipts next to each other */
export function pair(a: View, b: View, s: Strings, host: string): Pic {
  const w = 1200, h = 675, p = new Pen(); p.r(0, 0, w, h, FIELD);
  [a, b].forEach((v, i) => {
    const x = i ? 620 : 40, pw = 540, X = x + 28, WID = pw - 56; p.r(x - 14, 0, pw + 28, 24, CASE); p.r(x - 6, 24, pw + 12, 8, '#0b0908');
    const q = new Pen(); q.t(String(v.year), X, 106, 62, 'sign'); q.t(v.country, X + WID, 104, Math.min(28, (WID - signW(String(v.year), 62) - 20) / v.country.length / 0.6), 'bold', INK, 'end'); let y = 128;
    for (const r of pick(v, 3)) y = q.row(short(r), X, y, WID, r.times.length > 8 || r.then.length + r.now.length > 24 ? 20 : 24, { date: false }) + 8;
    if (pick(v, 3).some((r) => r.peg)) { q.t('† ' + s.pegged, X, y + 12, 17, 'mono', SOFT); y += 20; }
    y += 8; if (v.basket) { q.r(X, y, WID, 84, INK); q.t(s.basketShort, X + 16, y + 32, 20, 'bold', PAPER); q.t(`${v.basket.then} → ${v.basket.now}`, X + 16, y + 62, Math.min(23, 300 / ((v.basket.then.length + v.basket.now.length + 3) * 0.6)), 'mono', PAPER); const tz = fit(v.basket.times, 130, 46); q.t(v.basket.times, X + WID - 14, y + 42 + tz * 0.36, tz, 'sign', MARK, 'end'); y += 84; }
    else if (v.cpi) for (const l of wrap(v.cpi.text, 34)) { y += 29; q.t(l, X, y, 23, 'bold'); }
    p.paper(x, 32, pw, Math.min(560, y - 32 + 34)); p.ops.push(...q.ops);
  });
  p.t(host, w / 2, h - 26, 26, 'bold', INK, 'middle'); return { w, h, ops: p.ops };
}
export function homePic(s: Strings, host: string, lead: string): Pic {
  const w = 1200, h = 630, p = new Pen(); p.r(0, 0, w, h, FIELD); p.r(0, 0, w, 90, CASE); p.r(150, 90, 900, 22, '#0b0908'); p.paper(180, 112, 840, 440, 20);
  const lines = balance3(s.homeTitle); const z = Math.min(...lines.map((l) => fit(l, 740, 76))); lines.forEach((l, i) => p.t(l, 600, 218 + i * z * 1.12, z, 'sign', INK, 'middle'));
  wrap(lead, 46).forEach((l, i) => p.t(l, 600, 452 + i * 34, 25, 'mono', INK, 'middle')); p.t(host, 600, 602, 28, 'bold', INK, 'middle'); return { w, h, ops: p.ops };
}
function balance3(t: string): string[] { const a = t.split(' '); let best = [t], b = 1e9; for (let i = 1; i < a.length - 1; i++) for (let j = i + 1; j < a.length; j++) { const l = [a.slice(0, i), a.slice(i, j), a.slice(j)].map((x) => x.join(' ')), m = Math.max(...l.map((x) => signW(x, 1))); if (m < b) [best, b] = [l, m]; } return best; }

const FAMILY = { mono: ['Receipt Mono', 400], bold: ['Receipt Mono', 700], sign: ['Shop Sign', 400] } as const;
const e = (t: string) => t.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/"/g, '&quot;'), n = (v: number) => Math.round(v * 100) / 100;
export function svg(p: Pic): string {
  return `<svg xmlns="http://www.w3.org/2000/svg" width="${p.w}" height="${p.h}" viewBox="0 0 ${p.w} ${p.h}">${p.ops.map((o) => o.k === 'r' ? `<rect x="${n(o.x)}" y="${n(o.y)}" width="${n(o.w)}" height="${n(o.h)}" fill="${o.f}"/>` : o.k === 'p' ? `<path d="M${o.d.map((q) => q.map(n).join(' ')).join('L')}z" fill="${o.f}"/>` : `<text x="${n(o.x)}" y="${n(o.y)}" font-family="${FAMILY[o.o][0]}" font-weight="${FAMILY[o.o][1]}" font-size="${n(o.z)}" fill="${o.f}" text-anchor="${o.a}" xml:space="preserve">${e(o.t)}</text>`).join('')}</svg>`;
}
export function paint(p: Pic, g: CanvasRenderingContext2D): void {
  for (const o of p.ops) { g.fillStyle = o.f;
    if (o.k === 'r') g.fillRect(o.x, o.y, o.w, o.h);
    else if (o.k === 'p') { g.beginPath(); o.d.forEach(([x, y], i) => (i ? g.lineTo(x, y) : g.moveTo(x, y))); g.fill(); }
    else { g.font = `${FAMILY[o.o][1]} ${o.z}px "${FAMILY[o.o][0]}", monospace`; g.textAlign = o.a === 'middle' ? 'center' : o.a === 'end' ? 'right' : 'left'; g.fillText(o.t, o.x, o.y); } }
}
