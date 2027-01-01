"""Pull the Tokyo (Ku-area) annual average for chosen item codes out of the e-Stat yearly files.
Output: data/raw/estat/tokyo_2011_on.json  {code: {year: {avg, unit, spec, name}}}
Run after jp_estat.py: python3 scripts/fetch/jp_estat_extract.py"""
import json, os, re, zipfile, xlrd, openpyxl
from concurrent.futures import ProcessPoolExecutor
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'data', 'raw', 'estat')
def sheets(p):
    try:
        wb = xlrd.open_workbook(p)
        for sh in wb.sheets(): yield [sh.row_values(r) for r in range(sh.nrows)]
    except xlrd.XLRDError:
        wb = openpyxl.load_workbook(open(p, 'rb'), read_only=True, data_only=True)
        for ws in wb.worksheets: yield [list(r) for r in ws.iter_rows(values_only=True)]
def one(row):
    y, i, title, _ = row; out = []
    for rows in sheets(f'{ROOT}/annual/{y}_{i}.xls'):
        head = {}
        for r in rows:
            c = [v for v in r if v not in ('', None)]
            for j, v in enumerate(r):
                s = str(v).strip()
                nxt = next((str(x).strip() for x in r[j+1:] if x not in ('', None)), '')
                if s in ('品目：', '品目'): head['name'] = nxt
                if s in ('単位：', '単位') : head['unit'] = nxt
                if s in ('銘柄：', '銘柄'): head['spec'] = nxt
            if len(r) > 10 and str(r[8]).strip() == '東京都区部' and re.match(r'\d{4}$', str(r[2]).strip()):
                try: avg = float(str(r[10]).replace(',', ''))
                except ValueError: avg = None
                mon = [x for x in r[11:23]]
                out.append((str(r[2]).strip(), y, avg, dict(head), mon))
    return out
if __name__ == '__main__':
    idx = json.load(open(f'{ROOT}/annual/index.json')); D = {}
    with ProcessPoolExecutor() as ex:
        for res in ex.map(one, idx):
            for code, y, avg, head, mon in res:
                D.setdefault(code, {})[y] = dict(avg=avg, **head)
    json.dump(D, open(f'{ROOT}/tokyo_2011_on.json', 'w'), ensure_ascii=False)
    print(len(D), 'items')
