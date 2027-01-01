"""Philippines: PSA OpenSTAT national annual retail prices (PXWeb API). Saves query metadata + data to data/raw/psa."""
import json, subprocess, sys, pathlib, time
RAW = pathlib.Path(__file__).resolve().parents[2] / 'data/raw/psa'
A = 'https://openstat.psa.gov.ph/PXWeb/api/v1/en/DB/2M/'
JOBS = [('RP/0042M4ARP01', ['Well Milled Rice', 'Regular Milled Rice']), ('RP/0042M4ARP10', ['Chicken']),
        ('RP/0042M4ARP07', ['Lakatan', 'Mango Carabao']), ('RP/0042M4ARP09', ['Pork', 'Beef']), ('RP/0042M4ARP11', ['Bangus', 'Galunggong', 'Milkfish', 'Roundscad']),
        ('2018NEW/0042M4ARN01', ['RICE, WELL', 'RICE, REG']), ('2018NEW/0042M4ARN10', ['FRESH EGG, CHICKEN, MEDIUM', 'FULLY DRESSED']),
        ('2018NEW/0042M4ARN07', ['LAKATAN', 'MANGO']), ('2018NEW/0042M4ARN09', ['PORK']), ('2018NEW/0042M4ARN11', ['BANGUS', 'GALUNGGONG', 'MILKFISH', 'ROUNDSCAD'])]

def curl(url, body=None):
    cmd = ['curl', '-sS', '-m', '25', url]
    if body: cmd += ['-H', 'Content-Type: application/json', '--data-binary', json.dumps(body)]
    return json.loads(subprocess.run(cmd, capture_output=True, text=True, check=True).stdout.lstrip('\ufeff'))

def run(p, items):
    m = curl(A + p + '.px'); q = []
    for v in m['variables']:
        c = v['code'].lower(); pairs = list(zip(v['values'], v['valueTexts']))
        if 'geo' in c or 'region' in c: s = [pairs[0][0]]
        elif c == 'commodity': s = [a for a, t in pairs if any(i.lower() in t.lower() for i in items)]
        elif c == 'period': s = [a for a, t in pairs if t == 'Annual']
        else: s = v['values']
        q.append({'code': v['code'], 'selection': {'filter': 'item', 'values': s}})
    d = curl(A + p + '.px', {'query': q, 'response': {'format': 'json'}})
    (RAW / ('d_' + p.replace('/', '_') + '.json')).write_text(json.dumps({'meta': m, 'data': d}))
    codes = [v['code'] for v in m['variables']]; tx = {v['code']: dict(zip(v['values'], v['valueTexts'])) for v in m['variables']}; out = {}
    for x in d['data']:
        k = dict(zip(codes, x['key'])); c = next(tx[a][b] for a, b in k.items() if a.lower() == 'commodity'); y = next(tx[a][b] for a, b in k.items() if a.lower() == 'year')
        out.setdefault(c, {})[y] = x['values'][0]
    return out

if __name__ == '__main__':
    RAW.mkdir(parents=True, exist_ok=True); bad = 0
    for p, items in JOBS:
        try:
            o = run(p, items); print('==', p)
            for c, s in o.items(): print('  ', c[:58], {y: s[y] for y in ('1990', '1998', '2010', '2018', '2020', '2021', '2025', '2026') if y in s})
        except Exception as e: bad += 1; print('ERR', p, str(e)[:160])
        time.sleep(0.5)
    sys.exit(bool(bad))
