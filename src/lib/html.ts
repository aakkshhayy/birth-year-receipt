import type { View } from './view.ts'; import type { Country, IndexEntry } from './types.ts'; import { esc, fill, flag, when, type Strings } from './text.ts'; import { code128 } from './barcode.ts'; import { tr } from './receipt.ts';
export interface Site { url: string; lang: string; s: Strings; css: string; js: string; count: boolean; total: boolean; checked: string; index: IndexEntry[] }

/** The part of the site's address after the domain: '' at the top of a domain, '/birth-year-receipt' on GitHub Pages. */
export const basePath = (url: string) => (url ? new URL(url).pathname.replace(/\/$/, '') : '');

export function barcodeSvg(text: string): string {
  let x = 0, d = ''; code128(text).forEach((w, i) => { if (!(i % 2)) d += `M${x} 0h${w}v1h-${w}z`; x += w; });
  return `<svg class="bars" viewBox="0 0 ${x} 1" preserveAspectRatio="none" role="img" aria-label="${esc(text)}"><path d="${d}"/></svg>`;
}
/** Rough width of a multiple in the sign typeface, so item names know how much room they have. */
const ems = (w: string) => Math.round([...w].reduce((n, c) => n + (/\d/.test(c) ? 0.73 : /[a-z]/.test(c) ? 0.56 : 0.45), 0) * 10) / 10;
const room = (times: string) => Math.max(...times.split(' ').map(ems));
/** The receipt as real text. Roles are written out because the rows are laid out with grid. */
export function receiptHtml(v: View, s: Strings, o: { printing?: boolean; id?: string; base?: string } = {}): string {
  let i = 3; const id = o.id ?? 'r';
  const rows = v.rows.map((r) => `<tr role="row" class="ln${r.top ? ' top' : ''}${r.then.length + r.now.length > 27 - 2.4 * room(r.times) ? ' long' : ''}" style="--x:${(i++, room(r.times))}"><th scope="row" role="rowheader">${esc(r.name)}${r.hint ? `<small>${esc(r.hint)}</small>` : ''}</th><td role="cell" class="then">${esc(r.then)}</td><td role="cell" class="now"><b>${esc(r.now)}</b> <small>${esc(r.date)}</small></td><td role="cell" class="x"><span>${esc(r.times).replace(' ', ' <br>')}</span></td></tr>`).join('');
  const n = i + 4;
  return `<article class="roll${o.printing ? ' printing' : ''}" style="--n:${n}" aria-labelledby="${id}-h"><div class="feed"><div class="paper">
<header><h1 id="${id}-h"><span class="shop">${esc(v.shop)}</span> <span class="branch">${esc(v.branch)}</span></h1><p>${esc(fill(s.serial, { serial: v.serial }))}<br>${esc(v.checked)}</p>${v.currencies ? `<p class="cur">${esc(v.currencies)}</p>` : ''}</header>
<table role="table"><thead role="rowgroup"><tr role="row"><th role="columnheader" scope="col">${esc(s.item)}</th><th role="columnheader" scope="col" class="then">${v.year}</th><th role="columnheader" scope="col" class="now">${esc(s.now)}</th><th role="columnheader" scope="col" class="x">${esc(s.times)}</th></tr></thead><tbody role="rowgroup">${rows}</tbody></table>
<section class="sum">${v.basket ? `<h2>${esc(v.basket.label)}</h2><dl><div><dt>${v.year}</dt><dd>${esc(v.basket.then)}</dd></div><div class="big"><dt>${esc(s.now)}</dt><dd>${esc(v.basket.now)}</dd></div></dl><p class="mult">${esc(v.basket.times)}</p>` : ''}${v.cpi ? `<p class="cpi">${esc(v.cpi.text)} <small>${esc(v.cpi.date)}</small></p>` : ''}</section>
<footer>${barcodeSvg(v.cc + v.year)}<p class="code">${esc(v.cc)} ${v.year}</p><p class="joke">${esc(v.joke)}</p>${v.smallPrint ? `<p class="fine">${esc(v.smallPrint)}</p>` : ''}<p><a href="${o.base ?? ''}/sources#${v.cc.toLowerCase()}">${esc(s.sourcesLink)}</a></p></footer>
</div></div></article>`;
}
interface Head { title: string; og?: string; description: string; path: string; image?: string; js?: string; noindex?: boolean }
export function page(site: Site, h: Head, body: string): string {
  const base = basePath(site.url), url = site.url && site.url + h.path, img = site.url && h.image && site.url + h.image, // without an address (see site.config.json) the tags that need one are left out
    t = esc(h.title), og = esc(h.og ?? h.title), d = esc(h.description);
  return `<!doctype html><html lang="${site.lang}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>${t}</title><meta name="description" content="${d}"><meta name="referrer" content="no-referrer"><meta name="theme-color" content="#ff6b2c"><link rel="icon" href="${base}/icon.svg" type="image/svg+xml">${h.noindex ? '<meta name="robots" content="noindex">' : url && `<link rel="canonical" href="${url}">`}<meta property="og:type" content="website"><meta property="og:site_name" content="${esc(site.s.site)}"><meta property="og:title" content="${og}"><meta property="og:description" content="${d}">${url && `<meta property="og:url" content="${url}">`}${img ? `<meta property="og:image" content="${img}"><meta property="og:image:width" content="1200"><meta property="og:image:height" content="630"><meta property="og:image:alt" content="${og}"><meta name="twitter:card" content="summary_large_image"><meta name="twitter:title" content="${og}"><meta name="twitter:description" content="${d}"><meta name="twitter:image" content="${img}">` : ''}<link rel="preload" href="${base}/f/mono.woff2" as="font" type="font/woff2" crossorigin><link rel="preload" href="${base}/f/sign.woff2" as="font" type="font/woff2" crossorigin>${site.css}${h.js ? `<script type="module" src="${h.js}"></script>` : ''}</head><body${site.count ? ' data-count' : ''}>${body}</body></html>`;
}
const bar = (site: Pick<Site, 's' | 'url'>, right = '') => `<nav class="bar"><a class="mark" href="${basePath(site.url)}/">${esc(site.s.site)}</a>${right}</nav>`;
const till = (inner: string, cls = '') => `<div class="till ${cls}"><div class="case" aria-hidden="true"><i class="lamp"></i><i class="slot"></i></div>${inner}</div>`;

export function homePage(site: Site): string {
  const { s, index, lang } = site;
  const list = [...index].sort((a, b) => tr(a.name, lang).localeCompare(tr(b.name, lang), lang)).map((c) => `<li><button type="button" data-cc="${c.code}"><span class="fl" aria-hidden="true">${flag(c.code)}</span>${esc(tr(c.name, lang))}</button></li>`).join('');
  const keys = '<i></i>'.repeat(4) + [...'⌫1234567890'].map((k) => `<button type="button" data-k="${k}"${k === '⌫' ? ` aria-label="${esc(s.deleteDigit)}"` : ''}>${k}</button>`).join('');
  return page(site, { title: `${s.site}: ${s.homeTitle.toLowerCase()}`, description: s.homeDescription, path: '/', image: '/og/home.png', js: site.js }, `<main class="home"><div class="pitch"><p class="mark">${esc(s.site)}</p><h1>${esc(s.homeTitle)}</h1><p class="lead">${esc(fill(s.homeLead, { n: index.length }))}</p></div>
${till(`<div class="roll"><div class="feed"><div class="paper ask"><section id="step1" aria-labelledby="q1"><h2 id="q1">${esc(s.q1)}</h2><button type="button" id="suggest" class="suggest" hidden></button><label class="sr" for="find">${esc(s.search)}</label><input id="find" type="search" placeholder="${esc(s.search)}" autocomplete="off" spellcheck="false" enterkeyhint="go"><ul id="list" class="list">${list}</ul><p id="none" role="status" hidden>${esc(s.noMatch)}</p></section>
<section id="step2" aria-labelledby="q2" hidden><p class="picked"><span id="who"></span> <button type="button" id="back" class="link">${esc(s.changeCountry)}</button></p><h2 id="q2" tabindex="-1">${esc(s.q2)}</h2><p id="hint" class="hint"></p><p class="sr" role="status" id="typed"></p><div class="keys" id="keys">${keys}</div><button type="button" id="old" class="link" hidden></button><button type="button" id="go" class="go" disabled>${esc(s.print)}</button><p class="fine">${esc(s.privacy)}</p></section></div></div></div>`)}
</main><footer class="foot"><a href="${basePath(site.url)}/sources">${esc(s.sourcesLink)}</a><p id="visits" hidden></p></footer><script type="application/json" id="data">${JSON.stringify(index.map((c) => [c.code, tr(c.name, lang), ...c.years, c.gaps.length ? c.gaps : 0, c.cur])).replace(/</g, '\\u003c')}</script>`);
}
/** The whole receipt screen. Built ahead of time for every address, and in the browser when a receipt is printed without leaving the page. */
export function receiptBody(site: Pick<Site, 's' | 'url'>, v: View): string {
  const { s } = site, cc = v.cc.toLowerCase(), sel = (id: string, label: string, value: string, text: string) => `<label class="sr" for="${id}">${esc(label)}</label><select id="${id}"><option value="${esc(value)}" selected>${esc(text)}</option></select>`;
  const link = site.url && `${site.url}/${cc}/${v.year}`, chips = [25, 30, 35].map((d) => v.year - d);
  return `${bar(site, `<span class="pick">${sel('cc', s.countryLabel, v.cc, `${flag(v.cc)} ${v.country}`)}${sel('yy', s.yearLabel, String(v.year), String(v.year))}</span>`)}
<main class="show" data-cc="${v.cc}" data-year="${v.year}"><div id="mine">${till(receiptHtml(v, s, { printing: true, base: basePath(site.url) }))}</div>
<div class="side"><section class="card dad" aria-labelledby="dad-h"><h2 id="dad-h">${esc(s.dadTitle)}</h2><p>${esc(s.dadLead)}</p><form id="dad"><div class="two"><span><label for="dcc">${esc(s.countryLabel)}</label><select id="dcc"><option value="${v.cc}">${esc(v.country)}</option></select></span><span><label for="dyy">${esc(s.yearLabel)}</label><select id="dyy">${chips.reverse().map((y) => `<option${y === v.year - 30 ? ' selected' : ''}>${y}</option>`).join('')}</select></span></div><button class="go">${esc(s.dadButton)}</button><p role="status" id="dad-s" class="status"></p></form></section>
<section class="card share" aria-labelledby="share-h"><h2 id="share-h">${esc(s.share)}</h2><div class="acts"><button type="button" id="native" hidden>${esc(s.shareNative)}</button><button type="button" id="tall">${esc(s.tall)}</button><button type="button" id="wide">${esc(s.wide)}</button><a id="x" target="_blank" rel="noopener" href="https://x.com/intent/post?text=${encodeURIComponent(v.post)}${link && `&amp;url=${encodeURIComponent(link)}`}">${esc(s.x)}</a><a id="wa" target="_blank" rel="noopener" href="https://wa.me/?text=${encodeURIComponent(`${v.post} ${link}`.trim())}">${esc(s.whatsapp)}</a><button type="button" id="copy">${esc(s.copy)}</button></div><p role="status" id="share-s" class="status"></p></section></div></main>
<section id="both" hidden></section><footer class="foot"><a href="${basePath(site.url)}/sources#${cc}">${esc(s.sourcesLink)}</a><p id="visits" hidden></p></footer>`;
}
export const receiptTitle = (v: View, s: Strings) => `${v.title} | ${s.site}`;
export const receiptPage = (site: Site, v: View) => page(site, { title: receiptTitle(v, site.s), og: v.title, description: v.description, path: `/${v.cc.toLowerCase()}/${v.year}`, image: `/og/${v.cc.toLowerCase()}/${v.year}.png`, js: site.js }, receiptBody(site, v));
export function lostPage(site: Site): string {
  const { s } = site;
  return page(site, { title: `${s.lostTitle} | ${s.site}`, description: s.homeDescription, path: '/404', js: site.js, noindex: true }, `${bar(site)}<main class="lost">${till(`<div class="roll"><div class="feed"><div class="paper ask"><h1 id="lost-h">${esc(s.lostTitle)}</h1><p id="lost-p">${esc(s.lostBody)}</p><a id="lost-a" class="go" href="${basePath(site.url)}/">${esc(s.lostButton)}</a></div></div></div>`)}</main>`);
}
export interface SourceInfo { name: string; url: string; retrieved: string; tier: string; licence: string; licenceUrl?: string; about: string }
export function sourcesPage(site: Site, countries: Country[], sources: Record<string, SourceInfo>, receipts: number): string {
  const { s, lang } = site, list = [...countries].sort((a, b) => tr(a.name, lang).localeCompare(tr(b.name, lang), lang));
  const press = [...new Set(list.flatMap((c) => c.items.filter((i) => i.tier === 'press').map((i) => `${tr(c.name, lang)}: ${tr(i.name, lang)}`)))]; // one mention even if the item spans two currencies
  const words = { press: press.length ? fill(s.pressSome, { list: press.join('; ') }) : s.pressNone, counting: [site.count && s.countingOn, site.total && s.totalOn].filter(Boolean).join(' ') || s.countingOff };
  const link = (id: string) => `<a href="#s-${id}">${esc(sources[id].name)}</a>${sources[id].tier === 'press' ? ` (${esc(s.press)})` : ''}`;
  const lands = list.map((c) => `<section id="${c.code.toLowerCase()}"><h3>${flag(c.code)} ${esc(tr(c.name, lang))}</h3><ul>${c.items.map((i) => { const y = Object.keys(i.y).map(Number); return `<li>${esc(tr(i.name, lang))}, ${esc(fill(s.sourcesRow, { from: Math.min(...y), to: Math.max(...y) }))}: ${link(i.src)}${i.note ? `. ${esc(tr(i.note, lang))}` : ''}</li>`; }).join('')}${c.cpi ? `<li>${esc(s.cpiItem)}: ${link('wb_cpi')}</li>` : ''}</ul></section>`).join('');
  const used = new Set(['wb_cpi', ...countries.flatMap((c) => c.items.map((i) => i.src))]);
  const all = Object.entries(sources).filter(([k]) => used.has(k)).map(([k, v]) => `<section id="s-${k}"><h3><a href="${esc(v.url)}" rel="noopener">${esc(v.name)}</a></h3><p>${esc(v.about)}</p><p class="meta">${esc(s.licence)}: ${v.licenceUrl ? `<a href="${esc(v.licenceUrl)}" rel="noopener">${esc(v.licence)}</a>` : esc(v.licence)}. ${esc(fill(s.lastRead, { date: when(v.retrieved, lang) }))}.${v.tier === 'press' ? ` ${esc(s.press)}.` : ''}</p></section>`).join('');
  return page(site, { title: `${s.sourcesTitle} | ${s.site}`, description: s.sourcesDescription, path: '/sources', image: '/og/home.png', js: site.js }, `${bar(site)}<main class="prose"><h1>${esc(s.sourcesTitle)}</h1><p>${esc(s.sourcesLead)}</p><p><b>${esc(fill(s.sourcesUpdated, { date: when(site.checked, lang), receipts: receipts.toLocaleString(lang), n: list.length }))}</b></p>
${s.sourcesSections.map((x) => `<h2>${esc(x.h)}</h2>${x.p.map((t) => `<p>${esc(fill(t, words))}</p>`).join('')}`).join('')}
<h2 id="countries">${esc(s.sourcesByCountry)}</h2><label for="land">${esc(s.sourcesJump)}</label><select id="land"><option value=""></option>${list.map((c) => `<option value="${c.code.toLowerCase()}">${esc(tr(c.name, lang))}</option>`).join('')}</select><div class="lands">${lands}</div><h2 id="sources">${esc(s.sourcesList)}</h2>${all}</main><footer class="foot"><a href="${basePath(site.url)}/">${esc(s.home)}</a></footer>`);
}
