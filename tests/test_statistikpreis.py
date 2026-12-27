"""Statistische Preisvarianten: Lernregeln, Kapazität und Ein-Datei-Export."""
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
FOLDER = ROOT / "lieferanten"
sys.path.insert(0, str(ROOT / "uebungspaket"))
sys.path.insert(0, str(FOLDER))
from lieferspiel.modell import Auftrag, Lage, Vergabe
from lieferspiel.lauf import lade_submission
from _statistikpreis import MarktpreisHistorie

VARIANTEN = ("erwartung", "erwartung_abschlag", "erwartung_kapazitaet")


class StatistikPreisTests(unittest.TestCase):
    def setUp(self):
        self.bots = [
            lade_submission(str(FOLDER / f"mein_lieferant_radius_gewichtet_{v}.py"),
                            v, f"preis_test_{v}", lokale_importe=True)
            for v in VARIANTEN
        ]
        # Die ursprüngliche Kurve isoliert testen, unabhängig von späterer Parameterwahl.
        self.bots[2].ZIELQUOTEN_FREI = 0.80
        self.bots[2].ZIELQUOTEN_AUSGELASTET = 0.20
        self.bots[2].AUSLASTUNG_MINUTEN = 30
        self.lage = Lage(1, 120, (0, 0), False, [], {}, 0, 0)
        self.auftrag = Auftrag(123, 120, (1, 0), (3, 0), eta=3)

    def train(self, bot):
        for i in range(10):
            a = Auftrag(i, 100, (1, 0), (3, 0))
            preis = 3.0 if i % 2 == 0 else 5.0
            bot.auftrag_vergeben(a, Vergabe(i, "Gegner", preis, {}), self.lage)

    def test_statistik(self):
        h = MarktpreisHistorie()
        for p in (2, 4, 6):
            h.beobachte(2, p)
        self.assertEqual(h.statistik(1), (3, 4.0, 4.0))
        self.assertIsNone(h.statistik(3))
        h.beobachte(2, None)
        self.assertEqual(h.statistik(2)[0], 3)

    def test_kaltstart_und_preisvarianten(self):
        self.assertEqual([b.preis_fuer(self.auftrag, self.lage) for b in self.bots],
                         [3.15, 3.15, 3.15])
        for b in self.bots:
            self.train(b)
        self.assertEqual(self.bots[0].preis_fuer(self.auftrag, self.lage), 4.0)
        self.assertEqual(self.bots[1].preis_fuer(self.auftrag, self.lage), 3.6)
        self.assertLess(self.bots[2].preis_fuer(self.auftrag, self.lage), 4.0)

    def test_kapazitaet_und_deaktivierung(self):
        b = self.bots[2]
        self.train(b)
        freie = b.preis_fuer(self.auftrag, self.lage)
        self.lage.queue = [Auftrag(99, 100, (0, 0), (1, 0))]
        self.auftrag.eta = 17  # 2 zusätzliche Minuten + 15 Restarbeit
        self.assertEqual(b.preis_fuer(self.auftrag, self.lage), 4.0)
        self.auftrag.eta = 32
        self.assertGreater(b.preis_fuer(self.auftrag, self.lage), 4.0)
        self.assertLess(freie, 4.0)
        b.KAPAZITAET_ANPASSEN = False
        self.assertEqual(b.preis_fuer(self.auftrag, self.lage), 4.0)

    def test_nichtgebote_und_keine_eigenpreis_rueckkopplung(self):
        b = self.bots[0]
        a = Auftrag(1, 100, (19, 19), (17, 19), eta=40)
        self.assertIsNone(b.preis_fuer(a, self.lage))
        b.auftrag_vergeben(a, Vergabe(1, "Gegner", 4.0, {}), self.lage)
        b.auftrag_vergeben(a, Vergabe(2, b.name, 9.0, {}), self.lage)
        b.auftrag_vergeben(a, Vergabe(3, None, None, {}), self.lage)
        self.assertEqual(b.marktpreise.statistik(2), (1, 4.0, None))
        self.assertEqual(b.orders_observed, 3)

    def test_preisuntergrenze_und_nullvarianz(self):
        for b in self.bots:
            for i in range(10):
                b.marktpreise.beobachte(2, 0.01)
            self.assertEqual(b.preis_fuer(self.auftrag, self.lage), 0.15)
            self.assertEqual(b.marktpreise.statistik(2)[2], 0.0)

    def test_einzeldatei_export(self):
        with tempfile.TemporaryDirectory() as tmp:
            for v in (*VARIANTEN, "erwartung_kapazitaet_leerlauf",
                      "erwartung_kapazitaet_leerlauf_tracker"):
                path = Path(tmp) / (v + ".py")
                source = FOLDER / f"mein_lieferant_radius_gewichtet_{v}.py"
                subprocess.run([sys.executable, str(ROOT / "scripts/export_lieferant.py"),
                                str(source), "--out", str(path)], check=True,
                               capture_output=True)
                # Import und echter Simulationslauf ohne Zugriff auf lokale Helfermodule.
                subprocess.run([sys.executable, "-I", "-c",
                                "import sys; sys.path.insert(0, sys.argv[1]); "
                                "from lieferspiel.lauf import hauptprogramm; "
                                "raise SystemExit(hauptprogramm(['--submission', sys.argv[2], "
                                "'--tage','2','--seed','1','--still']))",
                                str(ROOT / "uebungspaket"), str(path)],
                               cwd=tmp, check=True, capture_output=True)


if __name__ == "__main__":
    unittest.main()
