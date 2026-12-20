"""Die drei Baseline-Bots des Kurses."""

from __future__ import annotations

import random

from . import regeln
from .lieferant import Lieferant
from .modell import manhattan


class ZufallsBot(Lieferant):
    """Bietet zufaellig, wartet irgendwo. Untere Messlatte."""

    def __init__(self, name: str = "ZufallsBot"):
        super().__init__(name)
        self.rng = random.Random(name)

    def preis_fuer(self, auftrag, lage):
        return round(self.rng.uniform(3.0, 10.0), 2)

    def warteposition(self, lage):
        return (self.rng.randrange(regeln.BREITE),
                self.rng.randrange(regeln.HOEHE))


class GierBot(Lieferant):
    """Kosten plus feste Marge, bleibt stehen, wo er zuletzt geliefert hat."""

    MARGE = 2.5

    def __init__(self, name: str = "GierBot"):
        super().__init__(name)

    def preis_fuer(self, auftrag, lage):
        return round(regeln.SPRIT_JE_ZELLE * auftrag.eta + self.MARGE, 2)

    def warteposition(self, lage):
        return lage.position


class SchlauBot(Lieferant):
    """Beobachtet die Nachfrage; die staerkste Skript-Baseline.

    Drei Ideen, die auch Studierende finden sollen: (1) echte Zusatzkosten
    statt Pauschalen ausrechnen, (2) Marge nach Auslastung und Stosszeit
    staffeln, (3) am Schwerpunkt der beobachteten Nachfrage warten.
    """

    def __init__(self, name: str = "SchlauBot"):
        super().__init__(name)
        self.beobachtet = {}      # Restaurantzelle -> Anzahl Bestellungen
        self.slots = [0] * regeln.ANZAHL_SLOTS   # Bestellungen je Tageszeit

    def preis_fuer(self, auftrag, lage):
        zelle = tuple(auftrag.restaurant)
        self.beobachtet[zelle] = self.beobachtet.get(zelle, 0) + 1
        self.slots[auftrag.minute // regeln.SLOT_MINUTEN] += 1
        if auftrag.eta > 160:
            return None
        start = lage.queue[-1].ziel if lage.queue else lage.position
        zusatz = manhattan(start, auftrag.restaurant) + auftrag.lieferdistanz
        kosten = regeln.SPRIT_JE_ZELLE * zusatz
        marge = 2.2 + 0.8 * len(lage.queue)
        mittel = sum(self.slots) / len(self.slots)
        if mittel > 0 and self.slots[auftrag.minute // regeln.SLOT_MINUTEN] > 1.5 * mittel:
            marge += 0.8
        return round(kosten + marge, 2)

    def warteposition(self, lage):
        if not self.beobachtet:
            return regeln.ZENTRUM
        gesamt = sum(self.beobachtet.values())
        x = round(sum(z[0] * n for z, n in self.beobachtet.items()) / gesamt)
        y = round(sum(z[1] * n for z, n in self.beobachtet.items()) / gesamt)
        return (x, y)


BOT_ARTEN = {
    "zufall": ZufallsBot,
    "gier": GierBot,
    "schlau": SchlauBot,
}
