#!/bin/bash
# Ouvrier de rendu : prend la prochaine histoire prête ("v": 2 + "img" partout) sans vidéo,
# la réserve (mkdir atomique), la fabrique, puis recommence. Lancer 3 ouvriers en parallèle.
cd "$(dirname "$0")/.."
mkdir -p videos/histoires/captures videos/histoires/.verrous
idle=0
while true; do
  j=$(python3 - <<'PY'
import json, glob, os
for j in sorted(glob.glob('histoires/[0-9]*.json')):
    n = os.path.basename(j)[:-5]; o = f'videos/histoires/histoire_{n}.mp4'
    if os.path.exists(o) or os.path.exists(o[:-4] + '.part.mp4') or os.path.isdir(f'videos/histoires/.verrous/{n}'): continue
    try: d = json.load(open(j, encoding='utf-8'))
    except Exception: continue
    if d.get('v') == 2 and all('img' in s for s in d['segments']): print(j); break
PY
)
  if [ -z "$j" ]; then idle=$((idle+1)); [ $idle -gt 240 ] && break; sleep 30; continue; fi
  n=$(basename "$j" .json)
  mkdir "videos/histoires/.verrous/$n" 2>/dev/null || continue
  idle=0; o="videos/histoires/histoire_$n.mp4"
  if python3 outils/make_histoire.py "$j" "${o%.mp4}.part.mp4"; then
    mv "${o%.mp4}.part.mp4" "$o" && ffmpeg -v error -y -ss 10 -i "$o" -frames:v 1 "videos/histoires/captures/histoire_${n}_10s.jpg" && echo "FINI $o"
  else
    echo "ECHEC $n"; rm -rf "${o%.mp4}.part.mp4" "${o%.mp4}.part_tmp"
  fi
  rmdir "videos/histoires/.verrous/$n"
done
echo "OUVRIER FIN"
