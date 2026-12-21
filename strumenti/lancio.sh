#!/usr/bin/env bash
# Mette online il sito completo al posto della pagina "Prossimamente".
# Lo lancia da solo il workflow .github/workflows/lancio-sito.yml (27/12/2026 alle 9:00),
# ma si può anche eseguire a mano dalla radice del repository: bash strumenti/lancio.sh
# Non fa commit: cambia solo i file. Se il sito è già stato lanciato non fa niente.
set -euo pipefail

if ! grep -q 'PAGINA TEMPORANEA' index.html; then
  echo "index.html non è più la pagina \"Prossimamente\": il sito è già online, niente da fare."
  exit 0
fi
if [ ! -f anteprima-smza67.html ]; then
  echo "Manca anteprima-smza67.html: non so cosa mettere online." >&2
  exit 1
fi

# 1. Il sito vero diventa la home
git rm -q index.html
git mv anteprima-smza67.html index.html

# 2. Via il divieto ai motori di ricerca
sed -i '/<meta name="robots" content="noindex, nofollow">/d' index.html eventi.html

# 3. Il pulsante "Torna alla home" di eventi.html punta alla nuova home
sed -i 's|href="anteprima-smza67\.html"|href="./"|g' eventi.html

# 4. Commento in home.js
sed -i '1s|.*|// Codice della home page (index.html).|' home.js

# 5. Sitemap con home ed eventi, data di oggi
oggi=$(date -u +%F)
cat > sitemap.xml <<XML
<?xml version="1.0" encoding="UTF-8"?>
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
  <url>
    <loc>https://angolodiamelie.it/</loc>
    <lastmod>$oggi</lastmod>
  </url>
  <url>
    <loc>https://angolodiamelie.it/eventi.html</loc>
    <lastmod>$oggi</lastmod>
  </url>
</urlset>
XML

# 6. Chi aveva il vecchio indirizzo dell'anteprima finisce sulla home
cat > anteprima-smza67.html <<'HTML'
<!doctype html>
<html lang="it">
<head>
<meta charset="utf-8">
<meta name="robots" content="noindex">
<meta http-equiv="refresh" content="0; url=./">
<link rel="canonical" href="https://angolodiamelie.it/">
<title>L'Angolo di Amelie</title>
</head>
<body><p><a href="./">Vai al sito de L'Angolo di Amelie</a></p></body>
</html>
HTML
git add -A index.html eventi.html home.js sitemap.xml anteprima-smza67.html

# Controlli finali
if grep -q 'PAGINA TEMPORANEA' index.html || grep -q 'noindex' index.html eventi.html; then
  echo "Qualcosa non torna dopo le modifiche." >&2
  exit 1
fi
echo "Pronto: il sito completo è in index.html."
