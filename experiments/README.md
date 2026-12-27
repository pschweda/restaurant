# Benchmark-Protokoll und Simulationsplan

Zweck: Gewinne verschiedener Strategieversionen fair und reproduzierbar vergleichen. Referenz ist der Originalzustand von `mein_lieferant.py` auf Main vor der Dokumentationserweiterung (Blob `39d9521cab76a5e2bfc07389539e70550cf4d282`).

## Erster Baseline-Benchmark (20.12.2026)

Offizielle lokale Engine v0.2.0, Standard-Übungsmarkt, vier Teilnehmer; eigene Strategie als „Du“. Beide Läufe erfolgreich, ebenso drei Mock-Vertragstests. Kein Serverlauf.

| Tage | Seed | Lieferant | Gewinn € | Umsatz € | Sprit € | Lieferungen |
|---:|---:|---|---:|---:|---:|---:|
| 20 | 1 | SchlauBot | 1591,25 | 2096,10 | 504,85 | 605 |
| 20 | 1 | Du | 1387,40 | 1765,20 | 377,80 | 471 |
| 20 | 1 | GierBot | 1298,15 | 1595,50 | 297,35 | 488 |
| 20 | 1 | ZufallsBot | 570,69 | 763,94 | 193,25 | 172 |
| 100 | 3 | SchlauBot | 7882,20 | 10424,55 | 2542,35 | 3064 |
| 100 | 3 | GierBot | 6920,50 | 8495,05 | 1574,55 | 2606 |
| 100 | 3 | Du | 6882,50 | 8777,75 | 1895,25 | 2328 |
| 100 | 3 | ZufallsBot | 2748,86 | 3697,56 | 948,70 | 840 |

Markt-Servierquote in beiden CLI-Ausgaben gerundet 100 %. Eigener Gewinn pro Tag: 69,37 € bzw. 68,83 €. Platz 2 bzw. 3. Der stärkste lokale Bot liegt in beiden Läufen vorn. Die Laufzeit wurde nicht pro Lauf separat protokolliert. Zwei Einzelversuche erlauben noch keine robuste Schlussfolgerung über Strategiedifferenzen.

## Vorgeschlagene Testmatrix

| Stufe | Umfang | Zweck |
|---|---|---|
| Vertragstests | Vor jeder Änderung: unittest; zusätzliche Tests für FIFO, Fallbacks, Preis-/Positionsgrenzen | API- und Logikfehler verhindern |
| Smoke-Test | 20 Tage, Seed 1 | Schnelle Integrations- und Replay-Kontrolle |
| Entwicklung | 20 und 100 Tage, Seeds 1–10, gleicher Markt und vier Teilnehmer | Gepaarte Vergleiche von Baseline, Einzeländerungen und kombinierter Strategie |
| Robustheit | Alternative, selbst definierte lokale Marktparameter und Gegnerzusammensetzungen, separate Versuchsreihe | Überanpassung an Übungsstadt und Kurs-Bots feststellen |
| Abschlusstest | 100 Tage, bislang ungenutzte Seeds 101–110 und alternative, zuvor zurückgehaltene Märkte | Ehrlicher Holdout; erst nach Auswahl der Variante auswerten |
| Kursplattform | Wenige 20-Tage-Läufe nach lokalen Prüfungen (max. 10 Uploads/Tag/Gruppe) | Unbekannter Markt, echte Laufzeitgrenzen |
| Turnier | Offiziell 100 Tage mit neuen Zufallszahlen gegen andere Gruppen | Finale Wettbewerbsleistung |

Diese konkreten Seed-Bereiche und Teststufen sind Vorschläge, keine Kursvorgabe. Alternative Marktparameter können lokal über die dokumentierte CLI-Option `--geheim` mit **selbst erstellten** JSON-Testdaten geladen werden; keine Serverparameter anfordern oder voraussetzen. Bei anderer Teilnehmerzahl verändert sich auch die erwartete Nachfrage; nur innerhalb vergleichbarer Szenarien direkt paaren.

## Reproduktion

Befehle ab Repository-Wurzel:

```bash
python -m unittest discover -s tests -v
cd uebungspaket
python spiel_lokal.py ../lieferanten/mein_lieferant.py --tage 20 --seed 1 --kein-browser
python -m lieferspiel.lauf --submission ../lieferanten/mein_lieferant.py --name Du --tage 100 --seed 3
```

Für Messserien aus `uebungspaket/` einen Ordner `../artifacts/` anlegen und Ergebnisdateien eindeutig nach Version, Markt, Dauer und Seed benennen:

```bash
python -m lieferspiel.lauf --submission ../lieferanten/mein_lieferant.py --name Du --tage 100 --seed 3 --out ../artifacts/baseline-standard-100-seed3.json
```

Optional `--replay ../artifacts/baseline-standard-100-seed3-replay.json --replay-tage 1,50,100` ergänzen. Das Roh-Replay ist groß; Ergebnisdateien und Replays nicht committen. Lokale Laufzeit jeweils mit derselben Messmethode und Maschine ermitteln; End-to-end-Laufzeit beinhaltet Engine/ggf. Replay und ist nicht identisch mit der serverseitigen Methodenzeit.

## Zu erfassende Metriken

| Metrik | Interpretation |
|---|---|
| Kumulierter Gewinn über alle Tage (Umsatz − Sprit) und Gewinn/Tag | Primäres Entscheidungskriterium |
| Gepaarte Gewinndifferenz zum Vorgänger/Baseline | Mittelwert, Median, Spannweite, Streuung und Anteil verbesserter Seeds |
| Differenz zu SchlauBot sowie Platzierung | Einordnung im lokalen Wettbewerb |
| Tagesgewinn / frühe und späte Tage | Lernverlauf; zufällige Tagesnachfrage beachten |
| Umsatz, Sprit, abgeschlossene Aufträge, Gewinn/Auftrag | Treiber der Profitabilität; bei Null Aufträgen Quotient nicht definiert |
| Markt-Servierquote | Anteil vergebener Marktaufträge; **nicht** eigene Zuschlagsquote |
| Laufzeit, Fehler, ungültige Rückgaben | Technische Zuverlässigkeit und Zeitreserve |
| Eigene Gebotsquote, Zuschlagsquote, Leerfahrstrecke, mittlere ETA, Queue-Länge, Preisverteilung | Optionale zusätzliche Diagnostik; nur soweit mit erlaubten Callback-Daten oder separater lokaler Analyse zuverlässig messbar |

Standard-JSON enthält die erste Ergebnisreihe, die Tagesgewinne der Einreichung und Markt-Servierquote, aber keine vollständigen Gebots- und Queue-Historien. Dafür wären gesonderte lokale Tests/Instrumentierung erforderlich; nicht den offiziellen Motor oder die Abgaberegeln ändern.

## Protokollvorlage für neue Varianten

| Version/Commit | Änderung | Markt/Bots | Seed | Tage | Gewinn € | Umsatz € | Sprit € | Aufträge | Laufzeit s | Status/Notizen |
|---|---|---|---|---:|---:|---:|---:|---:|---:|---|
| | | | | | | | | | | |

Neben der Tabelle festhalten: Parameter, Hypothese, Ergebnisse pro Seed und aggregiert, Vergleich zur Referenz, beobachtete Trade-offs, Entscheidung (übernehmen/verwerfen/erneut testen) und nächste Änderung. Holdout-Ergebnisse separat kennzeichnen. Keine angeblichen Messwerte ergänzen, bevor die jeweilige Simulation tatsächlich gelaufen ist.


## Hybrid aus Statistik und Tracker (27.12.2026)

Ein Lieferant, fünf konfigurierbare Tracker-Gewichte. Statistische Kapazitäts-/Stillstandsregel, gewichtete Warteposition und Radius bleiben unverändert (10,5–30 %, 20 Minuten Restarbeit, 2 Minuten Stillstand). Tracker-Richtpreis = kleinster geschätzter Konkurrenzscore minus eigene ETA-Komponente und 0,10 € Puffer; Tracker-Komponente auf 1,50–5,00 € Marge begrenzt. Kein zufälliges Aussetzen und kein zusätzlicher Tracker-Auslastungsaufschlag. 0 % entspricht der statistischen Referenz; 100 % bedeutet Tracker-Preis mit unveränderter statistischer Positionierung und Radius, nicht den ursprünglichen Tracker.

**Gepaarter Entwicklungsbenchmark:** Standard-Übungsmarkt, vier Teilnehmer pro Lauf, frischer Lernzustand. Zwei feste Gegnerfelder: drei Kurs-Bots (`kurs`) bzw. gewichteter Radius, gewichteter Winstreak und statistischer Kapazitäts-/Stillstandslieferant (`stark`). Keine gleichzeitige Konkurrenz mehrerer Gewichtsvarianten. Alle Werte mittlerer kumulierter Gewinn in Euro.

| Tracker-Gewicht | 20 Tage Kurs, Seeds 1–5 | 20 Tage Stark, Seeds 1–5 | 100 Tage Kurs, Seeds 101–103 | 100 Tage Stark, Seeds 101–103 |
|---:|---:|---:|---:|---:|
| 0 % | 1.715,61 | 688,52 | 9.191,29 | 3.305,52 |
| 25 % | 1.830,30 | 832,32 | 9.705,12 | 4.059,38 |
| 50 % | 1.944,04 | 901,09 | 9.997,89 | 4.385,13 |
| 75 % | 1.906,32 | 1.067,82 | 10.145,21 | 5.449,44 |
| 100 % | 1.879,21 | 1.128,99 | 9.752,57 | 5.937,43 |

100 % gewinnt im starken Feld 5/5 Kurzläufe und 3/3 Langläufe. 75 % gewinnt alle Kurs-Langläufe; alle Kurs-Gewichte gewinnen dort 3/3. 75 % als Hybrid-Standard (erhält statistischen Anteil und beste Kurs-Langlaufleistung); 100 % ist die stärkste getestete Einstellung im starken Gegnerfeld. Nicht als allgemeines Optimum ausweisen: gleiche Übungsstadt, kleine Seed-Stichprobe, keine unbekannten Märkte oder Wettbewerber; die langen Seeds wurden zur Auswahl mit betrachtet und sind daher kein finaler Holdout.

Reproduktion ab Repository-Wurzel:

```bash
python scripts/benchmark_hybrid_tracker.py --tage 20 --seeds 1 2 3 4 5 --szenario kurs
python scripts/benchmark_hybrid_tracker.py --tage 20 --seeds 1 2 3 4 5 --szenario stark
python scripts/benchmark_hybrid_tracker.py --tage 100 --seeds 101 102 103 --szenario kurs
python scripts/benchmark_hybrid_tracker.py --tage 100 --seeds 101 102 103 --szenario stark
```
Mit `--gewichte 0.5 0.75 1` ist die Gewichtsauswahl frei einstellbar, mit `--workers 4` optional parallel.

## Reiner Tracker ohne statistische Preisverteilung (27.12.2026)

Ablation: `mein_lieferant_radius_gewichtet_tracker.py` übernimmt unverändert die Radius-/Nachfragepositionierung und Trackerparameter des Hybrids. Der Preis hängt ausschließlich von geschätztem besten Konkurrenzscore, eigener ETA, direkten Zusatzkosten und Margengrenzen ab. Ohne Gegnerinformationen gilt die begrenzte Tracker-Startmarge statt des Statistikpreises. Kein Preisquantil und keine Kapazitäts-/Stillstands-Zielquote. Der Tracker lernt weiterhin gegnerspezifische Margen aus beobachteten Zuschlägen.

Gepaarter Vergleich über 30 Tage, Seeds 104–106, vier Teilnehmer pro Lauf, gleiche Gegnerfelder wie oben. Mittelwerte kumulierter Gewinne und abgeschlossener Aufträge:

| Variante | Gewinn Kurs (€) | Aufträge Kurs | Gewinn Stark (€) | Aufträge Stark | Platz 1 Stark |
|---|---:|---:|---:|---:|---:|
| Feste Marge | 2.502,57 | 857,00 | 1.399,53 | 497,67 | 0/3 |
| Statistik Kapazität | 2.666,40 | 779,00 | 949,73 | 315,00 | 0/3 |
| Statistik Stillstand (0 % Tracker) | 2.655,62 | 782,67 | 978,58 | 322,33 | 0/3 |
| Hybrid (75 % Tracker) | 2.919,21 | 795,00 | 1.584,14 | 542,33 | 1/3 |
| Hybrid (100 % Tracker) | 2.915,46 | 863,67 | 1.689,93 | 695,00 | 3/3 |
| Reiner Tracker | 2.915,46 | 863,67 | 1.689,93 | 695,00 | 3/3 |

Alle Varianten gewannen 3/3 Kursläufe. Gewinne pro Seed (104/105/106): reiner Tracker Kurs 2963,68 / 2953,11 / 2829,59; Stark 1623,72 / 1822,67 / 1623,41. Hybrid 75 % Kurs 2823,14 / 2940,54 / 2993,96; Stark 1673,67 / 1514,03 / 1564,72. Reiner Tracker und Hybrid 100 % waren in allen sechs Läufen ergebnisgleich. Gegen starke Gegner +6,7 % Gewinn gegenüber Hybrid 75 %, bei 28,1 % mehr Aufträgen. Der Umsatz pro abgeschlossenen Auftrag sank dabei von ca. 3,65 auf 3,14 €: Die Mengen-/Margenwirkung spricht nicht dafür, pauschal höhere Gebote als Vorteil anzunehmen; aus aggregierten Umsätzen sind keine kausalen Aussagen über einzelne Gebotspreise möglich. Kein allgemeingültiger Gewinnernachweis, nur drei Seeds je festem Gegnerfeld.

```bash
python scripts/benchmark_hybrid_tracker.py --tage 30 --seeds 104 105 106 --gewichte 0 0.75 1 --rein --fest --kapazitaet --szenario kurs
python scripts/benchmark_hybrid_tracker.py --tage 30 --seeds 104 105 106 --gewichte 0 0.75 1 --rein --fest --kapazitaet --szenario stark
```

## Zwei unabhängige Hybrid-Ablationen: Zukunftsradius und dynamisches Trackergewicht (27.12.2026)

Referenz ist der Hybrid mit 75 % Tracker-Gewicht. Je Variante wird ausschließlich eine Regel verändert; alle übrigen Parameter und Lernmechanismen bleiben identisch.

- Zukunftsradius: `ZUKUNFTSPOSITION_AKTIV = True`, Radius 8; letzter FIFO-Zielort bei nichtleerer Queue, sonst aktuelle Position. Keine Preis- oder ETA-Änderung für dasselbe Gebot.
- Dynamisches Trackergewicht: `DYNAMISCHES_TRACKER_GEWICHT = True`, 90 % bis 2 Minuten seit letzter beobachteter Vergabe (frisch), linear auf 50 % ab 15 Minuten (alt). Ohne bekannte letzte Beobachtung: 50 %; ohne Gegnerinformationen greift weiterhin der Statistik-Fallback. Das Snapshot-Alter ist ein heuristischer Verlässlichkeitsindikator. Es misst keine tatsächliche Prognosegüte und berücksichtigt keine individuellen Unterschiede zwischen Gegnern.
- Beide Experimente sind per Schalter deaktivierbar und behalten dann die Referenzregel. Alle Parameter einschließlich der geerbten Hybridparameter sind einstellbar.

Gepaarter Test: vier Teilnehmer, jeweils ein Kandidat gegen dieselben drei Gegner wie in den vorigen Benchmarks; gleiche Nachfrage-Seeds und frische Instanzen. 30 Tage mit fünf neuen Seeds (301–305) und 100 Tage mit drei weiteren Seeds (401–403), beide Gegnerfelder. 48 Simulationen insgesamt. Mittlerer kumulierter Gewinn in Euro:

| Variante | Kurs 30 Tage | Stark 30 Tage | Kurs 100 Tage | Stark 100 Tage |
|---|---:|---:|---:|---:|
| Hybrid konstant 75 % | 2.925,13 | 1.623,19 | 9.963,74 | 5.465,02 |
| Zukunftsradius | 2.960,35 | 1.635,70 | 10.120,19 | 5.692,05 |
| Dynamisches Trackergewicht | 2.915,17 | 1.607,82 | 9.825,52 | 5.375,48 |

| Gegnerfeld und Laufzeit | Variante | Gewinn je Seed (in obiger Reihenfolge) | Ø Aufträge | Platz 1 |
|---|---|---|---:|---:|
| Kurs 30 | Referenz | 2844,50 / 2881,90 / 2995,48 / 2981,74 / 2922,01 | 806,40 | 5/5 |
| Kurs 30 | Zukunft | 2848,29 / 2855,01 / 3096,89 / 3000,86 / 3000,68 | 805,40 | 5/5 |
| Kurs 30 | Dynamisch | 2854,81 / 2904,14 / 2789,15 / 3091,72 / 2936,03 | 808,60 | 5/5 |
| Stark 30 | Referenz | 1644,08 / 1668,66 / 1554,67 / 1762,57 / 1485,97 | 551,80 | 1/5 |
| Stark 30 | Zukunft | 1681,65 / 1618,89 / 1605,65 / 1785,97 / 1486,33 | 548,40 | 1/5 |
| Stark 30 | Dynamisch | 1635,10 / 1620,59 / 1498,96 / 1669,60 / 1614,85 | 557,40 | 0/5 |
| Kurs 100 | Referenz | 10039,39 / 9777,31 / 10074,52 | 2756,00 | 3/3 |
| Kurs 100 | Zukunft | 10028,70 / 10063,46 / 10268,42 | 2735,33 | 3/3 |
| Kurs 100 | Dynamisch | 9873,84 / 9496,64 / 10106,08 | 2743,67 | 3/3 |
| Stark 100 | Referenz | 5466,24 / 5601,62 / 5327,20 | 1872,67 | 0/3 |
| Stark 100 | Zukunft | 5846,45 / 5831,23 / 5398,48 | 1923,67 | 0/3 |
| Stark 100 | Dynamisch | 5277,47 / 5574,92 / 5274,05 | 1865,67 | 0/3 |

Zukunftsradius in allen vier Gruppen mit höchstem Durchschnittsgewinn, gegenüber der Referenz in 13/16 gepaarten Läufen besser. Im 100-Tage-Test +1,57 % (Kurs) bzw. +4,15 % (stark). Dynamik mit den gewählten Altersgrenzen und Gewichten liegt in allen vier Gruppen knapp hinter der Referenz. Die Dynamik wurde nicht parameteroptimiert; daraus lässt sich kein genereller Nachteil dynamischer Gewichtung ableiten. Zukunftsradius bevorzugter nächster Kandidat, bisherige Referenz und dynamische Variante unverändert getrennt erhalten. Kein Nachweis eines optimalen Parametersatzes bzw. eines Sieges im echten Turnier; insbesondere gewinnen im starken 100-Tage-Feld alle drei Varianten 0/3. Kleine Stichprobe, keine Konfidenzintervalle.

Reproduktion (jeweils ab Repository-Wurzel):

```bash
python scripts/benchmark_hybrid_tracker.py --tage 30 --seeds 301 302 303 304 305 --gewichte 0.75 --zukunft --dynamisch --szenario kurs
python scripts/benchmark_hybrid_tracker.py --tage 30 --seeds 301 302 303 304 305 --gewichte 0.75 --zukunft --dynamisch --szenario stark
python scripts/benchmark_hybrid_tracker.py --tage 100 --seeds 401 402 403 --gewichte 0.75 --zukunft --dynamisch --szenario kurs
python scripts/benchmark_hybrid_tracker.py --tage 100 --seeds 401 402 403 --gewichte 0.75 --zukunft --dynamisch --szenario stark
```
