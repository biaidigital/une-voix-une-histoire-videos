#!/usr/bin/env python3
"""Recherche de photos libres (Openverse → Flickr/Wikimedia) avec planche-contact.
Usage : python3 outils/ov_cherche.py DOSSIER_SORTIE "requête 1" ["requête 2" ...]
Pour chaque requête : liste (n°, id, titre, auteur, licence, taille) + image planche_<slug>.jpg
(12 vignettes numérotées) à regarder avec l'outil Read avant de choisir un id."""
import sys, os, json, re, time, hashlib, subprocess, urllib.parse
from concurrent.futures import ThreadPoolExecutor
from PIL import Image, ImageDraw, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__))
CACHE = os.path.join(HERE, 'cache_pexels')
APP = os.path.join(HERE, '.openverse_app.json'); TOK = os.path.join(CACHE, 'openverse_token.json')
FONT = ImageFont.truetype(os.path.join(HERE, 'fonts', 'Anton.ttf'), 34)

def token():
    if os.path.exists(TOK):
        t = json.load(open(TOK))
        if t.get('exp', 0) > time.time() + 600: return t['access_token']
    a = json.load(open(APP))
    for essai in range(6):
        r = subprocess.run(['curl', '-s', '-m', '30', '-X', 'POST', '-d', urllib.parse.urlencode({'grant_type': 'client_credentials', 'client_id': a['client_id'], 'client_secret': a['client_secret']}), 'https://api.openverse.org/v1/auth_tokens/token/'], capture_output=True, text=True)
        try:
            t = json.loads(r.stdout); t['exp'] = time.time() + t['expires_in']
            json.dump(t, open(TOK + '.tmp', 'w')); os.replace(TOK + '.tmp', TOK); return t['access_token']
        except Exception:
            time.sleep(8 * (essai + 1))
    sys.exit('jeton Openverse indisponible')

def get(url, out=None):
    for essai in range(5):
        args = ['curl', '-s', '-L', '-m', '40', '-w', '\n%{http_code}', '-H', 'Authorization: Bearer ' + token(), url]
        if out: args = ['curl', '-s', '-L', '-m', '40', '-o', out, '-w', '%{http_code}', '-H', 'Authorization: Bearer ' + token(), url]
        r = subprocess.run(args, capture_output=True, text=True)
        code = r.stdout.rpartition('\n')[2] if not out else r.stdout
        if code == '200': return r.stdout.rpartition('\n')[0] if not out else True
        if code == '401' and os.path.exists(TOK): os.remove(TOK)
        time.sleep(15 if code == '429' else 3)
    return None

def search(q):
    f = os.path.join(CACHE, 'ov_' + hashlib.md5(q.lower().encode()).hexdigest() + '.json')
    if os.path.exists(f): return json.load(open(f))
    body = get('https://api.openverse.org/v1/images/?' + urllib.parse.urlencode({'q': q, 'page_size': 30, 'license': 'by,cc0,pdm', 'mature': 'false'}))
    d = json.loads(body) if body else {'results': []}
    json.dump(d, open(f, 'w')); return d

def thumb(x):
    dst = os.path.join(CACHE, 'th_' + x['id'] + '.jpg')
    if not os.path.exists(dst) or os.path.getsize(dst) < 1000: get(f"https://api.openverse.org/v1/images/{x['id']}/thumb/", dst)
    ok = False
    try:
        Image.open(dst).verify(); ok = True
    except Exception:
        pass
    if not ok:  # vignette indisponible (ex. thumb.wikimedia.org bloqué) : on prend l'image d'origine et on la réduit
        full = os.path.join(CACHE, 'img_' + x['id'] + '.jpg')
        if not os.path.exists(full) or os.path.getsize(full) < 5000:
            u = x['url']
            if 'upload.wikimedia.org/wikipedia/commons/' in u: u = 'https://commons.wikimedia.org/w/thumb.php?w=%d&f=%s' % (min(600, int(x.get('width') or 600) - 1), u.rsplit('/', 1)[1].split('?')[0])
            subprocess.run(['curl', '-s', '-L', '-m', '60', '-A', 'UneVoixHistoireVideo/1.0', '-o', full, u])
        try:
            im = Image.open(full).convert('RGB'); im.thumbnail((600, 600)); im.save(dst, quality=85)
        except Exception:
            pass
    return dst

out = sys.argv[1]; os.makedirs(out, exist_ok=True)
for q in sys.argv[2:]:
    res = [x for x in search(q).get('results', []) if (x.get('width') or 0) >= int(os.environ.get('LARGEUR_MIN', '800'))
           and x['url'].split('/')[2] in ('live.staticflickr.com', 'upload.wikimedia.org')][:12]
    print(f'\n=== « {q} » : {len(res)} résultat(s)')
    if not res: continue
    with ThreadPoolExecutor(6) as ex: ths = list(ex.map(thumb, res))
    sheet = Image.new('RGB', (4 * 300, 3 * 260), (20, 20, 20)); d = ImageDraw.Draw(sheet)
    for n, (x, th) in enumerate(zip(res, ths)):
        try:
            im = Image.open(th).convert('RGB'); im.thumbnail((296, 256))
            sheet.paste(im, ((n % 4) * 300 + 2, (n // 4) * 260 + 2))
        except Exception: pass
        d.text(((n % 4) * 300 + 10, (n // 4) * 260 + 6), str(n), font=FONT, fill=(255, 220, 0), stroke_width=3, stroke_fill=(0, 0, 0))
        tags = ', '.join(t['name'] for t in (x.get('tags') or [])[:6])
        print(f"{n:2d} id={x['id']} | {(x.get('title') or '')[:70]} | {(x.get('creator') or '')[:25]} | {x.get('license')} | {x.get('width')}x{x.get('height')} | {tags[:80]}")
    p = os.path.join(out, 'planche_' + re.sub(r'\W+', '_', q)[:40] + '.jpg'); sheet.save(p, quality=80)
    print('planche :', p)
