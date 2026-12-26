"""Radiusstrategie: Gebote nur bis zu 8 Manhattan-Zellen Abholdistanz, mit ETA-basierten Kosten und 3 Euro fester Marge; standardmäßig Warten im Zentrum, alternativ am Lieferort."""

# Nur die bereits für den ursprünglichen Lieferanten benötigten Importe.
from lieferspiel import Lieferant, SPRIT_JE_ZELLE, ZENTRUM
from _nachfrage import NachfrageHistorie


class MeinLieferant(Lieferant):
    # Ursprüngliche Preisformel, keine dynamische Margenanpassung.
    MARGIN = 3.0

    # Maximale Manhattan-Distanz von der aktuellen Position zum Restaurant.
    GEBOTSRADIUS = 8

    # True: bisherige Warteposition (Zentrum), für einen isolierten Radius-Test.
    # False: nach der letzten Lieferung an der aktuellen Position bleiben.
    WARTE_IM_ZENTRUM = True

    def __init__(self):
        super().__init__("Radius")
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
        self.winstreak = 0
        self.losestreak = 0

    def preis_fuer(self, auftrag, lage):
        """Biete nur, wenn das Restaurant im vorgegebenen Radius liegt."""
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

        # Nur tatsächlich abgegebene Gebote für die Auswertung speichern.
        self.gebote.add(auftrag.nr)
        return round(SPRIT_JE_ZELLE * auftrag.eta + self.MARGIN, 2)

    def warteposition(self, lage):
        if self.WARTE_IM_ZENTRUM:
            return ZENTRUM
        return lage.position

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
