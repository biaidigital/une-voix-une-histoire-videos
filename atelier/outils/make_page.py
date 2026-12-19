#!/usr/bin/env python3
"""Génère page/index.html : galerie des vidéos prêtes, avec légende à copier."""
import json, glob, os, html, subprocess
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
V = os.path.join(R, 'videos', 'histoires')
cards = []
A, B = int(os.environ.get('DEBUT', 1)), int(os.environ.get('FIN', 999)); VOL = os.environ.get('VOL', '')
total = len([f for f in glob.glob(os.path.join(R, 'histoires', '[0-9]*.json')) if A <= int(os.path.basename(f).split('_')[0]) <= B])
for f in sorted(glob.glob(os.path.join(R, 'histoires', '[0-9]*.json'))):
    slug = os.path.basename(f)[:-5]
    if not (A <= int(slug[:slug.index('_')]) <= B): continue
    mp4 = os.path.join(V, f'histoire_{slug}.mp4')
    if not os.path.exists(mp4):
        continue
    d = json.load(open(f, encoding='utf-8'))
    dur = float(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', mp4], capture_output=True, text=True).stdout or 0)
    n = slug[:2]
    cred = os.path.join(V, f'histoire_{slug}_credits.txt')
    nb_cred = sum(1 for l in open(cred, encoding='utf-8') if l.strip()) if os.path.exists(cred) else 0
    cards.append(f'''
<article class="card">
  <video controls preload="none" playsinline poster="captures/histoire_{slug}_10s.jpg" src="videos/histoire_{slug}.mp4"></video>
  <div class="body">
    <div class="meta"><span class="num">#{n}</span><span>{int(dur // 60)} min {int(dur % 60):02d}</span></div>
    <h2>{html.escape(d['titre'])}</h2>
    <p class="hook">« {html.escape(d.get('accroche', ''))} »</p>
    <label>Légende TikTok</label>
    <textarea readonly rows="4">{html.escape(d['legende'])}</textarea>
    <div class="actions">
      <button type="button" class="copy">Copier la légende</button>
      <button type="button" class="dl" data-src="videos/histoire_{slug}.mp4" data-name="histoire_{slug}.mp4" hidden>Télécharger</button>
    </div>
    <p class="small">{nb_cred} photos libres (crédits affichés dans la vidéo)</p>
  </div>
</article>''')
page = f'''<!DOCTYPE html>
<html lang="fr"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Une voix, une histoire — vidéos prêtes{(' · vol. ' + VOL) if VOL else ''}</title>
<style>
:root{{color-scheme:dark;--bg:#0e0e10;--card:#1a1a1e;--line:#2c2c33;--txt:#f2f2f2;--mut:#a3a3ad;--acc:#ffd400}}
*{{box-sizing:border-box}}
body{{margin:0;background:var(--bg);color:var(--txt);font:16px/1.45 system-ui,-apple-system,Segoe UI,Roboto,sans-serif}}
header{{padding:28px 18px 8px;max-width:1100px;margin:auto}}
h1{{margin:0 0 6px;font-size:clamp(24px,5vw,36px)}} h1 span{{color:var(--acc)}}
.sub{{color:var(--mut);margin:0}}
.tips{{max-width:1100px;margin:14px auto 0;padding:0 18px;color:var(--mut);font-size:14px}}
.tips b{{color:var(--txt)}}
main{{max-width:1100px;margin:auto;padding:18px;display:grid;gap:18px;grid-template-columns:repeat(auto-fill,minmax(300px,1fr))}}
.card{{background:var(--card);border:1px solid var(--line);border-radius:14px;overflow:hidden;display:flex;flex-direction:column}}
video{{width:100%;aspect-ratio:9/16;background:#000;display:block;object-fit:cover}}
.body{{padding:14px;display:flex;flex-direction:column;gap:8px}}
.meta{{display:flex;justify-content:space-between;color:var(--mut);font-size:14px}}
.num{{color:var(--acc);font-weight:700}}
h2{{margin:0;font-size:18px;line-height:1.25}}
.hook{{margin:0;color:var(--mut);font-style:italic;font-size:14px}}
label{{font-size:13px;color:var(--mut)}}
textarea{{width:100%;resize:vertical;background:#111114;color:var(--txt);border:1px solid var(--line);border-radius:8px;padding:8px;font:14px/1.4 inherit}}
.actions{{display:flex;gap:8px}}
.actions>*{{flex:1;text-align:center;padding:11px 8px;border-radius:9px;font-weight:700;font-size:15px;cursor:pointer;text-decoration:none}}
.copy{{background:var(--acc);color:#111;border:0}}
.dl[hidden]{{display:none}}
.dl{{background:transparent;color:var(--txt);border:1px solid #55555f}}
.small{{margin:0;font-size:12px;color:var(--mut)}}
footer{{max-width:1100px;margin:auto;padding:8px 18px 40px;color:var(--mut);font-size:13px}}
</style></head><body>
<header><h1>Une voix, <span>une histoire</span></h1>
<p class="sub">{('Volume ' + VOL + f' (histoires {A:02d} à {B:02d}) · ') if VOL else ''}{len(cards)} vidéo(s) prête(s) sur {total} · compte @unevoix.unehistoire</p></header>
<div class="tips"><b>Pour publier :</b> Télécharger (ou appui long sur la vidéo → enregistrer) → ouvrir TikTok → + → importer la vidéo → coller la légende. Rythme conseillé : 1 à 2 vidéos par jour, entre 18 h et 21 h. Pas de musique d'artiste dans le fichier : ajoute un son TikTok au volume le plus bas si tu veux.</div>
<main>{''.join(cards)}
</main>
<footer>Photos sous licences Creative Commons (CC BY / CC0 / domaine public), auteurs crédités à l'écran. Voix : narrateur de synthèse.</footer>
<script>
document.querySelectorAll('.copy').forEach(b=>b.addEventListener('click',async()=>{{
  const t=b.closest('.body').querySelector('textarea');
  try{{await navigator.clipboard.writeText(t.value)}}catch(e){{t.select();document.execCommand('copy')}}
  const o=b.textContent;b.textContent='Copié ✓';setTimeout(()=>b.textContent=o,1500);
}}));
(async()=>{{
  if(!window.claude||!claude.use) return;
  const downloads=await claude.use("downloads");
  if(!downloads) return;
  document.querySelectorAll('.dl').forEach(b=>{{
    b.hidden=false;
    b.addEventListener('click',async()=>{{
      const o=b.textContent;b.disabled=true;b.textContent='Préparation…';
      try{{
        const blob=await (await fetch(b.dataset.src)).blob();
        b.textContent='Confirme…';
        await downloads.save({{filename:b.dataset.name,data:blob}});
        b.textContent='Enregistrée ✓';
      }}catch(e){{
        const c=e&&e.code;
        b.textContent=c==='declined'?o:(c==='host_unavailable'?'Ouvre la page dans un navigateur':'Réessaie');
        if(c==='unavailable'||c==='not_granted') b.hidden=true;
      }}finally{{b.disabled=false;setTimeout(()=>{{if(b.textContent!==o&&!b.hidden)b.textContent=o}},3000)}}
    }});
  }});
}})();
</script></body></html>'''
out_dir = os.path.join(R, 'page', f'vol{VOL}' if VOL else ''); os.makedirs(out_dir, exist_ok=True)
open(os.path.join(out_dir, 'index.html'), 'w', encoding='utf-8').write(page)
print(len(cards), 'vidéos dans la page')
