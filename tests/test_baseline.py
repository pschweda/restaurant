"""Isolated smoke tests of the documented course interface."""
import importlib.util
import pathlib
import sys
import types
import unittest
from unittest.mock import patch


class MockLieferant:
    def __init__(self, name):
        self.name = name


def load_courier():
    mock = types.ModuleType("lieferspiel")
    mock.Lieferant = MockLieferant
    mock.SPRIT_JE_ZELLE = 0.05
    mock.ZENTRUM = (10, 10)
    path = pathlib.Path(__file__).resolve().parents[1] / "lieferanten" / "mein_lieferant.py"
    spec = importlib.util.spec_from_file_location("courier_under_test", path)
    module = importlib.util.module_from_spec(spec)
    with patch.dict(sys.modules, {"lieferspiel": mock}), patch.object(sys, "path", [str(path.parent), *sys.path]):
        spec.loader.exec_module(module)
    return module.MeinLieferant()


class BaselineTests(unittest.TestCase):
    def setUp(self):
        self.courier = load_courier()

    def test_price(self):
        self.assertEqual(self.courier.preis_fuer(types.SimpleNamespace(eta=10, nr=1), None), 3.5)

    def test_fixed_margin_after_losses_and_wins(self):
        # Auch nach vielen beobachteten Geboten bleibt der Preis unverändert.
        for nr in range(1, 13):
            order = types.SimpleNamespace(nr=nr, eta=10, restaurant=(2, 3), minute=120)
            self.assertEqual(self.courier.preis_fuer(order, None), 3.5)
            winner = self.courier.name if nr > 6 else "Other"
            self.courier.auftrag_vergeben(order, types.SimpleNamespace(gewinner=winner), types.SimpleNamespace(tag=1, minute=120))
        self.assertEqual(self.courier.preis_fuer(types.SimpleNamespace(nr=13, eta=10), None), 3.5)
        self.assertFalse(hasattr(self.courier, "ADJUSTED_MARGIN"))

    def test_wait(self):
        self.assertEqual(self.courier.warteposition(None), (10, 10))

    def test_observations(self):
        order = types.SimpleNamespace(restaurant=(2, 3), minute=120, nr=1, eta=10)
        self.courier.preis_fuer(order, None)
        self.assertIsNone(self.courier.auftrag_vergeben(order, types.SimpleNamespace(gewinner=None), types.SimpleNamespace(tag=1, minute=120)))
        order.nr = 2
        self.courier.preis_fuer(order, None)
        self.courier.auftrag_vergeben(order, types.SimpleNamespace(gewinner=self.courier.name), types.SimpleNamespace(tag=1, minute=120))
        self.assertEqual(self.courier.restaurant_counts[(2, 3)], 2)
        self.assertEqual(self.courier.hourly_counts[((2, 3), 2)], 2)
        self.assertEqual(self.courier.orders_observed, 2)
        self.assertEqual(self.courier.orders_expired, 1)
        self.assertEqual(self.courier.orders_awarded, 1)
        self.assertEqual(self.courier.orders_lost, 1)
        self.assertFalse(self.courier.gebote)


if __name__ == "__main__":
    unittest.main()
