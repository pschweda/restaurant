"""Gewichtete Radiusstrategie mit Winstreak und Kapazitätslimit: 8 Zellen Abholradius, distanzgewichtete 60-Minuten-Standortprognose und 5 % Margenanpassung je Gebot ab zwei Siegen bzw. Verlusten; keine Gebote bei offenen Aufträgen."""

# Nur die bereits für den ursprünglichen Lieferanten benötigten Importe.
from lieferspiel import Lieferant, SPRIT_JE_ZELLE, ZENTRUM
from _nachfrage import NachfrageHistorie
from _standortoptimierung import optimale_warteposition


class MeinLieferant(Lieferant):
    # Symmetrische Schwellen: zwei Siege bzw. zwei Verluste in Folge.
    MARGIN = 3.0
    WINSTREAK_MIN = 2
    LOSESTREAK_MIN = 2
    MULTIPLIER = 0.05

    # Maximale Manhattan-Distanz von der aktuellen Position zum Restaurant.
    GEBOTSRADIUS = 8

    # Maximale Zahl offener Aufträge inklusive der aktiven Lieferung.
    # 1: keine Gebote während einer laufenden Lieferung (Wartefahrten erlaubt).
    MAX_ORDERS = 1

    # Nachfrage in den kommenden 60 Simulationsminuten prognostizieren.
    FORECAST_MINUTES = 60

    # 0.2: mit zunehmender Abholdistanz sinkt die Restaurantbewertung.
    DISTANCE_WEIGHT = 0.2

    def __init__(self):
        super().__init__("RadiusGewichtetWinstreakKapazitaet")
        # Gemeinsamer Berechnungsbaustein, aber eigener Lernzustand pro Instanz.
        self.nachfrage = NachfrageHistorie()
        # Bisherige Statistiknamen als Referenzen auf dieselben Zähler erhalten.
        self.restaurant_counts = self.nachfrage.restaurant_counts
        self.hourly_counts = self.nachfrage.hourly_counts
        self.orders_observed = 0
        self.orders_awarded = 0
        self.orders_lost = 0
        self.orders_expired = 0
        self.orders_skipped = 0
        self.gebote = set()
        # Die dynamische Marge wird über alle Simulationstage fortgeschrieben.
        self.ADJUSTED_MARGIN = self.MARGIN
        self.winstreak = 0
        self.losestreak = 0

    def preis_fuer(self, auftrag, lage):
        """Biete nur, wenn das Restaurant im vorgegebenen Radius liegt."""
        # Kapazität zuerst prüfen, vor der Radiusprüfung und Margenanpassung.
        # lage.queue enthält die aktive Lieferung und alle wartenden Aufträge.
        # Nichtgebote werden wie bisher in auftrag_vergeben beobachtet,
        # ändern aber weder die Gewinn-/Verlustserie noch die Marge.
        if len(lage.queue) >= self.MAX_ORDERS:
            return None

        # Aktuelle Position und Restaurant liegen jeweils als (x, y) vor.
        x_lieferant, y_lieferant = lage.position
        x_restaurant, y_restaurant = auftrag.restaurant

        # Manhattan-Distanz: horizontale und vertikale Zellabstände addieren.
        # abs() verhindert negative Abstände; diagonale Fahrten sind nicht erlaubt.
        # Die Berechnung benötigt keine zusätzliche Funktion aus lieferspiel.
        abholdistanz = abs(x_lieferant - x_restaurant) + abs(y_lieferant - y_restaurant)

        # Außerhalb des Radius kein Gebot abgeben (auch nicht im Gebotsspeicher).
        if abholdistanz > self.GEBOTSRADIUS:
            return None

        # Erst nach der Radiusprüfung die Marge verändern: ein nicht
        # abgegebenes Gebot darf weder Marge noch Serien beeinflussen.
        # Nach Erreichen der jeweiligen Schwelle vor jedem weiteren Gebot
        # die Marge um 5 % anpassen. Multiplikatoren bleiben unverändert.
        if self.winstreak >= self.WINSTREAK_MIN:
            self.ADJUSTED_MARGIN *= 1 + self.MULTIPLIER
        elif self.losestreak >= self.LOSESTREAK_MIN:
            self.ADJUSTED_MARGIN *= 1 - self.MULTIPLIER

        # Nur tatsächlich abgegebene Gebote für die Auswertung speichern.
        self.gebote.add(auftrag.nr)
        return round(SPRIT_JE_ZELLE * auftrag.eta + self.ADJUSTED_MARGIN, 2)

    def warteposition(self, lage):
        # Neue Warteposition aus der gemeinsamen Nachfragehistorie bestimmen.
        # Radius, Prognose und Standortgewicht bleiben wie beim gewichteten Lieferanten.
        return optimale_warteposition(
            self.nachfrage_prognose(lage), lage, self.GEBOTSRADIUS,
            self.DISTANCE_WEIGHT, self.FORECAST_MINUTES, fallback=ZENTRUM,
        )

    def nachfrage_prognose(self, lage):
        """Erwartete Bestellungen je Restaurant und Stunde abrufen."""
        return self.nachfrage.prognose(lage)

    def auftrag_vergeben(self, auftrag, vergabe, lage):
        """Alle Bestellungen beobachten, aber nur eigene Gebote auswerten."""
        # Nachfrage immer erfassen, auch bei Nichtgebot oder Verfall.
        self.nachfrage.beobachte(auftrag, lage)
        self.orders_observed += 1

        if vergabe.gewinner is None:
            self.orders_expired += 1

        if auftrag.nr not in self.gebote:
            self.orders_skipped += 1
            return

        if vergabe.gewinner == self.name:
            self.orders_awarded += 1
            self.winstreak += 1
            self.losestreak = 0
        else:
            self.orders_lost += 1
            self.winstreak = 0
            self.losestreak += 1

        self.gebote.discard(auftrag.nr)
