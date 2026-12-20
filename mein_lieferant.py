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
# - Local comparison: python spiel_lokal.py mein_lieferant.py --tage 100
# - Platform: 20 days/run, 10 uploads/group/day; tournament: 100-day markets.
# - Do not hardcode practice-city demand or locations.
# - Presentation: 2027-02-01; code and interview deadline unannounced.
#
# IMPLEMENTATION
#
"""Portable courier baseline for the official food delivery simulator."""
from lieferspiel import Lieferant, SPRIT_JE_ZELLE, ZENTRUM


class MeinLieferant(Lieferant):
    """Cost-plus baseline; observations persist across simulated days."""

    #Marge für die Lieferungen
    MARGIN = 3.0
    ADJUSTED_MARGIN = MARGIN

    #Gewonnene Lieferungen bis zur Preiserhöhung
    WINSTREAK_MIN = 3

    def __init__(self):
        super().__init__("Restaurant")
        self.restaurant_counts = {}
        self.hourly_counts = {}
        self.orders_observed = 0
        self.orders_awarded = 0
        self.orders_lost = 0
        self.orders_expired = 0
        #Zwischenspeicher von Gebotsnummern für die Winstreakermittlung
        self.gebote = set()
        self.winstreak = 0
        self.losestreak = 0

    def preis_fuer(self, auftrag, lage):
        """Use the course example's conservative ETA-based cost proxy."""
        #Erhoeht Margin basierend auf Winstreak
        MULTIPLIER = 0.05

        if self.winstreak >= self.WINSTREAK_MIN:
            self.ADJUSTED_MARGIN *= (1 + MULTIPLIER)

        elif self.losestreak >= 1:
            self.ADJUSTED_MARGIN *= (1 - MULTIPLIER)

        #Aufnahme der Gebotsnummer zur Überprüfung ob das Gebot gewonnen wurde    
        self.gebote.add(auftrag.nr)

        """
        Alter Version von der Winstreakermittlung
        if self.winstreak >= self.WINSTREAK_MIN:
            self.ADJUSTED_MARGIN = self.ADJUSTED_MARGIN * (1+MULTIPLIER) ** (self.winstreak+1 - self.WINSTREAK_MIN)
        elif self.winstreak == 0 and self.orders_awarded > 0:
            self.ADJUSTED_MARGIN = self.ADJUSTED_MARGIN * (1-MULTIPLIER) ** (lose)
        return round(SPRIT_JE_ZELLE * auftrag.eta + self.ADJUSTED_MARGIN, 2)
        """
        
        """
        Archiviert weil es die Leistung verschlechtert
        return round(SPRIT_JE_ZELLE * auftrag.eta + self.ADJUSTED_MARGIN,2)
        """
        return round(SPRIT_JE_ZELLE * auftrag.eta + self.MARGIN,2)
     
    def warteposition(self, lage):
        """Fixed central location for a reproducible reference strategy."""
        return ZENTRUM

    def auftrag_vergeben(self, auftrag, vergabe, lage):
        """Record all observed orders, regardless of bidding outcome."""
        cell = auftrag.restaurant
        hour = auftrag.minute // 60
        self.restaurant_counts[cell] = self.restaurant_counts.get(cell, 0) + 1
        key = (cell, hour)
        self.hourly_counts[key] = self.hourly_counts.get(key, 0) + 1
        self.orders_observed += 1
        
        #Win- und Losestreak Korrektur
        if vergabe.gewinner is None:
            self.orders_expired += 1

        if auftrag.nr in self.gebote:
            if vergabe.gewinner == self.name:
                self.orders_awarded += 1
                self.winstreak += 1
                self.losestreak = 0
            else:
                self.orders_lost += 1
                self.winstreak = 0
                self.losestreak +=1
        self.gebote.discard(auftrag.nr)