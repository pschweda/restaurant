"""Nachfrageprognose und eigenständige Kursabgabe prüfen."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
from types import SimpleNamespace
import unittest

ROOT = Path(__file__).resolve().parents[1]
FOLDER = ROOT / "lieferanten"
sys.path.insert(0, str(FOLDER))
from _nachfrage import NachfrageHistorie
sys.path.remove(str(FOLDER))


def lage(tag, minute):
    return SimpleNamespace(tag=tag, minute=minute)


def auftrag(restaurant, minute):
    return SimpleNamespace(restaurant=restaurant, minute=minute)


class NachfrageTests(unittest.TestCase):
    def test_vollstaendige_stunden_und_nullperioden(self):
        h = NachfrageHistorie()
        a, b = (2, 3), (4, 5)
        h.beobachte(auftrag(a, 5), lage(1, 5))
        h.beobachte(auftrag(a, 35), lage(1, 35))
        h.beobachte(auftrag(b, 61), lage(1, 61))
        p = h.prognose(lage(1, 61))
        self.assertEqual(p[0], {a: 2.0, b: 0.0})
        self.assertEqual(p[1], {a: None, b: None})
        h.beobachte(auftrag(a, 10), lage(2, 10))
        self.assertEqual(h.prognose(lage(2, 10))[0][a], 2.0)
        self.assertEqual(h.prognose(lage(2, 60))[0][a], 1.5)
        self.assertEqual(h.prognose(lage(2, 120))[1][b], 0.5)
        self.assertEqual(h.prognose(lage(4, 0))[0][a], 1.0)
        self.assertEqual(h.prognose(lage(4, 0))[1][b], 1 / 3)
        self.assertEqual(h.restaurant_counts, {a: 3, b: 1})
        self.assertEqual(len(h.prognose(lage(4, 0))), 12)

    def test_unabhaengige_instanz(self):
        a, b = NachfrageHistorie(), NachfrageHistorie()
        a.beobachte(auftrag((0, 0), 0), lage(1, 0))
        self.assertEqual(b.restaurant_counts, {})
        self.assertEqual(b.prognose(lage(2, 0))[0], {})

    def test_export_gleiche_simulation(self):
        # Frische Prozesse: Export muss ohne benachbartes Hilfsmodul laufen.
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            for quelle in sorted(FOLDER.glob("mein_lieferant*.py")):
                with self.subTest(quelle=quelle.name):
                    ziel = tmp / quelle.name
                    subprocess.run([sys.executable, str(ROOT / "scripts/export_lieferant.py"),
                                    str(quelle), "--out", str(ziel)], check=True,
                                   capture_output=True)
                    self.assertNotIn("from _nachfrage import", ziel.read_text(encoding="utf-8"))
                    self.assertNotIn("from _standortoptimierung import", ziel.read_text(encoding="utf-8"))
                    ergebnisse = []
                    for pfad in (quelle, ziel):
                        out = tmp / "result.json"
                        subprocess.run([sys.executable, "-m", "lieferspiel.lauf",
                                        "--submission", str(pfad), "--name", "Du",
                                        "--tage", "2", "--seed", "3", "--out", str(out),
                                        "--still"], cwd=ROOT / "uebungspaket", check=True,
                                       capture_output=True)
                        ergebnisse.append(json.loads(out.read_text(encoding="utf-8")))
                    self.assertEqual(*ergebnisse)
                    # Standard-Loader ohne lokale Importfreigabe (wie bei Sandbox).
                    subprocess.run([sys.executable, "-c",
                                    "import sys; from lieferspiel.lauf import lade_submission; "
                                    "l = lade_submission(sys.argv[1], 'Du'); " +
                                    ("assert l.tracker == {}" if quelle.name == "mein_lieferant_tracker.py"
                                     else "assert l.restaurant_counts == {}"),
                                    str(ziel)], cwd=ROOT / "uebungspaket", check=True,
                                   capture_output=True)


if __name__ == "__main__":
    unittest.main()
