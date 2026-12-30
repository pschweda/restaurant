"""Reiner Tracker: FIFO-Zukunftsradius als einziger strategischer Unterschied."""
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "uebungspaket"))
sys.path.insert(0, str(ROOT / "lieferanten"))
from lieferspiel.modell import Auftrag, Lage, Vergabe
from mein_lieferant_radius_gewichtet_tracker import MeinLieferant as Referenz
from mein_lieferant_radius_gewichtet_tracker_zukunft import MeinLieferant


class ReinerTrackerZukunftTests(unittest.TestCase):
    def setUp(self):
        self.ref = Referenz()
        self.bot = MeinLieferant()
        self.lage = Lage(1, 100, (10, 10), False, [], {"Gegner": (10, 10)}, 0, 0)
        self.a = Auftrag(123, 100, (10, 10), (12, 10), eta=2)
        for bot in (self.ref, self.bot):
            bot.warteposition(self.lage)

    def test_fifo_radius_beide_richtungen(self):
        self.lage.queue = [Auftrag(1, 90, (9, 10), (4, 10)),
                           Auftrag(2, 95, (3, 10), (0, 10))]
        nahe_zukunft = Auftrag(124, 100, (1, 10), (1, 12), eta=15)
        self.assertIsNone(self.ref.preis_fuer(nahe_zukunft, self.lage))
        self.assertIsNotNone(self.bot.preis_fuer(nahe_zukunft, self.lage))
        self.assertIn(124, self.bot.gebote)
        self.a.eta = 24
        self.assertIsNotNone(self.ref.preis_fuer(self.a, self.lage))
        self.assertIsNone(self.bot.preis_fuer(self.a, self.lage))
        self.assertNotIn(123, self.bot.gebote)

    def test_frei_und_deaktiviert_gleich(self):
        self.assertEqual(self.ref.preis_fuer(self.a, self.lage),
                         self.bot.preis_fuer(self.a, self.lage))
        self.lage.queue = [Auftrag(1, 95, (3, 10), (0, 10))]
        self.a.eta = 24
        self.bot.ZUKUNFTSPOSITION_AKTIV = False
        self.assertEqual(self.ref.preis_fuer(self.a, self.lage),
                         self.bot.preis_fuer(self.a, self.lage))

    def test_radius_und_preisparameter(self):
        self.lage.queue = [Auftrag(1, 95, (3, 10), (0, 10))]
        self.a.eta = 24
        self.bot.GEBOTSRADIUS = 10
        self.assertEqual(self.ref.preis_fuer(self.a, self.lage),
                         self.bot.preis_fuer(self.a, self.lage))
        self.lage.gegner_positionen = {}
        self.bot.TRACKER_STARTMARGE = 4
        self.assertEqual(self.bot.preis_fuer(self.a, self.lage), 4.60)
        self.assertFalse(hasattr(self.bot, "marktpreise"))

    def test_lernen_und_warteposition_unveraendert(self):
        vergabe = Vergabe(123, "Gegner", 4.0, {"Gegner": (10, 10)})
        for bot in (self.ref, self.bot):
            bot.auftrag_vergeben(self.a, vergabe, self.lage)
        self.assertEqual(self.ref.konkurrenz.margen, self.bot.konkurrenz.margen)
        self.assertEqual(self.ref.restaurant_counts, self.bot.restaurant_counts)
        self.assertEqual(self.ref.warteposition(self.lage), self.bot.warteposition(self.lage))
        self.assertNotEqual(self.ref.name, self.bot.name)


if __name__ == "__main__":
    unittest.main()
