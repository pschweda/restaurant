"""Gegnerspezifische Distanzsteigungen mit Partial Pooling zum Marktmodell und unverändertem Zukunftsradius."""
from _distanztracker import DistanzPreisLieferant


class MeinLieferant(DistanzPreisLieferant):
    NAME = "RadiusGewichtetTrackerZukunftIndividual"

    # Unveränderte Standort- und Preisparameter der Referenz.
    ZUKUNFTSPOSITION_AKTIV = True
    GEBOTSRADIUS = 8
    FORECAST_MINUTES = 60
    DISTANCE_WEIGHT = 0.2
    TRACKER_STARTMARGE = 3.0
    TRACKER_LERNRATE = 0.20
    TRACKER_MIN_MARGE = 1.50
    TRACKER_MAX_MARGE = 5.00
    PREISABSTAND = 0.10
    MIN_MARGE = 0.0

    # Distanzschätzung (Parameter vor Erstellung der Instanz setzen).
    DISTANZMODELL_AKTIV = True  # False: exakte ursprüngliche Preisregel
    INDIVIDUALMODELL = True     # False: nur gemeinsame Marktsteigung
    DISTANZ_MIN_BEOBACHTUNGEN = 20
    DISTANZ_MIN_VAR = 4.0       # Mindestvarianz der Distanzen in Zellen²
    DISTANZ_STEIGUNG_MIN = -0.30  # €/Zelle
    DISTANZ_STEIGUNG_MAX = 0.30
    POOLING_K = 50.0            # nur Individualmodell: Gewicht n/(n+k)
