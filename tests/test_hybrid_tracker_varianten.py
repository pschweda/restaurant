"""Unabhängige Hybrid-Ablationen: FIFO-Radius und Snapshot-Alter."""
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "uebungspaket"))
sys.path.insert(0, str(ROOT / "lieferanten"))
from lieferspiel.modell import Auftrag, Lage, Vergabe
from mein_lieferant_radius_gewichtet_erwartung_kapazitaet_leerlauf_tracker import MeinLieferant as Hybrid
from mein_lieferant_radius_gewichtet_erwartung_kapazitaet_leerlauf_tracker_zukunft import MeinLieferant as Zukunft
from mein_lieferant_radius_gewichtet_erwartung_kapazitaet_leerlauf_tracker_dynamisch import MeinLieferant as Dynamisch


class VariantenTests(unittest.TestCase):
    def setUp(self):
        self.ref = Hybrid()
        self.zukunft = Zukunft()
        self.dyn = Dynamisch()
        self.auftrag = Auftrag(123, 100, (10, 10), (12, 10), eta=2)
        self.lage = Lage(1, 100, (10, 10), False, [], {"Gegner": (10, 10)}, 0, 0)
        for bot in (self.ref, self.zukunft, self.dyn):
            for i in range(10):
                bot.marktpreise.beobachte(2, 3.0 if i % 2 == 0 else 5.0)
            bot.warteposition(self.lage)

    def test_zukunftsradius_nutzt_letztes_ziel(self):
        self.lage.queue = [Auftrag(1, 90, (9, 10), (4, 10)),
                           Auftrag(2, 95, (3, 10), (0, 10))]
        nahe_zukunft = Auftrag(124, 100, (1, 10), (1, 12), eta=15)
        self.assertIsNone(self.ref.preis_fuer(nahe_zukunft, self.lage))
        self.assertIsNotNone(self.zukunft.preis_fuer(nahe_zukunft, self.lage))
        self.assertIn(124, self.zukunft.gebote)
        self.assertIsNotNone(self.ref.preis_fuer(self.auftrag, self.lage))
        self.assertIsNone(self.zukunft.preis_fuer(self.auftrag, self.lage))
        self.assertNotIn(123, self.zukunft.gebote)

    def test_zukunftsradius_ohne_queue_und_deaktiviert(self):
        self.assertEqual(self.ref.preis_fuer(self.auftrag, self.lage),
                         self.zukunft.preis_fuer(self.auftrag, self.lage))
        self.lage.queue = [Auftrag(1, 95, (3, 10), (0, 10))]
        self.zukunft.ZUKUNFTSPOSITION_AKTIV = False
        self.assertEqual(self.ref.preis_fuer(self.auftrag, self.lage),
                         self.zukunft.preis_fuer(self.auftrag, self.lage))

    def test_zukunftsradius_einstellbar_preis_gleich(self):
        self.lage.queue = [Auftrag(1, 95, (3, 10), (0, 10))]
        self.zukunft.GEBOTSRADIUS = 10
        self.assertEqual(self.ref.preis_fuer(self.auftrag, self.lage),
                         self.zukunft.preis_fuer(self.auftrag, self.lage))

    def test_dynamisches_gewicht_und_auktionsalter(self):
        self.assertEqual(self.dyn.tracker_gewicht(self.lage), .50)
        self.dyn.auftrag_vergeben(self.auftrag, Vergabe(123, None, None, {}), self.lage)
        self.assertEqual(self.dyn.tracker_gewicht(self.lage), .90)
        self.lage.minute = 102
        self.assertEqual(self.dyn.tracker_gewicht(self.lage), .90)
        self.lage.minute = 108
        self.assertAlmostEqual(self.dyn.tracker_gewicht(self.lage), .90 - .40 * 6 / 13)
        self.lage.minute = 115
        self.assertAlmostEqual(self.dyn.tracker_gewicht(self.lage), .50)
        self.lage.tag = 2
        self.lage.minute = 0
        self.assertEqual(self.dyn.tracker_gewicht(self.lage), .50)

    def test_dynamischer_preis_entspricht_festem_gewicht(self):
        self.dyn.konkurrenz.letzte_minute = 95
        self.ref.TRACKER_GEWICHT = self.dyn.tracker_gewicht(self.lage)
        self.assertEqual(self.ref.preis_fuer(self.auftrag, self.lage),
                         self.dyn.preis_fuer(self.auftrag, self.lage))
        fern = Auftrag(124, 100, (0, 0), (1, 0), eta=21)
        self.assertIsNone(self.dyn.preis_fuer(fern, self.lage))

    def test_dynamik_deaktivieren_und_parameter(self):
        self.dyn.DYNAMISCHES_TRACKER_GEWICHT = False
        self.assertEqual(self.ref.preis_fuer(self.auftrag, self.lage),
                         self.dyn.preis_fuer(self.auftrag, self.lage))
        self.dyn.DYNAMISCHES_TRACKER_GEWICHT = True
        self.dyn.TRACKER_GEWICHT_ALT = .25
        self.dyn.TRACKER_GEWICHT_FRISCH = .75
        self.dyn.TRACKER_FRISCH_MINUTEN = 0
        self.dyn.TRACKER_ALT_MINUTEN = 10
        self.dyn.konkurrenz.letzte_minute = 95
        self.assertEqual(self.dyn.tracker_gewicht(self.lage), .50)
        self.dyn.TRACKER_GEWICHT_ALT = .9
        with self.assertRaises(ValueError):
            self.dyn.tracker_gewicht(self.lage)

    def test_kein_gegner_statistischer_fallback(self):
        self.lage.gegner_positionen = {}
        self.assertEqual(self.ref.preis_fuer(self.auftrag, self.lage),
                         self.dyn.preis_fuer(self.auftrag, self.lage))


if __name__ == "__main__":
    unittest.main()
