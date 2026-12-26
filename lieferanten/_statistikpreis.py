"""Kompakte Marktpreisstatistik und gemeinsame Basis der drei Preisexperimente."""
from math import ceil, isfinite, sqrt
from statistics import NormalDist

from lieferspiel import SPRIT_JE_ZELLE
from mein_lieferant_radius_gewichtet import MeinLieferant as GewichteterRadius


class MarktpreisHistorie:
    """Laufender Mittelwert und Stichprobenvarianz je Lieferdistanzgruppe."""

    def __init__(self):
        self.gruppen = {}

    @staticmethod
    def gruppe(lieferdistanz):
        # 1–2, 3–4, 5–6, 7–8 Zellen usw.; Null separat.
        return (lieferdistanz + 1) // 2

    def beobachte(self, lieferdistanz, preis):
        if preis is None or not isfinite(preis) or preis < 0:
            return
        gruppe = self.gruppe(lieferdistanz)
        n, mittel, m2 = self.gruppen.get(gruppe, (0, 0.0, 0.0))
        # Welford: konstante Speicher- und Laufzeitkosten je Beobachtung.
        n += 1
        delta = preis - mittel
        mittel += delta / n
        m2 += delta * (preis - mittel)
        self.gruppen[gruppe] = (n, mittel, m2)

    def statistik(self, lieferdistanz):
        """(Anzahl, Erwartungswert, Stichprobenvarianz), oder None ohne Historie."""
        werte = self.gruppen.get(self.gruppe(lieferdistanz))
        if werte is None:
            return None
        n, mittel, m2 = werte
        return n, mittel, max(0.0, m2 / (n - 1)) if n > 1 else None


class StatistikPreisLieferant(GewichteterRadius):
    """Unveränderte gewichtete Positionierung, nur neue Gebotsberechnung."""

    NAME = "RadiusGewichtetErwartung"
    PREIS_MODUS = "erwartung"
    ABSCHLAG = 0.10
    MIN_BEOBACHTUNGEN = 10
    MIN_MARGE = 0.0
    KAPAZITAET_ANPASSEN = True
    ZIELQUOTEN_FREI = 0.80
    ZIELQUOTEN_AUSGELASTET = 0.20
    AUSLASTUNG_MINUTEN = 30

    def __init__(self):
        super().__init__()
        self.name = self.NAME
        self.marktpreise = MarktpreisHistorie()

    @staticmethod
    def zusatzdistanz(auftrag, lage):
        start = lage.queue[-1].ziel if lage.queue else lage.position
        return (abs(start[0] - auftrag.restaurant[0])
                + abs(start[1] - auftrag.restaurant[1])
                + auftrag.lieferdistanz)

    def zielwahrscheinlichkeit(self, restarbeit):
        if not self.KAPAZITAET_ANPASSEN:
            return 0.50
        auslastung = min(1.0, max(0.0, restarbeit / self.AUSLASTUNG_MINUTEN))
        return (self.ZIELQUOTEN_FREI
                + auslastung * (self.ZIELQUOTEN_AUSGELASTET - self.ZIELQUOTEN_FREI))

    def preis_fuer(self, auftrag, lage):
        # Referenz prüft den unveränderten Radius und erfasst tatsächlich abgegebene Gebote.
        fallback = super().preis_fuer(auftrag, lage)
        if fallback is None:
            return None
        zusatz = self.zusatzdistanz(auftrag, lage)
        # Auf volle Cent aufrunden, damit das Gebot die direkten Zusatzkosten deckt.
        mindestpreis = ceil((SPRIT_JE_ZELLE * zusatz + self.MIN_MARGE) * 100 - 1e-9) / 100
        statistik = self.marktpreise.statistik(auftrag.lieferdistanz)
        if statistik is None or statistik[0] < self.MIN_BEOBACHTUNGEN:
            return max(fallback, mindestpreis)

        _, mittel, varianz = statistik
        preis = mittel
        if self.PREIS_MODUS == "abschlag":
            preis *= 1 - self.ABSCHLAG
        elif self.PREIS_MODUS == "kapazitaet" and varianz is not None and varianz > 0:
            # Gesamt-ETA minus zusätzlicher Fahrzeit = noch gebundene Arbeitszeit.
            restarbeit = max(0, auftrag.eta - zusatz)
            ziel = self.zielwahrscheinlichkeit(restarbeit)
            # Nur ein statistischer Näherungswert, keine kalibrierte Zuschlagschance.
            ziel = min(0.95, max(0.05, ziel))
            preis = NormalDist(mittel, sqrt(varianz)).inv_cdf(1 - ziel)
        return max(mindestpreis, round(preis, 2))

    def auftrag_vergeben(self, auftrag, vergabe, lage):
        super().auftrag_vergeben(auftrag, vergabe, lage)
        # Fremde Zuschläge auch bei Nichtgeboten erfassen, aber eigene Preise
        # und Verfälle ausschließen: kein künstlicher Rückkopplungseffekt.
        if vergabe.gewinner is not None and vergabe.gewinner != self.name:
            self.marktpreise.beobachte(auftrag.lieferdistanz, vergabe.preis)
