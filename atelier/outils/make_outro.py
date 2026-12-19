#!/usr/bin/env python3
"""Carton de fin (3 s) : « La suite demain → Abonne-toi », style vieille télé, extinction de la télé à la fin.

  python3 make_outro.py
  python3 make_outro.py --ligne1 "LA SUITE" --jaune1 "DEMAIN" --sortie ../videos/outro_abonne.mp4
"""
import argparse
import math
import os

import numpy as np
from PIL import Image, ImageDraw

import tvstyle as tv
from tvstyle import W, H, FPS, CX, JAUNE, BLANC, NOIR


def contenu(t, a, fond):
    img = Image.fromarray(fond).convert("RGBA")
    c = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(c)

    # « LA SUITE » / « DEMAIN » (jaune)
    p1 = tv.ease_out(t / 0.35)
    f1 = tv.police(tv.FONT_TITRE, 150)
    al = int(255 * p1)
    d.text((CX, 700 - (1 - p1) * 60), a.ligne1.upper(), font=f1, fill=BLANC + (al,), anchor="mm",
           stroke_width=7, stroke_fill=(0, 0, 0, al))
    p2 = tv.ease_back((t - 0.2) / 0.4)
    if p2 > 0.01:
        f2 = tv.police(tv.FONT_TITRE, max(8, int(190 * p2)))
        d.text((CX, 880), a.jaune1.upper(), font=f2, fill=JAUNE, anchor="mm", stroke_width=8, stroke_fill=NOIR)

    # bouton « → ABONNE-TOI » qui pulse
    p3 = tv.ease_out((t - 0.7) / 0.35)
    if p3 > 0:
        puls = 1 + 0.045 * math.sin(max(0, t - 1.05) * 2 * math.pi * 1.6) if t > 1.05 else 1
        fb = tv.police(tv.FONT_TITRE, int(96 * puls))
        txt = "→ " + a.bouton.upper()
        bw, bh = (fb.getlength(txt) + 90), 150 * puls
        yb = 1140 + (1 - p3) * 80
        al = int(255 * p3)
        d.rounded_rectangle([CX - bw / 2, yb - bh / 2, CX + bw / 2, yb + bh / 2], radius=28,
                            fill=(230, 30, 60, al), outline=(255, 255, 255, al), width=6)
        d.text((CX, yb + 3), txt, font=fb, fill=(255, 255, 255, al), anchor="mm")

    # pseudo
    p4 = tv.ease_out((t - 1.0) / 0.4)
    if p4 > 0:
        fh = tv.police(tv.FONT_TEXTE, 50)
        d.text((CX, 1360), a.handle, font=fh, fill=(255, 255, 255, int(235 * p4)), anchor="mm")

    img.alpha_composite(c)
    return np.asarray(img.convert("RGB"))


def extinction(frame, t, duree):
    """Extinction de vieille télé : l'image s'écrase en ligne puis en point."""
    debut = duree - 0.4
    if t < debut:
        return frame
    p = (t - debut) / 0.4
    out = np.zeros_like(frame)
    yc, xc = H // 2, W // 2
    if p < 0.55:  # écrasement vertical, l'image devient très lumineuse
        q = p / 0.55
        h = max(4, int(H * (1 - q) ** 2))
        petit = np.asarray(Image.fromarray(frame).resize((W, h), Image.BILINEAR)).astype(np.float32)
        petit = petit * (1 - q) + 255 * q
        out[yc - h // 2:yc - h // 2 + h] = np.clip(petit, 0, 255).astype(np.uint8)
    elif p < 0.95:  # ligne qui se rétracte en point
        q = (p - 0.55) / 0.4
        demi = max(3, int(W / 2 * (1 - q) ** 2))
        out[yc - 3:yc + 3, xc - demi:xc + demi] = 255
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ligne1", default="La suite")
    ap.add_argument("--jaune1", default="demain")
    ap.add_argument("--bouton", default="Abonne-toi")
    ap.add_argument("--handle", default="@unevoix.unehistoire")
    ap.add_argument("--duree", type=float, default=3.0)
    ap.add_argument("--sortie", default=os.path.join(tv.DOSSIER_VIDEOS, "outro_abonne.mp4"))
    a = ap.parse_args()
    fond = tv.fond_sombre()
    tele = tv.VieilleTele(graine=42)
    enc = tv.Encodeur(a.sortie)
    for i in range(int(round(a.duree * FPS))):
        t = i / FPS
        f = tele.appliquer(contenu(t, a, fond), i)
        enc.ecrire(extinction(f, t, a.duree))
    enc.fermer()


if __name__ == "__main__":
    main()
