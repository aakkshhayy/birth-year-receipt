"""data/series + data/config + data/baskets  ->  data/countries/<cc>.json (one file per country) and data/countries/index.json
Run: python3 scripts/build_data.py            official items only
     python3 scripts/build_data.py --press-all --out /tmp/x   preview with every press item, written somewhere else
Press items go in only when listed in data/config/press_approved.json.
"""
import json, sys, datetime as dt, re
from pathlib import Path
from babel import Locale
from babel.numbers import get_territory_currencies, get_currency_precision, get_currency_symbol, get_currency_name
ROOT = Path(__file__).resolve().parents[1]; S = ROOT / 'data/series'; CFG = ROOT / 'data/config'; OUT = Path(sys.argv[sys.argv.index('--out') + 1]) if '--out' in sys.argv else ROOT / 'data/countries'
J = lambda p: json.loads(Path(p).read_text())
C, BASE, ERAS, SOURCES = J(CFG / 'countries.json'), J(CFG / 'baseline.json'), J(CFG / 'eras.json'), J(CFG / 'sources.json')
CPI, GDP, GDPUSD, FX, BIG, WFP = (J(S / f'_{n}.json') for n in ('wb_cpi', 'wb_gdppc', 'wb_gdppc_usd', 'wb_fx', 'bigmac', 'wfp'))
APPROVED = set(J(CFG / 'press_approved.json')['approved']); PRESS_ALL = '--press-all' in sys.argv
WB = J(S / '_wb_countries.json')
YEAR = int(max(v['retrieved'] for v in SOURCES.values())[:4])  # birth years end the year before this
EN = Locale('en'); OLDEST = 1925; LOG = []; MIN_LINES = 3
sig = lambda v, n=6: float(f'{v:.{n}g}')
def nice(v): v = sig(v); return int(v) if v == int(v) else v
def series(name):
    p = S / f'{name}.json'
    if p.exists(): return J(p)
    for f in (ROOT / 'data/manual').glob('*.json'):  # figures copied by hand from documents, each with its proof
        q = J(f)
        if q['id'] == name:
            if 'dated' in q:
                ds = sorted(q['dated']); q['values'] = {str(y): q['dated'][max(d for d in ds if d <= f'{y}-07-01')] for y in range(q['years'][0], q['years'][1] + 1)}
            if 'now' not in q: q['now'] = series(q['nowSeries'])['now']
            return q
    raise SystemExit(f'no series called {name}')

class Country:
    def __init__(s, cc):
        s.cc, s.iso3 = cc, WB[cc]['id']; s.basket = J(ROOT / f'data/baskets/{cc.lower()}.json') if (ROOT / f'data/baskets/{cc.lower()}.json').exists() else None
        L = get_territory_currencies(cc, start_date=dt.date(1940, 1, 1), end_date=dt.date(YEAR, 12, 30), tender=True, non_tender=False, include_details=True)
        cur = C['currencyNow'].get(cc) or [x['currency'] for x in L if not x['to']][-1]; s.cur = cur
        s.eras = ERAS.get(cc, {}).get('eras', [])
        s.eraEnd = [int(e['until'][:4]) - (e['until'][5:] < '07-01') for e in s.eras]  # last year whose 1 July fell in that currency
        if cc in C['start']: s.start = C['start'][cc]
        else:
            f = next((x['from'] for x in L if x['currency'] == (s.eras[0]['code'] if s.eras else cur)), None) or next((x['from'] for x in L if x['currency'] == cur), None)
            s.start = max(1920, f.year + (f > dt.date(f.year, 7, 1))) if f else 1960
    def era(s, y):
        for e, end in zip(s.eras, s.eraEnd):
            if y <= end: return e
    def per(s, y): e = s.era(y); return e['per'] if e else 1
    def fx(s, y):
        """official rate, today's currency per US$, average of year y; None if missing or clearly not consistent with the GDP figures"""
        if s.basket and s.basket.get('fxSeries'): return series(s.basket['fxSeries'])['values'].get(str(y))
        v = FX.get(s.iso3, {}).get(str(y))
        if not v: return None
        if s.cc in C['euroFrom'] and y < C['euroFrom'][s.cc]: v /= ERAS[s.cc]['eras'][-1]['per']
        d = C['fxDivide'].get(s.cc)
        if d and y <= d['until']: v /= d['by']
        return v
    def ratio(s, y):
        g, u, v = GDP.get(s.iso3, {}).get(str(y)), GDPUSD.get(s.iso3, {}).get(str(y)), s.fx(y)
        return v / (g / u) if g and u and v else None
    def ok(s, y, lo, hi): r = s.ratio(y); return r is None or lo <= r <= hi
    def then(s, v, y): return nice(v * s.per(y))  # today's units -> units of the currency used in year y
    def pegged(s):
        """years just before the official rate jumped at least 2.2x in a year or two while shop prices did not (often a sign the street rate was already higher)"""
        c, bad = CPI.get(s.iso3, {}), set()
        for y in range(s.start, YEAR - 2):
            a = s.fx(y)
            for n in (1, 2):
                b = s.fx(y + n)
                if a and b and b / a >= 2.2 and str(y) in c and str(y + n) in c and c[str(y + n)] / c[str(y)] < 1 + (b / a - 1) * .45:
                    k = y
                    while s.fx(k) and 1 / 1.15 < s.fx(k) / a < 1.15 and y - k < 7: bad.add(k); k -= 1
        return bad
    def convert(s, v, ccy, y):
        """a source number written in currency ccy -> the currency in use in the country on 1 July of year y"""
        e = s.era(y); used = e['code'] if e else s.cur
        if ccy == used: return nice(v)
        have = 1 if ccy == s.cur else next((x['per'] for x in s.eras if x['code'] == ccy), None)
        if have is None: raise SystemExit(f'{s.cc} {y}: cannot convert {ccy}')
        return nice(v / have * (e['per'] if e else 1))
    # --- lines -------------------------------------------------------------
    def bigmac(s, item):
        b = BIG.get(s.iso3); 
        if not b: return []
        v = {}
        for y, o in b['values'].items(): v[y] = s.convert(o['v'], C['bigmacWrittenIn'].get(s.cc, {}).get(y, o['c']), int(y))  # exact official conversion if the row is written in the newer or older money
        if b['now']['c'] != s.cur or b['now']['d'] < '2024': LOG.append(f"{s.cc} Big Mac: latest row {b['now']}, dropped"); return []
        return [dict(item, y=v, now=[nice(b['now']['v']), b['now']['d']])]
    def baseline(s, key, until=None):
        it = {'id': key, **BASE[key]}; Y = range(s.start, YEAR); y, now = {}, None
        own = s.basket and s.basket.get('fxSeries')
        if own and key in ('usd', 'gold'):  # a country with its own exchange rate credits that source, not the World Bank
            src = series(own)['src']
            if key == 'usd': it['src'] = src
            else: it['note'] = {'en': f"{it['note']['en']} Exchange rate: {SOURCES[src]['name']}."}
        if key == 'gdp':
            if s.cc in C['skipGdp']: return []
            g = GDP.get(s.iso3, {}); y = {str(k): s.then(g[str(k)], k) for k in Y if str(k) in g}
            if y: k = max(y); now = [nice(g[k]), k]
        elif key in ('usd', 'gbp'):
            if key == 'usd':
                r = {k: s.fx(k) for k in Y if s.fx(k) and s.ok(k, .5, 2.2)}
            else: r = {k: 1 / FX['GBR'][str(k)] for k in Y if str(k) in FX['GBR']}
            y = {str(k): s.then(v, k) for k, v in r.items()}
            if y: k = max(r); now = [nice(r[k]), str(k)]
        elif key == 'gold':
            G = series('gold_usd_oz')['values']; unit, grams = C['goldUnit'].get(s.cc, ['1g', 1])
            rate = lambda k: 1 if s.cc in C['dollarUsers'] else (s.fx(k) if s.ok(k, .55, 1.8) else None)
            r = {k: G[str(k)] * rate(k) * grams / 31.1034768 for k in Y if str(k) in G and rate(k)}
            if unit != '1g': it['name'] = C['goldName'][unit]
            y = {str(k): s.then(v, k) for k, v in r.items()}
            if y: k = max(r); now = [nice(r[k]), str(k)]
        elif key == 'bigmac': return s.bigmac(it)
        elif key == 'bigmac_ez':
            b = BIG['EUZ']; own = BIG.get(s.iso3, {}).get('values', {})
            y = {k: nice(o['v']) for k, o in b['values'].items() if int(k) >= max(2002, C['euroFrom'][s.cc]) and k not in own}
            now = [nice(b['now']['v']), b['now']['d']]
        elif key in ('petrol_eu', 'diesel_eu'):
            p = S / f"eu_{'gr' if s.cc == 'GR' else s.cc.lower()}_{'euro95' if key == 'petrol_eu' else 'diesel'}.json"
            if not p.exists() or s.cc not in C['euroFrom']: return []
            q = J(p); y = {k: nice(v) for k, v in q['values'].items() if int(k) >= C['euroFrom'][s.cc]}; now = [nice(q['now']['v']), q['now']['d'][:7]]
        if until: y = {k: v for k, v in y.items() if int(k) <= until}
        if not y or not now or now[1] < '2023': return []
        return [dict(it, y=y, now=now)]
    @staticmethod
    def plain(com, unit):
        """'Oil (vegetable, imported)' -> 'Vegetable oil'; the unit is None when it is already in the name ('One egg')"""
        m = re.match(r'^(.*?)(?: \((.*)\))?$', com); base, spec = m[1], (m[2] or '').split(',')[0].strip()
        if base == 'Eggs': return ({'Unit': 'One egg', '10 pcs': '10 eggs', '30 pcs': '30 eggs'}.get(unit, 'Eggs'), None)
        if base == 'Bread' and unit in ('Unit', 'Loaf'): return 'Loaf of bread', None
        if base == 'Fuel': return 'Petrol', ''
        if base == 'Oil': return (f'{spec.capitalize()} oil' if spec else 'Cooking oil'), ''
        if base == 'Meat': return spec.capitalize() or 'Meat', ''
        return base + (f', {spec}' if spec in ('imported', 'local') else ''), ''
    def wfp(s):
        """World Food Programme market prices: up to six everyday foods, one market per food, only long, clean, current series"""
        want = (('rice', r'^Rice'), ('bread', r'^Bread'), ('flour', r'^(Wheat flour|Maize flour|Maize meal|Cassava flour)'), ('maize', r'^(Maize|Millet|Sorghum|Wheat)(?! (flour|meal|bran))'), ('sugar', r'^Sugar'), ('eggs', r'^Eggs'), ('oil', r'^Oil'),
                ('milk', r'^Milk \(|^Milk$'), ('meat', r'^Meat'), ('beans', r'^(Beans|Lentils|Cowpeas|Peas)'), ('potatoes', r'^Potatoes'), ('petrol', r'^Fuel \(petrol'))
        units = {'KG': '1 kg', 'L': '1 litre', 'Unit': '1', 'Loaf': '1 loaf', '10 pcs': '10', 'Pound': '1 lb', '500 G': '500 g', '750 ML': '750 ml', 'Libra': '1 lb', '30 pcs': '30'}
        pool = {k: [] for k, _ in want}
        for key, v in WFP.items():
            iso, market, com, unit, ccy = key.split('|')
            if iso != s.iso3 or unit not in units: continue
            y = {k: x for k, x in v.items() if int(k) >= s.start}
            if len(y) < 9 or min(y) > '2012' or max(y) < '2024': continue
            if ccy != s.cur and not any(e['code'] == ccy for e in s.eras): continue
            ks = sorted(y); jumps = [y[b] / y[a] for a, b in zip(ks, ks[1:]) if int(b) - int(a) == 1]
            if any(j > 4 or j < .25 for j in jumps): LOG.append(f'{s.cc} WFP {key}: year-on-year jump, dropped'); continue
            for k, rx in want:
                if re.search(rx, com):
                    pool[k].append(((market in ('National Average', WB[s.cc]['capital'])) * 4 + len(y), key, com, unit, market, ccy, y)); break
        out = []
        for k, _ in want:
            if not pool[k] or len(out) >= 6: continue
            _, key, com, unit, market, ccy, y = max(pool[k])
            label, units_ = s.plain(com, unit); market = re.sub(r' (City|Municipality|Commune|Market|Centre)$', '', re.split(r'[/(]', market)[0].strip()); place = '' if market == 'National Average' else f' ({market})'
            L = max(y); out.append({'id': f'wfp_{k}', 'name': {'en': f"{label if units_ is None else label + ', ' + units[unit]}{place}"}, 'src': 'wfp', 'tier': 'official', 'group': 'retail', 'y': {a: s.convert(b, ccy, int(a)) for a, b in y.items()}, 'now': [s.convert(y[L], ccy, YEAR), L]})
        return out
    def item(s, it):
        if 'baseline' in it: return s.baseline(it['baseline'], it.get('until'))
        d = {k: it[k] for k in ('id', 'name', 'tier', 'group', 'note', 'show') if k in it}
        if it.get('bigmac'): return s.bigmac({**d, 'src': 'bigmac'})
        if it['tier'] == 'press' and not PRESS_ALL and f"{s.cc}/{it['id']}" not in APPROVED: return []
        if 'wfp' in it:
            v = WFP[it['wfp']]; L = max(v); q = {'values': v, 'now': {'v': v[L], 'd': L}, 'ccy': it['wfp'].split('|')[4], 'src': 'wfp'}
        else: q = series(it['series'])
        y = {k: s.convert(v, q['ccy'], int(k)) for k, v in q['values'].items() if it.get('since', 0) <= int(k) <= it.get('until', 9999)}
        n = series(it['nowSeries'])['now'] if it.get('nowSeries') else q['now']; nc = n.get('c') or ('EUR' if s.cc in C['euroFrom'] else s.cur)
        return [dict(d, src=q['src'], y=y, now=[s.convert(n['v'], nc, YEAR), n['d']])]
    def cpi(s):
        c = CPI.get(s.iso3, {}); L = max(c, default='0')
        if L < '2022': return None
        y = {}
        for k, v in c.items():
            if int(k) < s.start or k >= L or v <= 0: continue
            base = 100; f = c[L] / v / s.per(int(k))
            while base * f < 10: base *= 10
            y[k] = [base, nice(base * f)]
        return {'y': y, 'now': L}
    def flag(s, items):
        bad = sorted(s.pegged())
        for i in items:
            if i['id'] in ('usd', 'gold') and bad and (w := [y for y in bad if str(y) in i['y']]): i['peg'] = w
        if bad: LOG.append(f'{s.cc}: sharp devaluation followed {bad}')
    def build(s):
        raw = s.basket['items'] if s.basket else [{'baseline': b} for b in ('bigmac', 'bigmac_ez', 'petrol_eu', 'diesel_eu', '_wfp', 'gold', 'gbp' if s.cc in C['dollarUsers'] else 'usd', 'gdp')]
        items = []
        for it in raw:
            k = it.get('baseline')
            if k == '_wfp': items += s.wfp()
            elif k in ('bigmac_ez',) and s.cc not in C['euroFrom']: continue
            else: items += s.item(it)
        for i in items: i['y'] = {k: v for k, v in sorted(i['y'].items()) if max(s.start, OLDEST) <= int(k) < int(i['now'][1][:4]) and v > 0}
        items = [i for i in items if i['y']]; s.flag(items)
        count = {y: sum(str(y) in i['y'] for i in items) for y in range(OLDEST, YEAR)}; years = [y for y, n in count.items() if n >= MIN_LINES]
        if not years: LOG.append(f'{s.cc}: never reaches {MIN_LINES} lines, no receipt'); return None
        loc = Locale.parse(f'und_{s.cc}'); lang = loc.language
        if s.cc in ('IN', 'PK', 'PH', 'NG', 'SG', 'KE', 'GH', 'ZA', 'UG', 'TZ', 'BD', 'LK', 'NP', 'MM', 'KH', 'BT', 'ET', 'MV', 'RW', 'ZM', 'MW') or str(loc.script or '') == 'Arab' or lang in ('ar', 'fa', 'he', 'ur', 'ps', 'ckb', 'dv', 'my', 'dz', 'ne', 'bn', 'mr'): lang = 'en'
        fxnow = next((s.fx(k) for k in range(YEAR - 1, 2014, -1) if s.fx(k)), 1); dec = get_currency_precision(s.cur)
        return {'code': s.cc, 'name': C['name'].get(s.cc) or {'en': EN.territories[s.cc]}, 'region': WB[s.cc]['region'], 'launch': bool(s.basket), 'locale': f'{lang}-{s.cc}',
                'currency': {'code': s.cur, 'name': get_currency_name(s.cur, 2, 'en'), 'decimals': 0 if dec == 0 else dec, 'whole': bool(fxnow >= 100), **({'symbol': C['symbol'][s.cur]} if s.cur in C['symbol'] else {})},
                'eras': [{'to': end, **{k: e[k] for k in ('code', 'name', 'symbol', 'per')}, 'decimals': get_currency_precision(e['code'])} for e, end in zip(s.eras, s.eraEnd) if end >= years[0]],
                'years': [years[0], years[-1]], 'gaps': [y for y in range(years[0], years[-1]) if y not in years], **({'note': s.basket['note']} if s.basket and 'note' in s.basket else {}),
                'cpi': s.cpi(), 'items': items}
if __name__ == '__main__':
    OUT.mkdir(parents=True, exist_ok=True); [f.unlink() for f in OUT.glob('*.json')]; idx = []
    for cc in sorted(WB):
        if cc in C['exclude']: continue
        try: d = Country(cc).build()
        except (IndexError, KeyError) as e: LOG.append(f'{cc}: {type(e).__name__} {e}'); continue
        if not d: continue
        for i in d['items']:
            assert i['src'] in SOURCES, i['src']
        (OUT / f'{cc.lower()}.json').write_text(json.dumps(d, ensure_ascii=False, separators=(',', ':')))
        idx.append({k: d[k] for k in ('code', 'name', 'region', 'launch', 'locale', 'years', 'gaps')} | {'cur': d['currency']['code']})
    (OUT / 'index.json').write_text(json.dumps(idx, ensure_ascii=False, separators=(',', ':'))); (OUT.parent / 'build.log').write_text('\n'.join(LOG))
    print(len(idx), 'countries;', len(LOG), 'log lines; largest file', max((f.stat().st_size, f.name) for f in OUT.glob('??.json')))
