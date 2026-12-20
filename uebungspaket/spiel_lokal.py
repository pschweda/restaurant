"""Startet eine Uebungssimulation: dein Lieferant gegen die drei Bots.

    python spiel_lokal.py                      # mit beispiel_lieferant.py
    python spiel_lokal.py mein_lieferant.py    # mit deiner Datei
    python spiel_lokal.py mein_lieferant.py --tage 50 --seed 3
    python spiel_lokal.py mein_lieferant.py --kein-browser

Druckt die Gewinntabelle und schreibt replay.html: Dort siehst du alle
Lieferanten Minute fuer Minute durch die Stadt fahren. Die Datei oeffnet
sich von selbst im Browser (ausser mit --kein-browser).
"""

import os
import sys
import webbrowser
from pathlib import Path

from lieferspiel.lauf import hauptprogramm

ANSICHT = "replay.html"


def main():
    argumente = sys.argv[1:]
    datei = "beispiel_lieferant.py"
    if argumente and not argumente[0].startswith("-"):
        datei = argumente.pop(0)
    browser = "--kein-browser" not in argumente
    argumente = [a for a in argumente if a != "--kein-browser"]

    status = hauptprogramm(["--submission", datei, "--name", "Du",
                            "--ansicht", ANSICHT, "--replay-tage", "alle",
                            *argumente])
    if status == 0:
        pfad = os.path.abspath(ANSICHT)
        print(f"Replay zum Ansehen: {pfad}")
        if browser:
            webbrowser.open(Path(pfad).as_uri())
        print("Tipp: Lass den Browser-Tab offen und lade ihn nach dem "
              "naechsten Lauf einfach neu.\n")
    return status


if __name__ == "__main__":
    sys.exit(main())
