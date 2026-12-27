"""Hybrid mit FIFO-Zukunftsradius: bei laufenden Aufträgen zählt das letzte Lieferziel statt der aktuellen Position; Preis und Warteposition bleiben unverändert."""
from mein_lieferant_radius_gewichtet_erwartung_kapazitaet_leerlauf_tracker import MeinLieferant as HybridTracker


class MeinLieferant(HybridTracker):
    NAME = "RadiusGewichtetErwartungKapazitaetLeerlaufTrackerZukunft"

    # False = ursprüngliche Radiusregel. Alle Hybridparameter werden geerbt.
    ZUKUNFTSPOSITION_AKTIV = True
    GEBOTSRADIUS = 8

    def abholposition(self, lage):
        if self.ZUKUNFTSPOSITION_AKTIV and lage.queue:
            return lage.queue[-1].ziel
        return super().abholposition(lage)
