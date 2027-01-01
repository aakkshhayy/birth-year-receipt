"""Worldwide sources added to fill thin receipts: farm prices (FAO), pump prices (GIZ survey in the World Bank archive, and the World Bank's fuel database for today), electricity (Eurostat), shop food prices (FAO FPMA).
Run: python3 scripts/fetch/more.py [--refresh]"""
import concurrent.futures as cf, json, subprocess, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]; RAW = ROOT / 'data/raw'; REFRESH = '--refresh' in sys.argv; bad = []
WB = 'https://api.worldbank.org/v2/sources/{}/country/all/series/{}/{}?format=json&per_page=20000'; FAO = 'https://bulks-faostat.fao.org/production/'; ES = 'https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/'; FPMA = 'https://fpma.fao.org/giews/v4/global/price_module/api/v1/'
SURVEYS = (1991, 1992, 1995, 1998, *range(2000, 2017, 2))  # years of the pump price survey
FILES = {'faostat/prices.zip': FAO + 'Prices_E_All_Data_(Normalized).zip', 'faostat/archive.zip': FAO + 'PricesArchive_E_All_Data_(Normalized).zip',
 **{f'phone/{v}.json': WB.format(57, 'IT.MLT.CLCL.CD', f'time/all/version/{v}') for v in ('200404', '200504')},  # local phone calls, in the last two editions that held them
 'giz/petrol.json': WB.format(57, 'EP.PMP.SGAS.CD', 'version/201904/time/all'),  # the last edition that still held it
 'gfpd/fuel.xlsx': 'https://datacatalogfiles.worldbank.org/ddh-published/0066829/DR0095290/Global_Fuel_Prices_Database.xlsx',
 **{f'giz/fx_{t}.json': WB.format(15, 'DPANUSLCU', f'time/{t}') for y in SURVEYS for t in (f'{y}M11', str(y))},
 'eurostat/electricity.json': ES + 'nrg_pc_204?format=JSON&lang=EN&tax=I_TAX&nrg_cons=KWH3500&nrg_cons=KWH2500-4999&currency=NAC&currency=EUR',
 'eurostat/ecu.json': ES + 'ert_bil_eur_a?format=JSON&lang=EN&statinfo=AVG', 'eurostat/ecu_old.json': ES + 'ert_h_eur_a?format=JSON&lang=EN&statinfo=AVG',
 'fpma/index.json': FPMA + 'FpmaSerie/?format=json'}
def get(path, url):
    f = RAW / path
    if f.exists() and not REFRESH: return True
    f.parent.mkdir(parents=True, exist_ok=True); tmp = f.with_name(f.name + '.part')
    r = subprocess.run(['curl', '-sS', '-L', '-g', '-f', '--retry', '3', '-m', '180', '-o', str(tmp), url], capture_output=True, text=True)
    if r.returncode or not tmp.exists() or tmp.read_bytes()[:1] not in (b'P' if f.suffix in ('.zip', '.xlsx') else b'{'): tmp.unlink(missing_ok=True); bad.append((path, r.stderr.strip()[:100])); return False
    tmp.replace(f); return True
with cf.ThreadPoolExecutor(5) as ex: list(ex.map(lambda j: get(*j), FILES.items()))
def month(r): return next(((p['start_date'], p['end_date']) for p in r['periodicity'] if p['period'] == 'monthly'), ('9999', '0'))
if (RAW / 'fpma/index.json').exists():  # only shop prices that go back to 2010 or earlier and are still published
    L = [r for r in json.loads((RAW / 'fpma/index.json').read_text())['results'] if 'RETAIL' in r['price_type'].upper() and month(r)[0] < '2011' and month(r)[1] > '2024']
    with cf.ThreadPoolExecutor(6) as ex: ok = list(ex.map(lambda r: get(f"fpma/series/{r['uuid']}.json", f"{FPMA}FpmaSeriePrice/{r['uuid']}/?format=json"), L))
    print(len(L), 'FPMA series')
print(len(bad), 'problems', *bad[:20], sep='\n  '); sys.exit(bool(bad))
