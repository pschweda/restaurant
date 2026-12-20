# Restaurant — Food Delivery: Location and Pricing

Python-Endprojekt der Universität Duisburg-Essen: Entwicklung eines lernenden Lieferanten für eine stochastische, kompetitive Lieferdienstsimulation.

## Ziel

**Maximiere den kumulierten Gewinn (Lieferumsatz minus Spritkosten)** über alle Simulationstage. Der Lieferant soll Nachfrage aus laufenden Bestellungen lernen, geeignete Wartepositionen wählen und profitable, konkurrenzfähige Gebote abgeben. Entscheidend ist die Leistung in unbekannten Märkten, nicht die Optimierung auf einen einzelnen lokalen Lauf.

## Schnellstart

Python 3.10+; keine Drittanbieter-Pakete erforderlich. Das offizielle Übungspaket befindet sich bereits in `uebungspaket/`. Alle Befehle ab Repository-Wurzel:

```bash
python -m unittest discover -s tests -v
cd uebungspaket
python spiel_lokal.py
python spiel_lokal.py ../mein_lieferant.py
python spiel_lokal.py ../mein_lieferant.py --tage 100 --seed 3
python spiel_lokal.py ../mein_lieferant.py --kein-browser
```

Der lokale Start simuliert standardmäßig 20 Tage gegen drei Kurs-Bots und erzeugt `uebungspaket/replay.html` mit Ergebnistabelle und animierter Stadt. `--kein-browser` unterdrückt nur das automatische Öffnen.

Für automatisierte, reproduzierbare Vergleiche ohne Replay-Erzeugung (aus `uebungspaket/`):

```bash
python -m lieferspiel.lauf --submission ../mein_lieferant.py --name Du --tage 100 --seed 3 --out ergebnis.json
```

Die JSON-Ausgabe enthält Gewinn, Umsatz, Sprit, Aufträge, Tagesgewinne und Markt-Servierquote. Lokale Ergebnisdateien nicht einchecken; für Serienläufe den ignorierten Ordner `artifacts/` verwenden.

## Dokumentation und Projektstruktur

| Pfad | Zweck |
|---|---|
| [docs/simulation.md](docs/simulation.md) | Spielregeln, Simulationsablauf, Datenschnittstelle, Architektur und Bewertung |
| [docs/strategy.md](docs/strategy.md) | Strategie, Entwicklungsreihenfolge, Hypothesen und Auswahlkriterien |
| [experiments/README.md](experiments/README.md) | Benchmark-Protokoll, Ausgangswerte und Versuchsplan |
| [mein_lieferant.py](mein_lieferant.py) | Unsere einzige Abgabedatei: Klasse `MeinLieferant` |
| [uebungspaket/README.md](uebungspaket/README.md) | Originalanleitung des Kurses |
| `uebungspaket/lieferspiel/` | Offizielle lokale Simulationsengine (unverändert lassen) |
| `tests/test_baseline.py` | Isolierte Vertragstests mit Mock-Schnittstelle, kein Ersatz für Simulationsläufe |

## Abgabe und Bewertung

Nur `mein_lieferant.py` hochladen. Klasse `MeinLieferant(Lieferant)` mit `preis_fuer`, `warteposition` und `auftrag_vergeben`; nur Python-Standardbibliothek und öffentliche Kursschnittstelle, kein Datei-/Netzwerkzugriff, keine Threads. Maximal 2 s je Methodenaufruf und 45 s insgesamt auf der Plattform.

[Kursplattform](https://bangouro.com/kurs/): 20 Tage gegen die drei Bots; höchstens 10 Uploads je Gruppe und Tag, nur ein laufender Versuch gleichzeitig. Finale: 100 Tage gegen andere Gruppen mit neuen Zufallszahlen. Zugangsdaten nicht in die Dokumentation, den Quellcode oder das Repository aufnehmen.

## Stand

- Die bestehende Referenzstrategie verwendet ETA-basierte Kosten plus 3 € Marge und wartet in der Stadtmitte. Sie sammelt Restaurant- und Stundenhäufigkeiten, verwendet diese jedoch noch nicht.
- Drei isolierte Tests und lokale Läufe über 20 und 100 Tage erfolgreich; Ergebnisse im [Benchmark-Protokoll](experiments/README.md). Noch keine bestätigte Server- oder Turnierleistung.
- Nächster Schritt: Nachfragebeobachtungen für die Warteposition nutzen und anschließend Preisberechnung verbessern.
- Präsentation laut bisheriger Projektdokumentation: 01.02.2027; Q&A: 14.12.2026. Abgabefrist für Code/Interview bislang nicht bestätigt.
