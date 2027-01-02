import { test } from 'node:test'; import assert from 'node:assert/strict'; import { readFileSync, readdirSync, statSync, existsSync } from 'node:fs';
import { makeReceipt, nearestYear, hasYear } from '../src/lib/receipt.ts'; import { money, times, eraOf } from '../src/lib/money.ts'; import { view } from '../src/lib/view.ts'; import type { Country, IndexEntry } from '../src/lib/types.ts';
const J = (p: string) => JSON.parse(readFileSync(new URL('../data/' + p, import.meta.url), 'utf8'));
const load = (cc: string): Country => J(`countries/${cc}.json`), index: IndexEntry[] = J('countries/index.json'), sources = J('config/sources.json'), approved: string[] = J('config/press_approved.json').approved;
const nb = (s: string) => s.replace(/\u00a0/g, ' ');
const then = (cc: string, id: string, y: number) => load(cc).items.find((i) => i.id === id)?.y[y];
const now = (cc: string, id: string) => load(cc).items.find((i) => i.id === id)?.now;
const newest = (cc: string, id: string, file: string) => { const n = J(`series/${file}.json`).now, [v, d] = now(cc, id)!; assert.ok(Math.abs(v / n.v - 1) < 1e-5, `${v}, the source says ${n.v}`); assert.equal(d, n.d); }; // "now" changes with every update, so it is checked against the source file

test('brief: India gold, Mumbai (RBI)', () => { assert.equal(then('in', 'gold10', 2000), 4473.6); newest('in', 'gold10', 'in_gold_10g'); });
test('brief: India petrol, Delhi (PPAC)', () => { const d = J('series/in_petrol_delhi.json').dated; assert.equal(d['2004-08-01'], 36.81); assert.equal(d['2017-06-01'], 66.91); });

// Values read off the source tables by hand. The US farm prices are the USDA's own: milk $5.71 per 100 lb, wheat $1.33 and maize $3.11 a bushel.
const KNOWN: [string, string, number, number, number?][] = [
  ['us', 'farm_milk', 1970, 5.71 / 45.3592, 0.02], ['us', 'farm_wheat', 1970, 1.33 / 27.2155, 0.01], ['us', 'farm_maize', 1980, 3.11 / 25.4012, 0.01], ['tr', 'farm_milk', 1966, 1.322], ['mx', 'farm_eggs', 1966, 6.92], ['it', 'farm_milk', 1966, 65.053], ['tn', 'fpma_milk', 1994, 0.505, 0.001],
  ['us', 'stamp', 1998, 0.32], ['us', 'stamp', 1975, 0.1], ['us', 'gas_leaded', 1975, 0.567], ['us', 'gas', 1998, 1.059, 0.001], ['us', 'bread', 1998, 0.86, 0.001],
  ['gb', 'bread', 1998, 0.51], ['gb', 'petrol', 1998, 0.65], ['gb', 'pint', 1998, 1.89],
  ['in', 'petrol', 2010, 51.45], ['in', 'gold10', 1998, 4268.17], ['in', 'silver', 1998, 7855.33], ['in', 'postcard', 1975, 0.15], ['in', 'postcard', 1998, 0.25],
  ['jp', 'cinema', 1998, 1825], ['jp', 'postcard', 1998, 50], ['jp', 'haircut', 1975, 1430], ['jp', 'bread', 1975, 238],
  ['de', 'mass', 1998, 5.6 * 1.95583, 0.001], ['de', 'mass', 2010, 8.79],
  ['fr', 'baguette', 2010, 3.35, 0.12], ['fr', 'baguette', 1998, 2.45 * 6.55957, 0.01], ['fr', 'petrol', 1998, 0.93 * 6.55957, 0.01],
  ['ca', 'milk', 1998, 1.42, 0.01], ['ca', 'bread', 1998, 1.31, 0.01],
  ['br', 'minwage', 1998, 130], ['br', 'minwage', 2010, 510], ['br', 'minwage', 1975, 532.8, 0.01],
  ['ph', 'rice', 1998, 19.03], ['ph', 'egg', 1998, 2.85], ['ph', 'galunggong', 1998, 47.42],
  ['pk', 'mutton', 1998, 106.46], ['pk', 'sugar', 1998, 19.08], ['pk', 'beef', 1975, 6.45],
  ['ng', 'petrol', 2018, 154.83, 0.01],
];
for (const [cc, id, y, v, tol = 0] of KNOWN) test(`${cc} ${id} ${y} = ${v}`, () => { const got = then(cc, id, y)!; assert.ok(got !== undefined && Math.abs(got - v) <= tol + 1e-9, `got ${got}`); });
test('ng petrol now', () => newest('ng', 'petrol', 'ng_petrol'));

const row = (cc: string, y: number, id: string) => { const c = load(cc), r = makeReceipt(c, y)!, l = r.lines.find((x) => x.id === id)!; return nb(money(l.then, c, r.era)); }, today = (cc: string, v: number) => nb(money(v, load(cc)));
test('India receipt: rupee sign, lakh grouping', () => { assert.equal(row('in', 2000, 'gold10'), '₹4,473.60'); assert.equal(today('in', 118421), '₹1,18,421'); assert.equal(today('in', 235929), '₹2,35,929'); });
test('US receipt: dollars, comma groups, two decimals', () => { assert.equal(row('us', 1998, 'gold'), '$294.00'); assert.equal(today('us', 3442), '$3,442.00'); });
test('Germany receipt: marks then, euros now, comma decimals, sign last', () => { assert.equal(row('de', 1998, 'mass'), '10,95 DM'); assert.equal(today('de', 15.33), '15,33 €'); assert.equal(today('de', 1184.2), '1.184,20 €'); assert.equal(makeReceipt(load('de'), 1998)!.era!.name, 'Deutsche Marks'); });
test('Germany uses euros from 2002', () => { assert.equal(eraOf(load('de'), 2001)!.code, 'DEM'); assert.equal(eraOf(load('de'), 2002), null); assert.equal(row('de', 2010, 'mass'), '8,79 €'); });
test('Japan receipt: yen, no decimals', () => { assert.equal(row('jp', 1998, 'cinema'), '¥1,825'); assert.equal(row('jp', 1998, 'petrol'), '¥100'); assert.equal(today('jp', 1933), '¥1,933'); });
test('France: multiple goes through the official rate', () => { const r = makeReceipt(load('fr'), 1998)!, l = r.lines.find((x) => x.id === 'baguette')!; assert.equal(r.era!.code, 'FRF'); assert.ok(Math.abs(l.times - l.now / 2.45) < 0.01); });
test('Türkiye 1998: old lira then, new lira now, readable', () => { const c = load('tr'), r = makeReceipt(c, 1998)!; assert.equal(r.era!.name, 'old Turkish lira'); const l = r.lines.find((x) => x.id === 'usd')!; assert.equal(nb(money(l.then, c, r.era)), 'TL 260.724'); assert.ok(Math.abs(l.times / (l.now / 0.260724) - 1) < 1e-4); });
test('Brazil 1985: cruzeiros, multiples in words', () => { const r = makeReceipt(load('br'), 1985)!; assert.equal(r.era!.symbol, 'Cr$'); assert.match(times(r.lines.find((l) => l.id === 'minwage')!.times), /^\d+ billion×$/); });
test('multiples read well', () => { assert.deepEqual([0.8, 2.44, 38.2, 1250, 8.4e12].map((x) => times(x)), ['0.8×', '2.4×', '38×', '1,250×', '8.4 trillion×']); });

test('every price has a source with name, link, date, licence and tier; press items only if approved', () => {
  for (const e of index) for (const i of load(e.code.toLowerCase()).items) {
    const s = sources[i.src]; assert.ok(s?.name && /^https?:\/\//.test(s.url) && /^\d{4}-\d\d-\d\d$/.test(s.retrieved) && s.licence, `${e.code} ${i.id}`); assert.equal(i.tier, s.tier, `${e.code} ${i.id} tier`);
    if (i.tier === 'press') assert.ok(approved.includes(`${e.code}/${i.id}`), `${e.code}/${i.id} is not approved`);
  }
});
test('every offered country and year prints at least three finite, positive lines that fit', () => {
  let n = 0;
  for (const e of index) { const c = load(e.code.toLowerCase());
    for (let y = e.years[0]; y <= e.years[1]; y++) { const r = makeReceipt(c, y); if (e.gaps.includes(y)) { assert.equal(r, null); continue; }
      assert.ok(r && r.lines.length >= 3, `${e.code} ${y}`); n++; assert.ok(r.lines.length <= 13, `${e.code} ${y} too long`);
      for (const l of r.lines) { const a = nb(money(l.then, c, r.era)), b = nb(money(l.now, c)), t = times(l.times); assert.ok(l.then > 0 && l.now > 0 && Number.isFinite(l.times)); assert.ok(l.nowDate.slice(0, 4) > String(y), `${e.code} ${y} ${l.id}: now is not later than then`);
        assert.ok(/[1-9]/.test(a) && /[1-9]/.test(b), `${e.code} ${y} ${l.id}: shows as zero (${a}, ${b})`); assert.ok(a.length + b.length <= 34 && t.length <= 16 && l.name.length <= 48, `${e.code} ${y} ${l.id}: too wide (${l.name} ${a} ${b} ${t})`); } } }
  assert.ok(n > 9000);
});
test('thin years point to the nearest working year', () => { const e = index.find((x) => x.code === 'UG')!; assert.ok(!hasYear(e, 1979)); assert.ok(hasYear(e, nearestYear(e, 1979))); assert.equal(makeReceipt(load('ug'), 1979), null); });
test('launch receipts for 1998 have at least three lines; country files stay small', () => { for (const e of index.filter((x) => x.launch)) assert.ok(makeReceipt(load(e.code.toLowerCase()), 1998)!.lines.length >= 3); for (const f of readdirSync(new URL('../data/countries', import.meta.url))) if (f !== 'index.json') assert.ok(statSync(new URL('../data/countries/' + f, import.meta.url)).size < 25000, f); });
test('no jumps that look like a unit or currency mistake', () => {
  const odd: string[] = [];
  for (const e of index) { const c = load(e.code.toLowerCase()); for (const i of c.items) { const y = Object.keys(i.y).map(Number); for (const a of y) if (i.y[a + 1]) { const p = (k: number) => i.y[k] / (eraOf(c, k)?.per ?? 1), r = p(a + 1) / p(a), q = c.cpi?.y, real = i.old && q?.[a] && q[a + 1] ? i.y[a + 1] / q[a + 1][0] * q[a + 1][1] / (i.y[a] / q[a][0] * q[a][1]) : r /* phone charges jumped in years of very high inflation */; if ((real > 6 || real < 0.33) && i.group === 'retail' && !(e.code === 'BR' && a < 1994 /* Brazil really had prices rise twentyfold a year */)) odd.push(`${e.code} ${i.id} ${a}: ${r.toFixed(2)}`); } } }
  assert.deepEqual(odd, []);
});
test('farm prices and last known prices are labelled, only fill short receipts, and stay out of the total', () => {
  let rows = 0;
  for (const e of index) { const c = load(e.code.toLowerCase()); for (const i of c.items) if (i.group === 'farm') assert.ok(i.name.en.endsWith('(farm price)') && i.src === 'fao', `${e.code} ${i.id}`);
    for (let y = e.years[0]; y <= e.years[1]; y++) { const r = makeReceipt(c, y); if (!r) continue; const shop = r.lines.filter((l) => l.retail && !l.old).length, farm = r.lines.filter((l) => l.farm || l.old).length; rows += farm;
      assert.ok(!farm || shop + farm <= 6, `${e.code} ${y}`); assert.equal(r.basket?.count ?? 0, shop > 1 ? shop : 0); } }
  assert.ok(rows > 10000, String(rows));
});
test('last known prices say so, never lead the story, and are older than any current price', () => {
  let n = 0; const s = J('../src/i18n/en.json');
  for (const e of index) { const c = load(e.code.toLowerCase()); for (const i of c.items) if (i.old) { n++; assert.ok(Math.max(...Object.keys(i.y).map(Number)) <= +i.now[1].slice(0, 4) - 5, `${e.code} ${i.id}`); assert.notEqual(i.group, 'ref'); }
    for (let y = e.years[0]; y <= e.years[1]; y++) { const r = makeReceipt(c, y); if (!r) continue; assert.ok(!r.jump.old && r.lines.some((l) => !l.old && l.id !== 'gdp'), `${e.code} ${y}`); const v = view(r, s, 'en', '2027-01-01', 2027); v.rows.forEach((w, k) => { assert.equal(w.date.startsWith('last known'), r.lines[k].old); assert.ok(!(r.lines[k].old && w.top)); }); } }
  assert.ok(n > 400, String(n));
});
test('a local call comes back to the round charge people paid', () => { for (const [cc, y, v] of [['in', 1995, 0.8], ['jp', 1994, 10], ['bd', 1992, 1.7], ['ke', 1996, 3.5]] as const) assert.equal(load(cc).items.find((i) => i.id === 'phone')!.y[y], v, cc); });
test('sources without clear reuse terms stay out: the owner had them removed', () => {
  const gone = ['adac', 'ffa', 'anp', 'dieese', 'press_in_petrol']; for (const g of gone) assert.ok(!(g in sources), g); assert.deepEqual(approved, []);
  for (const e of index) for (const i of load(e.code.toLowerCase()).items) assert.ok(!gone.includes(i.src) && i.tier === 'official', `${e.code} ${i.id}`);
  for (const d of ['series', 'manual']) for (const f of readdirSync(new URL(`../data/${d}`, import.meta.url))) assert.doesNotMatch(readFileSync(new URL(`../data/${d}/${f}`, import.meta.url), 'utf8'), /"src": ?"(adac|ffa|anp|dieese|press_in_petrol)"/, f);
});
test('each farm price fits the years around it after general inflation', () => {
  const odd: string[] = [];
  for (const e of index) { const c = load(e.code.toLowerCase()); for (const i of c.items) if (i.group === 'farm') { const y = Object.keys(i.y).map(Number).filter((k) => c.cpi?.y[k]), real = (k: number) => i.y[k] / c.cpi!.y[k][0] * c.cpi!.y[k][1]; // in today's money: the currency of the time cancels out
    for (let n = 1; n < y.length; n++) { const r = real(y[n]) / real(y[n - 1]); if (y[n] - y[n - 1] < 4 && (r > 2.6 || r < 1 / 2.6)) odd.push(`${e.code} ${i.id} ${y[n]}: ${r.toFixed(2)}`); } } }
  assert.deepEqual(odd, []);
});
test('the petrol survey agrees with official averages where both exist', () => { // the EU's yearly average for Germany, and the Delhi price India's ministry lists for November 2010
  const p = J('series/_pump.json'); for (const [cc, y, official] of [['IND', '2010', 52.59], ['DEU', '2010', 1.391]] as const) { const r = p[cc].petrol[y] * (cc === 'IND' ? 45.0 : 0.7335) / official; assert.ok(r > 0.9 && r < 1.15, `${cc}: ${r}`); }
  for (const [cc, v] of Object.entries<any>(p)) if (v.now?.month === '2016-11') assert.ok(Math.abs(v.now.off) <= 0.2, cc);
});
test('small amounts of money without cents keep their decimals', () => { const c = load('tr'); assert.equal(nb(money(2.143, c, eraOf(c, 1975))), 'TL 2,14'); assert.equal(nb(money(14.44, c, eraOf(c, 1975))), 'TL 14'); assert.equal(nb(money(5, c, eraOf(c, 1975))), 'TL 5'); });
