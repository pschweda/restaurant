"""Prüfung der durchgehenden Kapazitäts-/Stillstandskurve."""
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "uebungspaket"))
sys.path.insert(0, str(ROOT / "lieferanten"))
from lieferspiel.modell import Auftrag, Lage, Vergabe
from mein_lieferant_radius_gewichtet_erwartung_kapazitaet_leerlauf import MeinLieferant


class LeerlaufTests(unittest.TestCase):
    def setUp(self):
        self.bot = MeinLieferant()
        # Kurvenform unabhängig von der experimentellen Produktionskonfiguration prüfen.
        self.bot.LEERLAUF_MINUTEN = 5
        self.bot.ZIELQUOTEN_AUSGELASTET = .105
        self.bot.ZIELQUOTEN_FREI = .30
        self.bot.AUSLASTUNG_MINUTEN = 20
        self.lage = Lage(1, 100, (10, 10), False, [], {}, 0, 0)
        self.auftrag = Auftrag(123, 100, (10, 10), (12, 10), eta=2)
        for i in range(10):
            self.bot.marktpreise.beobachte(2, 3.0 if i % 2 == 0 else 5.0)

    def test_kurve(self):
        for rest, erwartung in [(40, .105), (20, .105), (10, .183), (0, .261)]:
            self.assertAlmostEqual(self.bot.zielwahrscheinlichkeit(rest), erwartung)
        self.bot._stillstand_minuten = 5
        self.assertAlmostEqual(self.bot.zielwahrscheinlichkeit(0), .30)
        self.assertAlmostEqual(self.bot.zielwahrscheinlichkeit(30), .105)
        self.bot.KAPAZITAET_ANPASSEN = False
        self.assertEqual(self.bot.zielwahrscheinlichkeit(0), .50)

    def test_stillstand_und_preis(self):
        self.assertEqual(self.bot.warteposition(self.lage), (10, 10))
        preis0 = self.bot.preis_fuer(self.auftrag, self.lage)
        self.lage.minute = 105
        preis5 = self.bot.preis_fuer(self.auftrag, self.lage)
        self.assertAlmostEqual(self.bot.zielwahrscheinlichkeit(0), .30)
        self.assertLess(preis5, preis0)
        self.lage.minute = 120
        self.assertEqual(self.bot.preis_fuer(self.auftrag, self.lage), preis5)

    def test_wartefahrt_zaehlt_nicht_als_stillstand(self):
        self.lage.position = (7, 10)
        self.assertEqual(self.bot.warteposition(self.lage), (10, 10))
        self.lage.minute = 102
        self.bot.preis_fuer(self.auftrag, self.lage)
        self.assertEqual(self.bot._stillstand_minuten, 0)
        self.lage.minute = 108
        self.lage.position = (10, 10)
        self.bot.preis_fuer(self.auftrag, self.lage)
        self.assertEqual(self.bot._stillstand_minuten, 5)

    def test_zuschlag_und_tageswechsel(self):
        self.bot.warteposition(self.lage)
        self.lage.minute = 110
        self.bot.preis_fuer(self.auftrag, self.lage)
        self.bot.auftrag_vergeben(self.auftrag, Vergabe(123, self.bot.name, 4.0, {}), self.lage)
        self.assertEqual(self.bot._stillstand_minuten, 0)
        self.lage.tag = 2
        self.lage.minute = 0
        self.bot.warteposition(self.lage)
        self.bot.preis_fuer(self.auftrag, self.lage)
        self.assertEqual(self.bot._stillstand_minuten, 0)

    def test_parameter(self):
        self.bot.AUSLASTUNG_MINUTEN = 10
        self.bot.LEERLAUF_MINUTEN = 10
        self.bot.ZIELQUOTEN_AUSGELASTET = .20
        self.bot.ZIELQUOTEN_FREI = .60
        self.assertAlmostEqual(self.bot.zielwahrscheinlichkeit(0), .4)
        self.bot._stillstand_minuten = 5
        self.assertAlmostEqual(self.bot.zielwahrscheinlichkeit(0), .5)


if __name__ == "__main__":
    unittest.main()
