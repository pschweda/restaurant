"""Regressionstests für die ausgelagerte historische Winstreak-Strategie."""
import importlib.util
import pathlib
import sys
import types
import unittest
from unittest.mock import patch


class WinstreakTests(unittest.TestCase):
    def setUp(self):
        # Nur die öffentlichen Basiskomponenten der Kursschnittstelle nachbilden.
        class MockLieferant:
            def __init__(self, name):
                self.name = name

        mock = types.ModuleType("lieferspiel")
        mock.Lieferant = MockLieferant
        mock.SPRIT_JE_ZELLE = 0.05
        mock.ZENTRUM = (10, 10)
        path = pathlib.Path(__file__).resolve().parents[1] / "lieferanten" / "mein_lieferant_winstreak.py"
        spec = importlib.util.spec_from_file_location("winstreak_under_test", path)
        module = importlib.util.module_from_spec(spec)
        with patch.dict(sys.modules, {"lieferspiel": mock}), patch.object(sys, "path", [str(path.parent), *sys.path]):
            spec.loader.exec_module(module)
        self.bot = module.MeinLieferant()
        self.nr = 0

    def bid(self, winner):
        # Einen vollständigen Gebots- und Vergabezyklus simulieren.
        self.nr += 1
        order = types.SimpleNamespace(nr=self.nr, eta=10, restaurant=(2, 3), minute=120)
        preis = self.bot.preis_fuer(order, None)
        self.bot.auftrag_vergeben(order, types.SimpleNamespace(gewinner=winner), types.SimpleNamespace(tag=1, minute=120))
        return preis

    def test_wins_then_losses_change_actual_price(self):
        # Erst das Gebot nach dem dritten Sieg wird teurer.
        self.assertEqual([self.bid(self.bot.name) for _ in range(3)], [3.5] * 3)
        self.assertEqual(self.bid(self.bot.name), 3.65)
        self.assertEqual(self.bid("Gegner"), 3.81)
        self.assertAlmostEqual(self.bot.ADJUSTED_MARGIN, 3.0 * 1.05**2)
        self.assertEqual(self.bid(None), 3.64)
        self.assertEqual(self.bot.losestreak, 2)
        self.assertEqual(self.bot.orders_expired, 1)
        self.assertEqual(self.bot.orders_lost, 2)

    def test_first_loss_changes_next_price(self):
        self.assertEqual(self.bid("Gegner"), 3.5)
        self.assertEqual(self.bid(self.bot.name), 3.35)
        self.assertEqual(self.bot.winstreak, 1)
        self.assertEqual(self.bot.losestreak, 0)
        self.assertEqual(self.bot.warteposition(None), (10, 10))
        self.assertEqual(self.bot.gebote, set())


if __name__ == "__main__":
    unittest.main()
