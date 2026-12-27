"""Gewichteter Radius mit statistischer Kapazitäts-/Stillstandspreisregel und einstellbarer Mischung mit dem ETA-bereinigten Konkurrenzpreis des Trackers."""
from math import ceil, isfinite

from lieferspiel import ALPHA, SPRIT_JE_ZELLE
from mein_lieferant_radius_gewichtet_erwartung_kapazitaet_leerlauf import MeinLieferant as StatistikLeerlauf
from mein_lieferant_tracker import MeinLieferant as Tracker


class MeinLieferant(StatistikLeerlauf):
    NAME = "RadiusGewichtetErwartungKapazitaetLeerlaufTracker"

    # Unveränderte Parameter der aktuellen statistischen Referenz.
    MARGIN = 3.0
    GEBOTSRADIUS = 8
    FORECAST_MINUTES = 60
    DISTANCE_WEIGHT = 0.2
    MIN_BEOBACHTUNGEN = 10
    MIN_MARGE = 0.0  # gemeinsame Preisuntergrenze über den direkten FIFO-Kosten
    KAPAZITAET_ANPASSEN = True
    ZIELQUOTEN_AUSGELASTET = 0.105
    ZIELQUOTEN_FREI = 0.30
    AUSLASTUNG_MINUTEN = 20
    LEERLAUF_MINUTEN = 2

    # 0 = reine Statistik, 1 = reiner Tracker-Richtpreis.
    TRACKER_GEWICHT = 0.75  # Entwicklungsstandard; 1.0 im starken Gegnerfeld testen
    TRACKER_STARTMARGE = 3.0
    TRACKER_LERNRATE = 0.20
    TRACKER_MIN_MARGE = 1.50
    TRACKER_MAX_MARGE = 5.00
    PREISABSTAND = 0.10

    def __init__(self):
        super().__init__()
        self.konkurrenz = Tracker()
        self.konkurrenz.STARTMARGE = self.TRACKER_STARTMARGE
        self.konkurrenz.LERNRATE = self.TRACKER_LERNRATE

    def warteposition(self, lage):
        # Nur den Tracker-Zustand aktualisieren; die eigene Warteposition
        # bleibt nachfragegewichtet. Keine zusätzliche Wartefahrt.
        self.konkurrenz.warteposition(lage)
        return super().warteposition(lage)

    def tracker_gewicht(self, lage):
        """Konstantes Gewicht der Referenz; Varianten können es überschreiben."""
        return self.TRACKER_GEWICHT

    def preis_fuer(self, auftrag, lage):
        statistischer_preis = super().preis_fuer(auftrag, lage)
        if statistischer_preis is None:
            return None  # unveränderter Gebotsradius
        gewicht = self.tracker_gewicht(lage)
        if not isfinite(gewicht) or not 0 <= gewicht <= 1:
            raise ValueError("TRACKER_GEWICHT muss zwischen 0 und 1 liegen.")
        if gewicht == 0:
            return statistischer_preis

        wert = self.konkurrenz.konkurrenzwert(auftrag, lage)
        if wert is None:
            return statistischer_preis  # keine Konkurrenzinformation
        kosten = SPRIT_JE_ZELLE * self.zusatzdistanz(auftrag, lage)
        richtpreis = wert - ALPHA * auftrag.eta - self.PREISABSTAND
        # Tracker-Grenzen gelten nur für dessen Preis-Komponente. Kein
        # zusätzlicher Tracker-Auslastungsaufschlag oder Zufall beim Bieten.
        marge = max(self.TRACKER_MIN_MARGE,
                    min(self.TRACKER_MAX_MARGE, richtpreis - kosten))
        tracker_preis = kosten + marge
        preis = statistischer_preis + gewicht * (tracker_preis - statistischer_preis)
        mindestpreis = ceil((kosten + self.MIN_MARGE) * 100 - 1e-9) / 100
        return max(mindestpreis, round(preis, 2))

    def auftrag_vergeben(self, auftrag, vergabe, lage):
        super().auftrag_vergeben(auftrag, vergabe, lage)
        # Der lokale Loader/Server kann den Lieferantennamen überschreiben.
        self.konkurrenz.name = self.name
        self.konkurrenz.auftrag_vergeben(auftrag, vergabe, lage)
