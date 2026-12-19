# Atelier — la machine à vidéos

Sauvegarde des outils et des histoires qui fabriquent les vidéos (texte → voix Henri → photos libres → MP4).
- `histoires/` : une histoire = un fichier JSON (texte, accroche, légende, photos).
- `outils/make_histoire.py histoires/X.json sortie.mp4` : fabrique une vidéo.
- `outils/ouvrier.sh` : fabrique en boucle toutes les histoires prêtes (`"v": 2`).
- Les identifiants Openverse (outils/.openverse_app.json) ne sont PAS dans ce dépôt public.
