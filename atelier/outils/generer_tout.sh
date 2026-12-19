#!/bin/bash
# Régénère toutes les vidéos d'exemple dans ../videos
set -e
cd "$(dirname "$0")"

python3 make_intro.py --titre "French Connection" --partie 1 --total 5
python3 make_intro.py --titre "La serveuse du Palace" --partie 1 --total 5
python3 make_intro.py --titre "La serveuse du Palace" --partie 2 --total 5
python3 make_outro.py
python3 make_overlay.py

python3 make_citation.py --compte amour --jaune toi \
  --texte "Je ne cherchais personne. Et pourtant, c'est toi que j'ai trouvé." --sortie ../videos/citation_amour_1.mp4
python3 make_citation.py --compte amour --jaune silence \
  --texte "Avec toi, même le silence a quelque chose à me dire." --sortie ../videos/citation_amour_2.mp4
python3 make_citation.py --compte amour --jaune là \
  --texte "On ne tombe pas amoureux d'un visage. | On tombe amoureux d'une façon d'être là." --sortie ../videos/citation_amour_3.mp4

python3 make_citation.py --compte humour --jaune pieuvres \
  --texte "Moi à 23h : | « je dors tôt ce soir. » | Moi à 3h : | je regarde un documentaire sur les pieuvres." --sortie ../videos/citation_humour_1.mp4
python3 make_citation.py --compte humour --jaune 2014 \
  --texte "Mon cerveau à 3h du matin : | « Et si on repensait à ce truc gênant de 2014 ? »" --sortie ../videos/citation_humour_2.mp4
python3 make_citation.py --compte humour --jaune douche \
  --texte "Dire « j'arrive dans 5 minutes » | alors que je suis encore sous la douche." --sortie ../videos/citation_humour_3.mp4
