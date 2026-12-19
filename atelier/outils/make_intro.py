#!/usr/bin/env python3
"""Générique d'ouverture de série (3,5 s) au style « vieille télé ».

Exemples :
  python3 make_intro.py --titre "French Connection" --partie 1 --total 5
  python3 make_intro.py --titre "La serveuse du Palace" --partie 2 --total 5 --jaune palace
"""
import argparse
import os

import numpy as np
from PIL import Image, ImageDraw

import tvstyle as tv
from tvstyle import W, H, FPS, CX, MAXW, JAUNE, BLANC, NOIR


def slug(s):
    import unicodedata
    s = unicodedata.normalize("NFD", s).encode("ascii", "ignore").decode()
    return "_".join("".join(c if c.isalnum() else " " for c in s.lower()).split())


def dessiner_contenu(t, titre, jaune, partie, total, handle, fond):
    img = Image.fromarray(fond).convert("RGBA")
    calque = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(calque)

    # 1) en-tête « UNE VOIX, UNE HISTOIRE » (apparition lettre par lettre)
    entete = "UNE VOIX, UNE HISTOIRE"
    fe = tv.police(tv.FONT_TEXTE, 62)
    n = int(len(entete) * tv.ease_out((t - 0.45) / 0.5))
    if n > 0:
        largeur = fe.getlength(entete)
        x0 = CX - largeur / 2
        d.text((x0, 600), entete[:n], font=fe, fill=BLANC, anchor="lm")
        # filet jaune
        lf = largeur * tv.ease_out((t - 0.7) / 0.4)
        if lf > 0:
            d.rectangle([CX - lf / 2, 650, CX + lf / 2, 656], fill=JAUNE)

    # 2) titre de la série (gros, un mot en jaune), glisse depuis la gauche
    p = tv.ease_out((t - 0.75) / 0.45)
    if p > 0:
        titre_maj = titre.upper()
        fnt, lignes, taille = tv.ajuster_taille(titre_maj, tv.FONT_TITRE, MAXW, 420, tmax=170, tmin=70, interligne=1.08)
        hl = taille * 1.08
        y0 = 900 - (len(lignes) - 1) * hl / 2
        dx = (1 - p) * -120
        alpha = int(255 * p)
        esp = fnt.getlength(" ")
        for k, ligne in enumerate(lignes):
            lw = sum(fnt.getlength(m) for m in ligne) + esp * (len(ligne) - 1)
            x = CX - lw / 2 + dx
            y = y0 + k * hl
            for m in ligne:
                coul = JAUNE if tv.normaliser(m) == jaune else BLANC
                d.text((x, y), m, font=fnt, fill=coul + (alpha,), anchor="lm",
                       stroke_width=6, stroke_fill=(0, 0, 0, alpha))
                x += fnt.getlength(m) + esp
        bas_titre = y0 + (len(lignes) - 1) * hl + taille / 2
    else:
        bas_titre = 1000

    # 3) badge « PARTIE X/Y » qui « pop »
    s = tv.ease_back((t - 1.3) / 0.35)
    if s > 0.01:
        fb = tv.police(tv.FONT_TITRE, max(8, int(84 * s)))
        txt = f"PARTIE {partie}/{total}"
        bw, bh = fb.getlength(txt) + 70 * s, 120 * s
        yb = max(1220, bas_titre + 150)
        d.rounded_rectangle([CX - bw / 2, yb - bh / 2, CX + bw / 2, yb + bh / 2], radius=int(18 * s), fill=JAUNE,
                            outline=NOIR, width=max(1, int(5 * s)))
        d.text((CX, yb + 2), txt, font=fb, fill=NOIR, anchor="mm")

    # 4) pseudo du compte
    a = tv.ease_out((t - 1.7) / 0.4)
    if a > 0:
        fh = tv.police(tv.FONT_TEXTE, 44)
        d.text((CX, 1450), handle, font=fh, fill=(255, 255, 255, int(220 * a)), anchor="mm")

    img.alpha_composite(calque)
    return np.asarray(img.convert("RGB"))


def allumage(frame, t, rng):
    """Effet d'allumage d'une vieille télé : ligne blanche qui s'étend puis s'ouvre."""
    T1, T2 = 0.18, 0.42
    out = np.zeros_like(frame)
    yc = H // 2
    if t < T1:  # ligne horizontale qui s'allonge
        p = tv.ease_out(t / T1)
        demi = int(W / 2 * p)
        out[yc - 3:yc + 3, W // 2 - demi:W // 2 + demi] = 255
        out[yc - 10:yc + 10, W // 2 - demi:W // 2 + demi] = np.maximum(
            out[yc - 10:yc + 10, W // 2 - demi:W // 2 + demi], 110)
        return out
    if t < T2:  # ouverture verticale avec surexposition + neige
        p = tv.ease_out((t - T1) / (T2 - T1))
        demi = max(4, int(H / 2 * p))
        lav = (1 - p) ** 0.6
        bande = frame[yc - demi:yc + demi].astype(np.float32)
        neige = rng.integers(0, 255, (bande.shape[0], W, 1)).astype(np.float32)
        bande = bande * (1 - 0.6 * lav) + 255 * lav * 0.7 + neige * 0.35 * lav
        out[yc - demi:yc + demi] = np.clip(bande, 0, 255).astype(np.uint8)
        return out
    return frame


def main():
    ap = argparse.ArgumentParser(description="Génère le générique d'une partie de série.")
    ap.add_argument("--titre", required=True, help='Titre de la série, ex. "French Connection"')
    ap.add_argument("--partie", type=int, default=1)
    ap.add_argument("--total", type=int, default=5)
    ap.add_argument("--jaune", default=None, help="Mot du titre à mettre en jaune (par défaut : le dernier)")
    ap.add_argument("--handle", default="@unevoix.unehistoire")
    ap.add_argument("--duree", type=float, default=3.5)
    ap.add_argument("--sortie", default=None, help="Fichier MP4 de sortie")
    a = ap.parse_args()

    jaune = tv.normaliser(a.jaune or a.titre.split()[-1])
    sortie = a.sortie or os.path.join(tv.DOSSIER_VIDEOS, f"intro_{slug(a.titre)}_partie_{a.partie}.mp4")
    fond = tv.fond_sombre()
    tele = tv.VieilleTele(graine=a.partie)
    rng = np.random.default_rng(7)
    enc = tv.Encodeur(sortie)
    n = int(round(a.duree * FPS))
    for i in range(n):
        t = i / FPS
        frame = dessiner_contenu(t, a.titre, jaune, a.partie, a.total, a.handle, fond)
        frame = tele.appliquer(frame, i)
        frame = allumage(frame, t, rng)
        # petit « saut » d'image (glitch) à l'arrivée du titre
        if abs(t - 0.8) < 0.04 or abs(t - 2.6) < 0.02:
            frame = np.roll(frame, 18, axis=1)
        enc.ecrire(frame)
    enc.fermer()


if __name__ == "__main__":
    main()
