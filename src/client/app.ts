import s from '../i18n/en.json'; import type { Country, IndexEntry } from '../lib/types.ts'; import { makeReceipt, nearestYear, hasYear, tr } from '../lib/receipt.ts'; import { view, type View } from '../lib/view.ts';
import { basePath, receiptBody, receiptHtml, receiptTitle } from '../lib/html.ts'; import { esc, fill, flag } from '../lib/text.ts';
const LANG = document.documentElement.lang || 'en', YEAR = +__CHECKED__.slice(0, 4), SITE = __URL__ || location.origin, BASE = basePath(__URL__);
const $ = <T extends HTMLElement = HTMLElement>(id: string) => document.getElementById(id) as T, say = (id: string, t: string) => { const e = $(id); if (e) e.textContent = t; };
type Short = Pick<IndexEntry, 'code' | 'years' | 'gaps' | 'cur'> & { name: string };
let index: Short[] | null = null; const files = new Map<string, Promise<Country>>();
const get = async (u: string) => { const r = await fetch(u); if (!r.ok) throw new Error(u); return r.json(); };
const country = (cc: string) => { const k = cc.toLowerCase(); let p = files.get(k); if (!p) { p = get(`${BASE}/data/${k}.json?${__V__}`); p.catch(() => files.delete(k)); files.set(k, p); } return p; };
async function list(): Promise<Short[]> {
  const el = $('data'); if (!index && el) index = JSON.parse(el.textContent!).map(([code, name, a, b, gaps, cur]: any) => ({ code, name, years: [a, b], gaps: gaps || [], cur }));
  return (index ??= ((await get(`${BASE}/data/index.json?${__V__}`)) as IndexEntry[]).map((c) => ({ ...c, name: tr(c.name, LANG) })).sort((a, b) => a.name.localeCompare(b.name, LANG)));
}
const years = (c: Pick<Short, 'years' | 'gaps'>) => { const o: number[] = []; for (let y = c.years[1]; y >= c.years[0]; y--) if (hasYear(c, y)) o.push(y); return o; };
const make = async (cc: string, y: number) => { const r = makeReceipt(await country(cc), y, LANG); return r && view(r, s, LANG, __CHECKED__, YEAR); };
const path = (v: { cc: string; year: number }) => `${BASE}/${v.cc.toLowerCase()}/${v.year}`;
const parse = (p: string) => { const m = /^\/([a-z]{2})(?:\/(\d{4}))?\/?$/i.exec(p.startsWith(BASE + '/') ? p.slice(BASE.length) : p); return m && { cc: m[1].toUpperCase(), year: m[2] ? +m[2] : 0 }; };

/* ---------- home: country first, then year ---------- */
async function home() {
  const all = await list(), find = $<HTMLInputElement>('find'), items = [...$('list').children] as HTMLElement[], go = $<HTMLButtonElement>('go');
  const plain = (t: string) => t.normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase(), names = items.map((li) => plain(li.textContent!.replace(/^[^\p{L}]+/u, '')));
  const aka: Record<string, string> = { US: 'usa america', GB: 'uk great britain england scotland wales', AE: 'uae dubai', CD: 'drc', CI: 'ivory coast', CZ: 'czech republic', TR: 'turkey', MM: 'burma', SZ: 'swaziland', KR: 'korea', NL: 'holland', MK: 'macedonia' };
  const alt = items.map((li) => aka[(li.firstElementChild as HTMLElement).dataset.cc!] ?? ''); let pick: Short, typed = '';
  const filter = () => { const q = plain(find.value.trim()); let n = 0; items.forEach((li, i) => { const ok = !q || names[i].split(/[\s(-]+/).some((w) => w.startsWith(q)) || names[i].startsWith(q) || alt[i].includes(q); li.hidden = !ok; if (ok) n++; }); $('none').hidden = n > 0; $('list').hidden = !n; };
  const show = () => {
    const ok = years(pick).map(String), d = $('keys').querySelectorAll('i'); for (let i = 0; i < 4; i++) d[i].textContent = typed[i] ?? '';
    document.querySelectorAll<HTMLButtonElement>('#keys button').forEach((b) => { const k = b.dataset.k!; b.disabled = k === '⌫' ? !typed : typed.length > 3 || !ok.some((y) => y.startsWith(typed + k)); });
    go.disabled = typed.length < 4; say('typed', typed ? fill(s.typed, { year: [...typed].join(' ') }) : '');
  };
  const key = (k: string) => { if (printing) return; if (k === '⌫') typed = typed.slice(0, -1); else if (typed.length < 4 && years(pick).some((y) => String(y).startsWith(typed + k))) typed += k; show(); };
  const choose = (cc: string, focus = true) => {
    pick = all.find((c) => c.code === cc)!; typed = ''; country(cc).catch(() => {}); const [from, to] = pick.years;
    $('who').innerHTML = `<span class="fl" aria-hidden="true">${flag(cc)}</span>${esc(pick.name)}`; $('hint').textContent = `${fill(s.yearsHint, { currency: moneyName(pick.cur), from, to })}${pick.gaps.length ? ' ' + fill(s.gapsHint, { gaps: spans(pick.gaps) }) : ''}`;
    const old = $('old'); old.hidden = from <= 1930; old.textContent = fill(s.earlier, { from }); old.onclick = () => { if (printing) return; typed = String(from); show(); go.focus(); };
    $('step1').hidden = true; $('step2').hidden = false; show(); if (focus) $('q2').focus({ preventScroll: true });
  };
  const back = () => { turn++; printing = false; go.textContent = s.print; $('step2').hidden = true; $('step1').hidden = false; find.value = ''; filter(); find.focus({ preventScroll: true }); };
  // Only a suggestion, taken from the browser's language setting. The visitor has to tap it.
  const here = navigator.languages.map((l) => { try { return new Intl.Locale(l).region; } catch { return ''; } }).find((r) => r && all.some((c) => c.code === r));
  if (here) { const b = $('suggest'), c = all.find((x) => x.code === here)!; b.innerHTML = `<span class="fl" aria-hidden="true">${flag(here)}</span>${esc(fill(s.suggest, { country: c.name }))}`; b.hidden = false; b.onclick = () => choose(here); }
  find.oninput = filter; find.onkeydown = (e) => { if (e.key === 'Enter') { const q = plain(find.value.trim()), li = items.filter((x) => !x.hidden), by = (ok: (i: number) => boolean) => li.find((x) => ok(items.indexOf(x))); if (q && li.length) choose((by((i) => names[i] === q || alt[i].split(' ').includes(q)) ?? by((i) => names[i].startsWith(q)) ?? li[0]).querySelector('button')!.dataset.cc!); } else if (e.key === 'ArrowDown') { e.preventDefault(); items.find((x) => !x.hidden)?.querySelector('button')!.focus(); } };
  $('list').onclick = (e) => { const b = (e.target as HTMLElement).closest('button'); if (b) choose(b.dataset.cc!); };
  $('list').onkeydown = (e) => { const d = e.key === 'ArrowDown' ? 1 : e.key === 'ArrowUp' ? -1 : 0; if (!d) return; e.preventDefault(); const v = items.filter((x) => !x.hidden), i = v.indexOf((e.target as HTMLElement).closest('li')!); (i + d < 0 ? find : v[Math.min(v.length - 1, i + d)].querySelector('button')!).focus(); };
  $('keys').onclick = (e) => { const b = (e.target as HTMLElement).closest('button'); if (b) key(b.dataset.k!); }; $('back').onclick = back;
  document.onkeydown = (e) => { if (!$('step2') || $('step2').hidden || e.ctrlKey || e.metaKey || e.altKey) return; if (/^\d$/.test(e.key)) key(e.key); else if (e.key === 'Backspace') { e.preventDefault(); key('⌫'); } else if (e.key === 'Enter' && !go.disabled && !(e.target as HTMLElement).closest('button')) go.click(); };
  go.onclick = () => print(pick.code, +typed, go);
  const m = /^#([a-z]{2})$/i.exec(location.hash); if (m && all.some((c) => c.code === m[1].toUpperCase())) choose(m[1].toUpperCase(), false);
}
/** 'INR' -> 'Indian rupees (₹)' */
const moneyName = (code: string) => { const f = (d: 'name' | 'narrowSymbol') => new Intl.NumberFormat(LANG, { style: 'currency', currency: code, currencyDisplay: d }).formatToParts(2).find((p) => p.type === 'currency')!.value, sym = f('narrowSymbol'); return f('name') + (sym === code ? '' : ` (${sym})`); };
const spans = (g: number[]) => { const o: string[] = []; let a = 0; g.forEach((y, i) => { if (g[i + 1] !== y + 1) { o.push(a && a !== y ? `${a}–${y}` : String(y)); a = 0; } else a ||= y; }); return o.join(', '); };

/* ---------- print in place: the year is never sent to the server ---------- */
let turn = 0, pairs = 0, printing = false, wait = 0; // every new receipt and comparison gets a number, and an answer that arrives after a newer one is dropped
async function print(cc: string, year: number, btn?: HTMLButtonElement, keys = false) {
  const me = ++turn, was = btn?.textContent; $('fail')?.remove(); if (btn) { printing = true; btn.disabled = true; btn.textContent = s.loading; }
  try {
    const v = await make(cc, year); if (me !== turn) return; if (!v) return thin(cc, year); await list(); if (me !== turn) return;
    history[keys && history.state === 'keys' ? 'replaceState' : 'pushState'](keys ? 'keys' : null, '', path(v)); paintPage(v); // moving through a menu with the arrow keys is one step for the Back button
  }
  catch {
    if (me !== turn) return; printing = false; if (btn) { btn.disabled = false; btn.textContent = was!; } fail(btn);
    const on = document.querySelector<HTMLElement>('.show'); if (on) { $<HTMLSelectElement>('cc').value = on.dataset.cc!; $<HTMLSelectElement>('yy').value = on.dataset.year!; }
  }
}
/** Says that something didn't load: under the button that was pressed, or at the top of a receipt, with a way to try again. */
function fail(btn?: HTMLElement, again?: () => void) {
  $('fail')?.remove(); const e = Object.assign(document.createElement('p'), { id: 'fail', className: 'status', textContent: s.failed }); e.setAttribute('role', 'alert');
  if (again) e.append(' ', Object.assign(document.createElement('button'), { type: 'button', className: 'link', textContent: s.retry, onclick: () => { e.remove(); again(); } }));
  if (btn) btn.insertAdjacentElement('afterend', e); else document.querySelector('.bar')?.append(e);
}
function paintPage(v: View) { turn++; printing = false; clearTimeout(wait); const menu = document.activeElement?.id; document.onkeydown = null; document.body.innerHTML = receiptBody({ s, url: SITE }, v) + `<p class="sr" role="status">${esc(s.ready)}</p>`; document.title = receiptTitle(v, s); scrollTo(0, 0); const h = $('r-h'); h.tabIndex = -1; h.style.outline = '0'; (menu === 'cc' || menu === 'yy' ? $(menu) : h).focus({ preventScroll: true }); void receipt(v, async () => v); count('receipt'); showTotal(); }

/* ---------- the receipt screen ---------- */
function options(sel: HTMLSelectElement, all: Short[], cc: string) { sel.innerHTML = all.map((c) => `<option value="${c.code}"${c.code === cc ? ' selected' : ''}>${flag(c.code)} ${esc(c.name)}</option>`).join(''); }
function yearOptions(sel: HTMLSelectElement, c: Short, y: number) { sel.innerHTML = years(c).map((n) => `<option${n === y ? ' selected' : ''}>${n}</option>`).join(''); }
type At = { cc: string; year: number };
/** Connects the controls. They work from the first moment: whatever needs the prices waits for load(), and tries again on the next tap if that failed. */
async function receipt(v: At, load: () => Promise<View>) {
  share(v, load);
  $('dad').onsubmit = (e) => { e.preventDefault(); void twin(load, $<HTMLSelectElement>('dcc').value, +$<HTMLSelectElement>('dyy').value, true); };
  const m = /^#([a-z]{2})-(\d{4})$/i.exec(location.hash); if (m) void twin(load, m[1].toUpperCase(), +m[2], false);
  let all: Short[]; try { all = await list(); } catch { return fail(undefined, () => receipt(v, load)); }
  const cc = $<HTMLSelectElement>('cc'), yy = $<HTMLSelectElement>('yy'), dcc = $<HTMLSelectElement>('dcc'), dyy = $<HTMLSelectElement>('dyy'), me = all.find((c) => c.code === v.cc)!; if (!cc || !me) return;
  options(cc, all, v.cc); yearOptions(yy, me, v.year); options(dcc, all, m ? m[1].toUpperCase() : v.cc);
  const dad = () => { const c = all.find((x) => x.code === dcc.value)!; yearOptions(dyy, c, nearestYear(c, m && dcc.value === m[1].toUpperCase() ? +m[2] : Math.max(v.year - 30, c.years[0]))); }; dad(); dcc.onchange = dad;
  const go = (keys: boolean) => { const c = all.find((x) => x.code === cc.value)!, y = +yy.value; void (hasYear(c, y) ? print(c.code, y, undefined, keys) : thin(c.code, y)); };
  for (const m of [cc, yy]) { let keys = false; m.onkeydown = () => { keys = true; }; m.onpointerdown = () => { keys = false; }; m.onchange = () => { clearTimeout(wait); wait = window.setTimeout(go, keys ? 700 : 0, keys); }; } // arrow keys change the menu at every step, so wait for a pause
}
async function twin(load: () => Promise<View>, cc: string, year: number, move: boolean) {
  const t = turn, n = ++pairs, old = () => t !== turn || n !== pairs, box = $('both'); say('dad-s', s.loading + '…'); let a: View, b: View | null; try { [a, b] = await Promise.all([load(), make(cc, year)]); } catch { if (!old()) say('dad-s', s.failed); return; }
  if (old()) return; if (!b) { const c = (await list()).find((x) => x.code === cc); if (!old()) say('dad-s', c ? fill(s.thinBody, { country: c.name, year, near: nearestYear(c, year) }) : s.failed); return; }
  say('dad-s', ''); const link = `${new URL(path(a), SITE)}#${b.cc.toLowerCase()}-${b.year}`, w = b; if (move) history.replaceState(null, '', `${path(a)}#${b.cc.toLowerCase()}-${b.year}`);
  const label = (v: View) => (a.cc === w.cc ? String(v.year) : `${v.country} ${v.year}`), far = a.cc !== w.cc, line = (v: View) => { const t = { country: v.country, year: v.year }; return v.basket ? fill(far ? s.compareLineFar : s.compareLine, { ...t, times: v.basket.times }) : v.cpi ? fill(far ? s.compareCpiFar : s.compareCpi, { ...t, then: v.cpi.then, now: v.cpi.now }) : ''; };
  const same = a.cc === w.cc && a.rows.map((r) => [r, w.rows.find((x) => x.id === r.id && x.name === r.name)] as const).filter((p) => p[1] && p[0].id !== 'gdp' && !p[0].hint && !p[1].hint).sort((p, q) => q[1]!.n / q[0].n - p[1]!.n / p[0].n)[0];
  const roll = (v: View, id: string) => `<div class="till"><div class="case" aria-hidden="true"><i class="lamp"></i><i class="slot"></i></div>${receiptHtml(v, s, { id, printing: id === 'b' && move, base: BASE }).replace(/<(\/?)h2/g, '<$1h4').replace(/<(\/?)h1/g, '<$1h3')}</div>`;
  box.innerHTML = `<div class="both-h"><h2 id="both-h" tabindex="-1">${esc(fill(s.compareTitle, { a: label(a), b: label(w) }))}</h2><p>${[line(a), line(w), same ? fill(s.compareBoth, { item: same[0].name, a: same[1]!.then, ya: w.year, b: same[0].then, yb: a.year }) : ''].filter(Boolean).map(esc).join(' ')}</p><p><mark>${esc(s.compareKey)}</mark></p></div><div class="twin">${roll(a, 'a')}${roll(w, 'b')}</div><div class="both-a"><button type="button" id="cboth">${esc(s.compareCopy)}</button><button type="button" id="pboth">${esc(s.comparePicture)}</button><p role="status" id="both-s" class="status"></p></div>`;
  box.hidden = false; box.setAttribute('aria-labelledby', 'both-h'); $('cboth').onclick = () => copy(link, 'both-s'); $('pboth').onclick = () => save((d) => d.pair(a, w, s, __HOST__ || s.site), load, `receipts-${a.cc}-${a.year}-${w.cc}-${w.year}`.toLowerCase(), 'both-s');
  if (move) { box.scrollIntoView({ behavior: matchMedia('(prefers-reduced-motion:reduce)').matches ? 'auto' : 'smooth' }); $('both-h').focus({ preventScroll: true }); }
}

/* ---------- sharing ---------- */
type Draw = typeof import('../lib/draw.ts');
async function picture(f: (d: Draw) => import('../lib/draw.ts').Pic): Promise<Blob> {
  const d = await import('../lib/draw.ts'); await Promise.all(['400 20px "Receipt Mono"', '700 20px "Receipt Mono"', '400 20px "Shop Sign"'].map((x) => document.fonts.load(x, 'A₹')));
  const p = f(d), c = document.createElement('canvas'); c.width = p.w; c.height = p.h; d.paint(p, c.getContext('2d')!); return new Promise((ok, no) => c.toBlob((b) => (b ? ok(b) : no(new Error('canvas'))), 'image/png'));
}
async function save(f: (d: Draw, v: View) => import('../lib/draw.ts').Pic, load: () => Promise<View>, name: string, status: string) {
  try { say(status, s.loading + '…'); const v = await load(), u = URL.createObjectURL(await picture((d) => f(d, v))), a = Object.assign(document.createElement('a'), { href: u, download: name + '.png' }); document.body.append(a); a.click(); a.remove(); setTimeout(() => URL.revokeObjectURL(u), 30000); say(status, s.saved); } catch { say(status, s.failed); }
}
async function copy(t: string, status: string) {
  try { await navigator.clipboard.writeText(t); } catch { const e = Object.assign(document.createElement('textarea'), { value: t }); document.body.append(e); e.select(); document.execCommand('copy'); e.remove(); } say(status, s.copied);
}
function share(v: At, load: () => Promise<View>) {
  const url = new URL(path(v), SITE).href, host = __HOST__ || s.site, name = `receipt-${v.cc}-${v.year}`.toLowerCase(), e = encodeURIComponent, t = turn; let file: Promise<File> | null = null;
  const ready = () => (file ??= load().then((v) => picture((d) => d.tall(v, s, host))).then((b) => new File([b], name + '.png', { type: 'image/png' })).catch((x) => { file = null; throw x; }));
  $('tall').onclick = () => save((d, v) => d.tall(v, s, host), load, name + '-tall', 'share-s'); $('wide').onclick = () => save((d, v) => d.wide(v, s, host), load, name + '-wide', 'share-s'); $('copy').onclick = () => copy(url, 'share-s');
  load().then((v) => { if (t !== turn) return; $<HTMLAnchorElement>('x').href = `https://x.com/intent/post?text=${e(v.post)}&url=${e(url)}`; $<HTMLAnchorElement>('wa').href = `https://wa.me/?text=${e(`${v.post} ${url}`)}`; setTimeout(() => { if (t === turn && !$('native').hidden) ready().catch(() => {}); }, 3000); }, () => {}); // once the printing animation is over, draw the picture, so a tap can share it at once
  const probe = new File([''], 'a.png', { type: 'image/png' });
  if (navigator.canShare?.({ files: [probe] }) && matchMedia('(pointer:coarse)').matches) { const b = $('native'); b.hidden = false; b.onclick = async () => { try { say('share-s', s.loading + '…'); const [v, f] = await Promise.all([load(), ready()]); await navigator.share({ files: [f], text: `${v.post} ${url}` }); say('share-s', ''); } catch (x) { const n = (x as Error).name; say('share-s', n === 'AbortError' ? '' : n === 'NotAllowedError' ? s.shareAgain : s.failed); } }; } // phones only allow sharing for a few seconds after a tap; the picture is kept for the next one
}

/* ---------- not enough data, or not a page ---------- */
async function thin(cc: string, year: number) {
  turn++; printing = false; clearTimeout(wait);
  const c = (await list()).find((x) => x.code === cc); if (!c) return; const near = nearestYear(c, year);
  document.onkeydown = null; document.title = `${s.thinTitle} | ${s.site}`; if (location.pathname !== path({ cc, year })) history.pushState(null, '', path({ cc, year }));
  document.body.innerHTML = `<nav class="bar"><a class="mark" href="${BASE}/">${esc(s.site)}</a></nav><main class="lost"><div class="till"><div class="case" aria-hidden="true"><i class="lamp"></i><i class="slot"></i></div><div class="roll"><div class="feed"><div class="paper ask"><h1 id="thin-h" tabindex="-1">${esc(s.thinTitle)}</h1><p>${esc(fill(s.thinBody, { country: c.name, year, near }))}</p><button type="button" class="go" id="near">${esc(fill(s.thinButton, { near }))}</button><p><a class="link" style="display:inline-block" href="${BASE}/#${cc.toLowerCase()}">${esc(s.home)}</a></p></div></div></div></div></main>`;
  $('near').onclick = () => print(cc, near, $<HTMLButtonElement>('near')); $('thin-h').focus({ preventScroll: true });
}
async function start() {
  const at = parse(location.pathname), show = document.querySelector<HTMLElement>('.show');
  if ($('step1')) return home();
  const land = $<HTMLSelectElement>('land'); if (land) { land.onchange = () => { if (land.value) location.hash = land.value; }; return; }
  if (show) {
    const at = { cc: show.dataset.cc!, year: +show.dataset.year! }, t = turn, load = async () => { const v = await make(at.cc, at.year); if (!v) throw new Error('no receipt'); return v; };
    const open = () => { void receipt(at, load); load().catch(() => { if (t === turn) fail(undefined, open); }); }; return open();
  }
  if ($('lost-h') && at?.cc === 'UK') return location.replace(`${BASE}/gb${at.year ? '/' + at.year : ''}`);
  if ($('lost-h') && at) { const c = (await list()).find((x) => x.code === at.cc); if (c && at.year && hasYear(c, at.year)) { if (location.pathname !== path(at)) location.replace(path(at) + location.hash); return; } if (c && at.year) return thin(at.cc, at.year); if (c) location.replace(`${BASE}/#${at.cc.toLowerCase()}`); }
}
/** Counts a visit in an empty frame, so the counter sees "/count/receipt" and never the country or year. */
function count(what: string) { if (!('count' in document.body.dataset) && !counting) return; counting = true; const go = () => { const f = document.createElement('iframe'); f.referrerPolicy = 'no-referrer'; f.hidden = true; f.tabIndex = -1; f.title = 'visit counter'; f.src = `${BASE}/count/${what}`; document.body.append(f); }; document.readyState === 'complete' ? go() : addEventListener('load', go); }
let counting = false;
/** The visitor total: adds one the first time this browser comes, then only reads it. Sends no country, year, page address or ID. If the counter can't be reached, nothing is shown. */
let total = 0; const showTotal = () => { const e = $('visits'); if (e && total) { e.textContent = fill(s.visits, { n: total.toLocaleString(LANG) }); e.hidden = false; } };
async function tally() {
  if (!__COUNTER__) return; let fresh = false; try { fresh = !navigator.webdriver && !localStorage.getItem('counted'); } catch { /* storage is off: read the total without adding, or every page would count */ }
  try { const r = await fetch(__COUNTER__, { method: fresh ? 'POST' : 'GET', referrerPolicy: 'no-referrer', credentials: 'omit' }), t = r.ok && (await r.json()).total; if (!(t > 0)) return; total = t; showTotal(); if (fresh) localStorage.setItem('counted', '1'); } catch { /* not worth telling anyone */ }
}
addEventListener('popstate', () => { const at = parse(location.pathname); const me = ++turn; if (at?.year) void make(at.cc, at.year).then((v) => { if (me === turn) v ? paintPage(v) : location.reload(); }, () => location.reload()); else location.reload(); });
count(document.querySelector('.show') ? 'receipt' : $('step1') ? 'home' : 'other'); void start(); void tally();
