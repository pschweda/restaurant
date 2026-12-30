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
python spiel_lokal.py ../lieferanten/mein_lieferant.py
python spiel_lokal.py ../lieferanten/mein_lieferant.py --tage 100 --seed 3
python spiel_lokal.py ../lieferanten/mein_lieferant.py --kein-browser
```

Der lokale Start simuliert standardmäßig alle aktiven Strategien aus `lieferanten/` über 20 Tage gegen drei Kurs-Bots und erzeugt `uebungspaket/replay.html` mit Ergebnistabelle und animierter Stadt. `--kein-browser` unterdrückt nur das automatische Öffnen.

Für automatisierte, reproduzierbare Vergleiche ohne Replay-Erzeugung (aus `uebungspaket/`):

```bash
python -m lieferspiel.lauf --submission ../lieferanten/mein_lieferant.py --name Du --tage 100 --seed 3 --out ergebnis.json
```

Die JSON-Ausgabe enthält Gewinn, Umsatz, Sprit, Aufträge, Tagesgewinne und Markt-Servierquote. Lokale Ergebnisdateien nicht einchecken; für Serienläufe den ignorierten Ordner `artifacts/` verwenden.

## Automatischer Lieferantenordner

Alle eigenen Strategien liegen in `lieferanten/`. Bei einem Start ohne Dateipfade werden sämtliche direkt darin liegenden `.py`-Dateien alphabetisch geladen. Jede Datei muss ihre eigene Klasse `MeinLieferant` enthalten. Für die Kursabgabe wird der gemeinsame Nachfragebaustein per Export eingebettet. Neue Varianten einfach dort anlegen; keine Änderung an `spiel_lokal.py` nötig. Dateien mit führendem Unterstrich (z. B. `_archiv.py`) werden übersprungen; Unterordner und andere Dateitypen ebenfalls. Ein leerer Ordner führt zu einer verständlichen Fehlermeldung.

```bash
python spiel_lokal.py --tage 100 --seed 3
python spiel_lokal.py --tage 100 --seed 3 --bots=
```

## Mehrere eigene Lieferanten gezielt auswählen

Aus `uebungspaket/` können beliebig viele eigene Python-Dateien vor den Optionen stehen. Jede muss die Klasse `MeinLieferant` enthalten; sie wird separat geladen. Bei mehreren Dateien dienen die Dateinamen (ohne .py) als Anzeigenamen in Tabelle und Replay.

```bash
python spiel_lokal.py ../lieferanten/mein_lieferant.py ../lieferanten/mein_lieferant_radius.py --tage 100 --seed 3
```

Standardmäßig spielen zusätzlich die drei Kurs-Bots mit. Nur die beiden ausgewählten eigenen Lieferanten gegeneinander antreten lassen:

```bash
python spiel_lokal.py ../lieferanten/mein_lieferant.py ../lieferanten/mein_lieferant_radius.py --tage 100 --seed 3 --bots=
```

`--kein-browser` funktioniert weiterhin. `--out ergebnis.json` speichert die Resultate inklusive `gewinn_pro_tag_alle` bei mehreren Einreichungen. Durch die zusätzliche Konkurrenz verändert sich auch die Nachfrage (erwartete Bestellungen pro Lieferant); für isolierte Strategievergleiche weiterhin einzelne Läufe mit identischer Teilnehmerzahl, Markt und Seed verwenden.

Die Erweiterung ist nur für lokale Experimente. Auf der Kursplattform weiterhin je Upload eine einzelne Strategie-Datei einreichen.

## Gemeinsame Nachfrageprognose

Alle eigenen Lieferanten importieren `lieferanten/_nachfrage.py`. Jede Instanz speichert ihre eigene Historie und beobachtet alle Aufträge über `auftrag_vergeben()`, einschließlich nicht abgegebener und verfallener Gebote. Der Unterstrich verhindert, dass das Hilfsmodul als Lieferant geladen wird.

`self.nachfrage_prognose(lage)` liefert ein Dictionary `Stunde -> Restaurant -> erwartete Bestellungen je Stunde` für die zwölf Simulationsstunden. Alle vollständig beobachteten Stunden seit Tag 1 werden gleichgewichtet; auch Stunden ohne Nachfrage zählen im Nenner. Eine noch laufende Stunde wird ausgeschlossen. `None` bedeutet keine vollständigen Beobachtungsperioden, `0.0` bedeutet keine Bestellungen in beobachteten Perioden. Nur bisher beobachtete Restaurants werden bewertet. Die bisherigen drei Lieferanten bleiben in ihren Preis-, Radius- und Warteentscheidungen unverändert; die beiden dynamischen Varianten nutzen die Prognose zur Wahl der Warteposition.

### Export zur Kursplattform

Die Plattform erlaubt nur eine Python-Datei. Deshalb vor dem Upload vom Repository-Stamm aus ausführen:

```bash
python scripts/export_lieferant.py lieferanten/mein_lieferant.py
```

Die eigenständige Datei unter `artifacts/abgabe/mein_lieferant.py` enthält die gemeinsame Klasse direkt und benötigt keinen lokalen Modulimport. Bereits eigenständige Strategien ohne Hilfsmodul werden unverändert kopiert. Nur diese exportierte Datei hochladen. Das Exportscript ist ein separates lokales Werkzeug, nicht Teil der Abgabe.

## Feste Baseline und Winstreak-Experiment

Die ursprüngliche feste Preisstrategie liegt in `lieferanten/mein_lieferant.py`: ETA-basierte Fahrtkosten plus 3 € Marge, Rückkehr zur Stadtmitte. Die bisherige Gebotserfassung bleibt zur vergleichbaren Statistik bestehen, die Winstreak-Logik wurde daraus vollständig entfernt.

`lieferanten/mein_lieferant_winstreak.py` enthält den historischen dynamischen Versuch als eigenständige Strategie: ab drei Siegen in Folge +5 % Marge pro Gebot, ab einem Verlust −5 %. Die gespeicherte Marge fließt tatsächlich in den Preis ein. Die bekannte Schwäche (starker Margenverfall) bleibt bewusst unverändert, damit das Experiment reproduzierbar ist. Alle aktiven eigenen Strategien nehmen standardmäßig am lokalen Lauf teil. Für isolierte Vergleiche einzelne Dateipfade auswählen.

## Dynamische Radius-Standortoptimierung

Zwei neue Lieferanten vergleichen dieselbe Wartepositionsoptimierung mit und ohne Distanzgewicht:

- `mein_lieferant_radius_dynamisch.py`: `DISTANCE_WEIGHT = 0.0`, Summe der prognostizierten Bestellungen im Radius.
- `mein_lieferant_radius_gewichtet.py`: `DISTANCE_WEIGHT = 0.2`, Beitrag je Restaurant = erwartete Bestellungen / (1 + 0.2 × Manhattan-Distanz).

Beide verwenden `GEBOTSRADIUS = 8`, `FORECAST_MINUTES = 60` und die unveränderte Preisformel des alten Radius-Lieferanten. `_standortoptimierung.py` bewertet alle 400 Zellen, schätzt die Nachfrage anteilig über Stundengrenzen hinweg und begrenzt das Fenster auf das Tagesende. Unbekannte Stunden tragen kein Signal bei. Ohne positive Prognose wird die Stadtmitte gewählt; bei gleichem Score die nächstgelegene Position. Die Warteposition wird bei Tagesbeginn und nach der letzten Lieferung neu berechnet, nicht während einer laufenden Wartephase. Fahrtkosten und Anfahrtszeit gehen noch nicht in den Score ein.

Die bestehende Exportfunktion bindet auch die Standortoptimierung automatisch in die Einzeldatei ein. Für isolierte Vergleiche die Varianten jeweils einzeln gegen dieselben Kurs-Bots mit demselben Seed starten.

Erster lokaler Vergleich (100 Tage, Seed 3, je ein eigener Lieferant gegen drei Kurs-Bots): alte Radiusstrategie 5.593,35 €, dynamisch ungewichtet 7.173,50 €, dynamisch gewichtet 8.614,25 € kumulierter Gewinn. Ein einzelner Seed belegt noch keine Übertragbarkeit auf andere Märkte.

## Gewichteter Radius mit Winstreak (Experiment)

`mein_lieferant_radius_gewichtet_winstreak.py` kombiniert die bisherige gewichtete Standortoptimierung (Radius 8, Prognose 60 Minuten, Distanzgewicht 0.2) mit der symmetrischen 2:2-Winstreak-Regel. Startmarge 3 €, ab zwei Siegen in Folge +5 % vor jedem weiteren Gebot, ab zwei Verlusten in Folge −5 % vor jedem weiteren Gebot. Beide Schwellen sind separat als `WINSTREAK_MIN` und `LOSESTREAK_MIN` konfigurierbar. Nicht abgegebene Gebote ändern weder die Serien noch die Marge; sie fließen weiterhin in die Nachfragehistorie ein. Die Marge bleibt über alle Tage erhalten. Bewusst ohne Unter-/Obergrenze und mit unveränderten Multiplikatoren (1,05 bzw. 0,95), um den Effekt der Schwellen isoliert zu prüfen; der feste gewichtete Radius bleibt unverändert als Kontrollstrategie erhalten.

Historischer lokaler Vergleich der alten 3:1-Regel über je 100 Tage gegen die drei Kurs-Bots:

| Seed | Gewichteter Radius (fest) | Gewichteter Radius (Winstreak) | Marge Winstreak am Tag 100 |
|---|---:|---:|---:|
| 3 | 8.614,25 € | 1.787,85 € | 0,165 € |
| 7 | 8.429,15 € | 2.276,73 € | 1,622 € |
| 11 | 8.578,75 € | 3.724,85 € | 0,818 € |

Die historische Anpassung erhöht die Zahl gewonnener Aufträge, senkt jedoch in allen drei Läufen den Gewinn deutlich. Die feste Marge diente daher als Referenz für die neue 2:2-Regel.

### Statistische Preisexperimente

Alle fünf verwenden dieselbe gewichtete Warteposition (Radius 8, Prognose 60 Minuten, Distanzgewicht 0.2) und dieselbe Marktpreisstatistik in `_statistikpreis.py`. Sie lernen je Lieferdistanzgruppe (1–2, 3–4, 5–6, 7–8 Zellen) den Mittelwert und die Stichprobenvarianz fremder Zuschlagspreise über alle Tage, auch bei Nichtgeboten. Eigene Zuschläge und Verfälle bleiben ausgeschlossen. Bei weniger als zehn Beobachtungen je Gruppe gilt für die statistische Preiskomponente die ursprüngliche ETA-basierte Preisformel; die direkten zusätzlichen FIFO-Fahrkosten sind die Preisuntergrenze.

| Datei | Gebotsregel |
| --- | --- |
| `mein_lieferant_radius_gewichtet_erwartung.py` | Erwartungswert |
| `mein_lieferant_radius_gewichtet_erwartung_abschlag.py` | Erwartungswert abzüglich konfigurierbarer 10 % |
| `mein_lieferant_radius_gewichtet_erwartung_kapazitaet.py` | Normalverteilungsquantil: konfigurierbare Zielquote sinkt linear mit der Restarbeit; per `KAPAZITAET_ANPASSEN = False` deaktivierbar |
| `mein_lieferant_radius_gewichtet_erwartung_kapazitaet_leerlauf.py` | Zielquote bleibt bei 10,5 % ab 20 Minuten Restarbeit, steigt linear auf 26,1 % bei null Restarbeit und weiter bis 30 % nach 5 Minuten Stillstand am Warteort. Vier Parameter frei einstellbar. Wartefahrten zählen nicht als Stillstand. |
| `mein_lieferant_radius_gewichtet_erwartung_kapazitaet_leerlauf_tracker.py` | Mischt den statistischen Preis mit dem ETA-bereinigten Konkurrenzpreis des Trackers. `TRACKER_GEWICHT` von 0 bis 1, Tracker-Lernrate, Startmarge, Margengrenzen und Preisabstand einstellbar. Kein Zufallsfilter und keine zusätzliche Tracker-Wartefahrt. |

Die Verteilung fremder Zuschlagspreise ist nur eine Näherung für die eigene Zuschlagschance: gegnerische ETA, verlorene Gebote und Zahlungsbereitschaft bleiben unbekannt. Die Zielquoten sind keine garantierten oder kalibrierten Gewinnwahrscheinlichkeiten. Bei Varianz null wird der Erwartungswert verwendet. Es gibt keine Winstreak-Margenanpassung und kein hartes Auftragslimit. Alle fünf Varianten sind einzeln exportierbar mit `scripts/export_lieferant.py`.

### Zwei getrennte Hybrid-Experimente

Die folgenden Lieferanten erben die Parameter und Preisregel des bisherigen Hybrids; jeweils nur ein Baustein ändert sich. Die bisherige Hybridvariante bleibt Referenz.

| Datei | Änderung | Neue Parameter |
| --- | --- | --- |
| `mein_lieferant_radius_gewichtet_erwartung_kapazitaet_leerlauf_tracker_zukunft.py` | Bei laufenden/eingereihten Lieferungen wird der Radius ab dem letzten FIFO-Lieferziel gemessen. Ohne Queue gilt die aktuelle Position. ETA, Kosten, Nachfragepositionierung und konstantes Trackergewicht bleiben gleich. | `ZUKUNFTSPOSITION_AKTIV = True`, `GEBOTSRADIUS = 8` |
| `mein_lieferant_radius_gewichtet_erwartung_kapazitaet_leerlauf_tracker_dynamisch.py` | Trackergewicht abhängig vom Alter des letzten öffentlichen Positions-Snapshots: 90 % bis 2 Minuten, linear fallend auf 50 % ab 15 Minuten. Ohne vorherige Beobachtung gilt das niedrige Gewicht; ohne Gegnerinformationen bleibt der Statistik-Fallback. | `DYNAMISCHES_TRACKER_GEWICHT = True`, `TRACKER_GEWICHT_FRISCH = 0.90`, `TRACKER_GEWICHT_ALT = 0.50`, `TRACKER_FRISCH_MINUTEN = 2`, `TRACKER_ALT_MINUTEN = 15` |

Bei deaktiviertem Experiment gilt jeweils die ursprüngliche Hybridregel. Alle übrigen Hybridparameter sind weiterhin als Klassenattribute einstellbar. Das Alter des Snapshots ist eine einfache Näherung für die Verlässlichkeit, keine kalibrierte Fehlerwahrscheinlichkeit. Beide Varianten sind über `scripts/export_lieferant.py` einzeln als eigenständige Kurs-Abgabedatei exportierbar; Ergebnisse und Befehle im [Benchmark-Protokoll](experiments/README.md).

### Reiner Tracker ohne statistische Preisverteilung

`mein_lieferant_radius_gewichtet_tracker.py` behält Radius 8, Nachfrageprognose 60 Minuten und Distanzgewicht 0.2 bei. Er verwendet ausschließlich den ETA-bereinigten Konkurrenzscore des Trackers, direkte FIFO-Fahrtkosten und die einstellbaren Margengrenzen. Ohne Konkurrenzinformation gilt die Startmarge. Keine Marktpreisverteilung, Zielquote, Stillstandsregel, Zufallsentscheidung oder Winstreak-Preisanpassung. Die Nachfragehistorie und die gegnerspezifisch gelernte Marge bleiben erhalten.

Die Variante ist bei verfügbarer Konkurrenzinformation preisgleich zum Hybrid mit `TRACKER_GEWICHT = 1.0` (bei identischen Parametern), benötigt aber keine statistische Preislogik mehr. Der bestehende gewichtete Radius mit fester Marge bleibt eine weitere Kontrollgruppe. Ergebnisse: [Benchmark-Protokoll](experiments/README.md).

Export als einzelne Abgabedatei:

```bash
python scripts/export_lieferant.py lieferanten/mein_lieferant_radius_gewichtet_tracker.py
```

### Reiner Tracker mit Zukunftsradius

`mein_lieferant_radius_gewichtet_tracker_zukunft.py` kombiniert den reinen Tracker mit der FIFO-Radiusregel des Zukunfts-Hybrids. Nur die Gebotszulassung ändert sich: Bei einer nichtleeren Queue zählt das letzte Lieferziel als Bezugspunkt, sonst die aktuelle Position. Preis, direkte FIFO-Fahrtkosten, ETA, Nachfrageprognose und Warteposition bleiben unverändert. `ZUKUNFTSPOSITION_AKTIV = False` stellt die ursprüngliche Radiusregel wieder her. Alle geerbten Parameter (Radius, Prognosehorizont, Distanzgewicht, Lernrate, Startmarge, Margengrenzen und Preisabstand) bleiben einstellbar. Es gibt keine statistische Preisverteilung.

Export:

```bash
python scripts/export_lieferant.py lieferanten/mein_lieferant_radius_gewichtet_tracker_zukunft.py
```

Der [Benchmark](experiments/README.md) vergleicht beide reinen Tracker und beide Hybrid-Referenzen mit festen Gegnerfeldern sowie direkt gegeneinander.

### Eigenständige, kommentierte Abgabedatei des reinen Zukunfts-Trackers

`mein_lieferant_radius_gewichtet_tracker_zukunft_standalone.py` enthält dieselbe Strategie vollständig in einer einzigen Datei, mit ausführlichen deutschen Kommentaren und sämtlichen Strategieparametern am Anfang der Klasse `MeinLieferant`. Die Abschnitte gliedern sich in (1) Gebots-/Callback-Logik, (2) Nachfragehistorie, (3) Standortoptimierung und (4) Konkurrenztracker. Nicht verwendete Preis-, Zufalls- und Auslastungsfunktionen des ursprünglichen Trackers sind nicht enthalten; die Diagnosezähler bleiben erhalten.

Die Datei benötigt keine anderen Lieferanten oder lokalen Hilfsmodule, keine Zusatzpakete und keinen Export. Nur das offizielle `lieferspiel`-Paket und Python-Standardbibliothek werden importiert. Für die Abgabe die Datei direkt verwenden (bei Bedarf in `mein_lieferant.py` umbenennen). Der ursprüngliche modulare Lieferant bleibt zum Weiterentwickeln unverändert erhalten. Der Standard-Loader ohne lokale Importfreigabe und die Ergebnisgleichheit sind automatisiert geprüft. Vergleiche siehe [Benchmark-Protokoll](experiments/README.md).

### Distanzabhängige Tracker-Margen (Marktmodell / Individualmodell)

Zwei getrennte Varianten des reinen Zukunfts-Trackers: `mein_lieferant_radius_gewichtet_tracker_zukunft_markt.py` und `mein_lieferant_radius_gewichtet_tracker_zukunft_individual.py`. Beide lassen Standort, Zukunftsradius, ETA, Spritkosten und eigene Margengrenzen unverändert.

Aus fremden Zuschlägen lernen sie die beobachtete Marge (Preis minus geschätzte FIFO-Zusatzfahrtkosten) und deren lineare Abhängigkeit von der geschätzten Zusatzdistanz. Online-Regression mit zentrierten Momenten je Gegner und Beschäftigungszustand; keine Speicherung einzelner Aufträge. Die Marktsteigung ist die gemeinsame Innerhalb-Gruppen-Steigung (Summe Kovarianz-Zähler / Summe Varianz-Zähler), nicht die Steigung über gemischte Preisniveaus. Im Individualmodell wird die gegnerspezifische Steigung über beide Zustände zum Marktwert geschrumpft: Gewicht `n/(n+POOLING_K)`. Die bisherige EWMA-Marge wird um `Steigung * (Zusatzdistanz - EWMA-Distanzanker)` korrigiert; bei fehlender Fremdmarge, zu wenig Variation oder deaktiviertem Modell gilt die jeweilige bisherige Schätzung bzw. der Markt-Fallback.

Alle Parameter sind in beiden Lieferantendateien einstellbar (bei Konstruktion übernehmen): `DISTANZMODELL_AKTIV`, `INDIVIDUALMODELL`, `DISTANZ_MIN_BEOBACHTUNGEN=20`, `DISTANZ_MIN_VAR=4.0`, `DISTANZ_STEIGUNG_MIN=-0.30`, `DISTANZ_STEIGUNG_MAX=0.30`, `POOLING_K=50.0` sowie alle bisherigen Standort- und Preisparameter. Kein zusätzliches Quantil und keine statistische Risikoadjustierung. Der Abgabe-Export bindet beide Varianten mit dem gemeinsamen Distanzmodul und der eigenständigen Zukunfts-Tracker-Basis in eine Python-Datei ein. Ergebnisse im [Benchmark-Protokoll](experiments/README.md).

## Kapazitätslimit für gewichtete Radiusstrategien

Vier Varianten bilden einen kontrollierten Vergleich von fester/dynamischer Marge und freier/begrenzter Auftragsannahme:

| Variante | Winstreak | Kapazitätslimit |
|---|---|---|
| `mein_lieferant_radius_gewichtet.py` | Nein | Nein |
| `mein_lieferant_radius_gewichtet_winstreak.py` | Ja | Nein |
| `mein_lieferant_radius_gewichtet_kapazitaet.py` | Nein | 1 |
| `mein_lieferant_radius_gewichtet_winstreak_kapazitaet.py` | Ja | 1 |

Die zwei neuen Strategien prüfen `len(lage.queue) >= MAX_ORDERS` vor jedem Gebot. Die Warteschlange enthält auch den aktiven Auftrag. Bei `MAX_ORDERS = 1` wird während einer Lieferung nicht geboten; während einer Wartefahrt darf weiterhin geboten werden. Ausgelassene Bestellungen bleiben Teil der Nachfragehistorie, ohne die Marge oder Serien zu ändern. Radius 8, Prognose 60 Minuten, Distanzgewicht 0.2 und jeweilige Preislogik bleiben identisch zur Referenz. Die beiden gewichteten Winstreak-Varianten verwenden jetzt dieselbe 2:2-Regel; die Varianten mit fester Marge und der ursprüngliche Winstreak-Lieferant bleiben unverändert. `MAX_ORDERS` lässt sich für spätere Kapazitätsversuche erhöhen.

Historischer isolierter Vergleich der 3:1-Regel (je 100 Tage gegen drei Kurs-Bots, Gewinn in Euro):

| Seed | Fest | Winstreak | Fest + Limit 1 | Winstreak + Limit 1 |
|---|---:|---:|---:|---:|
| 3 | 8.614,25 | 1.787,85 | 7.074,95 | 7.721,96 |
| 7 | 8.429,15 | 2.276,73 | 6.853,75 | 7.406,64 |
| 11 | 8.578,75 | 3.724,85 | 7.076,65 | 7.727,30 |

Die Winstreak-Endmargen mit Limit liegen bei 4,78 / 4,56 / 4,52 € statt 0,16 / 1,62 / 0,82 €. Die Kapazitätsgrenze verbessert die dynamische Preisstrategie in allen drei Läufen, aber die feste Marge ohne Kapazitätslimit bleibt die ertragreichste Variante. Endmargen allein beweisen keine langfristige Stabilität.

Aktuelle symmetrische 2:2-Regel (gleiche Seeds, 100 Tage, gleiche drei Kurs-Bots):

| Seed | Fest | Winstreak 2:2 | Fest + Limit 1 | Winstreak 2:2 + Limit 1 |
|---|---:|---:|---:|---:|
| 3 | 8.614,25 | 9.256,70 | 7.074,95 | 7.728,31 |
| 7 | 8.429,15 | 8.910,66 | 6.853,75 | 7.627,43 |
| 11 | 8.578,75 | 9.264,71 | 7.076,65 | 7.708,32 |

Die 2:2-Regel ohne Limit erreicht in allen drei Läufen Platz 1; der durchschnittliche Gewinn liegt rund 7,1 % über der festen Referenz. Die Endmargen betragen 3,87 / 4,63 / 4,25 € (ohne Limit) bzw. 6,25 / 5,18 / 4,89 € (mit Limit). Die Ergebnisse sind lokale Stichproben, keine Garantie für unbekannte Märkte.

## Temporäre Radius-Teststrategie

`mein_lieferant_radius.py` ist eine separate Experimentdatei (ebenfalls Klasse `MeinLieferant`). Die ursprüngliche Preisformel `0.05 * ETA + 3.0` bleibt unverändert. Ein Gebot wird ausschließlich abgegeben, wenn die Manhattan-Distanz von der **aktuellen Position** zum Restaurant höchstens `GEBOTSRADIUS` (Startwert: 8 Zellen) beträgt. Der Radius bezieht sich nicht auf das Lieferziel, die ETA oder das Ende der Warteschlange. Die Manhattan-Distanz wird direkt mit Python berechnet (`abs(x_lieferant - x_restaurant) + abs(y_lieferant - y_restaurant)`), ohne Import einer zusätzlichen Hilfsfunktion oder Änderungen am Kurspaket.

`WARTE_IM_ZENTRUM = True` behält zunächst die bisherige Warteposition bei, um den Radius isoliert zu testen. Mit `False` bleibt der Lieferant nach seiner letzten Lieferung an seiner aktuellen Position. Bei zu kleinem Radius kann er in einem Gebiet ohne nahe Restaurants dauerhaft ohne Gebote bleiben.

Aus `uebungspaket/` mit gleichem Seed vergleichen:

```bash
python spiel_lokal.py ../lieferanten/mein_lieferant.py --tage 100 --seed 3
python spiel_lokal.py ../lieferanten/mein_lieferant_radius.py --tage 100 --seed 3
```

Variiere anschließend `GEBOTSRADIUS` (z. B. 4, 6, 8, 10) und teste die Warteoption separat. Nur tatsächlich abgegebene Gebote beeinflussen die eigenen Gewinn-/Verlustserien; die Preisformel nutzt diese Serien nicht. Die bisherige Strategie bleibt unverändert; beide Dateien wurden lediglich in den Lieferantenordner verschoben.

## Dokumentation und Projektstruktur

| Pfad | Zweck |
|---|---|
| [docs/simulation.md](docs/simulation.md) | Spielregeln, Simulationsablauf, Datenschnittstelle, Architektur und Bewertung |
| [docs/strategy.md](docs/strategy.md) | Strategie, Entwicklungsreihenfolge, Hypothesen und Auswahlkriterien |
| [experiments/README.md](experiments/README.md) | Benchmark-Protokoll, Ausgangswerte und Versuchsplan |
| [lieferanten/mein_lieferant.py](lieferanten/mein_lieferant.py) | Bisherige Hauptstrategie: Klasse `MeinLieferant` |
| [lieferanten/mein_lieferant_winstreak.py](lieferanten/mein_lieferant_winstreak.py) | Historischer Winstreak-Versuch mit dynamischer Marge |
| [lieferanten/mein_lieferant_radius.py](lieferanten/mein_lieferant_radius.py) | Temporäre Radius-Testvariante, nicht die endgültige Abgabe |
| [lieferanten/mein_lieferant_radius_dynamisch.py](lieferanten/mein_lieferant_radius_dynamisch.py) | Dynamische Warteposition ohne Distanzgewicht |
| [lieferanten/mein_lieferant_radius_gewichtet.py](lieferanten/mein_lieferant_radius_gewichtet.py) | Dynamische Warteposition mit Distanzgewicht |
| [lieferanten/mein_lieferant_radius_gewichtet_winstreak.py](lieferanten/mein_lieferant_radius_gewichtet_winstreak.py) | Gewichtete Warteposition mit 2:2-Winstreak |
| [lieferanten/mein_lieferant_radius_gewichtet_kapazitaet.py](lieferanten/mein_lieferant_radius_gewichtet_kapazitaet.py) | Gewichtete Warteposition, feste Marge, maximal ein offener Auftrag |
| [lieferanten/mein_lieferant_radius_gewichtet_winstreak_kapazitaet.py](lieferanten/mein_lieferant_radius_gewichtet_winstreak_kapazitaet.py) | Gewichtete Warteposition, 2:2-Winstreak, maximal ein offener Auftrag |
| [lieferanten/_standortoptimierung.py](lieferanten/_standortoptimierung.py) | Gemeinsame Standortbewertung |
| [lieferanten/_nachfrage.py](lieferanten/_nachfrage.py) | Gemeinsame stündliche Nachfragehistorie und Prognose |
| [scripts/export_lieferant.py](scripts/export_lieferant.py) | Eigenständige Abgabedatei aus einer lokalen Strategie erzeugen |
| [uebungspaket/README.md](uebungspaket/README.md) | Originalanleitung des Kurses |
| `uebungspaket/lieferspiel/` | Offizieller Simulationskern; lokale Erweiterung nur in der CLI und Replay-Anzeige |
| `tests/test_baseline.py` | Isolierte Vertragstests mit Mock-Schnittstelle, kein Ersatz für Simulationsläufe |

## Abgabe und Bewertung

Nur die mit dem Exportscript erzeugte einzelne Strategie-Datei aus `artifacts/abgabe/` hochladen, nicht den Ordner oder Simulator. Klasse `MeinLieferant(Lieferant)` mit `preis_fuer`, `warteposition` und `auftrag_vergeben`; nur Python-Standardbibliothek und öffentliche Kursschnittstelle, kein Datei-/Netzwerkzugriff, keine Threads. Maximal 2 s je Methodenaufruf und 45 s insgesamt auf der Plattform.

[Kursplattform](https://bangouro.com/kurs/): 20 Tage gegen die drei Bots; höchstens 10 Uploads je Gruppe und Tag, nur ein laufender Versuch gleichzeitig. Finale: 100 Tage gegen andere Gruppen mit neuen Zufallszahlen. Zugangsdaten nicht in die Dokumentation, den Quellcode oder das Repository aufnehmen.

## Stand

- Die bestehende Referenzstrategie verwendet ETA-basierte Kosten plus 3 € Marge und wartet in der Stadtmitte. Sie sammelt Restaurant- und Stundenhäufigkeiten, verwendet diese jedoch noch nicht.
- Drei isolierte Tests und lokale Läufe über 20 und 100 Tage erfolgreich; Ergebnisse im [Benchmark-Protokoll](experiments/README.md). Noch keine bestätigte Server- oder Turnierleistung.
- Nächster Schritt: Dynamische Wartepositionen benchmarken, Anfahrtskosten berücksichtigen und anschließend Preisberechnung verbessern.
- Präsentation laut bisheriger Projektdokumentation: 01.02.2027; Q&A: 14.12.2026. Abgabefrist für Code/Interview bislang nicht bestätigt.
