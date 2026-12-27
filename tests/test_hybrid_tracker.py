"""Hybrid: Preisgewichtung, Referenzgleichheit, öffentliche Konkurrenzbeobachtung."""
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "uebungspaket"))
sys.path.insert(0, str(ROOT / "lieferanten"))
from lieferspiel.modell import Auftrag, Lage, Vergabe
from mein_lieferant_radius_gewichtet_erwartung_kapazitaet_leerlauf import MeinLieferant as Referenz
from mein_lieferant_radius_gewichtet_erwartung_kapazitaet_leerlauf_tracker import MeinLieferant


class HybridTests(unittest.TestCase):
    def setUp(self):
        self.bot = MeinLieferant()
        self.ref = Referenz()
        self.lage = Lage(1, 100, (10, 10), False, [], {"Gegner": (10, 10)}, 0, 0)
        self.auftrag = Auftrag(123, 100, (10, 10), (12, 10), eta=2)
        for bot in (self.bot, self.ref):
            for i in range(10):
                bot.marktpreise.beobachte(2, 3.0 if i % 2 == 0 else 5.0)
            bot.warteposition(self.lage)

    def test_gewicht_und_zeitvorteil(self):
        basis = self.ref.preis_fuer(self.auftrag, self.lage)
        self.bot.TRACKER_GEWICHT = 0
        self.assertEqual(self.bot.preis_fuer(self.auftrag, self.lage), basis)
        self.bot.TRACKER_GEWICHT = 1
        neutral = self.bot.preis_fuer(self.auftrag, self.lage)
        self.assertEqual(neutral, 3.0)
        self.lage.gegner_positionen = {"Gegner": (14, 10)}
        vorteil = self.bot.preis_fuer(self.auftrag, self.lage)
        self.assertGreater(vorteil, neutral)
        self.bot.TRACKER_GEWICHT = .50
        self.assertAlmostEqual(self.bot.preis_fuer(self.auftrag, self.lage),
                               round((basis + vorteil) / 2, 2), places=2)

    def test_keine_gegner_und_radius(self):
        self.bot.TRACKER_GEWICHT = 1
        self.lage.gegner_positionen = {}
        self.assertEqual(self.bot.preis_fuer(self.auftrag, self.lage),
                         self.ref.preis_fuer(self.auftrag, self.lage))
        fern = Auftrag(124, 100, (0, 0), (2, 0), eta=22)
        self.assertIsNone(self.bot.preis_fuer(fern, self.lage))

    def test_fremde_vergaben_und_tageswechsel(self):
        self.bot.name = "Du"
        a = Auftrag(1, 100, (10, 10), (12, 10))
        self.bot.auftrag_vergeben(a, Vergabe(1, "Gegner", 4.0, {"Gegner": (10, 10)}), self.lage)
        self.assertEqual(self.bot.konkurrenz.tracker["Gegner"]["frei_ab"], 102)
        self.assertAlmostEqual(self.bot.konkurrenz.margen[("Gegner", False)], 3.9)
        self.bot.auftrag_vergeben(a, Vergabe(1, "Du", 4.0, {"Du": (10, 10)}), self.lage)
        self.assertNotIn(("Du", False), self.bot.konkurrenz.margen)
        self.lage.tag = 2
        self.lage.minute = 0
        self.bot.warteposition(self.lage)
        self.assertFalse(self.bot.konkurrenz.tracker)
        self.assertIn(("Gegner", False), self.bot.konkurrenz.margen)

    def test_preisuntergrenze(self):
        self.bot.TRACKER_GEWICHT = 1
        self.bot.MIN_MARGE = 3.0
        self.assertGreaterEqual(self.bot.preis_fuer(self.auftrag, self.lage), 3.1)
        self.bot.TRACKER_GEWICHT = 1.1
        with self.assertRaises(ValueError):
            self.bot.preis_fuer(self.auftrag, self.lage)


if __name__ == "__main__":
    unittest.main()
