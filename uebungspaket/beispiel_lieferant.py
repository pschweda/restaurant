"""Beispiel-Lieferant: ein einfacher Startpunkt.

Kopiere diese Datei und verbessere sie Schritt fuer Schritt. Die Klasse
muss MeinLieferant heissen, denn daran erkennt die Plattform deinen Code.
"""

from lieferspiel import Lieferant, SPRIT_JE_ZELLE, ZENTRUM


class MeinLieferant(Lieferant):

    def __init__(self):
        super().__init__("Beispiel")
        # Alles, was du dir hier merkst, bleibt ueber alle 20 bzw. 100
        # Simulationstage erhalten, zum Beispiel, wo bestellt wird:
        self.gesehene_restaurants = {}

    def preis_fuer(self, auftrag, lage):
        # Mitschreiben, wo Bestellungen entstehen:
        zelle = auftrag.restaurant
        anzahl = self.gesehene_restaurants.get(zelle, 0)
        self.gesehene_restaurants[zelle] = anzahl + 1

        # Einfachster Preis: Fahrtkosten plus feste Marge.
        # auftrag.eta ist deine Lieferzeit in Minuten (= Zellen), falls
        # du den Zuschlag bekommst, inklusive deiner Warteschlange.
        kosten = SPRIT_JE_ZELLE * auftrag.eta
        return kosten + 3.0

    def warteposition(self, lage):
        # Immer zurueck in die Stadtmitte. Das geht besser.
        return ZENTRUM

    def auftrag_vergeben(self, auftrag, vergabe, lage):
        # Hier erfaehrst du nach jeder Vergabe, wer gewonnen hat
        # (vergabe.gewinner, vergabe.preis) und wo alle gerade stehen
        # (vergabe.positionen). Der Beispiel-Lieferant ignoriert das noch.
        pass
