// Writes CHECKPOINT-1.md from the built data: node scripts/checkpoint1.ts [folder of a --press-all build]
import { readFileSync, writeFileSync } from 'node:fs'; import { makeReceipt } from '../src/lib/receipt.ts'; import { money, times } from '../src/lib/money.ts'; import type { Country, IndexEntry } from '../src/lib/types.ts';
const J = (p: string) => JSON.parse(readFileSync(p, 'utf8')), S = J('data/config/sources.json'), index: IndexEntry[] = J('data/countries/index.json'), pressDir = process.argv[2];
const short: Record<string, string> = { wb_cpi: 'World Bank', wb_gdp: 'World Bank', wb_fx: 'World Bank', wb_gold: 'World Bank, world price', bigmac: 'The Economist', wfp: 'World Food Programme', bls: 'BLS', eia: 'EIA', usps: 'USPS', ons: 'ONS', ppac: 'PPAC', rbi: 'RBI', in_budget: 'Union Budget speeches', jp_retail: 'Statistics Bureau of Japan', ffa: 'Federal Film Board', munich: 'City of Munich', ec_oil: 'European Commission', insee: 'INSEE', statcan_food: 'Statistics Canada', statcan_gas: 'Statistics Canada', anp: 'ANP', ipea: 'Ipeadata', ipea_fx: 'Ipeadata', psa: 'PSA', pakfin: 'Economic Survey', nbs: 'NBS', adac: 'ADAC', press_in_petrol: 'freefincal.com', press_ng_petrol: 'Intelpoint, Nairametrics' };
const order = ['us', 'gb', 'in', 'jp', 'de', 'fr', 'ca', 'br', 'ph', 'pk', 'ng'], load = (cc: string, dir = 'data/countries'): Country => J(`${dir}/${cc}.json`);
const src = (c: Country, l: { id: string; src: string }) => (c.code === 'BR' && l.id === 'usd' ? 'Ipeadata' : l.src === 'wb_gold' && c.code === 'BR' ? 'World Bank + Ipeadata' : short[l.src]);
function table(cc: string, y: number): string {
  const c = load(cc), r = makeReceipt(c, y); if (!r) return `**${c.name.en} ${y}:** no receipt\n`;
  const rows = r.lines.map((l) => `| ${l.name}${l.peg ? ' †' : ''} | ${money(l.then, c, r.era)} | ${money(l.now, c)} (${l.nowDate}) | ${times(l.times)} | ${src(c, l)} | ${l.tier} |`);
  if (r.basket) rows.push(`| **One of each (${r.basket.count} everyday items)** | **${money(r.basket.then, c, r.era)}** | **${money(r.basket.now, c)}** | **${times(r.basket.times)}** | | |`);
  if (r.cpi) rows.push(`| What ${money(r.cpi.then, c, r.era)} bought then | | ${money(r.cpi.now, c)} (${r.cpi.date}) | | World Bank | official |`);
  return `**${c.name.en} ${y}**${r.era ? `, then in ${r.era.name}, now in ${c.currency.name}` : ''}\n\n| Item | Then | Now | Times | Source | Tier |\n|---|---:|---:|---:|---|---|\n${rows.join('\n')}\n`;
}
const withItem = (id: string) => index.filter((e) => load(e.code.toLowerCase()).items.some((i) => i.id === id || (id === 'wfp' && i.id.startsWith('wfp')))).length;
const press = pressDir ? order.flatMap((cc) => load(cc, pressDir).items.filter((i) => i.tier === 'press').map((i) => ({ cc, i, c: load(cc, pressDir) }))) : [];
const pressRows = press.map(({ cc, i, c }) => { const y = Object.keys(i.y).map(Number), pick = [y[0], ...[1975, 1998].filter((k) => i.y[k] && k !== y[0])]; return `| \`${cc.toUpperCase()}/${i.id}\` | ${i.name.en} | ${y[0]} to ${y.at(-1)} (${y.length} years) | ${pick.map((k) => `${k}: ${money(i.y[k], c, makeReceipt(c, k)?.era ?? c.eras.find((e) => k <= e.to) ?? null)}`).join(', ')} | [${short[i.src]}](${S[i.src].url}) |`; });
const total = index.reduce((n, e) => n + e.years[1] - e.years[0] + 1 - e.gaps.length, 0);
const launch = order.map((cc) => { const b = J(`data/baskets/${cc}.json`), e = index.find((x) => x.code === cc.toUpperCase())!, c = load(cc); const n = [1975, 1998, 2010].map((y) => makeReceipt(c, y)?.lines.length ?? 0); return `| ${c.name.en} | ${b.why} | ${e.years[0]} | ${n.join(' / ')} |`; });
const lic = Object.entries<any>(S).map(([, s]) => `| [${s.name}](${s.url}) | ${s.tier} | ${s.licenceUrl ? `[${s.licence}](${s.licenceUrl})` : s.licence} | ${s.termsRead ? 'yes' : 'no'} |`);
writeFileSync('CHECKPOINT-1.md', readFileSync('scripts/checkpoint1.head.md', 'utf8')
  .replaceAll('{{COUNTRIES}}', String(index.length)).replace('{{TOTAL}}', total.toLocaleString('en')).replace('{{BIGMAC}}', String(withItem('bigmac'))).replace('{{WFP}}', String(withItem('wfp')))
  .replace('{{Y1960}}', String(index.filter((e) => e.years[0] <= 1960).length)).replace('{{Y1980}}', String(index.filter((e) => e.years[0] <= 1980).length))
  .replace('{{LAUNCH}}', launch.join('\n')).replace('{{PRESS}}', pressRows.join('\n')).replace('{{LICENCES}}', lic.join('\n'))
  .replace('{{R1998}}', order.map((cc) => table(cc, 1998)).join('\n')).replace('{{ROTHER}}', ['us', 'in', 'jp'].flatMap((cc) => [table(cc, 1975), table(cc, 2010)]).join('\n')));
