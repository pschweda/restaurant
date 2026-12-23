"""Standortwahl, Zeitfenster und Strategieparität prüfen."""
from pathlib import Path
import sys
from types import SimpleNamespace
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "lieferanten"))
from _standortoptimierung import nachfrage_im_zeitfenster, optimale_warteposition
sys.path.remove(str(ROOT / "lieferanten"))


class StandortTests(unittest.TestCase):
    def test_zeitfenster_anteilig(self):
        r, s = (1, 1), (2, 2)
        p = {0: {r: 12, s: None}, 1: {r: 24, s: 8}, 11: {r: 60}}
        self.assertEqual(nachfrage_im_zeitfenster(p, 30), {r: 18.0, s: 4.0})
        self.assertEqual(nachfrage_im_zeitfenster(p, 710), {r: 10.0})
        self.assertEqual(nachfrage_im_zeitfenster(p, 720), {})

    def test_gewichtung_aendert_position(self):
        p = {0: {(2, 2): 8, (6, 2): 6}}
        lage = SimpleNamespace(minute=0, position=(4, 2))
        self.assertEqual(optimale_warteposition(p, lage, 4), (4, 2))
        self.assertEqual(optimale_warteposition(p, lage, 4, 0.2), (2, 2))

    def test_radius_und_stadtgrenze(self):
        p = {0: {(0, 0): 10}}
        lage = SimpleNamespace(minute=0, position=(19, 19))
        pos = optimale_warteposition(p, lage, 2)
        self.assertTrue(all(0 <= v < 20 for v in pos))
        self.assertEqual(sum(pos), 2)
        self.assertEqual(optimale_warteposition(p, lage, 2, 0.2), (0, 0))

    def test_kaltstart_und_tagesende(self):
        lage = SimpleNamespace(minute=0, position=(3, 5))
        self.assertEqual(optimale_warteposition({}, lage, 8), (10, 10))
        self.assertEqual(optimale_warteposition({0: {(0, 0): None}}, lage, 8), (10, 10))
        lage.minute = 720
        self.assertEqual(optimale_warteposition({}, lage, 8), (3, 5))

    def test_strategien_gleiche_gebote_und_historie(self):
        # Echte Spielschnittstelle und Loader für die drei Radiusvarianten.
        sys.path.insert(0, str(ROOT / "uebungspaket"))
        try:
            from lieferspiel.lauf import lade_submission
            bots = [lade_submission(str(ROOT / "lieferanten" / (name + ".py")), name,
                                    name, lokale_importe=True)
                    for name in ("mein_lieferant_radius", "mein_lieferant_radius_dynamisch",
                                 "mein_lieferant_radius_gewichtet")]
        finally:
            sys.path.remove(str(ROOT / "uebungspaket"))
        lage = SimpleNamespace(tag=1, minute=0, position=(0, 0))
        for bot in bots:
            self.assertEqual(bot.GEBOTSRADIUS, 8)
            a = SimpleNamespace(nr=1, restaurant=(8, 0), eta=20, minute=0)
            self.assertEqual(bot.preis_fuer(a, lage), 4.0)
            bot.auftrag_vergeben(a, SimpleNamespace(gewinner=bot.name), lage)
            a = SimpleNamespace(nr=2, restaurant=(9, 0), eta=20, minute=0)
            self.assertIsNone(bot.preis_fuer(a, lage))
            bot.auftrag_vergeben(a, SimpleNamespace(gewinner=None), lage)
            self.assertEqual(bot.restaurant_counts, {(8, 0): 1, (9, 0): 1})
        self.assertEqual(bots[1].DISTANCE_WEIGHT, 0.0)
        self.assertEqual(bots[2].DISTANCE_WEIGHT, 0.2)


if __name__ == "__main__":
    unittest.main()
