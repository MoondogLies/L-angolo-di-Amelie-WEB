#!/usr/bin/env python3
"""Genera L-angolo-di-Amelie_logo2-animato.svg dal logo originale L-angolo-di-Amelie_logo2.svg.

Il disegno NON cambia: si prendono gli stessi pezzi del logo (ritratto e lettere, che nell'SVG
originale sono già separati) e si aggiunge solo un'animazione d'entrata in stile cartoon, usata
dall'intro della home (home.css). L'ultimo fotogramma coincide con il logo fermo.

Il ritratto incorporato viene convertito da PNG a WebP (stessa risoluzione) per alleggerire il file.

Uso (dalla radice del repository):  python3 strumenti/genera-logo-animato.py
"""
import base64
import io
import re
import sys
from pathlib import Path

from PIL import Image

RADICE = Path(__file__).resolve().parent.parent
ORIGINALE = RADICE / "L-angolo-di-Amelie_logo2.svg"
DESTINAZIONE = RADICE / "L-angolo-di-Amelie_logo2-animato.svg"

# Lettere nell'ordine in cui compaiono nel file originale: ogni lettera è un'ombra (<use>) + il suo tracciato (<path>/<rect>)
ANGOLO = ["L", "'", "A", "n", "g", "o", "l", "o", "d", "i"]
AMELIE = ["A", "m", "é", "l", "i", "e"]

STILE = """
<style>
/* Animazione d'entrata in stile cartoon. Tutto parte da fermo e finisce esattamente sul logo originale.
   Con "riduci movimento" attivo non si anima nulla (e la home usa comunque il logo fermo). */
@media (prefers-reduced-motion: no-preference) {
  .ritratto, .lettera, .amelie {
    transform-box: fill-box;
    transform-origin: 50% 100%;
    animation-fill-mode: both;
  }
  /* 1. Il ritratto spunta come un pallone: si allunga, si schiaccia, rimbalza; alla fine fa un saltello di gioia */
  .ritratto { animation: pop-ritratto .8s cubic-bezier(.3,.7,.4,1) both, saltello 0.5s ease-in-out 1.75s; }
  /* 2. "L'Angolo di": le lettere saltano su una dopo l'altra */
  .angolo .lettera { animation: salto-lettera .5s cubic-bezier(.3,.7,.4,1) both; animation-delay: calc(.45s + var(--i) * .05s); }
  /* 3. "Amélie": ogni lettera arriva roteando come una molla, poi la scritta fa "boing" */
  .amelie .lettera { transform-origin: 50% 60%; animation: molla-lettera .55s cubic-bezier(.3,.7,.4,1) both; animation-delay: calc(.85s + var(--i) * .07s); }
  .amelie { transform-origin: 0% 100%; animation: boing .5s ease-in-out 1.55s; }
}
@keyframes pop-ritratto {
  /* il ritratto tocca il bordo alto del disegno: non si allunga oltre l'altezza finale, altrimenti verrebbe tagliato */
  0%   { transform: scale(0, 0); opacity: 0; }
  10%  { opacity: 1; }
  40%  { transform: scale(.8, 1); }
  58%  { transform: scale(1.12, .84); }
  74%  { transform: scale(.95, 1); }
  88%  { transform: scale(1.03, .97); }
  100% { transform: none; }
}
@keyframes saltello {
  0%, 100% { transform: none; }
  30% { transform: scale(1.05, .93); }
  60% { transform: scale(.97, 1); }
  80% { transform: scale(1.02, .98); }
}
@keyframes salto-lettera {
  0%   { transform: translateY(40%) scale(0); opacity: 0; }
  15%  { opacity: 1; }
  45%  { transform: translateY(-35%) scale(.85, 1.25); }
  70%  { transform: translateY(0) scale(1.25, .78); }
  85%  { transform: scale(.95, 1.06); }
  100% { transform: none; }
}
@keyframes molla-lettera {
  0%   { transform: scale(0) rotate(-35deg); opacity: 0; }
  15%  { opacity: 1; }
  50%  { transform: scale(1.3) rotate(10deg); }
  72%  { transform: scale(.88) rotate(-4deg); }
  88%  { transform: scale(1.05) rotate(1deg); }
  100% { transform: none; }
}
@keyframes boing {
  0%, 100% { transform: none; }
  30% { transform: rotate(-4deg) scale(1.04); }
  60% { transform: rotate(2deg) scale(.99); }
}
</style>
"""


def ritratto_in_webp(svg: str) -> str:
    """Sostituisce il PNG del ritratto (_Image3) con un WebP della stessa risoluzione."""
    schema = re.compile(r'(<image id="_Image3"[^>]*?xlink:href="data:image/)png;base64,([A-Za-z0-9+/=]+)')
    trovato = schema.search(svg)
    if not trovato:
        sys.exit("Ritratto (_Image3) non trovato nel logo originale")
    immagine = Image.open(io.BytesIO(base64.b64decode(trovato.group(2))))
    uscita = io.BytesIO()
    immagine.save(uscita, "WEBP", lossless=True, quality=100, method=6)
    nuovo = base64.b64encode(uscita.getvalue()).decode()
    return svg[: trovato.start()] + trovato.group(1) + "webp;base64," + nuovo + svg[trovato.end():]


def main() -> None:
    svg = ORIGINALE.read_text(encoding="utf-8")
    svg = ritratto_in_webp(svg)

    # Ritratto: il primo <g clip-path="url(#_clip1)">…</g> (contiene un gruppo annidato)
    inizio = svg.index('<g clip-path="url(#_clip1)">')
    fine = svg.index("</g></g>", inizio) + len("</g></g>")
    svg = svg[:inizio] + '<g class="ritratto">' + svg[inizio:fine] + "</g>" + svg[fine:]

    # Lettere: coppie ombra + tracciato, dopo il rettangolo trasparente che fa da sfondo alla scritta
    sfondo = re.search(r'<rect x="0\.447"[^>]*/>', svg)
    pezzo = re.compile(r'(<use xlink:href="#_Image\d+"[^>]*/>)(<(?:path|rect)\b[^>]*/>)?')
    pos = sfondo.end()
    # le lettere stanno tra il rettangolo e la chiusura dei gruppi; l'ultima "e" ha il tracciato fuori dal gruppo interno
    coda = svg.index("<defs>")
    blocco = svg[pos:coda]
    blocco = blocco.replace("</g><path", "<path", 1)  # riporta il tracciato dell'ultima "e" accanto alla sua ombra
    lettere = [m.group(0) for m in pezzo.finditer(blocco)]
    attese = len(ANGOLO) + len(AMELIE)
    if len(lettere) != attese or not lettere[-1].count("<path"):
        sys.exit(f"Trovate {len(lettere)} lettere invece di {attese}: il logo originale è cambiato?")

    def gruppo(classe, nomi, pezzi):
        corpo = "".join(
            f'<g class="lettera" style="--i:{i}"><!-- {n} -->{p}</g>' for i, (n, p) in enumerate(zip(nomi, pezzi))
        )
        return f'<g class="{classe}">{corpo}</g>'

    scritta = (
        "<g>" + sfondo.group(0)
        + gruppo("angolo", ANGOLO, lettere[: len(ANGOLO)])
        + gruppo("amelie", AMELIE, lettere[len(ANGOLO):])
        + "</g>"
    )
    # ricompone: tutto fino al gruppo della scritta, la scritta riorganizzata, poi le <defs>
    inizio_scritta = svg.rindex("<g><g>", 0, sfondo.start())
    svg = svg[:inizio_scritta] + scritta + svg[coda:]

    # stile subito dopo il tag <svg>
    apertura = svg.index(">", svg.index("<svg")) + 1
    svg = svg[:apertura] + STILE + svg[apertura:]
    DESTINAZIONE.write_text(svg, encoding="utf-8")
    print(f"Scritto {DESTINAZIONE.name}: {DESTINAZIONE.stat().st_size / 1024:.0f} KB")


if __name__ == "__main__":
    main()
