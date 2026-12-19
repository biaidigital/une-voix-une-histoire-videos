#!/bin/bash
# Fabrique toutes les histoires qui n'ont pas encore de vidéo (3 en parallèle),
# puis une capture à 10 s de chacune et le fichier legendes.txt.
cd "$(dirname "$0")/.."
mkdir -p videos/histoires/captures
ls histoires/[0-9]*.json | while read j; do
  o="videos/histoires/histoire_$(basename "${j%.json}").mp4"
  [ -f "$o" ] || echo "$j"
done | xargs -P 3 -I{} sh -c '
  o="videos/histoires/histoire_$(basename "{}" .json).mp4"
  python3 outils/make_histoire.py "{}" "${o%.mp4}.part.mp4" && mv "${o%.mp4}.part.mp4" "$o" &&
  ffmpeg -v error -y -ss 10 -i "$o" -frames:v 1 "videos/histoires/captures/$(basename "${o%.mp4}")_10s.jpg"'
python3 - <<'PY'
import json, glob, os, subprocess
out = []
for j in sorted(glob.glob('histoires/[0-9]*.json')):
    d = json.load(open(j, encoding='utf-8'))
    v = 'videos/histoires/histoire_' + os.path.basename(j)[:-5] + '.mp4'
    if not os.path.exists(v): continue
    dur = float(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', v], capture_output=True, text=True).stdout or 0)
    out.append(f"{os.path.basename(v)}  ({dur:.0f} s)\n{d.get('legende', '')}\n")
open('videos/histoires/legendes.txt', 'w', encoding='utf-8').write('\n'.join(out))
print(len(out), 'vidéos dans legendes.txt')
PY
