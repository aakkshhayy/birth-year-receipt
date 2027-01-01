"""UN World Food Programme retail food prices (HDX, CC BY-IGO). The yearly global CSVs are ~50 MB each, so each one is
streamed, reduced to one row per country/market/commodity/unit/currency (mean of the monthly retail prices actually
collected, with the number of months), and the big file is discarded. Output: data/raw/wfp/annual/<year>.csv
Needs data/raw/wfp/pkg.json from all.py. --refresh fetches a year again if it was saved before the next April, when late prices may still have been missing."""
import csv, datetime as dt, json, pathlib, subprocess, sys, collections, concurrent.futures as cf, tempfile, os
RAW = pathlib.Path(__file__).resolve().parents[2] / 'data/raw/wfp'

def one(r):
    y = r['name'][-4:]; out = RAW / 'annual' / f'{y}.csv'
    if not y.isdigit() or out.exists() and not ('--refresh' in sys.argv and dt.date.fromtimestamp(out.stat().st_mtime) < dt.date(int(y) + 1, 4, 1)): return y, 'skip'
    fd, tmp = tempfile.mkstemp(suffix='.csv'); os.close(fd)
    try:
        subprocess.run(['curl', '-sS', '-L', '-f', '-m', '240', '-o', tmp, r['url']], check=True)
        acc = collections.defaultdict(lambda: [0.0, set()])
        with open(tmp, encoding='utf-8', newline='') as f:
            for x in csv.DictReader(f):
                if x['date'].startswith('#') or x['pricetype'] != 'Retail' or 'actual' not in x['priceflag']: continue
                try: p = float(x['price'])
                except ValueError: continue
                if p <= 0: continue
                a = acc[(x['countryiso3'], x['market'], x['category'], x['commodity'], x['unit'], x['currency'])]; a[0] += p; a[1].add(x['date'][:7]); a.append(1)
        if not acc: raise ValueError('no retail prices in the file')
        part = out.with_suffix('.part')  # renamed only when complete, so a stopped run can't leave half a year behind
        with open(part, 'w', newline='') as f:
            w = csv.writer(f); w.writerow(['iso3', 'market', 'category', 'commodity', 'unit', 'currency', 'mean', 'months'])
            for k, a in sorted(acc.items()): w.writerow([*k, round(a[0] / (len(a) - 2), 4), len(a[1])])
        part.replace(out); return y, len(acc)
    finally: os.unlink(tmp)

if __name__ == '__main__':
    (RAW / 'annual').mkdir(parents=True, exist_ok=True); bad = 0
    res = [r for r in json.load(open(RAW / 'pkg.json'))['result']['resources'] if 'food prices' in r['name'] and r['url'].endswith('.csv')]
    with cf.ThreadPoolExecutor(3) as ex:
        futs = {ex.submit(one, r): r['name'] for r in res}
        for f in cf.as_completed(futs):
            try: print(*f.result(), flush=True)
            except Exception as e: bad += 1; print('ERR', futs[f], str(e)[:120], flush=True)
    sys.exit(bool(bad))
