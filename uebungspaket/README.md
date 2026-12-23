# Endprojekt: Dein Lieferdienst

Du bist ein Essenslieferant in einer Rasterstadt. Restaurants bekommen
Bestellungen, und du bietest gegen andere Lieferanten um jeden Auftrag. Am
meisten verdient, wer gut schätzt, wo und wann bestellt wird, an der
richtigen Stelle wartet und passende Preise nennt.

## Schnellstart

```
python spiel_lokal.py
```

In diesem Repository simuliert das 20 Tage: alle aktiven Python-Dateien im
Ordner `../lieferanten/` gegen die drei Bots des Kurses. Du bekommst eine Gewinntabelle, und im Browser öffnet sich
`replay.html`: Dort fahren alle Lieferanten Minute für Minute durch die Stadt.
Neue Strategien werden automatisch berücksichtigt, sobald sie in `../lieferanten/`
liegen (Dateien mit führendem Unterstrich ausgenommen). Einzelne Dateien kannst
du weiterhin gezielt auswählen:

```
python spiel_lokal.py ../lieferanten/mein_lieferant.py
python spiel_lokal.py ../lieferanten/mein_lieferant.py --tage 100 --seed 3
python spiel_lokal.py ../lieferanten/mein_lieferant.py --kein-browser
```

Du brauchst nur Python (ab 3.10). Keine Pakete installieren, nichts weiter.

## Das Replay lesen

Im Replay wählst du oben den Tag, startest mit ▶ und stellst das Tempo ein;
mit dem Regler springst du zu einer Minute. Gelbe Quadrate sind Restaurants,
die farbigen Punkte die Lieferanten. Bei einer expliziten einzelnen Datei heißt dein eigener lokal „Du“; bei mehreren
werden die Dateinamen verwendet. Bei jeder
Bestellung blitzt eine Linie vom Restaurant zum Ziel auf: grün, wenn sie
vergeben wurde, grau, wenn sie verfallen ist.

Worauf es sich zu achten lohnt: Wo stehst du, wenn die Bestellungen kommen?
Fährst du viel leer herum? Wer schnappt dir Aufträge weg, und von wo aus?
Vergleiche Tag 1 mit dem letzten Tag: Hat dein Lieferant etwas gelernt? Lass
den Tab offen und lade ihn nach dem nächsten Lauf einfach neu.

## Die Spielregeln

**Stadt und Zeit.** Die Stadt ist ein 20×20-Raster. Gefahren wird nur entlang
der Straßen: Die Entfernung zwischen zwei Zellen ist die Manhattan-Distanz
(`manhattan(a, b)` steht dir zur Verfügung). Du fährst **1 Zelle pro Minute**.
Ein Tag hat **720 Minuten**, simuliert werden viele Tage hintereinander.
Dein Objekt bleibt dabei erhalten und darf sich alles merken.

**Bestellungen.** Jede Bestellung hat ein Restaurant (abholen) und ein Ziel
(liefern). Restaurants liefern nur in ihre Umgebung: Das Ziel liegt
**höchstens 8 Zellen** vom Restaurant entfernt (`LIEFERRADIUS`). Wann und wo
bestellt wird, ist Zufall, folgt aber festen Mustern, die du aus den
Beobachtungen schätzen kannst: Es gibt Stoßzeiten und beliebte Restaurants,
und die Stadt hat Viertel, in denen zu verschiedenen Tageszeiten bestellt
wird. Mittags ist woanders viel los als abends. Achtung: Die Muster im
Übungspaket sind **nicht** die der Bewertungsumgebung auf dem Server. Dort
liegen die Viertel woanders, und die Stoßzeiten sind andere. Dein Lieferant
muss die Muster dort also selbst aus den Bestellungen lernen.

**Vergabe.** Bei jeder Bestellung nennen alle Lieferanten gleichzeitig einen
Preis (oder bieten nicht). Der Kunde wählt das Angebot mit dem kleinsten Wert
von

```
Preis + 0,30 € × Lieferzeit in Minuten
```

Wer 10 Minuten früher da ist, darf also 3 € mehr verlangen und gewinnt
trotzdem. Nah dran zu sein, zahlt sich aus.

Deine Lieferzeit (`auftrag.eta`) rechnet die Simulation für dich aus,
inklusive der Aufträge in deiner Warteschlange. Jeder Kunde hat
außerdem eine **verdeckte Zahlungsbereitschaft**: Liegt jedes Gebot darüber,
verfällt die Bestellung. Bei Gleichstand entscheidet das Los. Der Gewinner
bekommt seinen gebotenen Preis bei Lieferung gutgeschrieben.

**Fahren kostet.** Jede gefahrene Zelle kostet **0,05 €** Sprit, auch ohne
Auftrag und auch auf dem Weg zur Warteposition. Warten selbst ist gratis.
Dein Ergebnis = Umsatz − Sprit.

**Warteschlange.** Gewinnst du, während du unterwegs bist, wird der Auftrag
hinten angehängt und in dieser Reihenfolge abgearbeitet. Nach deiner letzten
Lieferung (und zu Tagesbeginn) wirst du gefragt, wohin du zum Warten fährst.
Ein neuer Zuschlag bricht die Wartefahrt sofort ab. Ab Minute 720 kommen keine
Bestellungen mehr; offene Lieferungen fährst du noch zu Ende, deine Position
bleibt über Nacht erhalten.

**Information.** Jede Vergabe wird allen mitgeteilt: Gewinner, Zuschlagspreis
und ein Positions-Snapshot aller Lieferanten. Auch Bestellungen, auf die du
nicht geboten hast, bekommst du zu sehen. Du kannst also immer mitzählen,
auch wenn du selbst nicht bietest.

## Deine drei Methoden

```python
from lieferspiel import Lieferant

class MeinLieferant(Lieferant):        # Name der Klasse ist Pflicht!

    def preis_fuer(self, auftrag, lage):
        ...                            # Zahl in Euro oder None (= passen)

    def warteposition(self, lage):
        ...                            # Zelle (x, y)

    def auftrag_vergeben(self, auftrag, vergabe, lage):
        ...                            # nur beobachten, nichts zurueckgeben
```

**`auftrag`**: `nr`, `minute`, `restaurant`, `ziel`, `lieferdistanz`;
beim Bieten zusätzlich `eta` (deine Lieferzeit in Minuten), nach der Vergabe
`preis` (der Zuschlagspreis).

**`lage`**: `tag`, `minute`, `position`, `unterwegs`, `queue` (deine offenen
Aufträge), `gegner_positionen` (Stand der letzten Vergabe), `umsatz`, `sprit`,
`gewinn`.

**`vergabe`**: `auftrag_nr`, `gewinner` (`None` = verfallen), `preis`,
`positionen` (alle Lieferanten).

**Regeln für deinen Code:** nur die Python-Standardbibliothek, keine Dateien,
kein Netzwerk, keine Threads. Rechne sparsam: Auf der Plattform darf jeder
einzelne Aufruf deiner Methoden höchstens 2 Sekunden dauern, alle zusammen
höchstens 45 Sekunden (ein normaler Lauf braucht etwa eine Sekunde).
Wirft dein Code einen Fehler oder liefert Unsinn (negativen Preis, Zelle
außerhalb der Stadt), bricht der Lauf ab und du siehst die Fehlermeldung.

## Abgabe und Bewertung

Lade deine `.py`-Datei auf der Kursplattform hoch. Adresse und Zugangscode
bekommt ihr im Kurs. Erlaubt sind **maximal 10 Uploads pro Tag und Gruppe**
und immer nur ein Lauf gleichzeitig; die Gruppen kommen reihum dran. Die
Plattform simuliert 20 Tage gegen die drei Kurs-Bots, mit den geheimen
Serverwerten, und zeigt dir Gewinntabelle, Gewinnverlauf und ein Replay
deiner Fahrten. Am Ende des Kurses treten alle Gruppen im Turnier direkt
gegeneinander an, über 100 Tage und mit neuen Zufallszahlen. Einen einzelnen
Lauf auswendig zu lernen hilft dort nicht.

## Ideen, in aufsteigender Reihenfolge

1. Zähle mit, welche Restaurants wie oft bestellen (ein Dictionary reicht).
2. Warte dort, wo am meisten bestellt wird, statt in der Stadtmitte.
3. Zähle getrennt nach Tageszeit (zum Beispiel je Stunde), wo bestellt wird.
   Warte dort, wo **in der nächsten Stunde** viel los sein wird.
4. Rechne deine **echten** Zusatzkosten je Auftrag aus, statt zu pauschalisieren.
5. Finde die richtige Marge: Zu billig heißt viel fahren für wenig Geld, zu
   teuer heißt keine Aufträge. Verlange mehr, wenn deine Warteschlange voll ist.
6. Beobachte die Zuschlagspreise: Wo kannst du knapp drunter bleiben?
7. Nutze die Gegnerpositionen: Lohnt es sich, ihnen auszuweichen und ein
   Viertel für dich zu beanspruchen?
