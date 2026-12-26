"""Referenzstrategie: Gebote für alle Aufträge mit ETA-basierten Kosten und 3 Euro fester Marge; Rückkehr zur Stadtmitte, Nachfragehistorie nur zur Auswertung."""
# FINAL PROJECT — FOOD DELIVERY: LOCATION AND PRICING
# University of Duisburg-Essen | Python programming course
#
# OBJECTIVE
# Maximize profit = delivery revenue - total fuel costs.
#
# GAME RULES
# - City: 20 x 20 grid, coordinates 0–19; Manhattan distance.
# - Speed: 1 cell/minute; fuel: EUR 0.05/cell, including idle travel.
# - Each day lasts 720 minutes; delivery radius is at most 8 cells.
# - Customer selects the lowest price + 0.30 * ETA among affordable bids.
# - Customer willingness to pay is hidden; ties are resolved randomly.
# - Orders are appended to a FIFO queue; outstanding deliveries finish
#   after the day ends. Position and learned state persist across days.
# - Choose waiting position at day start and after the last delivery.
#
# REQUIRED INTERFACE
# MeinLieferant(Lieferant)
# preis_fuer(auftrag, lage): return price or None.
# warteposition(lage): return a valid (x, y) cell.
# auftrag_vergeben(auftrag, vergabe, lage): observe every award.
#
# AVAILABLE INFORMATION
# Order: restaurant, ziel, minute, lieferdistanz, eta (pricing only),
# preis (award only).
# Situation: tag, minute, position, queue, gegner_positionen,
# umsatz, sprit, gewinn.
# Award: gewinner, preis, positionen.
#
# DEVELOPMENT OUTLINE
# 1. Establish and benchmark a simple cost-plus reference strategy.
# 2. Learn restaurant demand by time of day from observed orders.
# 3. Optimize waiting positions using demand and repositioning costs.
# 4. Estimate incremental delivery costs and queue opportunity costs.
# 5. Learn competitive pricing from winning bids and rival positions.
# 6. Jointly optimize and validate across different markets.
#
# SUBMISSION AND TESTING
# - One Python file; Python 3.10+; standard library + supplied interface.
# - No file access, network access or threads.
# - Maximum 2 seconds per method call and 45 seconds total.
# - Local comparison: python spiel_lokal.py ../lieferanten/mein_lieferant.py --tage 100
# - Platform: 20 days/run, 10 uploads/group/day; tournament: 100-day markets.
# - Do not hardcode practice-city demand or locations.
# - Presentation: 2027-02-01; code and interview deadline unannounced.
#
# IMPLEMENTATION
#
from lieferspiel import Lieferant, SPRIT_JE_ZELLE, ZENTRUM
from _nachfrage import NachfrageHistorie


class MeinLieferant(Lieferant):
    """Baseline: feste Preisformel, keine dynamische Margenanpassung."""

    # Ursprüngliche Marge von 3 Euro.
    MARGIN = 3.0

    def __init__(self):
        super().__init__("Restaurant")
        # Gemeinsamer Berechnungsbaustein, aber eigener Lernzustand pro Instanz.
        self.nachfrage = NachfrageHistorie()
        # Bisherige Statistiknamen als Referenzen auf dieselben Zähler erhalten.
        self.restaurant_counts = self.nachfrage.restaurant_counts
        self.hourly_counts = self.nachfrage.hourly_counts
        self.orders_observed = 0
        self.orders_awarded = 0
        self.orders_lost = 0
        self.orders_expired = 0
        # Nur eigene Gebote für die spätere Auswertung speichern.
        self.gebote = set()

    def preis_fuer(self, auftrag, lage):
        """Jede Bestellung mit der ursprünglichen Preisformel anbieten."""
        self.gebote.add(auftrag.nr)
        # ETA-basierte Kosten plus feste Marge; keine Winstreak-Berechnung.
        return round(SPRIT_JE_ZELLE * auftrag.eta + self.MARGIN, 2)

    def warteposition(self, lage):
        """Wie in der ursprünglichen Strategie zur Stadtmitte zurückkehren."""
        return ZENTRUM

    def nachfrage_prognose(self, lage):
        """Erwartete Bestellungen je Restaurant und Stunde abrufen."""
        return self.nachfrage.prognose(lage)

    def auftrag_vergeben(self, auftrag, vergabe, lage):
        """Alle Bestellungen beobachten und eigene Gebote auswerten."""
        # Nachfrage immer erfassen, auch bei Nichtgebot oder Verfall.
        self.nachfrage.beobachte(auftrag, lage)
        self.orders_observed += 1

        # Marktweit verfallene Bestellungen getrennt von eigenen Verlusten zählen.
        if vergabe.gewinner is None:
            self.orders_expired += 1

        # Nur Gebote auswerten, die tatsächlich abgegeben wurden.
        if auftrag.nr in self.gebote:
            if vergabe.gewinner == self.name:
                self.orders_awarded += 1
            else:
                self.orders_lost += 1
        self.gebote.discard(auftrag.nr)
