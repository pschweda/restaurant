"""Ablation: Trackerpreis ohne Marktpreisverteilung."""
from pathlib import Path
from types import SimpleNamespace
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "uebungspaket"))
sys.path.insert(0, str(ROOT / "lieferanten"))
from lieferspiel.modell import Auftrag, Lage, Vergabe
from mein_lieferant_radius_gewichtet import MeinLieferant as Radius
from mein_lieferant_radius_gewichtet_erwartung_kapazitaet_leerlauf_tracker import MeinLieferant as Hybrid
from mein_lieferant_radius_gewichtet_tracker import MeinLieferant


class ReinerTrackerTests(unittest.TestCase):
    def setUp(self):
        self.bot = MeinLieferant()
        self.lage = Lage(1, 100, (10, 10), False, [], {"Gegner": (10, 10)}, 0, 0)
        self.a = Auftrag(123, 100, (10, 10), (12, 10), eta=2)
        self.bot.warteposition(self.lage)

    def test_tracker_preis_und_zeitvorteil(self):
        hybrid = Hybrid()
        hybrid.TRACKER_GEWICHT = 1.0
        hybrid.warteposition(self.lage)
        self.assertFalse(hasattr(self.bot, "marktpreise"))
        self.assertEqual(self.bot.preis_fuer(self.a, self.lage), 3.0)
        self.lage.gegner_positionen = {"Gegner": (14, 10)}
        self.assertEqual(self.bot.preis_fuer(self.a, self.lage), 4.4)
        self.assertEqual(self.bot.preis_fuer(self.a, self.lage), hybrid.preis_fuer(self.a, self.lage))

    def test_fallback_fifo_und_margengrenzen(self):
        self.lage.gegner_positionen = {}
        self.lage.queue = [SimpleNamespace(ziel=(11, 10))]
        self.a.eta = 20
        self.assertEqual(self.bot.preis_fuer(self.a, self.lage), 3.15)
        self.bot.TRACKER_STARTMARGE = 8
        self.assertEqual(self.bot.preis_fuer(self.a, self.lage), 5.15)
        self.bot.MIN_MARGE = 6
        self.assertEqual(self.bot.preis_fuer(self.a, self.lage), 6.15)

    def test_radius_nachfrage_und_lernen(self):
        ref = Radius()
        fern = Auftrag(124, 100, (0, 0), (2, 0), eta=22)
        self.assertIsNone(self.bot.preis_fuer(fern, self.lage))
        self.assertNotIn(fern.nr, self.bot.gebote)
        vergabe = Vergabe(124, "Gegner", 4.0, {"Gegner": (0, 0)})
        for bot in (ref, self.bot):
            bot.auftrag_vergeben(fern, vergabe, self.lage)
        self.assertEqual(self.bot.restaurant_counts, ref.restaurant_counts)
        self.assertEqual(self.bot.warteposition(self.lage), ref.warteposition(self.lage))
        self.assertAlmostEqual(self.bot.konkurrenz.margen[("Gegner", False)], 3.9)

    def test_eigene_preise_nicht_lernen(self):
        self.bot.name = "Du"
        self.bot.preis_fuer(self.a, self.lage)
        self.bot.auftrag_vergeben(self.a, Vergabe(123, "Du", 4.0, {"Du": (10, 10)}), self.lage)
        self.assertEqual(self.bot.orders_awarded, 1)
        self.assertFalse(self.bot.konkurrenz.margen)


if __name__ == "__main__":
    unittest.main()
