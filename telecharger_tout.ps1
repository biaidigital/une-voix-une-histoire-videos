# Télécharge toutes les vidéos "Une voix, une histoire" dans Documents\Videos TikTok
# (les vidéos déjà présentes ne sont pas retéléchargées : relance-le quand de nouvelles vidéos sont ajoutées)
$ErrorActionPreference = "Stop"
[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
$dest = Join-Path ([Environment]::GetFolderPath("MyDocuments")) "Videos TikTok"
New-Item -ItemType Directory -Force -Path $dest | Out-Null
$repo = "biaidigital/une-voix-une-histoire-videos"
$liste = Invoke-RestMethod -Uri "https://api.github.com/repos/$repo/contents/videos" -Headers @{ "User-Agent" = "telechargeur-videos" }
$n = 0
foreach ($f in $liste) {
  if ($f.name -notlike "*.mp4") { continue }
  $cible = Join-Path $dest $f.name
  if ((Test-Path $cible) -and ((Get-Item $cible).Length -eq $f.size)) { continue }
  Write-Host "Téléchargement de $($f.name) ..."
  Invoke-WebRequest -Uri $f.download_url -OutFile $cible -UseBasicParsing
  $n++
}
Invoke-WebRequest -Uri "https://raw.githubusercontent.com/$repo/main/legendes.txt" -OutFile (Join-Path $dest "legendes.txt") -UseBasicParsing
Write-Host ""
Write-Host "Terminé : $n nouvelle(s) vidéo(s). Dossier : $dest"
Start-Process explorer.exe $dest
Read-Host "Appuie sur Entrée pour fermer"
