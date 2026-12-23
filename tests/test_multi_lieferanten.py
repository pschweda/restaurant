"""Lokale Mehrspieler-CLI: Rückwärtskompatibilität, Namen und Replay."""
import json
import os
import pathlib
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "uebungspaket" / "spiel_lokal.py"
BASE = ROOT / "lieferanten" / "mein_lieferant.py"
RADIUS = ROOT / "lieferanten" / "mein_lieferant_radius.py"


class MultiLieferantenTests(unittest.TestCase):
    def run_local(self, *args, script=SCRIPT):
        # Jeder Lauf bekommt ein eigenes Arbeitsverzeichnis und echte JSON-/HTML-Ausgaben.
        with tempfile.TemporaryDirectory() as tmp:
            result = subprocess.run(
                [sys.executable, str(script), *map(str, args), "--tage", "1",
                 "--seed", "3", "--kein-browser", "--out", "result.json",
                 "--replay", "replay.json"],
                cwd=tmp, capture_output=True, text=True, encoding="utf-8",
                env={**os.environ, "PYTHONIOENCODING": "utf-8"},
                check=True,
            )
            root = pathlib.Path(tmp)
            data = json.loads((root / "result.json").read_text(encoding="utf-8"))
            replay = json.loads((root / "replay.json").read_text(encoding="utf-8"))
            html = (root / "replay.html").read_text(encoding="utf-8")
            return data, replay, html, result.stdout

    def test_single_legacy(self):
        data, replay, html, _ = self.run_local(BASE)
        # Einzellauf verwendet weiterhin "Du", drei Bots und das bisherige JSON.
        self.assertEqual(len(data["lieferanten"]), 4)
        own = [row["name"] for row in data["lieferanten"] if row["ist_einreichung"]]
        self.assertEqual(own, ["Du"])
        self.assertNotIn("gewinn_pro_tag_alle", data)
        self.assertIn("Du", html)

    def test_default_from_other_directory(self):
        data, _, _, _ = self.run_local()
        # Ohne Dateiauswahl werden alle vorhandenen Strategien automatisch geladen.
        expected = {p.stem for p in (ROOT / "lieferanten").glob("*.py")
                    if p.is_file() and not p.name.startswith("_")}
        own = {row["name"] for row in data["lieferanten"] if row["ist_einreichung"]}
        self.assertEqual(own, expected)
        self.assertEqual(len(data["lieferanten"]), len(expected) + 3)

    def test_auto_discovery_new_strategy_and_disabled_files(self):
        # Eine neue Datei ohne Änderungen an der Spieldatei hinzufügen.
        # Das temporäre Projekt schützt den echten Lieferantenordner vor Testdateien.
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            package = root / "uebungspaket"
            package.mkdir()
            shutil.copy2(SCRIPT, package / SCRIPT.name)
            shutil.copytree(SCRIPT.parent / "lieferspiel", package / "lieferspiel",
                            ignore=shutil.ignore_patterns("__pycache__"))
            folder = root / "lieferanten"
            folder.mkdir()
            shutil.copy2(BASE.parent / "_nachfrage.py", folder / "_nachfrage.py")
            for name in ("alpha.py", "beta.py", "gamma.py"):
                shutil.copy2(BASE, folder / name)
            # Diese Dateien dürfen nicht geladen werden, selbst wenn ihr Code ungültig ist.
            (folder / "_archiv.py").write_text("ungültiger Python-Code!", encoding="utf-8")
            (folder / "__init__.py").write_text("ungültiger Python-Code!", encoding="utf-8")
            (folder / "notizen.txt").write_text("Notizen", encoding="utf-8")
            (folder / "unterordner.py").mkdir()
            data, replay, _, _ = self.run_local("--bots=", script=package / SCRIPT.name)
            self.assertEqual([row["name"] for row in data["lieferanten"]],
                             ["alpha", "beta", "gamma"])
            self.assertEqual(len(replay["tage"][0]["kuriere"]), 3)

            # Ein leerer aktiver Ordner soll eine verständliche Fehlermeldung liefern.
            for name in ("alpha.py", "beta.py", "gamma.py"):
                (folder / name).unlink()
            result = subprocess.run(
                [sys.executable, str(package / SCRIPT.name), "--kein-browser"],
                cwd=tmp, capture_output=True, text=True, encoding="utf-8",
                env={**os.environ, "PYTHONIOENCODING": "utf-8"},
            )
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("Keine aktiven Lieferanten", result.stderr)

    def test_two_own_plus_bots_and_replay(self):
        data, replay, html, stdout = self.run_local(BASE, RADIUS)
        names = {row["name"] for row in data["lieferanten"]}
        own = {row["name"] for row in data["lieferanten"] if row["ist_einreichung"]}
        self.assertEqual(own, {BASE.stem, RADIUS.stem})
        self.assertEqual(len(names), 5)
        self.assertEqual(set(data["gewinn_pro_tag_alle"]), names)
        self.assertEqual(data["gewinn_pro_tag"], data["gewinn_pro_tag_alle"][BASE.stem])
        self.assertEqual({k["name"] for k in replay["tage"][0]["kuriere"]}, names)
        self.assertEqual(html.count('class="ich"'), 2)
        self.assertIn(RADIUS.stem, stdout)

    def test_only_own_with_duplicate_names(self):
        # Auch zwei Instanzen derselben Datei kommen mit eindeutigen Namen an.
        data, replay, _, _ = self.run_local(BASE, BASE, "--bots=")
        names = {row["name"] for row in data["lieferanten"]}
        self.assertEqual(names, {BASE.stem, BASE.stem + "~"})
        self.assertTrue(all(row["ist_einreichung"] for row in data["lieferanten"]))
        self.assertEqual(len(replay["tage"][0]["kuriere"]), 2)

    def test_explicit_repeated_submission(self):
        data, _, _, _ = self.run_local("--submission", BASE, "--submission", RADIUS, "--bots=")
        self.assertEqual(len(data["lieferanten"]), 2)


if __name__ == "__main__":
    unittest.main()
