"""Japan 2011+: Retail Price Survey (Trend), annual average prices by city, e-Stat Excel files. Downloads only the item groups we use."""
import datetime as dt, re, html, subprocess, sys, pathlib, concurrent.futures as cf
RAW = pathlib.Path(__file__).resolve().parents[2] / 'data/raw/estat'
CODES = [1021, 1301, 1303, 1341, 1471, 2101, 2102, 2162, 2021, 9341, 9511, 9202, 7401, 7402, 9501]
B = 'https://www.e-stat.go.jp'; LAST = dt.date.today().year - 1  # a year's averages come out the next spring
lost = []

def get(url, out, ok):
    """Save url as out, but only if the download worked and ok(content) says it is the right kind of file.
    True: saved. False: the site answered with something else. None: the request failed."""
    r = subprocess.run(['curl', '-sS', '-L', '-f', '-m', '40', url], capture_output=True)
    if r.returncode: return None
    if not ok(r.stdout): return False
    tmp = out.with_suffix('.part'); tmp.write_bytes(r.stdout); tmp.replace(out); return True
is_list = lambda b: b'stat_infid' in b
is_excel = lambda b: len(b) > 2000 and b[:4] in (b'\xd0\xcf\x11\xe0', b'PK\x03\x04')

def listing(y):
    f = RAW / f'annual/list_{y}.html'; f.parent.mkdir(parents=True, exist_ok=True)
    if '--refresh' in sys.argv or not f.exists() or not is_list(f.read_bytes()):
        got = get(f'{B}/stat-search/files?page=1&layout=datalist&toukei=00200571&tstat=000000680001&cycle=7&year={y}0&month=0&tclass1val=0', f, is_list)
        if got is False and y == LAST: print(y, 'is not published yet'); return y, []
        if not got: lost.append(y); return y, []
    t = f.read_text(); out = []
    for i, a in re.findall(r'(?s)stat_infid=(\d+)[^"]*"[^>]*>(.*?)</a>', t):
        a = ' '.join(html.unescape(re.sub('<[^>]+>', ' ', a)).split())
        if a: out.append((i, a))
    return y, list(dict.fromkeys(out))

def wanted(title):
    """The group files are titled 「first code name」～「last code name」. Keep a group if it can hold one of our codes; keep the uniform-price table."""
    if '全国統一価格' in title and '年平均' in title or '全国統一' in title: return True
    c = [int(x) for x in re.findall(r'「(\d{4})', title)]
    return len(c) == 2 and '月別' not in title.split('「')[0] and any(c[0] <= k <= c[1] for k in CODES)

def fetch(job):
    y, i, a = job; f = RAW / f'annual/{y}_{i}.xls'
    if not f.exists() or not is_excel(f.read_bytes()): f.unlink(missing_ok=True); get(f'{B}/stat-search/file-download?statInfId={i}&fileKind=0', f, is_excel)
    return y, i, a, f.stat().st_size if f.exists() else 0

if __name__ == '__main__':
    import json
    with cf.ThreadPoolExecutor(5) as ex:
        L = list(ex.map(listing, range(2011, LAST + 1)))
        jobs = [(y, i, a) for y, l in L for i, a in l if wanted(a)]; print('files', len(jobs), flush=True)
        done = list(ex.map(fetch, jobs))
    bad = [d[:2] for d in done if d[3] <= 2000]; print('ok', len(done) - len(bad), 'bad', bad, 'years whose list failed', sorted(lost))
    if bad or lost: sys.exit(1)  # the index from the last good run stays, so no year goes missing
    (RAW / 'annual/index.json').write_text(json.dumps(done, ensure_ascii=False, indent=0))
