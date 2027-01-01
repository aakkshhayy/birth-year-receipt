"""Download every source file the data is built from, into data/raw (about 220 MB).
  python3 scripts/fetch/all.py             fetch what is missing
  python3 scripts/fetch/all.py --refresh   fetch everything again (do this once a year)
  python3 scripts/fetch/all.py --only ppac,rbi
Needs curl, unzip, pdftotext (poppler-utils) and: pip install openpyxl xlrd babel
Anything that fails is listed at the end. The rest of the build refuses a file it cannot read, so a failed download can't turn into a wrong price.
Not downloaded: data/manual/*.json. Those numbers were copied by hand from the documents named inside each file."""
import argparse, concurrent.futures as cf, re, subprocess, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
ap = argparse.ArgumentParser(); ap.add_argument('--into', default=str(ROOT / 'data/raw')); ap.add_argument('--refresh', action='store_true'); ap.add_argument('--only'); A = ap.parse_args(); RAW = Path(A.into)
UA = 'Mozilla/5.0 (compatible; dataset-build)'; NAMED = ('adac.de', 'ffa.de', 'insee.fr', 'gov.br', 'muenchen.de', 'finance.gov.pk')  # the rest get curl's own name, which FRED, EIA and the RBI prefer
WB = 'https://api.worldbank.org/v2/country/all/indicator/{}?format=json&per_page=20000&date=1960:2030'
ANP = 'https://www.gov.br/anp/pt-br/assuntos/precos-e-defesa-da-concorrencia/precos/precos-revenda-e-de-distribuicao-combustiveis/shlp'
INSEE = '000442423 000442615 000442627 000442764 000442765 000442780 000442781 000442795 000641376 000641381 000641388 000641394 000641464 000641467 000642138 000670987 000806958 010533881 010533883'
FRED = 'APU0000702111 APU0000703112 APU0000704111 APU0000706111 APU0000708111 APU0000709112 APU0000710411 APU0000711211 APU0000712112 APU0000713111 APU0000715211 APU0000717311 APU0000720111 APU000072610 APU000074714'
FILES = {**{f'worldbank/{i}.json': WB.format(i) for i in ('FP.CPI.TOTL', 'NY.GDP.PCAP.CN', 'NY.GDP.PCAP.CD', 'PA.NUS.FCRF', 'NY.GDP.DEFL.ZS')},
 'worldbank/countries.json': 'https://api.worldbank.org/v2/country?format=json&per_page=400',
 'wfp/pkg.json': 'https://data.humdata.org/api/3/action/package_show?id=global-wfp-food-prices',  # the lists of files that wfp_food.py and ng_nbs_petrol.py work through
 'nbs/elibrary.html': 'https://nigerianstat.gov.ng/elibrary', 'nbs/microdata_157_rel.html': 'https://microdata.nigerianstat.gov.ng/index.php/catalog/157/related-materials',
 'pinksheet/CMO-Historical-Data-Annual.xlsx': 'https://thedocs.worldbank.org/en/doc/74e8be41ceb20fa0da750cda2f6b9e4e-0050012026/related/CMO-Historical-Data-Annual.xlsx',  # a new address each year: see worldbank.org/en/research/commodity-markets
 **{f'big-mac/{f}.csv': f'https://raw.githubusercontent.com/TheEconomist/big-mac-data/master/source-data/{f}.csv' for f in ('big-mac-historical-source-data', 'big-mac-source-data-v2')},
 'ec/oil_bulletin_history.xlsx': 'https://energy.ec.europa.eu/document/download/906e60ca-8b6a-44e7-8589-652854d2fd3f_en?filename=Weekly_Oil_Bulletin_Prices_History_maticni_4web.xlsx',
 **{f'fred/{s}.csv': f'https://fred.stlouisfed.org/graph/fredgraph.csv?id={s}' for s in FRED.split()},
 'eia/sec5_59.pdf': 'https://www.eia.gov/totalenergy/data/annual/pdf/sec5_59.pdf',
 'usps/letter-rates.html': 'https://about.usps.com/who/profile/history/domestic-letter-rates-since-1863.htm',
 'ons/mm23.csv': 'https://www.ons.gov.uk/file?uri=/economy/inflationandpriceindices/datasets/consumerpriceindices/current/mm23.csv',
 **{f'statcan/{z}.zip': f'https://www150.statcan.gc.ca/n1/tbl/csv/{z}-eng.zip' for z in ('18100001', '18100002', '18100245')},
 'insee/series.xml': 'https://bdm.insee.fr/series/sdmx/data/SERIES_BDM/' + INSEE.replace(' ', '+'),
 'adac/kraftstoffpreise.html': 'https://www.adac.de/verkehr/tanken-kraftstoff-antrieb/deutschland/kraftstoffpreisentwicklung/',
 'munich/oktoberfestbierpreis19852025.csv': 'https://opendata.muenchen.de/dataset/8d6c8251-7956-4f92-8c96-f79106aab828/resource/52fda541-c4dd-4eb6-8f2a-84ca24ffe775/download/oktoberfestbierpreis19852025.csv',
 'anp/mensal-brasil-2001-a-2012.xlsx': f'{ANP}/2001-2012/mensal-brasil-2001-a-2012.xlsx', 'anp/mensal-brasil-desde-jan2013.xlsx': f'{ANP}/mensal/mensal-brasil-desde-jan2013.xlsx',
 **{f'ipea/{f}.json': f"https://www.ipeadata.gov.br/api/odata4/ValoresSerie(SERCODIGO='{c}')" for f, c in (('salmin_s', 'MTE12_SALMIN12'), ('BM12_ERV12', 'BM12_ERV12'), ('CBSP12', 'DIEESE12_CBSP12'), ('CEETRES12', 'ELETRO12_CEETRES12'))},
 'ppac/rsp_delhi_to_2017.html': 'https://ppac.gov.in/retail-selling-price-rsp-of-petrol-diesel-and-domestic-lpg/rsp-of-petrol-and-diesel-at-delhi-up-to-15-6-2017',
 'ppac/rsp_metro_since_2017.html': 'https://ppac.gov.in/retail-selling-price-rsp-of-petrol-diesel-and-domestic-lpg/rsp-of-petrol-and-diesel-in-metro-cities-since-16-6-2017',
 'rbi/table_23212.html': 'https://www.rbi.org.in/Scripts/PublicationsView.aspx?id=23212',  # the same table a year earlier
 'rbi/table_23860.html': 'https://www.rbi.org.in/Scripts/PublicationsView.aspx?id=23860',  # Handbook of Statistics, gold and silver prices: a new id each September
 'statjp/tokyo_1950_2010.xls': 'https://www.stat.go.jp/data/kouri/doukou/zuhyou/kubu_chouki.xls', 'statjp/gasoline_1966_now.xlsx': 'https://www.stat.go.jp/data/kouri/doukou/zuhyou/7301_3701_13.xlsx',
 'pakfin/supplement_2025-26.pdf': 'https://www.finance.gov.pk/economic/supplement_2025-26.pdf', 'pakfin/s0809.zip': 'https://www.finance.gov.pk/supplement_2008_09.zip'}
bad = []; only = A.only.split(',') if A.only else None
def get(path, url):
    f = RAW / path
    if f.exists() and not A.refresh: return
    f.parent.mkdir(parents=True, exist_ok=True); tmp = f.with_name(f.name + '.part')
    r = subprocess.run(['curl', '-sS', '-L', '-g', '--compressed', '-f', '--retry', '2', '-m', '180', *(['-A', UA] if any(h in url for h in NAMED) else []), '-o', str(tmp), url], capture_output=True, text=True)
    if r.returncode or not tmp.exists() or tmp.stat().st_size < 200: tmp.unlink(missing_ok=True); bad.append((path, url, r.stderr.strip()[:120])); return
    if f.suffix == '.html' and tmp.stat().st_size < 5000: tmp.unlink(); bad.append((path, url, 'the site sent a short message instead of the page')); return
    kind, head = f.suffix, tmp.read_bytes()[:5]  # an error page saved as a spreadsheet is worse than no file
    if {'.pdf': not head.startswith(b'%PDF'), '.zip': not head.startswith(b'PK'), '.xlsx': not head.startswith(b'PK'), '.json': head[:1] not in b'[{'}.get(kind): tmp.unlink(); bad.append((path, url, 'not a ' + kind)); return
    tmp.replace(f); print('ok', path, f.stat().st_size)
jobs = [(p, u) for p, u in FILES.items() if not only or p.split('/')[0] in only]
with cf.ThreadPoolExecutor(4) as ex: list(ex.map(lambda j: get(*j), jobs))
text = lambda p: (RAW / p).read_text(errors='replace') if (RAW / p).exists() else ''
if not only or 'ppac' in only:  # today's metro prices: the file name holds the date
    m = re.search(r'https://ppac\.gov\.in/uploads/page-images/[^"]*DailyPriceMSHSD_Metro[^"]*\.pdf', text('ppac/rsp_metro_since_2017.html'))
    get('ppac/metro_daily_latest.pdf', m[0]) if m else bad.append(('ppac/metro_daily_latest.pdf', 'link not found on the page', ''))
if not only or 'ffa' in only:
    get('ffa/marktdaten.html', 'https://www.ffa.de/marktdaten.html')
    for h in sorted(set(re.findall(r'href="([^"]*(?:1-Kinoergebnis|1%20Kino-)[^"]*\.pdf)"', text('ffa/marktdaten.html')))): get('ffa/pdf/' + h.split('/')[-1].replace('%20', '_'), 'https://www.ffa.de/' + h.lstrip('/'))
if (not only or 'pakfin' in only) and (RAW / 'pakfin/s0809.zip').exists():
    d = RAW / 'pakfin/x_s0809'; d.mkdir(exist_ok=True); subprocess.run(['unzip', '-q', '-o', '-j', str(RAW / 'pakfin/s0809.zip'), '-d', str(d)])
    for a, b in ((d / 'Chapter_7.pdf', d / 'c7.txt'), (RAW / 'pakfin/supplement_2025-26.pdf', RAW / 'pakfin/supplement_2025-26.txt')): subprocess.run(['pdftotext', '-layout', str(a), str(b)])
if not only and RAW == ROOT / 'data/raw':  # these sources need several steps each
    for s in ('wfp_food', 'ph_psa', 'jp_estat', 'jp_estat_extract', 'jp_uniform', 'ng_nbs_petrol', 'ng_nbs_extract', 'more'): print('--', s); subprocess.run([sys.executable, str(ROOT / f'scripts/fetch/{s}.py'), *(['--refresh'] if A.refresh else [])]).returncode and bad.append((s, 'scripts/fetch/' + s + '.py', 'stopped with an error'))
print(f'\n{len(bad)} problems' + ''.join(f'\n  {p}: {u} {e}' for p, u, e in bad) + ('\nIf a site refuses automated downloads, open the address in a browser and save the page under data/raw with the name shown.' if bad else '')); sys.exit(bool(bad))
