"""Tests der separaten Radius-Teststrategie mit der offiziellen Schnittstelle."""
import importlib.util
import pathlib
import sys
import unittest
from types import ModuleType, SimpleNamespace
from unittest.mock import patch

ROOT = pathlib.Path(__file__).resolve().parents[1]
with patch.object(sys, "path", [str(ROOT / "lieferanten"), str(ROOT / "uebungspaket"), *sys.path]):
    from lieferspiel import Auftrag, Vergabe, ZENTRUM
    from mein_lieferant_radius import MeinLieferant


class RadiusTests(unittest.TestCase):
    def setUp(self):
        self.bot = MeinLieferant()
        self.bot.GEBOTSRADIUS = 5
        self.lage = SimpleNamespace(position=(10, 10), tag=1, minute=120)

    def order(self, cell, nr=1, eta=20):
        return Auftrag(nr=nr, minute=120, restaurant=cell, ziel=(10, 11), eta=eta)

    def test_inside_and_boundary_use_original_price(self):
        for nr, cell in enumerate([(10, 10), (12, 12), (13, 12)], 1):
            order = self.order(cell, nr)
            self.assertEqual(self.bot.preis_fuer(order, self.lage), 4.0)
            self.assertIn(nr, self.bot.gebote)

    def test_outside_manhattan_radius_does_not_bid(self):
        order = self.order((13, 13))
        self.assertIsNone(self.bot.preis_fuer(order, self.lage))
        self.assertNotIn(order.nr, self.bot.gebote)

    def test_independent_of_manhattan_export(self):
        # Simuliere eine Kursversion, die nur die bisherigen drei Importe
        # bereitstellt und keine manhattan-Funktion exportiert.
        package = ModuleType("lieferspiel")
        package.Lieferant = MeinLieferant.__bases__[0]
        package.SPRIT_JE_ZELLE = 0.05
        package.ZENTRUM = (10, 10)
        spec = importlib.util.spec_from_file_location(
            "radius_without_manhattan", ROOT / "lieferanten" / "mein_lieferant_radius.py"
        )
        module = importlib.util.module_from_spec(spec)
        with patch.dict(sys.modules, {"lieferspiel": package}), patch.object(sys, "path", [str(ROOT / "lieferanten"), *sys.path]):
            spec.loader.exec_module(module)
            bot = module.MeinLieferant()
            bot.GEBOTSRADIUS = 5
            # Restaurant links und unterhalb des Lieferanten: |−3| + |−2| = 5.
            self.assertEqual(bot.preis_fuer(self.order((7, 8)), self.lage), 4.0)
            # Ein zusätzlicher Schritt überschreitet den Radius.
            self.assertIsNone(bot.preis_fuer(self.order((7, 7), nr=2), self.lage))

    def test_radius_uses_current_position(self):
        order = self.order((1, 1))
        self.assertIsNone(self.bot.preis_fuer(order, self.lage))
        self.lage.position = (1, 2)
        self.assertEqual(self.bot.preis_fuer(order, self.lage), 4.0)

    def test_skipped_orders_do_not_change_streaks(self):
        order = self.order((10, 11))
        self.bot.preis_fuer(order, self.lage)
        self.bot.auftrag_vergeben(order, Vergabe(order.nr, self.bot.name, 4.0, {}), self.lage)
        skipped = self.order((0, 0), 2)
        self.assertIsNone(self.bot.preis_fuer(skipped, self.lage))
        self.bot.auftrag_vergeben(skipped, Vergabe(2, None, None, {}), self.lage)
        self.assertEqual((self.bot.winstreak, self.bot.losestreak), (1, 0))
        self.assertEqual(self.bot.orders_skipped, 1)
        self.assertEqual(self.bot.orders_expired, 1)
        self.assertEqual(self.bot.orders_observed, 2)
        # Auch eine ausgelassene Bestellung muss die Nachfragehistorie beeinflussen.
        self.assertEqual(self.bot.nachfrage_prognose(SimpleNamespace(tag=2, minute=0))[2][(0, 0)], 1.0)
        self.assertFalse(self.bot.gebote)

    def test_lost_bid_counts_and_fixed_margin_does_not_change(self):
        for nr in range(1, 5):
            order = self.order((10, 11), nr)
            self.assertEqual(self.bot.preis_fuer(order, self.lage), 4.0)
            self.bot.auftrag_vergeben(order, Vergabe(nr, "Gegner", 3.0, {}), self.lage)
        self.assertEqual(self.bot.losestreak, 4)
        self.assertEqual(self.bot.orders_lost, 4)
        self.assertFalse(self.bot.gebote)

    def test_wait_modes(self):
        self.lage.position = (2, 3)
        self.assertEqual(self.bot.warteposition(self.lage), ZENTRUM)
        self.bot.WARTE_IM_ZENTRUM = False
        self.assertEqual(self.bot.warteposition(self.lage), (2, 3))


if __name__ == "__main__":
    unittest.main()
