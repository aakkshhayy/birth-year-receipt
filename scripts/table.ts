// Plain-text receipt: node scripts/table.ts in 1998
import { readFileSync } from 'node:fs';
import { makeReceipt } from '../src/lib/receipt.ts'; import { money, times } from '../src/lib/money.ts';
const S = JSON.parse(readFileSync('data/config/sources.json', 'utf8'));
for (const a of process.argv.slice(2)) {
  const [cc, y] = a.split('/'); const c = JSON.parse(readFileSync(`data/countries/${cc}.json`, 'utf8')); const r = makeReceipt(c, +y);
  console.log(`\n${c.name.en} ${y}` + (r?.era ? ` (then in ${r.era.name})` : '')); if (!r) { console.log('  no receipt'); continue; }
  for (const l of r.lines) console.log(`  ${l.name.padEnd(36)} ${money(l.then, c, r.era).padStart(18)} ${money(l.now, c).padStart(16)} ${times(l.times).padStart(16)}  ${l.nowDate.padEnd(10)} ${l.tier} ${S[l.src].name.slice(0, 40)}`);
  if (r.basket) console.log(`  ${('ONE OF EACH (' + r.basket.count + ')').padEnd(36)} ${money(r.basket.then, c, r.era).padStart(18)} ${money(r.basket.now, c).padStart(16)} ${times(r.basket.times).padStart(16)}`);
  if (r.cpi) console.log(`  what ${money(r.cpi.then, c, r.era)} bought then costs ${money(r.cpi.now, c)} in ${r.cpi.date}`);
}
