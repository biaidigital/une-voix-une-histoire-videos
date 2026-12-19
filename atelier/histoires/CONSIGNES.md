# Consignes pour écrire une histoire (format JSON pour outils/make_histoire.py)

Exemple complet : histoires/02_youssou_ndour.json (lis-le d'abord).

Fichier : histoires/NN_slug.json, en UTF-8, avec les champs :
- "titre" : titre court
- "legende" : légende TikTok + 5 ou 6 hashtags (#histoirevraie … #pourtoi)
- "segments" : 11 à 15 segments, chacun avec :
  - "t" : la phrase affichée et lue. Phrases courtes, à l'oral, en français familier mais correct.
  - "say" (optionnel) : la version prononcée. Écris les noms étrangers en phonétique française (ex. "Piteur Gabriel", "Toupac Chakour"), les sigles lettre par lettre (ex. "F B I" → "èf bi aï") et les nombres qui doivent se lire autrement (âges, "numéro un"). Les années (1959) se lisent bien telles quelles.
  - "sc" : la scène (voir la liste ci-dessous)
  - "y" : 1 ou 2 mots EN JAUNE, qui figurent tels quels dans "t" (accents compris)
  - "cap" (optionnel) : cartouche court, ex. "PARIS · 1984" (moins de 22 caractères)
  - "p" (optionnel) : paramètre de la scène

Structure : segment 1 = accroche choc (pas de "Bonjour"), en 1 ou 2 phrases. Ensuite l'histoire, avec une relance toutes les 2 ou 3 phrases. Puis un twist ou une révélation. Dernier segment : scène "end" + une question pour faire commenter.
Longueur : 175 à 215 mots au total. La vidéo doit durer entre 62 et 90 secondes. Mesure-la avec :
  DUREE_SEULE=1 python3 outils/make_histoire.py histoires/NN_slug.json /tmp/x.mp4
(depuis /home/user/une-voix-une-histoire). NE FABRIQUE PAS la vidéo elle-même : la machine est déjà occupée.

Scènes disponibles ("sc") :
- crowd : concert, foule qui danse, projecteurs
- village : village africain au coucher du soleil, baobab, cases
- dakar : ville côtière africaine en journée, mer
- balafon, kora : instruments africains
- band : scène de concert avec micro et amplis ; studio : studio rouge "ON AIR" avec micro
- city : Paris de nuit avec la tour Eiffel ; nightcity : grande ville la nuit (néons) ; car : voiture la nuit en ville
- museum : tableau dans un musée ("p": "vide" → cadre vide)
- newspaper : une de journal ("p": le gros titre, 3 à 6 mots)
- mountain : montagnes enneigées la nuit ("p": "tente" → avec une tente déchirée)
- sea : voilier en mer dans la brume
- prison : cellule avec barreaux ; court : tribunal / institution (colonnes, marteau)
- airport : aéroport avec tableau d'affichage ("p": "LIGNE 1|LIGNE 2|LIGNE 3")
- duo : deux silhouettes face à face (rivalité, couple, duel)
- question : gros point d'interrogation (mystère, accroche)
- year : très gros texte ("p": une année ou un chiffre court, ex. "1974" ou "27 ANS")
- vinyl : disque qui tourne ("p": "TITRE|ANNÉE")
- counter : compteur animé + barres ("p": "NOMBRE_ENTIER|LIBELLÉ", ex. "1000000|EXEMPLAIRES VENDUS")
- end : écran de fin avec bouton "Abonne-toi" (dernier segment uniquement)
Varie les scènes : pas plus de 3 segments de suite sur la même scène.

RÈGLES DE FOND (très important) :
- Uniquement des faits établis et vérifiables. Si tu as un doute sur une date, un chiffre ou un nom, enlève-le ou arrondis ("environ", "plus de"). N'invente aucune citation.
- Si une version populaire est un mythe, dis-le : c'est un bon twist.
- Personnes vivantes : reste sur ce qui est jugé ou public. Pour une affaire non jugée, emploie "soupçonné" ou "accusé" et donne l'état connu.
- Ton neutre sur les crimes, sans glorifier. Rien de sanglant ni de choquant (règles TikTok) : pas de détails gores, sujets graves traités avec respect.
- Aucune musique, aucune parole de chanson citée.
