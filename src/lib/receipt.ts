import type { Country, IndexEntry, Line, Receipt, Text } from './types.ts';
import { eraOf } from './money.ts';
export const MIN_LINES = 3, MAX_RETAIL = 9, FILL_TO = 6; // farm prices, and prices nobody collects any more, only fill a receipt up to six everyday lines
export const tr = (t: Text, lang: string) => t[lang] ?? t.en;
export const hasYear = (c: Pick<IndexEntry, 'years' | 'gaps'>, y: number) => y >= c.years[0] && y <= c.years[1] && !c.gaps.includes(y);
/** The closest year that prints a real receipt; ties go to the earlier year. */
export function nearestYear(c: Pick<IndexEntry, 'years' | 'gaps'>, y: number): number {
  for (let d = 0; d < 200; d++) { if (hasYear(c, y - d)) return y - d; if (hasYear(c, y + d)) return y + d; }
  return c.years[1];
}
/** Build the receipt, or null when there is not enough data for an honest one. */
export function makeReceipt(c: Country, year: number, lang = 'en'): Receipt | null {
  if (!hasYear(c, year)) return null;
  const era = eraOf(c, year), per = era?.per ?? 1, all: Line[] = [];
  for (const i of c.items) {
    const then = i.y[year];
    if (then) all.push({ id: i.id, name: tr(i.name, lang), note: i.note && tr(i.note, lang), show: !!i.show, old: !!i.old, src: i.src, tier: i.tier, retail: i.group === 'retail', farm: i.group === 'farm', then, now: i.now[0], nowDate: i.now[1], times: i.now[0] / (then / per), peg: !!i.peg?.includes(year) });
  }
  if (all.length < MIN_LINES || !all.some((l) => !l.old && l.id !== 'gdp')) return null; // at least one real price that can still be checked today
  let n = 0, room = FILL_TO - all.filter((l) => l.retail && !l.old).length;
  const lines = all.filter((l) => l.retail && !l.old ? ++n <= MAX_RETAIL : !l.retail && !l.farm || room-- > 0), fresh = lines.filter((l) => !l.old), retail = fresh.filter((l) => l.retail), farm = fresh.filter((l) => l.farm); // totals and headlines only use prices with a current "now"
  const then = retail.reduce((s, l) => s + l.then, 0), now = retail.reduce((s, l) => s + l.now, 0), k = c.cpi?.y[year];
  const pool = retail.length ? retail : farm.length ? farm : fresh.filter((l) => l.id !== 'gdp'); // a salary-like figure is not something that "cost" money
  return {
    country: c, year, era, lines, dropped: all.length - lines.length,
    basket: retail.length > 1 ? { then, now, times: now / (then / per), count: retail.length } : null,
    cpi: k ? { then: k[0], now: k[1], date: c.cpi!.now } : null,
    jump: pool.reduce((a, b) => (b.times > a.times ? b : a)), serial: `${c.code}${year}${String(lines.length).padStart(2, '0')}`,
  };
}
