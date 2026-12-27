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
