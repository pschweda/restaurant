"""Lokale Mehrspieler-CLI: Rückwärtskompatibilität, Namen und Replay."""
import json
import os
import pathlib
import subprocess
import sys
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "uebungspaket" / "spiel_lokal.py"
BASE = ROOT / "mein_lieferant.py"
RADIUS = ROOT / "mein_lieferant_radius.py"


class MultiLieferantenTests(unittest.TestCase):
    def run_local(self, *args):
        # Jeder Lauf bekommt ein eigenes Arbeitsverzeichnis und echte JSON-/HTML-Ausgaben.
        with tempfile.TemporaryDirectory() as tmp:
            result = subprocess.run(
                [sys.executable, str(SCRIPT), *map(str, args), "--tage", "1",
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
        self.assertEqual(data["lieferanten"][0]["name"], "Du")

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
