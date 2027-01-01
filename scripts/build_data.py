"""data/series + data/config + data/baskets  ->  data/countries/<cc>.json (one file per country) and data/countries/index.json
Run: python3 scripts/build_data.py            official items only
     python3 scripts/build_data.py --press-all --out /tmp/x   preview with every press item, written somewhere else
Press items go in only when listed in data/config/press_approved.json.
"""
import json, sys, datetime as dt, re, math
from pathlib import Path
from babel import Locale
from babel.numbers import get_territory_currencies, get_currency_precision, get_currency_symbol, get_currency_name
ROOT = Path(__file__).resolve().parents[1]; S = ROOT / 'data/series'; CFG = ROOT / 'data/config'; OUT = Path(sys.argv[sys.argv.index('--out') + 1]) if '--out' in sys.argv else ROOT / 'data/countries'
J = lambda p: json.loads(Path(p).read_text())
C, BASE, ERAS, SOURCES = J(CFG / 'countries.json'), J(CFG / 'baseline.json'), J(CFG / 'eras.json'), J(CFG / 'sources.json')
CPI, GDP, GDPUSD, FX, BIG, WFP, DEFL = (J(S / f'_{n}.json') for n in ('wb_cpi', 'wb_gdppc', 'wb_gdppc_usd', 'wb_fx', 'bigmac', 'wfp', 'wb_defl'))
APPROVED = set(J(CFG / 'press_approved.json')['approved']); PRESS_ALL = '--press-all' in sys.argv
WB = J(S / '_wb_countries.json')
FAO, PUMP, POWER, FPMA, FARM = J(S / '_fao.json'), J(S / '_pump.json'), J(S / '_electricity.json'), J(S / '_fpma.json'), J(CFG / 'farm.json')['items']; PHONE = J(S / '_phone.json'); GAP = 5  # a last known price is only shown to people born at least this many years before it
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
        if ccy in (used, 'THEN'): return nice(v)  # THEN: the source wrote each year in that year's own money
        have = 1 if ccy == s.cur else next((x['per'] for x in s.eras if x['code'] == ccy), None)
        if have is None: raise SystemExit(f'{s.cc} {y}: cannot convert {ccy}')
        return nice(v / have * (e['per'] if e else 1))
    def prices(s, y):
        """the general price level, only ever used to check other prices: consumer prices, and before those begin the price level of the whole economy, joined where the two meet"""
        c, d, y = CPI.get(s.iso3, {}), DEFL.get(s.iso3, {}), str(y)
        if y in c: return c[y]
        m = min((k for k in c if d.get(k)), default=None)
        return d[y] * c[m] / d[m] if m and y < m and d.get(y) else d.get(y) if not c else None
    def money_of(s, y):
        """the currencies a figure for year y could be written in: that year's, or any later one if the source has since restated it"""
        return [e['code'] for e, end in zip(s.eras, s.eraEnd) if y <= end] + [s.cur]
    def worthless(s, y):
        """has general inflation since year y been more than twentyfold? Then a last known price from y says nothing to anyone today"""
        for d in (CPI, DEFL):
            c = d.get(s.iso3, {})
            if str(y) in c and max(c) > str(int(y) + 3): return c[max(c)] / c[str(y)] > 20
        return False
    def today(s, v, code): return v / next((e['per'] for e in s.eras if e['code'] == code), 1) if code != s.cur else v
    def steady(s, y, now):
        """Walk back from the newest year and leave out every price that is more than 2.5 times off the next one after allowing for general inflation: a mistyped year, or a change of unit or product"""
        out, last = {}, None
        for k in sorted(y, key=int, reverse=True):
            if last:
                a, b = s.prices(k), s.prices(last); move = y[last] / y[k]
                if a and b:
                    if not 1 / 2.5 < move / (b / a) < 2.5: continue
                elif not 1 / 3 < move < 3 or int(last) - int(k) > 6: break  # nothing to check a long gap against
            out[k] = y[k]; last = k
        return out
    # --- lines -------------------------------------------------------------
    def farm(s):
        """FAO farm prices. Each old figure has to be matched to a currency: by FAO's own converted column, or because only one currency gives a believable price. Anything else is left out."""
        out = []; euro = C['euroFrom'].get(s.cc)
        for it in FARM:
            raw = FAO.get(s.cc, {}).get(it['code'])
            if not raw: continue
            L = max(raw); y = {}
            old = L < str(YEAR - 5)  # FAO stopped getting this price: shown as the last known one, only to people born well before it
            e = s.era(int(L)); new = e['code'] if e else s.cur  # the money FAO's newest figure, and its converted column, are in
            now = s.today(raw[L].get('l') or raw[L]['s'], new); cl = s.prices(L) or s.prices(int(L) - 1)
            for k, o in raw.items():
                k_, v = int(k), o.get('l')
                if k_ < max(s.start, OLDEST) or not v or v < .2: continue  # two decimals at the source: below 0.2 the rounding is too coarse
                code = None; maybe = s.money_of(k_)
                if len(maybe) == 1: code = maybe[0]
                elif euro and k_ < euro and s.cc != 'BG': code = s.eras[-1]['code']
                if o.get('s', 0) >= 1:
                    std = s.today(o['s'], new); fit = [q for q in maybe if abs(s.today(v, q) / std - 1) < .06]
                    if code not in fit: code = fit[0] if len(fit) == 1 and not code else 'unclear' if code or not fit else None
                    if code == 'unclear': continue  # FAO's two columns disagree about the currency
                c = s.prices(k_); real = lambda q: q / now * cl / c  # then against now, after general inflation
                if c and cl:
                    fit = [q for q in ([code] if code else maybe) if 1 / 5 < real(s.today(v, q)) < 8]
                    if len(fit) != 1: continue
                    code = fit[0]
                elif not code: continue
                y[k] = s.today(v, code)
            y = s.steady(y, now); per = it.get('kg', 1) / 1000
            if old: y = {k: v for k, v in y.items() if int(k) <= int(L) - GAP}
            if len([k for k in y if int(k) < YEAR - 1]) < 8 or min(y) > '2012': continue
            out.append({'id': 'farm_' + it['id'], 'name': it['name'], 'src': 'fao', 'tier': 'official', 'group': 'farm', **({'old': True} if old else {}), 'y': {k: s.then(v * per, int(k)) for k, v in y.items()}, 'now': [nice(now * per), L]})
        out.sort(key=lambda i: -sum(1960 <= int(k) <= 2010 for k in i['y']) - next(f.get('plus', 0) for f in FARM if 'farm_' + f['id'] == i['id']))
        new, gone = ([i for i in out if bool(i.get('old')) == o] for o in (False, True)); order = ['farm_' + f['id'] for f in FARM]
        return [i for part in (new[:9], gone[:9]) for i in sorted(part, key=lambda i: order.index(i['id']))]  # prices that are still collected come first
    def pump(s):
        """Petrol from the GIZ survey: one November price in dollars, turned into local money at that November's official rate"""
        p = PUMP.get(s.iso3)
        if not p: return []
        n = p['now']; y = {}
        for k, usd in p['petrol'].items():
            a, r = s.fx(int(k)), p['nov'].get(k); near = s.fx(int(k) + 1)
            lo, hi = C['streetRate'].get(s.cc, (1, 0))
            if int(k) < s.start or not a or usd < .1 or lo <= int(k) <= hi: continue
            if r and not 1 / 1.3 < r < 1.3: continue  # a currency crash that year: shops and the survey may have used different rates
            if r is None:
                if s.cc not in C['dollarUsers'] and not (near and 1 / 1.15 < near / a < 1.15): continue  # the rate was moving and we do not know where it stood in November
                r = 1
            y[k] = s.then(usd * a * r, int(k))
        if not n or n['c'] == 'EUR' and s.cur != 'EUR':  # nobody publishes a pump price now: the survey's own last one
            L = max(y, default=''); old = {k: v for k, v in y.items() if int(k) <= int(L) - GAP} if L >= '2010' else {}
            return [dict({'id': 'petrol_nov', **BASE['petrol_nov']}, old=True, y=old, now=[nice(y[L] / s.per(int(L))), L])] if old else []
        v = n['v'] * (s.fx(YEAR - 2) or s.fx(YEAR - 3) or 1 if n['c'] == 'USD' and s.cc not in C['dollarUsers'] else 1)
        if len(y) < 2: return []
        return [dict({'id': 'petrol_nov', **BASE['petrol_nov']}, y=y, now=[nice(v), n['d']])]
    def phone(s):
        """A three-minute local call, turned back into local money at the official rate the countries used to report it in dollars. Nobody has collected it since, so the last one is the last known price."""
        y = {k: round(v * s.fx(int(k)), 3 - int(f'{v * s.fx(int(k)):e}'.split('e')[1]) - 1) for k, v in PHONE.get(s.iso3, {}).items() if int(k) >= s.start and s.fx(int(k))}; L = max(y, default=''); last = L
        for k in sorted(y, reverse=True)[1:]:  # a charge that suddenly moves more than threefold beyond inflation was probably written in another unit: everything before it goes
            a, b = s.prices(k), s.prices(last); move = y[last] / y[k] / (b / a if a and b else 1)
            if not 1 / 3 < move < 3: y = {q: v for q, v in y.items() if q >= last}; break
            last = k
        old = {k: s.then(v, int(k)) for k, v in y.items() if int(k) <= int(L) - GAP} if L >= '1996' else {}
        return [dict({'id': 'phone', **BASE['phone']}, old=True, y=old, now=[nice(y[L]), L])] if old else []
    def power(s):
        """Household electricity from Eurostat; the early years are published in ECU and turned back at the ECU rate of that year"""
        p = POWER['prices'].get(s.cc)
        if not p or p['now']['d'] < str(YEAR - 2): return []
        y = {}
        for k, v in {**p['eur'], **p['nac']}.items():
            if int(k) < s.start: continue
            e = s.era(int(k)); euro = C['euroFrom'].get(s.cc, 9999)
            if k in p['nac']: y[k] = s.convert(v * 100, e['code'] if e else s.cur, int(k)); continue
            code = 'EUR' if int(k) >= max(euro, 1999) and s.cc in C['euroFrom'] else s.eras[-1]['code'] if s.cc in C['euroFrom'] else s.cur
            r = 1 if code == 'EUR' else POWER['ecu'].get(code, {}).get(k)
            if r: y[k] = s.convert(v * r * 100, 'EUR' if code == 'EUR' else code, int(k))
        return [dict({'id': 'power', **BASE['power']}, y=y, now=[nice(p['now']['v'] * 100), p['now']['d']])] if len(y) > 3 else []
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
        elif key == 'power': return s.power()
        elif key == 'petrol_nov': return s.pump()
        elif key == 'phone': return s.phone()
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
    FOODS = (('rice', r'^Rice', 'Rice'), ('bread', r'^Bread(?!.*(Brotchen|Sabbath))', 'Bread'), ('flour', r'^Wheat \(flour', 'Wheat flour'), ('mealie', r'^(White roller m|Breakfast m|M)aize meal', 'Maize meal'), ('milk', r'^Milk(?!.*(powder|Camel))', 'Milk'), ('eggs', r'^Eggs', 'Eggs'),
             ('sugar', r'^Sugar', 'Sugar'), ('oil', r'^(Vegetable|Sunflower) oil', None), ('chicken', r'^(Chicken|Poultry)', 'Chicken'), ('beef', r'^Bea?ef', 'Beef'), ('pork', r'^Pork', 'Pork'), ('lamb', r'^(Mutton|Lamb) meat', 'Lamb'), ('potatoes', r'^Potatoes(?! \(sweet)', 'Potatoes'),
             ('tomatoes', r'^Tomatoes', 'Tomatoes'), ('onions', r'^Onions', 'Onions'), ('beans', r'^Beans', 'Beans'), ('pasta', r'^(Macaroni|Pasta)', 'Pasta'), ('tortillas', r'^Tortillas', 'Tortillas'), ('bananas', r'^Bananas(?! \(pl)', 'Bananas'), ('plantains', r'^(Plantains|Bananas \(pl)', 'Plantains'),
             ('cassava', r'^Cassava(?! \(flour)', 'Cassava'), ('gari', r'^Gari', 'Gari'), ('maize', r'^Maize(?! (meal|oil))(?!.*(flour|feedlot))', 'Maize'), ('millet', r'^Millet', 'Millet'), ('sorghum', r'^Sorghum(?! meal)', 'Sorghum'), ('taro', r'^Taro', 'Taro'), ('coconuts', r'^Coconut', 'Coconuts'), ('carrots', r'^Carrots', 'Carrots'))
    UNITS = {'Kg': '1 kg', 'Liter': '1 litre', '500 gms': '500 g', '900 gms': '900 g', '700 gms': '700 g', '800 gms': '800 g', '400 gms': '400 g', '500 ml': '500 ml', '750 ml': '750 ml', '2 Liters': '2 litres', '1.5 Liter': '1.5 litres', 'Libra': '1 lb', 'lb': '1 lb', '6 lbs': '6 lb', '5 kg': '5 kg', '2.5 kg': '2.5 kg', '2 kg': '2 kg', '2 Kg': '2 kg',
             '10 kg': '10 kg', '20 kg': '20 kg', '25 kg': '25 kg', '12.5 Kg': '12.5 kg', '3.5 kg': '3.5 kg', 'Dozen': '12', '1/2 Dozen': '6', '1 unit': 'one', '4 loaves': '4 loaves'}
    def fpma(s, have):
        """FAO shop prices for the kinds of food the World Food Programme does not cover here: national average or capital first, then the longest series"""
        pool = {}
        for key, v in FPMA.items():
            iso, market, com, unit, ccy = key.split('|'); unit = s.UNITS.get(unit)
            kind = next((f for f in s.FOODS if re.search(f[1], com)), None)
            if iso != s.iso3 or not unit or not kind or kind[0] in have or (unit == 'one') != (kind[0] == 'bread' and unit == 'one'): continue
            if ccy != s.cur and not any(e['code'] == ccy for e in s.eras): continue
            ccy = s.cur  # the FAO restates a whole series when money is replaced, even where the label still says the old code
            y = {k: x for k, x in v.items() if int(k) >= s.start}; now = y.get(max(y, default=''))
            if len(y) < 9 or min(y) > '2012' or max(y) < str(YEAR - 3): continue
            long = s.steady({k: s.today(x, ccy) for k, x in y.items()}, now)
            if len(long) < 9 or min(long) > '2012': LOG.append(f'{s.cc} FPMA {key}: jump, dropped'); continue
            pool.setdefault(kind[0], []).append(((market in ('National Average', WB[s.cc]['capital'])) * 4 + len(long) - ('imported' in com) - ('second' in com), key, kind, com, unit, market, ccy, {k: y[k] for k in long}))
        out = []
        for f in s.FOODS:
            if f[0] not in pool: continue
            _, key, kind, com, unit, market, ccy, y = max(pool[f[0]], key=lambda x: x[:2]); name = kind[2] or com.split(' (')[0]; spec = (re.search(r'\((\w+)', com) or ['', ''])[1].lower()
            if f[0] == 'bread': name = {'brown': 'Brown bread', 'white': 'White bread'}.get(spec, 'Bread'); name = 'Loaf of bread' if unit == 'one' else name
            if f[0] == 'beans' and spec in ('red', 'black'): name = f'{spec.capitalize()} beans'
            if f[0] == 'eggs' and unit in ('12', '6'): name = f'{unit} eggs'; unit = 'one'
            place = '' if market == 'National Average' else f' ({re.split(r"[/(,]", market)[0].strip()})'; L = max(y)
            out.append({'id': 'fpma_' + f[0], 'name': {'en': name + ('' if unit == 'one' else ', ' + unit) + place}, 'src': 'fpma', 'tier': 'official', 'group': 'retail', 'y': {k: s.convert(v, ccy, int(k)) for k, v in y.items()}, 'now': [s.convert(y[L], ccy, YEAR), L]})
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
        raw = s.basket['items'] if s.basket else [{'baseline': b} for b in ('bigmac', 'bigmac_ez', 'petrol_eu', 'petrol_nov', 'diesel_eu', 'power', '_wfp', '_farm', 'phone', 'gold', 'gbp' if s.cc in C['dollarUsers'] else 'usd', 'gdp')]
        if s.basket: n = next((i for i, it in enumerate(raw) if it.get('group') == 'ref' or it.get('baseline') in ('gold', 'usd', 'gbp', 'gdp')), len(raw)); raw = raw[:n] + [{'baseline': '_farm'}, {'baseline': 'phone'}] + raw[n:]  # only shows in years with few shop prices
        items = []
        for it in raw:
            k = it.get('baseline')
            if k == '_wfp': w = s.wfp(); items += w; items += s.fpma({i['id'][4:] for i in w} | {f[0] for f in s.FOODS for i in w if f[2] and i['name']['en'].startswith(f[2])})[:8 - len(w)]
            elif k == '_farm': items += s.farm()
            elif k in ('bigmac_ez',) and s.cc not in C['euroFrom']: continue
            else: items += s.item(it)
        for i in items: i['y'] = {k: v for k, v in sorted(i['y'].items()) if max(s.start, OLDEST) <= int(k) < int(i['now'][1][:4]) and v > 0}
        for i in items:  # the same thing never twice in one year: a shop price beats a farm price, and a yearly petrol average beats the November survey
            twin = i['id'][5:] if i['group'] == 'farm' else 'petrol' if i['id'] == 'petrol_nov' else None
            if twin: i['y'] = {k: v for k, v in i['y'].items() if not any(j is not i and j['group'] == 'retail' and not j.get('old') and (twin in j['id'].split('_') or j['name']['en'].lower().startswith(twin)) and k in j['y'] for j in items)}
        items = sorted((i for i in items if i['y'] and not (i.get('old') and s.worthless(i['now'][1]))), key=lambda i: 3 if i['group'] == 'ref' else 2 if i.get('old') and i['group'] == 'farm' else 1 if i.get('old') else 0); s.flag(items)  # what can still be bought and checked comes first
        on = {y: [i for i in items if str(y) in i['y']] for y in range(OLDEST, YEAR)}; years = [y for y, l in on.items() if len(l) >= MIN_LINES and any(not i.get('old') and i['id'] != 'gdp' for i in l)]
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
