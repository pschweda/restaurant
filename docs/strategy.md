# Strategie- und Entwicklungsplan

## 1. Zielsystem

Primärziel: höchster kumulierter Gewinn im 100-Tage-Turnier in einem unbekannten Markt. Entwicklungsziel: nachweisbare, robuste Verbesserung gegenüber der eigenen Referenz und insbesondere dem stärksten Kurs-Bot, ohne an einzelnen Seeds oder die Übungsstadt zu überpassen.

Teilziele:

- **Nachfrageprognose:** lernen, wann und wo Bestellungen entstehen, unabhängig von eigenen Zuschlägen.
- **Positionierung:** zukünftige Anfahrtszeit verringern, ohne unnötige Leerfahrten.
- **Preisentscheidung:** Zusatzkosten decken und Gebotshöhe so wählen, dass erwarteter Gewinn statt Zuschlagshäufigkeit maximiert wird.
- **Kapazität:** Aufträge vermeiden, die wertvollere Folgeaufträge verdrängen; Zielposition und Tageszeit berücksichtigen.
- **Robustheit:** auch gegen andere Preis-/Positionsstrategien bestehen und früh mit wenigen Beobachtungen vernünftig handeln.
- **Technische Qualität:** regelkonform, deterministisch reproduzierbar soweit möglich, verständlich und performant.

Spielregeln und exakter Schnittstellenvertrag: [Simulationsmodell](simulation.md).

## 2. Ausgangspunkt und Konkurrenz

| Lieferant | Preis | Warteverhalten |
|---|---|---|
| ZufallsBot | Zufälliger Preis | Zufällige Zelle |
| GierBot | ETA-basierte Kosten + feste Marge 2,50 € | Bleibt an letzter Position |
| SchlauBot | Zusatzkosten + nach Auslastung und beobachteter Tageszeit gestaffelte Marge; passt bei sehr hoher ETA | Gewichteter Schwerpunkt beobachteter Restaurants |
| Unsere Baseline | 0,05 € × ETA + 3 € | Zentrum; speichert Nachfragehäufigkeiten, nutzt sie noch nicht |

Diese Regeln gelten für das lokale Übungspaket, nicht notwendigerweise für die Turniergegner. Die Strategie darf nicht von einem festen Namen, einem konkreten Bot-Preis oder dessen internem Verhalten abhängen.

## 3. Entwicklungsphasen

Jede Phase separat implementieren, mit gleicher Testmatrix gegen den Vorgänger und die ursprüngliche Baseline vergleichen und erst danach integrieren. Die Reihenfolge ist ein Vorschlag, kein bereits umgesetzter Algorithmus.

| Phase | Änderung und Hypothese | Abnahmekriterium |
|---|---|---|
| 0 — Baseline | Offiziellen Schnittstellenvertrag und Referenz reproduzieren | Lokale Tests und 20-/100-Tage-Läufe erfolgreich; Ausgangswerte protokolliert |
| 1 — Nachfrage | Alle Vergaben genau einmal erfassen; Restaurant-, Zeitfenster- und gemeinsame Häufigkeiten schätzen; Glättung und Cold-Start-Fallback | Prognose aus ausschließlich früheren Beobachtungen; sinnvolle Fallbacks bei geringer Datenmenge |
| 2 — Positionierung | Erwartete Nachfrage der nächsten Zeitfenster nutzen; Kandidaten (z. B. alle 400 Zellen) anhand erwarteter Anfahrtsdistanz, Repositionierungskosten und Zeithorizont bewerten | Mehr Gewinn auf Entwicklungs-Seeds; Leerfahrt- und Distanzmetriken verbessern oder Mehrkosten begründen |
| 3 — Kosten | Zusatzdistanz vom Ende der FIFO-Warteschlange statt pauschal ETA nutzen; Marge und Kapazitätskosten separieren | Korrekte Berechnung bei leerer, aktiver und längerer Queue; keine unbegründete Annahme negativer Beiträge |
| 4 — Auslastung und Preis | Dynamische Marge je ETA, Queue, Nachfrage und Tageszeit; bei unrentablen Aufträgen passen | Verbesserung des Gewinns, nicht nur der Anzahl gewonnener Aufträge |
| 5 — Wettbewerb | Vergaben, Preise und Gegner-Snapshots zur probabilistischen Schätzung von Zuschlagschancen nutzen; räumliche Konkurrenz bei Warteortwahl einbeziehen | Keine Nutzung unbekannter gegnerischer ETA/Gebote; Verbesserung auch bei veränderten Gegnern |
| 6 — Integration | Gemeinsame Parameter für Nachfrage, Position und Preis begrenzt abstimmen, einzelne Komponenten per Ablation entfernen | Robuste Gewinnverbesserung über mehrere Seeds und alternative Märkte, vertretbare Laufzeit |
| 7 — Abgabe | Unberührte Holdout-Szenarien prüfen, wenig Serverläufe, Single-File-Finalisierung, Interview/Präsentation | Keine Regelverstöße, Fehler oder Timeout-Indizien; nachvollziehbare Resultate und Entscheidungen |

Phase 0 ist lokal begonnen und erfolgreich als Smoke-Benchmark durchgeführt; vollständige Mehr-Seed-Vergleiche und Serverprüfung stehen aus. Phasen 1–7 sind geplant.

## 4. Ökonomische Entscheidungslogik

### Nachfrageprognose

Schätze die relative Bestellintensität für Restaurant r und zukünftiges Zeitfenster t: z. B. empirische Anteile geglättet mit globaler und restaurantbezogener Historie. Anfangs in der aktuellen Position/zentral warten, Daten erst sammeln. Nach ausreichend Beobachtungen feiner nach Tageszeit differenzieren; bei spärlichen Zellen auf gröbere Schätzungen zurückfallen. Zeitfenster anhand `minute` statt tatsächlicher Uhrzeit und ohne fest kodierte Stoßzeiten. Bei Planung den Tageswechsel und das Ende des Nachfragefensters beachten.

### Warteposition

Für eine Kandidatenzelle z den gewichteten erwarteten Abstand zur nächsten Nachfrage sowie die Kosten d(aktuelle Position,z) berücksichtigen. Manhattan-Distanz verwenden: Ein gewichteter Median ist für reine gewichtete L1-Distanz ein natürlicher Referenzpunkt; ein Mittelwert/Schwerpunkt ist nur eine Heuristik. Je nach Modell zusätzlich Konkurrenz, Repositionierungszeit und voraussichtliche Ankunft berücksichtigen. Nicht um jeden Preis zur theoretisch besten Zelle fahren. Der Callback wird nicht kontinuierlich aufgerufen; nächste sinnvolle Position jeweils bei Tagesbeginn und nach letzter Lieferung wählen.

### Gebot

Direkte Kosten `c = 0.05 * zusatzdistanz` (siehe [FIFO-Formel](simulation.md#exakte-zusätzliche-fahrkosten-bei-fifo)). Ein Gebot p hat als vereinfachte Zielfunktion:

```text
Erwarteter Beitrag(p) ≈ P(Zuschlag | p, ETA, Lage) × (p − c − Kapazitätskosten + Zielpositionswert)
```

Die zusätzlichen Größen sind modellierte Opportunitätskosten bzw. Folgewert, keine separaten Engine-Kosten. Wettbewerbswert `p + 0.30 * ETA` berücksichtigen; eine lange Queue kann die Zuschlagschance deutlich senken. Passen ist eine Alternative mit direktem Beitrag null und freier Kapazität. Zunächst einfache transparente Preisregeln, später eine kleine Menge von Kandidatenpreisen vergleichen und die Schätzung anhand ausschließlich historischer Informationen verbessern.

Zuschlagspreise sind selektierte Beobachtungen; Verfall kann mehrere Ursachen haben. Aus Gegnerpositionen folgt höchstens eine Distanzuntergrenze bei sofortiger Verfügbarkeit, keine vollständige ETA. Deshalb Schätzungen mit Unsicherheit, nicht mit unterstelltem exaktem Grenzpreis.

## 5. Evaluations- und Auswahlregeln

[Benchmark-Protokoll und Versuchsplan](../experiments/README.md) enthält vorliegende Ergebnisse, vorgeschlagene Seed-Splits, Metriken und lokale Befehle.

- Gleiche Teilnehmerzahl, Markt und Seeds für direkte Vergleiche; nur eine Änderung pro Experiment oder explizit dokumentierte Interaktion.
- Gesamte Tage jedes Laufs simulieren, kein Übernehmen von vorherigem Lernzustand aus anderen Läufen. Gewinn pro Tag und Früh-/Spätphase als Lernindikator, nicht als Ersatz für kumulierten Gewinn.
- Unbekannte Testmärkte und zuvor unbenutzte Seeds für abschließende Prüfung; keine Wiederoptimierung auf abschließende Ergebnisse.
- Gewinner ist nicht zwingend die Variante mit größtem Mittelwert: auch schwache Seeds, Streuung, Robustheit sowie regelkonforme Laufzeit prüfen.
- Server-Uploads erst nach lokalen Prüfungen. Die eigentliche Abgabe bleibt eine einzelne Python-Datei; Experimentcode, Daten und Skripte außerhalb dieser Datei.

## 6. Präsentation

Erklären: Problem und Spielregeln, ökonomisches Ziel, verwendete Informationen, Lernmodell, Warteort, Preislogik, Vergleich mit Baseline/Bots, Lernverlauf, Schwächen und Grenzen, finale Strategieentscheidung. Ergebnisse mit identischen Versuchsbedingungen belegen; keinen Turniererfolg aus lokalen Läufen ableiten.
