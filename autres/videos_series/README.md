# Vidéos — Une voix, une histoire

Toutes les vidéos sont au format TikTok : **1080 x 1920 (vertical), 30 images/s, MP4 H.264**.
**Aucune musique** : chaque vidéo a une piste audio muette. Ajoute le son toi-même dans TikTok
(un son tendance de la bibliothèque TikTok, jamais une musique d'artiste téléchargée ailleurs).

Le texte reste dans la **zone sûre** : rien en bas (~350 px, là où il y a la description)
ni à droite (~150 px, là où il y a les boutons j'aime, commentaires, partage).

## Les fichiers

| Fichier | Durée | À quoi ça sert |
|---|---|---|
| `intro_french_connection_partie_1.mp4` | 3,5 s | Générique d'ouverture « French Connection — PARTIE 1/5 » |
| `intro_la_serveuse_du_palace_partie_1.mp4` | 3,5 s | Générique « La serveuse du Palace — PARTIE 1/5 » |
| `intro_la_serveuse_du_palace_partie_2.mp4` | 3,5 s | Générique « La serveuse du Palace — PARTIE 2/5 » |
| `outro_abonne.mp4` | 3 s | Carton de fin « La suite demain → Abonne-toi » + extinction de télé |
| `overlay_vieille_tele.mp4` | 10 s | Calque vieille télé (lignes, grain, vignette, scintillement) sur fond gris |
| `overlay_vieille_tele_alpha.mov` | 5 s | Même calque, avec transparence (ProRes 4444, 540x960, fichier lourd ~200 Mo) |
| `citation_amour_1.mp4` à `_3` | 7 s | Citations pour le compte Amour (textes originaux) |
| `citation_humour_1.mp4` à `_3` | 7 s | Phrases « trop vrai » pour le compte Humour (textes originaux) |

Les génériques ont le style de la chaîne : allumage de vieille télé (ligne blanche qui s'ouvre),
lignes de balayage, grain, vignette, léger décalage des couleurs, titre en gros avec **un mot en jaune**,
badge jaune « PARTIE X/5 » et le pseudo @unevoix.unehistoire.

## Comment les utiliser dans CapCut

**Génériques / fin :** mets `intro_...mp4` au tout début de ta vidéo et `outro_abonne.mp4` à la fin.

**Calque vieille télé** (pour donner le look « archive » à n'importe quelle vidéo) :
1. Ajoute ta vidéo normalement.
2. *Superposition* (Overlay) → ajoute `overlay_vieille_tele.mp4` par-dessus, étire-le sur toute la durée
   (il boucle : duplique-le si ta vidéo dure plus de 10 s).
3. Sélectionne le calque → **Mode de fusion** → **Superposition** (ou « Lumière tamisée » pour plus doux).
   Le gris 50 % devient invisible, il ne reste que les lignes, le grain et les bords sombres.
4. Baisse l'opacité (60–80 %) si c'est trop fort.

Variante : `overlay_vieille_tele_alpha.mov` est déjà transparent → pas besoin de mode de fusion
(mode Normal). Il marche sur CapCut **ordinateur** ; sur téléphone, la transparence n'est pas toujours
prise en charge → utilise plutôt la version `.mp4` grise.

## Fabriquer d'autres vidéos

Les scripts sont dans le dossier `../outils/` (Python 3 + Pillow + numpy + ffmpeg).
Les polices (Anton et Oswald, licence libre OFL) sont dans `../outils/fonts/`.

```bash
cd ../outils

# Générique d'une nouvelle partie
python3 make_intro.py --titre "La serveuse du Palace" --partie 3 --total 5
python3 make_intro.py --titre "French Connection" --partie 2 --total 5 --jaune french   # choisir le mot jaune

# Carton de fin (textes modifiables)
python3 make_outro.py --ligne1 "La suite" --jaune1 "demain" --bouton "Abonne-toi"

# Citation Amour ou Humour (« | » = retour à la ligne)
python3 make_citation.py --compte amour  --jaune regard --texte "Il a suffi d'un regard pour que tout le reste devienne flou."
python3 make_citation.py --compte humour --jaune frigo  --texte "Moi qui ouvre le frigo | pour la 6e fois en 10 minutes, | au cas où."

# Mettre le pseudo du compte Amour/Humour en bas (par défaut : @unevoix.unehistoire)
python3 make_citation.py --compte amour --jaune toi --texte "..." --handle "@mon.compte.amour"

# Tout refaire d'un coup
bash generer_tout.sh
```

Notes :
- `--jaune` : le mot à colorer, sans se soucier des majuscules/accents/ponctuation (« là » = « la »).
  Si le mot apparaît plusieurs fois, toutes les occurrences sont en jaune.
- Sans `--sortie`, la citation est enregistrée en `citation_<compte>_<numéro suivant>.mp4`.
- Durée modifiable avec `--duree` (en secondes).
