"""Reiner ETA-bereinigter Tracker mit gewichteter Nachfragepositionierung und FIFO-Zukunftsradius; keine statistische Preisverteilung oder Kapazitäts-/Stillstandspreisregel."""
from mein_lieferant_radius_gewichtet_tracker import MeinLieferant as ReinerTracker


class MeinLieferant(ReinerTracker):
    NAME = "RadiusGewichtetTrackerZukunft"

    # False = bisheriger Radius um die aktuelle Position.
    ZUKUNFTSPOSITION_AKTIV = True
    GEBOTSRADIUS = 8
    FORECAST_MINUTES = 60
    DISTANCE_WEIGHT = 0.2

    # Alle Preisparameter direkt in dieser Variante einstellbar.
    TRACKER_STARTMARGE = 3.0
    TRACKER_LERNRATE = 0.20
    TRACKER_MIN_MARGE = 1.50
    TRACKER_MAX_MARGE = 5.00
    PREISABSTAND = 0.10
    MIN_MARGE = 0.0

    def abholposition(self, lage):
        if self.ZUKUNFTSPOSITION_AKTIV and lage.queue:
            return lage.queue[-1].ziel
        return super().abholposition(lage)
