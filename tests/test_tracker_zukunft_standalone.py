"""Verhaltensgleichheit und Eigenständigkeit der kommentierten Abgabe."""
import ast
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
FOLDER = ROOT / "lieferanten"
DATEI = FOLDER / "mein_lieferant_radius_gewichtet_tracker_zukunft_standalone.py"
sys.path.insert(0, str(ROOT / "uebungspaket"))
sys.path.insert(0, str(FOLDER))
from lieferspiel import regeln
from lieferspiel.bots import BOT_ARTEN
from lieferspiel.motor import Motor
from mein_lieferant_radius_gewichtet_tracker_zukunft import MeinLieferant as Original
from mein_lieferant_radius_gewichtet_tracker_zukunft_standalone import MeinLieferant
from mein_lieferant_radius_gewichtet import MeinLieferant as Radius
from mein_lieferant_radius_gewichtet_erwartung_kapazitaet import MeinLieferant as Kapazitaet
from mein_lieferant_radius_gewichtet_winstreak import MeinLieferant as Winstreak


class StandaloneTests(unittest.TestCase):
    def vergleiche(self, parameter, stark, seed):
        """Gleiche Nachfrage, Gegner und Name: sämtliche Ergebnisse müssen gleich sein."""
        resultate = []
        zustaende = []
        for basis in (Original, MeinLieferant):
            # Klassenattribute vor Konstruktion ändern, damit auch die
            # Initialisierung der Tracker-Lernparameter verglichen wird.
            klasse = type("TestLieferant", (basis,), parameter)
            bot = klasse()
            bot.name = "Du"
            gegner = ([Radius(), Kapazitaet(), Winstreak()] if stark
                      else [BOT_ARTEN[n]() for n in ("zufall", "gier", "schlau")])
            resultate.append(Motor([bot, *gegner], regeln.uebungsparameter(), seed).lauf(5, (1, 5)))
            zustaende.append((
                bot.restaurant_counts, bot.hourly_counts, bot.nachfrage.tages_counts,
                bot.konkurrenz.margen, bot.konkurrenz.tracker, bot.konkurrenz.eigene_zeiten,
                bot.konkurrenz.letzte_minute, bot.orders_observed, bot.orders_awarded,
                bot.orders_lost, bot.orders_expired, bot.orders_skipped,
                bot.gebote, bot.winstreak, bot.losestreak,
            ))
        self.assertEqual(*resultate)
        self.assertEqual(*zustaende)

    def test_standardparameter(self):
        for stark in (False, True):
            with self.subTest(stark=stark):
                self.vergleiche({}, stark, 901)

    def test_geaenderte_parameter(self):
        self.vergleiche({
            "GEBOTSRADIUS": 6, "FORECAST_MINUTES": 90, "DISTANCE_WEIGHT": .35,
            "TRACKER_STARTMARGE": 2.5, "TRACKER_LERNRATE": .35,
            "TRACKER_MIN_MARGE": 1.0, "TRACKER_MAX_MARGE": 4.0,
            "PREISABSTAND": .20, "MIN_MARGE": .20,
        }, True, 902)
        self.vergleiche({"ZUKUNFTSPOSITION_AKTIV": False}, False, 903)

    def test_keine_lokalen_importe_und_isoliert_ladbar(self):
        # Nur die Standardbibliothek und das offizielle Kursmodul importieren.
        for node in ast.walk(ast.parse(DATEI.read_text(encoding="utf-8"))):
            if isinstance(node, ast.ImportFrom):
                self.assertIn(node.module, {"math", "lieferspiel"})
            elif isinstance(node, ast.Import):
                self.fail("Unerwarteter Import: " + ast.dump(node))

        # Einzelne Datei ohne benachbarte Lieferanten, offizieller Loader
        # ohne lokale Importfreigabe. Kein Exportskript erforderlich.
        with tempfile.TemporaryDirectory() as tmp:
            kopie = Path(tmp) / "mein_lieferant.py"
            shutil.copyfile(DATEI, kopie)
            subprocess.run(
                [sys.executable, "-c",
                 "import sys; from lieferspiel.lauf import lade_submission; "
                 "from lieferspiel.motor import Motor; from lieferspiel import regeln; "
                 "from lieferspiel.bots import BOT_ARTEN; "
                 "b = lade_submission(sys.argv[1], 'Du'); "
                 "r = Motor([b, *[BOT_ARTEN[n]() for n in ('zufall', 'gier', 'schlau')]], "
                 "regeln.uebungsparameter(), 4).lauf(2, ()); "
                 "assert b.orders_observed > 0 and b.orders_awarded > 0",
                 str(kopie)],
                cwd=ROOT / "uebungspaket", check=True, capture_output=True,
            )


if __name__ == "__main__":
    unittest.main()
