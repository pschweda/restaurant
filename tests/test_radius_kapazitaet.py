"""Kapazitätslimit im gewichteten Radius mit fester und dynamischer Marge."""
from pathlib import Path
import sys
from types import SimpleNamespace
import unittest

ROOT = Path(__file__).resolve().parents[1]
FOLDER = ROOT / "lieferanten"


class KapazitaetTests(unittest.TestCase):
    def setUp(self):
        sys.path.insert(0, str(ROOT / "uebungspaket"))
        try:
            from lieferspiel.lauf import lade_submission
            self.bots = {}
            for ws in (False, True):
                name = "mein_lieferant_radius_gewichtet" + ("_winstreak" if ws else "")
                self.bots[ws] = [
                    lade_submission(str(FOLDER / (name + suffix + ".py")), name + suffix,
                                    name + suffix, lokale_importe=True)
                    for suffix in ("", "_kapazitaet")
                ]
        finally:
            sys.path.remove(str(ROOT / "uebungspaket"))
        self.lage = SimpleNamespace(tag=1, minute=120, position=(2, 2),
                                    unterwegs=False, queue=[])
        self.nr = 0

    def order(self, restaurant=(3, 3)):
        self.nr += 1
        return SimpleNamespace(nr=self.nr, eta=10, restaurant=restaurant, minute=120)

    def test_limit_waehrend_lieferung_nicht_waehrend_wartefahrt(self):
        for ws, (ref, bot) in self.bots.items():
            with self.subTest(winstreak=ws):
                self.lage.queue = [self.order()]
                self.lage.unterwegs = True
                a = self.order()
                self.assertIsNone(bot.preis_fuer(a, self.lage))
                self.assertNotIn(a.nr, bot.gebote)
                self.assertIsNotNone(ref.preis_fuer(a, self.lage))
                self.lage.queue = []
                self.lage.unterwegs = False
                a = self.order()
                self.assertEqual(bot.preis_fuer(a, self.lage), 3.5)

    def test_keine_margenaenderung_bei_ausgelassenem_auftrag(self):
        for ws, (_, bot) in self.bots.items():
            for wins, losses in ((2, 0), (0, 2)):
                with self.subTest(winstreak=ws, wins=wins, losses=losses):
                    bot.winstreak, bot.losestreak = wins, losses
                    self.lage.queue = [self.order()]
                    self.lage.unterwegs = True
                    marge = getattr(bot, "ADJUSTED_MARGIN", bot.MARGIN)
                    a = self.order()
                    vorher = bot.orders_observed
                    self.assertIsNone(bot.preis_fuer(a, self.lage))
                    bot.auftrag_vergeben(a, SimpleNamespace(gewinner=None), self.lage)
                    self.assertEqual(bot.orders_observed, vorher + 1)
                    self.assertIn(a.restaurant, bot.restaurant_counts)
                    self.assertEqual((bot.winstreak, bot.losestreak), (wins, losses))
                    self.assertEqual(getattr(bot, "ADJUSTED_MARGIN", bot.MARGIN), marge)
                    self.assertNotIn(a.nr, bot.gebote)

    def test_kapazitaet_konfigurierbar_und_radius_unveraendert(self):
        for ws, (ref, bot) in self.bots.items():
            self.assertEqual(bot.MAX_ORDERS, 1)
            bot.MAX_ORDERS = 2
            self.lage.queue = [self.order()]
            self.assertEqual(bot.preis_fuer(self.order(), self.lage), 3.5)
            self.lage.queue.append(self.order())
            self.assertIsNone(bot.preis_fuer(self.order(), self.lage))
            self.lage.queue = []
            self.assertIsNone(bot.preis_fuer(self.order((19, 19)), self.lage))
            for attr in ("MARGIN", "DISTANCE_WEIGHT", "GEBOTSRADIUS", "FORECAST_MINUTES"):
                self.assertEqual(getattr(bot, attr), getattr(ref, attr))
            if ws:
                self.assertEqual(bot.WINSTREAK_MIN, ref.WINSTREAK_MIN)
                self.assertEqual(bot.LOSESTREAK_MIN, ref.LOSESTREAK_MIN)
                self.assertEqual((bot.WINSTREAK_MIN, bot.LOSESTREAK_MIN), (2, 2))
                self.assertEqual(bot.MULTIPLIER, ref.MULTIPLIER)
                bot.winstreak = ref.winstreak = 2
                self.assertEqual(bot.preis_fuer(self.order(), self.lage),
                                 ref.preis_fuer(self.order(), self.lage))
                bot.winstreak = ref.winstreak = 0
                bot.losestreak = ref.losestreak = 1
                self.assertEqual(bot.preis_fuer(self.order(), self.lage), 3.65)
                self.assertEqual(ref.preis_fuer(self.order(), self.lage), 3.65)
                bot.losestreak = ref.losestreak = 2
                self.assertEqual(bot.preis_fuer(self.order(), self.lage), 3.49)
                self.assertEqual(ref.preis_fuer(self.order(), self.lage), 3.49)

    def test_standortoptimierung_unveraendert(self):
        for ref, bot in self.bots.values():
            for b in (ref, bot):
                for restaurant in ((0, 0), (10, 10), (10, 10)):
                    a = self.order(restaurant)
                    b.auftrag_vergeben(a, SimpleNamespace(gewinner=None), self.lage)
            lage = SimpleNamespace(tag=2, minute=120, position=(2, 2), queue=[])
            self.assertEqual(bot.nachfrage_prognose(lage), ref.nachfrage_prognose(lage))
            self.assertEqual(bot.warteposition(lage), ref.warteposition(lage))


if __name__ == "__main__":
    unittest.main()
