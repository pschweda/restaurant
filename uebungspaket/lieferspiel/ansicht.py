"""Schreibt einen Lauf als einzelne HTML-Datei zum Ansehen im Browser.

Die Datei braucht weder Server noch Internet: Daten und Anzeige stecken
beide darin. Das Anzeige-Skript ist dasselbe wie auf der Kursplattform.
"""

from __future__ import annotations

import html
import json
import os

_HIER = os.path.dirname(os.path.abspath(__file__))
# Im Uebungspaket liegt replay.js neben diesem Modul; im Projektordner ist
# die Fassung der Plattform die einzige Quelle.
_SKRIPT_ORTE = [
    os.path.join(_HIER, "replay.js"),
    os.path.join(os.path.dirname(_HIER), "plattform", "app", "static", "replay.js"),
]

_STIL = """
:root { --tinte:#1f2430; --gedimmt:#6b7280; --linie:#e5e7eb; --akzent:#2563eb; }
* { box-sizing: border-box; }
body { margin:0; font-family:system-ui,-apple-system,"Segoe UI",Roboto,sans-serif;
       color:var(--tinte); background:#f7f8fa; line-height:1.55; }
main { max-width:56rem; margin:0 auto; padding:1.5rem 1rem 3rem; }
h1 { font-size:1.5rem; margin:0 0 0.3rem; }
h2 { font-size:1.15rem; margin:1.8rem 0 0.6rem; }
.gedimmt { color:var(--gedimmt); }
table { width:100%; border-collapse:collapse; background:#fff;
        border:1px solid var(--linie); border-radius:10px; overflow:hidden; }
th, td { text-align:left; padding:0.5rem 0.75rem; border-bottom:1px solid var(--linie); }
thead th { background:#f1f3f6; font-weight:600; font-size:0.85rem; }
tbody tr:last-child td { border-bottom:none; }
.zahl { text-align:right; font-variant-numeric:tabular-nums; }
tr.ich td { background:#eff6ff; font-weight:600; }
#feld { background:#fff; border:1px solid var(--linie); border-radius:10px; max-width:100%; }
.replay-steuerung { display:flex; align-items:center; gap:0.8rem; flex-wrap:wrap; margin:0 0 0.8rem; }
.replay-steuerung input[type="range"] { flex:1; min-width:10rem; }
button { background:var(--akzent); color:#fff; border:none; border-radius:8px;
         padding:0.5rem 1rem; font-size:0.95rem; cursor:pointer; }
.legende { display:flex; gap:1rem; flex-wrap:wrap; margin-top:0.5rem; font-size:0.9rem; }
.legende .punkt { display:inline-block; width:0.7rem; height:0.7rem; border-radius:50%;
                  margin-right:0.3rem; }
"""


def _anzeige_skript() -> str:
    for pfad in _SKRIPT_ORTE:
        if os.path.isfile(pfad):
            with open(pfad, encoding="utf-8") as datei:
                return datei.read()
    raise FileNotFoundError(
        "replay.js fehlt (erwartet neben lieferspiel/ansicht.py)")


def _als_skriptdaten(daten) -> str:
    # "</" darf in einem <script>-Block nicht roh vorkommen.
    return json.dumps(daten, ensure_ascii=False,
                      separators=(",", ":")).replace("</", "<\\/")


def schreibe_html(pfad: str, replay: dict, ergebnis: dict) -> None:
    """Schreibt Ergebnistabelle und Replay nach ``pfad``."""
    zeilen = []
    for zeile in sorted(ergebnis["lieferanten"], key=lambda z: z["gewinn"],
                        reverse=True):
        klasse = ' class="ich"' if zeile.get("ist_einreichung") else ""
        stern = " ★" if zeile.get("ist_einreichung") else ""
        zeilen.append(
            f"<tr{klasse}><td>{html.escape(zeile['name'])}{stern}</td>"
            f'<td class="zahl">{zeile["gewinn"]:.2f} €</td>'
            f'<td class="zahl">{zeile["umsatz"]:.2f} €</td>'
            f'<td class="zahl">{zeile["sprit"]:.2f} €</td>'
            f'<td class="zahl">{zeile["auftraege"]}</td></tr>')

    seite = f"""<!doctype html>
<html lang="de">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Lieferspiel · Replay</title>
<style>{_STIL}</style>
</head>
<body>
<main>
<h1>🛵 Lieferspiel · dein Lauf</h1>
<p class="gedimmt">{ergebnis['tage']} Tage, Seed {ergebnis['seed']},
   Servierquote des Marktes {ergebnis['servierquote'] * 100:.0f} %</p>

<table>
  <thead><tr><th>Lieferant</th><th class="zahl">Gewinn</th><th class="zahl">Umsatz</th>
  <th class="zahl">Sprit</th><th class="zahl">Aufträge</th></tr></thead>
  <tbody>
  {''.join(zeilen)}
  </tbody>
</table>

<h2>Replay</h2>
<div class="replay-steuerung">
  <label>Tag <select id="tag-wahl"></select></label>
  <button id="abspielen">▶</button>
  <label>Tempo
    <select id="tempo">
      <option value="2">1×</option>
      <option value="10" selected>5×</option>
      <option value="40">20×</option>
    </select>
  </label>
  <input type="range" id="minute" min="0" max="720" value="0" step="1">
  <span id="zeit" class="gedimmt">Minute 0</span>
</div>
<canvas id="feld" width="640" height="640"></canvas>
<div id="legende" class="legende"></div>
<p class="gedimmt">Gelbe Quadrate sind Restaurants. Bei jeder Bestellung blitzt
   eine Linie vom Restaurant zum Ziel auf: grün, wenn sie vergeben wurde, grau,
   wenn sie verfallen ist.</p>
</main>
<script>window.REPLAY_DATEN = {_als_skriptdaten(replay)};</script>
<script>
{_anzeige_skript()}
</script>
</body>
</html>
"""
    with open(pfad, "w", encoding="utf-8") as datei:
        datei.write(seite)
