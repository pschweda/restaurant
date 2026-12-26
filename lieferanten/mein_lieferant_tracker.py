"""Lieferant_Tracker für das Food-Delivery-Projekt.

Die Datei kann direkt in den Ordner lieferanten/ kopiert werden.
Die Klasse muss für das Übungspaket MeinLieferant heißen.
"""

from math import exp
from random import Random

from lieferspiel import ALPHA, SPRIT_JE_ZELLE, Lieferant, manhattan


class MeinLieferant(Lieferant):
    # Wahrscheinlichkeiten pro neuer Bestellung, keine garantierten Zuschläge.
    CHANCE_START = 0.105
    CHANCE_FREI = 0.40
    BREITE = 0.40          # Breite der halben Gaußkurve
    ZUFALLSSTART = 42      # Gleiche Zufallsfolge für vergleichbare Testläufe

    # Frei gewählte Startwerte in Euro, mit denen man experimentieren kann.
    STARTMARGE = 3.00      # Erste Schätzung für unbekannte Mitbewerber
    MIN_MARGE = 1.50       # Mindestens so viel über den zusätzlichen Spritkosten
    MAX_MARGE = 5.00       # Grenze der Grundmarge vor dem Zeitaufschlag
    MAX_AUFSCHLAG = 1.50   # Zu Beginn eines laufenden Auftrags
    PREISABSTAND = 0.10    # Puffer unter dem geschätzten Konkurrenzwert
    LERNRATE = 0.20        # Gewicht des neuesten beobachteten Zuschlags

    def __init__(self):
        super().__init__("Lieferant_Tracker")
        self.zufall = Random(self.ZUFALLSSTART)
        self.margen = {}          # (Name, schon beschäftigt) -> geschätzte Marge
        self.tracker = {}         # Name -> Daten des letzten Zuschlags am Tag
        self.eigene_zeiten = {}   # Auftragsnummer -> (Start, Ende)
        self.tag = None
        self.letzte_minute = -1

    def warteposition(self, lage):
        """Tagesbeginn oder alle eigenen Aufträge ausgeliefert."""
        self.eigene_zeiten.clear()
        if lage.tag != self.tag:
            # Über Nacht werden alle Lieferungen beendet. Preiswissen behalten.
            self.tag = lage.tag
            self.tracker.clear()
            self.letzte_minute = -1
        return lage.position  # Keine Leerfahrt zu einer Warteposition.

    def verfuegbarkeit(self, lage):
        """Halbe Glockenkurve von 0 bei Fahrtbeginn bis 1 bei Fahrtende."""
        if not lage.queue:
            return 1.0

        # Das erste Element ist die laufende Lieferung. Ein Folgeauftrag
        # beginnt erst nach ihr, selbst wenn wir ihn schon früher gewinnen.
        aktuell = lage.queue[0]
        start, ende = self.eigene_zeiten[aktuell.nr]
        dauer = max(1, ende - start)
        restanteil = (ende - lage.minute) / dauer
        restanteil = max(0.0, min(1.0, restanteil))

        # Normierung sorgt für exakte Endpunkte auch bei kurzen Fahrten.
        glocke = exp(-0.5 * (restanteil / self.BREITE) ** 2)
        anfang = exp(-0.5 * (1.0 / self.BREITE) ** 2)
        return (glocke - anfang) / (1.0 - anfang)

    def konkurrenzwert(self, auftrag, lage):
        """Kleinsten erwarteten Wert aus Preis und Lieferzeit schätzen."""
        bester_wert = None
        for name, position in lage.gegner_positionen.items():
            tour = self.tracker.get(name)
            # Lief die Tour beim letzten Positionsbericht noch, ist das Ziel
            # der beste bekannte Startort. Sonst nutzen wir die gemeldete Zelle.
            # Leerfahrten seit diesem Bericht sind für uns nicht sichtbar.
            if tour is not None and tour["frei_ab"] > self.letzte_minute:
                startort = tour["ziel"]
                restzeit = max(0, tour["frei_ab"] - lage.minute)
            else:
                startort = position
                restzeit = 0

            strecke = manhattan(startort, auftrag.restaurant) + auftrag.lieferdistanz
            eta = restzeit + strecke
            # Für eine unbekannte Auslastung zunächst den anderen Fall nutzen.
            belegt = restzeit > 0
            marge = self.margen.get((name, belegt))
            if marge is None:
                marge = self.margen.get((name, not belegt), self.STARTMARGE)
            preis = max(0.0, SPRIT_JE_ZELLE * strecke + marge)
            wert = preis + ALPHA * eta
            if bester_wert is None or wert < bester_wert:
                bester_wert = wert
        return bester_wert

    def preis_fuer(self, auftrag, lage):
        """Zuerst über das Bieten entscheiden, danach den Preis berechnen."""
        frei = self.verfuegbarkeit(lage)
        chance = self.CHANCE_START + (self.CHANCE_FREI - self.CHANCE_START) * frei
        if self.zufall.random() >= chance:
            return None

        # Die Kosten beziehen sich nur auf den neuen Weg. Die Lieferzeit
        # auftrag.eta enthält auch alle vorher anstehenden Lieferungen.
        startort = lage.queue[-1].ziel if lage.queue else lage.position
        zusatzweg = manhattan(startort, auftrag.restaurant) + auftrag.lieferdistanz
        kosten = SPRIT_JE_ZELLE * zusatzweg

        wert = self.konkurrenzwert(auftrag, lage)
        if wert is None:
            grundmarge = self.STARTMARGE
        else:
            # Jede Minute Zeitvorteil erlaubt 0,30 Euro mehr beim Preis.
            richtpreis = wert - ALPHA * auftrag.eta - self.PREISABSTAND
            grundmarge = max(self.MIN_MARGE, min(self.MAX_MARGE, richtpreis - kosten))

        # Der Aufschlag sinkt mit dem Fortschritt der laufenden Lieferung.
        # Der Endpreis hängt zusätzlich von Strecke und Konkurrenz ab.
        aufschlag = self.MAX_AUFSCHLAG * (1.0 - frei)
        return round(kosten + grundmarge + aufschlag, 2)

    def auftrag_vergeben(self, auftrag, vergabe, lage):
        """Jeden Zuschlag beobachten, auch wenn wir selbst ausgesetzt haben."""
        name = vergabe.gewinner
        self.letzte_minute = lage.minute
        if name is None:
            return  # Bestellung verfallen

        # Die Vergabe enthält keinen ETA-Wert des Gewinners. Sein neuer
        # Auftrag wird hinter ALLE bisherigen Lieferungen eingereiht.
        position = vergabe.positionen[name]
        vorher = self.tracker.get(name)
        beschaeftigt = vorher is not None and vorher["frei_ab"] > lage.minute
        if beschaeftigt:
            start = vorher["frei_ab"]
            startort = vorher["ziel"]
        else:
            start = lage.minute
            startort = position

        strecke = manhattan(startort, auftrag.restaurant) + auftrag.lieferdistanz
        ende = start + strecke
        self.tracker[name] = {
            "restaurant": auftrag.restaurant,
            "ziel": auftrag.ziel,
            "preis": vergabe.preis,
            "lieferzeit": ende - lage.minute,  # einschließlich früherer Aufträge
            "frei_ab": ende,
        }

        if name == self.name:
            self.eigene_zeiten[auftrag.nr] = (start, ende)
            return

        # Aus dem Zuschlagspreis die Marge nach direkten Fahrtkosten lernen.
        # Getrennte Schätzungen für freie und bereits beschäftigte Fahrer.
        beobachtet = vergabe.preis - SPRIT_JE_ZELLE * strecke
        schluessel = (name, beschaeftigt)
        bisher = self.margen.get(schluessel, beobachtet)
        self.margen[schluessel] = bisher + self.LERNRATE * (beobachtet - bisher)
