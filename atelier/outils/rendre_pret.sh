#!/bin/bash
# Boucle : fabrique (3 en parallèle) chaque histoire dont TOUS les segments ont un champ "img"
# (photos choisies à la main) et qui n'a pas encore de vidéo. S'arrête quand les 50 sont faites.
cd "$(dirname "$0")/.."
mkdir -p videos/histoires/captures
while true; do
  todo=$(python3 - <<'PY'
import json, glob, os
for j in sorted(glob.glob('histoires/[0-9]*.json')):
    o = 'videos/histoires/histoire_' + os.path.basename(j)[:-5] + '.mp4'
    if os.path.exists(o) or os.path.exists(o[:-4] + '.part.mp4'): continue
    try: d = json.load(open(j, encoding='utf-8'))
    except Exception: continue
    if d.get('v') == 2 and all('img' in s for s in d['segments']): print(j)
PY
)
  left=$(ls histoires/[0-9]*.json | while read j; do o="videos/histoires/histoire_$(basename "${j%.json}").mp4"; [ -f "$o" ] || echo x; done | wc -l)
  [ "$left" = 0 ] && break
  if [ -z "$todo" ]; then sleep 30; continue; fi
  echo "$todo" | head -3 | xargs -P 3 -I{} sh -c '
    o="videos/histoires/histoire_$(basename "{}" .json).mp4"
    python3 outils/make_histoire.py "{}" "${o%.mp4}.part.mp4" && mv "${o%.mp4}.part.mp4" "$o" &&
    ffmpeg -v error -y -ss 10 -i "$o" -frames:v 1 "videos/histoires/captures/$(basename "${o%.mp4}")_10s.jpg" && echo "FINI $o"'
done
echo TOUT FINI
