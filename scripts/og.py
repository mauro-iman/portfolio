"""Share images (Open Graph, 1200 x 630) for the home, the CV and every work page, in both languages.
Run it again after changing a title, a sector, a highlight or a cover:  python scripts/og.py [slug ...]
Writes public/og/<lang>/<slug>.jpg (home.jpg for the home) plus public/og/cv.jpg (English CV). Needs: Python with playwright, and the site's node_modules (js-yaml).
Light version only (DESIGN.md > Open Graph image). Geist loads from Google Fonts, as on the site."""
import sys, html, json, pathlib, subprocess
from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / 'public' / 'og'
READ = """import y from 'js-yaml';import fs from 'node:fs';const o={},d='src/content/';
for(const k of ['cases','projects'])for(const f of fs.readdirSync(d+k).filter(f=>f.endsWith('.yaml')).sort())o[f.slice(0,-5)]=y.load(fs.readFileSync(d+k+'/'+f,'utf8'));
console.log(JSON.stringify({site:y.load(fs.readFileSync(d+'site.yaml','utf8')),work:o}))"""
esc = html.escape

CSS = """
*{box-sizing:border-box;margin:0}
body{width:1200px;height:630px;overflow:hidden;background:#EDEFEE;color:#0E1311;font-family:Geist;position:relative;-webkit-font-smoothing:antialiased}
canvas{position:absolute;inset:0}
.t{position:absolute;left:64px;top:56px;bottom:56px;display:flex;flex-direction:column}
.logo{font-weight:700;font-size:34px;letter-spacing:-.01em;line-height:1}.logo b{font-weight:700;color:#08704E}
.b{margin-top:auto}
.k{font:500 20px/1.35 "Geist Mono";letter-spacing:.05em;text-transform:uppercase;color:#4B5550}
h1{font-weight:700;letter-spacing:-.04em;line-height:.98;text-wrap:balance}
p{font-size:27px;line-height:1.35;color:#4B5550;text-wrap:balance}
.home .t{width:760px}.home h1{font-size:98px}.home p{margin-top:28px}
.work .t{width:500px}.work h1{margin-top:16px;font-size:72px}.work p{margin-top:20px;font-size:25px}
.img{position:absolute;left:612px;top:0;right:0;bottom:0;border-left:1px solid #C5CCC8;background-size:cover;background-position:center}
"""
# Still frame of the field: iron filings on a grid, turned to a vertical dipole. Green only close to the magnet.
FIELD = """
const c=document.querySelector('canvas'),g=c.getContext('2d');c.width=1200;c.height=630;
const [cx,cy,x0]=JSON.parse(c.dataset.f),S=26;g.lineCap='round';
for(let x=S/2;x<1200;x+=S)for(let y=S/2;y<630;y+=S){
  let bx=0,by=0;for(const [q,py] of [[1,cy-70],[-1,cy+70]]){const dx=x-cx,dy=y-py,r=Math.max(24,Math.hypot(dx,dy));bx+=q*dx/r**3;by+=q*dy/r**3}
  const d=Math.hypot(x-cx,y-cy),n=Math.exp(-d/250),fade=Math.min(1,Math.max(0,(x-x0)/260));if(!fade)continue;
  const a=Math.atan2(by,bx),L=5+8*n;g.globalAlpha=fade*(.16+.84*n);g.strokeStyle=n>.42?'#0E8A5F':'#4B5550';g.lineWidth=1.3+1.5*n;
  g.beginPath();g.moveTo(x-Math.cos(a)*L,y-Math.sin(a)*L);g.lineTo(x+Math.cos(a)*L,y+Math.sin(a)*L);g.stroke()}
"""
# How a cover sits in the right half, when centered and filled is not the best crop.
CROP = {
    '3xm-group': 'background-size:86%;background-repeat:no-repeat;background-color:#fff',
    'cideon-enify': 'background-position:88% 50%',
    'datria360': 'background-position:0 0',
}
LOGO = '<div class="logo">Mauro Im<b>á</b>n</div>'


def page(cls, body, field=None):
    cv = f'<canvas data-f="{list(field)}"></canvas>' if field else ''
    js = f'<script>{FIELD}</script>' if field else ''
    return ('<!doctype html><meta charset="utf-8"><link rel="stylesheet" href="https://fonts.googleapis.com/css2?'
            'family=Geist:wght@300..800&family=Geist+Mono:wght@400;500&display=block">'
            f'<style>{CSS}</style><body class="{cls}">{cv}{body}{js}')


def jobs():
    data = json.loads(subprocess.run(['node', '--input-type=module', '-e', READ], cwd=ROOT, capture_output=True, check=True).stdout)
    site = data['site']
    for l in ('en', 'es'):
        role = site[l]['doc.home'].split('—')[1].strip()
        yield f'{l}/home', page('home', f'<div class="t">{LOGO}<div class="b"><h1>{esc(site[l]["hero.h1"])}</h1><p>{esc(role)} · mauroiman.com</p></div></div>', (985, 300, 730))
    for name, sub in (('cv', 'CV · Enterprise SaaS, data and AI UX'), ('es/cv', 'CV · SaaS enterprise, UX de datos e IA')):
        yield name, page('home', f'<div class="t">{LOGO}<div class="b"><h1>Senior Product Designer</h1><p>{sub}</p></div></div>', (985, 300, 730))
    for slug, d in data['work'].items():
        if d.get('group') == 'list':
            continue
        img = d.get('coverImage') and ROOT / 'src/assets/cases' / slug / d['coverImage']
        side = f'<div class="img" style="background-image:url({img.as_uri()});{CROP.get(slug, "")}"></div>' if img else ''
        title = esc(d['title']).replace(' · ', '&nbsp;· ')
        for l in ('en', 'es'):
            hl = '<br>'.join(esc(x[0].upper() + x[1:]) for x in d[l].get('highlight', '').split(' · ') if x)
            body = (f'<div class="t">{LOGO}<div class="b"><div class="k">{esc(d[l]["sector"])}</div><h1>{title}</h1>'
                    + (f'<p>{hl}</p>' if hl else '') + f'</div></div>{side}')
            yield f'{l}/{slug}', page('work', body, None if img else (900, 315, 500))


def main(only):
    tmp = ROOT / 'scripts' / '.og.html'   # a file, so the page may load local covers
    with sync_playwright() as p:
        br = p.chromium.launch()
        pg = br.new_page(viewport={'width': 1200, 'height': 630})
        try:
            for name, doc in jobs():
                if only and name.split('/')[-1] not in only:
                    continue
                tmp.write_text(doc, encoding='utf-8')
                pg.goto(tmp.as_uri(), wait_until='load')
                pg.evaluate('document.fonts.ready')
                if not pg.evaluate("document.fonts.check('700 24px Geist')"):
                    raise SystemExit('Geist not loaded')
                if pg.evaluate("document.querySelector('.t').scrollWidth>document.querySelector('.t').clientWidth+1||document.querySelector('.b').getBoundingClientRect().top<110"):
                    print('! text overflows:', name)
                out = OUT / f'{name}.jpg'
                out.parent.mkdir(parents=True, exist_ok=True)
                pg.screenshot(path=str(out), type='jpeg', quality=86)
                print(name, out.stat().st_size // 1024, 'KB')
        finally:
            tmp.unlink(missing_ok=True)
            br.close()


main(set(sys.argv[1:]))
