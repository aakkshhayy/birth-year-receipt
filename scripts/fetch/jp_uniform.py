"""Japan: nationwide uniform-price items (postcard, letter, newspaper, cinema...) from 2011.
Finds the files in the list pages saved by jp_estat.py, downloads them and keeps the yearly average.
Output: data/raw/estat/uniform_2011_on.json {code: {year: {avg, dec, unit, name}}}"""
import glob, json, os, re, sys, pathlib, xlrd, openpyxl
from jp_estat import get, is_excel
R = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'data', 'raw', 'estat')
idx, D, bad = [], {}, []; os.makedirs(f'{R}/uniform', exist_ok=True)
for p in sorted(glob.glob(f'{R}/annual/list_*.html')):
    s = open(p, encoding='utf8', errors='replace').read()
    for m in re.finditer('全国統一価格', s):
        q = re.findall(r'file-download\?[^"]*statInfId=(\d+)', s[m.start():m.start() + 6000])
        if q: idx.append((int(p[-9:-5]), q[0]))
if not idx: sys.exit('no list pages with uniform prices: run jp_estat.py first')
def rows(p):
    try:
        wb = xlrd.open_workbook(p)
        for sh in wb.sheets(): yield sh.name, [sh.row_values(r) for r in range(sh.nrows)]
    except xlrd.XLRDError:
        wb = openpyxl.load_workbook(open(p, 'rb'), read_only=True, data_only=True)
        for ws in wb.worksheets: yield ws.title, [list(r) for r in ws.iter_rows(values_only=True)]
for y, i in idx:
    p = f'{R}/uniform/{y}_{i}.xls'
    if not (os.path.exists(p) and is_excel(open(p, 'rb').read())) and not get(f'https://www.e-stat.go.jp/stat-search/file-download?statInfId={i}&fileKind=0', pathlib.Path(p), is_excel): bad.append((y, i)); continue
    D.setdefault('_files', []).append([y, i, os.path.getsize(p)])
def num(v):
    try: return float(str(v).replace(',', ''))
    except ValueError: return None
def parse(y, p):
    for name, rs in rows(p):
        codes, names, unit = {}, {}, {}
        for r in rs:
            nz = [(j, str(v).strip()) for j, v in enumerate(r) if v not in ('', None) and str(v).strip()]
            if not nz: continue
            lab = nz[0][1]
            if lab in ('月', '銘柄符号'):
                codes = {j: re.sub(r'\.0$', '', v) for j, v in nz[1:] if re.fullmatch(r'\d{4}(\.0)?', v)}; hdr = [r]
                order = [re.sub(r'\.0$', '', v) for _, v in nz[1:]] if lab == '月' else None; continue
            if lab == '品目': names = dict(nz[1:])
            if lab == '単位': unit = dict(nz[1:])
            if lab == '表章単位': codes = {j: c for j, c in codes.items() if '価格' in str(r[j])}
            if codes and len(nz) > 4 and str(y) in [v for _, v in nz[:3]] and re.match(r'0', lab):
                if order:  # 2011-2019 layout: values sit one column off the codes, so match by position
                    cells = [v for j, v in nz if j >= 12]
                    if len(cells) == len(order):
                        for c, v in zip(order, cells):
                            if num(v) is not None and re.fullmatch(r'\d{4}', c): yield c, num(v), None, None
                    continue
                for j, c in codes.items():
                    v = num(r[j]) if j < len(r) else None
                    if v is not None: yield c, v, names.get(j), unit.get(j)
            elif codes and not names and len(hdr) < 12: hdr.append(r)
if __name__ == '__main__':
    if bad: sys.exit(f'could not download {bad}')
    for y, i, n in D.pop('_files'):
        T = {}
        for c, v, nm, u in parse(y, f'{R}/uniform/{y}_{i}.xls'):
            T.setdefault(c, dict(v=[], name=nm, unit=u))['v'].append(v)
        for c, t in T.items():
            D.setdefault(c, {})[y] = dict(avg=round(sum(t['v']) / len(t['v']), 2), last=t['v'][-1], n=len(t['v']), name=t['name'], unit=t['unit'])
    json.dump(D, open(f'{R}/uniform_2011_on.json', 'w'), ensure_ascii=False); print(len(D), 'codes')
