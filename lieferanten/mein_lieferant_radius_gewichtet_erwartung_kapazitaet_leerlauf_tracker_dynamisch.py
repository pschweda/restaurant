"""Hybrid mit zeitabhängigem Trackergewicht: je älter die zuletzt beobachteten Gegnerpositionen sind, desto stärker zählt der statistische Preis; Radius und Warteposition bleiben unverändert."""
from math import isfinite

from mein_lieferant_radius_gewichtet_erwartung_kapazitaet_leerlauf_tracker import MeinLieferant as HybridTracker


class MeinLieferant(HybridTracker):
    NAME = "RadiusGewichtetErwartungKapazitaetLeerlaufTrackerDynamisch"

    DYNAMISCHES_TRACKER_GEWICHT = True  # False = konstantes TRACKER_GEWICHT
    TRACKER_GEWICHT_FRISCH = 0.90
    TRACKER_GEWICHT_ALT = 0.50
    TRACKER_FRISCH_MINUTEN = 2
    TRACKER_ALT_MINUTEN = 15

    def tracker_gewicht(self, lage):
        if not self.DYNAMISCHES_TRACKER_GEWICHT:
            return super().tracker_gewicht(lage)

        frisch, alt = self.TRACKER_GEWICHT_FRISCH, self.TRACKER_GEWICHT_ALT
        start, ende = self.TRACKER_FRISCH_MINUTEN, self.TRACKER_ALT_MINUTEN
        if not (all(isfinite(w) for w in (frisch, alt, start, ende))
                and 0 <= alt <= frisch <= 1 and 0 <= start < ende):
            raise ValueError("Trackergewichte/Altersgrenzen ungültig.")

        # Jede Vergabe aktualisiert den öffentlichen Positions-Snapshot,
        # auch bei Verfall. Die Zeit seit dem Snapshot ist nur ein
        # Zuverlässigkeitsindikator, keine kalibrierte Fehlerwahrscheinlichkeit.
        letzte = self.konkurrenz.letzte_minute
        if self.konkurrenz.tag != lage.tag or letzte < 0:
            return alt
        alter = max(0, lage.minute - letzte)
        anteil = min(1.0, max(0.0, (alter - start) / (ende - start)))
        return frisch + anteil * (alt - frisch)
