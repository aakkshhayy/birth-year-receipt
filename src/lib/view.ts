// The words on a receipt, worked out once and used by the page, the pictures and the posts.
import type { Line, Receipt } from './types.ts';
import { money, times } from './money.ts'; import { tr } from './receipt.ts'; import { fill, hash, when, type Strings } from './text.ts';
export interface Row { id: string; name: string; then: string; now: string; date: string; times: string; hint: string; peg: boolean; top: boolean; retail: boolean; old: boolean; n: number }
export interface View {
  cc: string; country: string; year: number; shop: string; branch: string; serial: string; checked: string; currencies: string; rows: Row[];
  basket: { label: string; then: string; now: string; times: string } | null; cpi: { then: string; now: string; date: string; text: string } | null;
  smallPrint: string; joke: string; jump: Row; post: string; description: string; title: string; hasRetail: boolean;
}
export function view(r: Receipt, s: Strings, lang: string, checked: string, thisYear: number): View {
  const c = r.country, country = tr(c.name, lang), T = (v: number) => money(v, c, r.era), N = (v: number) => money(v, c), year = r.year;
  const pool = r.lines.filter((l) => !l.peg && !l.old && l.id !== 'gdp'), top = new Set([...pool].sort((a, b) => b.times - a.times).slice(0, 3).filter((l) => l.times >= 1.05).map((l) => l.id));
  const row = (l: Line): Row => ({ id: l.id, name: l.name, then: T(l.then), now: N(l.now), date: l.old ? fill(s.lastKnown, { date: when(l.nowDate, lang) }) : when(l.nowDate, lang), times: times(l.times, lang), hint: l.peg ? s.pegged : l.show ? l.note ?? '' : '', peg: l.peg, top: top.has(l.id), retail: (l.retail || l.farm) && !l.old, old: l.old, n: l.times });
  const jump = row(r.jump), k = r.cpi && { then: money(r.cpi.then, c, r.era, true), now: money(r.cpi.now, c, null, true), date: when(r.cpi.date, lang) }, hasRetail = r.lines.some((l) => (l.retail || l.farm) && !l.old);
  const v = { year, country, item: jump.name, then: jump.then, now: jump.now }, cv = k && { ...v, then: k.then, now: k.now };
  return {
    cc: c.code, country, year, hasRetail, rows: r.lines.map(row), jump, serial: r.serial, title: fill(s.ogTitle, v), checked: fill(s.checked, { date: when(checked, lang) }),
    shop: fill(s.shop, v), branch: fill(s.branch, v), currencies: r.era ? fill(s.money, { then: r.era.name, now: c.currency.name }) : '',
    basket: r.basket && { label: fill(s.basket, { n: r.basket.count }), then: T(r.basket.then), now: N(r.basket.now), times: times(r.basket.times, lang) },
    cpi: k && { ...k, text: fill(s.cpi, { ...k, year }) }, smallPrint: c.note && year <= c.note.until ? tr(c.note, lang) : '',
    joke: fill(s.jokes[hash(r.serial) % s.jokes.length], { year, age: thisYear - year }),
    post: fill(hasRetail || !cv ? s.post : s.postCpi, hasRetail || !cv ? v : cv), description: fill(hasRetail || !cv ? s.ogDescription : s.ogDescriptionCpi, hasRetail || !cv ? v : cv),
  };
}
