"""Build the fonts from the @fontsource packages (SIL Open Font Licence): python3 scripts/make_fonts.py <node_modules/@fontsource>
 fonts/*.ttf        used at build time to draw the preview images
 public/f/*.woff2   the same letters, compressed, for the browser"""
import sys, glob, tempfile, os
from pathlib import Path
from fontTools.ttLib import TTFont
from fontTools.merge import Merger
from fontTools import subset
ROOT = Path(__file__).resolve().parents[1]; SRC = Path(sys.argv[1])
LATIN = ''.join(map(chr, [*range(32, 127), *range(160, 256)])) + '–—‘’“”•…→×·†↓−№'
MONEY = 'ČčĆćŁłĞğİıŞşŠšŽžÓóĐđƒʻŒœ₡₦₩₪₫€₭₮₱₲₴₵₸₹₺₽฿' + ''.join(map(chr, range(0x410, 0x450)))
def make(pkg, weight, out, chars, web=True):
    tmp = []
    for f in sorted(glob.glob(str(SRC / pkg / f'files/*-{weight}-normal.woff2')), key=lambda f: ('-latin-' not in f or 'ext' in f, f)):
        t = TTFont(f); cm = t.getBestCmap()
        if not any(ord(c) in cm for c in chars): continue
        t.flavor = None; p = tempfile.mktemp(suffix='.ttf'); t.save(p); tmp.append(p)
    m = Merger().merge(tmp) if len(tmp) > 1 else TTFont(tmp[0]); p = tempfile.mktemp(suffix='.ttf'); m.save(p)
    o = subset.Options(); o.layout_features = ['kern', 'mark', 'ccmp']; o.name_IDs = ['*']; o.notdef_outline = True; o.hinting = False
    f = subset.load_font(p, o); s = subset.Subsetter(o); s.populate(text=chars); s.subset(f)
    fam = {'mono': 'Receipt Mono', 'mono-bold': 'Receipt Mono', 'sign': 'Shop Sign'}[out]; sub = 'Bold' if weight == 700 else 'Regular'  # changed files may not keep the reserved font names
    for i, v in ((1, fam), (2, sub), (3, f'{fam} {sub} subset'), (4, f'{fam} {sub}'), (6, f'{fam} {sub}'.replace(' ', ''))): f['name'].setName(v, i, 3, 1, 0x409); f['name'].setName(v, i, 1, 0, 0)
    f.save(ROOT / f'fonts/{out}.ttf')
    have = f.getBestCmap(); print(out, 'missing', ''.join(c for c in chars if ord(c) not in have))
    if web: f.flavor = 'woff2'; f.save(ROOT / f'public/f/{out}.woff2'); print('  web', os.path.getsize(ROOT / f'public/f/{out}.woff2'))
make('ibm-plex-mono', 400, 'mono', LATIN + MONEY); make('ibm-plex-mono', 700, 'mono-bold', LATIN + MONEY); make('bowlby-one', 400, 'sign', LATIN)
import json; t = TTFont(ROOT / 'fonts/sign.ttf'); u = t['head'].unitsPerEm
(ROOT / 'src/lib/sign-widths.json').write_text(json.dumps({chr(c): round(t['hmtx'][g][0] / u, 3) for c, g in t.getBestCmap().items()}, ensure_ascii=False))
