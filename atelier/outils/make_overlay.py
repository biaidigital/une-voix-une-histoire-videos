#!/usr/bin/env python3
"""Calque « vieille télé » de 10 s qui boucle (lignes de balayage + grain + vignette + scintillement).

Produit deux fichiers :
  - overlay_vieille_tele.mp4        : sur fond GRIS 50 %  -> mode de fusion « Superposition » (Overlay) dans CapCut
  - overlay_vieille_tele_alpha.mov  : ProRes 4444 avec transparence (5 s, boucle) -> se pose directement par-dessus (mode Normal)
"""
import argparse
import math
import os
import subprocess

import numpy as np

import tvstyle as tv
from tvstyle import W, H, FPS


def calques(i, n, rng, scan, vig, grains):
    t = i / n  # 0..1 sur toute la boucle -> tout est périodique
    flick = 1.0 + 0.035 * math.sin(2 * math.pi * 8 * t) + 0.02 * math.sin(2 * math.pi * 14 * t)
    # bande lumineuse qui fait 2 passages par boucle
    y = np.arange(H, dtype=np.float32)
    pos = ((2 * t) % 1.0) * (H + 600) - 300
    bande = 1.0 + 0.10 * np.exp(-((y - pos) / 110.0) ** 2)
    m = scan * vig * bande[:, None] * flick           # multiplicateur (<1 assombrit)
    g = grains[rng.integers(len(grains))]
    g = np.roll(g, (int(rng.integers(0, 80)), int(rng.integers(0, 80))), axis=(0, 1)) * 14.0
    return m, g


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--duree", type=float, default=10.0)
    ap.add_argument("--dossier", default=tv.DOSSIER_VIDEOS)
    ap.add_argument("--sans-alpha", action="store_true", help="Ne pas produire la version .mov transparente")
    a = ap.parse_args()

    n = int(round(a.duree * FPS))
    rng = np.random.default_rng(3)
    yy = np.arange(H)
    scan = np.where((yy % 4) >= 2, 0.72, 1.0).astype(np.float32)[:, None]
    Y, X = np.mgrid[0:H, 0:W].astype(np.float32)
    dist = np.sqrt(((X - W / 2) / (W / 2)) ** 2 + ((Y - H / 2) / (H / 2)) ** 2)
    vig = np.clip(1.0 - 0.75 * np.clip(dist - 0.40, 0, None) ** 1.5, 0, 1).astype(np.float32)
    grains = []
    for _ in range(8):
        gg = rng.normal(0, 1, (H // 2, W // 2)).astype(np.float32)
        grains.append(np.repeat(np.repeat(gg, 2, 0), 2, 1))

    gris = os.path.join(a.dossier, "overlay_vieille_tele.mp4")
    enc = tv.Encodeur(gris, crf=24)
    alpha_path = os.path.join(a.dossier, "overlay_vieille_tele_alpha.mov")
    pa = None
    if not a.sans_alpha:
        pa = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgba",
                               "-s", f"{W // 2}x{H // 2}", "-r", str(FPS), "-i", "-",
                               "-c:v", "prores_ks", "-profile:v", "4444", "-pix_fmt", "yuva444p10le",
                               "-qscale:v", "16", "-vendor", "apl0", alpha_path], stdin=subprocess.PIPE)
    for i in range(n):
        m, g = calques(i, n, rng, scan, vig, grains)
        # version grise : 128 = neutre en mode Superposition
        v = np.clip(128.0 * m + g, 0, 255).astype(np.uint8)
        enc.ecrire(np.repeat(v[:, :, None], 3, axis=2))
        if pa and i < n // 2:  # la version transparente ne garde que la 1re moitié (5 s, boucle aussi)
            sombre = np.clip(1.0 - m, 0, 1)                       # opacité du noir
            gn = g / 255.0
            coul = np.where(gn > 0, 255, 0).astype(np.uint8)      # grain clair = blanc, grain sombre = noir
            alpha = np.clip(np.where(gn > 0, gn * 1.6, sombre + (-gn) * 1.6), 0, 1)
            # là où c'est sombre (lignes/vignette) on garde du noir même si le grain est clair
            coul = np.where(sombre > gn, 0, coul).astype(np.uint8)
            alpha = np.where(sombre > gn, np.clip(sombre + np.abs(gn), 0, 1), alpha)
            # version transparente en 540x960 (CapCut l'agrandit) pour garder un fichier raisonnable
            rgba = np.empty((H // 2, W // 2, 4), np.uint8)
            rgba[:, :, 0] = rgba[:, :, 1] = rgba[:, :, 2] = coul[::2, ::2]
            a8 = (alpha * 255).astype(np.float32)
            rgba[:, :, 3] = ((a8[0::2, 0::2] + a8[1::2, 0::2]) / 2).astype(np.uint8)
            pa.stdin.write(rgba.tobytes())
    enc.fermer()
    if pa:
        pa.stdin.close()
        if pa.wait() != 0:
            raise RuntimeError("échec ProRes 4444")
        print("OK :", alpha_path)


if __name__ == "__main__":
    main()
