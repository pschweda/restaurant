"""Gewichtete Nachfragepositionierung und Radiusfilter mit reinem ETA-bereinigtem Tracker-Konkurrenzpreis, ohne Marktpreisverteilung, Zielquote oder Stillstandspreisregel."""
from math import ceil

from lieferspiel import ALPHA, SPRIT_JE_ZELLE, manhattan
from mein_lieferant_radius_gewichtet import MeinLieferant as GewichteterRadius
from mein_lieferant_tracker import MeinLieferant as Tracker


class MeinLieferant(GewichteterRadius):
    NAME = "RadiusGewichtetTracker"

    # Identische Positionierungsparameter wie beim Hybrid.
    GEBOTSRADIUS = 8
    FORECAST_MINUTES = 60
    DISTANCE_WEIGHT = 0.2

    # Identische Tracker-Parameter wie beim Hybrid.
    TRACKER_STARTMARGE = 3.0
    TRACKER_LERNRATE = 0.20
    TRACKER_MIN_MARGE = 1.50
    TRACKER_MAX_MARGE = 5.00
    PREISABSTAND = 0.10
    MIN_MARGE = 0.0  # zusätzliche gemeinsame Preisuntergrenze

    def __init__(self):
        super().__init__()
        self.name = self.NAME
        self.konkurrenz = Tracker()
        self.konkurrenz.STARTMARGE = self.TRACKER_STARTMARGE
        self.konkurrenz.LERNRATE = self.TRACKER_LERNRATE

    def warteposition(self, lage):
        self.konkurrenz.warteposition(lage)
        return super().warteposition(lage)

    def preis_fuer(self, auftrag, lage):
        # Standard: aktuelle Position; Varianten können den Bezugspunkt ändern.
        if manhattan(self.abholposition(lage), auftrag.restaurant) > self.GEBOTSRADIUS:
            return None
        self.gebote.add(auftrag.nr)

        # Sprit nur für die neue FIFO-Strecke, nicht für die gesamte ETA.
        start = lage.queue[-1].ziel if lage.queue else lage.position
        kosten = SPRIT_JE_ZELLE * (
            manhattan(start, auftrag.restaurant) + auftrag.lieferdistanz
        )
        wert = self.konkurrenz.konkurrenzwert(auftrag, lage)
        if wert is None:
            marge = self.TRACKER_STARTMARGE
        else:
            richtpreis = wert - ALPHA * auftrag.eta - self.PREISABSTAND
            marge = richtpreis - kosten
        marge = max(self.TRACKER_MIN_MARGE, min(self.TRACKER_MAX_MARGE, marge))
        mindestpreis = ceil((kosten + self.MIN_MARGE) * 100 - 1e-9) / 100
        return max(mindestpreis, round(kosten + marge, 2))

    def auftrag_vergeben(self, auftrag, vergabe, lage):
        super().auftrag_vergeben(auftrag, vergabe, lage)
        self.konkurrenz.name = self.name
        self.konkurrenz.auftrag_vergeben(auftrag, vergabe, lage)
