"""Usine à vidéos « Une voix, une histoire ».

Usage : python3 make_histoire.py histoires/mory_kante.json [sortie.mp4]

Le fichier JSON contient : {"titre": "...", "segments": [ {...}, ... ]}
Chaque segment :
  "t"   : texte affiché en sous-titres (et lu par la voix)
  "say" : (optionnel) texte prononcé s'il doit différer (chiffres, noms étrangers)
  "sc"  : scène (voir SCENES plus bas)
  "y"   : liste des mots en jaune
  "cap" : (optionnel) cartouche jaune, ex. "PARIS · 1984"
  "p"   : (optionnel) paramètre de la scène (texte du journal, nombre du compteur, etc.)
"""
import subprocess, json, math, os, random, wave, sys, unicodedata
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
TTS = os.environ.get('VOIX', os.path.join(HERE, 'voix', 'fr-siwis-medium.onnx'))
FONT = os.path.join(HERE, 'fonts', 'Anton.ttf')
W, H, FPS = 1080, 1920, 30
BW, BH = 1200, 2134
YEL = (255, 226, 0)
PAUSE = 0.35

story = json.load(open(sys.argv[1], encoding='utf-8'))
SEG = story['segments']
OUT = sys.argv[2] if len(sys.argv) > 2 else os.path.splitext(sys.argv[1])[0] + '.mp4'
WORK = os.path.splitext(OUT)[0] + '_tmp'
os.makedirs(WORK, exist_ok=True)

def run(cmd, inp=None):
    subprocess.run(cmd, input=inp, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

# ---------------- voix (une prise par phrase, pour bien synchroniser) ----------------
import re
MOTEUR = os.environ.get('MOTEUR', 'edge')  # 'edge' = voix Henri (narrateur) ; 'piper' = voix hors ligne
PROXY = ['--proxy', os.environ['HTTPS_PROXY']] if os.environ.get('HTTPS_PROXY') else []
def sentences(x): return [u for u in re.split(r'(?<=[.!?…])\s+', x.strip()) if u]
UNITS = []  # (segment, texte affiché, fichier, durée)
for i, s in enumerate(SEG):
    dt, sy = sentences(s['t']), sentences(s.get('say') or s['t'])
    pairs = list(zip(dt, sy)) if len(dt) == len(sy) else [(s['t'], s.get('say') or s['t'])]
    for k, (a_, b_) in enumerate(pairs):
        f = os.path.join(WORK, f'{i:02d}_{k}.wav')
        if MOTEUR == 'edge':
            mp3 = f[:-4] + '.mp3'
            for essai in range(4):
                try:
                    subprocess.run(['edge-tts', *PROXY, '--voice', 'fr-FR-HenriNeural', '--rate=+0%', '--pitch=-4Hz', '--text', a_, '--write-media', mp3],
                                   check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=60,
                                   env={**os.environ, 'SSL_CERT_FILE': os.environ.get('SSL_CERT_FILE', '/root/.ccr/ca-bundle.crt')})
                    if os.path.getsize(mp3) > 1000: break
                except Exception:
                    pass
                import time; time.sleep(3 * (essai + 1))
            else:
                raise SystemExit('voix Henri indisponible')
            run(['ffmpeg', '-y', '-i', mp3, '-ar', '24000', '-ac', '1', f])
        else:
            run([sys.executable, '-m', 'piper', '-m', TTS, '-f', f, '--sentence-silence', '0'], b_.encode())
        with wave.open(f) as w: UNITS.append([i, a_, f, w.getnframes() / w.getframerate(), 0])
t = 0.5; starts = [None] * len(SEG)
for u in UNITS:
    if starts[u[0]] is None:
        if u[0] > 0:
            prev = SEG[u[0]-1]['t'].rstrip()
            t += 0.7 if prev[-1:] in '…?' else 0.3
        starts[u[0]] = t
    else:
        t += 0.15
    u[4] = t; t += u[3]
TOTAL = t + 1.0
print(story.get('titre', ''), '— durée', round(TOTAL, 1), 's', flush=True)
if os.environ.get('DUREE_SEULE'):
    for f in os.listdir(WORK): os.remove(os.path.join(WORK, f))
    os.rmdir(WORK); sys.exit(0)
inputs, filt = [], []
for n, u in enumerate(UNITS):
    inputs += ['-i', u[2]]; ms = int(u[4] * 1000); filt.append(f'[{n}]adelay={ms}|{ms}[a{n}]')
filt.append(''.join(f'[a{n}]' for n in range(len(UNITS))) + f'amix=inputs={len(UNITS)}:normalize=0,highpass=f=70,equalizer=f=180:t=q:w=1:g=3,acompressor=threshold=-18dB:ratio=3,loudnorm=I=-14:TP=-1.5,apad=whole_dur={TOTAL}[out]')
VOICE = os.path.join(WORK, 'voice.wav')
run(['ffmpeg', '-y', *inputs, '-filter_complex', ';'.join(filt), '-map', '[out]', '-ar', '44100', '-ac', '2', VOICE])

# plans de caméra : un par segment, coupé en deux s'il dure plus de 6 s
ends = starts[1:] + [TOTAL]
PLANS = []
for i in range(len(SEG)):
    t0 = 0 if i == 0 else starts[i] - 0.2; t1 = ends[i] - 0.2 if i < len(SEG) - 1 else TOTAL
    n = max(1, math.ceil((t1 - t0) / 6))
    for k in range(n): PLANS.append((t0 + (t1 - t0) * k / n, t0 + (t1 - t0) * (k + 1) / n))
ACCROCHE = story.get('accroche') or sentences(SEG[0]['t'])[0]

# ---------------- dessin ----------------
_fc = {}
def font(sz):
    if sz not in _fc: _fc[sz] = ImageFont.truetype(FONT, sz)
    return _fc[sz]

def grad(top, bot):
    im = Image.new('RGB', (1, BH))
    for y in range(BH):
        k = y / (BH - 1); im.putpixel((0, y), tuple(int(top[j] + (bot[j] - top[j]) * k) for j in range(3)))
    return im.resize((BW, BH))

def fit_text(d, txt, maxw, size):
    while size > 30 and d.textlength(txt, font=font(size)) > maxw: size -= 4
    return font(size)

def hut(d, x, y, s, wall=(170, 98, 52), roof=(120, 78, 36)):
    d.rectangle([x-70*s, y-90*s, x+70*s, y], fill=wall)
    d.rectangle([x-70*s, y-90*s, x-20*s, y], fill=tuple(int(c*.8) for c in wall))
    d.polygon([(x-100*s, y-80*s), (x, y-190*s), (x+100*s, y-80*s)], fill=roof)
    d.rectangle([x-15*s, y-50*s, x+15*s, y], fill=(50, 25, 12))

def baobab(d, x, y, s, c=(48, 24, 12)):
    d.polygon([(x-45*s, y), (x-30*s, y-220*s), (x-38*s, y-300*s), (x+38*s, y-300*s), (x+30*s, y-220*s), (x+50*s, y)], fill=c)
    for dx, dy in [(-150, -420), (-60, -470), (60, -480), (160, -410)]:
        d.line([(x, y-290*s), (x+dx*s*.6, y+(dy+60)*s), (x+dx*s, y+dy*s)], fill=c, width=int(22*s))
        d.ellipse([x+dx*s-55*s, y+dy*s-22*s, x+dx*s+55*s, y+dy*s+22*s], fill=c)

def person(d, x, base, s, c):
    d.ellipse([x-40*s, base-330*s, x+40*s, base-250*s], fill=c)
    d.rounded_rectangle([x-70*s, base-245*s, x+70*s, base], int(45*s), fill=c)

def crowd(d, base, n, c, seed, lift=0):
    r = random.Random(seed)
    for i in range(n):
        x = i * BW / (n-1) + r.uniform(-20, 20); hh = r.uniform(120, 200)
        d.ellipse([x-38, base-hh-40, x+38, base-hh+36], fill=c)
        d.rounded_rectangle([x-62, base-hh+30, x+62, base+200], 40, fill=c)
        if r.random() < .5:
            d.line([(x+40, base-hh+50), (x+90, base-hh-90-lift*r.uniform(.5, 1))], fill=c, width=26)

def kora(d, cx, cy, s):
    d.line([(cx, cy+250*s), (cx, cy-620*s)], fill=(92, 52, 24), width=int(34*s))
    d.ellipse([cx-260*s, cy-150*s, cx+260*s, cy+370*s], fill=(150, 84, 34))
    d.ellipse([cx-260*s, cy-150*s, cx+200*s, cy+330*s], fill=(184, 110, 48))
    d.ellipse([cx-190*s, cy-90*s, cx+190*s, cy+290*s], fill=(232, 205, 160))
    d.rectangle([cx-60*s, cy-10*s, cx+60*s, cy+200*s], fill=(120, 70, 30))
    for k in range(-5, 6):
        d.line([(cx+k*14*s, cy+190*s), (cx+k*3*s, cy-600*s)], fill=(250, 240, 210), width=max(2, int(3*s)))

def buildings(d, base, seed, col=(34, 26, 46), win=(255, 208, 110)):
    r = random.Random(seed); x = 0
    while x < BW:
        w = r.randint(90, 180); h = r.randint(160, 380)
        d.rectangle([x, base-h, x+w, BH], fill=col)
        for wy in range(base-h+30, base-20, 50):
            for wx in range(x+18, x+w-20, 40):
                if r.random() < .45: d.rectangle([wx, wy, wx+16, wy+22], fill=win)
        x += w + 8

def ship(d, cx, base, s, hull=(40, 28, 22), sail=(232, 226, 210)):
    d.polygon([(cx-260*s, base-60*s), (cx+300*s, base-60*s), (cx+220*s, base+40*s), (cx-200*s, base+40*s)], fill=hull)
    for mx, hgt in ((-90, 520), (120, 460)):
        x = cx + mx*s
        d.line([(x, base-60*s), (x, base-(60+hgt)*s)], fill=hull, width=int(12*s))
        for k in range(3):
            y0 = base - (90 + hgt - k*150)*s
            d.polygon([(x-110*s+k*8*s, y0), (x+110*s-k*8*s, y0), (x+100*s, y0+120*s), (x-100*s, y0+120*s)], fill=sail)
    d.line([(cx+300*s, base-60*s), (cx+460*s, base-200*s)], fill=hull, width=int(8*s))

def scene(sc, p):
    """Décor fixe (grand format, recadré ensuite)."""
    if sc == 'crowd':
        im = grad((40, 8, 30), (210, 70, 30)); d = ImageDraw.Draw(im, 'RGBA')
        for x, a in [(250, 18), (600, -8), (950, -20)]:
            d.polygon([(x, 0), (x-260+a*10, 1500), (x+260+a*10, 1500)], fill=(255, 220, 140, 45))
        for x in range(80, BW, 160): d.ellipse([x-26, 120, x+26, 172], fill=(255, 240, 180))
    elif sc == 'village':
        im = grad((235, 110, 45), (252, 214, 110)); d = ImageDraw.Draw(im)
        d.ellipse([700, 420, 1010, 730], fill=(255, 244, 170))
        d.rectangle([0, 1000, BW, BH], fill=(150, 82, 38))
        baobab(d, 300, 1020, 1.25); hut(d, 760, 1050, 1.3); hut(d, 1050, 1020, .9, (160, 90, 46))
        d.rectangle([0, 1080, BW, BH], fill=(110, 58, 26))
    elif sc == 'dakar':
        im = grad((250, 150, 60), (255, 220, 140)); d = ImageDraw.Draw(im)
        d.ellipse([140, 380, 420, 660], fill=(255, 246, 190))
        d.rectangle([0, 900, BW, BH], fill=(46, 110, 140))
        for y in range(930, 1100, 40): d.line([(0, y), (BW, y)], fill=(80, 150, 175), width=4)
        buildings(d, 1000, 11, (230, 220, 200), (120, 90, 60))
        d.rectangle([0, 1100, BW, BH], fill=(210, 170, 110))
    elif sc == 'balafon':
        im = grad((40, 26, 18), (120, 66, 30)); d = ImageDraw.Draw(im)
        d.ellipse([200, 300, 1000, 1100], fill=(150, 86, 38))
        for i in range(12):
            L = 520 - i*22; x = 170 + i*74
            d.ellipse([x+8, 760+L*.35, x+62, 840+L*.35], fill=(60, 34, 16))
            d.rounded_rectangle([x, 520+i*8, x+62, 520+i*8+L*.55], 14, fill=(214, 150, 80) if i % 2 else (196, 130, 64))
        d.line([(140, 560), (1060, 640)], fill=(80, 44, 20), width=22); d.line([(140, 820), (1060, 820)], fill=(80, 44, 20), width=22)
    elif sc in ('band', 'studio'):
        red = sc == 'studio'
        im = grad((30, 6, 10) if red else (20, 30, 50), (120, 20, 30) if red else (90, 30, 40)); d = ImageDraw.Draw(im, 'RGBA')
        for x in (300, 900): d.polygon([(x, 0), (x-300, 1200), (x+300, 1200)], fill=(255, 210, 120, 40 if red else 50))
        d.rectangle([0, 1080, BW, BH], fill=(30, 16, 14))
        if not red:
            for x in (120, 960):
                d.rounded_rectangle([x, 760, x+180, 1080], 12, fill=(36, 30, 30)); d.ellipse([x+30, 840, x+150, 960], fill=(70, 60, 58))
        d.line([(600, 1080), (600, 540)], fill=(190, 190, 200), width=14); d.line([(500, 1080), (700, 1080)], fill=(190, 190, 200), width=14)
        d.rounded_rectangle([566, 430, 634, 560], 34, fill=(60, 60, 66))
        if red:
            d.rounded_rectangle([380, 200, 820, 320], 20, fill=(200, 20, 30)); d.text((600, 260), 'ON AIR', font=font(80), fill=(255, 235, 235), anchor='mm')
            d.ellipse([200, 600, 440, 840], fill=(20, 20, 24)); d.ellipse([760, 600, 1000, 840], fill=(20, 20, 24))
            d.line([(320, 720), (320, 1080)], fill=(20, 20, 24), width=20); d.line([(880, 720), (880, 1080)], fill=(20, 20, 24), width=20)
        else:
            crowd(d, 1500, 9, (12, 8, 10), 3, 40)
    elif sc == 'city':
        im = grad((16, 22, 60), (230, 110, 70)); d = ImageDraw.Draw(im)
        for x in range(60, BW, 140): d.ellipse([x, 140+(x*37) % 300, x+6, 146+(x*37) % 300], fill=(255, 255, 230))
        c = (24, 18, 34); cx = 760
        d.polygon([(cx-230, 1120), (cx-40, 300), (cx+40, 300), (cx+230, 1120), (cx+130, 1120), (cx, 820), (cx-130, 1120)], fill=c)
        d.rectangle([cx-170, 820, cx+170, 860], fill=c); d.rectangle([cx-90, 560, cx+90, 590], fill=c); d.line([(cx, 300), (cx, 200)], fill=c, width=12)
        buildings(d, 1120, 4); d.rectangle([0, 1120, BW, BH], fill=(20, 14, 26))
    elif sc == 'nightcity':
        im = grad((10, 10, 30), (90, 20, 80)); d = ImageDraw.Draw(im, 'RGBA')
        buildings(d, 1100, 9, (26, 20, 40), (255, 120, 200)); d.rectangle([0, 1100, BW, BH], fill=(18, 12, 24))
        for x in range(0, BW, 90): d.line([(x, 1100), (x+40, 1100)], fill=(255, 220, 120), width=6)
    elif sc == 'car':
        im = grad((10, 10, 30), (70, 20, 60)); d = ImageDraw.Draw(im, 'RGBA')
        buildings(d, 900, 21, (22, 18, 36), (255, 150, 90)); d.rectangle([0, 900, BW, BH], fill=(26, 24, 30))
        for x in range(0, BW, 200): d.rectangle([x, 1060, x+110, 1072], fill=(230, 220, 160))
        c = (12, 12, 16)
        d.rounded_rectangle([170, 820, 1030, 1000], 60, fill=c); d.polygon([(330, 820), (450, 690), (800, 690), (910, 820)], fill=c)
        d.polygon([(380, 815), (470, 715), (610, 715), (610, 815)], fill=(60, 70, 100)); d.polygon([(630, 815), (630, 715), (780, 715), (860, 815)], fill=(60, 70, 100))
        for x in (330, 870): d.ellipse([x-80, 930, x+80, 1090], fill=(6, 6, 8)); d.ellipse([x-36, 974, x+36, 1046], fill=(90, 90, 96))
        d.ellipse([990, 870, 1050, 920], fill=(255, 240, 180))
    elif sc == 'kora':
        im = grad((70, 20, 14), (220, 120, 40)); d = ImageDraw.Draw(im, 'RGBA')
        d.ellipse([200, 260, 1000, 1060], fill=(255, 220, 140, 60)); kora(d, 600, 760, 1.05)
    elif sc == 'museum':
        im = grad((96, 70, 50), (60, 40, 28)); d = ImageDraw.Draw(im, 'RGBA')
        d.rectangle([0, 1080, BW, BH], fill=(70, 46, 30))
        for x in range(0, BW, 120): d.line([(x, 1080), (x-200, BH)], fill=(58, 38, 24), width=6)
        d.rectangle([330, 360, 870, 1000], fill=(178, 140, 60)); d.rectangle([370, 400, 830, 960], fill=(120, 90, 40))
        if p == 'vide':
            d.rectangle([380, 410, 820, 950], fill=(104, 76, 54))
            for x, y in ((420, 450), (780, 450), (420, 910), (780, 910)): d.ellipse([x-12, y-12, x+12, y+12], fill=(40, 30, 20))
        else:
            d.rectangle([380, 410, 820, 950], fill=(80, 90, 60)); d.ellipse([500, 470, 700, 700], fill=(200, 150, 100)); d.polygon([(450, 950), (520, 700), (680, 700), (750, 950)], fill=(50, 36, 24))
            d.ellipse([490, 460, 710, 600], fill=(50, 36, 24))
        d.polygon([(600, 0), (360, 360), (840, 360)], fill=(255, 240, 200, 40))
    elif sc == 'newspaper':
        im = grad((60, 50, 40), (30, 24, 20)); d = ImageDraw.Draw(im)
        d.polygon([(150, 260), (1060, 300), (1030, 1120), (130, 1090)], fill=(236, 228, 208))
        d.text((600, 360), 'LE PETIT JOURNAL', font=font(70), fill=(30, 26, 22), anchor='mm')
        d.line([(190, 420), (1010, 440)], fill=(30, 26, 22), width=6)
        hl = (p or 'INCROYABLE').upper(); words = hl.split(); lines, cur = [], ''
        for w in words:
            if len(cur + ' ' + w) > 14 and cur: lines.append(cur); cur = w
            else: cur = (cur + ' ' + w).strip()
        lines.append(cur)
        for k, ln in enumerate(lines[:3]):
            d.text((600, 530 + k*130), ln, font=fit_text(d, ln, 780, 120), fill=(20, 16, 14), anchor='mm')
        for y in range(900, 1060, 26): d.line([(200, y), (560, y)], fill=(150, 140, 120), width=8); d.line([(620, y), (980, y)], fill=(150, 140, 120), width=8)
    elif sc == 'mountain':
        im = grad((8, 14, 40), (60, 80, 120)); d = ImageDraw.Draw(im, 'RGBA')
        for x in range(40, BW, 110): d.ellipse([x, 100+(x*53) % 400, x+5, 105+(x*53) % 400], fill=(255, 255, 255))
        d.polygon([(0, 1000), (300, 520), (520, 800), (800, 420), (1200, 900), (1200, BH), (0, BH)], fill=(120, 140, 170))
        d.polygon([(300, 520), (360, 620), (250, 600)], fill=(240, 245, 255)); d.polygon([(800, 420), (880, 540), (730, 530)], fill=(240, 245, 255))
        d.polygon([(0, 1040), (1200, 960), (1200, BH), (0, BH)], fill=(220, 228, 240))
        if p == 'tente':
            d.polygon([(360, 1080), (600, 880), (840, 1080)], fill=(120, 90, 60)); d.polygon([(560, 1080), (600, 900), (640, 1080)], fill=(20, 20, 30))
            d.line([(600, 920), (630, 1060)], fill=(230, 230, 240), width=10)
        for k in range(8): x = 200 + k*110; d.ellipse([x, 1200+k*40, x+40, 1240+k*40], fill=(150, 160, 185))
    elif sc == 'sea':
        im = grad((90, 110, 130), (190, 200, 205)); d = ImageDraw.Draw(im, 'RGBA')
        d.rectangle([0, 980, BW, BH], fill=(40, 70, 90))
        for y in range(1000, 1400, 50): d.line([(0, y), (BW, y+20)], fill=(70, 100, 120), width=6)
        ship(d, 600, 990, 1.1)
        for y in (600, 760, 900): d.rectangle([0, y, BW, y+80], fill=(220, 225, 230, 60))
    elif sc == 'prison':
        im = grad((50, 50, 56), (20, 20, 24)); d = ImageDraw.Draw(im, 'RGBA')
        d.rectangle([360, 300, 840, 700], fill=(160, 180, 210))
        d.polygon([(360, 700), (840, 700), (1100, 1400), (100, 1400)], fill=(160, 180, 210, 50))
        for x in range(380, 840, 70): d.rectangle([x, 300, x+18, 700], fill=(30, 30, 34))
        d.rectangle([360, 480, 840, 500], fill=(30, 30, 34))
        d.rectangle([0, 1200, BW, BH], fill=(34, 34, 38))
    elif sc == 'court':
        im = grad((60, 30, 24), (24, 14, 12)); d = ImageDraw.Draw(im)
        d.polygon([(150, 420), (600, 200), (1050, 420)], fill=(200, 190, 170)); d.rectangle([180, 420, 1020, 460], fill=(200, 190, 170))
        for x in range(220, 1000, 150): d.rectangle([x, 470, x+70, 1000], fill=(214, 204, 184)); d.rectangle([x-10, 990, x+80, 1020], fill=(200, 190, 170))
        d.rectangle([120, 1020, 1080, 1060], fill=(200, 190, 170))
        d.rounded_rectangle([420, 1180, 780, 1260], 20, fill=(110, 60, 30)); d.line([(600, 1220), (800, 1100)], fill=(110, 60, 30), width=24)
    elif sc == 'airport':
        im = grad((180, 200, 220), (230, 236, 240)); d = ImageDraw.Draw(im)
        d.rectangle([0, 1000, BW, BH], fill=(140, 140, 150))
        for x in range(0, BW, 200): d.rectangle([x, 300, x+16, 1000], fill=(80, 90, 100))
        d.rectangle([0, 300, BW, 320], fill=(80, 90, 100))
        d.rounded_rectangle([160, 420, 1040, 760], 16, fill=(24, 26, 30))
        rows = (p or 'DÉPARTS').split('|')
        for k, row in enumerate(rows[:4]): d.text((200, 470 + k*80), row.upper(), font=font(54), fill=(255, 200, 40), anchor='lm')
        d.polygon([(700, 880), (1100, 860), (1150, 890), (720, 910)], fill=(240, 240, 245)); d.polygon([(900, 870), (840, 820), (870, 820), (960, 868)], fill=(240, 240, 245))
    elif sc == 'duo':
        im = grad((30, 10, 40), (160, 40, 40)); d = ImageDraw.Draw(im, 'RGBA')
        d.ellipse([300, 300, 900, 900], fill=(255, 200, 120, 50))
        person(d, 420, 1150, 1.5, (14, 8, 12)); person(d, 780, 1150, 1.5, (14, 8, 12))
        d.line([(600, 260), (600, 1200)], fill=(255, 230, 0), width=10)
    elif sc == 'question':
        im = grad((20, 20, 26), (60, 40, 40)); d = ImageDraw.Draw(im, 'RGBA')
        d.text((600, 640), '?', font=font(700), fill=(255, 226, 0, 220), anchor='mm')
    elif sc == 'year':
        im = grad((40, 20, 16), (140, 60, 30)); d = ImageDraw.Draw(im, 'RGBA')
        d.text((600, 650), str(p), font=fit_text(d, str(p), 1000, 420), fill=(255, 255, 255, 235), anchor='mm', stroke_width=10, stroke_fill=(0, 0, 0))
    elif sc in ('vinyl', 'counter'):
        im = grad((60, 10, 20), (230, 140, 40)) if sc == 'vinyl' else grad((10, 60, 40), (20, 120, 70))
    elif sc == 'end':
        im = grad((30, 14, 10), (150, 60, 24)); d = ImageDraw.Draw(im, 'RGBA'); kora(d, 600, 740, .85)
    else:
        raise SystemExit(f'scène inconnue : {sc}')
    return im

# ---------------- rendu « cinéma » : lumière, brume, profondeur, particules ----------------
import numpy as np
from PIL import ImageFilter, ImageChops
LIGHT = {  # source de lumière (x, y, couleur) ; None = pas de halo
 'crowd': (600, 150, (255, 190, 120)), 'village': (855, 575, (255, 210, 130)), 'dakar': (280, 520, (255, 220, 150)),
 'balafon': (600, 500, (255, 170, 90)), 'kora': (600, 600, (255, 180, 100)), 'band': (600, 200, (255, 200, 140)),
 'studio': (600, 260, (255, 60, 60)), 'city': (760, 300, (255, 150, 110)), 'nightcity': (600, 700, (255, 90, 200)),
 'car': (1020, 895, (255, 230, 170)), 'museum': (600, 300, (255, 225, 170)), 'newspaper': (600, 200, (255, 220, 170)),
 'mountain': (900, 250, (190, 210, 255)), 'sea': (850, 500, (235, 235, 220)), 'prison': (600, 500, (190, 210, 255)),
 'court': (600, 250, (255, 200, 150)), 'airport': (300, 300, (255, 240, 210)), 'duo': (600, 600, (255, 180, 110)),
 'question': (600, 640, (255, 220, 60)), 'year': (600, 650, (255, 170, 90)), 'vinyl': (600, 700, (255, 160, 80)),
 'counter': (600, 400, (120, 255, 170)), 'end': (600, 700, (255, 170, 90))}
HORIZON = {'village': 1010, 'dakar': 900, 'mountain': 980, 'sea': 980, 'city': 1120, 'nightcity': 1100, 'car': 900}
PART = {'crowd': 'braise', 'band': 'poussiere', 'studio': 'poussiere', 'village': 'poussiere', 'dakar': 'poussiere', 'balafon': 'braise',
        'kora': 'braise', 'mountain': 'neige', 'sea': 'brume', 'prison': 'poussiere', 'nightcity': 'pluie', 'car': 'pluie',
        'city': 'bokeh', 'museum': 'poussiere', 'court': 'poussiere', 'end': 'braise', 'year': 'braise', 'duo': 'braise',
        'question': 'brume', 'newspaper': 'poussiere', 'airport': 'poussiere', 'vinyl': 'braise', 'counter': 'bokeh'}
OUTDOOR = {'village', 'dakar', 'mountain', 'sea', 'city', 'nightcity', 'car'}

def cine(img, sc):
    a = np.asarray(img.convert('RGB')).astype(np.float32) / 255
    h, w = a.shape[:2]; yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    lx, ly, lc = LIGHT.get(sc, (600, 400, (255, 200, 150)))
    lc = np.array(lc, np.float32) / 255
    # ombrage vertical (lumière d'en haut) + vignette
    a *= (1.05 - 0.45 * (yy / h) ** 1.6)[..., None]
    # halo de la source de lumière (mode « screen »)
    dist = np.sqrt((xx - lx) ** 2 + (yy - ly) ** 2)
    glow = np.exp(-(dist / 520) ** 2)[..., None] * lc * 0.55
    a = 1 - (1 - a) * (1 - glow)
    # brume à l'horizon
    if sc in HORIZON:
        fog = np.exp(-((yy - HORIZON[sc]) / 90) ** 2)[..., None] * 0.28
        a = a * (1 - fog) + fog * (0.55 + 0.45 * lc)
    # étalonnage : ombres bleu nuit, hautes lumières chaudes
    lum = a.mean(axis=2, keepdims=True)
    a = a + (1 - lum) * np.array([-0.03, 0.0, 0.05]) * 0.9 + lum * np.array([0.05, 0.02, -0.04])
    a = np.clip((a - 0.5) * 1.08 + 0.5, 0, 1)
    out = Image.fromarray((a * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.9))
    return out

def rays_layer(sc):
    if sc not in ('crowd', 'band', 'studio', 'museum', 'prison', 'village', 'kora', 'court', 'end', 'balafon', 'question', 'year', 'duo'): return None
    lx, ly, lc = LIGHT[sc]
    L = Image.new('RGBA', (BW, BH), (0, 0, 0, 0)); d = ImageDraw.Draw(L)
    r = random.Random(len(sc))
    for k in range(7):
        ang = math.radians(60 + k * 10 + r.uniform(-3, 3)); wdt = math.radians(r.uniform(1.5, 4))
        far = 2600
        pts = [(lx, ly), (lx + far * math.cos(ang - wdt), ly + far * math.sin(ang - wdt)), (lx + far * math.cos(ang + wdt), ly + far * math.sin(ang + wdt))]
        d.polygon(pts, fill=lc + (38,))
    return L.filter(ImageFilter.GaussianBlur(18))

def fore_layer(sc):
    """premier plan sombre et flou, qui bouge plus vite que le décor (effet de profondeur)"""
    L = Image.new('RGBA', (BW + 300, 700), (0, 0, 0, 0)); d = ImageDraw.Draw(L); r = random.Random(sc)
    if sc in ('crowd', 'band', 'end', 'duo'):
        for i in range(10):
            x = i * 160 + r.uniform(-30, 30); y = 380 + r.uniform(-40, 60)
            d.ellipse([x - 70, y - 80, x + 70, y + 70], fill=(5, 3, 6, 255)); d.rounded_rectangle([x - 120, y + 40, x + 120, 760], 80, fill=(5, 3, 6, 255))
    elif sc in OUTDOOR:
        for i in range(70):
            x = r.uniform(0, BW + 300); hgt = r.uniform(120, 420)
            d.polygon([(x - 14, 700), (x + r.uniform(-60, 60), 700 - hgt), (x + 14, 700)], fill=(8, 6, 6, 255))
        d.rectangle([0, 600, BW + 300, 700], fill=(8, 6, 6, 255))
    else:
        return None
    return L.filter(ImageFilter.GaussianBlur(7))

FX = {}
def fx_for(s):
    k = (s['sc'], str(s.get('p')))
    if k not in FX: FX[k] = (cine(scene(s['sc'], s.get('p')), s['sc']), rays_layer(s['sc']), fore_layer(s['sc']))
    return FX[k]

def particles(d, kind, t, seed):
    r = random.Random(seed)
    if kind == 'neige':
        for _ in range(140):
            x0, y0, v, sz = r.uniform(0, W), r.uniform(0, H), r.uniform(60, 160), r.uniform(2, 6)
            x = (x0 + 30 * math.sin(t * .8 + x0)) % W; y = (y0 + v * t) % H
            d.ellipse([x, y, x + sz, y + sz], fill=(255, 255, 255, 200))
    elif kind == 'pluie':
        for _ in range(160):
            x0, y0, v = r.uniform(0, W), r.uniform(0, H), r.uniform(1400, 2000)
            x = (x0 - .15 * v * t) % W; y = (y0 + v * t) % H
            d.line([(x, y), (x - 6, y + 38)], fill=(200, 210, 255, 90), width=2)
    elif kind == 'braise':
        for _ in range(60):
            x0, y0, v, sz = r.uniform(0, W), r.uniform(0, H), r.uniform(40, 120), r.uniform(3, 8)
            x = (x0 + 25 * math.sin(t * 1.3 + y0)) % W; y = (y0 - v * t) % H
            al = int(150 + 100 * math.sin(t * 4 + x0))
            d.ellipse([x, y, x + sz, y + sz], fill=(255, 170, 70, max(0, min(255, al))))
    elif kind == 'poussiere':
        for _ in range(90):
            x0, y0, sz = r.uniform(0, W), r.uniform(0, H), r.uniform(2, 5)
            x = (x0 + 18 * t + 20 * math.sin(t * .5 + y0)) % W; y = (y0 + 10 * math.sin(t * .7 + x0)) % H
            d.ellipse([x, y, x + sz, y + sz], fill=(255, 235, 200, 110))
    elif kind == 'bokeh':
        for _ in range(26):
            x0, y0, sz = r.uniform(0, W), r.uniform(0, H * .6), r.uniform(30, 90)
            x = (x0 + 12 * t) % W; al = int(40 + 30 * math.sin(t + x0))
            d.ellipse([x, y0, x + sz, y0 + sz], fill=(255, 210, 150, al))
    elif kind == 'brume':
        for k in range(5):
            x = (r.uniform(0, W) + 30 * t * (k + 1) / 3) % (W + 800) - 400; y = r.uniform(700, 1500)
            d.ellipse([x - 400, y - 90, x + 400, y + 90], fill=(230, 235, 240, 22))

CACHE = {}
def scene_img(s):
    k = (s['sc'], str(s.get('p')))
    if k not in CACHE: CACHE[k] = scene(s['sc'], s.get('p'))
    return CACHE[k]

def make_disc(label, year):
    disc = Image.new('RGBA', (900, 900), (0, 0, 0, 0)); dd = ImageDraw.Draw(disc)
    dd.ellipse([0, 0, 899, 899], fill=(14, 14, 16))
    for r_ in range(440, 160, -14): dd.ellipse([450-r_, 450-r_, 450+r_, 450+r_], outline=(40, 40, 44), width=2)
    dd.ellipse([150, 150, 750, 750], fill=(200, 40, 40))
    dd.ellipse([435, 435, 465, 465], fill=(14, 14, 16))
    dd.text((450, 360), label, font=fit_text(dd, label, 520, 56), fill=(255, 255, 255), anchor='mm', stroke_width=4, stroke_fill=(0, 0, 0))
    dd.text((450, 560), year, font=font(46), fill=(255, 255, 255), anchor='mm', stroke_width=4, stroke_fill=(0, 0, 0))
    return disc
DISCS = {}

SCAN = Image.new('RGBA', (W, H), (0, 0, 0, 0)); sd = ImageDraw.Draw(SCAN)
for y in range(0, H, 6): sd.line([(0, y), (W, y)], fill=(0, 0, 0, 26), width=2)
# voile sombre derrière les textes quand le fond est une vraie vidéo
SHADE = Image.new('RGBA', (W, H), (0, 0, 0, 0)); shd = ImageDraw.Draw(SHADE)
for y in range(H):
    a = 0
    if y < 420: a = 110 * (1 - y / 420)
    if 950 < y < 1520: a = 120 * math.sin(math.pi * (y - 950) / 570)
    if a: shd.line([(0, y), (W, y)], fill=(0, 0, 0, int(a)))
SHADE_P = Image.new('RGBA', (W, H), (0, 0, 0, 0)); shp = ImageDraw.Draw(SHADE_P)
for y in range(H):
    a = 0
    if y < 170: a = 120 * (1 - y / 170)
    if 1290 < y < 1760: a = 130 * math.sin(math.pi * (y - 1290) / 470)
    if a: shp.line([(0, y), (W, y)], fill=(0, 0, 0, int(a)))

# ---------------- sous-titres ----------------
def strip_acc(w): return ''.join(c for c in unicodedata.normalize('NFD', w) if unicodedata.category(c) != 'Mn')
def norm(w):
    w = strip_acc(w.strip('.,?:!…«»;"\'').upper()).replace('’', "'")
    return re.sub(r"^(L|D|QU|J|N|S|C|M|T|JUSQU|LORSQU|PUISQU)'", '', w)

SMALL = {'LE','LA','LES','UN','UNE','DE','DU','DES','À','A','AU','AUX','EN','ET','OU','POUR','DANS','SUR','AVEC','QUI','QUE','QU\'IL','COMME','SON','SA','SES','CE','CET','CETTE','IL','ELLE','ILS','ON','NE','PAS','PAR','SE','TE','ME','LUI','D\'UN','D\'UNE','L\'','C\'EST','EST'}
def chunks(txt):
    words = txt.split(); out, cur = [], []
    for k, w in enumerate(words):
        cur.append(w)
        n = len(' '.join(cur)); last = k == len(words) - 1
        nxt = words[k+1] if not last else ''
        if nxt in (':', ';', '?', '!', '»'): continue
        if (w[-1] in '.,?:!…;' and n >= 9) or n >= 20:
            # ne pas finir sur un petit mot : on le reporte
            while len(cur) > 1 and cur[-1].upper().strip('.,') in SMALL and cur[-1][-1] not in '.,?:!…;':
                words_back = cur.pop(); out.append(cur); cur = [words_back]; break
            else:
                out.append(cur); cur = []
    if cur:
        if out and len(' '.join(cur)) < 8: out[-1] += cur
        else: out.append(cur)
    return out

CH = []
for i, txt, _, du, st in UNITS:
    keys = {norm(k) for k in SEG[i].get('y', [])}
    cs = chunks(txt); tot = sum(len(' '.join(c)) for c in cs); t0 = st
    for c in cs:
        dt = du * len(' '.join(c)) / tot; CH.append((t0, t0 + dt, c, keys)); t0 += dt

F_SUB, F_CAP, F_SMALL = font(104), font(50), font(40)
def draw_sub(d, words, keys, age, yb=1230):
    pop = 1 + .12 * max(0, 1 - age / .12); fs = font(int(104 * pop))
    lines, cur = [], []
    for w in words:
        if cur and d.textlength(' '.join(x.upper() for x in cur + [w]), font=F_SUB) > 860: lines.append(cur); cur = [w]
        else: cur.append(w)
    lines.append(cur)
    y = yb - (len(lines) - 1) * 62
    for ln in lines:
        txt = [w.upper() for w in ln]; x = (W - d.textlength(' '.join(txt), font=fs)) / 2
        for w, raw in zip(txt, ln):
            d.text((x, y), w, font=fs, fill=YEL if norm(raw) in keys else (255, 255, 255), anchor='lm', stroke_width=9, stroke_fill=(0, 0, 0))
            x += d.textlength(w + ' ', font=fs)
        y += 124

def frame(t, bg=None):
    i = 0
    for k in range(len(SEG)):
        if starts[k] <= t + .2: i = k
    s = SEG[i]; sc = s['sc']
    j = i
    while j > 0 and SEG[j-1]['sc'] == sc and str(SEG[j-1].get('p')) == str(s.get('p')): j -= 1
    lt = t - (starts[j] - (0.5 if j == 0 else PAUSE))
    base = scene_img(s)
    q = 0
    for k, (p0, p1) in enumerate(PLANS):
        if p0 <= t: q = k
    p0, p1 = PLANS[q]; u = min(1, max(0, (t - p0) / max(.1, p1 - p0)))
    mv = q % 4
    z = [1.0 + .08 * u, 1.08 - .08 * u, 1.1, 1.1][mv]
    sw, sh = int(BW / z), int(BH / z)
    span = BW - sw
    ox = [span // 2, span // 2, int(span * u), int(span * (1 - u))][mv]
    oy = (BH - sh) // 2 + [0, 0, -20, 20][mv] * (1 if q % 3 else -1)
    oy = max(0, min(BH - sh, oy))
    if q in PHOTOS:
        im = photo_frame(q, u, t)
        P = Image.new('RGBA', (W, H), (0, 0, 0, 0)); particles(ImageDraw.Draw(P), 'poussiere', t, 7); im.alpha_composite(P)
        im.alpha_composite(SHADE_P)
        d = ImageDraw.Draw(im, 'RGBA')
        bg = 'photo'
    elif bg is not None:
        im = bg.convert('RGBA'); im.alpha_composite(SHADE)
        d = ImageDraw.Draw(im, 'RGBA')
    else:
        cimg, rays, fore = fx_for(s)
        im = cimg.crop((ox, oy, ox + sw, oy + sh)).resize((W, H), Image.BILINEAR).convert('RGBA')
        if rays is not None:
            rr = rays.crop((ox, oy, ox + sw, oy + sh)).resize((W, H), Image.BILINEAR)
            al = .75 + .25 * math.sin(t * 1.1)
            rr.putalpha(rr.getchannel('A').point(lambda v: int(v * al)))
            im.alpha_composite(rr)
        P = Image.new('RGBA', (W, H), (0, 0, 0, 0))
        particles(ImageDraw.Draw(P), PART.get(sc, 'poussiere'), t, sum(map(ord, sc)))
        im.alpha_composite(P)
        if fore is not None:
            fx = int(-60 - 240 * u) if q % 2 else int(-300 + 240 * u)
            im.alpha_composite(fore, (fx, H - 640 + int(20 * math.sin(t * .6))))
        im.alpha_composite(SHADE)
        d = ImageDraw.Draw(im, 'RGBA')
    if sc == 'vinyl' and bg is None:
        lab, yr = (str(s.get('p') or 'HIT|') + '|').split('|')[:2]
        if (lab, yr) not in DISCS: DISCS[(lab, yr)] = make_disc(lab.upper(), yr)
        im.alpha_composite(DISCS[(lab, yr)].rotate(-t * 200 % 360, resample=Image.BILINEAR), (90, 260))
    if sc == 'counter':
        val, lab = (str(s.get('p') or '1000000|') + '|').split('|')[:2]
        pr = min(1, max(0, lt) / 2.5)
        for k, v in (enumerate([.55, .7, 1.0, .82, .64]) if bg is None else []):
            x = 130 + k * 170; h = int(420 * v * pr)
            d.rectangle([x, 900 - h, x + 120, 900], fill=YEL if v == 1.0 else (255, 255, 255, 220))
        n = int(int(val) * min(1, max(0, lt) / 3))
        d.text((W/2, 260), f"{n:,}".replace(',', ' '), font=font(130), fill=(255, 255, 255), anchor='mm', stroke_width=8, stroke_fill=(0, 0, 0))
        if lab: d.text((W/2, 380), lab.upper(), font=F_CAP, fill=YEL, anchor='mm', stroke_width=5, stroke_fill=(0, 0, 0))
    if sc == 'crowd' and bg is None:
        crowd(d, 1560, 9, (18, 6, 14), 7, 60 * (1 + math.sin(t * 6)) / 2)
    if sc == 'end':
        d.rounded_rectangle([240, 1460, 840, 1560], 50, fill=(227, 27, 35))
        d.text((W/2, 1510), "ABONNE-TOI", font=font(64), fill=(255, 255, 255), anchor='mm')
    cap = s.get('cap')
    if cap:
        tw = d.textlength(cap, font=F_CAP)
        cy = PH_Y0 + PH_H - 70 if bg == 'photo' else 1020
        d.rounded_rectangle([W/2 - tw/2 - 30, cy - 40, W/2 + tw/2 + 30, cy + 40], 12, fill=(0, 0, 0, 170))
        d.text((W/2, cy), cap, font=F_CAP, fill=YEL, anchor='mm')
    if sc != 'counter' and t >= 2.6:
        d.text((W/2, 105 if bg == 'photo' else 250), 'UNE VOIX, UNE HISTOIRE', font=F_SMALL, fill=(255, 255, 255, 200), anchor='mm', stroke_width=3, stroke_fill=(0, 0, 0, 160))
    if t < 2.6:
        a_ = min(1, t / .15) * (1 if t < 2.3 else (2.6 - t) / .3)
        words = ACCROCHE.upper().split(); lines, cur = [], []
        for w in words:
            if cur and d.textlength(' '.join(cur + [w]), font=font(120)) > 900: lines.append(cur); cur = [w]
            else: cur.append(w)
        lines.append(cur)
        y0 = 620 - (len(lines) - 1) * 72
        box = [60, y0 - 100, W - 60, y0 + (len(lines) - 1) * 144 + 100]
        d.rounded_rectangle(box, 24, fill=(0, 0, 0, int(190 * a_)))
        for k, ln in enumerate(lines):
            d.text((W/2, y0 + k * 144), ' '.join(ln), font=font(120), fill=(255, 226, 0, int(255 * a_)), anchor='mm', stroke_width=8, stroke_fill=(0, 0, 0, int(255 * a_)))
    for c0, c1, ws, ks in CH:
        if c0 <= t < c1 + .05: draw_sub(d, ws, ks, t - c0, 1490 if bg == 'photo' else 1230); break
    im.alpha_composite(SCAN)
    if t < .35:
        k = t / .35; m = Image.new('RGBA', (W, H), (0, 0, 0, 255)); md = ImageDraw.Draw(m)
        hh = int(H * k ** 2 / 2); md.rectangle([0, H/2 - hh - 3, W, H/2 + hh + 3], fill=(0, 0, 0, 0)); im.alpha_composite(m)
    return im.convert('RGB')


# ---------------- fond vidéo (Pexels, libre de droits) ----------------
import hashlib, urllib.parse
CACHE_DIR = os.path.join(HERE, 'cache_pexels'); os.makedirs(CACHE_DIR, exist_ok=True)
DEF_Q = {'crowd': 'concert crowd lights', 'village': 'african village sunset', 'dakar': 'african city coast', 'balafon': 'african drums',
         'kora': 'african music instrument', 'band': 'concert stage microphone', 'studio': 'recording studio microphone', 'city': 'paris night',
         'nightcity': 'city night neon', 'car': 'car driving night', 'museum': 'museum gallery', 'newspaper': 'old newspaper',
         'mountain': 'snowy mountains night', 'sea': 'ocean fog ship', 'prison': 'prison cell', 'court': 'courtroom', 'airport': 'airport terminal',
         'duo': 'two silhouettes', 'question': 'mystery dark fog', 'year': 'old film archive', 'vinyl': 'vinyl record spinning',
         'counter': 'money counting', 'end': 'sunset silhouette'}

def pexels_search(q):
    f = os.path.join(CACHE_DIR, 'q_' + hashlib.md5(q.lower().encode()).hexdigest() + '.json')
    if os.path.exists(f): return json.load(open(f))
    url = 'https://api.pexels.com/videos/search?' + urllib.parse.urlencode({'query': q, 'per_page': 20, 'size': 'medium'})
    for essai in range(8):
        r = subprocess.run(['curl', '-s', '-m', '40', '-w', '\n%{http_code}', url], capture_output=True, text=True)
        body, _, code = r.stdout.rpartition('\n')
        if code == '200':
            d = json.loads(body); json.dump(d, open(f, 'w')); return d
        if code in ('401', '403'): raise RuntimeError('clé Pexels refusée')
        import time; time.sleep(90 if code == '429' else 5)
    return {'videos': []}

USED = set()
def pick(q, q2, need):
    for qq in (q, q2):
        if not qq: continue
        vids = [v for v in pexels_search(qq).get('videos', []) if v['id'] not in USED]
        def score(v):
            port = v['height'] > v['width']
            return (port, v['duration'] >= need + .5, -abs(v['duration'] - max(need, 8)))
        for v in sorted(vids, key=score, reverse=True):
            files = [x for x in v['video_files'] if x.get('height') and x.get('width') and x['file_type'] == 'video/mp4']
            if v['height'] > v['width']: ok = [x for x in files if 1280 <= x['height'] <= 2600]
            else: ok = [x for x in files if 1000 <= x['height'] <= 1440]
            if not ok: continue
            fx = min(ok, key=lambda x: abs((x['height'] if v['height'] > v['width'] else x['height'] * 1.78) - 1920))
            dst = os.path.join(CACHE_DIR, f"v_{v['id']}_{fx['height']}.mp4")
            if not os.path.exists(dst) or os.path.getsize(dst) < 10000:
                r = subprocess.run(['curl', '-s', '-L', '-m', '180', '-o', dst, fx['link']])
                if r.returncode or not os.path.exists(dst) or os.path.getsize(dst) < 10000: continue
            USED.add(v['id'])
            return dst, v['duration']
    return None, 0

def build_bg():
    clips = []
    for k, (p0, p1) in enumerate(PLANS):
        i = max(j for j in range(len(SEG)) if j == 0 or starts[j] - .2 <= p0 + 1e-6)
        s = SEG[i]; n = round(p1 * FPS) - round(p0 * FPS); D = n / FPS
        src, dur = pick(s.get('q') or DEF_Q.get(s['sc'], 'cinematic landscape'), s.get('q2') or DEF_Q.get(s['sc']), D)
        out = os.path.join(WORK, f'plan_{k:03d}.mp4')
        mv = k % 3
        xexpr = ['(in_w-out_w)*t/%.3f' % D, '(in_w-out_w)*(1-t/%.3f)' % D, '(in_w-out_w)/2'][mv]
        yexpr = ['(in_h-out_h)/2', '(in_h-out_h)/2', '(in_h-out_h)*t/%.3f' % D][mv]
        vf = f"scale=1188:2112:force_original_aspect_ratio=increase,crop=1080:1920:x='{xexpr}':y='{yexpr}',fps={FPS},eq=contrast=1.06:brightness=-0.05:saturation=0.88,format=yuv420p"
        if src:
            off = 0.0
            if dur > D + 1: off = random.Random(k * 7 + len(SEG)).uniform(0, dur - D - .5)
            cmd = ['ffmpeg', '-y', '-ss', f'{off:.2f}', '-stream_loop', '-1', '-i', src]
        else:
            png = os.path.join(WORK, f'plan_{k:03d}.png'); scene_img(s).save(png)
            cmd = ['ffmpeg', '-y', '-loop', '1', '-i', png]
        run(cmd + ['-frames:v', str(n), '-vf', vf, '-an', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '17', out])
        clips.append(out); print(f'  plan {k+1}/{len(PLANS)}', 'pexels' if src else 'dessin', flush=True)
    lst = os.path.join(WORK, 'plans.txt'); open(lst, 'w').write(''.join(f"file '{c}'\n" for c in clips))
    bg = os.path.join(WORK, 'fond.mp4')
    run(['ffmpeg', '-y', '-f', 'concat', '-safe', '0', '-i', lst, '-c', 'copy', bg])
    return bg

# ---------------- vraies photos (Openverse → Flickr / Wikimedia, licences libres) ----------------
OV_APP = os.path.join(HERE, '.openverse_app.json'); OV_TOK = os.path.join(CACHE_DIR, 'openverse_token.json')
def ov_token():
    import time
    if os.path.exists(OV_TOK):
        t = json.load(open(OV_TOK))
        if t.get('exp', 0) > time.time() + 600: return t['access_token']
    a = json.load(open(OV_APP))
    for essai in range(6):
        r = subprocess.run(['curl', '-s', '-m', '30', '-X', 'POST', '-d', urllib.parse.urlencode({'grant_type': 'client_credentials', 'client_id': a['client_id'], 'client_secret': a['client_secret']}), 'https://api.openverse.org/v1/auth_tokens/token/'], capture_output=True, text=True)
        try:
            t = json.loads(r.stdout); t['exp'] = time.time() + t['expires_in']
            json.dump(t, open(OV_TOK + '.tmp', 'w')); os.replace(OV_TOK + '.tmp', OV_TOK)
            return t['access_token']
        except Exception:
            time.sleep(10 * (essai + 1))
            if os.path.exists(OV_TOK):
                t = json.load(open(OV_TOK))
                if t.get('exp', 0) > time.time() + 600: return t['access_token']
    raise RuntimeError('jeton Openverse indisponible')

def ov_search(q):
    f = os.path.join(CACHE_DIR, 'ov_' + hashlib.md5(q.lower().encode()).hexdigest() + '.json')
    if os.path.exists(f): return json.load(open(f))
    url = 'https://api.openverse.org/v1/images/?' + urllib.parse.urlencode({'q': q, 'page_size': 30, 'license': 'by,cc0,pdm', 'mature': 'false'})
    for essai in range(5):
        r = subprocess.run(['curl', '-s', '-m', '40', '-w', '\n%{http_code}', '-H', 'Authorization: Bearer ' + ov_token(), url], capture_output=True, text=True)
        body, _, code = r.stdout.rpartition('\n')
        if code == '200':
            d = json.loads(body); json.dump(d, open(f, 'w')); return d
        if code == '401' and os.path.exists(OV_TOK): os.remove(OV_TOK)
        import time; time.sleep(20 if code == '429' else 4)
    return {'results': []}

USED_IMG = set()
def ov_pick(qs):
    for q in qs:
        if not q: continue
        res = [x for x in ov_search(q).get('results', []) if x['id'] not in USED_IMG and (x.get('width') or 0) >= 800
               and x['url'].split('/')[2] in ('live.staticflickr.com', 'upload.wikimedia.org')]
        res.sort(key=lambda x: -(x.get('width') or 0) * min(1, (x.get('height') or 0) / max(1, x.get('width') or 1) * 1.6))
        for x in res:
            dst = os.path.join(CACHE_DIR, 'img_' + x['id'] + '.jpg')
            if not os.path.exists(dst) or os.path.getsize(dst) < 5000:
                u = x['url']
                if 'upload.wikimedia.org/wikipedia/commons/' in u:
                    # les originaux Wikimedia sont limités (429) : on passe par le générateur de vignettes officiel de Commons
                    u = 'https://commons.wikimedia.org/w/thumb.php?w=%d&f=%s' % (min(1280, int(x.get('width') or 1280) - 1), u.rsplit('/', 1)[1].split('?')[0])
                subprocess.run(['curl', '-s', '-L', '-m', '60', '-A', 'UneVoixHistoireVideo/1.0', '-o', dst, u])
            try:
                im = Image.open(dst); im.load(); im = im.convert('RGB')
                if im.width < 600: continue
            except Exception:
                continue
            USED_IMG.add(x['id'])
            auteur = (x.get('creator') or 'auteur inconnu').strip()
            lic = (x.get('license') or '').upper(); lic = 'domaine public' if lic in ('PDM', 'CC0') else f"CC {lic} {x.get('license_version') or ''}".strip()
            return im, f"Photo : {auteur[:40]} · {lic}", x
    return None, None, None

PH_W, PH_H, PH_Y0 = 1020, 1100, 160
def commons_by_title(t):
    """Photo prise directement sur Wikimedia Commons ("commons:Nom_du_fichier.jpg"), licences libres sans partage à l'identique."""
    import hashlib, html as _h, urllib.parse as _u
    t = t.replace(' ', '_')
    key = hashlib.md5(t.encode()).hexdigest()[:16]
    f = os.path.join(CACHE_DIR, 'cm_' + key + '.json')
    if not os.path.exists(f):
        import time as _t
        for _k in range(4):
            r = subprocess.run(['curl', '-s', '-m', '40', '-A', 'UneVoixHistoireVideo/1.0', 'https://commons.wikimedia.org/w/api.php?action=query&format=json&prop=imageinfo&iiprop=extmetadata|size&titles=' + _u.quote('File:' + t)], capture_output=True, text=True)
            if r.stdout.startswith('{'): break
            _t.sleep(20)
        try:
            pg = list(json.loads(r.stdout)['query']['pages'].values())[0]; ii = pg['imageinfo'][0]
        except Exception:
            return None, None, None
        em = ii.get('extmetadata', {})
        g = lambda k: re.sub(r'<[^>]+>', '', _h.unescape((em.get(k) or {}).get('value', ''))).strip()
        meta = {'id': 'cm_' + key, 'title': g('ObjectName') or t, 'creator': g('Artist') or 'auteur inconnu', 'licence_txt': g('LicenseShortName'),
                'width': ii.get('width'), 'foreign_landing_url': 'https://commons.wikimedia.org/wiki/File:' + t, 'file': t}
        json.dump(meta, open(f, 'w'))
    x = json.load(open(f))
    lt = (x.get('licence_txt') or '').lower()
    if 'sa' in lt.replace('-', ' ').split() or 'nc' in lt.replace('-', ' ').split() or 'nd' in lt.replace('-', ' ').split() or not lt or 'fair' in lt:
        print('  licence refusée', t, lt); return None, None, None
    dst = os.path.join(CACHE_DIR, 'img_' + x['id'] + '.jpg')
    if not os.path.exists(dst) or os.path.getsize(dst) < 5000:
        subprocess.run(['curl', '-s', '-L', '-m', '60', '-A', 'UneVoixHistoireVideo/1.0', '-o', dst,
                        'https://commons.wikimedia.org/w/thumb.php?w=%d&f=%s' % (min(1280, int(x.get('width') or 1280) - 1), _u.quote(x['file']))])
    try:
        im = Image.open(dst); im.load(); im = im.convert('RGB')
    except Exception:
        return None, None, None
    lic = 'domaine public' if ('public domain' in lt or 'cc0' in lt or lt == 'pd' or lt.startswith('pd-')) else x['licence_txt']
    x['license'] = x['licence_txt']; x['license_version'] = ''
    return im, f"Photo : {x['creator'][:40]} · {lic}", x

def ov_by_id(iid):
    if iid.startswith('commons:'): return commons_by_title(iid[8:])
    f = os.path.join(CACHE_DIR, 'ovid_' + iid + '.json')
    if not os.path.exists(f):
        for essai in range(5):
            r = subprocess.run(['curl', '-s', '-m', '40', '-w', '\n%{http_code}', '-H', 'Authorization: Bearer ' + ov_token(), f'https://api.openverse.org/v1/images/{iid}/'], capture_output=True, text=True)
            body, _, code = r.stdout.rpartition('\n')
            if code == '200': open(f, 'w').write(body); break
            if code == '401' and os.path.exists(OV_TOK): os.remove(OV_TOK)
            import time; time.sleep(20 if code == '429' else 4)
        else:
            return None, None, None
    x = json.load(open(f))
    dst = os.path.join(CACHE_DIR, 'img_' + x['id'] + '.jpg')
    if not os.path.exists(dst) or os.path.getsize(dst) < 5000:
        u = x['url']
        if 'upload.wikimedia.org/wikipedia/commons/' in u:
            # les originaux Wikimedia sont limités (429) : on passe par le générateur de vignettes officiel de Commons
            u = 'https://commons.wikimedia.org/w/thumb.php?w=%d&f=%s' % (min(1280, int(x.get('width') or 1280) - 1), u.rsplit('/', 1)[1].split('?')[0])
        subprocess.run(['curl', '-s', '-L', '-m', '60', '-A', 'UneVoixHistoireVideo/1.0', '-o', dst, u])
    try:
        im = Image.open(dst); im.load(); im = im.convert('RGB')
    except Exception:
        return None, None, None
    auteur = (x.get('creator') or 'auteur inconnu').strip()
    lic = (x.get('license') or '').upper(); lic = 'domaine public' if lic in ('PDM', 'CC0') else f"CC {lic} {x.get('license_version') or ''}".strip()
    return im, f"Photo : {auteur[:40]} · {lic}", x

def prep_photo(im):
    # fond : la même image, plein écran, floutée et assombrie
    sc_ = max(W / im.width, H / im.height)
    bgp = im.resize((int(im.width * sc_) + 1, int(im.height * sc_) + 1), Image.BILINEAR)
    bgp = bgp.crop(((bgp.width - W) // 2, (bgp.height - H) // 2, (bgp.width - W) // 2 + W, (bgp.height - H) // 2 + H))
    bgp = bgp.filter(ImageFilter.GaussianBlur(28))
    bgp = Image.blend(bgp, Image.new('RGB', (W, H), (0, 0, 0)), .45)
    # premier plan : remplit un grand cadre (recadrage), marge de 12 % pour le zoom / panoramique
    k = max(PH_W / im.width, PH_H / im.height) * 1.12
    fg = im.resize((max(int(PH_W * 1.12), int(im.width * k)), max(int(PH_H * 1.12), int(im.height * k))), Image.LANCZOS)
    return bgp, fg, (PH_W, PH_H)

PHOTOS = {}
CREDITS = []
if os.environ.get('FOND', 'photos') == 'photos' and os.path.exists(OV_APP):
    try:
        for k, (p0, p1) in enumerate(PLANS):
            i = max(j for j in range(len(SEG)) if j == 0 or starts[j] - .2 <= p0 + 1e-6)
            s_ = SEG[i]
            if s_['sc'] in ('counter', 'end'): continue  # garder les écrans graphiques
            if 'img' in s_:
                ids = s_['img'] or []
                if not ids: continue
                n_ = sum(1 for kk in range(k) if max(j for j in range(len(SEG)) if j == 0 or starts[j] - .2 <= PLANS[kk][0] + 1e-6) == i)
                im_, cred, meta = ov_by_id(ids[n_ % len(ids)])
            else:
                im_, cred, meta = ov_pick([s_.get('q'), s_.get('q2'), DEF_Q.get(s_['sc'])])
            if im_ is not None:
                PHOTOS[k] = (prep_photo(im_), cred)
                CREDITS.append(f"{meta.get('title', '')[:60]} — {meta.get('creator', '')} — {meta.get('license', '').upper()} {meta.get('license_version') or ''} — {meta.get('foreign_landing_url') or meta.get('url')}")
        print(f'  photos trouvées : {len(PHOTOS)}/{len(PLANS)}', flush=True)
        open(os.path.splitext(OUT)[0].replace('.part', '') + '_credits.txt', 'w', encoding='utf-8').write('\n'.join(CREDITS) + '\n')
    except Exception as e:
        print('Photos indisponibles :', e, '— décors dessinés', flush=True); PHOTOS = {}

PH_CACHE = {}
def photo_frame(k, u, t):
    (bgp, fg, (fw, fh)), cred = PHOTOS[k]
    z = [1.0 + .1 * u, 1.1 - .1 * u, 1.05, 1.05][k % 4]
    cw, ch = min(fg.width, int(fw * 1.12 / z)), min(fg.height, int(fh * 1.12 / z))
    sx, sy = fg.width - cw, fg.height - ch
    ox = [sx // 2, sx // 2, int(sx * u), int(sx * (1 - u))][k % 4]
    oy = [sy // 2, sy // 2, int(sy * .4), int(sy * .4)][k % 4]
    view = fg.crop((ox, oy, ox + cw, oy + ch)).resize((fw, fh), Image.BILINEAR)
    y0, x0 = PH_Y0, (W - fw) // 2
    if k not in PH_CACHE:
        sh_ = Image.new('RGBA', (fw + 60, fh + 60), (0, 0, 0, 0)); ImageDraw.Draw(sh_).rounded_rectangle([30, 30, fw + 30, fh + 30], 30, fill=(0, 0, 0, 150))
        m = Image.new('L', (fw, fh), 0); ImageDraw.Draw(m).rounded_rectangle([0, 0, fw - 1, fh - 1], 26, fill=255)
        base_ = bgp.convert('RGBA'); base_.alpha_composite(sh_.filter(ImageFilter.GaussianBlur(18)), (max(0, x0 - 30), y0 - 10))
        PH_CACHE.clear(); PH_CACHE[k] = (base_, m)
    base_, m = PH_CACHE[k]
    im = base_.copy()
    im.paste(view, (x0, y0), m)
    d = ImageDraw.Draw(im, 'RGBA')
    d.text((W / 2, y0 + fh + 22), cred, font=font(26), fill=(235, 235, 235), anchor='mt', stroke_width=2, stroke_fill=(0, 0, 0))
    return im

FOND = None
if os.environ.get('FOND', 'dessin') == 'pexels':
    try:
        FOND = build_bg()
    except RuntimeError as e:
        print('Pas de vidéos Pexels :', e, '— fond dessiné', flush=True)

if os.environ.get('APERCU'):
    for x in os.environ['APERCU'].split(','):
        bgi = None
        if FOND:
            r = subprocess.run(['ffmpeg', '-v', 'error', '-ss', x, '-i', FOND, '-frames:v', '1', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], capture_output=True)
            if len(r.stdout) == W * H * 3: bgi = Image.frombytes('RGB', (W, H), r.stdout)
        frame(float(x), bgi).save(os.path.splitext(OUT)[0] + f'_{x}s.png')
    sys.exit(0)
N = int(TOTAL * FPS)
p = subprocess.Popen(['ffmpeg', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-', '-i', VOICE,
    '-vf', "noise=alls=7:allf=t+u,vignette=PI/5",
    '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '21', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '160k', '-shortest', '-movflags', '+faststart', OUT],
    stdin=subprocess.PIPE, stderr=subprocess.DEVNULL)
dec = subprocess.Popen(['ffmpeg', '-v', 'error', '-i', FOND, '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], stdout=subprocess.PIPE) if FOND else None
last = None
for n in range(N):
    bgi = None
    if dec:
        raw = dec.stdout.read(W * H * 3)
        if len(raw) == W * H * 3: last = Image.frombytes('RGB', (W, H), raw)
        bgi = last
    p.stdin.write(frame(n / FPS, bgi).tobytes())
if dec: dec.stdout.close(); dec.wait()
p.stdin.close(); rc = p.wait()
for f in os.listdir(WORK): os.remove(os.path.join(WORK, f))
os.rmdir(WORK)
print('OK' if rc == 0 else f'ERREUR ffmpeg {rc}', OUT, flush=True)
sys.exit(rc)
