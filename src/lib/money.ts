import type { Country, Era } from './types.ts';
/** The currency people used on 1 July of that year, if it was not today's. */
export const eraOf = (c: Country, year: number): Era | null => c.eras.find((e) => year <= e.to) ?? null;

const cache = new Map<string, Intl.NumberFormat>();
function nf(locale: string, o: Intl.NumberFormatOptions): Intl.NumberFormat {
  const k = locale + JSON.stringify(o); let f = cache.get(k);
  if (!f) cache.set(k, (f = new Intl.NumberFormat(locale + '-u-nu-latn', o)));
  return f;
}
function decimals(v: number, c: Country, old: Era | null): number {
  const d = old ? old.decimals : c.currency.decimals, a = Math.abs(v);
  if (a >= 10000) return 0;
  if (a > 0 && a < 0.1 && d) return Math.min(8, 1 - Math.floor(Math.log10(a)) - (Number(a.toPrecision(1)) === a ? 1 : 0)) || 2;
  if (!old && c.currency.whole && a >= 100) return 0;
  if (!d && a < 10 && Math.abs(Math.round(a) / a - 1) > 0.02) return 2; // 2.14 old lira is not "2": it had kuruş then, even if the books list none
  return d;
}
/** Format an amount the way the country writes money. `old` = a former currency, or null for today's. `short` drops cents that say nothing. */
export function money(v: number, c: Country, old: Era | null = null, short = false): string {
  const d = short && (Number.isInteger(v) || v >= 100) ? 0 : decimals(v, c, old), f = nf(c.locale, { style: 'currency', currency: c.currency.code, currencyDisplay: 'narrowSymbol', minimumFractionDigits: d, maximumFractionDigits: d });
  const sym = old ? old.symbol : c.currency.symbol;
  const parts = f.formatToParts(v); let out = '';
  parts.forEach((p, i) => {
    let t = p.value;
    if (p.type === 'currency') {
      if (sym) t = sym;
      const next = parts[i + 1], prev = parts[i - 1]; // letters need a gap before digits: "Cg 5", not "Cg5"
      if (/[\p{L}.]$/u.test(t) && next && (next.type === 'integer' || next.type === 'minusSign')) t += '\u00a0';
      if (prev && prev.type !== 'literal' && /^\p{L}/u.test(t)) t = '\u00a0' + t;
    }
    out += t;
  });
  if (c.currency.code === 'CVE' && !old && !d) out = out.replace(/\D*$/, '') + '$00'; // the sign sits between escudos and centavos
  return out.replace(/[\u200b\u200e\u200f\u061c]/g, '').replace(/\u202f/g, '\u00a0').replace(/￥/g, '¥').trim();
}
const WORDS: [number, string][] = [[1e15, 'quadrillion'], [1e12, 'trillion'], [1e9, 'billion'], [1e6, 'million']];
/** 2.4×, 38×, 1,250×, 8.4 trillion× */
export function times(x: number, locale = 'en'): string {
  for (const [n, w] of WORDS) if (x >= n) return `${nf(locale, { maximumFractionDigits: x / n < 10 ? 1 : 0 }).format(x / n)} ${w}×`;
  return nf(locale, x < 0.095 ? { maximumSignificantDigits: 1 } : { maximumFractionDigits: x < 9.95 ? 1 : 0, minimumFractionDigits: x < 9.95 ? 1 : 0 }).format(x) + '×';
}
