"""Erzeugt die Bestellungen eines Tages.

Die Nachfrage haengt NUR von Seed und Tag ab, nie vom Verhalten der
Lieferanten: Zwei Laeufe mit gleichem Seed sehen exakt dieselben
Bestellungen, egal wer mitspielt.
"""

from __future__ import annotations

import math
import random

from . import regeln
from .modell import Auftrag, manhattan


def _poisson(rng: random.Random, erwartung: float) -> int:
    if erwartung <= 0:
        return 0
    if erwartung > 30:
        # Normal-Naeherung; Knuths Verfahren laeuft bei grossen Raten
        # numerisch gegen die Wand.
        return max(0, round(rng.gauss(erwartung, math.sqrt(erwartung))))
    grenze = math.exp(-erwartung)
    anzahl, produkt = 0, rng.random()
    while produkt > grenze:
        anzahl += 1
        produkt *= rng.random()
    return anzahl


class Nachfrage:
    def __init__(self, parameter: regeln.Marktparameter):
        self.parameter = parameter
        self._umgebungen = {}

    def _umgebung(self, restaurant) -> list:
        """Alle Zielzellen im Lieferradius eines Restaurants."""
        if restaurant not in self._umgebungen:
            radius = self.parameter.lieferradius
            self._umgebungen[restaurant] = [
                (x, y)
                for x in range(regeln.BREITE) for y in range(regeln.HOEHE)
                if 0 < manhattan(restaurant, (x, y)) <= radius
            ]
        return self._umgebungen[restaurant]

    def tagesauftraege(self, rng: random.Random, anzahl_lieferanten: int,
                       start_nr: int) -> list:
        """Alle Bestellungen eines Tages: Liste von (Auftrag, Zahlungsbereitschaft)."""
        p = self.parameter
        erwartung = p.auftraege_je_lieferant * anzahl_lieferanten
        anzahl = _poisson(rng, erwartung)

        slots = list(range(regeln.ANZAHL_SLOTS))
        indizes = list(range(len(p.restaurants)))
        roh = []
        for _ in range(anzahl):
            slot = rng.choices(slots, weights=p.ganglinie)[0]
            minute = slot * regeln.SLOT_MINUTEN + rng.randrange(regeln.SLOT_MINUTEN)
            restaurant = p.restaurants[
                rng.choices(indizes, weights=p.gewichte_im_slot(slot))[0]]
            if p.lieferradius > 0:
                ziel = rng.choice(self._umgebung(restaurant))
            else:
                while True:
                    ziel = (rng.randrange(regeln.BREITE), rng.randrange(regeln.HOEHE))
                    if ziel != restaurant:
                        break
            basis = rng.uniform(p.wtp_basis_min, p.wtp_basis_max)
            zahlungsbereitschaft = basis + p.wtp_je_zelle * manhattan(restaurant, ziel)
            roh.append((minute, restaurant, ziel, zahlungsbereitschaft))

        roh.sort(key=lambda eintrag: eintrag[0])
        ergebnis = []
        for lauf_nr, (minute, restaurant, ziel, wtp) in enumerate(roh):
            auftrag = Auftrag(nr=start_nr + lauf_nr, minute=minute,
                              restaurant=restaurant, ziel=ziel)
            ergebnis.append((auftrag, wtp))
        return ergebnis
