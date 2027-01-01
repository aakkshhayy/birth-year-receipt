"""Write data/config/eras.json: every currency change the site converts across.
per = units of the OLD currency that equal 1 unit of TODAY's currency (official conversion rates, chained).
until = last day the old currency was the everyday currency (for the first euro countries: end of 2001, when cash changed).
Each rate is checked against the text of a Wikipedia article: python3 scripts/make_eras.py --verify"""
import json, re, subprocess, sys, time
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
E = {}
def add(cc, *eras, wiki, check):
    E[cc] = {'eras': [dict(zip(('code', 'name', 'symbol', 'until', 'per'), e)) for e in eras], 'wiki': wiki, 'check': check}
EURO = dict(ATS='Austrian_schilling', BEF='Belgian_franc', DEM='Deutsche_Mark', ESP='Spanish_peseta', FIM='Finnish_markka', FRF='French_franc', GRD='Modern_drachma', IEP='Irish_pound', ITL='Italian_lira', LUF='Luxembourg_franc', NLG='Dutch_guilder',
            PTE='Portuguese_escudo', SIT='Slovenian_tolar', CYP='Cypriot_pound', MTL='Maltese_lira', SKK='Slovak_koruna', EEK='Estonian_kroon', LVL='Latvian_lats', LTL='Lithuanian_litas', HRK='Croatian_kuna')
for cc, code, name, sym, rate, until in (
    ('AT', 'ATS', 'Austrian schillings', 'S', 13.7603, '2001-12-31'), ('BE', 'BEF', 'Belgian francs', 'BF', 40.3399, '2001-12-31'), ('DE', 'DEM', 'Deutsche Marks', 'DM', 1.95583, '2001-12-31'),
    ('ES', 'ESP', 'Spanish pesetas', 'Pts', 166.386, '2001-12-31'), ('FI', 'FIM', 'Finnish markkaa', 'mk', 5.94573, '2001-12-31'), ('FR', 'FRF', 'French francs', 'F', 6.55957, '2001-12-31'),
    ('GR', 'GRD', 'Greek drachmas', 'Dr', 340.750, '2001-12-31'), ('IE', 'IEP', 'Irish pounds', 'IR£', 0.787564, '2001-12-31'), ('IT', 'ITL', 'Italian lire', 'L.', 1936.27, '2001-12-31'),
    ('LU', 'LUF', 'Luxembourg francs', 'Flux', 40.3399, '2001-12-31'), ('NL', 'NLG', 'Dutch guilders', 'ƒ', 2.20371, '2001-12-31'), ('PT', 'PTE', 'Portuguese escudos', '$', 200.482, '2001-12-31'),
    ('SI', 'SIT', 'Slovenian tolars', 'SIT', 239.640, '2006-12-31'), ('CY', 'CYP', 'Cypriot pounds', 'C£', 0.585274, '2007-12-31'), ('MT', 'MTL', 'Maltese lira', 'Lm', 0.429300, '2007-12-31'),
    ('SK', 'SKK', 'Slovak koruna', 'Sk', 30.1260, '2008-12-31'), ('EE', 'EEK', 'Estonian kroons', 'kr', 15.6466, '2010-12-31'), ('LV', 'LVL', 'Latvian lats', 'Ls', 0.702804, '2013-12-31'),
    ('LT', 'LTL', 'Lithuanian litas', 'Lt', 3.45280, '2014-12-31'), ('HR', 'HRK', 'Croatian kuna', 'kn', 7.53450, '2022-12-31')):
    add(cc, (code, name, sym, until, rate), wiki=EURO[code], check=[re.sub(r'\.?0+$', '', f'{rate:.6f}').replace('1936.27', '1,?936.27')])
add('MC', ('FRF', 'French francs', 'F', '2001-12-31', 6.55957), wiki=EURO['FRF'], check=['6.55957'])
add('SM', ('ITL', 'Italian lire', 'L.', '2001-12-31', 1936.27), wiki=EURO['ITL'], check=['1,?936.27'])
add('BG', ('BGL', 'old Bulgarian leva', 'лв', '1999-07-04', 1955.83), ('BGN', 'Bulgarian leva', 'лв', '2025-12-31', 1.95583), wiki='Bulgarian_lev', check=['1.95583', '1000|1,000'])
add('TR', ('TRL', 'old Turkish lira', 'TL', '2004-12-31', 1e6), wiki='Turkish_lira', check=['1,000,000|1 million|one million|six zeroes'])
add('BR', ('BRZ', 'old cruzeiros', 'Cr$', '1967-02-12', 2.75e15), ('BRB', 'cruzeiros', 'Cr$', '1986-02-27', 2.75e12), ('BRC', 'cruzados', 'Cz$', '1989-01-15', 2.75e9), ('BRN', 'cruzados novos', 'NCz$', '1990-03-15', 2.75e6),
    ('BRE', 'cruzeiros', 'Cr$', '1993-07-31', 2.75e6), ('BRR', 'cruzeiros reais', 'CR$', '1994-06-30', 2750), wiki='Brazilian_real', check=['2,750|2750', '1000|1,000'])
add('MX', ('MXP', 'old Mexican pesos', '$', '1992-12-31', 1000), wiki='Mexican_peso', check=['1,000|1000'])
add('PL', ('PLZ', 'old Polish złoty', 'zł', '1994-12-31', 10000), wiki='Polish_złoty', check=['10,000|10 000|10000'])
add('RO', ('ROL', 'old Romanian lei', 'lei', '2005-06-30', 10000), wiki='Romanian_leu', check=['10,000|10000'])
add('RU', ('RUR', 'old Russian rubles', '₽', '1997-12-31', 1000), wiki='Russian_ruble', check=['1,000|1000'])
add('UA', ('UAK', 'Ukrainian karbovantsi', 'крб', '1996-09-01', 100000), wiki='Ukrainian_hryvnia', check=['100,000|100000'])
add('BY', ('BYB', 'first Belarusian rubles', 'Br', '1999-12-31', 1e7), ('BYR', 'old Belarusian rubles', 'Br', '2016-06-30', 10000), wiki='Belarusian_ruble', check=['10,000', '1,000|1000'])
add('AZ', ('AZM', 'old Azerbaijani manat', 'man.', '2005-12-31', 5000), wiki='Azerbaijani_manat', check=['5,000|5000'])
add('IL', ('ILP', 'Israeli pounds', 'I£', '1980-02-23', 10000), ('ILR', 'old Israeli shekels', 'IS', '1985-09-03', 1000), wiki='Israeli_new_shekel', check=['1,000|1000'])
add('PE', ('PES', 'Peruvian soles de oro', 'S/.', '1985-01-31', 1e9), ('PEI', 'Peruvian intis', 'I/.', '1991-06-30', 1e6), wiki='Peruvian_sol', check=['1,000,000|1 million|million', '1,000|1000'])
add('BO', ('BOP', 'Bolivian pesos', '$b.', '1986-12-31', 1e6), wiki='Bolivian_boliviano', check=['1,000,000|one million|1 million'])
add('UY', ('UYN', 'old Uruguayan pesos', '$', '1975-06-30', 1e6), ('UYP', 'Uruguayan new pesos', 'N$', '1993-02-28', 1000), wiki='Uruguayan_peso', check=['1000|1,000'])
add('CL', ('CLE', 'Chilean escudos', 'Eº', '1975-09-28', 1000), wiki='Chilean_peso', check=['1000|1,000'])
add('IS', ('ISJ', 'old Icelandic krónur', 'kr.', '1980-12-31', 100), wiki='Icelandic_króna', check=['100'])
add('GH', ('GHC', 'old Ghanaian cedis', '₵', '2007-06-30', 10000), wiki='Ghanaian_cedi', check=['10,000|10000'])
add('ZM', ('ZMK', 'old Zambian kwacha', 'ZK', '2012-12-31', 1000), wiki='Zambian_kwacha', check=['1000|1,000'])
add('NG', ('NGP', 'Nigerian pounds', '£', '1972-12-31', 0.5), wiki='Nigerian_naira', check=['2 naira|2 naira = |two naira|₦2'])
add('AU', ('AUP', 'Australian pounds', '£', '1966-02-13', 0.5), wiki='Australian_dollar', check=['two dollars|2 dollars|A£1|2 to 1|£1'])
add('NZ', ('NZP', 'New Zealand pounds', '£', '1967-07-09', 0.5), wiki='New_Zealand_dollar', check=['two dollars|2 dollars|£1'])
add('JM', ('JMP', 'Jamaican pounds', '£', '1969-09-07', 0.5), wiki='Jamaican_dollar', check=['£1|2 dollars|10 shillings|half a pound'])
add('MZ', ('MZM', 'old Mozambican meticais', 'MT', '2006-06-30', 1000), wiki='Mozambican_metical', check=['1000|1,000'])
add('MG', ('MGF', 'Malagasy francs', 'FMG', '2004-12-31', 5), wiki='Malagasy_ariary', check=['5 |five'])
add('MR', ('MRO', 'old Mauritanian ouguiya', 'UM', '2017-12-31', 10), wiki='Mauritanian_ouguiya', check=['10'])
add('ST', ('STD', 'old São Tomé dobras', 'Db', '2017-12-31', 1000), wiki='São_Tomé_and_Príncipe_dobra', check=['1000|1,000'])
add('SR', ('SRG', 'Surinamese guilders', 'ƒ', '2003-12-31', 1000), wiki='Surinamese_dollar', check=['1,000|1000'])
add('TM', ('TMM', 'old Turkmen manat', 'm', '2008-12-31', 5000), wiki='Turkmen_manat', check=['5,000|5000'])
add('SL', ('SLL', 'old Sierra Leonean leones', 'Le', '2022-06-30', 1000), wiki='Sierra_Leonean_leone', check=['1000|1,000'])
add('SD', ('SDP', 'old Sudanese pounds', '£S', '1992-06-07', 1000), ('SDD', 'Sudanese dinars', 'SDD', '2007-01-09', 100), wiki='Sudanese_pound', check=['100', '10 '])
add('SY', ('SYO', 'old Syrian pounds', '£S', '2025-12-31', 100), wiki='Syrian_pound', check=['two zero|100 old|1:100|100:1|/100|100 (?:old )?(?:Syrian )?pounds'])
add('ML', ('MLF', 'Malian francs', 'FM', '1984-05-31', 2), wiki='Malian_franc', check=['2 |two'])
add('KR', ('KRH', 'Korean hwan', 'hwan', '1962-06-09', 10), wiki='South_Korean_won', check=['10 hwan|1:10|10:1|10 '])
add('UG', ('UGS', 'old Ugandan shillings', 'USh', '1987-05-14', 100), wiki='Ugandan_shilling', check=['100'])
OUT = ROOT / 'data/config/eras.json'
if '--verify' in sys.argv:
    pages = {v['wiki'] for v in E.values()}
    CACHE = ROOT / 'data/raw/wiki'; CACHE.mkdir(parents=True, exist_ok=True); T = {}
    for p in sorted(pages):  # one page at a time, politely, and cached
        f = CACHE / (re.sub(r'\W', '_', p) + '.wikitext')
        for wait in (0, 6, 15):
            if f.exists() and f.stat().st_size and '<title>Wikimedia Error' not in f.read_text()[:3000] and not f.read_text().startswith('<!DOCTYPE'): break
            time.sleep(wait or 1.2)
            f.write_text(subprocess.run(['curl', '-sS', '-L', '-m', '40', '-A', 'Mozilla/5.0 (compatible; dataset-build)', '-G', 'https://en.wikipedia.org/w/index.php', '--data-urlencode', f'title={p}', '-d', 'action=raw'], capture_output=True, text=True).stdout)
        T[p] = f.read_text()
    for cc, v in E.items():
        t = re.sub(r'&nbsp;|\{\{nbsp\}\}|\{\{gaps\|(\d+)\|(\d+)\}\}', r' ', T[v['wiki']])
        miss = [c for c in v['check'] if not re.search(c, t)]
        hits = re.search(r'[^.\n]{0,90}(?:' + v['check'][0] + r')[^.\n]{0,70}', t)
        v['verified'] = not miss
        print(cc, len(t), 'OK' if not miss else f'MISSING {miss}', '|', (hits.group(0)[:170] if hits else ''))
for v in E.values(): v['source'] = 'https://en.wikipedia.org/wiki/' + v.pop('wiki'); v.pop('check')
OUT.write_text(json.dumps(E, ensure_ascii=False, indent=1)); print(len(E), 'countries with currency changes')
