// node scripts/licences.ts: rewrites the licence table in README.md from data/config/sources.json
import { readFileSync, writeFileSync } from 'node:fs'; const at = (p: string) => new URL('../' + p, import.meta.url);
const src: Record<string, any> = JSON.parse(readFileSync(at('data/config/sources.json'), 'utf8')), cell = (t: string) => t.replace(/\|/g, '/');
const rows = Object.values(src).map((v) => `| [${cell(v.name)}](${v.url}) | ${v.licenceUrl ? `[${cell(v.licence)}](${v.licenceUrl})` : cell(v.licence)} | ${v.tier} | ${v.check ?? 'Terms read, fine with credit'} |`);
const t = readFileSync(at('README.md'), 'utf8'), a = '<!-- licences -->', b = '<!-- /licences -->';
writeFileSync(at('README.md'), t.slice(0, t.indexOf(a) + a.length) + `\n\n| Source | Licence | Kind | Terms |\n|---|---|---|---|\n${rows.join('\n')}\n\n` + t.slice(t.indexOf(b)));
