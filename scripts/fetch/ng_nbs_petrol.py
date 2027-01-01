"""Download every NBS 'Premium Motor Spirit (Petrol) Price Watch' report and pull out the
text, for ng_nbs_extract.py to read. Output: data/raw/nbs/pms/<id>.txt and, for the newer reports on the
microdata site, pms_zip/txt/<id>.txt. Needs elibrary.html and microdata_157_rel.html from all.py.
Run: python3 scripts/fetch/ng_nbs_petrol.py"""
import html, json, os, re, subprocess, sys, concurrent.futures as cf
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'data', 'raw', 'nbs')
os.makedirs(f'{ROOT}/pms', exist_ok=True); os.makedirs(f'{ROOT}/pms_zip/txt', exist_ok=True); idx, new = [], {}
for r in re.findall(r'<tr.*?</tr>', open(f'{ROOT}/elibrary.html', encoding='utf8', errors='replace').read(), re.S):
    m = re.search(r'elibrary/read/(\d+)', r); c = [re.sub(r'\s+', ' ', html.unescape(re.sub('<[^>]+>', '', x))).strip() for x in re.findall(r'<td.*?</td>', r, re.S)]
    if m and len(c) > 1 and re.search(r'petrol\)? price watch|premium motor|PMS', c[1], re.I) and not re.search('diesel|gas oil', c[1], re.I): idx.append((int(m[1]), c[1]))
for t, a, b, u in re.findall(r'title="([^"]*\.(?:zip|pdf))"[^>]*?(?:.(?!title=))*?href="[^"]*/download/(\d+)"|href="[^"]*/download/(\d+)"[^>]*title="([^"]*\.(?:zip|pdf))"', open(f'{ROOT}/microdata_157_rel.html', encoding='utf8', errors='replace').read(), re.S): new.setdefault(a or b, t or u)
if not idx or not new: sys.exit('no petrol reports found in the list pages: has the site changed?')
def get(row):
    i, title = row
    txt = f'{ROOT}/pms/{i}.txt'
    if not os.path.exists(txt):
        pdf = f'{ROOT}/pms/{i}.pdf'
        subprocess.run(['curl', '-sS', '-L', '-m', '60', '-o', pdf, f'https://nigerianstat.gov.ng/download/{i}'])
        if not open(pdf, 'rb').read(5).startswith(b'%PDF'):
            return i, title, 'NOT A PDF'
        subprocess.run(['pdftotext', '-layout', pdf, txt]); os.remove(pdf)
    return i, title, 'ok'
def get_new(row):
    i, title = row; txt = f'{ROOT}/pms_zip/txt/{i}.txt'; f = f'{ROOT}/pms_zip/{i}.zip'; pdf = f + '.pdf'
    if not os.path.exists(txt):
        subprocess.run(['curl', '-sS', '-L', '-f', '-m', '60', '-o', f, f'https://microdata.nigerianstat.gov.ng/index.php/catalog/157/download/{i}'])
        b = open(f, 'rb').read() if os.path.exists(f) else b''
        if b[:2] == b'PK': b = subprocess.run(['unzip', '-p', f, '*.pdf'], capture_output=True).stdout
        if not b.startswith(b'%PDF'): return i, title, 'NOT A PDF'
        open(pdf, 'wb').write(b); subprocess.run(['pdftotext', '-layout', pdf, txt]); os.remove(pdf)
    return i, title, 'ok'
with cf.ThreadPoolExecutor(6) as ex:
    res = list(ex.map(get, idx)) + list(ex.map(get_new, new.items()))
json.dump(res, open(f'{ROOT}/pms/downloads.json', 'w'), indent=0)
print(len(res), sum(r[2] == 'ok' for r in res)); print([r for r in res if r[2] != 'ok'][:10]); sys.exit(any(r[2] != 'ok' for r in res))
