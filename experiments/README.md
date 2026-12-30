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

## Reiner Tracker mit FIFO-Zukunftsradius (30.12.2026)

Ein weiterer, unabhängiger Lieferant: `mein_lieferant_radius_gewichtet_tracker_zukunft.py`. Er erbt den reinen Tracker und ändert ausschließlich den Bezugspunkt des Gebotsradius: letztes Lieferziel bei Queue, sonst aktuelle Position. `ZUKUNFTSPOSITION_AKTIV = False` deaktiviert die Änderung. Alle Standardparameter (Radius 8, Prognose 60 Minuten, Distanzgewicht 0.2, Startmarge 3 €, Lernrate 0.20, Tracker-Margen 1.50–5 €, Preisabstand 0.10 €, gemeinsame Mindestmarge 0 €) bleiben identisch und einstellbar. Keine zusätzliche Preisregel und kein Parameter-Tuning.

**Gepaarter Test:** vier Kandidaten jeweils einzeln gegen dieselben drei Gegner wie zuvor, gleiche Nachfrage-Seeds und frische Instanzen. 30 Tage mit fünf Seeds 601–605, 100 Tage mit drei weiteren Seeds 701–703. Dazu ein direkter Vierervergleich über 30 Tage mit fünf neuen Seeds 801–805. Insgesamt 69 Simulationen. Mittelwerte kumulierter Gewinne in Euro:

| Variante | Kurs 30 | Stark 30 | Kurs 100 | Stark 100 | Direkt 30 |
|---|---:|---:|---:|---:|---:|
| Hybrid (75 % Tracker) | 2.944,30 | 1.543,41 | 10.135,32 | 5.366,52 | 1.171,73 |
| Hybrid Zukunft | 2.934,60 | 1.546,21 | 10.131,72 | 5.431,10 | 1.262,39 |
| Reiner Tracker | 2.831,64 | 1.775,53 | 9.735,81 | 5.783,05 | 1.546,03 |
| Reiner Tracker Zukunft | 2.902,39 | 1.871,33 | 9.912,48 | 5.981,50 | 1.523,94 |

| Szenario | Reiner Tracker: Gewinn je Seed | Reiner Tracker Zukunft: Gewinn je Seed | Ø Aufträge (rein / Zukunft) | Platz 1 (rein / Zukunft) |
|---|---|---|---:|---:|
| Kurs 30 | 2894,92 / 3006,88 / 2828,46 / 2712,92 / 2715,02 | 2929,51 / 3095,57 / 2925,97 / 2812,33 / 2748,57 | 850,80 / 844,60 | 5/5 / 5/5 |
| Stark 30 | 1773,98 / 1979,20 / 1662,79 / 1867,73 / 1593,96 | 1912,98 / 2106,46 / 1799,09 / 1869,53 / 1668,58 | 700,40 / 711,20 | 5/5 / 5/5 |
| Kurs 100 | 9817,95 / 9564,53 / 9824,96 | 9880,88 / 9761,47 / 10095,08 | 2926,33 / 2904,67 | 3/3 / 3/3 |
| Stark 100 | 5541,77 / 5899,74 / 5907,64 | 5806,25 / 6059,57 / 6078,69 | 2350,33 / 2355,33 | 3/3 / 3/3 |
| Direkt 30 | 1733,67 / 1645,44 / 1565,17 / 1305,57 / 1480,32 | 1523,33 / 1541,70 / 1563,55 / 1460,43 / 1530,71 | 609,20 / 597,20 | 3/5 / 2/5 |

Ergebnis: In allen 16 gepaarten Einzelvergleichen verbessert der reine Zukunfts-Tracker seinen Gewinn gegenüber dem reinen Tracker (Kurs 30 +2,50 %, stark 30 +5,40 %, Kurs 100 +1,81 %, stark 100 +3,43 %). In beiden starken Einzelvergleichsfeldern liegt er auch vor beiden Hybriden. Im direkten Viererfeld liegt der bisherige reine Tracker dagegen im Mittel +1,45 % vor der Zukunftsvariante und gewinnt 3/5 gegenüber 2/5 Läufen. Das spricht für einen robusten Vorteil der Zukunftsregel gegenüber festen Gegnerfeldern, aber nicht für einen universellen Sieger. Kleine Seed-Stichprobe, nur Übungsstadt und zwei feste Gegnerfelder plus direkter Vergleich; keine offizielle Servervalidierung.

Reproduktion (ab Repository-Wurzel; optional `--workers 4`):

```bash
python scripts/benchmark_hybrid_tracker.py --tage 30 --seeds 601 602 603 604 605 --gewichte 0.75 --rein --rein-zukunft --zukunft --szenario kurs
python scripts/benchmark_hybrid_tracker.py --tage 30 --seeds 601 602 603 604 605 --gewichte 0.75 --rein --rein-zukunft --zukunft --szenario stark
python scripts/benchmark_hybrid_tracker.py --tage 100 --seeds 701 702 703 --gewichte 0.75 --rein --rein-zukunft --zukunft --szenario kurs
python scripts/benchmark_hybrid_tracker.py --tage 100 --seeds 701 702 703 --gewichte 0.75 --rein --rein-zukunft --zukunft --szenario stark
python scripts/benchmark_hybrid_tracker.py --tage 30 --seeds 801 802 803 804 805 --szenario direkt
```

## Eigenständige, kommentierte Abgabeversion des reinen Zukunfts-Trackers

`mein_lieferant_radius_gewichtet_tracker_zukunft_standalone.py` ist eine strukturelle Konsolidierung ohne strategische Änderungen: dieselben Standardparameter, Nachfrage- und Radiusregeln, Tracker-Schätzung und Preisberechnung. Keine lokalen Importe; die beiden verwendeten Hilfsklassen und die Standortoptimierung sind in der Datei enthalten. Unbenutzte Zufalls- und Auslastungslogik ist entfernt. Der alternative Anzeigename trennt die Varianten im lokalen Mehrlieferanten-Test.

Äquivalenzprüfung: gleicher Anzeigename, frische Instanzen, identische Gegnerfelder und Seeds. Jeweils vollständige Gleichheit der Motorergebnisse einschließlich Tagesgewinnen und Replays am ersten und letzten Tag geprüft. 24 Simulationen (12 Paare):

| Gegnerfeld | Tage | Seeds | Gewinn je Seed (beide Versionen identisch) |
|---|---:|---|---|
| Kurs | 30 | 911–913 | 2716,40 / 3084,95 / 2908,47 |
| Stark | 30 | 911–913 | 1785,55 / 1881,50 / 1760,62 |
| Kurs | 100 | 921–923 | 9483,03 / 9929,83 / 9955,21 |
| Stark | 100 | 921–923 | 5962,88 / 6281,32 / 6106,01 |

Alle 12 Paare waren exakt gleich. Zusätzlich automatisierte Tests mit veränderten Parametern, deaktiviertem Zukunftsradius, vollständigem Vergleich von Motorresultaten und Lernzuständen sowie isoliertem Laden einer Dateikopie mittels offiziellem Loader ohne lokale Importfreigabe. Alle 68 lokalen Unit-/Integrationstests bestanden. Keine reale Servervalidierung.

Automatisierte Prüfung ab Repository-Wurzel:

```bash
python -m unittest discover -s tests -p test_tracker_zukunft_standalone.py -v
```

## Markt- und Individualmodell für distanzabhängige Konkurrenzmargen (30.12.2026)

Zwei unabhängige Varianten des reinen Zukunfts-Trackers (Zukunftsradius, Positionierung, ETA-Score, eigene Preisgrenzen und Parameter unverändert). Nur die Schätzung der gegnerischen Marge ändert sich:

- Marktmodell: gemeinsame Steigung der beobachteten Margen auf die geschätzte FIFO-Zusatzdistanz, aus zentrierten Online-Momenten innerhalb jedes Gegner-/Beschäftigungszustands. Unterschiedliche Preisniveaus fließen nicht als Distanzwirkung ein.
- Individualmodell: gegnerspezifische Steigung aus beiden Beschäftigungsgruppen, bei ausreichend Beobachtungen und Distanzstreuung zum Marktwert geschrumpft (`n/(n+50)`). Ohne verlässliche Individualsteigung gilt das Marktmodell; ohne verlässliche Marktsteigung gilt null.
- Beide: bisherige gegnerspezifische EWMA-Marge + Steigung * (aktuelle Zusatzdistanz minus gleich geglätteter Distanzanker). Startwerte bei unbekannten Gegnern unverändert. Mindestzahl 20, Mindestvarianz 4 Zellen², Steigungsgrenzen −0,30/+0,30 €/Zelle, alle Parameter einstellbar. Eigene Zuschläge und Verfälle bleiben ausgeschlossen. Die Regression verwendet nur gewonnene Fremdgebote und geschätzte Distanzen; keine Schätzung vollständiger Preisstrategien oder tatsächlicher Zuschlagswahrscheinlichkeiten.

**48 gepaarte Simulationen** mit denselben drei festen Gegnern pro Szenario wie zuvor: 30 Tage mit fünf Seeds 1101–1105 und 100 Tage mit drei weiteren Seeds 1201–1203, plus **fünf direkte Vergleiche** mit den drei Kandidaten und SchlauBot (30 Tage, Seeds 1301–1305). Frische Lernzustände; keine Parameteroptimierung. Mittlere kumulierte Gewinne in Euro:

| Variante | Kurs 30 | Stark 30 | Kurs 100 | Stark 100 | Direkt 30 |
|---|---:|---:|---:|---:|---:|
| Referenz | 2.882,77 | 1.750,45 | 9.932,00 | 5.959,73 | 1.631,91 |
| Marktmodell | 2.913,58 | 1.764,31 | 9.954,01 | 5.869,94 | 1.447,78 |
| Individualmodell | 2.846,28 | 1.715,13 | 9.936,79 | 5.942,63 | 1.584,30 |

| Szenario | Referenz: Gewinne je Seed | Markt: Gewinne je Seed | Individual: Gewinne je Seed |
|---|---|---|---|
| Kurs 30 | 2902,02 / 2942,61 / 2896,60 / 2800,05 / 2872,59 | 2893,35 / 3040,32 / 2878,37 / 2855,24 / 2900,60 | 2770,99 / 2862,10 / 2875,34 / 2926,87 / 2796,10 |
| Stark 30 | 1712,00 / 1892,01 / 1869,25 / 1694,48 / 1584,49 | 1699,32 / 1891,83 / 1857,84 / 1752,20 / 1620,37 | 1629,77 / 1848,76 / 1883,61 / 1655,55 / 1557,98 |
| Kurs 100 | 10169,16 / 9885,12 / 9741,71 | 10018,95 / 9989,70 / 9853,38 | 10140,31 / 9933,50 / 9736,56 |
| Stark 100 | 5897,80 / 6267,39 / 5714,01 | 5720,60 / 6262,40 / 5626,82 | 5817,42 / 6223,11 / 5787,35 |
| Direkt 30 | 1668,49 / 1523,54 / 1636,25 / 1726,94 / 1604,34 | 1436,78 / 1509,71 / 1388,18 / 1535,60 / 1368,64 | 1442,13 / 1622,64 / 1524,12 / 1752,14 / 1580,47 |

Marktmodell in drei der vier isolierten Gruppen mit leichtem Vorsprung; gegen starke Gegner über 100 Tage −1,51 % zur Referenz. Individualmodell im starken Langtest −0,29 % zur Referenz. In allen isolierten Läufen errangen alle Kandidaten Platz 1; im direkten Viererfeld gewann SchlauBot alle fünf Läufe (keine Variante Platz 1). Unter den drei Kandidaten liegt die Referenz im direkten Vergleich im Mittel vorne, Markt −11,28 %, Individual −2,92 %. Die Daten belegen noch keinen robusten Mehrwert für die zusätzlichen Parameter. Referenz bleibt bevorzugt, beide Varianten zur weiteren Forschung erhalten. Keine Aussage über den offiziellen Server oder unbekannte Gegnerfelder. 74 lokale Tests bestanden, einschließlich deaktivierter Distanzregel (exakte Referenz), synthetischer Steigungen, Fremdbeobachtung und Einzelexport.

Reproduktion ab Repository-Wurzel:

```bash
python scripts/benchmark_distanztracker.py --tage 30 --seeds 1101 1102 1103 1104 1105 --szenario kurs
python scripts/benchmark_distanztracker.py --tage 30 --seeds 1101 1102 1103 1104 1105 --szenario stark
python scripts/benchmark_distanztracker.py --tage 100 --seeds 1201 1202 1203 --szenario kurs
python scripts/benchmark_distanztracker.py --tage 100 --seeds 1201 1202 1203 --szenario stark
python scripts/benchmark_distanztracker.py --tage 30 --seeds 1301 1302 1303 1304 1305 --szenario direkt
```

## Parametersuche der beiden Distanzmodelle (30.12.2026)

Reproduzierbare Gittersuche, gefolgt von separater Validierung. Die Strategieparameter der Lieferanten bleiben unverändert; die jeweiligen Klassenattribute werden vor Instanziierung ausschließlich im Benchmark gesetzt.

- Marktmodell: Mindestbeobachtungen 10/30/50 × symmetrische Steigungsgrenze ±0,05/0,10/0,20 €/Zelle (9 Kombinationen; Pooling ist inaktiv).
- Individualmodell: derselbe Suchraum × Pooling-K 20/100/200 (27 Kombinationen).
- Zusätzlich unveränderter Zukunfts-Tracker und beide bisherigen Standardkonfigurationen (20 Beobachtungen, ±0,30 €/Zelle, K=50).
- Alle anderen Parameter, insbesondere Mindestdistanzvarianz 4 Zellen², identisch. 39 Konfigurationen × zwei feste Gegnerfelder × drei neue Seeds 1401–1403 × 30 Tage = 234 Simulationen.
- Primärer Suchscore: arithmetisches Mittel der sechs relativen, gepaarten Gewinndifferenzen zur Referenz (je Seed und Feld gleich gewichtet). Pro Modell genau den höchsten Suchscore auswählen; keine Nachoptimierung mit Validierungsdaten.
- Unabhängige Validierung: Referenz, beide Standards und beide gewählte Konfigurationen auf fünf neuen Seeds 1501–1505, zwei Felder, 100 Tage = 50 Simulationen. Anschließend direkter Vierervergleich der Referenz, der beiden gewählten Konfigurationen und SchlauBot über 30 Tage, Seeds 1601–1605 = fünf Simulationen.
- **289 Simulationen insgesamt.** Alle Einzelwerte in [distanztracker_parameter_20261230.csv](distanztracker_parameter_20261230.csv) (304 Ergebniszeilen, da direkter Lauf vier Zeilen liefert).

### Suchphase (30 Tage)

| Kandidat | Min. Beobachtungen | Steigungsgrenze | K | Kurs Gewinn (€) | Stark Gewinn (€) | Suchscore |
|---|---:|---:|---:|---:|---:|---:|
| Referenz | – | – | – | 2.965,70 | 1.742,84 | 0,00 % |
| Markt Standard | 20 | ±0,30 | – | 3.007,23 | 1.752,22 | +1,10 % |
| Markt gewählt | 10 | ±0,05 | – | 2.978,81 | 1.802,65 | +2,07 % |
| Individual Standard | 20 | ±0,30 | 50 | 3.004,99 | 1.788,83 | +2,12 % |
| Individual gewählt | 30 | ±0,20 | 100 | 3.071,49 | 1.786,68 | +3,11 % |

Alle 38 Distanzkonfigurationen erzielten in diesem kleinen Suchsatz einen positiven mittleren relativen Score, aber nur 7/10 Markt- und 18/28 Individualkonfigurationen in beiden Feldern einen positiven Feldscore. Das ist keine unabhängige Evidenz für jede Konfiguration. Die Stufen ±0,10 und ±0,20 beim gewählten Individualmodell lagen in der Suche praktisch gleichauf; ausgewählt wurde der minimale rechnerische Vorsprung von ±0,20, keine Aussage zum allgemeinen Optimum.

### Unabhängige Validierung (100 Tage)

Mittelwerte der Gewinne; Prozentangaben sind mittlere gepaarte relative Abweichungen zur Referenz (nicht Verhältnis der Gesamtmittelwerte).

| Variante | Kurs Gewinn (€) | Kurs relativ | Stark Gewinn (€) | Stark relativ | Besser als Referenz | Score beide Felder |
|---|---:|---:|---:|---:|---:|---:|
| Referenz | 9.890,48 | 0,00 % | 5.998,27 | 0,00 % | – | 0,00 % |
| Markt Standard | 9.999,47 | +1,10 % | 6.037,99 | +0,66 % | 8/10 | +0,88 % |
| Markt gewählt | 9.997,08 | +1,08 % | 6.022,32 | +0,40 % | 7/10 | +0,74 % |
| Individual Standard | 9.951,11 | +0,64 % | 6.019,38 | +0,37 % | 5/10 | +0,50 % |
| Individual gewählt | 9.948,17 | +0,59 % | 6.049,57 | +0,86 % | 10/10 | +0,72 % |

Beide Suchgewinner übertreffen die Referenz im mittleren isolierten Gewinn in beiden Validierungsfeldern. Das gewählte Individualmodell gewinnt 10/10 gepaarte Vergleiche und erreicht gegen starke feste Gegner den höchsten Durchschnittsgewinn. Dennoch schrumpft der Suchvorsprung deutlich, und das unveränderte Marktmodell hat den höchsten mittleren relativen Validierungsscore. Die Marktoptimierung verbessert nicht den bestehenden Markt-Standard. Alle fünf Varianten belegen in allen isolierten Validierungsläufen Platz 1.

### Direkter Wettbewerb (30 Tage)

| Variante | Gewinn pro Seed (1601–1605) | Ø Gewinn (€) | Relativ zur Referenz (Verhältnis Mittelwerte) |
|---|---|---:|---:|
| Referenz | 1755,10 / 1566,23 / 1625,76 / 1762,86 / 1439,98 | 1.629,99 | 0,00 % |
| Markt gewählt | 1466,67 / 1445,47 / 1395,82 / 1495,58 / 1513,85 | 1.463,48 | −10,22 % |
| Individual gewählt | 1412,85 / 1460,67 / 1302,16 / 1360,83 / 1502,03 | 1.407,71 | −13,64 % |
| SchlauBot | 2544,65 / 2320,40 / 2483,15 / 2236,75 / 2392,80 | 2.395,55 | – |

Beide optimierten Modelle liegen in je vier von fünf direkten Läufen unter der Referenz; SchlauBot belegt alle fünf ersten Plätze. Die kleinen positiven isolierten Ergebnisse rechtfertigen deshalb keine Umstellung der bisherigen Gewinnerstrategie. Keine Default-Änderung. Mögliche Erklärungen sind Selektionsbias bei beobachteten Gewinnerpreisen und strategische Interaktion zwischen den drei ähnlichen Trackern. Die Ursachen sind nicht separat nachgewiesen. Keine Aussage über die unbekannte Serverumgebung, keine Konfidenzintervalle, kleine Stichprobe. 74 bestehende lokale Tests bestanden.

Reproduktion (ab Repository-Wurzel; vollständiges JSON inklusive Such- und Validierungsranking):

```bash
python scripts/benchmark_distanztracker_parameter.py --workers 4 --out artifacts/distanztracker_parameter.json
```
