"""Kontrollierter Vergleich der gewichteten Radiusstrategien."""
from pathlib import Path
import sys
from types import SimpleNamespace
import unittest

ROOT = Path(__file__).resolve().parents[1]
FOLDER = ROOT / "lieferanten"


class RadiusWinstreakTests(unittest.TestCase):
    def setUp(self):
        sys.path.insert(0, str(ROOT / "uebungspaket"))
        try:
            from lieferspiel.lauf import lade_submission
            self.bot = lade_submission(str(FOLDER / "mein_lieferant_radius_gewichtet_winstreak.py"),
                                       "WS", "radius_ws_test", lokale_importe=True)
            self.ref = lade_submission(str(FOLDER / "mein_lieferant_radius_gewichtet.py"),
                                       "REF", "radius_ref_test", lokale_importe=True)
        finally:
            sys.path.remove(str(ROOT / "uebungspaket"))
        self.lage = SimpleNamespace(tag=1, minute=120, position=(0, 0))
        self.nr = 0

    def bid(self, winner, restaurant=(2, 3)):
        self.nr += 1
        a = SimpleNamespace(nr=self.nr, eta=10, restaurant=restaurant, minute=120)
        preis = self.bot.preis_fuer(a, self.lage)
        self.bot.auftrag_vergeben(a, SimpleNamespace(gewinner=winner), self.lage)
        return preis

    def test_symmetrische_margenentwicklung(self):
        self.assertEqual(self.bot.WINSTREAK_MIN, 2)
        self.assertEqual(self.bot.LOSESTREAK_MIN, 2)
        self.assertEqual([self.bid("WS") for _ in range(2)], [3.5] * 2)
        self.assertEqual(self.bid("WS"), 3.65)
        self.assertEqual(self.bid("Gegner"), 3.81)
        # Ein Verlust reicht nicht aus, erst nach zwei Verlusten sinkt die Marge.
        self.assertEqual(self.bid(None), 3.81)
        self.assertEqual(self.bot.losestreak, 2)
        self.assertEqual(self.bid(None), 3.64)
        self.assertEqual(self.bot.losestreak, 3)
        self.assertEqual(self.bot.gebote, set())

    def test_nichtgebote_ändern_weder_serien_noch_marge(self):
        for _ in range(2):
            self.bid("WS")
        self.assertIsNone(self.bid("Gegner", (19, 19)))
        self.assertEqual(self.bot.winstreak, 2)
        self.assertEqual(self.bot.ADJUSTED_MARGIN, 3.0)
        self.assertEqual(self.bid("Gegner"), 3.65)
        marge = self.bot.ADJUSTED_MARGIN
        self.assertIsNone(self.bid(None, (19, 19)))
        self.assertEqual(self.bot.losestreak, 1)
        self.assertEqual(self.bot.ADJUSTED_MARGIN, marge)
        self.assertEqual(self.bot.orders_skipped, 2)
        self.assertEqual(self.bot.restaurant_counts[(19, 19)], 2)
        self.assertEqual(self.bot.orders_expired, 1)
        self.assertEqual(self.bot.gebote, set())

    def test_standort_und_radius_identisch_mit_referenz(self):
        for attr in ("MARGIN", "GEBOTSRADIUS", "FORECAST_MINUTES", "DISTANCE_WEIGHT"):
            self.assertEqual(getattr(self.bot, attr), getattr(self.ref, attr))
        for bot in (self.bot, self.ref):
            for nr, r in enumerate([(0, 0), (12, 8), (12, 8)], 1):
                a = SimpleNamespace(nr=nr, restaurant=r, minute=120)
                bot.auftrag_vergeben(a, SimpleNamespace(gewinner=None), self.lage)
        morgen = SimpleNamespace(tag=2, minute=120, position=(0, 0))
        self.assertEqual(self.bot.warteposition(morgen), self.ref.warteposition(morgen))
        self.assertEqual(self.bot.nachfrage_prognose(morgen), self.ref.nachfrage_prognose(morgen))

    def test_marge_bleibt_ueber_tage(self):
        self.bid("Gegner")
        self.bid("Gegner")
        self.lage.tag = 2
        self.assertEqual(self.bid("WS"), 3.35)
        self.assertEqual(self.bid("WS"), 3.35)


if __name__ == "__main__":
    unittest.main()
