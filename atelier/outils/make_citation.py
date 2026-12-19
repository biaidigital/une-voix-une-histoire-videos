#!/usr/bin/env python3
"""Vidéo citation (7 s) pour les comptes Amour / Humour : texte qui apparaît mot par mot,
un mot en jaune, fond dégradé animé, pseudo en bas. Pas de musique (ajoute un son tendance dans TikTok).

  python3 make_citation.py --texte "Avec toi, même le silence a quelque chose à me dire." --jaune silence --compte amour
  python3 make_citation.py --texte "Moi à 23h : je dors tôt ce soir. | Moi à 3h : ..." --jaune pieuvres --compte humour

« | » force un retour à la ligne.
"""
import argparse
import math
import os
import unicodedata

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

import tvstyle as tv
from tvstyle import W, H, FPS, CX, MAXW, JAUNE, SAFE_TOP, SAFE_BOTTOM

PALETTES = {
    # couleurs du dégradé animé (haut, bas, tache lumineuse)
    "amour": [(122, 18, 60), (38, 6, 40), (255, 92, 138)],
    "humour": [(20, 52, 120), (12, 18, 48), (0, 190, 200)],
}
ETIQUETTES = {"amour": "♥", "humour": "TROP VRAI"}


def fond(t, pal, phase):
    """Dégradé doux animé calculé en basse résolution puis agrandi."""
    w, h = 108, 192
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    haut, bas, lum = (np.array(c, np.float32) for c in pal)
    k = (y / h)[:, :, None]
    k = np.clip(k + 0.12 * np.sin(2 * math.pi * (x / w * 0.7 + t * 0.12 + phase))[:, :, None], 0, 1)
    base = haut * (1 - k) + bas * k
    for j, (sx, sy, r, sp) in enumerate([(0.3, 0.3, 0.45, 0.10), (0.75, 0.7, 0.5, 0.07), (0.5, 0.95, 0.4, 0.13)]):
        cx = w * (sx + 0.18 * math.sin(2 * math.pi * (t * sp + phase + j * 0.3)))
        cy = h * (sy + 0.10 * math.cos(2 * math.pi * (t * sp * 0.8 + phase + j * 0.5)))
        d2 = ((x - cx) / (w * r)) ** 2 + ((y - cy) / (w * r)) ** 2
        base += lum[None, None, :] * (0.35 * np.exp(-d2))[:, :, None]
    img = Image.fromarray(np.clip(base, 0, 255).astype(np.uint8)).resize((W, H), Image.BICUBIC)
    return img


def disposer(texte, fnt, taille):
    """Retourne la liste (mot, x, y) centrée dans la zone sûre."""
    lignes = tv.mots_lignes(texte, fnt, MAXW)
    hl = taille * 1.22
    y0 = (SAFE_TOP + SAFE_BOTTOM) / 2 - 40 - (len(lignes) - 1) * hl / 2
    esp = fnt.getlength(" ")
    pos = []
    for k, ligne in enumerate(lignes):
        lw = sum(fnt.getlength(m) for m in ligne) + esp * (len(ligne) - 1)
        x = CX - lw / 2
        for m in ligne:
            pos.append((m, x, y0 + k * hl))
            x += fnt.getlength(m) + esp
    return pos, y0, y0 + (len(lignes) - 1) * hl


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--texte", required=True)
    ap.add_argument("--jaune", required=True, help="mot à mettre en jaune (sans tenir compte des accents/majuscules)")
    ap.add_argument("--compte", choices=list(PALETTES), default="amour")
    ap.add_argument("--handle", default="@unevoix.unehistoire",
                    help="pseudo affiché en bas (mets celui du compte Amour/Humour quand il existe)")
    ap.add_argument("--duree", type=float, default=7.0)
    ap.add_argument("--sortie", default=None)
    a = ap.parse_args()

    if a.sortie is None:
        n = 1
        while os.path.exists(os.path.join(tv.DOSSIER_VIDEOS, f"citation_{a.compte}_{n}.mp4")):
            n += 1
        a.sortie = os.path.join(tv.DOSSIER_VIDEOS, f"citation_{a.compte}_{n}.mp4")

    def sans_accent(s):
        return unicodedata.normalize("NFD", tv.normaliser(s)).encode("ascii", "ignore").decode()

    cible = sans_accent(a.jaune)
    zone_h = SAFE_BOTTOM - SAFE_TOP - 300
    fnt, _, taille = tv.ajuster_taille(a.texte, tv.FONT_TEXTE, MAXW, zone_h, tmax=104, tmin=48, interligne=1.22)
    pos, y_haut, y_bas = disposer(a.texte, fnt, taille)
    nmots = len(pos)
    debut, fin_apparition = 0.35, min(a.duree * 0.6, 0.35 + nmots * 0.32)
    pas = (fin_apparition - debut) / max(nmots, 1)
    pal = PALETTES[a.compte]
    f_small = tv.police(tv.FONT_TEXTE, 40)
    f_tag = tv.police(tv.FONT_TITRE if a.compte == "humour" else "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
                      44 if a.compte == "humour" else 70)
    enc = tv.Encodeur(a.sortie, crf=21)
    rng = np.random.default_rng(5)
    grain = rng.normal(0, 3.5, (H, W, 1)).astype(np.float32)
    for i in range(int(round(a.duree * FPS))):
        t = i / FPS
        img = fond(t, pal, 0.17 if a.compte == "amour" else 0.61).convert("RGBA")
        ombre = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        calque = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        do, dc = ImageDraw.Draw(ombre), ImageDraw.Draw(calque)
        # étiquette en haut
        at = tv.ease_out(t / 0.5)
        dc.text((CX, y_haut - taille - 70), ETIQUETTES[a.compte], font=f_tag,
                fill=(255, 255, 255, int(200 * at)), anchor="mm")
        for k, (m, x, y) in enumerate(pos):
            p = tv.ease_out((t - debut - k * pas) / 0.35)
            if p <= 0:
                continue
            al = int(255 * p)
            dy = (1 - p) * 30
            jaune = sans_accent(m) == cible
            coul = JAUNE if jaune else (255, 255, 255)
            do.text((x + 4, y + dy + 6), m, font=fnt, fill=(0, 0, 0, int(150 * p)), anchor="lm")
            dc.text((x, y + dy), m, font=fnt, fill=coul + (al,), anchor="lm")
        # filet + pseudo en bas (au-dessus de la zone couverte par l'interface TikTok)
        ah = tv.ease_out((t - fin_apparition) / 0.5)
        if ah > 0:
            lf = 120 * ah
            yl = y_bas + taille + 40
            dc.rectangle([CX - lf / 2, yl, CX + lf / 2, yl + 5], fill=JAUNE + (int(255 * ah),))
            dc.text((CX, SAFE_BOTTOM - 40), a.handle, font=f_small, fill=(255, 255, 255, int(210 * ah)), anchor="mm")
        img.alpha_composite(ombre.filter(ImageFilter.GaussianBlur(8)))
        img.alpha_composite(calque)
        # fondu au noir très court à la fin (boucle propre)
        arr = np.asarray(img.convert("RGB")).astype(np.float32) + grain
        if t > a.duree - 0.3:
            arr *= max(0.0, (a.duree - t) / 0.3) * 0.6 + 0.4
        enc.ecrire(np.clip(arr, 0, 255).astype(np.uint8))
    enc.fermer()


if __name__ == "__main__":
    main()
