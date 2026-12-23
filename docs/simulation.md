# Simulationsmodell und Aufgabenstellung

Grundlage: [Kursanleitung](../uebungspaket/README.md), öffentliches Übungspaket (Version 0.2.0) und bestehende Projektanforderungen. Diese Dokumentation trennt verbindliche Regeln, lokale Implementierungsdetails und die geplante eigene Strategie.

## 1. Optimierungsziel

Ein Lieferant entscheidet bei jeder Bestellung, ob und zu welchem Preis er anbietet, und bei freier Kapazität, wohin er zum Warten fährt. Die Engine übernimmt Auftragsvergabe, Wege, Warteschlange und Abrechnung. Maximiert wird der **gesamte Gewinn**:

```text
Gewinn = Summe der Preise abgeschlossener Lieferungen − 0,05 € × gefahrene Zellen
```

Nicht Umsatz, Auftragszahl oder Marktanteil allein optimieren: Zusätzliche Aufträge können Kapazität blockieren, hohe Gebote können zu wenigen Zuschlägen führen und Leerfahrten verursachen Kosten. Die Strategie muss adaptiv sein, da die Verteilung der Nachfrage und die Konkurrenz im Test und Turnier unterschiedlich sein können.

## 2. Verbindliche Spielregeln

| Größe | Wert / Regel |
|---|---|
| Stadt | 20 × 20 Zellen; x und y jeweils ganzzahlig 0 bis 19 |
| Entfernung | Manhattan-Distanz: d(a,b) = abs(ax − bx) + abs(ay − by) |
| Fahrt | 1 Zelle pro Minute, nur entlang der Achsen |
| Bestellung | Abholung beim Restaurant, Lieferung an Ziel im Radius von höchstens 8 Zellen |
| Nachfragefenster | Minuten 0 bis 719 (720 Minuten/Tag) |
| Kraftstoff | 0,05 € je tatsächlich gefahrener Zelle, inklusive Leer- und Wartefahrten |
| Warten | Kostenlos, wenn keine Bewegung erfolgt |
| Warteschlange | FIFO; neue gewonnene Aufträge werden hinten angehängt |
| Tagesende | Keine neuen Aufträge ab Minute 720; offene Aufträge werden fertig geliefert |
| Über Nacht | Position und Python-Objekt mit gelerntem Zustand bleiben erhalten |
| Vergabe | Kleinster Wert aus Preis + 0,30 € × ETA unter zulässigen Geboten |
| Zahlungsbereitschaft | Verdeckter Maximalpreis je Kunde; nicht öffentlich; Bestellung verfällt ohne zulässiges Gebot |
| Gleichstand | Zufallsentscheid unter gleichwertigen zulässigen Geboten |
| Gutschrift | Zuschlagspreis wird erst bei abgeschlossener Lieferung als Umsatz erfasst |

`ETA` ist die Zeit ab jetzt bis zur Zustellung (inklusive vorhandener Aufträge), nicht nur die Lieferdistanz. Sind beide Angebote bezahlbar, gleichen beispielsweise 10 Minuten Zeitvorsprung genau 3 € Preisaufschlag aus; bei exakt gleichem Bewertungswert entscheidet das Los. Die Engine rundet Preise auf Cent.

## 3. Simulationsablauf je Lauf und Tag

1. **Start:** Die Engine lädt die Marktparameter, instanziiert unseren Lieferanten einmal und ergänzt die gewählten Gegner. Lokal starten alle im Zentrum (10, 10).
2. **Tagesnachfrage:** Für den Tag wird ein stochastischer Bestellplan mit Zeit, Restaurant, Ziel und verdeckter Zahlungsbereitschaft erzeugt. Die Engine kennt diesen Plan, die Lieferanten nicht.
3. **Tagesbeginn:** Alle Kuriere erhalten einen Aufruf von `warteposition(lage)`. Sie fahren bei Bedarf zum gewählten Warteort.
4. **Minutenschleife:** Jeder Kurier fährt maximal eine Zelle; die Engine belastet Spritkosten, erfasst abgeschlossene Lieferungen und startet bei Bedarf den nächsten FIFO-Auftrag oder eine Wartefahrt. Danach verarbeitet sie sämtliche Bestellungen der aktuellen Minute.
5. **Gebote:** Für jede Bestellung berechnet die Engine getrennt für jeden Kurier dessen ETA und ruft `preis_fuer(auftrag, lage)` auf. Gebote sind gleichzeitig im ökonomischen Sinne: Preise der Mitbewerber für den aktuellen Auftrag sind nicht bekannt.
6. **Vergabe:** Die Engine filtert Gebote oberhalb der Zahlungsbereitschaft (sowie Nichtgebote), bestimmt den günstigsten Preis-Zeit-Wert und vergibt den Auftrag. Eine laufende Wartefahrt des Gewinners wird abgebrochen; wenn er gerade liefert, wird der Auftrag am FIFO-Ende angehängt.
7. **Beobachtung:** Alle erhalten `auftrag_vergeben(auftrag, vergabe, lage)`, auch wenn keiner oder ein anderer gewonnen hat. Eigene Warteschlange ist zu diesem Zeitpunkt bereits aktualisiert.
8. **Warteentscheidung:** Nach der letzten Lieferung wird während des Nachfragefensters erneut nach einer Warteposition gefragt. Es gibt keinen periodischen Methodenaufruf während des reinen Wartens; eine einmal abgeschlossene Wartefahrt löst keinen neuen Aufruf aus.
9. **Tagesabschluss:** Ab Minute 720 werden keine Bestellungen mehr vergeben. Wartefahrten werden beendet; bestehende Lieferungen laufen weiter. Der Tagesgewinn ist die Veränderung des kumulierten Gewinns inklusive dieser Nachspielphase.
10. **Nächster Tag / Laufende:** Position und selbst gespeicherte Beobachtungen bleiben über Tage erhalten. Ein neuer Simulationslauf instanziiert den Lieferanten dagegen neu. Nach dem letzten Tag liefert die Engine die kumulierte Ergebnistabelle.

Die lokale Engine verarbeitet Bewegung vor Bestellvergabe einer Minute; gleichzeitige Bestellungen werden nacheinander vergeben. Unser Code soll sich auf die dokumentierten Methoden und Zustände stützen, nicht auf interne Motorobjekte.

## 4. Nachfrage und Unsicherheit

Der öffentliche Generator (`nachfrage.py`, `regeln.py`) arbeitet mit zufälliger Tagesauftragszahl (Poisson bzw. Normalapproximation bei hoher Rate), 24 Zeitfenstern zu je 30 Minuten, zeitabhängigen Restaurantgewichten, zufälligen Zielen und verdeckter Zahlungsbereitschaft. Das Übungsszenario enthält verschiedene Viertel und Tagesprofile; diese Koordinaten, Profile, Parameter und Zahlungsbereitschaftswerte **dürfen nicht als Wissen der Abgabestrategie verwendet werden**. Der Server verwendet andere Marktparameter. Die Strategie lernt allein aus dem Bestellstrom.

Lokal wird die Nachfrage je Tag separat aus Seed und Tag erzeugt und hängt nicht von den Geboten oder der Bewegung ab. Für faire Seed-Vergleiche müssen Marktparameter **und Teilnehmerzahl** gleich bleiben, da die erwartete Auftragszahl mit der Teilnehmerzahl skaliert. Bei Gleichständen gibt es einen separaten Zufallsstrom. Bots können zusätzlichen eigenen Zufall verwenden. Gleiche Seeds in derselben Umgebung erlauben daher gepaarte Vergleiche, garantieren jedoch keine gleichen Zuschläge.

## 5. Schnittstellenvertrag

```python
from lieferspiel import Lieferant, manhattan

class MeinLieferant(Lieferant):
    def preis_fuer(self, auftrag, lage):
        return None  # finite, nichtnegative Zahl in Euro oder None

    def warteposition(self, lage):
        return lage.position  # gültige (x, y)-Zelle

    def auftrag_vergeben(self, auftrag, vergabe, lage):
        pass  # Beobachtung, kein Rückgabewert erforderlich
```

Instanziierung ohne erforderliche Konstruktorargumente; eigener Zustand in `self`. Der Loader setzt den Anzeigenamen, daher Gewinner anhand `self.name` vergleichen (nicht fest codiert als „Du“ oder Gruppenname).

### Auftrag

| Attribut | Bedeutung |
|---|---|
| `nr` | Eindeutige Bestellnummer über den gesamten Lauf |
| `minute` | Bestellminute innerhalb des Tages |
| `restaurant`, `ziel` | Koordinaten-Tupel (x, y) |
| `lieferdistanz` | Manhattan-Distanz Restaurant → Ziel |
| `eta` | Nur beim Bieten gesetzt: eigene Zeit bis zur Zustellung inklusive Warteschlange |
| `preis` | Nach Vergabe Zuschlagspreis oder None bei Verfall |

### Lage

| Attribut | Bedeutung |
|---|---|
| `tag`, `minute` | Aktueller Tag ab 1 und Minute (Minute kann im Nachspiel größer als 719 sein) |
| `position` | Eigene aktuelle Zelle |
| `unterwegs` | Aktive Lieferung, nicht beliebige Bewegung; bei Wartefahrt False |
| `queue` | Eigene offenen Aufträge als Liste von Auftrag-Objekten; aktive Lieferung zuerst, noch nicht begonnene Aufträge danach |
| `gegner_positionen` | Gegnerkoordinaten als Dict Name → Zelle zum letzten Snapshot (nicht zwingend aktuell) |
| `umsatz`, `sprit`, `gewinn` | Kumulierte Beträge seit Tag 1 |

### Vergabe

| Attribut | Bedeutung |
|---|---|
| `auftrag_nr` | Nummer der betreffenden Bestellung |
| `gewinner` | Name des Gewinners, bei Verfall None |
| `preis` | Zuschlagspreis, bei Verfall None |
| `positionen` | Snapshot sämtlicher Lieferanten einschließlich eigenem |

Nicht beobachtbar: gegnerische Gebote und Warteschlangen, exakte gegnerische ETA, Zahlungsbereitschaft und zukünftige Bestellungen. Ein Zuschlagspreis ist weder ein direkt beobachteter Reservationspreis noch in jedem Fall das zweitbeste Gebot. Bei Verfall ist nicht bekannt, ob alle gepasst haben oder die Gebote zu hoch waren. Beobachtungen nicht doppelt in Gebots- und Vergabecallback zählen.

### Exakte zusätzliche Fahrkosten bei FIFO

Wenn `lage.queue` nicht leer ist, startet der neue Auftrag am Ziel des letzten offenen Auftrags, sonst an der aktuellen Position (eine Wartefahrt wird bei Zuschlag sofort abgebrochen):

```python
start = lage.queue[-1].ziel if lage.queue else lage.position
zusatzdistanz = manhattan(start, auftrag.restaurant) + auftrag.lieferdistanz
zusatzkosten = 0.05 * zusatzdistanz
deckungsbeitrag = preis - zusatzkosten
```

Die Gesamt-ETA enthält zusätzlich bereits gebundene Fahrzeit. ETA × Spritpreis zählt deshalb bei vorhandener Warteschlange auch bereits eingeplante Kosten. Der zusätzliche Deckungsbeitrag enthält nicht die Opportunitätskosten belegter Kapazität, eventuelle spätere Leerfahrten oder die Auswirkung der Zielposition auf folgende Aufträge.

## 6. Architektur des Übungspakets

| Datei | Aufgabe |
|---|---|
| `spiel_lokal.py` | Komfort-CLI, lädt einen oder mehrere eigene Lieferanten, schreibt und öffnet Replay |
| `lieferspiel/lauf.py` | Argumente, Laden der Einreichungen und Bots, Ergebnis-/Replay-Ausgabe |
| `lieferspiel/regeln.py` | Öffentliche Konstanten und lokale Marktparameter |
| `lieferspiel/nachfrage.py` | Stochastische Erzeugung von Tagesbestellungen |
| `lieferspiel/motor.py` | Weg, FIFO, ETA, Auktion, Abrechnung, Replay-Aufzeichnung |
| `lieferspiel/modell.py`, `lieferant.py`, `__init__.py` | Öffentliche Datenmodelle, Basisklasse und Exporte |
| `lieferspiel/bots.py` | Drei Kurs-Referenzstrategien |
| `lieferspiel/ansicht.py`, `replay.js` | Eigenständige HTML-Datei und Canvas-Replay |
| `lieferspiel/fern.py`, `kind.py`, `draht.py` | Prozessgetrennte Server-Schnittstelle, JSON-Datenaustausch, Zeitlimits |

Der offizielle Simulationskern (Spielregeln, Nachfrage, Motor, Bots) bleibt unverändert. Für lokale Mehrspielerexperimente sind die CLI und Replay-Farben im Repository erweitert; die Server-Abgabeschnittstelle bleibt unverändert. Alternative Testmärkte und Analyseskripte gehören außerhalb der Abgabedatei; niemals interne Simulatorparameter oder zukünftige Daten in der Strategie auslesen.

## 7. Replay und Bewertung

Gelbe Quadrate markieren Restaurants, farbige Punkte die Lieferanten (eigener lokal „Du“). Grüne Bestellungslinien bedeuten vergeben, graue verfallen. Tag, Geschwindigkeit und Minute sind auswählbar, einschließlich Nachspiel. Prüfen: Entfernung zum Restaurant bei Bestellung, Leerfahrten, konkurrierende Positionen, Warteschlangen und sichtbare Veränderung von Tag 1 zu späteren Tagen. Für exakte Zahlen die Ergebnistabelle/JSON verwenden; die Bestellungslinie zeigt nicht die tatsächlich gefahrene Route.

- Lokal: standardmäßig 20 Tage, Seed 1, drei Kurs-Bots; Anzahl und Seed frei wählbar. Ohne Dateiauswahl werden alle aktiven .py-Dateien im Ordner `lieferanten/` automatisch geladen (Dateien mit führendem Unterstrich ausgenommen). Mehrere lokale eigene Dateien können gezielt gemeinsam antreten; die Auftragszahl skaliert mit der Teilnehmerzahl.
- Plattform: 20 Tage gegen drei Kurs-Bots; geheime Marktparameter, höchstens zehn Uploads je Gruppe und Tag, nur ein Lauf gleichzeitig. Gewinntabelle, Gewinnverlauf und Replay.
- Turnier: 100 Tage gegen andere Gruppen mit neuen Zufallszahlen.
- Abgabe: eine Python-Datei mit der vorgeschriebenen Klasse; Python 3.10+, Standardbibliothek und öffentliche Schnittstelle. Keine Dateien, Netzwerkzugriffe, Threads. Endliche nichtnegative numerische Gebote oder None; gültige ganzzahlige Wartezelle. Fehler oder ungültige Werte brechen den Lauf ab.
- Maximal 2 s pro Methodenaufruf und 45 s in Summe auf der Plattform. Lokaler Komfortlauf erzwingt diese Sandbox-Limits nicht; Laufzeiten lokal messen, ausreichend Reserve halten.

Konkrete Entwicklungsphasen und Benchmark-Plan: [Strategie](strategy.md), [Experimente](../experiments/README.md).
