"""Turn the raw downloads in data/raw into tidy yearly series in data/series/<id>.json.

Every series: {id, src, ccy, basis, values: {year: number}, now: {v, d}}
 - values are the numbers exactly as the source states them (or a plain average of its monthly numbers)
 - ccy is the currency code the numbers are written in
 - nothing is interpolated: a year without a sourced number is simply missing
Run: python3 scripts/extract.py
"""
import csv, datetime as dt, glob, io, json, os, re, sys, zipfile, html, subprocess
from collections import defaultdict
from pathlib import Path
import openpyxl, xlrd
ROOT = Path(__file__).resolve().parents[1]; RAW = Path(os.environ.get('RAW_DIR', ROOT / 'data/raw')); OUT = Path(os.environ.get('SERIES_DIR', ROOT / 'data/series'))  # the two settings let you try new downloads without touching the finished data
OUT.mkdir(exist_ok=True); COUNT = [0]; EMPTY = []
TODAY = max(v['retrieved'] for v in json.loads((ROOT / 'data/config/sources.json').read_text()).values()); YEAR = int(TODAY[:4]); OPEN = YEAR - (TODAY[5:7] < '04')  # TODAY is the newest "retrieved" date: one setting for every year limit here, in build_data.py and in the site build. OPEN is the newest year with prices, which may still be incomplete
MON = ['jan', 'feb', 'mar', 'apr', 'may', 'jun', 'jul', 'aug', 'sep', 'oct', 'nov', 'dec']

def num(x):
    try: return float(str(x).replace(',', '').strip())
    except (ValueError, TypeError): return None
def save(id, src, ccy, basis, values, now=None, **extra):
    values = {str(y): float(f'{v:.8g}') for y, v in sorted(values.items()) if v is not None}
    if not values: print('EMPTY', id); EMPTY.append(id); return
    r = extra.get('overlap')  # two tables joined: only if they agree within 7% in the years both cover
    if r and not 0.93 <= r <= 1.07: print(f'   REJECTED {id}: old and new tables differ (ratio {r})'); (OUT / f'{id}.json').unlink(missing_ok=True); return
    if now is None:
        y = max(values); now = {'v': values[y], 'd': y}
    now = {'v': float(f"{now['v']:.8g}"), 'd': now['d']}
    (OUT / f'{id}.json').write_text(json.dumps(dict(id=id, src=src, ccy=ccy, basis=basis, values=values, now=now, **extra), ensure_ascii=False, indent=0))
    COUNT[0] += 1
def monthly(id, src, ccy, m, min_months=10, **extra):
    """m: {'YYYY-MM': value} -> yearly averages where at least min_months are present; now = latest month"""
    by = defaultdict(list)
    for k, v in m.items():
        if v is not None: by[k[:4]].append(v)
    ks = sorted(k for k, v in m.items() if v is not None)
    save(id, src, ccy, 'average of the monthly prices', {y: sum(v) / len(v) for y, v in by.items() if len(v) >= min_months}, {'v': m[ks[-1]], 'd': ks[-1]}, **extra)

# ---------- global ----------
def worldbank():
    for ind, name in (('FP.CPI.TOTL', 'cpi'), ('NY.GDP.PCAP.CN', 'gdppc'), ('PA.NUS.FCRF', 'fx'), ('NY.GDP.PCAP.CD', 'gdppc_usd'), ('NY.GDP.DEFL.ZS', 'defl')):
        d = defaultdict(dict)
        for r in json.loads((RAW / f'worldbank/{ind}.json').read_text())[1]:
            if r['value'] is not None and r['countryiso3code']: d[r['countryiso3code']][r['date']] = r['value']
        (OUT / f'_wb_{name}.json').write_text(json.dumps(d)); print('wb', name, len(d))
    (OUT / '_wb_countries.json').write_text(json.dumps({c['iso2Code']: {'id': c['id'], 'region': c['region']['value'].strip(), 'capital': c['capitalCity']} for c in json.loads((RAW / 'worldbank/countries.json').read_text())[1] if c['region']['id'] != 'NA'}, ensure_ascii=False, indent=0))
def pinksheet():
    ws = openpyxl.load_workbook(RAW / 'pinksheet/CMO-Historical-Data-Annual.xlsx', read_only=True, data_only=True)['Annual Prices (Nominal)']
    rows = list(ws.iter_rows(values_only=True)); col = next(c for r in rows[:9] for c, v in enumerate(r) if str(v).strip().lower() == 'gold')
    save('gold_usd_oz', 'wb_pinksheet', 'USD', 'yearly average, US$ per troy ounce', {int(r[0]): num(r[col]) for r in rows if re.fullmatch(r'\d{4}(\.0)?', str(r[0]))})
def bigmac():
    txt = (RAW / 'big-mac/big-mac-historical-source-data.csv').read_text().replace('\r\n', '\n').replace('\r', '\n')
    obs = defaultdict(list)
    for r in csv.DictReader(io.StringIO(txt)):
        if num(r['local_price']): obs[r['iso_a3']].append((r['date'], num(r['local_price']), r['currency_code']))
    for r in csv.DictReader(open(RAW / 'big-mac/big-mac-source-data-v2.csv')):
        if num(r['local_price']) and r['date'] >= '2000': obs[r['iso_a3']].append((r['date'], num(r['local_price']), r['currency_code']))
    out = {}
    for c, o in obs.items():
        by = defaultdict(list)
        for d, p, k in o: by[d[:4]].append((abs((dt.date.fromisoformat(d[:10]) - dt.date(int(d[:4]), 7, 1)).days), d, p, k))
        o.sort(); out[c] = {'values': {y: {'v': min(l)[2], 'd': min(l)[1], 'c': min(l)[3]} for y, l in sorted(by.items())}, 'now': {'v': o[-1][1], 'd': o[-1][0][:7], 'c': o[-1][2]}}
    (OUT / '_bigmac.json').write_text(json.dumps(out)); print('big mac', len(out))
def wfp():
    d = defaultdict(dict); last = {}
    for f in sorted(glob.glob(str(RAW / 'wfp/annual/*.csv'))):
        y = f[-8:-4]
        for r in csv.DictReader(open(f)):
            k = '|'.join((r['iso3'], r['market'], r['commodity'], r['unit'], r['currency']))
            if int(r['months']) >= (6 if int(y) < OPEN else 3): d[k][y] = round(float(r['mean']), 4)
    (OUT / '_wfp.json').write_text(json.dumps({k: v for k, v in d.items() if len(v) >= 6})); print('wfp', len(d))
def ec_oil():
    ws = openpyxl.load_workbook(RAW / 'ec/oil_bulletin_history.xlsx', read_only=True, data_only=True)['Prices with taxes']
    rows = list(ws.iter_rows(values_only=True)); H = {}
    for c in range(len(rows[0])):
        for r in rows[:3]:
            m = re.match(r'([A-Z]{2})_price_with_tax_(euro95|diesel|heating_oil)', str(r[c] or ''))
            if m: H[c] = m.groups()
    S = defaultdict(dict)
    for r in rows[3:]:
        if not isinstance(r[0], (dt.datetime, dt.date)): continue
        for c, k in H.items():
            v = num(r[c])
            if v: S[k][str(r[0])[:10]] = v / 1000
    for (cc, fuel), s in S.items():
        by = defaultdict(list)
        for d, v in s.items(): by[d[:4]].append(v)
        n = max(s); save(f'eu_{cc.lower()}_{fuel}', 'ec_oil', 'EUR', 'average of the weekly prices', {y: sum(v) / len(v) for y, v in by.items() if len(v) >= 40}, {'v': s[n], 'd': n})

# ---------- United States ----------
def usa():
    for f in glob.glob(str(RAW / 'fred/APU*.csv')):
        rows = list(csv.reader(open(f)))[1:]; monthly('us_' + Path(f).stem[3:].lower(), 'bls', 'USD', {r[0][:7]: num(r[1]) for r in rows})
    t = subprocess.run(['pdftotext', '-layout', str(RAW / 'eia/sec5_59.pdf'), '-'], capture_output=True, text=True).stdout; leaded = {}
    for l in t.split('\n'):
        m = re.match(r'\s*(19[4-7]\d)\s+([\d.]+)\s', l)
        if m and int(m[1]) <= 1975: leaded[m[1]] = float(m[2])
    save('us_gas_leaded', 'eia', 'USD', 'yearly average, leaded regular', leaded)
    s = (RAW / 'usps/letter-rates.html').read_text(errors='replace'); D = {}
    for tr in re.findall(r'<tr.*?</tr>', s, re.S):
        c = [re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', '', x))).strip() for x in re.findall(r'<t[dh].*?</t[dh]>', tr, re.S)]
        try: d = dt.datetime.strptime(c[0], '%B %d, %Y').date()
        except (ValueError, IndexError): continue
        v = num(re.sub(r'\[.*', '', c[1]))
        if v and d.year >= 1900: D[d] = v / 100
    ds = sorted(D); save('us_stamp', 'usps', 'USD', 'rate in force on 1 July', {y: D[max(d for d in ds if d <= dt.date(y, 7, 1))] for y in range(1920, ds[-1].year + 1) if any(d <= dt.date(y, 7, 1) for d in ds)}, {'v': D[ds[-1]], 'd': str(ds[-1])}, dated={str(d): D[d] for d in ds})
# ---------- United Kingdom ----------
def uk():
    r = list(csv.reader(open(RAW / 'ons/mm23.csv', encoding='utf8', errors='replace'))); ids = r[1]
    for cid, name in dict(CZOH='bread', CZOG='bread_unwrapped', CZNT='milk', CZMS='lager', CZMK='petrol', CZMP='cigarettes', CZNN='sugar', CZNQ='teabags', CZNW='cheddar', CZMV='bananas', CZNP='coffee', CZNU='eggs_old', J428='eggs_new', CZNK='potatoes').items():
        c = ids.index(cid); y, m = {}, {}
        for x in r:
            v = num(x[c]) if c < len(x) else None
            if v is None: continue
            if re.fullmatch(r'\d{4}', x[0]): y[x[0]] = v / 100
            q = re.fullmatch(r'(\d{4}) ([A-Z]{3})', x[0])
            if q: m[f'{q[1]}-{MON.index(q[2].lower()) + 1:02d}'] = v / 100
        k = max(m); save('uk_' + name, 'ons', 'GBP', 'yearly figure', y, {'v': m[k], 'd': k})
# ---------- India ----------
def india():
    from html.parser import HTMLParser
    def table(p):
        s = Path(p).read_text(errors='replace'); out = []
        for tr in re.findall(r'<tr.*?</tr>', s, re.S | re.I):
            out.append([re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', c))).strip() for c in re.findall(r'<t[dh].*?</t[dh]>', tr, re.S | re.I)])
        return out
    # Delhi petrol/diesel: dated revisions to 1 Jun 2017, daily since
    pts = {'petrol': {}, 'diesel': {}}
    for r in table(RAW / 'ppac/rsp_delhi_to_2017.html'):
        c = [x for x in r if x]; m = re.search(r'(\d{1,2})[./-](\d{1,2})[./-](\d{2,4})$', c[0]) if c else None
        if not m: continue
        v = [num(x) for x in c[1:]]; y = int(m[3]); y += 2000 if y < 100 else 0; d = f'{y}-{int(m[2]):02d}-{int(m[1]):02d}'
        if len(v) >= 2:
            if v[0]: pts['petrol'][d] = v[0]
            if v[1]: pts['diesel'][d] = v[1]
    t = subprocess.run(['pdftotext', '-layout', str(RAW / 'ppac/metro_daily_latest.pdf'), '-'], capture_output=True, text=True).stdout
    for l in t.split('\n'):
        m = re.match(r'\s*(\d{1,2})-([A-Za-z]{3})-(\d{2,4})\s+(.*)', l)
        if not m: continue
        v = [num(x) for x in m[4].split()]; v = [x for x in v if x]
        if len(v) == 8: d = f'20{m[3][-2:]}-{MON.index(m[2].lower()) + 1:02d}-{int(m[1]):02d}'; pts['petrol'][d] = v[0]; pts['diesel'][d] = v[4]
    for k, p in pts.items():
        ds = sorted(p); vals = {}
        for y in range(2002, YEAR + 1):
            before = [d for d in ds if d <= f'{y}-07-01']
            if before and ds[-1] >= f'{y}-07-01': vals[y] = p[before[-1]]
        save(f'in_{k}_delhi', 'ppac', 'INR', 'price in force on 1 July', vals, {'v': p[ds[-1]], 'd': ds[-1]}, dated={d: p[d] for d in ds if d < '2017-06-16' or d[8:] == '01'})
    # RBI gold & silver, Mumbai, by financial year (April-March), filed under the year it starts
    g, s = {}, {}
    for f in ('table_23212.html', 'table_23860.html'):
        for r in table(RAW / 'rbi' / f):
            c = [x for x in r if x]
            if c and re.fullmatch(r'(19|20)\d\d-\d\d', c[0]):
                v = [num(x) for x in c[1:]]; v = [x for x in v if x]
                if len(v) >= 5: g[int(c[0][:4])] = v[0]; s[int(c[0][:4])] = v[4]  # Mumbai column of each metal
    fy = f'{max(g)}-{(max(g) + 1) % 100:02d}'
    save('in_gold_10g', 'rbi', 'INR', 'average for the financial year April-March', g, {'v': g[max(g)], 'd': fy}, fiscal=True)
    save('in_silver_kg', 'rbi', 'INR', 'average for the financial year April-March', s, {'v': s[max(s)], 'd': fy}, fiscal=True)
# ---------- Japan ----------
def japan():
    wb = xlrd.open_workbook(RAW / 'statjp/tokyo_1950_2010.xls')
    def old(si, code, a=1950, b=2010):
        sh = wb.sheet_by_index(si); c = next(c for c in range(sh.ncols) if str(sh.cell_value(5, c)).replace('.0', '').strip('- ') == code)
        return {int(sh.cell_value(r, 1)): sh.cell_value(r, c) for r in range(11, sh.nrows) if isinstance(sh.cell_value(r, 1), float) and isinstance(sh.cell_value(r, c), float) and a <= sh.cell_value(r, 1) <= b}
    T = json.loads((RAW / 'estat/tokyo_2011_on.json').read_text()); U = json.loads((RAW / 'estat/uniform_2011_on.json').read_text())
    for id, si, code, a in (('bread', 0, '1021', 1962), ('ramen', 0, '2102', 1950), ('coffee', 0, '2162', 1950), ('curry', 0, '2133', 1950), ('sushi', 0, '2121', 1950), ('haircut', 1, '9511', 1950)):
        v = old(si, code, a); v.update({int(y): x['avg'] for y, x in T[code].items() if x['avg']}); save('jp_' + id, 'jp_retail', 'JPY', 'yearly average, Tokyo', v)
    for id, code in (('burger_shop', '2135'), ('gyudon', '2136'), ('milk', '1303'), ('cupnoodle', '1051')):
        save('jp_' + id, 'jp_retail', 'JPY', 'yearly average, Tokyo', {int(y): x['avg'] for y, x in T[code].items() if x['avg']})
    v = old(0, '1341', 1973, 2001); save('jp_eggs_1kg_old', 'jp_retail', 'JPY', 'yearly average, Tokyo', v)
    for id, code in (('postcard', '7401'), ('letter', '7402'), ('newspaper', '9202'), ('cinema', '9341')):
        v = old(1, code, 1953 if code == '9202' else 1950)
        if code == '9341': v.update({int(y): x['avg'] for y, x in T[code].items()})
        v.update({int(y): x['avg'] for y, x in U.get(code, {}).items()}); n = max(U[code]); save('jp_' + id, 'jp_retail', 'JPY', 'yearly average, Tokyo / nationwide price', v, {'v': U[code][n]['last'], 'd': f'{n}-12'})
    wb2 = openpyxl.load_workbook(RAW / 'statjp/gasoline_1966_now.xlsx', read_only=True, data_only=True); m = {}
    ws = next(w for w in wb2.worksheets if any('ガソリン' in str(c) for r in w.iter_rows(max_row=8, values_only=True) for c in r))
    for r in ws.iter_rows(values_only=True):
        if len(r) > 2 and isinstance(r[1], (int, float)) and r[1] > 20000:
            v = next((num(x) for x in r[2:4] if num(x)), None)
            if v: m[(dt.date(1899, 12, 30) + dt.timedelta(int(r[1]))).isoformat()[:7]] = v
    monthly('jp_petrol', 'jp_retail', 'JPY', m)
# ---------- Germany ----------
def germany():
    rd = csv.reader(open(RAW / 'munich/oktoberfestbierpreis19852025.csv', encoding='utf-8-sig')); rows = list(rd); v = {}
    for r in rows:
        r = r if len(r) > 1 else re.split('[;,]', r[0]) if r else []
        if r and re.fullmatch(r'\d{4}', r[0]): v[r[0]] = num(r[-1] if len(r) == 2 else r[1])
    save('de_mass', 'munich', 'EUR', 'average price at that year\'s Oktoberfest', v)
    dm, eu = {}, {}
    t = subprocess.run(['pdftotext', '-layout', str(RAW / 'ffa/pdf/Kinojahr_1967_bis_2001.pdf'), '-'], capture_output=True, text=True).stdout
    for l in t.split('\n'):
        m = re.match(r'\s*(19[78]\d|199\d|2000)\s.*?(\d+,\d\d)\s*$', l)
        if m: dm[m[1]] = num(m[2].replace(',', '.'))
    for f in sorted(glob.glob(str(RAW / 'ffa/pdf/*.pdf'))):
        t = subprocess.run(['pdftotext', '-layout', f, '-'], capture_output=True, text=True).stdout
        n = re.search(r'(20\d\d)(?:_\d|\.pdf)', f)
        if not n or 'Kinojahr' in f or n[1] == '2000': continue
        l = next((l for l in t.split('\n') if re.search('eintrittspreis', l, re.I) and re.search(r'\d,\d', l)), None)
        q = re.search(r'(\d+,\d+)', re.sub(r'(?i).*eintrittspreis[^\d]*?(?:in €)?\d?(?=\s)', '', l)) if l else None
        if q: eu[n[1]] = num(q[1].replace(',', '.'))
    # the 2004 leaflet states 2003 and 2004; the yearly leaflet's first column is always its own year
    t = subprocess.run(['pdftotext', '-layout', str(RAW / 'ffa/pdf/Kinoergebnis_2014.pdf'), '-'], capture_output=True, text=True).stdout
    l = next(l for l in t.split('\n') if re.search('eintrittspreis', l, re.I)); c = [num(x.replace(',', '.')) for x in re.findall(r'\d+,\d+', l)]
    eu['2014'], eu['2013'] = c[0], c[1]
    save('de_cinema_dm', 'ffa', 'DEM', 'yearly average ticket price', dm, {'v': eu[max(eu)], 'd': max(eu), 'c': 'EUR'}); save('de_cinema', 'ffa', 'EUR', 'yearly average ticket price', eu)
    s = (RAW / 'adac/kraftstoffpreise.html').read_text(errors='replace')
    pf, eur, now = {'super': {}, 'diesel': {}}, {'super': {}, 'diesel': {}}, {}; y = None
    for tr in re.findall(r'<tr.*?</tr>', s, re.S):
        c = [re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', x))).strip() for x in re.findall(r'<t[dh].*?</t[dh]>', tr, re.S)]
        if not c: continue
        h = re.search(r'preisentwicklung (\d{4})', c[0])
        if h: y = h[1]; continue
        v = [num(x.replace('.', '').replace(',', '.')) for x in c[1:]]
        if re.fullmatch(r'19\d\d', c[0]) and len(v) == 3: pf['super'][c[0]] = v[1] / 100; pf['diesel'][c[0]] = v[2] / 100
        k = 'super' if c[0] in ('Super', 'Super E10') else 'diesel' if c[0] == 'Diesel' else None
        if k and y and len(v) == 13:
            if v[12]: (pf if y < '2002' else eur)[k][y] = v[12] / 100
            for i, x in enumerate(v[:12]):
                if x and y > now.get(k, ('0',))[0][:4] or x and now[k][0][:4] == y: now[k] = (f'{y}-{i + 1:02d}', x if x < 10 else x / 100)  # 2026 is printed in euros, earlier years in cents
    for k in ('super', 'diesel'):
        n = {'v': now[k][1], 'd': now[k][0], 'c': 'EUR'}
        save(f'de_adac_{k}_dm', 'adac', 'DEM', 'yearly average', pf[k], n); save(f'de_adac_{k}', 'adac', 'EUR', 'yearly average', eur[k], n)
# ---------- France ----------
def france():
    s = (RAW / 'insee/series.xml').read_text(); S = {}
    for m in re.finditer(r'<Series ([^>]*)>', s):
        a = dict(re.findall(r'(\w+)="([^"]*)"', m[1])); seg = s[m.end():s.find('</Series>', m.end())]
        S[a['IDBANK']] = {t: num(v) for t, v in re.findall(r'TIME_PERIOD="([^"]*)"[^>]*OBS_VALUE="([^"]*)"', seg) if v != 'NaN'}
    b = S['000442423']; save('fr_baguette_kg', 'insee', 'EUR', 'yearly average', S['000442615'], {'v': b[max(b)], 'd': max(b)})
    for id, *codes in (('sp98', '000442781', '010533881'), ('gazole', '000442780', '010533883'), ('butane', '000442764'), ('fioul', '000442765'), ('hair_f', '000442795'), ('demi', '000806958'), ('bananas', '000641467'), ('apples', '000641388'), ('tomatoes', '000641464'), ('potatoes', '000641381'), ('oysters', '000641376'), ('rose', '000641394'), ('tulip', '000642138'), ('entrecote', '000442627'), ('cola', '000670987')):
        v = {}
        for c in codes: v.update({k: x for k, x in S[c].items() if len(k) == 4})
        save('fr_' + id, 'insee', 'EUR', 'yearly average', v)
# ---------- Canada ----------
def canada():
    def cube(z, want, geo='Canada'):
        zf = zipfile.ZipFile(RAW / f'statcan/{z}.zip'); n = next(x for x in zf.namelist() if 'MetaData' not in x); M = defaultdict(dict)
        for r in csv.DictReader(io.TextIOWrapper(zf.open(n), 'utf-8-sig')):
            p = next((v for k, v in r.items() if k in ('Products', 'Type of fuel')), None)
            if r['GEO'] == geo and p in want: M[p][r['REF_DATE']] = num(r['VALUE'])
        return M
    g = cube('18100001', {'Regular unleaded gasoline at self service filling stations', 'Regular unleaded gasoline at full service filling stations'})
    t = cube('18100001', {'Regular unleaded gasoline at self service filling stations'}, 'Toronto, Ontario')
    for k, m in t.items(): print('   Toronto', min(m), max(m)); monthly('ca_gas_toronto', 'statcan_gas', 'CAD', {d: v / 100 for d, v in m.items() if v})
    for k, m in g.items(): monthly('ca_gas_' + ('self' if 'self' in k else 'full'), 'statcan_gas', 'CAD', {d: v / 100 for d, v in m.items() if v})
    zf = zipfile.ZipFile(RAW / 'statcan/18100002.zip'); A = defaultdict(dict)
    for r in csv.DictReader(io.TextIOWrapper(zf.open('18100002.csv'), 'utf-8-sig')):
        if r['GEO'] == 'Canada' and num(r['VALUE']): A[r['Products']][r['REF_DATE']] = num(r['VALUE'])
    zf = zipfile.ZipFile(RAW / 'statcan/18100245.zip'); B = defaultdict(dict)
    for r in csv.DictReader(io.TextIOWrapper(zf.open('18100245.csv'), 'utf-8-sig')):
        if r['GEO'] == 'Canada' and num(r['VALUE']): B[r['Products']][r['REF_DATE']] = num(r['VALUE'])
    for id, pa, pb in (('bread', 'Bread, 675 grams', 'White bread, 675 grams'), ('eggs', 'Eggs, 1 dozen', 'Eggs, 1 dozen'), ('butter', 'Butter, 454 grams', 'Butter, 454 grams'), ('milk_1l', 'Homogenized milk, 1 litre', 'Milk, 1 litre'),
                       ('ground_beef', 'Ground beef, 1 kilogram', 'Ground beef, per kilogram'), ('bananas', 'Bananas, 1 kilogram', 'Bananas, per kilogram'), ('chicken', 'Chicken, 1 kilogram', 'Whole chicken, per kilogram'), ('potatoes', 'Potatoes, 4.54 kilograms', 'Potatoes, 4.54 kilograms')):
        o, n = A.get(pa, {}), B[pb]; both = [k for k in o if k in n]; r = sum(n[k] / o[k] for k in both) / len(both) if both else None
        print(f'   canada {id}: new/old table ratio {r and round(r, 3)} over {len(both)} shared months')
        monthly('ca_' + id, 'statcan_food', 'CAD', {**o, **n}, overlap=r and round(r, 3))
    monthly('ca_coffee_340g', 'statcan_food', 'CAD', B['Roasted or ground coffee, 340 grams'])
    ck = next(k for k in A if k.startswith('Cigarettes')); print('   ', ck, max(A[ck]))
# ---------- Brazil ----------
def brazil():
    m = {}
    for r in json.loads((RAW / 'ipea/salmin_s.json').read_text())['value']:
        d = r['VALDATA'][:7]
        if r['VALVALOR'] is not None and d <= TODAY[:7]: m[d] = r['VALVALOR']
    k = max(m); save('br_minwage', 'ipea', 'BRL', 'minimum monthly wage in force in July', {y: m[f'{y}-07'] for y in range(1941, YEAR + 1) if f'{y}-07' in m}, {'v': m[k], 'd': k})
    f = {r['VALDATA'][:7]: r['VALVALOR'] for r in json.loads((RAW / 'ipea/CBSP12.json').read_text())['value'] if r['VALVALOR'] and r['VALDATA'][:7] <= TODAY[:7]}; k = max(f)  # July, like the wage: a yearly average would mix currencies
    save('br_food', 'dieese', 'THEN', 'cost in July, in the money of that July', {y: f[f'{y}-07'] for y in range(1959, YEAR + 1) if f'{y}-07' in f}, {'v': f[k], 'd': k})
    p = defaultdict(list); l = {}
    for r in json.loads((RAW / 'ipea/CEETRES12.json').read_text())['value']:
        if r['VALVALOR'] and '1995' <= r['VALDATA'][:7] <= TODAY[:7]: p[r['VALDATA'][:4]].append(r['VALVALOR'] / 10); l[r['VALDATA'][:7]] = r['VALVALOR'] / 10
    save('br_power', 'ipea_power', 'BRL', 'average of the monthly averages, per 100 kWh', {y: sum(v) / len(v) for y, v in p.items() if len(v) == 12}, {'v': l[max(l)], 'd': max(l)})
    # the World Bank's rate for Brazil before 1990 is 19% off its own GDP figures, so Brazil uses the central bank rate republished by Ipeadata
    fx = defaultdict(list)
    for r in json.loads((RAW / 'ipea/BM12_ERV12.json').read_text())['value']:
        if r['VALVALOR'] and r['VALDATA'][:7] <= TODAY[:7]: fx[r['VALDATA'][:4]].append(r['VALVALOR'])
    save('br_usd', 'ipea_fx', 'BRL', 'average of the twelve monthly average rates', {y: sum(v) / 12 for y, v in fx.items() if len(v) == 12 and y < TODAY[:4]})
    S = defaultdict(dict)
    for f in ('mensal-brasil-2001-a-2012.xlsx', 'mensal-brasil-desde-jan2013.xlsx'):
        rows = list(openpyxl.load_workbook(RAW / 'anp' / f, read_only=True, data_only=True).worksheets[0].iter_rows(values_only=True))
        h = next(i for i, r in enumerate(rows) if any(str(c).strip().upper() == 'PRODUTO' for c in r)); H = [re.sub(r'\s+', ' ', str(c or '')).strip().upper().replace('Ç', 'C').replace('É', 'E') for c in rows[h]]
        ip, iv, im = H.index('PRODUTO'), H.index('PRECO MEDIO REVENDA'), next(i for i, c in enumerate(H) if c.startswith('M'))
        for r in rows[h + 1:]:
            if r[ip] and isinstance(r[im], (dt.datetime, dt.date)) and num(r[iv]): S[str(r[ip]).strip().upper()][str(r[im])[:7]] = num(r[iv])
    print('   ', {k: (min(v), max(v)) for k, v in S.items()})
    for id, p in (('gasolina', ('GASOLINA COMUM',)), ('etanol', ('ETANOL HIDRATADO', 'ETANOL HIDRATADO COMUM', 'ALCOOL HIDRATADO')), ('gas13', ('GLP',)), ('diesel', ('OLEO DIESEL', 'ÓLEO DIESEL'))):
        m = {}; [m.update(S.get(q, {})) for q in p]
        if m: monthly('br_' + id, 'anp', 'BRL', m)
# ---------- Philippines ----------
def philippines():
    def t(f):
        j = json.loads((RAW / f'psa/d_{f}.json').read_text()); V = j['meta']['variables']; tx = [dict(zip(v['values'], v['valueTexts'])) for v in V]; D = defaultdict(dict)
        for r in j['data']['data']:
            v = num(r['values'][0])
            if v: D[tx[1][r['key'][1]]][tx[2][r['key'][2]]] = v
        return D
    old = {k: v for f in ('RP_0042M4ARP01', 'RP_0042M4ARP07', 'RP_0042M4ARP09', 'RP_0042M4ARP10', 'RP_0042M4ARP11') for k, v in t(f).items()}
    new = {k: v for f in ('2018NEW_0042M4ARN01', '2018NEW_0042M4ARN07', '2018NEW_0042M4ARN09', '2018NEW_0042M4ARN10', '2018NEW_0042M4ARN11') for k, v in t(f).items()}
    print('   old', list(old)); print('   new', list(new))
    for id, a, b in PH_PAIRS:
        ka = next((k for k in old if a.lower() in k.lower()), None); kb = next((k for k in new if b.lower() in k.lower()), None)
        if not ka or not kb: print('   missing', id, ka, kb); continue
        both = [y for y in old[ka] if y in new[kb]]; r = sum(new[kb][y] / old[ka][y] for y in both) / len(both) if both else None
        print(f'   philippines {id}: {ka} | {kb} new/old ratio {r and round(r, 3)}', both)
        save('ph_' + id, 'psa', 'PHP', 'national yearly average', {**old[ka], **new[kb]}, overlap=r and round(r, 3))
PH_PAIRS = [('rice', 'Well Milled Rice', 'WELL'), ('egg', 'Chicken egg', 'FRESH EGG, CHICKEN, MEDIUM'), ('chicken', 'Chicken Fully Dressed', 'FULLY DRESSED, BROILER'), ('galunggong', 'Galunggong', 'GALUNGGONG'), ('bangus', 'Bangus', 'BANGUS'), ('mango', 'Mango Carabao', 'MANGO, KALABAW, RIPE'), ('pork', 'Pork Meat with bones', 'PORK, MEAT WITH BONES')]
# ---------- Pakistan ----------
def pakistan():
    new = (RAW / 'pakfin/supplement_2025-26.txt').read_text(errors='replace').split('\n'); old = (RAW / 'pakfin/x_s0809/c7.txt').read_text(errors='replace').split('\n')
    def rows(lines, start, n):
        """rows of a 'Fiscal year ...' table: {first year: [cells]}; a later base-year block overwrites an earlier one"""
        out = {}
        for l in lines[start:start + n]:
            m = re.match(r'\s*((?:19|20)\d\d)-(\d\d)\s+(.*)', l)
            if m: out[int(m[1])] = [num(re.sub(r'\*+$', '', x)) for x in re.sub(r'(\d) \*+', r'\1', m[3]).split()]
        return out
    at = lambda L, p: [i for i, l in enumerate(L) if re.match(p, l.strip())]
    N = [rows(new, i, 52) for i in at(new, r'TABLE 7\.8')]; O = {}
    for t in ('7.8', '7.9', '7.10', '7.11', '7.12'): O[t] = [rows(old, i, 47) for i in at(old, r'TABLE ' + t.replace('.', r'\.') + r'\s*$')]
    print('   tables', len(N), {k: [(min(x), max(x), len(x[max(x)])) for x in v if x] for k, v in O.items()}, [(min(x), max(x), len(x[2010])) for x in N])
    def put(id, npos, table, *opos, start=1949, unit_to=None):
        v = {}
        for (tb, pos, n) in opos:
            for y, c in tb.items():
                if len(c) == n and c[pos] and y >= start: v[y] = c[pos]
        for y, c in N[npos[0]].items():
            if len(c) == npos[2] and c[npos[1]] and (unit_to is None or y <= unit_to): v[y] = c[npos[1]]
        n = max(v); save('pk_' + id, 'pakfin', 'PKR', 'average of 17 cities, financial year July-June', v, {'v': v[n], 'd': f'{n}-{(n + 1) % 100:02d}'}, fiscal=True)
    a, b = O['7.8']; c, d = O['7.9']; f, g = O['7.10']; h = O['7.11'][0]; k = O['7.12'][0]
    put('basmati', (0, 2, 12), 0, (a, 2, 11), (b, 2, 12), start=1974); put('beef', (0, 5, 12), 0, (a, 5, 11), (b, 5, 12)); put('mutton', (0, 7, 12), 0, (a, 6, 11), (b, 6, 12)); put('eggs', (0, 8, 12), 0, (a, 7, 11), (b, 7, 12))
    put('potato', (0, 9, 12), 0, (a, 8, 11), (b, 8, 12)); put('onion', (0, 10, 12), 0, (a, 9, 11), (b, 9, 12))
    put('sugar', (1, 4, 8), 0, (c, 4, 8), (d, 4, 9)); put('milk', (1, 6, 8), 0, (c, 6, 8), (d, 6, 9)); put('daal_plate', (3, 2, 9), 0, (h, 2, 11)); put('beef_plate', (3, 1, 9), 0, (h, 1, 11))
    put('tea_cup', (4, 1, 9), 0, (k, 1, 11)); put('bread', (4, 7, 9), 0, (k, 7, 11)); put('bananas', (4, 2, 9), 0, (k, 2, 11))
    fl = {y: x[1] for y, x in {**a, **b}.items() if x[1]}; save('pk_flour_kg', 'pakfin', 'PKR', 'average of 17 cities, financial year July-June', fl, fiscal=True)
# ---------- Nigeria ----------
def nigeria():
    m = json.loads((RAW / 'nbs/pms_monthly.json').read_text())
    for f, hdr in (('361', '2015'), ('478', None)):  # tables with a national AVERAGE row
        L = (RAW / f'nbs/pms/{f}.txt').read_text(errors='replace').split('\n'); H = next(l for l in L if 'State Label' in l); A = next(l for l in L if l.strip().startswith('AVERAGE'))
        hs = re.findall(r'([A-Z][a-z]{2})[-‐](\d\d)', H); vs = [num(x) for x in A.split()[1:]]
        pos = [x.start() for x in re.finditer(r'[A-Z][a-z]{2}[-‐]\d\d', H)]; vp = [(x.start(), num(x.group())) for x in re.finditer(r'\d+\.\d+', A)]
        if len(hs) == len(vs): pairs = list(zip(hs, vs))
        else: pairs = [(hs[min(range(len(pos)), key=lambda i: abs(pos[i] - p))], v) for p, v in vp]
        for (mo, yy), v in pairs: m.setdefault(f'20{yy}-{MON.index(mo.lower()) + 1:02d}', v)
    m['2015-11'], m['2015-12'] = 115.35, 119.61   # row of the July 2016 report (id 430), where both months are printed
    m['2025-03'] = 1261.65; m['2025-08'] = 988.25  # restated in the April 2025 and September 2025 reports
    (RAW / 'nbs/pms_monthly_full.json').write_text(json.dumps(dict(sorted(m.items())), indent=0)); monthly('ng_petrol', 'nbs', 'NGN', m)
# ---------- worldwide sources that fill thin receipts ----------
def jsonstat(path):
    """Eurostat's format: one long list of numbers, with the position giving country, currency, band and period"""
    d = json.loads(path.read_text()); names = [{v: k for k, v in d['dimension'][i]['category']['index'].items()} for i in d['id']]
    for k, v in d['value'].items():
        k = int(k); key = []
        for n in reversed(d['size']): key.append(k % n); k //= n
        yield {i: names[j][x] for j, (i, x) in enumerate(zip(d['id'], reversed(key)))}, v
def faostat():
    """What farmers were paid, in the money each country reported. Official figures only (flag A), no FAO estimates."""
    from babel.core import get_global
    keep = {i['code'] for i in json.loads((RAW.parent / 'config/farm.json').read_text())['items']}; iso = get_global('territory_aliases'); out = defaultdict(lambda: defaultdict(dict))
    joint = {'058': ['BE', 'LU'], '230': ['ET'], '891': ['RS']}  # areas FAO reported together until the 1990s or 2005; the old China figures are left out, they do not fit the later ones
    for z, n in (('archive', 'PricesArchive_E_All_Data_(Normalized).csv'), ('prices', 'Prices_E_All_Data_(Normalized).csv')):
        for r in csv.DictReader(io.TextIOWrapper(zipfile.ZipFile(RAW / f'faostat/{z}.zip').open(n), encoding='utf-8-sig', errors='replace')):
            unit = {'Producer Price (LCU/tonne)': 'l', 'Producer Price (SLC/tonne)': 's'}.get(r['Element']); m49 = r['Area Code (M49)'].strip("'"); cc = joint.get(m49) or iso.get(m49)
            if unit and r['Item Code'] in keep and cc and (len(cc) == 1 or m49 in joint) and r['Flag'] == 'A' and r.get('Months', 'Annual value') == 'Annual value' and float(r['Value']) > 0:
                for c in cc: out[c][r['Item Code']].setdefault(r['Year'], {})[unit] = float(r['Value'])
    (OUT / '_fao.json').write_text(json.dumps({c: {i: y for i, y in v.items() if len(y) >= 10 and max(y) >= '2005'} for c, v in out.items()})); print('fao', len(out))
def pump():
    """Petrol: the GIZ survey (one November price per survey year, in US$) up to 2016, and the World Bank's monthly pump prices for what it costs now.
    Both cover November 2016. A country is kept only when they agree on that month, so a wrong unit, grade or exchange rate cannot slip through."""
    import openpyxl
    out = defaultdict(lambda: {'petrol': {}, 'nov': {}})
    def rows(f):
        for r in json.loads((RAW / f'giz/{f}.json').read_text())['source']['data']:
            if r['value'] is not None: k = {v['concept']: v['id'] for v in r['variable']}; yield k['Country'], k['Time'], r['value']
    for c, y, v in rows('petrol'): out[c]['petrol'][y[2:]] = v
    for f in sorted((RAW / 'giz').glob('fx_????M11.json')):
        y = f.stem[3:7]; avg = {c: v for c, _, v in rows(f'fx_{y}')}
        for c, _, v in rows(f.stem):
            if avg.get(c) and c in out: out[c]['nov'][y] = round(v / avg[c], 5)
    wb = openpyxl.load_workbook(RAW / 'gfpd/fuel.xlsx', read_only=True, data_only=True); key = lambda x: re.sub(r'\W+', '', str(x).lower())
    def sheet(name):
        it = wb[name].iter_rows(values_only=True); h = next(it)
        for r in it:
            if r and r[0]: yield r, {c.strftime('%Y-%m'): v for c, v in zip(h, r) if isinstance(c, dt.datetime) and isinstance(v, (int, float)) and v > 0}
    rate = {r[1]: m for r, m in sheet('Monthly ER - LC to USD')}; names = wb.sheetnames; code = {'kazakhstan': 'KAZ', 'moldova': 'MDA', 'mozambique': 'MOZ'}; pool = defaultdict(list)
    for usd in (names[4], names[6]):
        for r, _ in sheet(usd): code.setdefault(key(re.split(r'[(-]', r[0])[0]), r[2])
    for lcu, usd in ((names[5], names[6]), (names[3], names[4])):  # 95 octane first, then regular
        dollars = {key(r[0]): (r[5], m) for r, m in sheet(usd)}
        for r, m in sheet(lcu):
            if re.search(r'ex-refinery|excluding|refinery gate|contraband|fishermen|foreigners|ethanol gasoline|e85|subsidized', r[0], re.I) and not re.search('unsubsidized', r[0], re.I): continue
            iso = code.get(key(re.split(r'[(-]', r[0])[0])); unit = str(r[3] if lcu == names[3] else r[1]).lower(); shown, d = dollars.get(key(r[0]), (None, {})); er = rate.get(iso, {}); last = max(m, default='')
            if last < str(YEAR - 3): continue
            div = 4.54609 if 'imperial' in unit else 3.785412 if 'gal' in unit else 1000 if 'fils' in unit else 100 if re.search('cent|pence|thebe|toea|usc', unit) else 1
            q = [m[x] / er[x] / d[x] for x in sorted(m)[-24:] if x in d and isinstance(er.get(x), (int, float))]
            if q:  # the file's own dollar column shows which unit the row is really in
                q = sorted(q)[len(q) // 2]; fit = [z for z in (1, 3.785412, 4.54609, 100, 1000) if abs(q / z - 1) < .03]
                if fit: div = fit[0]
                elif not ('usd' in unit or 'us$' in unit or iso == 'SLE'): continue
            sure = bool(q)
            for z in (div, 4.54609) if 'gal' in unit and not q else (div,):  # some islands still mean the larger British gallon
                pool[iso].append((shown == 1, r[0].strip(), 'USD' if ('usd' in unit or 'us$' in unit) else 'EUR' if 'eur' in unit else '', {k: v / z for k, v in m.items()}, last, sure))
    for iso, g in out.items():
        end = max(g['petrol'], default='0'); v16 = g['petrol'].get(end); best = None; far = lambda x: abs(int(x[:4]) * 12 + int(x[5:]) - int(end) * 12 - 11)
        for shown, label, ccy, m, last, sure in pool.get(iso, []):
            month = min((x for x in m if ccy == 'USD' or isinstance(rate.get(iso, {}).get(x), (int, float))), key=far, default=None)
            if end < '2014' or not month or far(month) > 36 and not sure: continue
            off = m[month] / (1 if ccy == 'USD' else rate[iso][month]) / v16 - 1; allow = .2 if far(month) < 2 else .35 if far(month) <= 36 and end == '2016' else .5  # a later month may really have been dearer
            if abs(off) <= allow and (best is None or (abs(off) > .1, not shown, abs(off)) < (abs(best['off']) > .1, not best['shown'], abs(best['off']))): best = {'v': round(m[last], 5), 'd': last, 'c': ccy, 'label': label, 'off': round(off, 3), 'month': month, 'shown': shown}
        g['now'] = best
    (OUT / '_pump.json').write_text(json.dumps({c: v for c, v in out.items() if v['petrol']})); print('pump', len(out), 'with a price now', sum(bool(v['now']) for v in out.values()))
def phone():
    """A three-minute local call, as countries reported it to the International Telecommunication Union: in US$, turned into dollars at each year's official rate.
    Turning it back gives the round local charge again (0.80 rupees, 10 yen), which is how we know the step is safe. 2003 does not do that, so the series stops at 2002."""
    def rows(v):
        d = defaultdict(dict)
        for r in json.loads((RAW / f'phone/{v}.json').read_text())['source']['data']:
            k = {x['concept']: x['id'] for x in r['variable']}
            if r['value'] and r['value'] >= .002 and k['Time'] <= 'YR2002': d[k['Country']][k['Time'][2:]] = r['value']
        return d
    a, b = rows('200404'), rows('200504'); out = {c: {y: v for y, v in m.items() if abs(a.get(c, {}).get(y, v) / v - 1) < .02} for c, m in b.items()}
    (OUT / '_phone.json').write_text(json.dumps({c: m for c, m in out.items() if len(m) >= 3})); print('phone', len(out))
def electricity():
    """Household electricity, all taxes included, per kWh. Until 2006 the 3,500 kWh customer, published in ECU or euros; then the 2,500-5,000 kWh band in the country's own money."""
    half = defaultdict(lambda: defaultdict(dict)); fix = {'EL': 'GR', 'UK': 'GB'}
    for r, v in jsonstat(RAW / 'eurostat/electricity.json'):
        kind = {('KWH3500', 'EUR'): 'eur', ('KWH2500-4999', 'NAC'): 'nac'}.get((r['nrg_cons'], r['currency']))
        if kind and len(r['geo']) == 2: half[fix.get(r['geo'], r['geo'])][kind][r['time']] = v
    out = {}
    for c, k in half.items():
        yr = lambda s: {y: (s[y + '-S1'] + s[y + '-S2']) / 2 for y in sorted({t[:4] for t in s}) if y + '-S1' in s and y + '-S2' in s}
        n = k.get('nac', {})
        if not n: continue
        last = max(n); out[c] = {'eur': {y: v for y, v in yr(k.get('eur', {})).items() if y < '2007'}, 'nac': yr(n), 'now': {'v': n[last], 'd': last[:4] + ('-06' if last.endswith('1') else '-12')}}
    ecu = defaultdict(dict)
    for f in ('ecu', 'ecu_old'):
        for r, v in jsonstat(RAW / f'eurostat/{f}.json'):
            if r['time'] < '2007': ecu[r['currency']][r['time']] = v
    (OUT / '_electricity.json').write_text(json.dumps({'prices': out, 'ecu': ecu})); print('electricity', len(out))
def fpma():
    """Shop prices collected by the FAO from statistics offices, in the same shape as the World Food Programme's"""
    d = {}
    for r in json.loads((RAW / 'fpma/index.json').read_text())['results']:
        f = RAW / f"fpma/series/{r['uuid']}.json"
        if not f.exists(): continue
        by = defaultdict(list)
        for p in json.loads(f.read_text())['datapoints']:
            if p['periodicity'] == 'monthly' and p['price_value']: by[p['date'][:4]].append(p['price_value'])
        y = {k: round(sum(v) / len(v), 4) for k, v in sorted(by.items()) if len(v) >= (6 if int(k) < OPEN else 3)}
        if len(y) >= 9: d['|'.join((r['iso3_country_code'], r['market_name'], r['commodity_name'], r['measure_unit_label'], r['currency']))] = y
    (OUT / '_fpma.json').write_text(json.dumps(d, ensure_ascii=False)); print('fpma', len(d))
if __name__ == '__main__':
    saved = dt.date.fromtimestamp((RAW / 'worldbank/FP.CPI.TOTL.json').stat().st_mtime)
    if saved.year > YEAR: raise SystemExit(f'data/raw was downloaded on {saved}, but the newest "retrieved" date in data/config/sources.json is {TODAY}. Set the new dates first, or the newest birth year will be missing.')
    for fn in (worldbank, pinksheet, bigmac, wfp, ec_oil, usa, uk, india, japan, germany, france, canada, brazil, philippines, pakistan, nigeria, faostat, pump, phone, electricity, fpma):
        print('--', fn.__name__); fn()
    print(COUNT[0], 'series written')
    if EMPTY: raise SystemExit(f'No prices found for: {", ".join(EMPTY)}. The source has probably changed its layout. The old files are still in {OUT}, so fix this before building.')
