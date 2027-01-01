import type en from '../i18n/en.json';
export type Strings = typeof en;
/** Fill {placeholders}. */
export const fill = (s: string, v: Record<string, string | number> = {}) => s.replace(/\{(\w+)\}/g, (_, k) => String(v[k] ?? ''));
export const esc = (s: unknown) => String(s).replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[c]!);
export const flag = (cc: string) => String.fromCodePoint(...[...cc.toUpperCase()].map((c) => 0x1f1a5 + c.charCodeAt(0)));
/** '2026-11' -> 'Nov 2026'; '2025-26' (a financial year) and '2025' stay as they are. */
export function when(d: string, lang = 'en'): string {
  const m = /^(\d{4})-(\d\d)(?:-(\d\d))?$/.exec(d); if (!m || +m[2] > 12) return d.replace(/^(\d{4})-(\d\d)$/, '$1/$2');
  return new Intl.DateTimeFormat(lang === 'en' ? 'en-GB' : lang, { month: 'short', year: 'numeric', timeZone: 'UTC', ...(m[3] && +m[3] !== 1 && d.length > 7 ? { day: 'numeric' } : {}) }).format(Date.UTC(+m[1], +m[2] - 1, +(m[3] ?? 1)));
}
export const hash = (s: string) => [...s].reduce((h, c) => (h * 31 + c.charCodeAt(0)) >>> 0, 7);
