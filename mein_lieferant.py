"""Portable courier baseline for the official food delivery simulator."""
from lieferspiel import Lieferant, SPRIT_JE_ZELLE, ZENTRUM


class MeinLieferant(Lieferant):
    """Cost-plus baseline; observations persist across simulated days."""

    MARGIN = 3.0

    def __init__(self):
        super().__init__("Restaurant")
        self.restaurant_counts = {}
        self.hourly_counts = {}
        self.orders_observed = 0
        self.orders_awarded = 0
        self.orders_expired = 0

    def preis_fuer(self, auftrag, lage):
        """Use the course example's conservative ETA-based cost proxy."""
        return round(SPRIT_JE_ZELLE * auftrag.eta + self.MARGIN, 2)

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
        if vergabe.gewinner is None:
            self.orders_expired += 1
        else:
            self.orders_awarded += 1
