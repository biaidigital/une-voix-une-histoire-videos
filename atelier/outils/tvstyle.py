"""Briques communes : polices, encodage ffmpeg, filtre « vieille télé », mise en page du texte.

Format TikTok : 1080x1920, 30 i/s, H.264 yuv420p, piste audio muette (aucune musique).
"""
import os
import subprocess

import numpy as np
from PIL import Image, ImageDraw, ImageFont

W, H, FPS = 1080, 1920, 30
ICI = os.path.dirname(os.path.abspath(__file__))
FONT_TITRE = os.path.join(ICI, "fonts", "Anton.ttf")          # gras condensé (titres)
FONT_TEXTE = os.path.join(ICI, "fonts", "Oswald-Bold.ttf")    # gras condensé (textes)
FALLBACK = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
DOSSIER_VIDEOS = os.path.normpath(os.path.join(ICI, "..", "videos"))

JAUNE = (255, 214, 0)
BLANC = (255, 255, 255)
NOIR = (0, 0, 0)

# Zone sûre TikTok : l'interface couvre ~350 px en bas, ~150 px à droite, ~200 px en haut.
SAFE_LEFT, SAFE_RIGHT, SAFE_TOP, SAFE_BOTTOM = 90, W - 170, 240, H - 380
CX = (SAFE_LEFT + SAFE_RIGHT) // 2   # centre horizontal de la zone sûre (500)
MAXW = SAFE_RIGHT - SAFE_LEFT        # largeur utile (820)


def police(chemin, taille):
    try:
        return ImageFont.truetype(chemin, taille)
    except OSError:
        return ImageFont.truetype(FALLBACK, taille)


class Encodeur:
    """Envoie des images RGB (numpy uint8 HxWx3) à ffmpeg."""

    def __init__(self, sortie, fps=FPS, silence=True, crf=19):
        os.makedirs(os.path.dirname(os.path.abspath(sortie)), exist_ok=True)
        cmd = ["ffmpeg", "-y", "-loglevel", "error",
               "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(fps), "-i", "-"]
        if silence:
            cmd += ["-f", "lavfi", "-i", "anullsrc=r=44100:cl=stereo"]
        cmd += ["-c:v", "libx264", "-preset", "medium", "-crf", str(crf), "-pix_fmt", "yuv420p",
                "-profile:v", "high", "-movflags", "+faststart"]
        if silence:
            cmd += ["-c:a", "aac", "-b:a", "64k", "-shortest"]
        cmd += [sortie]
        self.p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
        self.sortie = sortie

    def ecrire(self, img):
        if isinstance(img, Image.Image):
            img = np.asarray(img.convert("RGB"))
        self.p.stdin.write(np.ascontiguousarray(img, dtype=np.uint8).tobytes())

    def fermer(self):
        self.p.stdin.close()
        if self.p.wait() != 0:
            raise RuntimeError("ffmpeg a échoué pour " + self.sortie)
        print("OK :", self.sortie)


# ---------------------------------------------------------------- filtre vieille télé
class VieilleTele:
    def __init__(self, graine=1, force=1.0):
        rng = np.random.default_rng(graine)
        self.rng = rng
        self.force = force
        y = np.arange(H)
        # lignes de balayage : 2 lignes claires / 2 lignes sombres
        self.scan = np.where((y % 4) >= 2, 1.0 - 0.22 * force, 1.0).astype(np.float32)[:, None, None]
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        d = np.sqrt(((xx - W / 2) / (W / 2)) ** 2 + ((yy - H / 2) / (H / 2)) ** 2)
        self.vignette = np.clip(1.0 - 0.55 * force * np.clip(d - 0.45, 0, None) ** 1.6, 0, 1)[:, :, None].astype(np.float32)
        # banque de grain (grain légèrement « gros » = plus pellicule)
        self.grains = []
        for _ in range(6):
            g = rng.normal(0, 1, (H // 2, W // 2)).astype(np.float32)
            g = np.repeat(np.repeat(g, 2, axis=0), 2, axis=1)
            self.grains.append(g[:, :, None])

    def appliquer(self, img, i):
        """img : uint8 HxWx3 -> uint8 avec le look vieille télé. i = numéro d'image."""
        f = img.astype(np.float32)
        dec = 4
        out = f.copy()
        out[:, dec:, 0] = f[:, :-dec, 0]      # rouge décalé à droite
        out[:, :-dec, 2] = f[:, dec:, 2]      # bleu décalé à gauche
        out *= self.scan
        # bande lumineuse qui défile lentement
        pos = (i * 9) % (H + 400) - 200
        y = np.arange(H, dtype=np.float32)
        bande = 1.0 + 0.06 * self.force * np.exp(-((y - pos) / 90.0) ** 2)
        out *= bande[:, None, None]
        out *= self.vignette
        g = self.grains[self.rng.integers(len(self.grains))]
        g = np.roll(g, (int(self.rng.integers(0, 64)), int(self.rng.integers(0, 64))), axis=(0, 1))
        out += g * (11.0 * self.force)
        out *= 1.0 + (self.rng.random() - 0.5) * 0.06 * self.force   # scintillement
        return np.clip(out, 0, 255).astype(np.uint8)


def fond_sombre(teinte=(32, 24, 18)):
    """Fond dégradé radial sombre, chaud (ambiance archive)."""
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    d = np.sqrt(((xx - W * 0.46) / W) ** 2 + ((yy - H * 0.45) / H) ** 2)
    k = np.clip(1.25 - 1.6 * d, 0.15, 1.0)[:, :, None]
    return (np.array(teinte, np.float32)[None, None, :] * k * 1.6).clip(0, 255).astype(np.uint8)


# ---------------------------------------------------------------- texte
def _coller_ponctuation(mots):
    """Colle « ? ! : » au mot précédent et « au mot suivant (espace insécable visuelle) pour éviter
    qu'un signe se retrouve seul en début/fin de ligne."""
    out = []
    attente = ""
    for m in mots:
        if not any(c.isalnum() for c in m):
            if m in ("«", "“", "(", "-", "—") :
                attente += m + " "
                continue
            if out:
                out[-1] += " " + m
                continue
        out.append(attente + m)
        attente = ""
    if attente:
        out.append(attente.strip())
    return out


def mots_lignes(texte, fnt, maxw, espace=None):
    """Découpe en lignes. « | » ou un retour à la ligne force un saut de ligne."""
    espace = espace if espace is not None else fnt.getlength(" ")
    lignes = []
    for para in texte.replace("\\n", "\n").replace("|", "\n").split("\n"):
        ligne, larg = [], 0.0
        for m in _coller_ponctuation(para.split()):
            lm = fnt.getlength(m)
            if ligne and larg + espace + lm > maxw:
                lignes.append(ligne)
                ligne, larg = [], 0.0
            larg = larg + (espace if ligne else 0) + lm
            ligne.append(m)
        if ligne:
            lignes.append(ligne)
    return lignes


def normaliser(m):
    return "".join(c for c in m.lower() if c.isalnum())


def ajuster_taille(texte, chemin, maxw, maxh, tmax=130, tmin=40, interligne=1.18):
    """Plus grande taille de police qui fait tenir le texte dans maxw x maxh."""
    for t in range(tmax, tmin - 1, -2):
        fnt = police(chemin, t)
        lignes = mots_lignes(texte, fnt, maxw)
        if len(lignes) * t * interligne <= maxh and all(
                fnt.getlength(" ".join(l)) <= maxw for l in lignes):
            return fnt, lignes, t
    fnt = police(chemin, tmin)
    return fnt, mots_lignes(texte, fnt, maxw), tmin


def texte_centre(draw, xy, texte, fnt, couleur, contour=0, couleur_contour=NOIR, ancre="mm"):
    draw.text(xy, texte, font=fnt, fill=couleur, anchor=ancre,
              stroke_width=contour, stroke_fill=couleur_contour)


def ease_out(t):
    t = min(max(t, 0.0), 1.0)
    return 1 - (1 - t) ** 3


def ease_back(t):
    t = min(max(t, 0.0), 1.0)
    c1 = 1.70158
    c3 = c1 + 1
    return 1 + c3 * (t - 1) ** 3 + c1 * (t - 1) ** 2
