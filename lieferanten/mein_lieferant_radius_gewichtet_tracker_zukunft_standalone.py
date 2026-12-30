"""
Strategie:
1. Aus allen beobachteten Bestellungen eine stündliche Nachfrage schätzen.
2. Im Leerlauf zu einer günstigen Warteposition fahren.
3. Nur für Restaurants im Radius des zukünftigen FIFO-Startorts bieten.
4. Preis anhand der geschätzten Konkurrenzpreise und Lieferzeiten setzen.
"""

from math import ceil

from lieferspiel import ALPHA, SPRIT_JE_ZELLE, ZENTRUM, Lieferant, manhattan


# =============================================================================
# 1. LIEFERANT: PARAMETER, GEBOTE UND ÖFFENTLICHE SPIEL-SCHNITTSTELLE
# =============================================================================

class MeinLieferant(Lieferant):
    """Der Kurs lädt diese Klasse und ruft die drei öffentlichen Methoden auf."""

    NAME = "RadiusGewichtetTrackerZukunftStandalone"

    # --- Einstellungen für Standort und Gebotsradius -------------------------
    # True: Radius ab dem Ziel der letzten bereits eingeplanten Lieferung.
    # False: Radius wie beim ursprünglichen Tracker ab der aktuellen Position.
    ZUKUNFTSPOSITION_AKTIV = True
    GEBOTSRADIUS = 8              # maximaler Abholweg in Manhattan-Zellen
    FORECAST_MINUTES = 60         # Nachfragehorizont in Simulationsminuten
    DISTANCE_WEIGHT = 0.2         # je höher, desto wichtiger sind nahe Restaurants

    # --- Einstellungen für die Preisstrategie --------------------------------
    TRACKER_STARTMARGE = 3.0       # Euro: Startwert bei fehlender Preisbeobachtung
    TRACKER_LERNRATE = 0.20        # Gewicht des letzten beobachteten Zuschlags
    TRACKER_MIN_MARGE = 1.50       # Euro: Untergrenze der geschätzten Gebotsmarge
    TRACKER_MAX_MARGE = 5.00       # Euro: Obergrenze der geschätzten Gebotsmarge
    PREISABSTAND = 0.10            # Euro: Abstand unter dem geschätzten Konkurrenzscore
    MIN_MARGE = 0.0                # Euro: zusätzliche absolute Preisuntergrenze

    def __init__(self):
        """Der Lernzustand entsteht einmal und bleibt über alle Spieltage erhalten."""
        super().__init__(self.NAME)

        # Die beiden internen Hilfsklassen stehen weiter unten in derselben Datei.
        self.nachfrage = NachfrageHistorie()
        self.konkurrenz = KonkurrenzTracker(
            self.TRACKER_STARTMARGE, self.TRACKER_LERNRATE
        )

        # Referenzen auf die Nachfragezähler, z. B. für die lokale Auswertung.
        self.restaurant_counts = self.nachfrage.restaurant_counts
        self.hourly_counts = self.nachfrage.hourly_counts

        # Diagnosewerte: Sie ändern weder Preis noch Gebotsentscheidung.
        self.orders_observed = 0
        self.orders_awarded = 0
        self.orders_lost = 0
        self.orders_expired = 0
        self.orders_skipped = 0
        self.gebote = set()
        self.winstreak = 0
        self.losestreak = 0

    # --- 1.1 Zukunftsradius und direkte Zusatzkosten ---------------------------

    def abholposition(self, lage):
        """Bestimme die Position, von der aus der Gebotsradius gemessen wird."""
        if self.ZUKUNFTSPOSITION_AKTIV and lage.queue:
            # FIFO: Neue Aufträge werden hinter alle bereits gewonnenen Aufträge
            # eingereiht. Entscheidend ist daher das letzte Ziel der Queue.
            return lage.queue[-1].ziel
        return lage.position

    def preis_fuer(self, auftrag, lage):
        """Kurs-Callback: Preis in Euro zurückgeben oder mit None nicht bieten."""
        # Schritt 1: Prüfen, ob das Restaurant im Gebotsradius liegt.
        abholdistanz = manhattan(self.abholposition(lage), auftrag.restaurant)
        if abholdistanz > self.GEBOTSRADIUS:
            return None

        # Nur tatsächlich abgegebene Gebote später in der Statistik auswerten.
        self.gebote.add(auftrag.nr)

        # Schritt 2: Zusätzliche Fahrkosten des neuen Auftrags.
        # Bereits gewonnene Aufträge verursachen ohnehin Kosten. Deshalb darf
        # hier nicht die gesamte ETA als neue Fahrtstrecke angesetzt werden.
        # Auch bei deaktiviertem Zukunftsradius bleiben die FIFO-Kosten korrekt.
        start = lage.queue[-1].ziel if lage.queue else lage.position
        zusatzstrecke = manhattan(start, auftrag.restaurant) + auftrag.lieferdistanz
        kosten = SPRIT_JE_ZELLE * zusatzstrecke

        # Schritt 3: Den kleinsten geschätzten Konkurrenzscore ermitteln.
        # Der Motor bevorzugt unter zahlbaren Angeboten:
        #     Score = Preis + ALPHA * ETA.
        # ALPHA (0,30 Euro/Minute) ist eine öffentliche Konstante des Kurses.
        wert = self.konkurrenz.konkurrenzwert(auftrag, lage)
        if wert is None:
            # Ohne Konkurrenzpositionen ist keine Vergleichsschätzung möglich.
            marge = self.TRACKER_STARTMARGE
        else:
            # Eigene ETA enthält bereits alle noch ausstehenden Lieferungen.
            # Bei einem Zeitvorteil können wir mehr verlangen, bei einem
            # Zeitnachteil weniger. Der Preisabstand dient als Unterbietungspuffer.
            richtpreis = wert - ALPHA * auftrag.eta - self.PREISABSTAND
            marge = richtpreis - kosten

        # Schritt 4: Die Marge begrenzen und wieder die eigenen Kosten addieren.
        # Die Untergrenze kann dazu führen, dass der geschätzte beste Gegner
        # nicht unterboten wird; wir akzeptieren bewusst, dass das Gebot verlieren kann.
        marge = max(self.TRACKER_MIN_MARGE, min(self.TRACKER_MAX_MARGE, marge))

        # Schritt 5: Zusätzliche Kostenuntergrenze auf volle Cent aufrunden.
        # Der kleine Term fängt Rundungsartefakte von Gleitkommazahlen ab.
        mindestpreis = ceil((kosten + self.MIN_MARGE) * 100 - 1e-9) / 100
        return max(mindestpreis, round(kosten + marge, 2))

    # --- 1.2 Nachfragebasierte Warteposition -----------------------------------

    def nachfrage_prognose(self, lage):
        """Erwartete Bestellungen je Restaurant und Stunde aus der Historie."""
        return self.nachfrage.prognose(lage)

    def warteposition(self, lage):
        """Kurs-Callback: Zu Tagesbeginn und nach der letzten Lieferung."""
        # Tourstatus bei Tageswechsel zurücksetzen, gelernte Margen behalten.
        self.konkurrenz.warteposition(lage)

        # Im Leerlauf die nachfragegewichtete Warteposition optimieren.
        return optimale_warteposition(
            self.nachfrage_prognose(lage), lage, self.GEBOTSRADIUS,
            self.DISTANCE_WEIGHT, self.FORECAST_MINUTES, fallback=ZENTRUM,
        )

    # --- 1.3 Aus Vergaben lernen ------------------------------------------------

    def auftrag_vergeben(self, auftrag, vergabe, lage):
        """Kurs-Callback: Jede Bestellung beobachten, auch ohne eigenes Gebot."""
        # Für Nachfrageprognose zählen alle Bestellungen, nicht nur gewonnene.
        self.nachfrage.beobachte(auftrag, lage)
        self.orders_observed += 1
        if vergabe.gewinner is None:
            self.orders_expired += 1

        # Eigene Gebotsstatistik aktualisieren; Streaks sind reine Diagnose.
        if auftrag.nr not in self.gebote:
            self.orders_skipped += 1
        else:
            if vergabe.gewinner == self.name:
                self.orders_awarded += 1
                self.winstreak += 1
                self.losestreak = 0
            else:
                self.orders_lost += 1
                self.winstreak = 0
                self.losestreak += 1
            self.gebote.discard(auftrag.nr)

        # Der Kurs kann den Namen des Lieferanten beim Laden überschreiben.
        # Eigene Zuschläge sollen nicht in die geschätzten Fremdmargen eingehen.
        self.konkurrenz.name = self.name
        self.konkurrenz.auftrag_vergeben(auftrag, vergabe, lage)


# =============================================================================
# 2. NACHFRAGEHISTORIE: EMPIRISCHER ERWARTUNGSWERT JE RESTAURANT UND STUNDE
# =============================================================================

class NachfrageHistorie:
    """Lernt die stündliche Bestellhäufigkeit aus öffentlichen Aufträgen."""

    STUNDEN_PRO_TAG = 12  # ein Spieltag umfasst 720 Minuten

    def __init__(self):
        # Kumulierte Zähler über alle Tage, plus getrennte Zähler für heute.
        self.restaurant_counts = {}
        self.hourly_counts = {}
        self.statistik_tag = None
        self.tages_counts = {}

    def beobachte(self, auftrag, lage):
        """Zähle eine beobachtete Bestellung, auch wenn sie verfällt."""
        if self.statistik_tag != lage.tag:
            # Nur die Tageszähler zurücksetzen, die Gesamthistorie behalten.
            self.tages_counts = {}
            self.statistik_tag = lage.tag

        restaurant = tuple(auftrag.restaurant)
        stunde = auftrag.minute // 60
        key = (restaurant, stunde)

        self.restaurant_counts[restaurant] = self.restaurant_counts.get(restaurant, 0) + 1
        self.hourly_counts[key] = self.hourly_counts.get(key, 0) + 1
        self.tages_counts[key] = self.tages_counts.get(key, 0) + 1

    def prognose(self, lage):
        """Berechne: Bestellungen / Anzahl vollständig beobachteter Stunden."""
        prognose = {}
        for stunde in range(self.STUNDEN_PRO_TAG):
            prognose[stunde] = {}

            # Vergangene Tage zählen auch bei null Bestellungen. Heute zählt
            # eine Stunde erst ab ihrem Ende als vollständige Beobachtung.
            perioden = lage.tag - 1
            abgeschlossen = lage.minute >= (stunde + 1) * 60
            if abgeschlossen:
                perioden += 1

            for restaurant in self.restaurant_counts:
                key = (restaurant, stunde)
                anzahl = self.hourly_counts.get(key, 0)

                # Angefangene Stunden nicht als vollständige Stunden behandeln.
                if not abgeschlossen and self.statistik_tag == lage.tag:
                    anzahl -= self.tages_counts.get(key, 0)

                # None = noch keine vollständige Beobachtungsperiode,
                # 0.0 = beobachtet, aber in diesen Perioden keine Bestellungen.
                prognose[stunde][restaurant] = anzahl / perioden if perioden else None

        return prognose


# =============================================================================
# 3. STANDORTOPTIMIERUNG: NACHFRAGE IM ZEITFENSTER UND RADIUSBEWERTUNG
# =============================================================================

def nachfrage_im_zeitfenster(prognose, minute, prognose_minuten):
    """Schätze Bestellungen im nächsten Zeitfenster je Restaurant."""
    start = max(0, minute)
    # Nach dem Ende des Spieltages gehen keine neuen Bestellungen mehr ein.
    ende = min(720, start + prognose_minuten)
    nachfrage = {}

    for stunde, restaurants in prognose.items():
        # Anteil der jeweiligen Stunde im Prognosefenster bestimmen.
        # Beispiel: Minute 50 + 60 Minuten = 10 Minuten der ersten und
        # 50 Minuten der zweiten Stunde.
        minuten = max(0, min(ende, (stunde + 1) * 60) - max(start, stunde * 60))
        if not minuten:
            continue
        for restaurant, erwartung in restaurants.items():
            if erwartung is not None:
                nachfrage[restaurant] = nachfrage.get(restaurant, 0.0) + erwartung * minuten / 60

    return nachfrage


def optimale_warteposition(prognose, lage, radius, distanzgewicht,
                           prognose_minuten, fallback):
    """Wähle die Zelle mit der höchsten distanzgewichteten erwarteten Nachfrage."""
    nachfrage = nachfrage_im_zeitfenster(prognose, lage.minute, prognose_minuten)

    # Am Tagesende keine unnötigen Leerfahrten verursachen.
    if lage.minute >= 720:
        return lage.position
    # Kaltstart ohne positives Nachfragesignal: zurück zur bekannten Mitte.
    if not any(wert > 0 for wert in nachfrage.values()):
        return fallback

    # Das offizielle Übungsraster hat 20 x 20 Zellen. Für jede Zelle wird
    # ein Score berechnet, Restaurants außerhalb des Gebotsradius zählen nicht.
    scores = [[0.0] * 20 for _ in range(20)]
    for (rx, ry), erwartung in nachfrage.items():
        if erwartung <= 0:
            continue
        # Nur die Manhattan-Raute um das Restaurant durchlaufen; das spart
        # Berechnung gegenüber einer vollständigen Distanzprüfung je Zelle.
        for x in range(max(0, rx - radius), min(19, rx + radius) + 1):
            rest = radius - abs(x - rx)
            for y in range(max(0, ry - rest), min(19, ry + rest) + 1):
                d = abs(x - rx) + abs(y - ry)
                # Hohe Nachfrage bevorzugen, weit entfernte Restaurants abwerten.
                scores[x][y] += erwartung / (1 + distanzgewicht * d)

    # Maximum: erst Score, dann kürzester Weg ab aktueller Position, danach
    # kleinste x-/y-Koordinate für deterministische Gleichstände.
    return max(((x, y) for x in range(20) for y in range(20)),
               key=lambda p: (round(scores[p[0]][p[1]], 12),
                              -manhattan(lage.position, p), -p[0], -p[1]))


# =============================================================================
# 4. KONKURRENZTRACKER: LIEFERZEITEN SCHÄTZEN UND MARGEN LERNEN
# =============================================================================

class KonkurrenzTracker:
    """Schätzt den besten Konkurrenzscore aus sichtbaren Vergaben.

    Verlorene Gebote, genaue laufende Routen und Zahlungsbereitschaft sind
    unbekannt. Die Schätzung ist daher kein garantierter Zuschlagspreis.
    """

    def __init__(self, startmarge, lernrate):
        # Parameter wie im ursprünglichen Tracker zum Start übernehmen.
        self.STARTMARGE = startmarge
        self.LERNRATE = lernrate
        self.name = None
        self.margen = {}         # (Lieferantenname, bereits beschäftigt) -> Marge
        self.tracker = {}        # zuletzt beobachtete Tourdaten je Lieferant
        self.eigene_zeiten = {}  # eigene Zeitdaten, nur zu Diagnosezwecken
        self.tag = None
        self.letzte_minute = -1

    def warteposition(self, lage):
        """Setze beendete Touren am Tageswechsel zurück, nicht die Margen."""
        self.eigene_zeiten.clear()
        if lage.tag != self.tag:
            self.tag = lage.tag
            self.tracker.clear()
            self.letzte_minute = -1

    def konkurrenzwert(self, auftrag, lage):
        """Berechne das Minimum der geschätzten Konkurrenzscores."""
        bester_wert = None
        for name, position in lage.gegner_positionen.items():
            tour = self.tracker.get(name)

            # War die letzte bekannte Tour beim Positionsbericht noch aktiv,
            # verwenden wir ihr Ziel als künftigen Startort und schätzen die
            # verbleibende Zeit. Sonst nutzen wir die zuletzt gemeldete Zelle.
            # Zwischenzeitliche Leerfahrten sind nicht sichtbar.
            if tour is not None and tour["frei_ab"] > self.letzte_minute:
                startort = tour["ziel"]
                restzeit = max(0, tour["frei_ab"] - lage.minute)
            else:
                startort = position
                restzeit = 0

            strecke = manhattan(startort, auftrag.restaurant) + auftrag.lieferdistanz
            eta = restzeit + strecke
            belegt = restzeit > 0

            # Getrennte Margenschätzungen für freie und beschäftigte Gegner.
            # Fehlen Daten für den jeweiligen Zustand, den anderen Zustand
            # bzw. den konfigurierten Startwert verwenden.
            marge = self.marge_schaetzen(name, belegt, strecke)

            # Gegnerisches Gebot und Zeitkosten analog zum Spielscore schätzen.
            preis = max(0.0, SPRIT_JE_ZELLE * strecke + marge)
            wert = preis + ALPHA * eta
            if bester_wert is None or wert < bester_wert:
                bester_wert = wert

        return bester_wert  # None, falls keine Gegnerposition bekannt ist

    def marge_schaetzen(self, name, belegt, strecke):
        """Konstante gegnerspezifische Marge; Distanzvarianten erweitern diese Regel."""
        marge = self.margen.get((name, belegt))
        if marge is None:
            marge = self.margen.get((name, not belegt), self.STARTMARGE)
        return marge

    def auftrag_vergeben(self, auftrag, vergabe, lage):
        """Aktualisiere Touren und lerne fremde Margen aus Zuschlagspreisen."""
        name = vergabe.gewinner
        self.letzte_minute = lage.minute
        if name is None:
            # Auch ein Verfall aktualisiert die Zeit des Positionsberichts,
            # liefert aber keinen neuen Zuschlag und keine Preisbeobachtung.
            return

        # Der Kurs meldet den Siegerpreis und dessen Position, aber keine ETA.
        # Bei einer laufenden Tour wird der neue Auftrag am bisherigen Ziel
        # und erst nach dem geschätzten Ende der Queue begonnen.
        position = vergabe.positionen[name]
        vorher = self.tracker.get(name)
        beschaeftigt = vorher is not None and vorher["frei_ab"] > lage.minute
        if beschaeftigt:
            start = vorher["frei_ab"]
            startort = vorher["ziel"]
        else:
            start = lage.minute
            startort = position

        # Eine Manhattan-Zelle entspricht einer Fahrminute.
        strecke = manhattan(startort, auftrag.restaurant) + auftrag.lieferdistanz
        ende = start + strecke
        self.tracker[name] = {
            "restaurant": auftrag.restaurant,
            "ziel": auftrag.ziel,
            "preis": vergabe.preis,
            "lieferzeit": ende - lage.minute,
            "frei_ab": ende,
        }

        # Eigene Zuschläge dienen nur zur Diagnose, nicht als Fremdpreissignal.
        if name == self.name:
            self.eigene_zeiten[auftrag.nr] = (start, ende)
            return

        # Beobachtete Marge = Gewinnerpreis minus geschätzte direkte Fahrtkosten.
        beobachtet = vergabe.preis - SPRIT_JE_ZELLE * strecke
        self.fremdmarge_beobachten(name, beschaeftigt, strecke, beobachtet)

    def fremdmarge_beobachten(self, name, beschaeftigt, strecke, beobachtet):
        """Bisherige Margenglättung; Distanzvarianten lernen zusätzlich die Strecke."""
        schluessel = (name, beschaeftigt)

        # Exponentielle Glättung. Die erste Beobachtung wird direkt übernommen,
        # danach gilt: neue Schätzung = alte + Lernrate * (beobachtet - alte).
        bisher = self.margen.get(schluessel, beobachtet)
        self.margen[schluessel] = bisher + self.LERNRATE * (beobachtet - bisher)
