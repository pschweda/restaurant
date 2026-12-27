"""Gewichtete Radiusstrategie: Gebote bis 8 Zellen Abholdistanz bei 3 Euro fester Marge; Warteposition maximiert die historische Nachfrageprognose für 60 Minuten, wobei nähere Restaurants stärker zählen (Gewicht 0,2)."""

# Nur die bereits für den ursprünglichen Lieferanten benötigten Importe.
from lieferspiel import Lieferant, SPRIT_JE_ZELLE, ZENTRUM
from _nachfrage import NachfrageHistorie
from _standortoptimierung import optimale_warteposition


class MeinLieferant(Lieferant):
    # Ursprüngliche Preisformel, keine dynamische Margenanpassung.
    MARGIN = 3.0

    # Maximale Manhattan-Distanz von der aktuellen Position zum Restaurant.
    GEBOTSRADIUS = 8

    # Nachfrage in den kommenden 60 Simulationsminuten prognostizieren.
    FORECAST_MINUTES = 60

    # 0.2: mit zunehmender Abholdistanz sinkt die Restaurantbewertung.
    DISTANCE_WEIGHT = 0.2

    def __init__(self):
        super().__init__("RadiusGewichtet")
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

    def abholposition(self, lage):
        """Bezugspunkt des Gebotsradius; Standard bleibt die aktuelle Position."""
        return lage.position

    def preis_fuer(self, auftrag, lage):
        """Biete nur, wenn das Restaurant im vorgegebenen Radius liegt."""
        # Aktuelle Position und Restaurant liegen jeweils als (x, y) vor.
        x_lieferant, y_lieferant = self.abholposition(lage)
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
        # Neue Warteposition aus der gemeinsamen Nachfragehistorie bestimmen.
        # Radius und Preisregel bleiben wie beim ursprünglichen Radius-Lieferanten.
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
