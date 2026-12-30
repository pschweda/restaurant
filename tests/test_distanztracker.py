"""Distanzmodell: gemeinsame Steigung, Partial Pooling, Kaltstart und Referenz."""
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "uebungspaket"))
sys.path.insert(0, str(ROOT / "lieferanten"))
from lieferspiel import regeln
from lieferspiel.bots import BOT_ARTEN
from lieferspiel.modell import Auftrag, Lage, Vergabe
from lieferspiel.motor import Motor
from mein_lieferant_radius_gewichtet_tracker_zukunft import MeinLieferant as Referenz
from mein_lieferant_radius_gewichtet_tracker_zukunft_markt import MeinLieferant as Markt
from mein_lieferant_radius_gewichtet_tracker_zukunft_individual import MeinLieferant as Individual


class DistanzTests(unittest.TestCase):
    def trainiere(self, bot):
        tracker = bot.konkurrenz
        # Identische Distanzverteilung, aber unterschiedliche Preisniveaus
        # und Steigungen; beschäftigte Gegner haben zusätzlich andere Niveaus.
        for name, slope, offset in (("A", .10, 2), ("B", .30, 8)):
            for belegt in (False, True):
                for _ in range(10):
                    for d in (4, 8):
                        tracker.fremdmarge_beobachten(name, belegt, d, offset + 2 * belegt + slope * d)
        return tracker

    def test_pooling_innerhalb_gegner_und_zustand(self):
        markt = self.trainiere(Markt())
        ind = self.trainiere(Individual())
        self.assertAlmostEqual(markt.marktsteigung(), .20)
        self.assertAlmostEqual(markt.distanzsteigung("A"), .20)
        # 40 Beobachtungen je Gegner über beide Zustände: 10 x 2 x 2.
        w = 40 / (40 + 50)
        self.assertAlmostEqual(ind.distanzsteigung("A"), (1-w)*.20+w*.10)
        self.assertAlmostEqual(ind.distanzsteigung("B"), (1-w)*.20+w*.30)
        self.assertAlmostEqual(ind.distanzsteigung("unbekannt"), .20)
        self.assertAlmostEqual(ind.marge_schaetzen("unbekannt", False, 8), 3.0)

    def test_distanzanker_und_fallback(self):
        t = self.trainiere(Markt())
        anchor = t.distanzanker[("A", True)]
        marge = t.margen[("A", True)]
        self.assertAlmostEqual(t.marge_schaetzen("A", True, anchor), marge)
        self.assertAlmostEqual(t.marge_schaetzen("A", True, anchor+5), marge+1)
        # Nur eine Distanz, trotz vieler Beobachtungen keine Individualsteigung.
        for _ in range(100):
            t.fremdmarge_beobachten("C", False, 8, 3.0)
        self.assertAlmostEqual(t.distanzsteigung("C"), .20)
        self.assertAlmostEqual(t.marge_schaetzen("C", True, 13), 4.0)

    def test_kaltstart_und_zu_wenig_varianz(self):
        t = Individual().konkurrenz
        for _ in range(30):
            t.fremdmarge_beobachten("A", False, 6, 3.0)
        self.assertEqual(t.marktsteigung(), 0.0)
        self.assertEqual(t.marge_schaetzen("A", False, 15), 3.0)
        t.fremdmarge_beobachten("A", False, 7, 4)
        self.assertEqual(t.distanzsteigung("A"), 0.0)

    def test_eigene_vergaben_nicht_lernen_fifo(self):
        bot = Individual()
        lage = Lage(1, 100, (10, 10), False, [], {"Gegner": (10, 10)}, 0, 0)
        bot.warteposition(lage)
        a = Auftrag(123, 100, (10, 10), (12, 10), eta=2)
        bot.auftrag_vergeben(a, Vergabe(123, bot.name, 4.0, {bot.name: (10, 10)}), lage)
        self.assertEqual(bot.konkurrenz.momente, {})
        bot.auftrag_vergeben(a, Vergabe(123, "Gegner", 4.0, {"Gegner": (10, 10)}), lage)
        self.assertEqual(bot.konkurrenz.distanzanker[("Gegner", False)], 2)
        lage.minute = 101
        b = Auftrag(124, 101, (13, 10), (15, 10), eta=5)
        bot.auftrag_vergeben(b, Vergabe(124, "Gegner", 4.0, {"Gegner": (10, 10)}), lage)
        self.assertEqual(bot.konkurrenz.distanzanker[("Gegner", True)], 3)
        self.assertAlmostEqual(bot.konkurrenz.margen[("Gegner", True)], 3.85)

    def test_deaktiviert_entspricht_referenz(self):
        resultate = []
        for basis in (Referenz, Markt, Individual):
            klass = type("Kontrolle", (basis,), {"DISTANZMODELL_AKTIV": False})
            bot = klass()
            bot.name = "Du"
            gegner = [BOT_ARTEN[n]() for n in ("zufall", "gier", "schlau")]
            resultate.append(Motor([bot, *gegner], regeln.uebungsparameter(), 77).lauf(5, (1, 5)))
        self.assertEqual(resultate[0], resultate[1])
        self.assertEqual(resultate[0], resultate[2])

    def test_parametergrenzen_und_pooling(self):
        klass = type("Konfiguration", (Individual,), {
            "POOLING_K": 0.0, "DISTANZ_STEIGUNG_MAX": .20,
        })
        t = self.trainiere(klass())
        self.assertAlmostEqual(t.distanzsteigung("A"), .10)
        self.assertAlmostEqual(t.distanzsteigung("B"), .20)
        ungueltig = type("Ungueltig", (Individual,), {"POOLING_K": -1})
        with self.assertRaises(ValueError):
            ungueltig()


if __name__ == "__main__":
    unittest.main()
