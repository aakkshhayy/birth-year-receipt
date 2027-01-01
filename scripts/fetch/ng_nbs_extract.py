"""Read the national average petrol price for each month out of the NBS Price Watch texts.
Output: data/raw/nbs/pms_monthly.json {"YYYY-MM": naira}. Months the text does not state are left out."""
import re, json, glob, os
R = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'data', 'raw', 'nbs')
MON = 'january february march april may june july august september october november december'.split()
P, clash = {}, []
def put(y, m, v, src):
    k = f'{y}-{m:02d}'
    if k in P and abs(P[k][0] - v) > 0.011: clash.append((k, P[k], v, src))
    P.setdefault(k, (v, src))
num = r'(?:N|₦|=N=)\s?([\d,]+(?:\.\d+)?)'
mon = '(' + '|'.join(MON) + ')'
files = sorted(glob.glob(f'{R}/pms/*.txt') + glob.glob(f'{R}/pms_zip/txt/*.txt'), key=lambda p: int(re.sub(r'\D', '', p.split('/')[-1])))
for p in files:
    s = re.sub(r'\s+', ' ', open(p, errors='replace').read()); s = re.sub(r'(\d)\. (\d)', r'\1.\2', s)
    i = re.search(r'average (retail )?price paid by consumers', s, re.I)
    if not i: continue
    t = s[i.start():]; cut = re.search(r'States? with the|On state|state profile|zonal|zone', t, re.I)
    t = t[:cut.start() if cut else 700][:900]
    for a in re.finditer(rf'{num}\)? in {mon},? (20\d\d)', t, re.I): put(int(a[3]), MON.index(a[2].lower()) + 1, float(a[1].replace(',', '')), p)
    for a in re.finditer(rf'{mon},? (20\d\d),? (?:was|stood at|is) {num}', t, re.I): put(int(a[2]), MON.index(a[1].lower()) + 1, float(a[3].replace(',', '')), p)
    for a in re.finditer(rf'{mon},? (20\d\d) \({num}\)', t, re.I): put(int(a[2]), MON.index(a[1].lower()) + 1, float(a[3].replace(',', '')), p)
    for a in re.finditer(rf'valued? (?:recorded )?in {mon},? (20\d\d) \({num}', t, re.I): put(int(a[2]), MON.index(a[1].lower()) + 1, float(a[3].replace(',', '')), p)
json.dump({k: v[0] for k, v in sorted(P.items())}, open(f'{R}/pms_monthly.json', 'w'), indent=0)
print(len(P), 'months;', 'clashes:', [(c[0], c[1][0], c[2]) for c in clash])
